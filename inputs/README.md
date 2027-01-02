# 点播源输入口说明

本目录提供两个输入口，用于**持续不断地**把新的点播源加入主清单并自动测速排序。两种使用方式任选其一或混用：

- **文件配置**：往本目录添加/修改文件并提交，每次 push 到 main 都会自动跑一轮检查
- **网页填写**：在 GitHub Actions 页面点「Run workflow」时填参数，最省事、不用建文件

所有新增源都会先做「可解析性 + 响应耗时」校验，无法解析或全部超时的直接丢弃，通过的按耗时升序追加到 `影视仓接口汇总_有效.json` 与 `yingshicang.json`，随后由 `check_links.py --push` 做站点级探测并回推。**已存在的地址按 URL 自动去重，重复提交不会重复添加；失效的源会在后续检查中被自动剔除。** 所以可以放心地一直往里加，清单不会无限膨胀。

---

## 输入口 A：单仓 / 多仓订阅地址

填一个或多个「多仓订阅地址」，程序会**递归拆仓**（最多 4 层）直到拿到含 `sites` 的单仓配置地址，逐条测速后加入清单；如果填的其实是单个点播源配置，则按 1 条加入。**行数不限，可以一直往下加。**

> 多级示例：`my_store.json`（storeHouse）→ `my_best.json` / `my_all.json`（urls）→ `lines/line_XX.json`（sites）。只有最后一层的单仓配置才会进清单，中间层的多仓列表不会误加，避免影视仓提示「解析配置失败」。

**文件方式**：在 `inputs/` 目录下放任意 `.txt` 文件（文件名随意，如 `multi_warehouse.txt`、`蔡J.txt`、`source2.txt`，数量不限），每行一个地址，`#` 开头为注释，空行忽略。以后要加新订阅，可以往已有文件末尾新起一行追加，也可以直接新增一个不同名字的 `.txt` 文件——**改文件名不会让输入口失效**。

```
# 每行一个多仓订阅地址
https://example.com/multi1.json
https://example.com/multi2.json
```

**网页方式**：Actions →「影视仓接口定期检查」→ Run workflow，在 `multi_warehouse_url` 里填地址，多个用换行、逗号或分号分隔。

**兼容格式**：`{"urls":[...]}`、`{"storeHouse":[{"sourceName":..., "sourceUrl":...}]}`（蔡家多仓）、纯 JSON 数组、纯文本多行 URL，以及 `**base64`、`$#key#$hex` 封装的订阅内容。

---

## 输入口 B：点播源代码（JSON 配置内容）

填一段完整的点播源 JSON 配置（需含 `sites` 字段）。程序会把它保存为仓库文件，再取其 GitHub raw 地址作为一条清单条目加入测速排序。**文件数量不限，可以放几十个。**

**方式 1：网页粘贴（推荐，最适合不断添加）**

Actions →「影视仓接口定期检查」→ Run workflow → 在 `vod_json` 里粘贴一段点播源 JSON 内容。程序会自动存成 `inputs/vod/custom_<时间戳>.json` **新文件**（每次时间戳不同，绝不会覆盖之前的），并立即提交推送使 raw 地址可访问，再测速加入清单。以后每拿到一份新的点播源代码，重复这个操作即可，不用管命名。

**方式 2：文件方式（适合批量整理）**

往 `inputs/vod/` 目录里新增 `.json` 或 `.txt` 文件，**每个文件一份配置、文件名必须彼此不同**（例如 `意NW.json`、`source_a.json`、`source_b.txt`）。提交推送后会自动扫描目录里的全部文件。

> ⚠️ **最容易踩的坑：文件名不要重复。** 在 GitHub 网页上传时如果反复用同一个文件名（比如一直叫 `README.txt`），会直接覆盖旧文件，看起来就像"只能加一个"。每次上传请用不同的名字，或用上面的网页粘贴方式（自动带时间戳）。

自托管依赖提醒：若配置里的 `spider` 写的是相对路径（如 `./pg.jar`、`./spider.jar`），必须把对应 jar 放在**与配置文件同一目录**。`inputs/vod/010201.json` 用 `./pg.jar`（CLUNTOP 官方 jar，已自托管为 `inputs/vod/pg.jar`），`inputs/vod/66.json` 用 `./spider.jar`。`ingest_inputs.py` 的 `_mirror_map()` 会优先把输入口 B 的候选映射为 Gitee 镜像 raw 地址（镜像未同步时回退 GitHub raw），因此清单里的自托管点播源走国内线路，大 jar 不会超时。

配置示例：

```json
{
  "sites": [
    {"name": "示例站点", "api": "https://example.com/api"}
  ]
}
```

