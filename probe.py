#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
影视仓 / TVBox 多仓测速聚合器

流程:
  1. 抓取 ShanguiL/tvbox-multi 的 upstreams.json（总仓库清单）
  2. 展开所有多仓 → 得到一堆"单仓/点播源"配置地址，去重
  3. 合并"手动添加"的多仓地址和单仓地址（manual_multi.json / manual_single.json）
  4. 逐个实测：先测一遍筛出可用的，再对靠前的源重复测多轮，算速度稳定性
  5. 按"速度 × 稳定性 × 成功率"排序，输出 top15 的影视仓多仓 JSON

用法:
  python probe.py                      # 默认取 15 个，每源测 3 轮
  python probe.py --rounds 3 --shortlist 120
  python probe.py --limit 60           # 只测前 60 条，快速自检
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import ssl
import statistics
import sys
import time
import urllib.parse
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

UPSTREAM_URL = "https://raw.githubusercontent.com/ShanguiL/tvbox-multi/refs/heads/main/upstreams.json"
RAW_BASE = "https://raw.githubusercontent.com/DHB448/KSJ2/main/"
MANUAL_MULTI_URL = RAW_BASE + "manual_multi.json"    # 手动添加的多仓地址
MANUAL_SINGLE_URL = RAW_BASE + "manual_single.json"  # 手动添加的单仓地址
BLOCKED_URL = RAW_BASE + "blocked.json"              # 黑名单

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
CONFIG_WORKERS = 32
REPO_WORKERS = 16
ROUND_GAP = 0.3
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
    u = (url or "").strip()
    if not u.startswith("http") or u.count("http") > 1:
        return u
    host = urllib.parse.urlparse(u).netloc.lower()
    if host in GH_HOSTS and proxy:
        return proxy + u
    return u


def origin_key(url):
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
def load_json(body):
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return json.loads(body.decode(enc))
        except Exception:
            continue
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
            if len(apis) < 1:
                apis.append(api)
    return total, apis


def load_list(remote_url, local_name, proxy):
    """读 manual_*.json / blocked.json：优先读远端（网页上改就行），远端不可用才用本地副本"""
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
                    return item, u, None, dt, "非 JSON"
                return item, u, j, dt, None
            except Exception as e:
                err = type(e).__name__
    return item, cands[0] if cands else raw, None, None, err


def measure_once(url, timeout=CONFIG_TIMEOUT):
    """单次实测：返回 ok / 体积 / 耗时 / KB每秒 / 正文"""
    try:
        body, dt, code = http_get(url, timeout=timeout)
    except Exception as e:
        return {"ok": False, "err": type(e).__name__}
    if not (200 <= code < 300) or not body:
        return {"ok": False, "err": f"HTTP {code}"}
    kb = len(body) / 1024.0
    return {"ok": True, "body": body, "kb": kb, "sec": dt, "kbps": (kb / dt) if dt > 0 else 0.0}


def first_round(cand):
    """第一轮：测速 + 解析配置，筛掉不可用的"""
    r = measure_once(cand["url"])
    if not r["ok"]:
        cand.update(ok=False, err=r["err"], kbps=0.0)
        return cand
    cfg = load_json(r["body"])
    if cfg is None:
        cand.update(ok=False, err="非 JSON", kbps=r["kbps"])
        return cand
    sites, apis = analyse_sites(cfg)
    cand.update(ok=sites >= 5, sites=sites, apis=apis, kb=r["kb"], sec=r["sec"],
                kbps=r["kbps"], speeds=[r["kbps"]], misses=0, err="")
    if sites < 5:
        cand["err"] = f"点播站点仅 {sites} 个"
    return cand


def more_rounds(cand, extra, gap=ROUND_GAP):
    """再测若干轮，用于判断稳定性"""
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
    # 稳定性 = 最慢一轮 / 中位数速度（用中位数当基准，避免单次抖动把好源判死）
    stab = min(1.0, min(sp) / med) if med > 0 else 0.0
    sr = len(sp) / float(rounds)                          # 成功率
    cand.update(avg=round(avg, 1), med=round(med, 1),
                stab=round(stab, 2), sr=round(sr, 2),
                score=round(med * (0.5 + 0.5 * stab) * (0.5 + 0.5 * sr), 1))
    return cand


def api_alive(cand):
    apis = cand.get("apis") or []
    if not apis:
        return 0
    api = apis[0]
    sep = "&" if "?" in api else "?"
    for tail in (f"{sep}ac=detail&wd=%E5%BA%86%E4%BD%99%E5%B9%B4", f"{sep}ac=list"):
        try:
            body, _, code = http_get(api + tail, timeout=8)
            txt = body[:600].decode("utf-8", "replace")
            if 200 <= code < 300 and ('"list"' in txt or '"class"' in txt):
                return 1
        except Exception:
            pass
    return 0


