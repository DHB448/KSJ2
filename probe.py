#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
影视仓 / TVBox 测速聚合器 v3

数据来源分两档，多仓、单仓可以混着填，程序自动识别：
  sources.json  主力档 → 输出 channels.json
  pool.json     备选池 → 输出 channels_pool.json
  1. 单仓地址  → 直接测速
  2. 多仓地址  → 展开成它下面的所有单仓，逐个测速
  3. 两档合并去重后统一测 N 轮，各自按「速度（稳定性修正）× 播放系数」排序
  4. 同一地址连续 4 次探测失败 / 没有点播站点 → 自动从所属档位里删除

用法:
  python probe.py                       # 每源测 3 轮
  python probe.py --rounds 5            # 测得更稳，耗时更长
  python probe.py --limit 5             # 只测前 5 个地址，快速自检
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import re
import ssl
import statistics
import sys
import time
import urllib.parse
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAW_BASE = "https://raw.githubusercontent.com/DHB448/KSJ2/main/"
SOURCES_URL = RAW_BASE + "sources.json"   # 主力清单：你手动挑的
POOL_URL = RAW_BASE + "pool.json"         # 备选池：批量粘贴累积的
BLOCKED_URL = RAW_BASE + "blocked.json"   # 黑名单
FAILS_URL = RAW_BASE + "fails.json"       # 失败计数（连续 4 次才删）
PIN_URL = RAW_BASE + "pinned.json"        # 永不删除名单（失败多少次都留着）

PROXY_CANDIDATES = [
    "https://gh-proxy.org/",
    "https://gh-proxy.com/",
    "https://ghfast.top/",
]
# 清单里常见、已经写死的加速前缀：失败时换一个再试，避免"代理不通"被当成"源失效"
KNOWN_PROXIES = [
    "https://gh-proxy.org/",
    "https://gh-proxy.com/",
    "https://ghfast.top/",
    "https://ghproxy.net/",
    "https://mirror.ghproxy.com/",
    "https://gh.llkk.cc/",
    "https://cdn.jsdelivr.net/",
]
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "*/*",
}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

CONFIG_TIMEOUT = 15
CONFIG_WORKERS = 24
REPO_WORKERS = 12
ROUND_GAP = 0.3
MIN_SITES = 5          # 一个配置至少要有几个点播站点才算可用
DELETE_AFTER = 4       # 连续失败几次才从清单里删掉（宽容一点，避免一次网络抽风误删）
PLAY_WORD = "庆余年"    # 播放抽测用的搜索词
PLAY_TIMEOUT = 6       # 播放抽测单项超时
PLAY_SITES = 2         # 每个配置抽测几个站点
PLAY_WORKERS = 8
GH_HOSTS = ("raw.githubusercontent.com", "github.com", "gist.githubusercontent.com")
PROXIES = []


# ---------------------------------------------------------------- HTTP
def pct(url):
    """中文/空格转 %XX，域名转 IDNA，否则 urllib 报 UnicodeEncodeError"""
    try:
        url.encode("ascii")
        return url
    except UnicodeEncodeError:
        pass
    sp = urllib.parse.urlsplit(url)
    netloc = sp.netloc
    try:
        netloc.encode("ascii")
    except UnicodeEncodeError:
        userinfo, _, hostport = netloc.rpartition("@")
        host, _, port = hostport.partition(":")
        try:
            host = host.encode("idna").decode("ascii")
        except Exception:
            host = urllib.parse.quote(host, safe=".-")
        netloc = (userinfo + "@" if userinfo else "") + host + (":" + port if port else "")
    return urllib.parse.urlunsplit((
        sp.scheme, netloc,
        urllib.parse.quote(sp.path, safe="/%:@!$&'()*+,;=~"),
        urllib.parse.quote(sp.query, safe="=&%:/?@!$'()*+,;~"),
        urllib.parse.quote(sp.fragment, safe="/?&=%"),
    ))


def http_get(url, timeout=CONFIG_TIMEOUT):
    req = urllib.request.Request(pct(url), headers=UA)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read(), time.time() - t0, r.status


def pick_proxies():
    res = []
    for p in PROXY_CANDIDATES:
        try:
            body, dt, code = http_get(p + SOURCES_URL, timeout=25)
            if 200 <= code < 300 and body:
                res.append((dt, p))
        except Exception:
            pass
    res.sort()
    for dt, p in res:
        print(f"[代理] {p}  {dt:.2f}s")
    return [p for _, p in res]


