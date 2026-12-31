#!/usr/bin/env python3
"""自动修复 TVBox/影视仓配置 JSON 的三类常见语法错误：
1. 字符串内未转义的裸控制字符（换行、回车、制表符）
2. 字符串外夹带的 // 行注释（不会误伤 http:// 等 URL）
3. 数组/对象末尾的尾逗号

用法：python3 fix_json.py <file1.json> [file2.json ...]
修复成功会原地写回文件；若仍无法解析则输出行号列号并以非零码退出。
在 GitHub Actions 中运行时会把 changed=true/false 写入 GITHUB_OUTPUT。
"""

import json
import os
import sys


def escape_raw_controls(text: str) -> str:
    """把字符串字面量内部未转义的裸控制字符转成合法 JSON 转义。"""
    out = []
    in_str = False
    esc = False
    # TVBox 配置里的裸换行通常出现在正则中，按 \\n（两个反斜杠+n）补全，
    # 与同一配置中 \\r*\\n* 的写法保持一致，交给正则引擎解释换行
    mapping = {"\n": "\\\\n", "\r": "\\\\r", "\t": "\\\\t"}
    for ch in text:
        if in_str:
            if esc:
                out.append(ch)
                esc = False
            elif ch == "\\":
                out.append(ch)
                esc = True
            elif ch == '"':
                out.append(ch)
                in_str = False
            elif ord(ch) < 0x20:
                out.append(mapping.get(ch, f"\\u{ord(ch):04x}"))
            else:
                out.append(ch)
        else:
            out.append(ch)
            if ch == '"':
                in_str = True
    return "".join(out)


def strip_line_comments(text: str) -> str:
    """删除字符串外的 // 行注释，保留其后的换行符。"""
    out = []
    i = 0
    n = len(text)
    in_str = False
    esc = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
        elif ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def strip_trailing_commas(text: str) -> str:
    """删除 } 或 ] 前紧邻的尾逗号，不动字符串内的逗号。"""
    out = []
    in_str = False
    esc = False
    for ch in text:
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            continue
        if ch in "}]":
            k = len(out) - 1
            while k >= 0 and out[k].isspace():
                k -= 1
            if k >= 0 and out[k] == ",":
                out[k] = ""
            out.append(ch)
            continue
        out.append(ch)
    return "".join(out)


# 顺序很重要：先删注释（注释里可能有孤立引号会干扰字符串状态机），再转义裸控制字符
FIXERS = [
    ("移除 // 行注释", strip_line_comments),
    ("裸控制字符转义", escape_raw_controls),
    ("移除尾逗号", strip_trailing_commas),
]


def repair(text: str):
    current = text
    applied = []
    for name, fn in FIXERS:
        candidate = fn(current)
        if candidate == current:
            continue
        applied.append(name)
        current = candidate
        try:
            json.loads(current)
            return current, applied, True
        except json.JSONDecodeError:
            continue
    return current, applied, False


def main() -> int:
    paths = sys.argv[1:]
    if not paths:
        print("用法: python3 fix_json.py <file> ...")
        return 2

    changed = False
    failed = False
    for path in paths:
        with open(path, encoding="utf-8", newline="") as f:
            original = f.read()
        try:
            json.loads(original)
            print(f"[OK] {path}: JSON 已合法，无需修改")
            continue
        except json.JSONDecodeError as e:
            print(f"[ERR] {path}: 原始 JSON 不合法 —— {e}")

        fixed, applied, ok = repair(original)
        if not ok:
            print(f"[FAIL] {path}: 自动修复后仍不合法，需人工检查")
            failed = True
            continue
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(fixed)
        changed = True
        print(f"[FIXED] {path}: 已修复 -> {'、'.join(applied)}")

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as f:
            f.write(f"changed={'true' if changed else 'false'}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
