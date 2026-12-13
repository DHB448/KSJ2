# KSJ2 · 影视仓多仓（每三天自动测速）

从 [ShanguiL/tvbox-multi](https://github.com/ShanguiL/tvbox-multi) 的 `upstreams.json` 出发，
把所有公开多仓里的**点播源**（单仓配置）全部拉下来实测，**每个源重复测 3 轮**，
按「速度 × 稳定性 × 成功率」排序取前 15 个，生成影视仓可直接用的多仓地址。

## 影视仓里怎么用（多仓地址）

在影视仓 →「设置 / 配置地址」里填下面这条（国内直连可用）：

```
https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/top15.json
```

能直连 GitHub 时也可以用原始地址：

```
https://raw.githubusercontent.com/DHB448/KSJ2/main/top15.json
```

列表里每个仓库后面带实测速度和稳定度，例如 `L004仓|172KB/s·稳95%`。
带 ⭐ 的是你手动添加的源。

## 文件说明

| 文件 | 作用 |
|------|------|
| `probe.py` | 测速主程序：抓清单 → 展开多仓 → 多轮实测 → 稳定性排序 → 输出 |
| `top15.json` | 生成结果，影视仓读取的就是这个文件 |
| `report.md` | 本次测速报告：入选名单 + 全部可用源明细 |
| `manual_multi.json` | **手动添加多仓地址**（填一个多仓地址，自动展开成它下面的所有单仓） |
| `manual_single.json` | **手动添加单仓地址**（填一个具体仓库/点播源地址） |
| `blocked.json` | 黑名单：永久剔除的仓库写这里 |
| `push_github.py` | 通过 GitHub API 把结果写回本仓库（无需安装 git） |
| `update_daily.ps1` | 定时任务入口：跑测速 + 推送 |

## 手动添加（重点）

两个文件，按你要加的东西选一个，浏览器打开 → 铅笔图标 → 加一条 → **Commit changes**：

**① 加多仓地址**（对方给的是一个多仓 JSON，里面还有一堆仓库）

```
https://github.com/DHB448/KSJ2/edit/main/manual_multi.json
```

```json
{
  "urls": [
    { "url": "https://某个多仓地址.json", "name": "朋友推荐的多仓" }
  ]
}
```

**② 加单仓地址**（对方给的是单个配置，打开就是一个仓库的线路）

```
https://github.com/DHB448/KSJ2/edit/main/manual_single.json
```

```json
{
  "urls": [
    { "url": "https://某个单仓地址.json", "name": "我的常用仓" }
  ]
}
```

**规则**

- 手动添加的源**排在最前**、名字带 ⭐，不会因为速度慢被自动源挤掉；只要配置打不开或没有点播站点，就会被剔除并在 `report.md` 里注明。
- 它们占 15 个名额：手动加 3 个，自动补 12 个。
- 手动多仓会展开成它下面的所有单仓，按稳定性顺序排在你的名额里。
- 拉不动的会跳过并在 `report.md` 里注明，不会让整份文件坏掉。
- 定时更新只做「首次创建」保护，**不会覆盖你在网页上改过的这三个文件**。

## 黑名单（永久剔除）

遇到要验证码、要授权、内容不喜欢的仓库，加到 `blocked.json`：

```json
{
  "urls": [
    { "url": "http://47.96.82.41:5188/api.json", "name": "软件" }
  ]
}
```

按**地址**、**真实地址**、**名字**三种方式任选其一命中就会剔除；拉黑后永久不会再进名单。

## 判定与排序规则

1. **展开**：120 个公开多仓 → 去重后约 600 条单仓配置地址（按真实地址去重）。
2. **可用**：HTTP 200、能解析成 JSON、点播站点（type 0/1/3 且有 http 接口）不少于 5 个。
3. **多轮实测**：所有源先测 1 轮筛可用；再对靠前的 120 个（手动添加的全部在内）**重复测 3 轮**。
4. **稳定性**：`稳定度 = 最慢一轮 ÷ 中位速度`（1.00 表示三轮几乎一模一样快）。
5. **排序**：`综合得分 = 中位速度 × (0.5 + 0.5 × 稳定度) × (0.5 + 0.5 × 成功率)`。
   速度为 0 或三轮都拉不到的，直接出局。

> 说明：蜘蛛仓（`csp_` 接口）走 jar 包，配置能拉就算可用；接口抽测只对入选的前 20 个做一次，仅作参考。

## 自动更新：每三天一次

本机 Windows 计划任务 **`KSJ2影视仓测速`**，**每 3 天 06:30** 执行：

```
%USERPROFILE%\.ksj2\update_daily.ps1
```

流程：`probe.py` 生成新结果 → `push_github.py` 提交到本仓库 `main`（只提交有变化的文件，一次一个 commit）。
日志在 `%USERPROFILE%\.ksj2\probe.log`。

令牌读取顺序：环境变量 `GITHUB_TOKEN` → `%USERPROFILE%\.ksj2\token.txt`
（Fine-grained token，对本仓库有 `Contents: Read and write`）。

- 电脑没开的那次不会更新，`top15.json` 保持上次结果，正常使用不受影响。
- 想立刻跑一次：`schtasks /Run /TN "KSJ2影视仓测速"`，或对 `update_daily.ps1` 右键「使用 PowerShell 运行」。
- 想改频率：任务计划程序里找该任务改触发器。

## 本地手动重跑

```powershell
python probe.py --top 15 --rounds 3 --shortlist 120
# 快速自检：python probe.py --limit 60 --shortlist 25
```

只依赖 Python 3 标准库。GitHub raw 不通时会自动切换到可用的加速前缀
（gh-proxy.org / gh-proxy.com / ghfast.top 实测挑最快的）。