def delivery_url(url, proxy):
    u = (url or "").strip()
    if not u.startswith("http") or u.count("http") > 1:
        return u
    host = urllib.parse.urlparse(u).netloc.lower()
    if host in GH_HOSTS and proxy:
        return proxy + u
    return u


def strip_proxy(url):
    """去掉地址前面写死的加速前缀，拿到原始地址"""
    u = (url or "").strip()
    for p in KNOWN_PROXIES:
        if u.startswith(p):
            rest = u[len(p):]
            if rest.startswith("http"):
                return rest
            if rest.startswith("raw.") or rest.startswith("github") or rest.startswith("gist."):
                return "https://" + rest
    m = re.match(r"^https?://[^/]+/((?:raw\.githubusercontent\.com|github\.com|gist\.githubusercontent\.com)/.*)$", u)
    if m:
        return "https://" + m.group(1)
    return u


def proxy_variants(url):
    """同一个源换不同加速前缀的候选地址：原地址排第一，其余备用"""
    base = strip_proxy(url)
    out = [(url or "").strip()]
    if base != (url or "").strip():
        order = (PROXIES or PROXY_CANDIDATES) + KNOWN_PROXIES
        for p in order:
            v = p + base
            if v not in out:
                out.append(v)
        if base not in out:
            out.append(base)
    return [u for u in out if u]


def origin_key(url):
    u = (url or "").strip()
    for h in ("raw.githubusercontent.com", "github.com", "gist.githubusercontent.com"):
        i = u.find(h + "/")
        if i >= 0:
            return "gh:" + u[i:]
    for h in ("gitlab.com", "gitee.com", "jsdelivr.net", "jihulab.com"):
        i = u.find(h + "/")
        if i >= 0:
            return "sv:" + u[i:]
    return u


# ---------------------------------------------------------------- 解析
def drop_comments(text):
    """去掉 // 和 /* */ 注释（不碰字符串里的 //）"""
    s = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    out = []
    for line in s.splitlines():
        i, inq, esc = 0, False, False
        while i < len(line):
            ch = line[i]
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                inq = not inq
            elif not inq and ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                line = line[:i]
                break
            i += 1
        out.append(line)
    return "\n".join(out)


def load_json(body):
    """宽容解析：BOM / 注释 / 行尾多余逗号 / 字符串里裸换行 都能吃下去"""
    if not body:
        return None
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            txt = body.decode(enc)
        except Exception:
            continue
        for cand in (txt, drop_comments(txt)):
            for t in (cand, re.sub(r",\s*([}\]])", r"\1", cand)):
                try:
                    obj = json.loads(t, strict=False)
                    if isinstance(obj, (dict, list)):
                        return obj
                except Exception:
                    continue
        return None
    return None


def walk_entries(node, origin, out):
    if isinstance(node, dict):
        u = node.get("url")
        n = node.get("name") or node.get("title") or ""
        if isinstance(u, str) and u.startswith("http"):
            out.append({"url": u, "name": str(n).strip() or u.rsplit("/", 1)[-1], "origin": origin})
        for k, v in node.items():
            if k in ("url", "name", "title", "api"):
                continue
            walk_entries(v, origin, out)
    elif isinstance(node, list):
        for v in node:
            walk_entries(v, origin, out)


VOD_TYPES = {"0", "1", "3"}


def is_cms_api(u):
    """能不能当采集接口测：js/jar 这类是 spider 资源，不是 CMS 接口"""
    low = u.lower().split("?")[0]
    if low.endswith((".js", ".mjs", ".jar", ".css", ".txt", ".json", ".html")):
        return False
    return ("api" in low) or ("vod" in low)


def analyse_sites(cfg):
    """返回 (点播站点数, 可抽测的接口列表)
    type 0/1/3 都算点播站点；接口只收 http 地址（csp_/相对路径没法直接测）"""
    sites = cfg.get("sites") if isinstance(cfg, dict) else None
    if not isinstance(sites, list):
        return 0, []
    total, apis = 0, []
    for s in sites:
        if not isinstance(s, dict):
            continue
        t = str(s.get("type", "")).strip()
        api = s.get("api") or ""
        if t in VOD_TYPES and isinstance(api, str) and api.strip():
            total += 1
            if api.startswith("http") and len(apis) < 4 and is_cms_api(api):
                apis.append({"url": api.strip(), "name": str(s.get("name") or s.get("key") or "")[:16],
                             "type": t})
    # type 1（CMS 采集接口）最能代表"能播"，排前面
    apis.sort(key=lambda x: 0 if x["type"] == "1" else 1)
    return total, apis


