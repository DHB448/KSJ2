# 点播源输入口说明

本目录提供两个输入口，用于把新的点播源加入主清单并自动测速排序。两种使用方式任选其一或混用：

- **文件配置**：改本目录下的文件并提交，会自动触发一轮检查
- **网页填写**：在 GitHub Actions 页面点「Run workflow」时临时填参数

所有新增源都会先做「可解析性 + 响应耗时」校验，无法解析或全部超时的直接丢弃，通过的按耗时升序追加到 `影视仓接口汇总_有效.json` 与 `yingshicang.json`，随后由 `check_links.py --push` 做站点级探测并回推。已存在的地址按 URL 去重，不会重复添加。

---

## 输入口 A：单仓 / 多仓订阅地址

填一个或多个「多仓订阅地址」，程序会自动拆出其中各条点播源地址，逐条测速后加入清单；如果填的其实是单个点播源配置，则按 1 条加入。

**文件方式**：编辑 `inputs/multi_warehouse.txt`，每行一个地址，`#` 开头为注释，空行忽略。

```
# 每行一个多仓订阅地址
# https://example.com/multi.json
```

**网页方式**：手动触发时填 `multi_warehouse_url` 参数，多个地址用换行、逗号或分号分隔。

**兼容格式**：`{"urls":[...]}`、纯 JSON 数组、纯文本多行 URL，以及 `**base64`、`$#key#$hex` 封装的订阅内容。

---

## 输入口 B：点播源代码（JSON 配置内容）

填一段完整的点播源 JSON 配置（需含 `sites` 字段）。程序会把它保存为仓库文件，再取其 GitHub raw 地址加入清单测速排序。

**文件方式**：把配置保存为 `inputs/vod/` 目录下的 `.json` 或 `.txt` 文件，例如 `my_vod.json` / `my_vod.txt`：

```json
{
  "sites": [
    {"name": "示例站点", "api": "https://example.com/api"}
  ]
}
```

**网页方式**：手动触发时填 `vod_json` 参数，直接粘贴上述 JSON 内容。程序会先保存为 `inputs/vod/custom_<时间戳>.json` 并立即提交推送（否则它的 raw 地址还访问不到），再生成
`https://raw.githubusercontent.com/<用户名>/<仓库>/<分支>/inputs/vod/xxx.json` 加入清单。

> 注意：输入口 B 依赖 GitHub 环境（`GITHUB_REPOSITORY` / `GITHUB_REF_NAME`）或已配置的 GitHub remote 来构造 raw 地址，需在本仓库的 Actions 中运行；本地脱离 GitHub 环境会跳过该口。点播源 JSON 会以明文存进仓库，若含私有 API 或密钥，请使用私有仓库。

---

## 触发与运行

| 方式 | 说明 |
|---|---|
| 自动 | 提交改动 `inputs/**` 或 `ingest_inputs.py` 后自动跑一轮 |
| 手动 | Actions →「影视仓接口定期检查」→ Run workflow，可填 `multi_warehouse_url`、`vod_json`，另有 `full_sort` 开关（勾选后额外执行 `speed_sort.py` 全量重排，会剔除慢源，默认关闭） |
| 定时 | 每天 UTC 02:00（北京时间 10:00）唤醒，由间隔闸门保证约每 2 天实际检查一轮 |

本地调试（不写文件）：

```bash
python3 ingest_inputs.py --dry-run
```
