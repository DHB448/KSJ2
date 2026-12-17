# 单仓生成器（填一段 JSON，自动出单仓地址）

## 一行操作

打开 `make/request.json`，改三个地方，然后点 Commit changes：

```json
{
  "name": "我的爱奇艺仓",
  "file": "iqiyi",
  "code": {
    ...把你手上的 JSON 内容直接贴这里...
  }
}
```

- `name`：单仓显示名，中文随便起，这个就是「自定义单仓名」。
- `file`：生成的文件名，只用英文/数字/短横线，可省略（省略会自动用 `repo-` 加 6 位随机码）。
- `code`：你的配置内容，**直接把 JSON 贴成对象**，不用转义引号。

## code 支持三种写法

| 你贴的 | 结果 |
|---|---|
| 完整单仓 `{"spider":"...","sites":[...],"lives":[...]}` | 原样保留 spider/lives/parses 等，只把 `name` 换成你填的 |
| 只含站点 `{"sites":[...]}` | 补上 `name` 输出 |
| 直接是数组 `[{...},{...}]` | 自动包成 `{"sites":[...]}` |

如果 `code` 一定要写成字符串（`"code": "{\"sites\":...}"`）也能用，里面的引号要转义。

容错：BOM、`//` 注释、行尾多逗号都能吃。如果是多仓（含 `urls`）会明确报错，让你贴单条线路的内容。

## 生成完在哪看

- `make/result.json`：成功后有 `proxy` 字段，就是影视仓该填的地址；失败有 `error` 说明原因。
- `single/<file>.json`：生成出来的单仓文件。

影视仓里填：

```
https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/single/<file>.json
```

## 注意

- 提交 `make/request.json` 会自动触发「单仓生成器」，一般 20~40 秒完成；新文件名经 gh-proxy 可能先 404，等 10~20 秒再试一次。
- 生成失败不会把仓库标红，错误只写在 `make/result.json` 里。
- 配置里有 `./xxx.jar` 这类相对路径时，`result.json` 会给 `warn` 提示，那种要走「本地包」方式，或者把 jar 也放进仓库。
- 想不改进文件重跑一次：Actions →「单仓生成器」→ Run workflow。
