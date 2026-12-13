# 影视仓点播源测速报告

- 生成时间: 2026-12-13 08:39:52（耗时 51s）
- 清单: 9 个地址（多仓/单仓混填），展开后 38 条点播源，可用 11 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条

## 排名（channels.json 的内容）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | svip | 856 KB/s | 稳83% | 100% | 246 | 1/1 | 2.5s | — | 1.0 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 2 | 综艺XS | 881 KB/s | 稳89% | 100% | 66 | 0/2 | — | — | 0.7 | https://cyao2q.github.io/files/xs.json |
| 3 | 🚀高天流云 | 345 KB/s | 稳57% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 4 | CatVod demo | 198 KB/s | 稳91% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 5 | 土拨鼠 | 160 KB/s | 稳84% | 100% | 32 | 0/1 | — | 9528ms | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 6 | xhztv 4K | 153 KB/s | 稳91% | 100% | 53 | 0/1 | — | — | 0.7 | http://xhztv.top/4k.json |
| 7 | kgsp 666 | 73 KB/s | 稳40% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 8 | 🚀俊佬在线 | 14 KB/s | 稳61% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 9 | 📛挺好分享 | 11 KB/s | 稳96% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |
| 10 | 🚀小马线路 | 18 KB/s | 稳39% | 100% | 62 | 0/2 | — | — | 0.7 | https://szyyds.cn/tv/x.json |
| 11 | 奇迹库 | 15 KB/s | 稳64% | 100% | 33 | 0/1 | — | 2599ms | 0.7 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |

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
