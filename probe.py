#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
影视仓 / TVBox 多仓测速聚合器

流程:
  1. 抓取 ShanguiL/tvbox-multi 的 upstreams.json (总仓库清单)
  2. 逐条抓取"多仓"(每个多仓里是一堆"单仓/点播源"配置地址)
  3. 对每个点播源: 实测下载速度 / 是否可解析 / 点播站点数量
  4. 对靠前的源再做一次真实接口连通性抽测 (?ac=detail&wd=...)
  5. 输出 top15 的影视仓多仓 JSON ({"urls":[{"url","name"}]})

用法: python probe.py [--top 15] [--out top15.json]
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

UPSTREAM_URL = "https://raw.githubusercontent.com/ShanguiL/tvbox-multi/refs/heads/main/upstreams.json"
# 预选仓清单：在 GitHub 上编辑这个文件即可固定保留自己想要的仓库
PINNED_URL = "https://raw.githubusercontent.com/DHB448/KSJ2/main/pinned.json"
# 黑名单：永久剔除的仓库写这里，以后每天生成都不会再出现
BLOCKED_URL = "https://raw.githubusercontent.com/DHB448/KSJ2/main/blocked.json"
PROXY_CANDIDATES = [
    "https://gh-proxy.org/",
    "https://gh-proxy.com/",
    "https://ghfast.top/",
]
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "*/*",
}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

CONFIG_TIMEOUT = 12
API_TIMEOUT = 10
CONFIG_WORKERS = 32
REPO_WORKERS = 16
GH_HOSTS = ("raw.githubusercontent.com", "github.com", "gist.githubusercontent.com")
PROXIES = []


# ---------------------------------------------------------------- HTTP
SAFE_CHARS = ":/?#[]@!$&'()*+,;=%~"


def pct(url):
    """把 URL 里的中文/空格转成 %XX，域名转 IDNA，否则 urllib 会抛 UnicodeEncodeError"""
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
        body = r.read()
        return body, time.time() - t0, r.status


def pick_proxies():
    """实测挑选 github raw 加速前缀，快的排前面"""
    res = []
    for p in PROXY_CANDIDATES:
        try:
            body, dt, code = http_get(p + UPSTREAM_URL, timeout=25)
            if 200 <= code < 300 and body:
                res.append((dt, p))
        except Exception:
            pass
    res.sort()
    for dt, p in res:
        print(f"[代理] {p}  {dt:.2f}s")
    return [p for _, p in res]


def delivery_url(url, proxy):
    """把 github raw 换成本机/播放器都能直连的地址；已经是代理地址的原样保留"""
    u = (url or "").strip()
    if not u.startswith("http") or u.count("http") > 1:
        return u
    host = urllib.parse.urlparse(u).netloc.lower()
    if host in GH_HOSTS and proxy:
        return proxy + u
    return u


def origin_key(url):
    """剥掉加速前缀，识别"同一个源"：以 github/gitlab 主路径为基准"""
    u = (url or "").strip()
    for h in ("raw.githubusercontent.com", "github.com", "gist.githubusercontent.com"):
        i = u.find(h + "/")
        if i >= 0:
            return "gh:" + u[i:]
    for h in ("gitlab.com", "gitee.com", "jsdelivr.net"):
        i = u.find(h + "/")
        if i >= 0:
            return "sv:" + u[i:]
    return u


# ---------------------------------------------------------------- 解析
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


def load_json(body):
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return json.loads(body.decode(enc))
        except Exception:
            continue
    return None


VOD_TYPES = {"0", "1", "3"}


def analyse_sites(cfg):
    sites = cfg.get("sites") if isinstance(cfg, dict) else None
    if not isinstance(sites, list):
        return 0, []
    total, apis = 0, []
    for s in sites:
        if not isinstance(s, dict):
            continue
        t = str(s.get("type", "")).strip()
        api = s.get("api") or ""
        if t in VOD_TYPES and isinstance(api, str) and api.startswith("http"):
            total += 1
            if len(apis) < 3:
                apis.append(api)
    return total, apis


