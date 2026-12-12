#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把本目录的文件通过 GitHub API 提交到 DHB448/KSJ2（不依赖 git）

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
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OWNER, REPO, BRANCH = "DHB448", "KSJ2", "main"
FILES = ["probe.py", "top15.json", "report.md", "README.md", "push_github.py",
         "update_daily.ps1", ".github/workflows/probe.yml"]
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
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        return r.status, json.loads(r.read().decode("utf-8") or "{}")


def get_sha(path, token):
    try:
        code, j = api("GET", f"/repos/{OWNER}/{REPO}/contents/{path}?ref={BRANCH}", token)
        return j.get("sha")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def main():
    token = read_token()
    if not token:
        print("找不到 GitHub 令牌：请设置环境变量 GITHUB_TOKEN 或写入 %USERPROFILE%\\.ksj2\\token.txt")
        sys.exit(2)
    here = os.path.dirname(os.path.abspath(__file__))
    changed = 0
    for rel in FILES:
        src = os.path.join(here, rel.replace("/", os.sep))
        if not os.path.isfile(src):
            print(f"跳过(不存在) {rel}")
            continue
        with open(src, "rb") as f:
            content = base64.b64encode(f.read()).decode("ascii")
        sha = get_sha(rel, token)
        payload = {"message": f"chore: 每日测速更新 {rel}", "content": content, "branch": BRANCH}
        if sha:
            payload["sha"] = sha
        try:
            code, j = api("PUT", f"/repos/{OWNER}/{REPO}/contents/{rel}", token, payload)
            print(f"OK  {rel}  -> {j.get('commit', {}).get('sha', '')[:7]}")
            changed += 1
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            print(f"FAIL {rel}  HTTP {e.code} {body}")
    print(f"完成，本次提交 {changed} 个文件")


if __name__ == "__main__":
    main()