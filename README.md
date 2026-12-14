# KSJ2 · 影视仓点播源测速（每三天自动跑）

清单分成两档，互不干扰：

| 档位 | 清单文件 | 输出 | 放什么 |
|---|---|---|---|
| 主力 | `sources.json` | `channels.json` | 你自己挑的、确认能用的 |
| 备选 | `pool.json` | `channels_pool.json` | 批量粘贴进来的、想留着慢慢试的 |

两档合并去重后一起测速，各自按**速度（稳定性修正）× 播放系数**排序，
各自输出一个多仓地址。同一地址连续 4 次失败，才从它所在的那一档里删。

## 影视仓里怎么用

在影视仓 →「配置地址」/「切换多仓仓库」里填（国内直连可用）：

主力档：

```
https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/channels.json
```

备选档（想再挂一个仓库时填这个）：

```
https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/channels_pool.json
```

能直连 GitHub 时也可以用原始地址（把前缀 `https://gh-proxy.org/` 去掉）。

列表里每个仓库后面带实测速度和稳定度，例如 `kgsp 666|97KB/s·稳63%`。
**测到几个就输出几个**，不再固定条数。

## 加源 / 删源（两个文件，各管一档）

主力档（你自己挑的）：`https://github.com/DHB448/KSJ2/edit/main/sources.json`
备选池（批量攒的）：`https://github.com/DHB448/KSJ2/edit/main/pool.json`

浏览器打开 → 铅笔图标 → **在 `"urls": [` 里面插入一条** → **Commit changes**：

```json
{
  "urls": [
    { "url": "http://124.223.214.31:16/8888", "name": "推荐1080P" },
    { "url": "https://ztha.top/TVBox/GYCK.json", "name": "光影多仓" }
  ]
}
```

- **插入**才是累积；整段替换会把旧的冲掉。
- 每条之间用英文逗号，最后一条末尾不要逗号。
- 不用管它是多仓还是单仓，程序自己判断。
- 名字随便起，会显示在影视仓的仓库列表里。
- 下一轮测速（每 3 天）自动生效，不用手动触发。

## 自动删除规则

同一个地址**连续 4 次**探测失败（打不开、不是 JSON、或者连 5 个点播站点都凑不出来），
就自动从 `sources.json` 里删掉，并在 `report.md` 里留一条记录。
失败计数存在 `fails.json`，成功一次就清零。

**判失败前会先换加速前缀再试一轮**：`gh-proxy.org` / `gh-proxy.com` / `ghfast.top` / `ghproxy.net` /
`mirror.ghproxy.com` 这些前缀挨个试，只要有一个通，就当成「这个源是好的，只是前缀挑歪了」，
不计失败，还会顺手把清单里的地址改成能通的那个。只有全都不通才 +1 次失败。

> 举例：清单里写的是 `https://gh-proxy.com/https://raw.githubusercontent.com/xxx/yyy/main/a.json`，
> 某天 `gh-proxy.com` 抽风，脚本会自动换 `gh-proxy.org` 测通，并把清单改成 `gh-proxy.org` 那一版，
> 不会因为一次前缀故障把好源删掉。

> 注意：多仓**展开出来的子仓**失败不会被删（它们不在你的清单里），只会体现在报告的明细中。

## 永不删除名单（pinned.json）

有些源你就是想留着慢慢试，哪怕长期打不开。把它们写进 `pinned.json`，就永远不删：

```
https://github.com/DHB448/KSJ2/edit/main/pinned.json
```

```json
{
  "pins": [
    { "match": "xn--sss604efuw", "note": "饭太硬（.cc / .net 都命中）" },
    { "match": "d.kstore.dev/download/6296", "note": "肥猫 主力" }
  ]
}
```

`match` 是地址里的任意片段，子串命中即生效，一条能覆盖同一家的多个镜像。
命中的地址失败多少次都留在清单里，报告里会单列一段「永不删除」说明失败次数。

## 文件说明

