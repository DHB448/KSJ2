#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
给「可疑线路」打状态标记（直接写进主清单）
==========================================
影视仓只渲染 name 一个字段，没有单独的图标或备注位，所以「这条可能失效」
只能写进名字里。这就是为什么对外的直链本身要带标记 —— 换个文件就看不到状态了。

标记口径（与 pending_removal.json 的计数对齐，满 3 次删除）
  正常        待删标记会消失，回到 🔥饭太硬1
  1 次判无效  待测·🔥饭太硬1     再失败一次就要删
  2 次仍无效  待删·🔥饭太硬1     下一轮就删
  3 次仍无效  直接从清单删除（本脚本不再涉及）
  恢复有效    计数清零，标记自动消失

为什么默认用中文前缀而不是红黄灯：
  🟡 是 U+1F7E1，Unicode 12.0（2019）才加入，老电视盒子的系统字体里没有这个码位，
  只显示成方框（豆腐块）；🔴 虽老一点，但同批字体不齐的情况很常见。
  中文汉字在中文盒子上必然有字体，永远不会有这个问题，而且不认识 emoji 的人也看得懂。
  另外前缀在名字最前面，电视列表从尾部截断时也不会被切掉（后缀会）。

样式可切换（不同盒子字体覆盖差别很大，实测为准）：
  cjk    待测·🔥饭太硬1        纯中文前缀（默认，最稳）
  light  🟡🔥饭太硬1·待测      原红黄灯 + 后缀，只留给字体较新的设备
  old    ⚠🔥饭太硬1·待测       老 emoji（Unicode 6.0 前，比红黄灯覆盖广）
  sym    △🔥饭太硬1·待测       GB2312 几何符号，任何中文字体都有

用法：
  python apply_status.py                 # 用保存在 mark_style.json 的样式重写清单
  python apply_status.py --dry-run       # 只打印，不写文件
  python apply_status.py --style old     # 换样式并记住（下次自动沿用）
  python apply_status.py --emit-test     # 生成 marker_test.json，导到电视上比对哪种能显示
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_icons import split_status  # 复用标记拆分（含前缀灯与后缀文字）

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, "影视仓接口汇总_有效.json")
ALIAS = os.path.join(BASE, "yingshicang.json")
STATE = os.path.join(BASE, "pending_removal.json")
STYLE_FILE = os.path.join(BASE, "mark_style.json")
TEST_FILE = os.path.join(BASE, "marker_test.json")

DEFAULT_STYLE = "cjk"

# style -> (1 次前缀, 1 次后缀, 2 次前缀, 2 次后缀)
STYLES = {
    "cjk": ("待测·", "", "待删·", ""),
    "light": ("🟡", "·待测", "🔴", "·待删"),
    "old": ("⚠", "·待测", "❌", "·待删"),
    "sym": ("△", "·待测", "▲", "·待删"),
}


def load_style():
    """优先级：环境变量 > mark_style.json > 默认 cjk"""
    env = (os.environ.get("MARK_STYLE") or "").strip().lower()
    if env in STYLES:
        return env
    if os.path.exists(STYLE_FILE):
        try:
            s = (json.load(open(STYLE_FILE, encoding="utf-8-sig")).get("style") or "").lower()
            if s in STYLES:
                return s
        except Exception:
            pass
    return DEFAULT_STYLE


def save_style(style):
    with open(STYLE_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"style": style, "note": "apply_status.py 的标记样式；改这里等价于 --style"},
                  f, ensure_ascii=False, indent=2)
        f.write("\n")


def load_state():
    if not os.path.exists(STATE):
        return {}
    try:
        d = json.load(open(STATE, encoding="utf-8-sig"))
        return {it["url"]: it for it in d.get("items", []) if it.get("url")}
    except Exception:
        return {}


def strike_of(item):
    """取该项的失败次数：URL 级与站点级取较大者（两者任一到 3 就删）"""
    return max(int(item.get("strikes") or 0), int(item.get("probe_strikes") or 0))


def mark(name, level, style=DEFAULT_STYLE):
    """按失败次数返回带标记的名字"""
    clean, _, _ = split_status(name)
    if level <= 0:
        return clean
    p1, s1, p2, s2 = STYLES.get(style, STYLES[DEFAULT_STYLE])
    if level == 1:
        return p1 + clean + s1
    return p2 + clean + s2


# 供电视端实测的候选字符：从最稳到最花，按「大概率能显示」排序
TEST_CASES = [
    ("待测·", "中文前缀 待测·"),
    ("[待测]", "方括号中文 [待测]"),
    ("△", "空三角 U+25B3 GB2312"),
    ("▲", "实三角 U+25B2 GB2312"),
    ("○", "空圆 U+25CB GB2312"),
    ("●", "实圆 U+25CF GB2312"),
    ("※", "米字号 U+203B GB2312"),
    ("★", "实心星 U+2605 GB2312"),
    ("⚠", "警告 U+26A0 Unicode4.0"),
    ("❌", "叉 U+274C Unicode6.0"),
    ("⛔", "禁行 U+26D4 Unicode5.2"),
    ("🚫", "禁止 U+1F6AB Unicode6.0"),
    ("❗", "感叹 U+2757 Unicode5.2"),
    ("🈲", "禁字牌 U+1F232 CJK兼容"),
    ("🉑", "可字牌 U+1F239 CJK兼容"),
    ("🟡", "黄灯 U+1F7E1 Unicode12 新版才有"),
    ("🔴", "红灯 U+1F534 Unicode6.0"),
]


def emit_test():
    """生成一份「标记字符测试」清单，导进电视盒子的影视仓看哪几个能显示。

    每行一个候选字符 + 说明，能显示的会显示成图形/汉字，显示不了的会是方框或空白。
    """
    urls = []
    for i, (ch, desc) in enumerate(TEST_CASES, 1):
        urls.append({"name": "%s %02d-%s" % (ch, i, desc),
                     "url": "https://example.com/marker-test/%d" % i})
    with open(TEST_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"urls": urls}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("已生成 %s（%d 行）" % (os.path.basename(TEST_FILE), len(urls)))
    print("导进影视仓后逐行看：能显示图形的说明字体支持，显示方框/空白的说明不支持。")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只打印，不写文件")
    ap.add_argument("--style", choices=sorted(STYLES), help="切换标记样式并记住")
    ap.add_argument("--emit-test", action="store_true", help="生成 marker_test.json 供电视端比对")
    a = ap.parse_args()

    if a.emit_test:
        return emit_test()

    style = a.style or load_style()
    if a.style and not a.dry_run:
        save_style(style)

    if not os.path.exists(MAIN):
        print("[ERROR] 找不到主清单:", MAIN)
        return 1
    items = json.load(open(MAIN, encoding="utf-8-sig"))["urls"]
    state = load_state()

    out, n_obs, n_susp = [], 0, 0
    for x in items:
        st = state.get(x["url"])
        lv = strike_of(st) if st else 0
        name = mark(x["name"], lv, style)
        if lv == 1:
            n_obs += 1
        elif lv >= 2:
            n_susp += 1
        out.append({"name": name, "url": x["url"]})

    p1, _, p2, _ = STYLES[style]
    print("清单状态：{} 条 | 样式 {}（{} / {}）| 待测 {} | 待删 {}".format(
        len(out), style, p1, p2, n_obs, n_susp))
    for x in out:
        n = x["name"]
        if n.startswith((p1, p2)):
            print("  " + n)

    if a.dry_run:
        print("\n[DRY-RUN] 未写入。")
        return 0

    for p in (MAIN, ALIAS):
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"urls": out}, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
