#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
影视仓接口定期检查程序（内容级）
================================
并发检测每个接口：既检查是否可达，也检查内容能否被影视仓解析
（支持 普通JSON / 宽松JSON(带//注释) / key**base64 / 图片+**base64 / $#key#$hex 等格式），
自动删除"失效(死链)"和"无法解析(HTML/图片无配置/非配置)"的链接，保留可用的。

两段判定：
  第一段 URL 级（本文件）：配置能不能下、能不能解析 —— 对应「导入失败」
  第二段 站点级（调用 probe_sites.py）：jar 能不能下、类在不在、壳活不活
        —— 对应「列表有站点、点进去全空」，URL 级检查永远发现不了这类

用法：
  python check_links.py              # 检查默认清单并删除失效/无法解析的链接（含站点级探测）
  python check_links.py --dry-run    # 只检测不修改（预览将删除哪些）
  python check_links.py --push       # 检查后自动 git commit & push
  python check_links.py --workers 32 # 并发数（默认 24）
  python check_links.py --no-probe   # 只做 URL 级检查，跳过站点级（快，但会漏「点开是空」）
  python check_links.py --file 其他清单.json --dry-run

判定：
  - 2xx 且内容可解析            -> 有效（保留，若之前在待观察里则移出）
  - 2xx 但 HTML/图片(无配置)/非配置 -> 本次记为无效
  - 非 2xx / 超时 / 连接失败     -> 本次记为无效
  - URL 有效但站点级判死（类不存在 / 空壳 / 没有 spider 却引用内置类）-> 本次记为无效

删除规则（跨轮确认，默认 strikes=3）：
  - 第 1 次判无效 -> 只写入 pending_removal.json「待观察」，名字加 待测· 前缀
  - 第 2 次仍无效 -> 仍不删，前缀换成 待删·（下一轮就删）
  - 连续第 3 次仍无效 -> 才从清单里删除（记入 removed_history.json）
  - 中途恢复有效 -> 自动移出待观察并剥掉标记，清单不变
  这样单次网络抖动 / 源站临时故障不会误删好源。

  站点级「结构性判死」（无 spider 却引用内置类 / 类不存在 / 空壳 / 采集无数据）
  与 URL 级同一节奏，也要连续 3 次；「配置解析失败 / jar md5 不符」属于软失败，
  直接并进 URL 级计数，不单独加速删除。

安全：
  - 单轮失效率 > 40% 且多数是解析/连接失败 -> 判定为盒子自身网络异常，
    本轮不写状态、不改清单（否则一次断网就会把大批好源推成待观察）。
  - 若单轮删除比例 > 50%，同样判定为网络异常，自动中止且不改任何文件/状态。
  - 删除项记入 removed_history.json，且 git 历史可回溯。
"""
import argparse
import base64
import binascii
import concurrent.futures
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit, urlunsplit

BASE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FILE = os.path.join(BASE, "影视仓接口汇总_有效.json")
ALIAS_FILE = os.path.join(BASE, "yingshicang.json")
LOG_FILE = os.path.join(BASE, "check_log.md")
REMOVED_FILE = os.path.join(BASE, "removed_history.json")
STATE_FILE = os.path.join(BASE, "pending_removal.json")
UA = "okhttp/3.12.0"
KEYS = ("sites", "spider", "lives", "urls", "parses", "rules", "rule")
PROBE_SCRIPT = os.path.join(BASE, "probe_sites.py")
# 站点级「结构性判死」：只有这几种才算「配置与 jar 不配套 / 壳已失效」。
# L1/L2 不在此列 —— 那是抓取/解析层，和 URL 级检查同源，网络抖一下就出现。
# L3M（md5 与配置不符）也不在此列：作者换包常忘改 md5，隔天补上就恢复，
# 按结构性判死会在第 2 轮误删（实测酷喵1/2、饭太硬4 就是这么来的）。
PROBE_BAD = ("L3", "L4", "L5", "L6")
# 软失败：站点级探测的解析/md5 问题，并入 URL 级的三次计数
PROBE_SOFT = ("L2", "L3M")
# OK=实测通过；ENC=影视仓加密配置，客户端能解、脚本无法静态验证，按可用计
PROBE_GOOD = ("OK", "ENC")


_CURL_COMPRESSED = None  # 懒探测：部分精简版 curl（如 OpenWrt）不编 zlib


def _curl_can_compress():
    """探测当前 curl 是否支持 --compressed；不支持时不要加该参数，否则整条请求直接失败。"""
    global _CURL_COMPRESSED
    if _CURL_COMPRESSED is None:
        try:
            r = subprocess.run(
                ["curl", "-s", "--compressed", "-o", os.devnull, "--max-time", "2",
                 "http://127.0.0.1:1/"],
                capture_output=True, text=True, timeout=15)
            _CURL_COMPRESSED = "support" not in (r.stderr or "").lower()
        except Exception:
            _CURL_COMPRESSED = False
    return _CURL_COMPRESSED


def _idna_url(url):
    """把中文域名转成 punycode：精简版 curl 不含 IDN 支持，直接传 Unicode 域名会解析失败。"""
    try:
        sp = urlsplit(url)
        host = sp.hostname
        if not host or host.isascii():
            return url
        netloc = host.encode("idna").decode("ascii")
        if sp.port:
            netloc = "%s:%d" % (netloc, sp.port)
        return urlunsplit((sp.scheme, netloc, sp.path, sp.query, sp.fragment))
    except Exception:
        return url


def _curl_once(url, timeout):
    """单次抓取，返回 (http_code, body_bytes, complete)"""
    fd, path = tempfile.mkstemp(suffix=".bin")
    os.close(fd)
    # -4 强制 IPv4：盒子/路由的 IPv6 出口常连不通，curl 却会先试 AAAA 一直等到超时，
    # 表现就是「12 秒整返回 000」。这些源几乎都有 A 记录，强制 IPv4 能消掉一大半假死链。
    cmd = ["curl", "-s", "-L", "-4"]
    if _curl_can_compress():
        cmd.append("--compressed")
    cmd += ["--max-time", str(timeout), "-A", UA,
            "-o", path, "-w", "%{http_code}", url]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 12)
        code = (r.stdout or "").strip() or "000"
        with open(path, "rb") as f:
            data = f.read(8 * 1024 * 1024)
        # 超时(28) / SSL(35) / 传输中断(56) 时 curl 仍会打印 200，但 body 是残包。
        # 大 jar 走慢代理尤其常见 —— 残包 zip 解不开、md5 也对不上，
        # 假如下游按 200 处理，就会被误判成「jar 坏了 / 被换包」。complete=False 交给上层决定。
        return code, data, r.returncode == 0
    except Exception:
        return "ERR", b"", False
    finally:
        try:
            os.unlink(path)
        except Exception:
            pass


def fetch_ex(url, timeout=20, retries=1, gap=2.0):
    """抓取并保留「是否完整」这一位：返回 (http_code, body, complete)"""
    url = _idna_url(url)
    code, data, ok = _curl_once(url, timeout)
    tries = 0
    while (not ok or code in ("000", "ERR")) and tries < retries:
        tries += 1
        time.sleep(gap)
        code, data, ok = _curl_once(url, timeout)
    return code, data, ok


def fetch(url, timeout=20, retries=1, gap=2.0):
    """抓取配置内容。连接层失败（000/ERR）或下载不完整自动重试，避免误判成死链。

    同一域名的解析/连接偶发失败（实测 dxawi.github.io 5 次里 1 次 000，
    第二次就 200），这类失败和源本身无关。只在「连不上 / 没下完」时重试，
    5xx/4xx 等**真实故障不重试**，保证判定语义不变。
    """
    code, data, ok = fetch_ex(url, timeout, retries, gap)
    if not ok:
        return "000", b""      # 残包对配置没有任何价值，统一按失败上报
    return code, data


def _b64(x):
    try:
        s = re.sub(rb"[^A-Za-z0-9+/=]", b"", x)
        s += b"=" * ((4 - len(s) % 4) % 4)
        return base64.b64decode(s, validate=False)
    except Exception:
        return None


def _cfg(bs):
    return any(('"%s"' % k).encode() in bs for k in KEYS)


def _check_hex(bs):
    t = bs.strip()
    if len(t) >= 40 and re.match(rb"^[0-9a-fA-F\s]+$", t):
        try:
            raw = binascii.unhexlify(re.sub(rb"\s+", b"", t).decode())
            if raw.startswith(b"$#") and b"#$" in raw:
                return True
            if _cfg(raw):
                return True
        except Exception:
            pass
    return False


def analyze(data):
    """返回 (usable: bool, how: str)"""
    b = data.lstrip(b"\xef\xbb\xbf")
    # 1) 所有 ** 位置（图片尾/文本都适用）
    for m in re.finditer(rb"\*\*", b):
        dec = _b64(b[m.start() + 2:m.start() + 2 + 600000])
        if not dec:
            continue
        if _cfg(dec):
            return True, "**base64配置"
        if _check_hex(dec):
            return True, "**base64+hex加密"
    # 2) 顶层 $#key#$hex
    st = b.strip()
    if st[:2] == b"24" or b"$#" in b[:100]:
        try:
            raw = binascii.unhexlify(re.sub(rb"\s+", b"", st).decode())
            if raw.startswith(b"$#") and b"#$" in raw:
                return True, "$#加密hex"
            if _cfg(raw):
                return True, "hex配置"
        except Exception:
            pass
    # 3) 纯图片
    if b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n" or b[:2] == b"BM" or b[:3] == b"GIF":
        return False, "图片(无配置)"
    # 4) HTML / 反爬脚本
    low = b[:500].lower()
    if b"<!doctype" in low or b"<html" in low or b"<script" in low or b"_guard" in low:
        return False, "HTML/脚本页"
    # 5) 文本 JSON
    text = b.decode("utf-8", "ignore").strip()
    if text[:1] in ("{", "[") or text.startswith("//"):
        if _cfg(b):
            return True, "JSON(宽松)"
        try:
            j = json.loads(text)
            if isinstance(j, dict) and any(k in j for k in KEYS):
                return True, "JSON"
        except Exception:
            pass
        return False, "JSON无配置键"
    if _cfg(b) and b"{" in b[:5000]:
        return True, "文本含配置"
    return False, "未知内容"


def check_once(url, timeout, retries=2, gap=3.0):
    """返回 (ok, reason)"""
    code, data = fetch(url, timeout, retries=retries, gap=gap)
    if not code.startswith("2"):
        return False, "死链/" + code
    return analyze(data)


def run_probe(path, timeout, workers):
    """调用 probe_sites.py 做站点级探测，返回 {url: (level, why)}

    为什么放进主检查：URL 级检查只能证明「配置能下、能解析」，
    而左侧站点列表是本地渲染的，配置里只要有 sites 就显示 —— 用户看到的
    「列表满满一屏、点开全是空」在 URL 级永远判不出来，必须进 jar 里看
    类在不在、壳的远程代码还活不活。

    探测整体失败（脚本缺失/超时/非 0 退出）时返回 None，本轮**跳过**站点级
    判定而不是把所有条都判死，避免脚本自身故障引发成批删除。
    """
    if not os.path.exists(PROBE_SCRIPT):
        print("[WARN] 未找到 probe_sites.py，本轮跳过站点级探测")
        return None
    fd, out = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    cmd = [sys.executable, PROBE_SCRIPT, "--file", path,
           "--workers", str(workers), "--timeout", str(timeout), "--json", out]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=BASE, capture_output=True, text=True,
                           timeout=max(600, timeout * 60))
        if r.returncode != 0:
            print("[WARN] probe_sites.py 退出码 {}，本轮跳过站点级判定".format(r.returncode))
            print((r.stderr or "")[-400:])
            return None
        with open(out, encoding="utf-8") as f:
            res = json.load(f)
    except Exception as e:
        print("[WARN] 站点级探测失败（{}: {}），本轮跳过".format(type(e).__name__, e))
        return None
    finally:
        try:
            os.unlink(out)
        except Exception:
            pass

    m = {}
    for x in res:
        if x.get("url"):
            m[x["url"]] = (x.get("level"), x.get("why", ""))
    from collections import Counter
    c = Counter(v[0] for v in m.values())
    print("站点级探测完成，用时 {:.0f}s：正常 {} / 加密 {} / 类不存在 {} / 空壳 {} / 其他 {}".format(
        time.time() - t0, c.get("OK", 0), c.get("ENC", 0), c.get("L4", 0), c.get("L5", 0),
        sum(v for k, v in c.items() if k not in ("OK", "ENC", "L4", "L5"))))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=DEFAULT_FILE)
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--drop-restricted", action="store_true", help="兼容旧参数（现在统一按可解析判定）")
    ap.add_argument("--retries", type=int, default=2, help="连接失败时额外重试次数（默认 2，即最多试 3 次）")
    ap.add_argument("--retry-gap", type=float, default=3.0, help="重试间隔秒数（默认 3）")
    ap.add_argument("--strikes", type=int, default=3, help="连续几次检查都无效才删除（默认 3，即前两次记待观察、第三次才删）")
    ap.add_argument("--no-probe", action="store_true", help="只做 URL 级检查，跳过站点级探测（快，但查不出「点开全空」）")
    ap.add_argument("--probe-workers", type=int, default=5, help="站点级探测并发数（默认 5）")
    ap.add_argument("--probe-strikes", type=int, default=3, help="站点级结构性判死连续几次才删除（默认 3，与 URL 级同一节奏）")
    args = ap.parse_args()

    path = args.file if os.path.isabs(args.file) else os.path.join(BASE, args.file)
    if not os.path.exists(path):
        print("[ERROR] 文件不存在:", path)
        return 1

    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    items = data.get("urls", [])
    # 名字里的 🟡/🔴 是上轮打的「状态标记」，不是真名。日志、待观察清单、删除历史
    # 都记干净名字；写回清单后由 _apply_status() 按最新计数重新打标。
    # 不剥的话，pending_removal.json 里会残留旧标记，一轮轮叠上去。
    try:
        from apply_icons import split_status
        for x in items:
            clean, _, _ = split_status(x.get("name", ""))
            if clean != x.get("name"):
                x["name"] = clean
    except Exception:
        pass
    total = len(items)
    if total == 0:
        print("[WARN] 列表为空")
        return 0

    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("开始检查 {} 个地址（并发 {}，超时 {}s，连接失败重试 {} 次）".format(
        total, args.workers, args.timeout, args.retries))
    print("删除规则：连续 {} 次无效才删除；不足只记「待观察」".format(args.strikes))
    t0 = time.time()
    verdict = {}

    def job(x):
        return (x["url"],) + check_once(x["url"], args.timeout, args.retries, args.retry_gap)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for url, ok, why in ex.map(job, items):
            verdict[url] = (ok, why)

    # ---- 第二段：站点级探测（「列表有站点、点开全空」的唯一判据）----
    probe_res = None
    if not args.no_probe:
        probe_res = run_probe(path, args.timeout, args.probe_workers)

    state = _load_state()
    prev = {it.get("url"): it for it in state.get("items", []) if it.get("url")}

    kept, dropped, pending, recovered = [], [], [], []
    level_of = {}
    for x in items:
        ok, why = verdict.get(x["url"], (False, "ERR"))
        x["_why"] = why
        old = prev.get(x["url"])
        lv, pw = (probe_res or {}).get(x["url"], (None, ""))
        p_struct = lv in PROBE_BAD        # 结构性判死：类不存在 / 空壳 / 类缺失过半
        p_soft = lv in PROBE_SOFT        # 解析失败 / md5 不符：按 URL 级节奏走三次
        # L1 = 探测端抓取失败。URL 级刚刚证明过配置能下，这种多半是并发抖动，直接忽略本轮
        p_good = lv in PROBE_GOOD
        if p_good:
            level_of[x["url"]] = lv

        # 两段都过才算能用：URL 能导入但站点级判死（类不存在/空壳），同样无效
        if ok and not p_struct and not p_soft:
            kept.append(x)
            if old:
                recovered.append(x)
            continue

        u_old = int(old.get("strikes", 0)) if old else 0
        p_old = int(old.get("probe_strikes", 0)) if old else 0
        bad_now = (not ok) or p_soft
        u_s = (u_old + 1) if bad_now else 0      # 恢复即清零，不再累计
        p_s = (p_old + 1) if p_struct else (0 if p_good else p_old)

        if p_struct:
            reason = "站点级：" + pw
        elif p_soft:
            reason = "站点级：" + pw
        else:
            reason = why
        x["_why"] = reason
        if u_s >= args.strikes or p_s >= args.probe_strikes:
            dropped.append(x)          # 连续第 N 次无效 -> 删除
        else:
            pending.append({           # 首次无效 -> 只记待观察
                "url": x["url"],
                "name": x["name"],
                "why": reason,
                "strikes": u_s,
                "probe_strikes": p_s,
                "first_fail": (old.get("first_fail") if old else ts),
                "last_fail": ts,
            })

    n_drop = len(dropped)
    ratio = n_drop / total if total else 0
    # 网络层失败占比：用于识别「盒子自己断网 / DNS 挂了」，而不是源批量失效。
    # 11-23 那天 N1 上 31 条里有 14 条 12 秒整返回 000，本地同一时刻基本都正常，
    # 若无脑记 strike，11-25 那一轮就会把 10 条好源按站点级删掉。
    fail_n = sum(1 for (ok, _w) in verdict.values() if not ok)
    net_fail = sum(1 for (ok, w) in verdict.values()
                   if not ok and (w.endswith("/000") or w.endswith("/ERR")))
    # 可用线路：站点级实测通过（正常）+ 加密配置（客户端能解，脚本无法验证）
    if probe_res is None:
        usable, n_ok, n_enc, n_slow = len(kept), len(kept), 0, 0
    else:
        n_ok = sum(1 for v in level_of.values() if v == "OK")
        n_enc = sum(1 for v in level_of.values() if v == "ENC")
        n_slow = sum(1 for lv, _ in probe_res.values() if lv in ("SLOW", "UNK"))
        usable = n_ok + n_enc
    print("\n完成，用时 {:.1f}s | 总数 {} | 可用线路 {}（正常 {} / 加密 {}） | 未判定 {} | 待观察 {} | 删除 {}".format(
        time.time() - t0, total, usable, n_ok, n_enc, n_slow, len(pending), n_drop))
    if recovered:
        print("本次恢复有效、移出待观察 {} 条：".format(len(recovered)))
        for x in recovered:
            print("  + {}".format(x["name"]))
    if pending:
        print("本次记为待观察 {} 条：".format(len(pending)))
        for p in pending:
            tag = "站点 {}/{}".format(p["probe_strikes"], args.probe_strikes) \
                if p["probe_strikes"] else "URL {}/{}".format(p["strikes"], args.strikes)
            print("  ? [{}] {} ({})".format(p["why"], p["name"], tag))

    if total >= 10 and fail_n / total > 0.4 and net_fail >= max(3, int(fail_n * 0.6)):
        print("\n[ABORT] {} 条里有 {} 条连不上（其中 {} 条是解析/连接失败），"
              "失效率 {:.0%} 且以网络层为主，判定为盒子自身网络异常："
              "本次不改清单、不写待观察状态。".format(total, fail_n, net_fail, fail_n / total))
        _append_log(ts, total, kept, dropped, pending, aborted=True, usable=(usable, total, n_ok, n_enc, n_slow))
        return 2

    if ratio > 0.5 and total >= 10:
        print("[ABORT] 删除率超过 50%，疑似网络异常；本次不改动清单，也不写入待观察状态。")
        _append_log(ts, total, kept, dropped, pending, aborted=True, usable=(usable, total, n_ok, n_enc, n_slow))
        return 2

    if args.dry_run:
        print("\n[DRY-RUN] 不写文件。本轮可用线路 {} 条（正常 {} / 加密 {} / 未判定 {}）。".format(
            usable, n_ok, n_enc, n_slow))
        if dropped:
            print("将删除 {} 条（URL 连续 {} 次 / 站点连续 {} 次无效）：".format(
                n_drop, args.strikes, args.probe_strikes))
            for x in dropped:
                print("  - [{}] {}".format(x["_why"], x["name"]))
        return 0

    if not dropped:
        print("\n本轮无可删除项（待观察项已记录，清单不变）。可用线路 {} 条。".format(usable))
        _save_state(pending, ts)
        _append_log(ts, total, kept, dropped, pending, usable=(usable, total, n_ok, n_enc, n_slow))
        _apply_status()
        if args.push:
            _maybe_push(args.push)
        return 0

    out = {"urls": [{"url": x["url"], "name": x["name"]} for x in kept]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    if os.path.basename(path) == os.path.basename(DEFAULT_FILE):
        with open(ALIAS_FILE, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)

    _record_removed(dropped, ts)
    _save_state(pending, ts)
    _append_log(ts, total, kept, dropped, pending, usable=(usable, total, n_ok, n_enc, n_slow))
    print("\n已删除 {} 条（URL 连续 {} 次 / 站点连续 {} 次无效）并写回 {}。".format(
        n_drop, args.strikes, args.probe_strikes, os.path.basename(path)))
    for x in dropped:
        print("  - [{}] {}".format(x["_why"], x["name"]))
    print("剩余可用线路 {} 条（正常 {} / 加密 {}）。".format(usable, n_ok, n_enc))

    _apply_status()
    if args.push:
        _maybe_push(args.push)
    return 0


def _apply_status():
    """按待观察计数刷新主清单上的状态标记。

    标记直接写在对外清单的 name 里（影视仓只渲染 name，没有别的字段可用）：
      待测·🔥饭太硬1   1 次判无效
      待删·🔥饭太硬1   连续 2 次，下一轮就删

    样式由 apply_status.py 的 mark_style.json 决定（默认 cjk = 中文前缀，电视盒子必定能显示；
    原来的 🟡/🔴 是 Unicode 12 字符，老盒子字体里没有，会显示成方框）。
    恢复有效则自动剥标。每轮全量重算，不会叠加。
    """
    script = os.path.join(BASE, "apply_status.py")
    if not os.path.exists(script):
        return
    try:
        r = subprocess.run([sys.executable, script], cwd=BASE,
                           capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            print("[WARN] 状态标记刷新失败：", (r.stderr or "")[-300:])
        elif (r.stdout or "").strip():
            print(r.stdout.strip())
    except Exception as e:
        print("[WARN] 状态标记刷新异常：", e)


def _load_state():
    if not os.path.exists(STATE_FILE):
        return {"items": []}
    try:
        with open(STATE_FILE, encoding="utf-8-sig") as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("items"), list):
            return d
    except Exception:
        pass
    return {"items": []}


def _save_state(pending, ts):
    out = {"updated": ts,
           "rule": "连续 3 次检查无效才删除；第 1 次名字加 待测·、第 2 次换 待删·、第 3 次删除；恢复有效则计数清零并剥标",
           "items": pending}
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)


def _record_removed(dropped, ts):
    hist = []
    if os.path.exists(REMOVED_FILE):
        try:
            hist = json.load(open(REMOVED_FILE, encoding="utf-8"))
        except Exception:
            hist = []
    for x in dropped:
        hist.append({"time": ts, "name": x["name"], "url": x["url"], "reason": x.get("_why", "")})
    json.dump(hist, open(REMOVED_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


LOG_KEEP_ENTRIES = 90  # 日志只保留最近多少次检查记录（每 2 天一次 ≈ 半年）


def _rotate_log(keep=LOG_KEEP_ENTRIES):
    """check_log.md 是追加写的，不定期裁剪会无限变胖（盒子存储有限）。
    以「| 20xx-」表行作为每条记录的分界，只保留表头 + 最近 keep 条。"""
    try:
        with open(LOG_FILE, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except Exception:
        return
    idx = [i for i, ln in enumerate(lines) if ln.startswith("| 20")]
    if len(idx) <= keep:
        return
    cut = idx[-keep]
    header = [ln for ln in lines[:cut]
              if ln.startswith("# ") or (ln.startswith("|") and not ln.startswith("| 20"))]
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(header + lines[cut:]).rstrip() + "\n")
    print("[log] 已裁剪 check_log.md 至最近 {} 条记录".format(keep))


def _append_log(ts, total, kept, dropped, pending=None, aborted=False, usable=None):
    """usable = (可用数, 总数, 正常数, 加密数, 未判定数)，跳过探测时传 None"""
    lines = []
    if not os.path.exists(LOG_FILE):
        lines += ["# 影视仓接口定期检查日志\n",
                  "| 时间 | 总数 | 保留 | 删除 | 可用线路 | 备注 |",
                  "|------|------|------|------|----------|------|"]
    if aborted:
        note = "网络异常已中止"
    else:
        parts = ["无删除" if not dropped else "已删除 {} 条".format(len(dropped))]
        if pending:
            # 第 1 次失败显示黄标（观察），第 2 次换红标（疑似），第 3 次删除，故此处只有 1/2
            n_obs = sum(1 for p in pending
                        if max(int(p.get("strikes") or 0), int(p.get("probe_strikes") or 0)) <= 1)
            parts.append("观察 {} / 疑似 {}".format(n_obs, len(pending) - n_obs))
        if usable:
            parts.append("正常 {} / 加密 {}".format(usable[2], usable[3]))
            if len(usable) > 4 and usable[4]:
                # jar 太大没下完的条目：既不算可用也不算失效，单列出来才不误导
                parts.append("未判定 {}".format(usable[4]))
        note = "；".join(parts)
    u = "{}/{}".format(usable[0], usable[1]) if usable else "-"
    lines.append("| {} | {} | {} | {} | {} | {} |".format(
        ts, total, len(kept), len(dropped), u, note))
    if dropped and not aborted:
        lines.append("")
        for x in dropped:
            lines.append("- 删除 [{}] {}".format(x.get("_why", ""), x["name"]))
    if pending and not aborted:
        lines.append("")
        for p in pending:
            if p.get("probe_strikes"):
                tag = "站点级第 {} 次".format(p["probe_strikes"])
            else:
                tag = "URL 级第 {} 次".format(p.get("strikes", 0))
            lines.append("- 待观察 [{}] {}（{}）".format(p.get("why", ""), p.get("name", ""), tag))
    # 去掉尾部空行，否则每条记录之间会多出一行（明细块本身已用空行分隔）
    while lines and not lines[-1].strip():
        lines.pop()
    # 表格前必须空一行，否则明细列表会把后面的表格吞掉（人工补过日志时尤其容易踩）。
    # 注意 Windows 上文件是 CRLF，"最后两字节 == \n\n" 这种判断会永远不成立，
    # 改用文本模式看尾部是否已经是空行。
    prefix = ""
    try:
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, encoding="utf-8", errors="replace", newline="") as f:
                txt = f.read()
            if txt and not (txt.endswith("\n\n") or txt.endswith("\r\n\r\n")):
                prefix = "\n"
    except Exception:
        pass
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(prefix + "\n".join(lines) + "\n")
    _rotate_log()


def _maybe_push(do_push):
    if not do_push:
        return
    try:
        subprocess.run(["git", "add", "-A"], cwd=BASE, check=False)
        msg = "auto: 定期检查接口有效性 {}".format(datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        # 显式带上身份，避免路由器上没配 user.name 导致 commit 失败
        ident = ["-c", "user.name=openwrt-router", "-c", "user.email=router@local"]
        r = subprocess.run(["git"] + ident + ["commit", "-m", msg],
                           cwd=BASE, capture_output=True, text=True)
        if "nothing to commit" in (r.stdout + r.stderr):
            print("[git] 无变更，跳过提交")
            return
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        p = subprocess.run(["git", "push"], cwd=BASE, capture_output=True, text=True, env=env)
        if p.returncode != 0:
            # 远端在这之前有了新提交：先 rebase 再推一次
            print("[git] 首次推送未成功，rebase 后重试")
            branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                                    cwd=BASE, capture_output=True, text=True).stdout.strip()
            subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", branch],
                           cwd=BASE, capture_output=True, text=True, env=env)
            p = subprocess.run(["git", "push"], cwd=BASE, capture_output=True, text=True, env=env)
        print("[git] 已推送" if p.returncode == 0 else "[git] 推送失败: " + (p.stderr or "")[:200])
    except Exception as e:
        print("[git] 出错：", e)


if __name__ == "__main__":
    sys.exit(main())