def load_list(remote_url, local_name, proxy):
    """读 sources.json / blocked.json：优先读远端（网页上改就行），远端不可用才用本地副本
    返回 (列表, 是否成功读到远端)"""
    raw, fetched = [], False
    try:
        body, _, _ = http_get(delivery_url(remote_url, proxy), timeout=20)
        j = load_json(body)
        if isinstance(j, dict):
            raw = j.get("urls") or []
            fetched = True
    except Exception:
        fetched = False
    if not fetched:
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), local_name)
        if os.path.isfile(here):
            try:
                with open(here, "r", encoding="utf-8-sig") as f:
                    raw = (load_json(f.read().encode("utf-8")) or {}).get("urls") or []
            except Exception:
                raw = []
    out = []
    for it in raw:
        if isinstance(it, dict) and isinstance(it.get("url"), str) and it["url"].startswith("http"):
            out.append({"url": it["url"].strip(), "name": (it.get("name") or "").strip()})
        elif isinstance(it, str) and it.startswith("http"):
            out.append({"url": it.strip(), "name": ""})
    return out, fetched


def load_pins(proxy):
    """读永不删除名单：pinned.json 里的 match 是地址片段，命中就永不删"""
    pins = []
    raw = None
    try:
        body, _, _ = http_get(delivery_url(PIN_URL, proxy), timeout=20)
        raw = load_json(body)
    except Exception:
        raw = None
    if raw is None:
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pinned.json")
        if os.path.isfile(here):
            try:
                with open(here, "r", encoding="utf-8-sig") as f:
                    raw = load_json(f.read().encode("utf-8"))
            except Exception:
                raw = None
    if isinstance(raw, dict):
        for it in (raw.get("pins") or []):
            if isinstance(it, dict):
                m = (it.get("match") or it.get("url") or "").strip()
                if m:
                    pins.append(m.lower())
            elif isinstance(it, str) and it.strip():
                pins.append(it.strip().lower())
    return pins


def is_pinned(url, pins):
    if not pins:
        return False
    u = strip_proxy(url).lower()
    raw = (url or "").lower()
    for p in pins:
        if p in u or p in raw:
            return True
    return False


