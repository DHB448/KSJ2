# 影视仓点播源测速报告

- 生成时间: 2026-12-13 08:45:27（耗时 45s）
- 清单: 9 个地址（多仓/单仓混填），展开后 38 条点播源，可用 11 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条

## 排名（channels.json 的内容）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | 综艺XS | 3245 KB/s | 稳95% | 100% | 66 | 1/2 | 1.9s | — | 0.85 | https://cyao2q.github.io/files/xs.json |
| 2 | svip | 2628 KB/s | 稳75% | 100% | 246 | 1/1 | 0.8s | — | 1.0 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 3 | 🚀高天流云 | 1138 KB/s | 稳40% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 4 | 土拨鼠 | 448 KB/s | 稳94% | 100% | 32 | 1/1 | 1.7s | 14512ms | 1.0 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 5 | CatVod demo | 441 KB/s | 稳95% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 6 | kgsp 666 | 176 KB/s | 稳99% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 7 | xhztv 4K | 121 KB/s | 稳87% | 100% | 53 | 不可测 | — | — | 0.85 | http://xhztv.top/4k.json |
| 8 | 🚀俊佬在线 | 22 KB/s | 稳73% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 9 | 🚀小马线路 | 25 KB/s | 稳73% | 100% | 62 | 0/2 | — | — | 0.7 | https://szyyds.cn/tv/x.json |
| 10 | 奇迹库 | 15 KB/s | 稳94% | 100% | 33 | 0/1 | — | 1823ms | 0.7 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |
| 11 | 📛挺好分享 | 16 KB/s | 稳20% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |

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
