# 影视仓点播源测速报告

- 生成时间: 2026-12-13 16:09:28（耗时 174s）
- 清单: 9 个地址（多仓/单仓混填），展开后 38 条点播源，可用 11 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条

## 排名（channels.json 的内容）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | 🚀俊佬在线 | 92 KB/s | 稳70% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 2 | 📛挺好分享 | 88 KB/s | 稳67% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |
| 3 | kgsp 666 | 76 KB/s | 稳92% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 4 | 综艺XS | 41 KB/s | 稳98% | 100% | 66 | 不可测 | — | — | 0.85 | https://cyao2q.github.io/files/xs.json |
| 5 | svip | 35 KB/s | 稳94% | 67% | 246 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 6 | 奇迹库 | 26 KB/s | 稳87% | 100% | 33 | 不可测 | — | 1519ms | 0.85 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |
| 7 | CatVod demo | 20 KB/s | 稳94% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 8 | 🚀高天流云 | 21 KB/s | 稳57% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 9 | xhztv 4K | 14 KB/s | 稳100% | 100% | 53 | 0/1 | — | — | 0.7 | http://xhztv.top/4k.json |
| 10 | 土拨鼠 | 11 KB/s | 稳63% | 100% | 32 | 不可测 | — | 1458ms | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 11 | 🚀小马线路 | 2 KB/s | 稳99% | 100% | 62 | 不可测 | — | — | 0.85 | https://szyyds.cn/tv/x.json |

## 清单地址探测结果

| 地址 | 类型 | 结果 |
|---|---|---|
| 综艺XS | 单仓 | 正常 |
| 土拨鼠 | 单仓 | 正常 |
| xhztv 4K | 单仓 | 正常 |
| CatVod demo | 单仓 | 正常 |
| 奇迹库 | 单仓 | 正常 |
| 光影多仓 | 多仓（32 子仓） | 正常 |
| 挺好 | 单仓 | 正常 |
| kgsp 666 | 单仓 | 正常 |
| svip | 单仓 | 正常 |
