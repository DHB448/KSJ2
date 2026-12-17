import hashlib
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
REQ = os.path.join(ROOT, "make", "request.json")
OUT_DIR = os.path.join(ROOT, "single")
RESULT = os.path.join(ROOT, "make", "result.json")


def lenient_json(text):
    """去掉 BOM、// 注释、行尾多余逗号后再解析"""
    t = text.lstrip("\ufeff")
    t = re.sub(r"^\s*//.*$", "", t, flags=re.M)
    t = re.sub(r",(\s*[}\]])", r"\1", t)
    return json.loads(t)


def slug_of(name, file_hint=""):
    if file_hint:
        s = re.sub(r"[^0-9A-Za-z_-]", "", file_hint)
        if s:
            return s
    s = re.sub(r"[^0-9A-Za-z_-]", "", name)
    if not s:
        s = "repo-" + hashlib.md5(name.encode()).hexdigest()[:6]
    return s[:40]


def main():
    if not os.path.exists(REQ):
        print("没有 make/request.json")
        return 1
    req = lenient_json(open(REQ, encoding="utf-8-sig").read())

    name = (req.get("name") or "").strip()
    code = req.get("code")
    file_hint = (req.get("file") or "").strip()

    res = {"ok": False, "time": time.strftime("%Y-%m-%d %H:%M:%S")}

    if not name:
        res["error"] = "缺少 name（单仓名）"
    elif code in (None, "", [], {}):
        res["error"] = "缺少 code（要包装的 JSON 内容）"
    else:
        try:
            data = lenient_json(code) if isinstance(code, str) else code
        except Exception as e:
            data = None
            res["error"] = f"code 不是合法 JSON：{type(e).__name__} {e}"

        if data is not None:
            if isinstance(data, list):
                data = {"sites": data}
            if not isinstance(data, dict):
                res["error"] = "code 必须是 JSON 对象或站点数组"
            elif "urls" in data and "sites" not in data:
                res["error"] = "这是多仓（含 urls），请贴单个线路的配置内容（含 sites）"
            elif not isinstance(data.get("sites"), list) or not data["sites"]:
                res["error"] = "配置里没有 sites 数组，或它是空的"
            else:
                # 相对路径（./xxx）自动改成仓库里的绝对地址，配置放哪都能取到
                assets = (req.get("assets") or "").strip().strip("/")
                n_fix = 0
                if assets:
                    base = "https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/" + assets

                    def fix(x):
                        nonlocal n_fix
                        if isinstance(x, str):
                            if x.startswith("./"):
                                n_fix += 1
                                return base + x[1:]
                            return x
                        if isinstance(x, list):
                            return [fix(i) for i in x]
                        if isinstance(x, dict):
                            return {k: fix(v) for k, v in x.items()}
                        return x

                    data = fix(data)

                data["name"] = name
                slug = slug_of(name, file_hint)
                os.makedirs(OUT_DIR, exist_ok=True)
                out = os.path.join(OUT_DIR, slug + ".json")
                json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

                rel = f"single/{slug}.json"
                res.update({
                    "ok": True,
                    "name": name,
                    "file": rel,
                    "raw": "https://raw.githubusercontent.com/DHB448/KSJ2/main/" + rel,
                    "proxy": "https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/" + rel,
                    "sites": len(data["sites"]),
                    "lives": len(data.get("lives") or []),
                    "has_spider": bool(data.get("spider")),
                })
                rel_refs = []
                for s in data["sites"]:
                    for k in ("jar", "api"):
                        v = s.get(k)
                        if isinstance(v, str) and v.startswith("./"):
                            rel_refs.append(v)
                if n_fix:
                    res["fixed_relative"] = n_fix
                if rel_refs:
                    res["warn"] = f"还有 {len(rel_refs)} 处相对路径没改（没设 assets）"

                # 累积清单：同名 file 覆盖自己的条目，其它条目全部保留
                idx_path = os.path.join(OUT_DIR, "index.json")
                items = []
                if os.path.exists(idx_path):
                    try:
                        old = json.load(open(idx_path, encoding="utf-8"))
                        items = old.get("items", old if isinstance(old, list) else [])
                    except Exception:
                        items = []
                items = [i for i in items if i.get("file") != rel]
                items.insert(0, {
                    "name": name,
                    "file": rel,
                    "url": res["proxy"],
                    "sites": res["sites"],
                    "lives": res["lives"],
                    "time": res["time"],
                })
                json.dump({"count": len(items), "items": items},
                          open(idx_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

                # 多仓总入口：把历次生成过的单仓全部累加成一条多仓地址
                agg = {
                    "name": "KSJ2 单仓合集",
                    "urls": [{"name": i["name"], "url": i["url"]} for i in items],
                }
                json.dump(agg, open(os.path.join(OUT_DIR, "all.json"), "w", encoding="utf-8"),
                          ensure_ascii=False, indent=2)
                res["total"] = len(items)
                res["all"] = "https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/single/all.json"

    json.dump(res, open(RESULT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0  # 失败也返回 0，错误写在 make/result.json 里，避免工作流标红


if __name__ == "__main__":
    sys.exit(main())
