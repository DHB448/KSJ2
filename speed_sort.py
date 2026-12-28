#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
按响应速度排序 + 剔除慢源
==========================
1. 实测每个接口的真实响应耗时（curl time_total，取 2 次中较快的一次）
2. 同时做内容级校验（复用 check_links.analyze，确保仍可被影视仓解析）
3. 排序规则：饭太硬族（饭太硬 / 饭硬专线）固定在最前，其余按耗时升序
4. 耗时超过阈值(--threshold 秒) 或不可达/无法解析的，直接删除并记入 removed_history

用法：
  python speed_sort.py                 # 测量并写回（默认阈值 5.0s）
  python speed_sort.py --dry-run       # 只测量和打印，不改文件
  python speed_sort.py --threshold 6   # 自定义慢源阈值（秒）
"""
import argparse
import concurrent.futures
import datetime
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, "影视仓接口汇总_有效.json")
ALIAS = os.path.join(BASE, "yingshicang.json")
REMOVED = os.path.join(BASE, "removed_history.json")
UA = "okhttp/3.12.0"
PIN_TOP = ("饭太硬", "饭硬")   # 置顶族


def load_check():
    spec = importlib.util.spec_from_file_location("cl", os.path.join(BASE, "check_links.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CL = load_check()


def probe(url, timeout=20):
    """返回 (code, seconds, body_bytes)"""
    url = CL._idna_url(url)
    fd, path = tempfile.mkstemp(suffix=".bin")
    os.close(fd)
    cmd = ["curl", "-s", "-L"]
    if CL._curl_can_compress():
        cmd.append("--compressed")
    cmd += ["--max-time", str(timeout), "-A", UA,
            "-o", path, "-w", "%{http_code}|%{time_total}", url]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 12)
        out = (r.stdout or "").strip()
        code, _, sec = out.partition("|")
        code = code.strip() or "000"
        try:
            sec = float(sec)
        except Exception:
            sec = timeout
        with open(path, "rb") as f:
            data = f.read(8 * 1024 * 1024)
        return code, sec, data
    except Exception:
        return "ERR", float(timeout), b""
    finally:
        try:
            os.unlink(path)
        except Exception:
            pass


def measure(item, timeout=20, samples=5):
    """多次采样，返回成功耗时列表与失败次数"""
    good, fails = [], 0
    bad_reason = ""
    for _ in range(samples):
        code, sec, data = probe(item["url"], timeout)
        if code.startswith("2"):
            ok, why = CL.analyze(data)
            if ok:
                good.append(sec)
                continue
            fails += 1
            bad_reason = why
        else:
            fails += 1
            bad_reason = "死链/" + code
    return {"url": item["url"], "name": item["name"],
            "samples": good, "fails": fails, "why": bad_reason}


def median(seq):
    if not seq:
        return None
    s = sorted(seq)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def is_pin(name):
    return any(k in name for k in PIN_TOP)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=3.0, help="慢源阈值（秒），中位数超过即删除")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--samples", type=int, default=5, help="首轮每条采样次数（取中位数）")
    ap.add_argument("--confirm-samples", type=int, default=3, help="对疑似慢源二次确认采样次数")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    with open(MAIN, encoding="utf-8-sig") as f:
        items = json.load(f)["urls"]
    total = len(items)
    print("开始测速 {} 条（并发 {}，超时 {}s，首轮每条 {} 次取中位数）...".format(
        total, args.workers, args.timeout, args.samples))

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for r in ex.map(lambda x: measure(x, args.timeout, args.samples), items):
            r["sec"] = median(r["samples"])
            r["max"] = max(r["samples"]) if r["samples"] else None
            r["ok"] = bool(r["samples"])
            results.append(r)

    ok = [r for r in results if r["ok"]]
    bad = [r for r in results if not r["ok"]]
    suspects = [r for r in ok if r["sec"] > args.threshold or (r["max"] or 0) > args.threshold * 2]

    # 二次确认：只有第二轮仍然慢，才判定为"真的慢"，避免网络抖动误删
    slow = []
    if suspects:
        print("\n疑似慢源 {} 条，进行二次确认（间隔 2s）...".format(len(suspects)))
        time.sleep(2)
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            for r2 in ex.map(lambda x: measure(x, args.timeout, args.confirm_samples), suspects):
                med2 = median(r2["samples"])
                base = next(s for s in suspects if s["url"] == r2["url"])
                base["sec2"] = med2
                if med2 is not None and med2 > args.threshold:
                    base["confirmed"] = True
                    slow.append(base)
                else:
                    base["confirmed"] = False
    keep = [r for r in ok if r not in slow]

    print("\n=== 测速结果（中位 / 最差 / 复测）===")
    for r in sorted(ok, key=lambda z: (z["sec"] or 99)):
        tag = ""
        if r in slow:
            tag = "  << 过慢删除(复测 {:.2f}s)".format(r["sec2"] or 0)
        elif r.get("confirmed") is False:
            tag = "  (首轮偏慢但复测 {:.2f}s，保留)".format(r["sec2"] or 0)
        print("  {:>6.2f}s  (max {:>5.2f}s)  {}{}".format(r["sec"], r["max"] or 0, r["name"], tag))
    for r in bad:
        print("   无法解析/失效  {}  [{}]".format(r["name"], r["why"]))

    print("\n总计 {} | 可用 {} | 过慢删除 {} | 失效/无法解析 {} | 最终保留 {}".format(
        total, len(ok), len(slow), len(bad), len(keep)))

    # 排序：饭太硬族置顶（保持原有相对顺序），其余按耗时升序
    order = {x["url"]: i for i, x in enumerate(items)}
    pinned = [r for r in keep if is_pin(r["name"])]
    pinned.sort(key=lambda z: order[z["url"]])
    rest = [r for r in keep if not is_pin(r["name"])]
    rest.sort(key=lambda z: (z["sec"], z["max"] or 0, order[z["url"]]))
    final = pinned + rest

    # 同族入口必须紧挨着：这一步会把散落的同族线路收拢到族首位置
    # （不改名字，只调整顺序；随后 apply_icons.py 会重新编号）
    try:
        import apply_icons
        merged = apply_icons.group_by_family(
            [{"url": r["url"], "name": r["name"]} for r in final])
        pos = {x["url"]: i for i, x in enumerate(merged)}
        final.sort(key=lambda z: pos[z["url"]])
    except Exception as e:
        print("[WARN] 同族聚拢跳过：", e)

    print("\n=== 最终顺序（前 20）===")
    for i, r in enumerate(final[:20], 1):
        print("  {:>2}. {:>6.2f}s  {}".format(i, r["sec"], r["name"]))

    if args.dry_run:
        print("\n[DRY-RUN] 未写入文件。")
        return 0

    out = {"urls": [{"url": r["url"], "name": r["name"]} for r in final]}
    for p in (MAIN, ALIAS):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)

    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    dropped = slow + bad
    if dropped:
        hist = []
        if os.path.exists(REMOVED):
            try:
                hist = json.load(open(REMOVED, encoding="utf-8"))
            except Exception:
                hist = []
        for r in dropped:
            reason = ("响应过慢(中位{:.1f}s/复测{:.1f}s)".format(r["sec"], r["sec2"] or 0)
                      if r["ok"] else r["why"])
            hist.append({"time": ts, "name": r["name"], "url": r["url"], "reason": reason})
        json.dump(hist, open(REMOVED, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # 速度快照，供报告使用
    json.dump([{"name": r["name"], "url": r["url"], "sec": r["sec"], "max": r["max"]} for r in final],
              open(os.path.join(BASE, "speed_results.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n已写回清单：{} 条（含置顶 {} 条）".format(len(final), len(pinned)))
    if dropped:
        print("已删除 {} 条：".format(len(dropped)))
        for r in dropped:
            reason = ("响应过慢(中位{:.1f}s)".format(r["sec"]) if r["ok"] else r["why"])
            print("  - [{}] {}".format(reason, r["name"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
