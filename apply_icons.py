#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
给线路名加唯一图标 + 同族编号归名
================================
命名规则：
1. **同一族的多个入口，名字前面相同、后面用数字区分**：
   「🔥饭太硬1」「🔥饭太硬2」「🔥饭太硬3」「🔥饭太硬4」；
   单入口的族不加数字，直接叫「🍪时光」。
2. **族内图标完全一致**（一族一图标），跨族图标不重复，方便在影视仓里一眼认出是哪家。
3. 编号按**清单顺序**（饭太硬族置顶，其余按速度升序），可重复执行：
   删掉一条后重跑，后面的会自动补号，不留空洞。
4. 图标映射持久化到 `icons.json`，**键为线路 URL**（不能用名字做键——同族同名会互相覆盖），
   保证重跑、重排、增删都不换图标。
5. 新增线路若属于已有族，自动继承该族图标并排进编号；否则从图标池挑一个没被占用。

用法：
  python apply_icons.py            # 应用并写回清单
  python apply_icons.py --dry-run  # 只打印方案，不改文件
"""
import argparse
import json
import os
import re
import sys
import unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, "影视仓接口汇总_有效.json")
ALIAS = os.path.join(BASE, "yingshicang.json")
ICONS = os.path.join(BASE, "icons.json")

# 同族归一：各种写法的名字 -> 族名。
# 新增一族时，在这里把它的历次叫法都映射到同一个族名即可。
FAMILY_ALIAS = {
    # 饭太硬
    "饭太硬备用": "饭太硬", "饭太硬备用1": "饭太硬", "饭太硬备用2": "饭太硬",
    "饭太硬备用3": "饭太硬", "饭太硬备用4": "饭太硬", "饭太硬备用5": "饭太硬",
    "饭硬专线": "饭太硬", "饭硬专线1": "饭太硬", "饭硬专线2": "饭太硬",
    # 肥猫
    "肥猫线路": "肥猫", "肥猫线路①": "肥猫", "肥猫线路②": "肥猫", "肥猫线路③": "肥猫",
    "肥猫备用": "肥猫", "肥猫备用1": "肥猫", "肥猫备线": "肥猫",
    # 酷喵（15487 的 酷1/酷2/酷3/1.1 + meow 的 1.0；"酷喵看了么"是另一家，不在此列）
    "酷喵线路": "酷喵", "酷喵线路②": "酷喵", "酷喵线路③": "酷喵",
    "酷喵1.0线路（0812版）": "酷喵", "酷喵1.1线路（0815版）": "酷喵",
    # 东篱
    "东篱线路": "东篱", "东篱线路备用1": "东篱",
    # 天微
    "天微线路": "天微", "天微自用线路": "天微",
    # 时光
    "时光线路": "时光", "时光线路备用1": "时光",
}

# 已知族名（含别名表里的全部目标）；只有这些才会被「族名+数字」的形式识别回族
FAMILY_NAMES = set(FAMILY_ALIAS.values())

# 备用图标池（均为各大字体广泛支持的常见 emoji）
POOL = [
    "🔥", "⚡", "✨", "💎", "🌊", "🌈", "🌙", "☀️", "❄️", "🌸", "🌺", "🌻", "🌹", "🌷", "🍀", "🌴",
    "🍎", "🍐", "🍊", "🍋", "🍌", "🍉", "🍇", "🍓", "🍒", "🍑", "🥭", "🍍", "🥥", "🥝", "🍅", "🥑",
    "🌽", "🥕", "🍞", "🥐", "🧀", "🍖", "🍗", "🍔", "🍟", "🍕", "🌭", "🥪", "🌮", "🍜", "🍝", "🍣",
    "🍤", "🍦", "🍩", "🍪", "🎂", "🍰", "🍫", "🍬", "🍭", "🍿", "🍺", "🍷", "🥤", "☕", "🍵", "🧋",
    "🍚", "🍙", "🍨", "🍧", "🥧", "🍯", "🥛", "🧁", "🍡",
    "🐶", "🐱", "🐭", "🐰", "🦊", "🐻", "🐼", "🐨", "🐯", "🦁", "🐮", "🐷", "🐸", "🐵", "🐔", "🐧",
    "🐦", "🦆", "🦅", "🦉", "🦄", "🐝", "🦋", "🐌", "🐞", "🐢", "🐍", "🐙", "🦑", "🦐", "🦀", "🐠",
    "🐟", "🐬", "🐳", "🦈", "🐊", "🐆", "🐘", "🦍", "🐒", "🦓", "🦒", "🐑", "🐎", "🦌", "🐕", "🐈",
    "🦔", "🦇", "🐓", "🕊️", "🐲", "🎯", "🎲", "🎰", "🎸", "🎹", "🎺", "🎻", "🥁", "📱", "💻", "💾",
    "💿", "📷", "📺", "📻", "⏰", "⌚", "🧭", "🔦", "🔍", "🔑", "🔒", "🔨", "⚙️", "🧲", "💰", "🎁",
    "🎈", "🎉", "🎊", "🏆", "🥇", "🥈", "🥉", "⭐", "🌟", "⚽", "🏀", "🏈", "🎾", "🏐", "🎱", "🏓",
    "🏸", "🥊", "🛡️", "🗡️", "🏹", "🪁", "🧩", "🎨", "🖌️", "📚", "📖", "✏️", "📌", "📎", "🗂️", "📦",
    "🚗", "🚕", "🚙", "🚌", "🚑", "🚒", "🚜", "🛵", "🚲", "✈️", "🚁", "⛵", "🚤", "🛸", "🚂", "🚀",
]


# ---- 状态标记 ----
# 影视仓只渲染 name 字段（没有单独的图标/备注字段），所以「这条可能失效」只能写进名字里。
# 由 apply_status.py 写入主清单，这里负责识别并原样还原，避免重跑时被当成族名。
#
# 这里必须列出「所有用过的写法」：换样式后旧标记若剥不掉，会被当成族名的一部分，
# 导致同族识别失败、编号从头排（🔴🔥饭太硬1 变成新族「饭太硬1·待删」）。
STATUS_PREFIX = (
    # cjk 样式（默认）：纯中文前缀，中文盒子必定能渲染
    "待测·", "待删·",
    # 早期 emoji 样式（🟡=U+1F7E1 是 Unicode 12，老电视盒子字体里没有，会显示成方框）
    "🟡", "🔴",
    # 老 emoji 样式（都是 Unicode 6.0 之前，覆盖面大得多）
    "⚠️", "⚠", "❌", "⛔", "🚫", "❗",
    # 几何符号样式（GB2312 字符集内，任何中文字体都有）
    "△", "▲", "○", "●",
)
STATUS_SUFFIX = ("·待测", "·待删", "(待测)", "(待删)", "（待测）", "（待删）")


def split_status(name):
    """拆出 (纯名字, 前缀灯, 后缀文字)。三部分分开返回，因为要分别拼回名字首尾。

    待测·🔥饭太硬1      第 1 次判无效，先看着（cjk 样式，默认）
    待删·🔥饭太硬1      连续第 2 次判无效，下一轮就删
    🟡🔥饭太硬1·待测    早期的「灯 + 后缀」写法，仍要能剥掉
    """
    n = name or ""
    pre = post = ""
    changed = True
    while changed and n:
        changed = False
        for p in STATUS_PREFIX:
            if n.startswith(p):
                pre = p
                n = n[len(p):].lstrip()
                changed = True
        for s in STATUS_SUFFIX:
            if n.endswith(s):
                post = s
                n = n[:-len(s)].rstrip()
                changed = True
    return n, pre, post


def has_icon(name):
    """判断名字是否已以 emoji 开头"""
    if not name:
        return False
    c = name[0]
    if unicodedata.category(c) in ("So", "Sk"):
        return True
    return ord(c) > 0x1F000 or ord(c) in (0x2B50, 0x2705, 0x2B55)


def split_icon(name):
    """拆成 (icon, 纯名字)；无图标时 icon 为空"""
    if has_icon(name):
        # 处理带变体选择符的 emoji（如 ☀️ = U+2600 U+FE0F）
        i = 1
        if len(name) > 1 and name[1] == "\ufe0f":
            i = 2
        return name[:i], name[i:]
    return "", name


def to_family(base):
    """把名字归到族：别名表 → 已知族名 → 「已知族名+数字」；都不是则返回 None"""
    if base in FAMILY_ALIAS:
        return FAMILY_ALIAS[base]
    if base in FAMILY_NAMES:
        return base
    m = re.match(r"^(.+?)\d+$", base)
    if m and m.group(1) in FAMILY_NAMES:
        return m.group(1)
    return None


def load_mapping():
    """载入图标映射。新格式键为 URL；兼容旧的「纯名字 -> 图标」格式。"""
    raw = {}
    if os.path.exists(ICONS):
        try:
            raw = json.load(open(ICONS, encoding="utf-8"))
        except Exception:
            raw = {}
    by_url, by_base = {}, {}
    for k, v in raw.items():
        if k.startswith(("http://", "https://")):
            by_url[k] = v
        else:
            by_base[k] = v
    return by_url, by_base


def group_by_family(urls):
    """把同族的多条入口收拢到相邻位置，其余顺序不变。

    做法：按现有顺序扫一遍，遇到某族的**第一个**入口，就把它其余入口一起
    紧跟输出（族内保持原有先后，即速度顺序）；已经在前面输出过的跳过。
    这样族的落点仍是该族最快那条的位置，整体速度排序基本不被打乱。
    """
    fams = []
    for x in urls:
        clean, _, _ = split_status(x["name"])
        _, base = split_icon(clean)
        fams.append(to_family(base))

    members = {}
    for x, f in zip(urls, fams):
        if f:
            members.setdefault(f, []).append(x)
    multi = {f for f, v in members.items() if len(v) > 1}

    out, done = [], set()
    for x, f in zip(urls, fams):
        if f in multi:
            if f in done:
                continue
            out.extend(members[f])
            done.add(f)
        else:
            out.append(x)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    items = json.load(open(MAIN, encoding="utf-8-sig"))["urls"]

    # 0) 同族入口聚拢：同名的几条必须紧挨着，否则在影视仓里看着像散落的源
    grouped = group_by_family(items)
    if [x["url"] for x in grouped] != [x["url"] for x in items]:
        moved = sum(1 for a, b in zip(items, grouped) if a["url"] != b["url"])
        print("  同族聚拢：{} 条位置调整（同族入口收拢到相邻）".format(moved))
        items = grouped

    # 1) 拆状态标记 + 拆图标 + 归族（标记原样留着，最后再拼回去）
    rows = []
    for x in items:
        clean, mpre, mpost = split_status(x["name"])
        icon, base = split_icon(clean)
        rows.append({"url": x["url"], "icon": icon, "orig": base,
                     "fam": to_family(base), "mpre": mpre, "mpost": mpost})

    # 2) 统计每族入口数，决定是否编号
    from collections import Counter
    fam_count = Counter(r["fam"] for r in rows if r["fam"])

    # 3) 生成最终名字：族内按清单顺序编号；单入口族不带数字
    seq = {}
    renamed = 0
    for r in rows:
        fam = r["fam"]
        if not fam:
            r["base"] = r["orig"]
            continue
        if fam_count[fam] > 1:
            seq[fam] = seq.get(fam, 0) + 1
            r["base"] = "{}{}".format(fam, seq[fam])
        else:
            r["base"] = fam
        if r["base"] != r["orig"]:
            renamed += 1

    # 打印改名明细
    for r in rows:
        if r["base"] != r["orig"]:
            print("  改名: {}{} -> {}{}".format(r["icon"], r["orig"], r["icon"], r["base"]))
    if renamed:
        print("  共改名 {} 条（同族加序号 / 别名归一）\n".format(renamed))

    by_url, by_base = load_mapping()

    # 4) 族内图标对齐：每族取清单中最靠前那条的图标，全族统一
    rep = {}
    for r in rows:
        key = r["fam"] or r["base"]
        if r["icon"]:
            rep.setdefault(key, r["icon"])
    for r in rows:
        key = r["fam"] or r["base"]
        want = rep.get(key)
        if want and r["icon"] != want:
            print("  族内对齐: {}{} -> {}{}".format(r["icon"] or "?", r["base"], want, r["base"]))
            r["icon"] = want

    # 5) 跨族图标唯一：不同族撞图标才需要换
    owner = {}
    used = set()
    dup_fix = []
    for r in rows:
        key = r["fam"] or r["base"]
        if not r["icon"]:
            continue
        if owner.get(r["icon"], key) != key:
            dup_fix.append(r)
            continue
        owner[r["icon"]] = key
        used.add(r["icon"])
        by_url.setdefault(r["url"], r["icon"])

    for r in dup_fix:
        print("  跨族图标冲突，换掉: {}{}".format(r["icon"], r["base"]))
        r["icon"] = ""

    # 6) 补图标：优先继承族图标，其次 URL/名字历史，最后从池里挑
    free = [e for e in POOL if e not in used]
    k = 0
    for r in rows:
        if r["icon"]:
            continue
        key = r["fam"] or r["base"]
        if rep.get(key):
            r["icon"] = rep[key]
            by_url[r["url"]] = r["icon"]
            continue
        cand = by_url.get(r["url"]) or by_base.get(r["orig"])
        if cand and cand not in used:
            r["icon"] = cand
            used.add(cand)
            rep.setdefault(key, cand)
            by_url[r["url"]] = cand
            continue
        while k < len(free) and free[k] in used:
            k += 1
        if k >= len(free):
            print("[WARN] 图标池不够用了：", r["base"])
            continue
        r["icon"] = free[k]
        used.add(r["icon"])
        rep.setdefault(key, free[k])
        by_url[r["url"]] = free[k]
        k += 1

    # 状态标记拼回：灯在最前、文字在最后，中间是「原图标 + 族名」
    final = [{"name": r["mpre"] + r["icon"] + r["base"] + r["mpost"], "url": r["url"]}
             for r in rows]

    # 7) 校验：名字唯一、URL 唯一、一族一图标
    names = [f["name"] for f in final]
    urls = [f["url"] for f in final]
    icon_to_key, clash = {}, []
    for r in rows:
        key = r["fam"] or r["base"]
        if r["icon"] in icon_to_key and icon_to_key[r["icon"]] != key:
            clash.append((r["icon"], icon_to_key[r["icon"]], key))
        icon_to_key[r["icon"]] = key

    fams = {k: v for k, v in fam_count.items() if v > 1}
    print("\n共 {} 条 | 名字唯一: {} | URL 唯一: {} | 一族一图标: {}".format(
        len(final), len(set(names)) == len(names), len(set(urls)) == len(urls),
        "是" if not clash else clash))
    if len(set(names)) != len(names):
        print("  重名:", [k for k, v in Counter(names).items() if v > 1])
    if len(set(urls)) != len(urls):
        print("  重复 URL:", [k for k, v in Counter(urls).items() if v > 1])
    if fams:
        print("  多入口族:", ", ".join("{}×{}".format(k, v) for k, v in fams.items()))

    for i, f in enumerate(final, 1):
        print("  {:>2}. {}".format(i, f["name"]))

    if args.dry_run:
        print("\n[DRY-RUN] 未写入。")
        return 0

    for p in (MAIN, ALIAS):
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"urls": final}, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    with open(ICONS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(by_url, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")
    print("\n已写回清单与 icons.json（映射 {} 条，键为 URL）".format(len(by_url)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
