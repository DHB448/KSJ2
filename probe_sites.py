# -*- coding: utf-8 -*-
"""
probe_sites.py —— 判断「站点列表能显示、点进去却是空的」

背景：影视仓左侧站点列表是**配置文件本地渲染**出来的，不需要联网，
      所以「列表有内容」完全不代表站点能用。真正的检验发生在点进站点那一刻：
      type=3 的站点会去加载 spider(jar)，再调用其中的类去取数据。

对每条接口按 5 层逐级检查，卡在哪层就报哪层：

  L1 配置能下载        HTTP 200 / 文件非空
  L2 配置能解析        宽松 JSON 合法、sites 非空
  L3 spider 能落地      jar 200、md5 与配置声明一致、是合法 zip
  L4 **类名齐全**       sites 里引用的类/脚本，在 jar 里真能找到
  L5 **壳的远程负载**   若 jar 只是「壳」，它运行时要再下载一次代码，那个地址必须能通
  L6 站点真实出数据     type=1 的 JSON API 直接请求看 list 长度

用法：
  python probe_sites.py                 # 扫 yingshicang.json 全部
  python probe_sites.py --only 嗷呜      # 只查某条
  python probe_sites.py --workers 6     # 并发
  python probe_sites.py --json out.json # 同时输出机器可读结果
"""
import argparse
import base64
import concurrent.futures as cf
import hashlib
import io
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_links as CL

CFG = "yingshicang.json"

# 壳 jar 的特征：出现这些说明它自己不含实现，运行时要去别处取
SHELL_MARKS = [b"jar not initialized", b"download body is empty",
               b"download failed:", b"DexClassLoader", b"DexNative"]
