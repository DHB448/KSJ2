#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《影视仓接口清单_重组版.md》
================================
从 yingshicang.json + speed_results.json 生成按速度分区的 Markdown 文档。
同族多条入口名字带序号（饭太硬1/2/3/4），因此表格带「入口」列以便区分各条。

用法：python gen_doc.py
"""
import datetime
import json
import os
import re
import sys
from collections import Counter
from urllib.parse import urlsplit, unquote

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, "yingshicang.json")
SPEED = os.path.join(BASE, "speed_results.json")
DOC = os.path.join(BASE, "影视仓接口清单_重组版.md")
TAIL_MARK = "## 累计已清除清单"
TOP = 4  # 饭太硬族固定置顶条数


sys.path.insert(0, BASE)
from apply_icons import split_status  # 名字里可能带 🟡/🔴 状态标记，识别族名要先剥掉


def split_icon(name):
    m = re.match(r"^([^\w\u4e00-\u9fff\ufe0f]+)\s*(.*)$", name)
    return (m.group(1), m.group(2)) if m and m.group(2) else ("", name)


def entry(url):
    """给同名族条目一个可读的入口标识（域名或 gh-proxy 的 用户名/仓库）"""
    sp = urlsplit(url)
    host = (sp.hostname or "").replace("www.", "")
    path = unquote(sp.path or "")
    if host in ("gh-proxy.com", "gh-proxy.org", "ghfast.top", "g.3344550.xyz"):
        m = re.search(r"raw\.githubusercontent\.com/([^/]+)/([^/]+)", url)
        if m:
            return "{}/{}".format(m.group(1), m.group(2))
    if path and path != "/":
        tail = path.rstrip("/").split("/")[-1]
        if tail:
            return "{}/{}".format(host, tail[:18])
    return host


def band(v):
    if v is None:
        return "未知"
    if v < 0.3:
        return "极速"
    if v < 1:
        return "快速"
    if v < 2:
        return "常规"
    return "偏慢"


def main():
    urls = json.load(open(MAIN, encoding="utf-8"))["urls"]
    recs = []
    if os.path.exists(SPEED):
        s = json.load(open(SPEED, encoding="utf-8"))
        recs = s if isinstance(s, list) else s.get("results", [])
    else:
        # speed_results.json 已不随仓库保存（测速快照），没有它时不做分档，
        # 避免把「全部常规」这种退化结果悄悄写进文档。
        print("[提示] 无 speed_results.json，本次不分速度档；需要分区请先跑 speed_sort.py")
    sec = {r["url"]: (r.get("sec"), r.get("max")) for r in recs if r.get("url")}

    rows = []
    for i, x in enumerate(urls):
        # 带标记的名字不能直接拆图标：🟡🔥饭太硬1·待测 会被拆成「🟡🔥」+「饭太硬1·待测」，
        # 族名判定随之失效。识别用干净名字，展示仍用原名（带标记能看出状态）。
        clean, _, _ = split_status(x["name"])
        ic, base = split_icon(clean)
        fam = re.sub(r"\d+$", "", base)
        s, mx = sec.get(x["url"], (None, None))
        rows.append(dict(no=i + 1, name=x["name"], base=base, fam=fam, icon=ic,
                         url=x["url"], sec=s, mx=mx, ent=entry(x["url"])))

    # 分区按「族首耗时」判断：同族入口在清单里是紧挨着的，若按各自实测耗时分区，
    # 一个 0.23s 一个 3.5s 就会被拆到两张表里，看起来又散了。
    head_sec = {}
    for r in rows:
        head_sec.setdefault(r["fam"], r["sec"])
    for r in rows:
        r["zone"] = band(head_sec.get(r["fam"], r["sec"]))

    fam_count = Counter(r["fam"] for r in rows)
    fams = {k: v for k, v in fam_count.items() if v > 1}
    cnt = Counter(band(r["sec"]) for r in rows)

    out = []
    A = out.append
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    A("# 影视仓接口清单（按响应速度排序）")
    A("")
    A("> **同族容错**：同一条线路的多个入口，**名字前面相同、后面用数字区分**"
      "（如 `🔥饭太硬1` ~ `🔥饭太硬4`），**族内图标完全一致**，跨族图标不重复。")
    A("")
    A("> **排布**：**同族入口紧挨在一起，不拆开**（族内按实测速度先后）；饭太硬族固定置顶（第 1~%d 位），"
      "其余按**实测响应耗时（中位数）升序**排列。" % TOP)
    A("")
    A("> **分区**：按**族首（该族第一条）耗时**归区。同族各入口挂在同一区，"
      "所以偶尔会看到某条耗时偏高的入口也排在同一族里——这是为了不打断同族的连续性。")
    A("")
    A("> **去重**：仅剔除**完全同一地址**；域名或路径不同（即使指向同一份配置）一律保留。")
    A("")
    A("生成时间：%s ｜ 数据源：`影视仓接口汇总_有效.json`" % now)
    A("")
    A("> **状态标记**：可疑线路直接在名字上标注，`待测·`（第 1 次判无效，可能只是抖动）、"
      "`待删·`（连续第 2 次，下一轮就删），恢复有效即自动还原。用中文前缀而不是红黄灯，"
      "是因为 🟡（U+1F7E1）属 Unicode 12，老电视盒子字体里没有，会显示成方框。")
    A("")
    A("## 统计")
    A("")
    A("- 条目总数：**%d 条**（URL 唯一）" % len(rows))
    A("- 不同名字：**%d 个**（同族按序号区分，跨族图标不重复）" % len({r["name"] for r in rows}))
    A("- 多入口族：**%d 族 / %d 条**" % (len(fams), sum(fams.values())))
    for k in sorted(fams, key=lambda x: (-fams[x], x)):
        members = [r for r in rows if r["fam"] == k]
        A("  - 「%s」%d 条：%s（图标 %s）" % (
            k, len(members), "、".join(r["ent"] for r in members), members[0]["icon"] or "-"))
    A("- 累计已清除（失效 / 无法解析 / 过慢 / 同址重复）：见文末")
    A("")
    A("## 分区统计")
    A("")
    A("| 分区 | 条数 |")
    A("|---|---|")
    A("| 🔥 置顶区（饭太硬族，固定 1~%d 位） | %d |" % (TOP, min(TOP, len(rows))))
    zc = Counter(r["zone"] for r in rows[TOP:])
    A("| ⚡ 极速区（族首 < 0.3s） | %d |" % zc["极速"])
    A("| 🚀 快速区（族首 0.3 ~ 1s） | %d |" % zc["快速"])
    A("| 🙂 常规区（族首 1 ~ 2s） | %d |" % zc["常规"])
    A("| 🐢 偏慢区（族首 ≥ 2s） | %d |" % zc["偏慢"])
    A("| **合计** | **%d** |" % len(rows))
    A("")
    vals = [r["sec"] for r in rows if r["sec"] is not None]
    if vals:
        vals.sort()
        A("实测耗时：最快 %.2fs ｜ 中位 %.2fs ｜ 最慢 %.2fs（同族入口挂族首所在区，故与实测区间略有出入）"
          % (vals[0], vals[len(vals) // 2], vals[-1]))
        A("")

    head = ["| 序号 | 线路名称 | 入口 | 中位耗时 | 最差耗时 |", "|---|---|---|---|---|"]

    def row_of(r):
        return "| %d | %s | %s | %s | %s |" % (
            r["no"], r["name"], r["ent"],
            "%.2fs" % r["sec"] if r["sec"] is not None else "-",
            "%.2fs" % r["mx"] if r["mx"] is not None else "-")

    A("## 🔥 置顶区（饭太硬族，第 1~%d 位）" % TOP)
    A("")
    out.extend(head)
    for r in rows[:TOP]:
        A(row_of(r))
    A("")

    def table(title, zone):
        A("## " + title)
        A("")
        out.extend(head)
        for r in rows:
            if r["sec"] is None or r["no"] <= TOP:
                continue
            if r["zone"] == zone:
                A(row_of(r))
        A("")

    table("⚡ 极速区（< 0.3s）", "极速")
    table("🚀 快速区（0.3 ~ 1s）", "快速")
    table("🙂 常规区（1 ~ 2s）", "常规")
    table("🐢 偏慢区（≥ 2s）", "偏慢")

    A("## 说明")
    A("")
    A("- 名字与图标由 `apply_icons.py` 生成：**同族名字前缀相同、后缀数字区分，族内图标一致**；"
      "跨族图标不重复；映射存 `icons.json`（**键为 URL**，避免同名条目互相覆盖）。")
    A("- 编号按清单顺序分配，重跑 `apply_icons.py` 会自动补号；某条被定期检查删除后，下次重跑不留空洞。")
    A("- 同族多个入口即使内容相同也保留——它们就是容错的备胎，一条挂了自动换下一条。")
    A("- 重新测速排序：`python speed_sort.py`；内容级校验：`python check_links.py --dry-run`；"
      "重新生成本文档：`python gen_doc.py`。")
    A("")

    new_md = "\n".join(out)

    # 保留文末「累计已清除清单」
    tail = TAIL_MARK + "\n"
    if os.path.exists(DOC):
        old = open(DOC, encoding="utf-8").read()
        i = old.find(TAIL_MARK)
        if i >= 0:
            tail = old[i:]

    with open(DOC, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new_md + "\n" + tail)
    print("已生成 {}（{} 行）".format(os.path.basename(DOC), (new_md + tail).count("\n") + 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