# ---------------------------------------------------------------- 抓取
def fetch_repo(item):
    raw = item["url"]
    cands = [delivery_url(raw, PROXIES[i] if i < len(PROXIES) else "") for i in range(max(1, len(PROXIES)))]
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
                    err = "非 JSON"
                    return item, u, None, dt, err
                return item, u, j, dt, None
            except Exception as e:
                err = type(e).__name__
    return item, cands[0] if cands else raw, None, None, err


def test_config(cand):
    url = cand["url"]
    err, body, dt, code = "", None, 0.0, 0
    for attempt in range(2):
        try:
            body, dt, code = http_get(url, timeout=CONFIG_TIMEOUT)
            if 200 <= code < 300 and body:
                break
            err = f"HTTP {code}"
            body = None
        except Exception as e:
            err = type(e).__name__
            body = None
        if attempt == 0 and err in ("URLError", "timeout", "TimeoutError", "ConnectionResetError"):
            time.sleep(0.5)
    cand["err"] = err
    if not body:
        cand["ok"] = False
        return cand
    kb = len(body) / 1024.0
    cand.update(http=code, kb=round(kb, 1), sec=round(dt, 2), kbps=round(kb / dt, 1) if dt > 0 else 0.0)
    cfg = load_json(body)
    if cfg is None:
        cand.update(ok=False, err="非 JSON")
        return cand
    sites, apis = analyse_sites(cfg)
    cand["sites"] = sites
    cand["apis"] = apis
    cand["spider"] = bool(isinstance(cfg, dict) and cfg.get("spider"))
    if sites < 5:
        cand.update(ok=False, err=f"点播站点仅 {sites} 个")
        return cand
    cand.update(ok=True, err="")
    return cand


def test_api(api):
    """抽测接口是否真的能返回点播数据：先真实搜索，再退回列表接口"""
    sep = "&" if "?" in api else "?"
    probes = [f"{api}{sep}ac=detail&wd=%E5%BA%86%E4%BD%99%E5%B9%B4", f"{api}{sep}ac=list"]
    t0 = time.time()
    for url in probes:
        try:
            body, dt, code = http_get(url, timeout=API_TIMEOUT)
            txt = body[:800].decode("utf-8", "replace")
            if 200 <= code < 300 and ('"list"' in txt or '"class"' in txt):
                return True, round(time.time() - t0, 2)
        except Exception:
            pass
    return False, round(time.time() - t0, 2)


def deep_test(cand):
    apis = (cand.get("apis") or [])[:3]
    alive, lat = 0, []
    for a in apis:
        good, dt = test_api(a)
        if good:
            alive += 1
            lat.append(dt)
    cand["api_alive"] = alive
    cand["api_total"] = len(apis)
    cand["api_ratio"] = round(alive / len(apis), 2) if apis else 0.0
    cand["api_lat"] = round(sum(lat) / len(lat), 2) if alive else None
    return cand


def load_list(remote_url, local_name, proxy):
    """读 pinned.json / blocked.json：优先读远端(方便网页上改)，远端不可用时才用本地同名文件"""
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
    return out


def load_pinned(proxy):
    return load_list(PINNED_URL, "pinned.json", proxy)


def load_blocked(proxy):
    return load_list(BLOCKED_URL, "blocked.json", proxy)


def is_blocked(cand, blocked):
    """被拉黑的仓库：地址相同、真实地址相同、或名字命中，都算"""
    if not blocked:
        return False
    ck, cu, cn = cand.get("key", ""), cand.get("url", ""), (cand.get("name") or "")
    for b in blocked:
        bkey = origin_key(b["url"])
        if ck and bkey and ck == bkey:
            return True
        if b["url"] and b["url"] in cu:
            return True
        if b["name"] and (b["name"] in cn or cn in b["name"]) and len(b["name"]) >= 2:
            return True
    return False


