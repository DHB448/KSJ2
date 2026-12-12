# KSJ2 · 影视仓每日测速多仓

从 [ShanguiL/tvbox-multi](https://github.com/ShanguiL/tvbox-multi) 的 `upstreams.json` 出发，
把所有公开多仓里的**点播源**（单仓配置）全部拉下来实测，取**下载速度最快的 15 个**，
生成一份影视仓可直接用的多仓地址，每天自动更新。

## 影视仓里怎么用（多仓地址）

在影视仓 →「设置 / 配置地址」里填入下面任意一条：

```
https://raw.githubusercontent.com/DHB448/KSJ2/main/top15.json
```

国内网络如果打不开 raw，用加速地址（内容相同）：

```
https://gh-proxy.com/https://raw.githubusercontent.com/DHB448/KSJ2/main/top15.json
```

打开后列表里 15 个仓库的名次带实测速度，例如 `夏夜|100KB/s`。

## 文件说明

| 文件 | 作用 |
|------|------|
| `probe.py` | 测速主程序：抓清单 → 展开多仓 → 逐个实测 → 输出 Top15 |
| `top15.json` | 生成结果，影视仓读取的就是这个文件 |
| `report.md` | 本次测速报告：Top15 明细 + 全部可用源排行 |
| `push_github.py` | 通过 GitHub API 把结果写回本仓库（无需安装 git） |
| `update_daily.ps1` | 每日任务入口：跑测速 + 推送 |
| `.github/workflows/probe.yml` | 云端备份方案（默认手动触发，可开定时） |

## 判定规则

1. **展开**：120 个公开多仓 → 去重后约 600 条单仓配置地址（已按真实地址去重，同一源的多条线路只留最快的）。
2. **可用**：HTTP 200、能解析成 JSON、点播站点（type 0/1/3 且有 http 接口）不少于 5 个。
3. **测速**：实测配置下载耗时与体积，算出 KB/s。
4. **抽测**：对靠前的源，取最多 3 个点播接口，用真实搜索请求（`ac=detail&wd=庆余年`，失败再试 `ac=list`）验证是否真能返回数据。
5. **排序**：`综合得分 = KB/s × (0.35 + 0.65 × 接口可用率)`，速度和接口可用性同时计入。

> 说明：蜘蛛仓（`csp_` 接口）走 jar 包，HTTP 抽测测不到，接口可用率记为 0，
> 这类源只要配置本身快、站点多，仍会进榜。

## 本地手动重跑

```powershell
python probe.py --top 15
# 可选参数：--deep 80（抽测前 N 名）--out top15.json --report report.md
```

只依赖 Python 3 标准库，不需要装任何第三方包。GitHub raw 被墙时会自动切换到可用的加速前缀（gh-proxy.org / gh-proxy.com / ghfast.top 实测挑最快的）。

## 每日自动更新

本机已通过「Windows 计划任务」每天定时执行 `update_daily.ps1`：
跑 `probe.py` 生成新结果 → `push_github.py` 提交到本仓库的 `main` 分支。

令牌读取顺序：环境变量 `GITHUB_TOKEN` → `%USERPROFILE%\.ksj2\token.txt`。
需要 Fine-grained token 且对本仓库有 `Contents: Read and write` 权限。

如果某天电脑没开，文件保持上一次的结果，不影响使用。

### 想改用 GitHub 云端跑

编辑 `.github/workflows/probe.yml`，把 `schedule` 那行注释去掉即可（每天 UTC 21:00 = 北京时间 05:00 自动跑并提交）。
注意：云端跑出来的速度是基于 GitHub 机房的网络，和国内宽带差异较大，日常以本机跑的结果为准。