> 说明：输入口 B 是把每份配置文件的 raw 地址作为**一条**清单条目加入（供影视仓/TVBox 导入），不是把配置里的 `sites` 拆成多条。输入口 B 依赖 GitHub 环境（`GITHUB_REPOSITORY` / `GITHUB_REF_NAME`）来构造 raw 地址，需在本仓库的 Actions 中运行；点播源 JSON 会以明文存进仓库，若含私有 API 或密钥，请使用私有仓库。

---

## 触发与运行

| 方式 | 说明 |
|---|---|
| 自动 | 每次 push 到 `main` 都会自动跑一轮（`GITHUB_TOKEN` 自身的回推提交不会再次触发，无死循环） |
| 手动 | Actions →「影视仓接口定期检查」→ Run workflow，可填 `multi_warehouse_url`、`vod_json`，另有 `full_sort` 开关（勾选后额外执行 `speed_sort.py` 全量重排，会剔除慢源，默认关闭） |
| 定时 | 每天 UTC 02:00（北京时间 10:00）唤醒，由间隔闸门保证约每 2 天实际检查一轮 |

另有「自动校验并修复点播源 JSON」工作流，会自动扫描 `inputs/vod/` 下所有文件，修复注释、裸换行、尾逗号等常见 JSON 语法错误后原地提交（不扫描 `inputs/cai/`，也不会把 `.jar`/`.zip` 当 JSON 处理）。

---

## 自托管目录 `inputs/cai/`（蔡家多仓镜像）

`inputs/蔡J.txt` 展开出的 16 份蔡家单仓配置，以及它们引用的 8 个 spider 依赖（7 个 `.jar` + 1 个 `.zip`），已一并镜像到 `inputs/cai/`，清单中的这 16 条改为本仓库的 **Gitee 镜像 raw 地址**（`https://gitee.com/the-cold-wind-howls/ksj2/raw/master/inputs/cai/...`）。各配置里的 `spider` 已改成相对路径 `./<文件名>;md5;<原md5>`，指向同目录的依赖文件，因此既不再依赖蔡家源站，也避免了 `raw.githubusercontent.com` 在国内下载 2~3MB 大 jar 时超时。

`ingest_inputs.py` 展开 `inputs/蔡J.txt` 时会自动把**已在 `inputs/cai/` 镜像的源站地址**映射回上述 Gitee 镜像 raw 地址（按 URL 去重，不会重复添加）；如果蔡家上游以后新增尚未镜像的线路，仍会按源站地址正常展开加入。若要一并自托管新线路，把对应配置和 spider 放进 `inputs/cai/`、把配置里的 spider 改成 `./<文件名>` 并更新两份清单即可。

本地调试（不写文件）：

```bash
python3 ingest_inputs.py --dry-run
```

加源怎么避免再踩坑
最稳的方式是别在网页上传/替换文件，直接用「影视仓接口定期检查」的 Run workflow → vod_json 粘贴 JSON：每次自动存成 custom_<时间戳>.json 新文件，绝不会动到已有文件。如果一定要在网页上传文件，点 Add file → Create new file（而不是替换旧文件），并给新文件取不同的名字、带 .json 后缀，例如 66.json、source2.json。



可以删，而且必须删两处才算干净——只删一处的话它要么会被重新加回来，要么要等好几轮才消失。

为什么不能只删一个文件


inputs/vod/66.json 是源，每轮检查的输入口 B 都会扫描 inputs/vod/，删掉清单条目但留着这个文件，下一轮又会被测速加回来

yingshicang.json / 影视仓接口汇总_有效.json 是清单，影视仓实际读的是它；只删源文件的话，清单里那条地址会 404，按 check_links.py 的 3 次确认规则，要连续 3 轮（约 4~6 天）才会真正剔除，期间还会顶着 待测· / 待删· 显示


完整删除步骤

1. 删源文件

打开 https://github.com/DHB448/KSJ2/tree/main/inputs/vod → 点 66.json → 右上角 ... → Delete file → 提交。


如果当初是用 vod_json 网页粘贴加的，还要把对应的 inputs/vod/custom_<时间戳>.json 也一并删掉。


2. 从清单里移除条目（立即生效）​


当前 yingshicang.json 里其实还没有 66（27 条）；影视仓接口汇总_有效.json 里有一条 待测·点播源·66 -> .../inputs/vod/66.json（28 条）

打开 影视仓接口汇总_有效.json → 编辑，删掉那一整组 {"name": ..., "url": ...} → 提交

建议顺手把两份清单对齐成一致（目前它们因并发运行差了一条）


3. 自动收尾

提交到 main 会自动触发一轮检查并把最新结果同步到 Gitee 镜像，影视仓里刷新配置即可看到 66 消失。pending_removal.json 里目前没有 66 的记录，不用额外清理。