# ---------------------------------------------------------------- 主流程
def main():
    global PROXIES
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--out", default="top15.json")
    ap.add_argument("--report", default="report.md")
    ap.add_argument("--deep", type=int, default=80)
    ap.add_argument("--limit", type=int, default=0, help="只测前 N 条源，用于快速自检")
    args = ap.parse_args()

    t_start = time.time()
    PROXIES = pick_proxies()
    proxy = PROXIES[0] if PROXIES else ""

    try:
        body, _, _ = http_get(delivery_url(UPSTREAM_URL, proxy), timeout=25)
        root = load_json(body)
    except Exception as e:
        print("抓取 upstreams.json 失败:", e)
        sys.exit(1)
    upstreams = root.get("upstreams") or []
    directs = root.get("directs") or []
    print(f"[1/5] 总清单: {len(upstreams)} 个多仓, {len(directs)} 个直连单仓")

    entries, okn, fails = [], 0, collections.Counter()
    with cf.ThreadPoolExecutor(REPO_WORKERS) as ex:
        futs = [ex.submit(fetch_repo, it) for it in upstreams]
        for f in cf.as_completed(futs):
            item, url, j, dt, err = f.result()
            if j is None:
                fails[err] += 1
                continue
            okn += 1
            hit = []
            walk_entries(j, item["name"], hit)
            entries.extend(hit)
    print(f"[2/5] 多仓解析: 成功 {okn} / 失败 {len(upstreams)-okn}  {dict(fails)}")
    print(f"      挖到 {len(entries)} 条源")

    for it in directs:
        entries.append({"url": it["url"], "name": it.get("name") or "", "origin": "直连单仓"})

    # 去重：按真实地址(剥掉加速前缀)识别同一源，同一源下保留速度最快的那条线路
    seen_url, cands = set(), []
    for e in entries:
        u = delivery_url(e["url"], proxy)
        if u in seen_url:
            continue
        seen_url.add(u)
        cands.append({"url": u, "key": origin_key(u),
                      "name": (e["name"] or "").strip() or origin_key(u).rsplit("/", 1)[-1],
                      "origin": e["origin"]})
    blocked = load_blocked(proxy)
    if blocked:
        before = len(cands)
        cands = [c for c in cands if not is_blocked(c, blocked)]
        print(f"[黑名单] {len(blocked)} 条规则，本次剔除候选 {before - len(cands)} 条")

    print(f"[3/5] 去重后待测 {len(cands)} 条源")
    if args.limit and args.limit < len(cands):
        cands = cands[: args.limit]
        print(f"      --limit 生效，只测前 {len(cands)} 条")

    done, results = 0, []
    with cf.ThreadPoolExecutor(CONFIG_WORKERS) as ex:
        futs = [ex.submit(test_config, c) for c in cands]
        for f in cf.as_completed(futs):
            results.append(f.result())
            done += 1
            if done % 100 == 0:
                print(f"    进度 {done}/{len(cands)}  已通过 {sum(1 for r in results if r.get('ok'))}")
    alive = [r for r in results if r.get("ok")]
    errs = collections.Counter(r["err"] for r in results if not r.get("ok"))
    print(f"[4/5] 可用源(点播站点>=5): {len(alive)}  失败原因: {dict(errs.most_common(6))}")

    alive.sort(key=lambda r: r["kbps"], reverse=True)
    with cf.ThreadPoolExecutor(16) as ex:
        list(ex.map(deep_test, alive[: args.deep]))

    for r in alive:
        r.setdefault("api_ratio", 0.0)
        r["score"] = round(r["kbps"] * (0.35 + 0.65 * r["api_ratio"]), 1)

    # 同一源的多条线路只留最快的
    merged = {}
    for r in alive:
        k = r["key"]
        if k not in merged or r["score"] > merged[k]["score"]:
            merged[k] = r
    alive = sorted(merged.values(), key=lambda r: r["score"], reverse=True)

    top = alive[: args.top]

    def clean_name(r):
        n = (r.get("name") or "").strip()
        if n.startswith("http") or len(n) < 2 or n.isdigit():
            n = (r.get("origin") or "").strip() or "仓库"
        return n[:26]

    # ---- 预选仓：无论测速排名如何，都固定排在前面
    pinned_raw = load_pinned(proxy)
    if blocked:
        pinned_raw = [p for p in pinned_raw if not is_blocked(
            {"key": origin_key(delivery_url(p["url"], proxy)), "url": p["url"], "name": p["name"]}, blocked)]
    pins = []
    if pinned_raw:
        plist = []
        for p in pinned_raw:
            u = delivery_url(p["url"], proxy)
            plist.append({"url": u, "key": origin_key(u),
                          "name": p["name"] or origin_key(u).rsplit("/", 1)[-1].replace(".json", ""),
                          "origin": "预选仓", "ok": False, "kbps": 0.0, "sec": 0, "kb": 0,
                          "sites": 0, "err": "未测", "apps": []})
        with cf.ThreadPoolExecutor(8) as ex:
            pins = list(ex.map(test_config, plist))
        with cf.ThreadPoolExecutor(8) as ex:
            list(ex.map(deep_test, [p for p in pins if p.get("ok")]))
        for p in pins:
            p.setdefault("api_ratio", 0.0)
        print(f"[预选] {len(pins)} 个，正常 {sum(1 for p in pins if p.get('ok'))} 个")

    picks, used = [], set()
    for p in pins:
        picks.append(p)
        used.add(p["key"])
    for r in alive:
        if len(picks) >= args.top:
            break
        if r["key"] in used:
            continue
        picks.append(r)
        used.add(r["key"])
    top = picks[: args.top]

    def entry_name(r):
        if r.get("origin") == "预选仓":
            tag = f"{r['kbps']:.0f}KB/s" if r.get("ok") else "离线"
            return f"📌{clean_name(r)}|{tag}"
        return f"{clean_name(r)}|{r['kbps']:.0f}KB/s"

    multi = {"urls": [{"url": pct(r["url"]), "name": entry_name(r)} for r in top]}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(multi, f, ensure_ascii=False, indent=2)

    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    L = [
        "# 影视仓多仓测速报告", "",
        f"- 生成时间: {ts}（脚本耗时 {time.time()-t_start:.0f}s）",
        f"- 数据来源: ShanguiL/tvbox-multi → upstreams.json",
        f"- 测试源: {len(cands)} 个，可用: {len(alive)} 个，入选: {len(top)} 个",
        f"- 预选仓: {len(pins)} 个（固定排在最前，不参与排名）",
        f"- 黑名单: {len(blocked)} 条规则（命中的源直接剔除）",
        f"- 加速前缀: {proxy or '无'}",
        "", "## 入选名单", "",
        "| # | 名称 | 下载速度 | 耗时 | 配置大小 | 点播站点 | 接口抽测 | 来源多仓 |",
        "|---|------|----------|------|----------|----------|----------|----------|",
    ]
    for i, r in enumerate(top, 1):
        mark = "📌" if r.get("origin") == "预选仓" else ""
        spd = f"{r['kbps']:.0f} KB/s" if r.get("ok") else "离线"
        L.append(f"| {i} | {mark}{r['name'][:22]} | {spd} | {r['sec']}s | {r['kb']:.0f}KB | "
                 f"{r['sites']} | {r.get('api_alive',0)}/{r.get('api_total',0)} | {r['origin'][:16]} |")
    L += ["", "## 全部可用源（按综合得分排序）", "",
          "| # | 名称 | 下载速度 | 点播站点 | 接口抽测 | 地址 |", "|---|------|----------|----------|----------|------|"]
    for i, r in enumerate(alive[:60], 1):
        L.append(f"| {i} | {r['name'][:22]} | {r['kbps']:.0f} KB/s | {r['sites']} | "
                 f"{r.get('api_alive',0)}/{r.get('api_total',0)} | {r['url']} |")
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(alive[:200], f, ensure_ascii=False, indent=1)

    print(f"[5/5] 输出 {args.out} / {args.report}")
    for i, r in enumerate(top, 1):
        print(f"  {i:>2}. {r['kbps']:>7.0f}KB/s sites={r['sites']:<4} api={r.get('api_alive',0)}/{r.get('api_total',0)} "
              f"{r['name'][:24]}  {r['url'][:80]}")


if __name__ == "__main__":
    main()