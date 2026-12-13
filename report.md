# 影视仓点播源测速报告

- 生成时间: 2026-12-13 09:28:38（耗时 79s）
- 清单: 15 个地址（多仓/单仓混填），展开后 7 条点播源，可用 7 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条

## 排名（channels.json 的内容）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | 🚀10-高天流云js | 1195 KB/s | 稳98% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/raw.githubusercontent.com/gaotianliuyun/gao/maste |
| 2 | 🚀15-健康家用 | 898 KB/s | 稳85% | 100% | 64 | 不可测 | — | — | 0.85 | https://gitlab.com/noimank/tvbox/-/raw/main/tvbox1.json |
| 3 | 🚀1-心魔在线 | 963 KB/s | 稳43% | 100% | 151 | 1/2 | 1.3s | — | 0.85 | https://gh-proxy.com/raw.githubusercontent.com/yw88075/tvbox/main/yw.j |
| 4 | 🚀5-Clun在线 | 496 KB/s | 稳92% | 100% | 92 | 1/1 | 1.0s | — | 1.0 | https://clun.top/box.json |
| 5 | 🚀7-香雅情 | 584 KB/s | 稳85% | 100% | 48 | 0/1 | — | — | 0.7 | https://gh-proxy.org/https:/raw.githubusercontent.com/xyq254245/xyqonl |
| 6 | 🚀11-高天流云 XYQ | 466 KB/s | 稳82% | 100% | 49 | 不可测 | — | — | 0.85 | https://gh-proxy.com/raw.githubusercontent.com/gaotianliuyun/gao/maste |
| 7 | 🚀6-FongMI线路 | 215 KB/s | 稳86% | 100% | 33 | 0/2 | — | — | 0.7 | https://gh-proxy.com/raw.githubusercontent.com//gaotianliuyun/gao/mast |

## 清单地址探测结果

| 地址 | 类型 | 结果 |
|---|---|---|
| 🚀1-心魔在线 | 单仓 | 正常 |
| 🚀2-饭太硬推荐 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🚀3-小饭太硬备用 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🚀4-星光影库 | 无可用站点 | 点播站点仅 0 个、没有子仓 |
| 🚀5-Clun在线 | 单仓 | 正常 |
| 🚀6-FongMI线路 | 单仓 | 正常 |
| 🚀7-香雅情 | 单仓 | 正常 |
| 🚀8-巧计线路 | 打不开 | URLError |
| 🚀9-欧歌4K | 打不开 | HTTPError |
| 🚀10-高天流云js | 单仓 | 正常 |
| 🚀11-高天流云 XYQ | 单仓 | 正常 |
| 🚀12-影探线路 | 打不开 | HTTPError |
| 🚀13-南风 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🚀14-无意线路 | 打不开 | HTTPError |
| 🚀15-健康家用 | 单仓 | 正常 |