# ---------------------------------------------------------------- 主流程
def main():
    global PROXIES
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--rounds", type=int, default=3, help="每个源测几轮，用于算稳定性")
    ap.add_argument("--shortlist", type=int, default=120, help="进入多轮测速的源数量")
    ap.add_argument("--out", default="top15.json")
    ap.add_argument("--report", default="report.md")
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
    print(f"[1/6] 总清单: {len(upstreams)} 个多仓, {len(directs)} 个直连单仓")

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
    print(f"[2/6] 多仓解析: 成功 {okn} / 失败 {len(upstreams)-okn}  {dict(fails)}  挖到 {len(entries)} 条源")

    for it in directs:
        entries.append({"url": it["url"], "name": it.get("name") or "", "origin": "直连单仓"})

    blocked = load_list(BLOCKED_URL, "blocked.json", proxy)
    manual_multi = load_list(MANUAL_MULTI_URL, "manual_multi.json", proxy)
    manual_single = load_list(MANUAL_SINGLE_URL, "manual_single.json", proxy)
    print(f"[3/6] 手动添加: 多仓 {len(manual_multi)} 个 / 单仓 {len(manual_single)} 个；黑名单 {len(blocked)} 条")

    # 手动多仓：展开成单仓
    manual_entries = []
    for mm in manual_multi:
        item, url, j, dt, err = fetch_repo({"url": mm["url"], "name": mm["name"] or "手动多仓"})
        if j is not None:
            hit = []
            walk_entries(j, mm["name"] or "手动多仓", hit)
            if hit:
                print(f"    手动多仓「{mm['name'] or url}」展开 {len(hit)} 条")
                manual_entries.extend(hit)
            else:
                print(f"    手动多仓「{mm['name'] or url}」里没有可用条目")
        else:
            print(f"    手动多仓「{mm['name'] or url}」拉取失败: {err}")
    for ms in manual_single:
        manual_entries.append({"url": ms["url"], "name": ms["name"] or "手动单仓", "origin": "手动添加"})
    for e in manual_entries:
        e["manual"] = True

    # 合并去重（同一真实地址只留一条）
    seen, cands = set(), []
    for e in entries + manual_entries:
        u = delivery_url(e["url"], proxy)
        if u in seen:
            continue
        seen.add(u)
        cands.append({"url": u, "key": origin_key(u),
                      "name": (e["name"] or "").strip() or origin_key(u).rsplit("/", 1)[-1],
                      "origin": e.get("origin") or "多仓", "manual": bool(e.get("manual"))})

    # 手动添加的如果和多仓里重复，合并成一条并保留手动标记
    for e in manual_entries:
        u = delivery_url(e["url"], proxy)
        for c in cands:
            if c["url"] == u:
                c["manual"] = True
                if e.get("name"):
                    c["name"] = e["name"]
                    c["origin"] = "手动添加"
                break

    if blocked:
        before = len(cands)
        cands = [c for c in cands if not is_blocked(c, blocked)]
        print(f"[黑名单] 剔除 {before - len(cands)} 条候选")
    if args.limit and args.limit < len(cands):
        cands = cands[: args.limit]
        print(f"      --limit 生效，只测前 {len(cands)} 条")
    print(f"[4/6] 待测 {len(cands)} 条源")

    # 第一轮
    done, results = 0, []
    with cf.ThreadPoolExecutor(CONFIG_WORKERS) as ex:
        futs = [ex.submit(first_round, c) for c in cands]
        for f in cf.as_completed(futs):
            results.append(f.result())
            done += 1
            if done % 100 == 0:
                print(f"    进度 {done}/{len(cands)}  可用 {sum(1 for r in results if r.get('ok'))}")
    alive = [r for r in results if r.get("ok")]
    errs = collections.Counter(r["err"] for r in results if not r.get("ok"))
    print(f"[5/6] 第一轮可用 {len(alive)} 条  失败原因: {dict(errs.most_common(5))}")

    # 多轮测速：手动添加的全部进，其余按第一轮速度取前 N
    manual_alive = [r for r in alive if r.get("manual")]
    others = sorted([r for r in alive if not r.get("manual")], key=lambda r: r["kbps"], reverse=True)
    shortlist = manual_alive + others[: max(0, args.shortlist - len(manual_alive))]
    if args.rounds > 1 and shortlist:
        print(f"     多轮测速 {len(shortlist)} 条 × {args.rounds} 轮")
        with cf.ThreadPoolExecutor(16) as ex:
            list(ex.map(lambda c: more_rounds(c, args.rounds - 1), shortlist))
    for r in alive:
        finalize(r, args.rounds)

    ranked = sorted(alive, key=lambda r: r["score"], reverse=True)
    print("[6/6] 稳定性排序，最稳的前 5 名:")
    for r in ranked[:5]:
        print(f"      {r['med']:>7.0f}KB/s 稳{r['stab']*100:>3.0f}% 成功{r['sr']*100:>3.0f}%  {r['name'][:24]}")

    def clean_name(r):
        n = (r.get("name") or "").strip()
        if n.startswith("http") or len(n) < 2 or n.isdigit():
            n = (r.get("origin") or "").strip() or "仓库"
        return n[:24]

    def label(r):
        return f"{clean_name(r)}|{r['med']:.0f}KB/s·稳{r['stab']*100:.0f}%"

    picks, used = [], set()
    for r in sorted(manual_alive, key=lambda x: -x["score"]):
        picks.append(r)
        used.add(r["key"])
    for r in ranked:
        if len(picks) >= args.top:
            break
        if r["key"] in used:
            continue
        picks.append(r)
        used.add(r["key"])
    picks = picks[: args.top]

    # 重名处理：同名仓库用地址末段区分（如 xxx·tvbox），仍重复再加序号
    used_names = set()
    for r in picks:
        nm = clean_name(r)
        if nm in used_names:
            tail = r["url"].split("?")[0].rstrip("/").split("/")[-1]
            tail = tail[:-5] if tail.lower().endswith(".json") else tail
            tail = tail[:12] or "x"
            cand, k = f"{nm}·{tail}", 2
            while cand in used_names:
                cand = f"{nm}·{tail}-{k}"
                k += 1
            nm = cand
        used_names.add(nm)
        r["_label"] = f"{nm}|{r['med']:.0f}KB/s·稳{r['stab']*100:.0f}%"

    for r in picks[:20]:
        r["api_alive"] = api_alive(r)

    multi = {"urls": [{"url": pct(r["url"]),
                       "name": ("⭐" if r.get("manual") else "") + r["_label"]} for r in picks]}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(multi, f, ensure_ascii=False, indent=2)

    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    L = [
        "# 影视仓多仓测速报告", "",
        f"- 生成时间: {ts}（脚本耗时 {time.time()-t_start:.0f}s）",
        "- 数据来源: ShanguiL/tvbox-multi → upstreams.json + 手动添加清单",
        f"- 测试源: {len(cands)} 条，可用: {len(alive)} 条，入选: {len(picks)} 条",
        f"- 手动添加: 多仓 {len(manual_multi)} 个 / 单仓 {len(manual_single)} 个（展开后 {len(manual_entries)} 条）",
        f"- 黑名单: {len(blocked)} 条规则",
        f"- 每源测 {args.rounds} 轮；排序 = 中位速度 × 稳定性 × 成功率",
        "", "## 入选名单", "",
        "| # | 名称 | 平均速度 | 稳定性 | 成功率 | 站点数 | 接口 | 备注 |",
        "|---|------|----------|--------|--------|--------|------|------|",
    ]
    for i, r in enumerate(picks, 1):
        L.append(f"| {i} | {clean_name(r)} | {r['med']:.0f} KB/s | 稳{r['stab']*100:.0f}% | "
                 f"{r['sr']*100:.0f}% | {r.get('sites',0)} | {r.get('api_alive','-')} | "
                 f"{'手动添加' if r.get('manual') else r['origin'][:14]} |")
    L += ["", "## 全部可用源（按综合得分排序）", "",
          "| # | 名称 | 平均速度 | 稳定性 | 成功率 | 站点数 | 地址 |",
          "|---|------|----------|--------|--------|--------|------|"]
    for i, r in enumerate(ranked[:60], 1):
        L.append(f"| {i} | {clean_name(r)} | {r['med']:.0f} KB/s | 稳{r['stab']*100:.0f}% | "
                 f"{r['sr']*100:.0f}% | {r.get('sites',0)} | {r['url']} |")
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(ranked[:200], f, ensure_ascii=False, indent=1)

    print(f"输出 {args.out} / {args.report}")
    for i, r in enumerate(picks, 1):
        print(f"  {i:>2}. {r['med']:>6.0f}KB/s 稳{r['stab']*100:>3.0f}% 成功{r['sr']*100:>3.0f}%  "
              f"{r['name'][:26]}  {r['url'][:72]}")


if __name__ == "__main__":
    main()