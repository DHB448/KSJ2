# 单仓生成器（填 JSON，自动出单仓地址）

## 你要做的只有一步

打开 `make/request.json`，编辑两个地方，然后 Commit：

```json
{
  "name": "我的爱奇艺仓",          // ← 单仓显示名，随便起
  "file": "iqiyi",                 // ← 可选，生成的文件名（英文/数字），不填就用 gen-时间戳
  "code": "{ ... 你的 JSON ... }"  // ← 贴配置内容，可以是一个对象，也可以直接是站点数组
}
```

`code` 支持三种写法，都会被包装成一个标准单仓：

| 你贴的 | 结果 |
|---|---|
| 完整单仓 `{"spider":"...","sites":[...],"lives":[...]}` | 原样保留 spider/lives/parses 等，只把 `name` 换成你填的 |
| 只有站点 `{"sites":[...]}` | 补上 `name` 输出 |
| 直接是数组 `[{...},{...}]` | 自动包成 `{"sites":[...]}` |

容错：BOM、`//` 注释、行尾多逗号都能吃。如果是多仓（含 `urls`）会明确报错，让你贴单条线路的内容。

## 生成完在哪看

- 结果文件：`make/result.json`（成功会有 `proxy` 字段，就是影视仓该填的地址）
- 生成的单仓：`single/<file>.json`
- 影视仓直接填：

```
https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/single/<file>.json
```

## 说明

- 提交 `make/request.json` 会自动触发工作流「单仓生成器」，一般 20~40 秒跑完。
- 生成失败不会把仓库搞红，错误信息写在 `make/result.json` 里，例如 `缺少 name`、`code 不是合法 JSON`。
- 如果配置里有 `./xxx.jar` 这类相对路径，`result.json` 会给 `warn` 提示，那种要去「本地包」方式用，或者把 jar 也放进仓库。
- 想重新生成一次（没改文件）：在 Actions 里手动跑「单仓生成器」。
