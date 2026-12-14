#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把本目录的文件通过 GitHub API 一次性提交到 DHB448/KSJ2（不依赖 git）
只提交内容有变化的文件，整个更新压成 1 个 commit。

令牌读取顺序:
  1. 环境变量 GITHUB_TOKEN
  2. %USERPROFILE%\\.ksj2\\token.txt   (Windows)
  3. ~/.ksj2/token.txt
"""
import base64
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OWNER, REPO, BRANCH = "DHB448", "KSJ2", "main"
FILES = ["probe.py", "channels.json", "channels_pool.json", "sources.json", "pool.json",
         "fails.json", "report.md", "README.md", "push_github.py", "update_daily.ps1",
         "blocked.json", "pinned.json"]
# 只做"首次创建"，之后以网页上的内容为准，避免覆盖你自己加的条目
CREATE_ONLY = {"blocked.json"}
# 已经废弃、需要从仓库里删掉的文件（注意：pinned.json 现在是「永不删除名单」，不能删）
DELETE = ["top15.json", "manual_multi.json", "manual_single.json"]
COMMIT_MSG = "chore: 定时测速更新 channels.json"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
API = "https://api.github.com"


def read_token():
    t = (os.environ.get("GITHUB_TOKEN") or "").strip()
    if t:
        return t
    home = os.path.expanduser("~")
    for p in (os.path.join(home, ".ksj2", "token.txt"), os.path.join(home, "_ksj2_token.txt")):
        if os.path.isfile(p):
            with open(p, "r", encoding="utf-8-sig") as f:
                t = f.read().strip()
            if t:
                return t
    return ""


def api(method, path, token, payload=None):
    url = path if path.startswith("http") else API + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "KSJ2-probe")
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
        body = r.read().decode("utf-8")
        return (json.loads(body) if body else {})


def remote_files(token):
    """返回 {path: base64内容}，用于判断哪些文件真的变了"""
    out = {}
    try:
        code = api("GET", f"/repos/{OWNER}/{REPO}/git/trees/{BRANCH}?recursive=1", token)
    except urllib.error.HTTPError:
        return out, None
    for node in code.get("tree", []):
        if node.get("type") != "blob":
            continue
        try:
            j = api("GET", f"/repos/{OWNER}/{REPO}/contents/{node['path']}?ref={BRANCH}", token)
            out[node["path"]] = j.get("content", "").replace("\n", "")
        except Exception:
            pass
    return out, code.get("sha")


def main():
    force = set()
    argv = sys.argv[1:]
    if "--force" in argv:
        i = argv.index("--force")
        if i + 1 < len(argv):
            force = {p.strip() for p in argv[i + 1].replace(",", " ").split() if p.strip()}
    token = read_token()
    if not token:
        print("找不到令牌：请设置 GITHUB_TOKEN 或写入 %USERPROFILE%\\.ksj2\\token.txt")
        sys.exit(2)
    here = os.path.dirname(os.path.abspath(__file__))

    changed = {}
    for rel in FILES:
        src = os.path.join(here, rel.replace("/", os.sep))
        if not os.path.isfile(src):
            continue
        with open(src, "rb") as f:
            data = f.read()
        changed[rel] = base64.b64encode(data).decode("ascii")

    if not changed:
        print("没有可提交的文件")
        return

    remote, _ = remote_files(token)
    diff = []
    for p, c in changed.items():
        if remote.get(p) == c:
            continue
        if p in CREATE_ONLY and p in remote and p not in force:
            print(f"保留远端 {p}（只新建，不覆盖）")
            continue
        diff.append(p)
    gone = [p for p in DELETE if p in remote]
    if not diff and not gone:
        print("内容与远端一致，无需提交")
        return

    # 取当前 commit 作为父提交
    try:
        ref = api("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}", token)
        parent = ref["object"]["sha"]
        base_tree = api("GET", f"/repos/{OWNER}/{REPO}/git/commits/{parent}", token)["tree"]["sha"]
        parents = [parent]
    except urllib.error.HTTPError:
        base_tree, parents = None, []

    entries = []
    for rel in diff:
        blob = api("POST", f"/repos/{OWNER}/{REPO}/git/blobs", token,
                   {"content": changed[rel], "encoding": "base64"})
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    for rel in gone:
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": None})

    tree_payload = {"tree": entries}
    if base_tree:
        tree_payload["base_tree"] = base_tree
    tree = api("POST", f"/repos/{OWNER}/{REPO}/git/trees", token, tree_payload)

    msg = COMMIT_MSG + " " + time.strftime("%Y-%m-%d %H:%M")
    commit = api("POST", f"/repos/{OWNER}/{REPO}/git/commits", token,
                 {"message": msg, "tree": tree["sha"], "parents": parents})

    if parents:
        api("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}", token,
            {"sha": commit["sha"], "force": False})
    else:
        api("POST", f"/repos/{OWNER}/{REPO}/git/refs", token,
            {"ref": f"refs/heads/{BRANCH}", "sha": commit["sha"]})

    print(f"已提交 {len(diff)} 个文件: {', '.join(diff)}  -> {commit['sha'][:7]}")
    if gone:
        print(f"已删除 {len(gone)} 个废弃文件: {', '.join(gone)}")


if __name__ == "__main__":
    main()