| 文件 | 作用 |
|------|------|
| `sources.json` | **主力清单**：你手挑的源，多仓/单仓混填 → 输出 `channels.json` |
| `pool.json` | **备选池**：批量攒的源 → 输出 `channels_pool.json` |
| `channels.json` | 主力档结果，影视仓主力仓库读这个 |
| `channels_pool.json` | 备选档结果，想再挂一个仓库时读这个 |
| `report.md` | 本次报告：两档排名表（含可播/起播/资源加载）+ 清单探测结果 + 自动删除记录 |
| `fails.json` | 各地址的连续失败次数 |
| `blocked.json` | 黑名单：永久剔除（按地址 / 真实地址 / 名字命中） |
| `pinned.json` | 永不删除名单：命中片段就永不自动删除 |
| `probe.py` | 测速主程序 |
| `push_github.py` | 用 GitHub API 提交，无需安装 git |
| `update_daily.ps1` | 定时任务入口 |

## 判定与排序规则

1. **识别**：顶层有 `urls` 数组 → 多仓，展开其下所有子仓；有 `sites` 且点播站点 ≥5 个 → 单仓；两者都不满足 → 记为失败。
2. **可用**：HTTP 200、能解析成 JSON（自动兼容 BOM / `//` 注释 / 行尾多余逗号 / 字符串里裸换行）、点播站点（type 0/1/3 且 api 非空）不少于 5 个。
3. **测速**：每个源连续测 3 轮，取中位速度。
4. **稳定性**：`稳定度 = 最慢一轮 ÷ 中位速度`（1.00 = 三轮几乎一模一样快）。
5. **播放抽测**：从每个源的站点里挑最多 2 个 http 采集接口（自动跳过 `.js` / `.jar` 这类 spider 资源），
   依次试 `ac=detail&wd=庆余年`、`ac=videolist&wd=庆余年`、`ac=videolist&pg=1`，
   取到播放地址后再试拉 2KB 首字节，记下**起播耗时**。
   - 接口能通、能拉到播放地址 → `可播`，系数 1.0（起播越短排得越前）
   - 接口能通但拿不到播放地址 → `不可播`，系数 0.7
   - 接口根本连不上 → 记「不可测」，系数 0.85（不冤枉源，可能只是本机网络到不了）
   - 顺带测一次配置里的 `spider` jar/js 下载耗时，写进报告的「资源加载」列。
6. **排序**：`综合得分 = 中位速度 × (0.5+0.5×稳定度) × (0.5+0.5×成功率) × 播放系数`。
   即速度优先，忽快忽慢、连片都播不出的源会被往下压。
7. **抽测的局限**：现在主流仓库的点播站点大多是 `csp_` 内置爬虫（靠 APP 里的 jar/js 跑），
   脱离 APP 没法直接测播放，这类源会显示「不可测」，按中性系数参与排序。
   另外国内网络对很多采集接口做了 DNS 污染/封锁，本机测不出来的，云端（GitHub 机房）通常更容易连通。

## 自动更新：每三天一次

本机 Windows 计划任务 **`KSJ2影视仓测速`**，**每 3 天 06:30** 执行：

```
%USERPROFILE%\.ksj2\update_daily.ps1
```

流程：`probe.py --rounds 3` 生成新结果 → `push_github.py` 提交到本仓库 `main`
（只提交有变化的文件，一次一个 commit；`sources.json` / `fails.json` 的变化也会提交）。
日志在 `%USERPROFILE%\.ksj2\probe.log`。

令牌读取顺序：环境变量 `GITHUB_TOKEN` → `%USERPROFILE%\.ksj2\token.txt`
（Fine-grained token，对本仓库有 `Contents: Read and write`）。

- 电脑没开的那次不会更新，`channels.json` 保持上次结果，正常使用不受影响。
- 想立刻跑一次：`schtasks /Run /TN "KSJ2影视仓测速"`。
- 单仓地址建议直接写原始地址；GitHub 上的配置如果直连不通，`probe.py` 会自动套可用的加速前缀测速。

## 本地手动重跑

```powershell
python probe.py --rounds 3
# 快速自检（每个源只测 1 轮）：python probe.py --rounds 1
# 只测清单前几个地址：python probe.py --limit 3
```

只依赖 Python 3 标准库。GitHub raw 不通时会自动切换到可用的加速前缀
（gh-proxy.org / gh-proxy.com / ghfast.top 实测挑最快的）。