def write_sources(items, path="sources.json"):
    """写成一行一个条目，方便在网页上肉眼编辑"""
    lines = ["{", '  "urls": [']
    for i, it in enumerate(items):
        s = json.dumps({"url": it.get("url", ""), "name": it.get("name", "")}, ensure_ascii=False)
        lines.append("    " + s + ("," if i < len(items) - 1 else ""))
    lines += ["  ]", "}"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def pick_play_url(j):
    """从 CMS 接口返回里取一条真实播放地址"""
    lst = j.get("list") if isinstance(j, dict) else None
    if not isinstance(lst, list):
        return None
    for v in lst:
        if not isinstance(v, dict):
            continue
        pu = v.get("vod_play_url") or ""
        for part in str(pu).split("#"):
            seg = part.split("$")
            if len(seg) >= 2:
                u = seg[-1].strip()
                if u.startswith("http"):
                    return u
    return None


def play_probe(api):
    """抽测一个站点：接口能不能通、能不能搜到片、播放地址首字节多久
    依次试 detail 搜索 / videolist 搜索 / 最新列表，哪种返回带播放地址就用哪种
    返回 (状态, 接口耗时 ms, 起播耗时 ms)，状态: play / noplay / unreach"""
    sep = "&" if "?" in api else "?"
    tries = [
        "ac=detail&wd=" + urllib.parse.quote(PLAY_WORD),
        "ac=videolist&wd=" + urllib.parse.quote(PLAY_WORD),
        "ac=videolist&pg=1",
    ]
    api_ms = None
    for tail in tries:
        try:
            body, dt, code = http_get(api + sep + tail, timeout=PLAY_TIMEOUT)
        except Exception:
            continue
        if not (200 <= code < 300) or not body:
            continue
        ms = int(dt * 1000)
        api_ms = ms if api_ms is None else min(api_ms, ms)
        pu = None
        try:
            j = load_json(body)
            if j is not None:
                pu = pick_play_url(j)
        except Exception:
            pu = None
        if not pu:      # XML 接口（at/xml）或纯文本，直接从正文里捞 m3u8/mp4
            m = re.search(r"""https?://[^\s"'<>\\)]+?\.(?:m3u8|mp4)[^\s"'<>\\)]*""",
                          body.decode("utf-8", "replace"))
            pu = m.group(0) if m else None
        if not pu:
            continue
        try:
            req = urllib.request.Request(pct(pu), headers=dict(UA, Range="bytes=0-2047"))
            t1 = time.time()
            with urllib.request.urlopen(req, timeout=PLAY_TIMEOUT, context=CTX) as r:
                r.read(1024)
            return "play", api_ms, int((time.time() - t1) * 1000)
        except Exception:
            continue
    if api_ms is None:
        return "unreach", None, None
    return "noplay", api_ms, None


def spider_probe(url):
    """配置里自带的 spider（jar/js）能不能快速下下来——TVBox 每次冷启动都要加载它"""
    if not isinstance(url, str) or not url.startswith("http"):
        return None
    try:
        body, dt, code = http_get(url, timeout=PLAY_TIMEOUT)
        if 200 <= code < 300 and body:
            return int(dt * 1000)
    except Exception:
        return None
    return None


def play_test(cand, workers=1):
    """抽测一个配置：最多 3 个接口 + 1 个 spider 资源
    可达但播不出才算真不可用；整段网络不通只记"不可测"，不惩罚"""
    apis = [a for a in (cand.get("apis") or []) if isinstance(a, dict)][:PLAY_SITES]
    res = [play_probe(a["url"]) for a in apis] if apis else []
    reach = [r for r in res if r[0] != "unreach"]
    play = [r for r in res if r[0] == "play"]
    cand["play_tested"] = len(res)
    cand["play_reach"] = len(reach)
    cand["play_ok"] = len(play)
    cand["play_ratio"] = (len(play) / float(len(reach))) if reach else None
    cand["play_ms"] = min([r[2] for r in play if r[2]] or [None]) if play else None
    cand["api_ms"] = min([r[1] for r in res if r[1]] or [None])
    cand["spider_ms"] = spider_probe(cand.get("spider"))
    return cand


def is_blocked(cand, blocked):
    if not blocked:
        return False
    ck, cu, cn = cand.get("key", ""), cand.get("url", ""), (cand.get("name") or "")
    for b in blocked:
        if ck and origin_key(b["url"]) == ck:
            return True
        if b["url"] and b["url"] in cu:
            return True
        if b["name"] and len(b["name"]) >= 2 and (b["name"] in cn or cn in b["name"]):
            return True
    return False


# ---------------------------------------------------------------- 抓取 / 测速
def fetch_repo(item):
    raw = item["url"].strip()
    cands = []
    if raw.count("http") > 1:  # 已经带加速前缀：先用原样，失败再换别的前缀
        cands = proxy_variants(raw)
    else:
        for i in range(max(1, len(PROXIES))):
            cands.append(delivery_url(raw, PROXIES[i] if i < len(PROXIES) else ""))
        cands = list(dict.fromkeys(cands))
    err = "no-proxy"
    for u in cands:
        for _ in range(2):
            try:
                body, dt, code = http_get(u, timeout=20)
                if not (200 <= code < 300) or not body:
                    err = f"HTTP {code}"
                    continue
                j = load_json(body)
                if j is None:
                    err = "非 JSON（可能是网页或加密内容）"
                    continue
                return item, u, j, dt, None
            except Exception as e:
                err = type(e).__name__
    return item, cands[0] if cands else raw, None, None, err


def probe_source(src):
    """识别一个清单地址：单仓 / 多仓 / 打不开"""
    item, used, j, dt, err = fetch_repo(src)
    fixed = dict(src)
    fixed["orig"] = src["url"]                 # 清单里的原样地址，用于失败计数配对
    if j is not None and used and used != src["url"]:
        fixed["url"] = used                    # 换了前缀才通的，后面都用能通的那个
        fixed["switched"] = True
    res = {"src": fixed, "kind": "fail", "err": err, "subs": [], "sites": 0}
    if j is None:
        return res
    sites, apis = analyse_sites(j)
    is_multi = isinstance(j, dict) and isinstance(j.get("urls"), list) and any(
        isinstance(x, dict) and str(x.get("url", "")).startswith("http") for x in j["urls"])
    # TVBox 多仓的规范写法就是顶层 urls，优先级高于 sites
    if is_multi:
        hit = []
        walk_entries(j, fixed["name"] or "多仓", hit)
        subs = [h for h in hit if h["url"].strip() != fixed["url"].strip()]
        if subs:
            res.update(kind="multi", sites=sites, err="", subs=subs)
            return res
    if sites >= MIN_SITES:
        res.update(kind="single", sites=sites, err="",
                   subs=[{"url": fixed["url"], "name": fixed["name"] or "单仓",
                          "sites": sites, "apis": apis}])
        return res
    hit = []
    walk_entries(j, fixed["name"] or "多仓", hit)
    subs = [h for h in hit if h["url"].strip() != fixed["url"].strip()]
    if subs:
        res.update(kind="multi", sites=sites, err="", subs=subs)
        return res
    res.update(kind="empty", err=f"点播站点仅 {sites} 个、没有子仓")
    return res


def rescue_source(url, tries=4):
    """判失败之前，把加速前缀换一轮再确认一次——只有全都不通才算真失败"""
    for u in proxy_variants(url)[:tries]:
        try:
            body, dt, code = http_get(u, timeout=12)
        except Exception:
            continue
        if not (200 <= code < 300) or not body:
            continue
        j = load_json(body)
        if j is None:
            continue
        sites, _ = analyse_sites(j)
        multi = isinstance(j, dict) and isinstance(j.get("urls"), list) and any(
            isinstance(x, dict) and str(x.get("url", "")).startswith("http") for x in j["urls"])
        if sites >= MIN_SITES or multi:
            return u
    return None


def measure_once(url, timeout=CONFIG_TIMEOUT):
    try:
        body, dt, code = http_get(url, timeout=timeout)
    except Exception as e:
        return {"ok": False, "err": type(e).__name__}
    if not (200 <= code < 300) or not body:
        return {"ok": False, "err": f"HTTP {code}"}
    kb = len(body) / 1024.0
    return {"ok": True, "body": body, "kb": kb, "sec": dt, "kbps": (kb / dt) if dt > 0 else 0.0}


def first_round(cand):
    r = measure_once(cand["url"])
    if not r["ok"]:      # 当前前缀不通，换一个前缀再试，通了就用能通的那个
        for alt in proxy_variants(cand["url"])[1:4]:
            rr = measure_once(alt)
            if rr["ok"]:
                cand["url"] = alt
                cand["key"] = origin_key(alt)
                cand["switched"] = True
                r = rr
                break
    if not r["ok"]:
        cand.update(ok=False, err=r["err"], kbps=0.0, speeds=[])
        return cand
    cfg = load_json(r["body"])
    if cfg is None:
        cand.update(ok=False, err="非 JSON", kbps=r["kbps"], speeds=[])
        return cand
    sites, apis = analyse_sites(cfg)
    cand.update(ok=sites >= MIN_SITES, sites=sites, apis=apis, kb=r["kb"], sec=r["sec"],
                kbps=r["kbps"], speeds=[r["kbps"]], misses=0, err="",
                spider=(cfg.get("spider") if isinstance(cfg, dict) else None))
    if sites < MIN_SITES:
        cand["err"] = f"点播站点仅 {sites} 个"
    return cand


def more_rounds(cand, extra, gap=ROUND_GAP):
    for _ in range(extra):
        time.sleep(gap)
        r = measure_once(cand["url"])
        if r["ok"]:
            cand["speeds"].append(r["kbps"])
        else:
            cand["misses"] = cand.get("misses", 0) + 1
    return cand


def finalize(cand, rounds):
    sp = cand.get("speeds") or []
    if not sp:
        cand.update(avg=0.0, med=0.0, stab=0.0, sr=0.0, score=0.0)
        return cand
    med = statistics.median(sp)
    avg = statistics.mean(sp)
    stab = min(1.0, min(sp) / med) if med > 0 else 0.0
    sr = len(sp) / float(rounds)
    cand.update(avg=round(avg, 1), med=round(med, 1), stab=round(stab, 2), sr=round(sr, 2),
                score=round(med * (0.5 + 0.5 * stab) * (0.5 + 0.5 * sr), 1))
    return cand


def api_alive_removed():
    return "-"


# ---------------------------------------------------------------- 主流程
def main():
    global PROXIES
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=3, help="每个源测几轮，用于算稳定性")
    ap.add_argument("--out", default="channels.json")
    ap.add_argument("--pool-out", default="channels_pool.json", help="备选池的输出文件")
    ap.add_argument("--report", default="report.md")
    ap.add_argument("--limit", type=int, default=0, help="只测清单里前 N 个地址，用于快速自检")
    ap.add_argument("--no-delete", action="store_true",
                    help="只测速不改清单（云端跑时用，避免机房网络误删国内源）")
    args = ap.parse_args()
    no_delete = args.no_delete or os.environ.get("PROBE_NO_DELETE") == "1"

    t_start = time.time()
    PROXIES = pick_proxies()
    proxy = PROXIES[0] if PROXIES else ""

    sources, src_ok = load_list(SOURCES_URL, "sources.json", proxy)
    pool, pool_ok = load_list(POOL_URL, "pool.json", proxy)
    for s in sources:
        s["group"] = "main"
    for s in pool:
        s["group"] = "pool"
    all_src = sources + pool
    blocked, _ = load_list(BLOCKED_URL, "blocked.json", proxy)
    pins = load_pins(proxy)
    fail_raw, fail_ok = [], False
    try:
        body, _, _ = http_get(delivery_url(FAILS_URL, proxy), timeout=20)
        fail_obj = load_json(body) or {}
        fail_ok = True
    except Exception:
        fail_obj = {}
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fails.json")
        if os.path.isfile(here):
            try:
                with open(here, "r", encoding="utf-8-sig") as f:
                    fail_obj = load_json(f.read().encode("utf-8")) or {}
            except Exception:
                fail_obj = {}
    fails = fail_obj.get("counts") if isinstance(fail_obj.get("counts"), dict) else {}
    print(f"[1/6] 主力 {len(sources)} 条 + 备选池 {len(pool)} 条；黑名单 {len(blocked)} 条；失败记录 {len(fails)} 条")

    if args.limit:
        all_src = all_src[: args.limit]
        print(f"      --limit 生效，只测前 {len(all_src)} 个地址")

    # [2] 识别 + 展开
    infos = []
    with cf.ThreadPoolExecutor(REPO_WORKERS) as ex:
        for r in ex.map(probe_source, all_src):
            infos.append(r)
            tag = {"single": "单仓", "multi": f"多仓/{len(r['subs'])}子仓", "empty": "无可用站点", "fail": "打不开"}[r["kind"]]
            grp = "主力" if r["src"].get("group") == "main" else "备选"
            print(f"     [{grp}/{tag}] {r['src']['name'] or r['src']['url'][:50]}  {r['err']}")

    subs_all = []
    for r in infos:
        for s in r["subs"]:
            subs_all.append({"url": s["url"], "name": s.get("name") or "",
                             "sites": s.get("sites", 0), "apis": s.get("apis") or [],
                             "src": r["src"]["url"], "src_name": r["src"]["name"],
                             "group": r["src"].get("group", "main")})
    # 去重（同一真实地址只留一条），主力优先保留
    subs_all.sort(key=lambda x: 0 if x.get("group") == "main" else 1)
    seen, cands = set(), []
    for s in subs_all:
        u = delivery_url(s["url"], proxy)
        if u in seen:
            continue
        seen.add(u)
        cands.append({"url": u, "key": origin_key(u), "name": (s["name"] or "").strip(),
                      "origin": s["src_name"] or "清单", "src": s["src"],
                      "sites": s["sites"], "apis": s["apis"],
                      "group": s.get("group", "main")})
    if blocked:
        before = len(cands)
        cands = [c for c in cands if not is_blocked(c, blocked)]
        print(f"[黑名单] 剔除 {before - len(cands)} 条")
    print(f"[3/6] 展开后待测 {len(cands)} 条点播源")

    # [4] 第一轮
    done, results = 0, []
    with cf.ThreadPoolExecutor(CONFIG_WORKERS) as ex:
        futs = [ex.submit(first_round, c) for c in cands]
        for f in cf.as_completed(futs):
            results.append(f.result())
            done += 1
            if done % 30 == 0:
                print(f"    进度 {done}/{len(cands)}  可用 {sum(1 for r in results if r.get('ok'))}")
    alive = [r for r in results if r.get("ok")]
    errs = collections.Counter(r.get("err") or "" for r in results if not r.get("ok"))
    print(f"[5/6] 第一轮可用 {len(alive)} / {len(cands)}  失败原因: {dict(errs.most_common(4))}")

    # [5] 多轮测速（来源已经很小，全部测）
    if args.rounds > 1 and alive:
        print(f"     多轮测速 {len(alive)} 条 × {args.rounds} 轮")
        with cf.ThreadPoolExecutor(16) as ex:
            list(ex.map(lambda c: more_rounds(c, args.rounds - 1), alive))
    for r in alive:
        finalize(r, args.rounds)

    # 播放抽测：真能不能播、起播要几秒
    if alive:
        print(f"     播放抽测 {len(alive)} 个源 × 最多 {PLAY_SITES} 个站点")
        with cf.ThreadPoolExecutor(PLAY_WORKERS) as ex:
            list(ex.map(play_test, alive))
        for r in alive:
            p = r.get("play_ratio")
            mult = 0.85 if p is None else (0.7 + 0.3 * p)
            r["play_mult"] = round(mult, 2)
            r["score"] = round(r["score"] * mult, 1)

    ranked = sorted(alive, key=lambda r: (-r["score"], r.get("play_ms") or 9e9))
    ranked_main = [r for r in ranked if r.get("group") == "main"]
    ranked_pool = [r for r in ranked if r.get("group") != "main"]

    # 每个清单地址本轮的成功/失败，用于计数与自动删除
    # 用真实地址（origin_key）判断，避免同一个仓既被清单直接收录、又是别的多仓子项时被误判为失败
    alive_keys = {r["key"] for r in alive}
    ok_src = set()
    for info in infos:
        keys = [origin_key(delivery_url(s["url"], proxy)) for s in info["subs"]]
        if any(k in alive_keys for k in keys):
            ok_src.add(info["src"].get("orig") or info["src"]["url"])

    # 清单里写死的加速前缀可能只是那个前缀挂了：换一圈前缀再确认，全都不通才算失败
    rescued = {}
    for s in all_src:
        if s["url"] in ok_src:
            continue
        good = rescue_source(s["url"])
        if good:
            ok_src.add(s["url"])
            rescued[s["url"]] = good

    # 本轮换了前缀才通的地址，清单里也顺手改成能通的那个
    fixmap = {}
    for info in infos:
        orig = info["src"].get("orig")
        if info["src"].get("switched") and orig and orig != info["src"]["url"]:
            fixmap[orig] = info["src"]["url"]

    removed = []
    pinned_fail = []
    new_sources, new_pool = [], []
    for lst, out_list in ((sources, new_sources), (pool, new_pool)):
        for s in lst:
            u = s["url"]
            if u in ok_src:
                fails.pop(u, None)
                item = {"url": fixmap.get(u, u), "name": s.get("name", "")}
                out_list.append(item)
                if item["url"] != u:
                    fails.pop(item["url"], None)
                continue
            n = int(fails.get(u, 0)) + 1
            if n >= DELETE_AFTER and not no_delete:
                if is_pinned(u, pins):
                    # 永不删除名单里的地址：失败也留着，计数封顶不无限涨
                    fails[u] = DELETE_AFTER
                    pinned_fail.append((s, n))
                    out_list.append({"url": fixmap.get(u, u), "name": s.get("name", "")})
                    continue
                fails[u] = n
                removed.append((s, n))
                continue
            fails[u] = n
            out_list.append({"url": u, "name": s.get("name", "")})
    if no_delete:
        fails = {}          # 云端跑不动清单，失败次数也不落盘

    # [6] 输出
    def clean_name(r):
        n = (r.get("name") or "").strip()
        if n.startswith("http") or len(n) < 2 or n.isdigit():
            n = (r.get("origin") or "").strip() or "仓库"
        return n[:26]

    def tag_group(items):
        used = set()
        for r in items:
            nm = clean_name(r)
            if nm in used:
                tail = r["url"].split("?")[0].rstrip("/").split("/")[-1]
                tail = tail[:-5] if tail.lower().endswith(".json") else tail
                tail = tail[:12] or "x"
                cand, k = f"{nm}·{tail}", 2
                while cand in used:
                    cand = f"{nm}·{tail}-{k}"
                    k += 1
                nm = cand
            used.add(nm)
            r["_label"] = f"{nm}|{r['med']:.0f}KB/s·稳{r['stab']*100:.0f}%"
        return items

    tag_group(ranked_main)
    tag_group(ranked_pool)

    def dump(path, items):
        out = {"urls": [{"url": pct(r["url"]), "name": r["_label"]} for r in items]}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)

    dump(args.out, ranked_main)
    if ranked_pool:
        dump(args.pool_out, ranked_pool)

    write_back = not no_delete and not args.limit
    if write_back:
        if src_ok:
            write_sources(new_sources, "sources.json")
        if pool_ok:
            write_sources(new_pool, "pool.json")
        # 已经不在任一清单里的地址，失败计数一并清掉
        keep = {s["url"] for s in new_sources} | {s["url"] for s in new_pool}
        fails = {k: v for k, v in fails.items() if k in keep}
        with open("fails.json", "w", encoding="utf-8") as f:
            json.dump({"counts": fails}, f, ensure_ascii=False, indent=2)

    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    L = [
        "# 影视仓点播源测速报告", "",
        f"- 生成时间: {ts}（耗时 {time.time()-t_start:.0f}s）",
        f"- 主力清单 sources.json: {len(sources)} 条 → 测到 {len(ranked_main)} 条（写入 channels.json）",
        f"- 备选池 pool.json: {len(pool)} 条 → 测到 {len(ranked_pool)} 条（写入 channels_pool.json）",
        f"- 合并去重后共测 {len(cands)} 条点播源，可用 {len(alive)} 条",
        f"- 每源测 {args.rounds} 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数",
        f"- 播放抽测：每个源挑最多 {PLAY_SITES} 个 http 接口，搜「{PLAY_WORD}」→ 取播放地址 → 试拉首字节",
        f"- 黑名单: {len(blocked)} 条；永不删除: {len(pins)} 条",
        "- 失败判定：换 gh-proxy.org / gh-proxy.com / ghfast.top 等前缀各试一次，全都不通才计 1 次失败",
    ]

    HEAD = ["| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |",
            "|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|"]

    def rows(items):
        out = []
        for i, r in enumerate(items, 1):
            reach = r.get("play_reach") or 0
            play = f"{r.get('play_ok',0)}/{reach}" if reach else "不可测"
            boot = f"{r['play_ms']/1000:.1f}s" if r.get("play_ms") else "—"
            spider = f"{r['spider_ms']}ms" if r.get("spider_ms") else "—"
            out.append(f"| {i} | {clean_name(r)} | {r['med']:.0f} KB/s | 稳{r['stab']*100:.0f}% | "
                       f"{r['sr']*100:.0f}% | {r.get('sites',0)} | {play} | {boot} | {spider} | "
                       f"{r.get('play_mult','-')} | {r['url'][:70]} |")
        return out

    L += ["", f"## 主力档（channels.json，{len(ranked_main)} 条）", ""]
    L += HEAD + rows(ranked_main) if ranked_main else ["（本轮主力清单没有测到可用源）"]
    L += ["", f"## 备选档（channels_pool.json，{len(ranked_pool)} 条）", ""]
    L += HEAD + rows(ranked_pool) if ranked_pool else ["（本轮备选池没有测到可用源）"]

    L += ["", "## 清单地址探测结果", "", "| 档位 | 地址 | 类型 | 结果 |", "|---|---|---|---|"]
    for r in infos:
        kind = {"single": "单仓", "multi": f"多仓（{len(r['subs'])} 子仓）",
                "empty": "无可用站点", "fail": "打不开"}[r["kind"]]
        orig = r["src"].get("orig") or r["src"]["url"]
        res = "正常" if orig in ok_src else (r["err"] or "全部子源不可用")
        grp = "主力" if r["src"].get("group") == "main" else "备选"
        L.append(f"| {grp} | {r['src']['name'] or '—'} | {kind} | {res} |")

    if removed:
        L += ["", f"## 本次自动删除（连续 {DELETE_AFTER} 次探测失败）", ""]
        for s, n in removed:
            grp = "主力" if s.get("group") == "main" else "备选"
            L.append(f"- [{grp}] {s['name'] or s['url']} —— 连续失败 {n} 次：{s['url']}")
    if pinned_fail:
        L += ["", "## 永不删除（已在 pinned.json，失败也不删）", ""]
        for s, n in pinned_fail:
            grp = "主力" if s.get("group") == "main" else "备选"
            L.append(f"- [{grp}] {s['name'] or s['url']} —— 已连续失败 {n} 次，按名单保留：{s['url']}")
    if rescued:
        L += ["", "## 换加速前缀后救回（本轮未参与排名，未计入失败）", ""]
        for u, good in rescued.items():
            L.append(f"- {u.split('/')[-1]} —— 原地址不通，换前缀后可用：{good[:80]}")
    if fixmap:
        L += ["", "## 清单地址已自动换成能通的加速前缀", ""]
        for old, new in fixmap.items():
            L.append(f"- {old[:70]}  →  {new[:70]}")
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump({"main": ranked_main, "pool": ranked_pool}, f, ensure_ascii=False, indent=1)

    print(f"[6/6] 输出 {args.out}（主力 {len(ranked_main)} 条）"
          + (f" / {args.pool_out}（备选 {len(ranked_pool)} 条）" if ranked_pool else "")
          + f" / {args.report}")
    for title, items in (("主力", ranked_main), ("备选", ranked_pool)):
        if not items:
            continue
        print(f"  --- {title} ---")
        for i, r in enumerate(items, 1):
            print(f"  {i:>2}. {r['med']:>6.0f}KB/s 稳{r['stab']*100:>3.0f}% 成功{r['sr']*100:>3.0f}%  "
                  f"{r['_label'][:40]}")
    if removed:
        print("自动删除:", ", ".join((s['name'] or s['url']) for s, _ in removed))


if __name__ == "__main__":
    main()