#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ingest_inputs.py —— 两个输入口 → 校验测速 → 按速度加入主清单

输入口 A（多仓订阅地址）：
  - 文件 inputs/multi_warehouse.txt：每行一个多仓订阅地址，# 开头为注释
  - 环境变量 MULTI_WAREHOUSE_URL（GitHub Actions 网页输入）：换行/逗号/空格分隔
  - 订阅地址返回的多条配置地址会被自动拆开，逐条校验并测速

输入口 B（点播源 JSON 配置内容）：
  - 目录 inputs/vod/*.json / *.txt：每个文件是一段点播源配置（含 sites 字段）
  - 环境变量 VOD_JSON（GitHub Actions 网页输入）：直接粘贴 JSON 配置内容，
    本脚本会保存为 inputs/vod/custom_<时间戳>.json，再生成其 GitHub raw 地址
  - 需要 GitHub 环境（GITHUB_REPOSITORY / GITHUB_REF_NAME）或已配置 GitHub remote
    才能构造 raw 地址；本地非 GitHub 环境会跳过并提示

处理流程：
  1. 收集两个输入口的候选地址，按 url 与现有主清单去重
  2. 对新增候选逐条做「可解析性 + 响应耗时」测量（复用 check_links.analyze / speed_sort.measure）
  3. 无法解析或全部超时的候选直接丢弃并记录原因；通过的按耗时升序追加到主清单
  4. 同步写回 影视仓接口汇总_有效.json 与 yingshicang.json
  5. 后续由 check_links.py --push 做站点级探测并回推

用法：
  python ingest_inputs.py                 # 读取两个输入口并合并
  python ingest_inputs.py --dry-run       # 只分析打印，不写文件
  python ingest_inputs.py --full-sort     # 合并后额外跑一遍 speed_sort.py 全量重排
"""
import argparse
import base64
import binascii
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, "影视仓接口汇总_有效.json")
ALIAS = os.path.join(BASE, "yingshicang.json")
INPUTS_DIR = os.path.join(BASE, "inputs")
VOD_DIR = os.path.join(BASE, "inputs", "vod")
CAI_DIR = os.path.join(BASE, "inputs", "cai")
CAI_UPSTREAM = "https://gitee.com/ckw1983/fq-agent-api/raw/master/"
GITEE_RAW = "https://gitee.com/the-cold-wind-howls/ksj2/raw/master/"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(BASE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CL = _load("check_links")
SS = _load("speed_sort")
PS = _load("probe_sites")


def _decode_wrapped(bs):
    """尝试解开 **base64 / $#key#$hex 等封装，失败则原样返回"""
    for m in re.finditer(rb"\*\*", bs):
        dec = CL._b64(bs[m.start() + 2:m.start() + 2 + 600000])
        if dec and (CL._cfg(dec) or b"urls" in dec or b"sites" in dec):
            return dec
    st = bs.strip()
    if st[:2] == b"24" or b"$#" in st[:100]:
        try:
            raw = binascii.unhexlify(re.sub(rb"\s+", b"", st.decode()))
            if CL._cfg(raw) or b"urls" in raw or b"sites" in raw:
                return raw
        except Exception:
            pass
    return bs


def _extract_from_json_text(text):
    """从 JSON 文本中拆出多条点播源地址，返回 [(url, name), ...]"""
    try:
        j = json.loads(text)
    except Exception:
        return []
    out = []

    def take(url, name=""):
        if isinstance(url, str) and url.startswith(("http://", "https://")):
            out.append((url.strip(), str(name).strip() if name else ""))

    def pick(d):
        """兼容常见多仓字段名：url/api/sourceUrl/source_url/link + name/sourceName/title"""
        u = (d.get("url") or d.get("api") or d.get("sourceUrl")
             or d.get("source_url") or d.get("link"))
        n = (d.get("name") or d.get("sourceName")
             or d.get("source_name") or d.get("title") or "")
        return u, n

    def walk(obj):
        if isinstance(obj, dict):
            if "urls" in obj and isinstance(obj["urls"], list):
                for it in obj["urls"]:
                    if isinstance(it, dict):
                        take(*pick(it))
                    else:
                        take(it)
            elif "sites" in obj and isinstance(obj["sites"], list):
                # 这是单个点播源配置，不是多仓；由上层把订阅地址本身当一条
                return
            else:
                # 兼容 {"storeHouse":[{"sourceName":..., "sourceUrl":...}]} 等自定义键名
                u, n = pick(obj)
                if u:
                    take(u, n)
                for v in obj.values():
                    if isinstance(v, (dict, list)):
                        walk(v)
        elif isinstance(obj, list):
            for it in obj:
                if isinstance(it, dict):
                    take(*pick(it))
                elif isinstance(it, str):
                    take(it)
                elif isinstance(it, (dict, list)):
                    walk(it)

    walk(j)
    return out


def parse_multi_warehouse(url, timeout=20):
    """下载一个多仓订阅地址，拆出其中的点播源地址列表 [(url, name), ...]"""
    code, data = CL.fetch(url, timeout, retries=2, gap=2.0)
    if not code.startswith("2"):
        return [], "下载失败/" + code
    raw = _decode_wrapped(data)
    text = raw.decode("utf-8", "ignore").strip()
    items = _extract_from_json_text(text)
    if items:
        return items, "拆出 {} 条".format(len(items))
    # 纯文本多行 URL
    urls = []
    for line in text.splitlines():
        m = re.search(r"https?://[^\s\"'<>)]+", line.strip())
        if m:
            urls.append((m.group(0).rstrip(",;"), ""))
    urls = list(dict.fromkeys(urls))
    if urls:
        return urls, "文本拆出 {} 条".format(len(urls))
    # 是单个点播源配置而非多仓，把订阅地址本身作为一条加入
    ok, why = CL.analyze(data)
    if ok:
        return [(url, "")], "单仓配置（按 1 条加入）"
    return [], "无法拆出地址/" + why


def _is_multi_config(data):
    """判断下载内容是否仍是多仓列表（含 urls、不含 sites），需要继续往下拆"""
    try:
        text = _decode_wrapped(data).decode("utf-8", "ignore").strip()
        j = json.loads(text)
    except Exception:
        return False
    return isinstance(j, dict) and isinstance(j.get("urls"), list) and not j.get("sites")


def _expand_multi(url, timeout=20, depth=0, seen=None):
    """递归展开多级多仓，直到拿到含 sites 的单仓配置地址。

    例：my_store.json(storeHouse) -> my_best.json(urls) -> lines/line_01.json(sites)
    返回 [(最终配置地址, 名称), ...]
    """
    if seen is None:
        seen = set()
    if depth > 4 or url in seen:
        return []
    seen.add(url)
    items, _ = parse_multi_warehouse(url, timeout)
    out = []
    for cu, cn in items:
        code, data = CL.fetch(cu, timeout, retries=1)
        if code.startswith("2") and _is_multi_config(data):
            sub = _expand_multi(cu, timeout, depth + 1, seen)
            for su, sn in sub:
                out.append((su, sn or cn))
        else:
            out.append((cu, cn))
    # 按地址去重，保留首次出现的名称
    dedup = []
    known = set()
    for cu, cn in out:
        if cu not in known:
            known.add(cu)
            dedup.append((cu, cn))
    return dedup


def _github_raw_base():
    """返回 raw.githubusercontent.com 前缀，或 None"""
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    branch = os.environ.get("GITHUB_REF_NAME", "")
    if repo and branch:
        return "https://raw.githubusercontent.com/{}/{}/".format(repo, branch)
    try:
        r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=BASE,
                           capture_output=True, text=True)
        m = re.match(r"(?:https://github\.com/|git@github\.com:)([^/]+)/([^/]+?)(?:\.git)?$",
                     (r.stdout or "").strip())
        if m and m.group(1):
            br = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=BASE,
                                capture_output=True, text=True).stdout.strip()
            return "https://raw.githubusercontent.com/{}/{}/{}/".format(
                m.group(1), m.group(2), br or "main")
    except Exception:
        pass
    return None


def _local_cai_map(url):
    """把已自托管到 inputs/cai/ 的蔡家源站配置映射为本仓库 Gitee 镜像 raw 地址。

    蔡家的单仓 JSON 与 spider jar 已一并放进 inputs/cai/，配置里的 spider
    改成相对路径 ./<hash>.jar，必须从本仓库 raw 加载才能找到同目录 jar。
    走 Gitee 镜像 raw 而不是 raw.githubusercontent.com：国内访问快约 4~5 倍，
    2~3MB 的大 jar 不会超时。未在 inputs/cai/ 中镜像的新线路仍沿用源站地址。
    """
    if not url.startswith(CAI_UPSTREAM):
        return url
    fn = url.rsplit("/", 1)[-1]
    if not os.path.isfile(os.path.join(CAI_DIR, fn)):
        return url
    return GITEE_RAW + "inputs/cai/" + urllib.parse.quote(fn)


def _mirror_map(url):
    """把本仓库 GitHub raw 的候选优先映射为 Gitee 镜像 raw 地址。

    国内访问 gitee 镜像 raw 比 raw.githubusercontent.com 快约 4~5 倍，
    大 spider jar（如 4.5MB 的 pg.jar）不会在影视仓客户端超时。
    镜像尚未同步的新文件（HEAD 非 200）保留 GitHub raw，避免误丢弃。
    """
    raw_base = _github_raw_base()
    if not raw_base or not url.startswith(raw_base):
        return url
    rel = urllib.parse.unquote(url[len(raw_base):])
    p = os.path.join(BASE, *rel.split("/"))
    if not os.path.isfile(p):
        return url
    target = GITEE_RAW + urllib.parse.quote(rel)
    try:
        req = urllib.request.Request(target, method="HEAD",
                                     headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            if r.status == 200:
                return target
    except Exception:
        pass
    return url


def save_vod_json_input(content):
    """把网页输入的 JSON 配置内容保存为 inputs/vod/custom_<ts>.json"""
    text = content.strip()
    if not text:
        return None
    try:
        j = json.loads(text)
    except Exception as e:
        print("[VOD] 粘贴的 JSON 解析失败：", e)
        return None
    if not (isinstance(j, dict) and "sites" in j):
        print("[VOD] 粘贴的 JSON 不含 sites 字段，跳过")
        return None
    os.makedirs(VOD_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(VOD_DIR, "custom_{}.json".format(ts))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(j, f, ensure_ascii=False, indent=2)
    print("[VOD] 已保存配置内容 ->", os.path.relpath(path, BASE))
    return path


def push_vod_files():
    """把新保存的点播源配置先提交推送，否则其 GitHub raw 地址尚不可访问"""
    ident = ["-c", "user.name=openwrt-router", "-c", "user.email=router@local"]
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    subprocess.run(["git"] + ident + ["add", "inputs/vod"], cwd=BASE, check=False)
    r = subprocess.run(["git"] + ident + ["commit", "-m", "auto: 新增点播源配置"],
                       cwd=BASE, capture_output=True, text=True)
    if "nothing to commit" in (r.stdout + r.stderr):
        return
    p = subprocess.run(["git", "push"], cwd=BASE, capture_output=True, text=True, env=env)
    print("[VOD] 配置推送：" + ("成功" if p.returncode == 0 else "失败 " + (p.stderr or "")[:200]))


def collect_candidates(timeout=20):
    """返回候选条目 [(url, name, source_tag), ...]"""
    cands = []

    # ---- 输入口 A：多仓订阅地址 ----
    multi_urls = []
    # 扫描 inputs/ 下全部 .txt 文件（数量不限、文件名随意，避免改名后输入口失效）
    if os.path.isdir(INPUTS_DIR):
        for fn in sorted(os.listdir(INPUTS_DIR)):
            if not fn.lower().endswith(".txt"):
                continue
            p = os.path.join(INPUTS_DIR, fn)
            if not os.path.isfile(p):
                continue
            with open(p, encoding="utf-8-sig") as f:
                for line in f:
                    s = line.strip()
                    if s and not s.startswith("#"):
                        multi_urls.append(s)
    env_multi = os.environ.get("MULTI_WAREHOUSE_URL", "").strip()
    if env_multi:
        for s in re.split(r"[\s,;，；]+", env_multi):
            s = s.strip()
            if s:
                multi_urls.append(s)
    multi_urls = list(dict.fromkeys(multi_urls))

    for u in multi_urls:
        items = _expand_multi(u, timeout)
        print("[多仓] {} -> 展开 {} 条单仓配置".format(u, len(items)))
        for i, (cu, cn) in enumerate(items, 1):
            cu = _local_cai_map(cu)
            name = cn or "多仓·{}#{}".format(urllib.parse.urlsplit(u).netloc, i)
            cands.append((cu, name, "多仓"))

    # ---- 输入口 B：点播源 JSON 配置内容 ----
    # 网页输入已在 main() 中保存并先行推送，这里扫描目录里的 .json / .txt
    raw_base = _github_raw_base()
    if raw_base and os.path.isdir(VOD_DIR):
        for fn in sorted(os.listdir(VOD_DIR)):
            if not fn.lower().endswith((".json", ".txt")):
                continue
            p = os.path.join(VOD_DIR, fn)
            try:
                with open(p, encoding="utf-8-sig") as f:
                    j = PS.loose_json(f.read())
                if not (isinstance(j, dict) and "sites" in j):
                    print("[VOD] {} 不含 sites 或解析失败，跳过".format(fn))
                    continue
            except Exception as e:
                print("[VOD] {} 解析失败：{}".format(fn, e))
                continue
            rel = "inputs/vod/" + fn
            url = raw_base + urllib.parse.quote(rel)
            stem = os.path.splitext(fn)[0]
            cands.append((url, "点播源·" + stem, "点播源JSON"))
    elif os.path.isdir(VOD_DIR) and any(f.lower().endswith((".json", ".txt")) for f in os.listdir(VOD_DIR)):
        print("[VOD] 未检测到 GitHub 仓库信息（GITHUB_REPOSITORY / GITHUB_REF_NAME），"
              "无法构造 raw 地址，跳过点播源代码输入口")

    # 去重（按 url 完全一致）
    seen = set()
    uniq = []
    for url, name, tag in cands:
        url = _mirror_map(url)
        if url not in seen:
            seen.add(url)
            uniq.append((url, name, tag))
    return uniq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--samples", type=int, default=3, help="每条新增源采样次数")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--full-sort", action="store_true", help="合并后再跑一遍 speed_sort.py 全量重排")
    args = ap.parse_args()

    # 网页粘贴的点播源 JSON：先落盘并推送，使 raw 地址可被访问与测速
    env_vod = os.environ.get("VOD_JSON", "").strip()
    if env_vod and not args.dry_run:
        if save_vod_json_input(env_vod):
            push_vod_files()

    with open(MAIN, encoding="utf-8-sig") as f:
        items = json.load(f)["urls"]
    existing = {x["url"] for x in items}

    cands = collect_candidates(args.timeout)
    if not cands:
        print("[输入] 两个输入口均无候选地址，无需合并。")
        return 0

    new = [(u, n, t) for u, n, t in cands if u not in existing]
    print("[输入] 候选 {} 条，其中已存在 {} 条，需测速新增 {} 条".format(
        len(cands), len(cands) - len(new), len(new)))
    if not new:
        return 0

    print("[测速] 开始逐条校验并测量（并发 {}，每条 {} 次采样）...".format(
        min(8, len(new)), args.samples))
    results = []
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(new))) as ex:
        for (u, n, t), r in zip(new, ex.map(
                lambda x: SS.measure({"url": x[0], "name": x[1]}, args.timeout, args.samples), new)):
            r["source"] = t
            r["sec"] = SS.median(r["samples"])
            r["ok"] = bool(r["samples"])
            results.append(r)

    good = [r for r in results if r["ok"]]
    bad = [r for r in results if not r["ok"]]
    for r in bad:
        print("  丢弃 [{}] {}  [{}]".format(r["source"], r["name"], r["why"] or "超时"))
    print("[测速] 通过 {} 条，丢弃 {} 条".format(len(good), len(bad)))
    if not good:
        return 0

    good.sort(key=lambda r: (r["sec"], max(r["samples"]) if r["samples"] else 0))
    print("[测速] 新增源按耗时升序：")
    for r in good:
        print("  {:>6.2f}s  [{}]  {}".format(r["sec"], r["source"], r["name"]))

    added = [{"name": r["name"], "url": r["url"]} for r in good]
    merged = {"urls": items + added}
    print("[合并] 主清单 {} -> {} 条".format(len(items), len(merged["urls"])))

    if not args.dry_run:
        for p in (MAIN, ALIAS):
            with open(p, "w", encoding="utf-8") as f:
                json.dump(merged, f, ensure_ascii=False, indent=2)
        print("[合并] 已写回两份清单")

    if args.full_sort and not args.dry_run:
        print("[排序] 执行 speed_sort.py 全量重排...")
        rc = subprocess.run([sys.executable, os.path.join(BASE, "speed_sort.py")]).returncode
        if rc != 0:
            print("[排序] speed_sort.py 返回", rc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
