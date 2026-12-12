# KSJ2 · 影视仓每日测速多仓

从 [ShanguiL/tvbox-multi](https://github.com/ShanguiL/tvbox-multi) 的 `upstreams.json` 出发，
把所有公开多仓里的**点播源**（单仓配置）全部拉下来实测，取**综合表现最好的 15 个**，
生成一份影视仓可直接用的多仓地址，每天自动更新。

## 影视仓里怎么用（多仓地址）

在影视仓 →「设置 / 配置地址」里填下面这条（国内直连可用）：

```
https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/top15.json
```

网络能直连 GitHub 时，也可以用原始地址：

```
https://raw.githubusercontent.com/DHB448/KSJ2/main/top15.json
```

打开后列表里 15 个仓库的名次后面带实测速度，例如 `夏夜免扫少量4k|112KB/s`。

## 文件说明

| 文件 | 作用 |
|------|------|
| `probe.py` | 测速主程序：抓清单 → 展开多仓 → 逐个实测 → 输出 Top15 |
| `pinned.json` | **预选仓清单**：自己固定保留的仓库写这里，每次都会排在最前面 |
| `blocked.json` | **黑名单**：要永久剔除的仓库写这里，以后每天生成都不会再出现 |
| `top15.json` | 生成结果，影视仓读取的就是这个文件 |
| `report.md` | 本次测速报告：Top15 明细 + 全部可用源排行 |
| `push_github.py` | 通过 GitHub API 把结果写回本仓库（无需安装 git） |
| `update_daily.ps1` | 每日任务入口：跑测速 + 推送 |

## 预选仓（自己固定保留的仓库）

以后想长期保留某个仓库（哪怕它某天测速没进前 15），就加到 `pinned.json` 里：

```
https://raw.githubusercontent.com/DHB448/KSJ2/main/pinned.json
```

**怎么加**：在浏览器打开上面这个地址（打不开就用 `https://gh-proxy.org/https://raw.githubusercontent.com/DHB448/KSJ2/main/pinned.json`）
→ 右上角铅笔图标 → 在 `urls` 数组里加一条 → 点 **Commit changes**。格式：

```json
{
  "urls": [
    { "url": "https://你要保留的仓库地址.json", "name": "我的常用仓" },
    { "url": "https://另一个仓库地址.json", "name": "备用仓" }
  ]
}
```

**规则**

- 预选仓永远排在生成结果的最前面，名字带 📌，后面跟实测速度；万一打不开会标「离线」，但不会被删掉。
- 它们占 15 个名额：预选 3 个，剩下的 12 个就由测速自动补。
- 最多建议 15 条以内；改完不用管，第二天定时任务自动生效（想马上生效就手动跑一次 `update_daily.ps1`）。
- 每日更新只做「首次创建」保护，**不会覆盖你在网页上改过的 `pinned.json`**，放心改。

## 黑名单（永久剔除某个仓库）

遇到要验证码、要授权、内容不喜欢、加载失败的仓库，就加到 `blocked.json` 里永久拉黑：

```
https://raw.githubusercontent.com/DHB448/KSJ2/main/blocked.json
```

编辑方式同上（浏览器打开 → 铅笔 → 加一条 → Commit changes）：

```json
{
  "urls": [
    { "url": "https://要拉黑的仓库地址.json", "name": "仓库名" }
  ]
}
```

命中规则：**地址相同**、**真实地址相同**（换了加速前缀也能认出来）、**名字相同**三者之一就剔除。
所以就算你不确定地址，只写 `"name": "小马"` 也能拦住同名仓库。拉黑后当天手动跑一次就生效，
之后每天定时任务都不会再把它放回名单。

## 判定规则

1. **展开**：120 个公开多仓 → 去重后约 600 条单仓配置地址（按真实地址去重，同一源的多条线路只留最快的）。
2. **可用**：HTTP 200、能解析成 JSON、点播站点（type 0/1/3 且有 http 接口）不少于 5 个。
3. **测速**：实测配置下载耗时与体积，算出 KB/s。
4. **抽测**：对靠前的源，取最多 3 个点播接口，用真实搜索请求（`ac=detail&wd=庆余年`，失败再试 `ac=list`）验证是否真能返回数据。
5. **排序**：`综合得分 = KB/s × (0.35 + 0.65 × 接口可用率)`，速度和接口可用性同时计入。

> 说明：蜘蛛仓（`csp_` 接口）走 jar 包，HTTP 抽测测不到，接口可用率记 0；
> 这类源只要配置本身快、站点多，仍会进榜。

## 每日自动更新

本机已建 Windows 计划任务 **`KSJ2影视仓测速`**，每天 **06:30** 执行：

```
%USERPROFILE%\.ksj2\update_daily.ps1
```

流程：`probe.py` 生成新结果 → `push_github.py` 提交到本仓库 `main`。
运行日志写在 `%USERPROFILE%\.ksj2\probe.log`。

令牌读取顺序：环境变量 `GITHUB_TOKEN` → `%USERPROFILE%\.ksj2\token.txt`
（Fine-grained token，对本仓库有 `Contents: Read and write`）。

- 电脑没开的那天不会更新，`top15.json` 保持上一次结果，正常使用不受影响。
- 改时间：任务计划程序里找 `KSJ2影视仓测速` → 触发器 → 修改。
- 手动跑一次：`%USERPROFILE%\.ksj2\update_daily.ps1` 上右键「使用 PowerShell 运行」，或 `schtasks /Run /TN "KSJ2影视仓测速"`。

## 本地手动重跑

```powershell
python probe.py --top 15
# 可选参数：--deep 80（抽测前 N 名）--out top15.json --report report.md
```

只依赖 Python 3 标准库，不需要第三方包。GitHub raw 不通时会自动切换到可用的加速前缀
（gh-proxy.org / gh-proxy.com / ghfast.top 实测挑最快的）。

## 备注

云端 GitHub Actions 方案本次未启用：一是当前令牌没有 `Workflows` 权限，二来云端机房的测速结果
和国内宽带差异较大。如需云端兜底，可在令牌加上 `Workflows: Read and write` 后自行添加 workflow。