RE_URL = re.compile(r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+")
RE_DESC = re.compile(rb"L[\w/$]{3,95};")

# dex 里天然会出现一堆「规范命名空间」地址（不是远程负载，永远不会是 .jar）：
#   http://xmlpull.org/v1/doc/features.html#process-namespaces  ← Android 每个用 XML 解析的 dex 都有
# 早期 L5 把它当「壳的远程代码地址」去探测，这个域名早就不可达，于是把好源判成「空壳」。
# 实测 11-27 的 🔥饭太硬2/3、🍋酷喵2 就是这么被误判成「jar 只是壳，下载地址全部失效」的。
SPEC_HOSTS = ("xmlpull.org", "w3.org", "schemas.android.com", "java.sun.com",
              "apache.org", "json.org", "ietf.org", "rfc-editor.org",
              "ns.adobe.com", "purl.org", "creativecommons.org",
              "schemas.xmlsoap.org", "developers.google.com", "example.com",
              "kernel.org", "opensource.org", "gnu.org")


def is_spec_url(u):
    """规范命名空间 / 文档站，不是远程负载"""
    low = u.lower()
    return any(h in low for h in SPEC_HOSTS)


# ---------------------------------------------------------------- 配置解析
def looks_cfg(t):
    return ('"sites"' in t) or ('"spider"' in t) or ('"lives"' in t and '"urls"' in t)


def is_encrypted_wrap(data):
    """判断是不是影视仓原生支持的加密封装（客户端能解，脚本解不了）

    以 2423 开头 = 十六进制编码后的 `$#key#$密文`，客户端先用 hex 还原再 AES 解密。
    这类**不能判为失效**，只能标注「无法静态验证」。
    """
    if not data:
        return False
    st = data.strip()
    if st[:4] == b"2423":
        return True
    if st[:2] == b"$#":
        return True
    if st[:4] == b"\x89PNG" or st[:1] == b"\xff":
        # 图片尾：若 ** 之后 base64 解出来不是配置，可能是加密过的
        i = st.find(b"**")
        if i > 0:
            dec = CL._b64(st[i + 2:i + 1200000])
            if dec and not CL._cfg(dec):
                return True
    return False


def decode_any(data):
    """配置正文解码：JSON / $#hex / **base64 / 图片尾配置 / 文本封装

    要按「解出来的内容像不像配置」判断，不能取第一个能解码的位置：
    图片的像素数据里可能恰好含 "**"。
    """
    import binascii
    if not data:
        return None
    b = data.lstrip(b"\xef\xbb\xbf")
    plain = b.decode("utf-8", "ignore").strip()
    if plain[:1] in ("{", "["):
        return plain

    # 1) 逐个 ** 位置试（图片尾 / 文本尾）
    for m in re.finditer(rb"\*\*", b):
        seg = b[m.start() + 2: m.start() + 2 + 1200000]
        dec = CL._b64(seg)
        if not dec:
            continue
        t = dec.decode("utf-8", "ignore")
        if looks_cfg(t):
            return t
        if CL._check_hex(dec):
            try:
                raw = binascii.unhexlify(re.sub(rb"\s+", b"", dec.strip()).decode())
                if raw.startswith(b"$#") and b"#$" in raw:
                    return raw.split(b"#$")[1].decode("utf-8", "ignore")
                t2 = raw.decode("utf-8", "ignore")
                if looks_cfg(t2):
                    return t2
            except Exception:
                pass

    # 2) 顶层 $#key#$hex
    st = b.strip()
    if st[:2] == b"24" or b"$#" in b[:100]:
        try:
            raw = binascii.unhexlify(re.sub(rb"\s+", b"", st).decode())
            if raw.startswith(b"$#") and b"#$" in raw:
                t = raw.split(b"#$")[1].decode("utf-8", "ignore")
                if looks_cfg(t):
                    return t
            if CL._cfg(raw):
                return raw.decode("utf-8", "ignore")
        except Exception:
            pass

    if CL._cfg(b):
        return plain
    return None


def loose_json(text):
    """容错解析，按「先修结构、再逃逸控制字符、最后去尾逗号」的顺序。

    影视仓配置里常见三种破坏：
      1. 字符串内部有真实换行（作者手写 JSON 时直接回车）
      2. 整行用 // 注释掉的站点
      3. 数组/对象末尾多一个逗号
    顺序很重要：注释要先删（否则 // 在字符串里会被误伤需靠状态机区分），
    尾逗号要最后删（注释删掉后可能才暴露出来）。
    """
    if not text:
        return None
    t = text

    # 1) 用状态机扫一遍：去掉字符串外的 // 行注释，并把字符串内的裸换行转义
    out, in_str, esc, i, n = [], False, False, 0, len(t)
    while i < n:
        ch = t[i]
        if in_str:
            if esc:
                out.append(ch); esc = False; i += 1; continue
            if ch == "\\":
                out.append(ch); esc = True; i += 1; continue
            if ch == '"':
                in_str = False; out.append(ch); i += 1; continue
            if ch in "\r\n":
                out.append("\\n" if ch == "\n" else "")
                i += 1; continue
            out.append(ch); i += 1; continue
        # 字符串外
        if ch == '"':
            in_str = True; out.append(ch); i += 1; continue
        if ch == "/" and i + 1 < n and t[i + 1] == "/":
            j = t.find("\n", i)
            i = n if j < 0 else j          # 丢到行尾（保留换行由下轮处理）
            continue
        # 有人把 Markdown 说明文字（## json / ## 切片）直接写进配置里
        if ch == "#" and i + 1 < n and t[i + 1] == "#":
            j = t.find("\n", i)
            i = n if j < 0 else j
            continue
        out.append(ch); i += 1
    t = "".join(out)

    # 2) 尾逗号
    t = re.sub(r",(\s*[}\]])", r"\1", t)

    # 3) 手写漏引号的字符串值："name": 酷喵🐱橘汁 ,  →  "name": "酷喵🐱橘汁" ,
    #    只对确定是字符串的字段动手，避免把数字/布尔/对象搞坏。
    t = re.sub(r'("(?:name|key|api|ext|title|intro|url|notice|logo)"[ \t]*:[ \t]*)'
               r'(?![\[\{"tfn]|true|false|null|\d)'
               r'([^"\[\]{},\n\s][^,\n{}\[\]]{0,300}?)'
               r'([ \t]*[,\n}])',
               r'\1"\2"\3', t)

    try:
        return json.loads(t)
    except Exception:
        return None


# ---------------------------------------------------------------- jar 分析
def dex_classes(blob):
    """从 jar 的所有 dex 里取类描述符，返回短类名集合"""
    out = set()
    try:
        z = zipfile.ZipFile(io.BytesIO(blob))
    except Exception:
        return out
    for n in z.namelist():
        if not n.endswith(".dex"):
            continue
        try:
            b = z.read(n)
        except Exception:
            continue
        for m in RE_DESC.finditer(b):
            d = m.group(0).decode("utf-8", "ignore")
            out.add(d.rstrip(";").split("/")[-1].split("$")[0])
    return out


def shell_urls(blob):
    """如果是壳 jar，返回它运行时要下载的远程地址"""
    try:
        z = zipfile.ZipFile(io.BytesIO(blob))
    except Exception:
        return []
    try:
        dex = b"".join(z.read(n) for n in z.namelist() if n.endswith(".dex"))
    except Exception:
        return []
    if not any(k in dex for k in SHELL_MARKS):
        return []
    txt = dex.decode("utf-8", "ignore")
    jars = re.findall(r"[\w\-]{4,40}\.jar", txt)
    found = []
    for u in RE_URL.findall(txt):
        if not u.endswith("/"):
            found.append(u)
            continue
        for fn in jars:
            found.append(u + fn)
        found.append(u)
    # 去重保序
    seen, res = set(), []
    for u in found:
        if u not in seen:
            seen.add(u)
            res.append(u)
    return res


def _join(base, rel):
    """拼相对地址，兼容「代理前缀 + 内层完整 URL」这种配置地址。

    东篱的配置是 `https://gh-proxy.org/https://raw.githubusercontent.com/.../api.json`，
    spider 写的是 `./jar/dongli-spider.jar`。直接 urljoin 会把内层 URL 里的 `//`
    折叠成 `/`，得到 `https://gh-proxy.org/https:/raw...` —— 有的代理能纠正，
    有的直接回一个没有 dex 的包，表现就是「类 100% 不存在」的假死。
    正确做法：先把内层 URL 拼好，再把代理前缀盖回去。
    """
    from urllib.parse import urljoin
    m = re.match(r"^(https?://[^/]+/)(https?://.+)$", base)
    if m:
        prefix, inner = m.groups()
        return prefix + urljoin(inner, rel)
    return urljoin(base, rel)


def spider_url(cfg_url, spider):
    """spider 值 → 真实 jar 地址；第二个返回值是声明 md5"""
    if not spider:
        return None, None
    parts = str(spider).split(";md5;")
    url = parts[0].strip()
    md5 = parts[1].strip().lower() if len(parts) > 1 else None
    if url.startswith("./") or (not url.startswith("http") and "/" in url):
        url = _join(cfg_url, url)
    return url, md5


# ---------------------------------------------------------------- 单条检测
def probe(item, timeout=25, deep=True):
    r = {"name": item["name"], "url": item["url"],
         "level": None, "why": "", "detail": {}}

    # L1
    code, data = CL.fetch(item["url"], timeout)
    r["detail"]["cfg_code"] = code
    if not code.startswith("2") or not data:
        r.update(level="L1", why="配置打不开 " + str(code))
        return r

    # L2
    text = decode_any(data)
    j = loose_json(text)
    if not isinstance(j, dict):
        if is_encrypted_wrap(data):
            r.update(level="ENC", why="影视仓加密配置（客户端可解，脚本无法静态验证）")
        else:
            r.update(level="L2", why="配置无法解析（封装不兼容或非合法 JSON）")
        return r
    sites = j.get("sites") or []
    r["detail"]["sites"] = len(sites)
    if not sites:
        r.update(level="L2", why="配置里没有任何站点")
        return r

    # L3
    sp, md5 = spider_url(item["url"], j.get("spider"))
    r["detail"]["spider"] = sp
    if not sp:
        # 没有 spider 有两种情况，必须分开：
        #   a) 站点全用远程脚本（.js/.py）→ jar 不是必需的，能用
        #   b) 站点引用了 csp_XXX 这类内置类 → 没有 jar 就一个都打不开
        need_csp = [s for s in sites if str(s.get("api", "")).startswith("csp_")]
        if need_csp:
            r.update(level="L3",
                     why="配置里没有 spider，但有 %d 个站点引用内置类（如 %s），点开必空"
                         % (len(need_csp), need_csp[0].get("api")))
        else:
            r.update(level="OK", why="无 spider，%d 个站点均为远程脚本，不依赖 jar" % len(sites))
        return r
    # jar 动辄 1MB+，走 gh-proxy 这类代理实测能慢到 110 秒（约 10KB/s），
    # 用配置的 20~25 秒超时必然截断。给 jar 单独放宽，仍下不完就记 SLOW：
    # 「我们这边没下完」不等于「源坏了」，不能计入判死次数。
    jar_to = max(90, timeout * 3)
    jcode, jdata, jok = CL.fetch_ex(sp, jar_to)
    r["detail"]["jar_code"] = jcode
    if jcode.startswith(("4", "5")):
        r.update(level="L3", why="spider 下载失败 " + jcode)
        return r
    if not jok or not jdata:
        r.update(level="SLOW",
                 why="jar 只下到 %d 字节（连接中断/超时），本轮未判定" % len(jdata or b""))
        return r
    if not zipfile.is_zipfile(io.BytesIO(jdata)):
        r.update(level="SLOW",
                 why="jar 只下到 %d 字节（zip 不完整），本轮未判定" % len(jdata))
        return r
    if jdata[:2] != b"PK":
        r.update(level="L3", why="spider 不是 jar（%d 字节，非 zip）" % len(jdata))
        return r
    real = hashlib.md5(jdata).hexdigest()
    r["detail"]["jar_md5_ok"] = (real == md5) if md5 else None
    if md5 and real != md5:
        # 单独一级 L3M：作者换包常忘改配置里的 md5，隔天补上就恢复，
        # 不能和「类不存在 / 空壳」共用结构性判死的计数器。
        r.update(level="L3M", why="jar 的 md5 与配置不符（可能被换包）")
        return r
    r["detail"]["jar_size"] = len(jdata)

    # L4 类名齐全
    cls = dex_classes(jdata)
    r["detail"]["classes"] = len(cls)
    need, miss, remote = [], [], []
    for s in sites:
        api = str(s.get("api") or "")
        if not api:
            continue
        if api.startswith("csp_"):
            bare = api[4:].split("#")[0]
            # 影视仓 csp_ 前缀常对应 jar 中带 Parser/Impl 等后缀的类，
            # 例如 cluntop 官方 box.json 的 csp_XBPQ 对应 pg.jar 里的 XBPQParser。
            # 先精确匹配，再按前缀匹配（bare >= 3 字符，避免泛化误判）。
            hit = bool(bare and (bare in cls or (
                len(bare) >= 3 and any(c.startswith(bare) for c in cls))))
            if not hit:
                miss.append(bare)
            else:
                need.append(bare)
        elif api.startswith(("http://", "https://", "./")):
            remote.append(api)
    r["detail"]["miss"] = sorted(set(miss))
    r["detail"]["need"] = len(set(need))
    r["detail"]["remote"] = len(remote)
    # 个别站点类名写错很常见（作者改过名），不能据此判死；
    # 只有「过半站点都对不上」才说明 jar 与配置根本不是配套的。
    total_cls = len(set(need)) + len(set(miss))
    if total_cls and len(set(miss)) / total_cls > 0.5:
        r.update(level="L4",
                 why="%d/%d 个站点引用的类在 jar 里不存在，配置与 jar 不配套"
                     % (len(set(miss)), total_cls))
        return r

    # L5 壳的远程负载
    if deep:
        raw = shell_urls(jdata)
        urls = [u for u in raw if not is_spec_url(u)]
        r["detail"]["shell_urls"] = urls
        r["detail"]["shell_skipped"] = len(raw) - len(urls)
        if urls:
            alive, dead, unreach = [], [], []
            for u in urls[:6]:
                c, d = CL.fetch(u, timeout)
                if c.startswith("2") and d and len(d) > 1024:
                    alive.append((u, c, len(d)))
                elif c in ("000", "ERR"):
                    unreach.append(u)     # 我们这边连不上，不等于源坏了
                else:
                    dead.append((u, c))   # 服务端明确 4xx/5xx：文件真没了
            r["detail"]["shell_alive"] = alive
            if not alive:
                if dead:
                    r.update(level="L5",
                             why="jar 只是壳，远程代码地址全部失效（%s）"
                                 % ",".join(sorted({c for _, c in dead})))
                else:
                    # 只连不上、没拿到任何 HTTP 状态码 → 判不清，留待下轮复测。
                    # 否则 N1 上只要解析不到某个域名，整条好源就被记一次判死。
                    r.update(level="UNK",
                             why="壳的远程地址 %d 个都连不上，本轮未判定（不计失败次数）"
                                 % len(unreach))
                return r

    # L6 type=1 站点抽样
    t1 = [s for s in sites if str(s.get("type")) == "1" and str(s.get("api", "")).startswith("http")]
    if t1:
        s = t1[0]
        api = s["api"]
        probe_url = api if "ac=" in api else api + ("&" if "?" in api else "?") + "ac=videolist&pg=1"
        c, d = CL.fetch(probe_url, timeout)
        ok = False
        n = 0
        if c.startswith("2") and d:
            try:
                jj = json.loads(d.decode("utf-8", "ignore"))
                n = len(jj.get("list") or [])
                ok = n > 0
            except Exception:
                ok = False
        r["detail"]["t1_sample"] = {"api": api[:70], "code": c, "items": n}
        if not ok and len(t1) == len(sites):
            r.update(level="L6", why="JSON 采集接口实测无数据")
            return r

    r.update(level="OK", why="通过（%d 站点 / jar %dKB）"
             % (len(sites), len(jdata) // 1024))
    return r


# ---------------------------------------------------------------- 报告
NAMES = {"L1": "❌ 接口打不开", "L2": "❌ 配置解析失败", "L3": "❌ spider 拿不到",
         "L3M": "⚠️ jar md5 不符(可能换包)", "L4": "❌ 类不存在(点开必空)",
         "L5": "❌ 空壳(远程代码404)", "L6": "❌ 采集无数据",
         "SLOW": "⏳ jar 没下完(本轮不判)",
         "UNK": "⏳ 远程负载连不上(本轮不判)",
         "ENC": "🔒 加密配置(无法验证)", "OK": "✅ 正常"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=CFG)
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--timeout", type=int, default=25)
    ap.add_argument("--no-deep", action="store_true", help="跳过壳的远程负载实测")
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    items = json.load(open(a.file, encoding="utf-8"))["urls"]
    if a.only:
        items = [x for x in items if a.only in x["name"]]

    print("检测 %d 条（并发 %d）...\n" % (len(items), a.workers))
    res = []
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(probe, it, a.timeout, not a.no_deep): it for it in items}
        for f in cf.as_completed(futs):
            try:
                res.append(f.result())
            except Exception as e:
                it = futs[f]
                res.append({"name": it["name"], "url": it["url"],
                            "level": "ERR", "why": "%s: %s" % (type(e).__name__, e), "detail": {}})

    order = ["L1", "L2", "L3", "L3M", "L4", "L5", "L6", "SLOW", "UNK", "ERR", "ENC", "OK"]
    res.sort(key=lambda r: (order.index(r["level"]) if r["level"] in order else 0, r["name"]))

    print("%-22s %-22s %s" % ("接口", "判定", "原因"))
    print("-" * 96)
    for r in res:
        print("%-22s %-22s %s" % (r["name"][:20], NAMES.get(r["level"], r["level"]), r["why"]))

    print("\n===== 汇总 =====")
    from collections import Counter
    c = Counter(r["level"] for r in res)
    for lv in order:
        if c.get(lv):
            print("  %-24s %d" % (NAMES.get(lv, lv), c[lv]))

    bad = [r for r in res if r["level"] not in ("OK", "ENC", "SLOW", "UNK")]
    if bad:
        print("\n===== 出问题的 %d 条，明细 =====" % len(bad))
        for r in bad:
            print("\n· %s  [%s]" % (r["name"], NAMES.get(r["level"], r["level"])))
            print("  %s" % r["url"])
            print("  原因: %s" % r["why"])
            d = r["detail"]
            bits = []
            if d.get("sites") is not None:
                bits.append("站点 %d" % d["sites"])
            if d.get("classes"):
                bits.append("jar 内类 %d" % d["classes"])
            if d.get("jar_size"):
                bits.append("jar %dKB" % (d["jar_size"] // 1024))
            if bits:
                print("  数据: %s" % " | ".join(bits))
            if d.get("shell_urls"):
                print("  壳指向: %s" % " , ".join(d["shell_urls"][:4]))

    if a.json:
        json.dump(res, open(a.json, "w", encoding="utf-8", newline="\n"),
                  ensure_ascii=False, indent=1)
        print("\n结果已写入 " + a.json)


if __name__ == "__main__":
    main()
