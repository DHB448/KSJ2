# 影视仓点播源测速报告

- 生成时间: 2026-12-14 09:13:39（耗时 91s）
- 累积库 pool.json: 原有 30 条 + 本次新增 0 条 = 30 条
- 展开去重后共测 50 条点播源，可用 23 条，写入 channels.json 23 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条；永不删除: 4 条
- 失败判定：换 gh-proxy.org / gh-proxy.com / ghfast.top 等前缀各试一次，全都不通才计 1 次失败

## 排名（channels.json，23 条）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | svip | 1161 KB/s | 稳90% | 100% | 246 | 1/1 | 1.5s | — | 1.0 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 2 | 👑刘备线路 ┃ 经典整合 | 1552 KB/s | 稳73% | 100% | 234 | 0/1 | — | — | 0.7 | http://raw.liucn.cc/box/m.json |
| 3 | 🐯牛虎 ┃ 豆瓣热播 | 982 KB/s | 稳99% | 100% | 197 | 1/2 | 1.3s | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/niubihu1/tvbox/ |
| 4 | 综艺XS | 755 KB/s | 稳92% | 100% | 66 | 0/2 | — | — | 0.7 | https://cyao2q.github.io/files/xs.json |
| 5 | ☁️高天流云 ┃ 极速专线 | 643 KB/s | 稳64% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/gaotianliuyun/g |
| 6 | 🚀高天流云 | 531 KB/s | 稳78% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 7 | 👿心魔线路 ┃ 极速专线 | 469 KB/s | 稳83% | 100% | 151 | 0/2 | — | — | 0.7 | https://gh-proxy.org/raw.githubusercontent.com/yw88075/tvbox/main/yw.j |
| 8 | 🌱道长线路 ┃ DRPY旗舰 | 422 KB/s | 稳87% | 100% | 152 | 0/2 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/qist/tvbox/mast |
| 9 | 🌟潇洒线路 ┃ 优质备用 | 348 KB/s | 稳71% | 100% | 111 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/refs |
| 10 | 🌸香雅情线 ┃ 经典XYQ | 230 KB/s | 稳89% | 100% | 48 | 0/1 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/xyq254245/xyqon |
| 11 | 🍵荷城茶秀 ┃ 道长经典 | 230 KB/s | 稳52% | 100% | 68 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/HeChengChaXiu/t |
| 12 | CatVod demo | 183 KB/s | 稳88% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 13 | xhztv 4K | 141 KB/s | 稳92% | 100% | 53 | 0/1 | — | — | 0.7 | http://xhztv.top/4k.json |
| 14 | 土拨鼠 | 166 KB/s | 稳63% | 100% | 32 | 0/1 | — | 10844ms | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 15 | 📦小盒子线 ┃ 精品多线 | 78 KB/s | 稳90% | 100% | 53 | 不可测 | — | — | 0.85 | http://xhztv.top/dc/%E9%A5%AD%E5%A4%AA%E7%A1%AC/api.json |
| 16 | kgsp 666 | 75 KB/s | 稳97% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 17 | 🚀周J线路 ┃ 备用维护 | 71 KB/s | 稳94% | 100% | 26 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/zhoujck/config/ |
| 18 | 🚀小马线路 | 41 KB/s | 稳99% | 100% | 62 | 0/2 | — | — | 0.7 | https://szyyds.cn/tv/x.json |
| 19 | 🐺嗷呜线路 ┃ 原画秒播 | 33 KB/s | 稳73% | 100% | 87 | 不可测 | — | — | 0.85 | https://9763.kstore.vip/aowu.json |
| 20 | 🐴小马线路 ┃ 综合备用 | 28 KB/s | 稳99% | 100% | 62 | 0/2 | — | — | 0.7 | http://szyyds.cn/tv/x.json |
| 21 | 📛挺好线路 ┃ 优质备用 | 15 KB/s | 稳98% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |
| 22 | ⚡俊宇线路 ┃ 蓝光秒播 | 17 KB/s | 稳50% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 23 | 奇迹库 | 16 KB/s | 稳90% | 100% | 33 | 0/1 | — | 1578ms | 0.7 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |

## 累积库地址探测结果

| 地址 | 类型 | 结果 |
|---|---|---|
| 🐯牛虎 ┃ 豆瓣热播 | 单仓 | 正常 |
| 🍵荷城茶秀 ┃ 道长经典 | 单仓 | 正常 |
| ⚡俊宇线路 ┃ 蓝光秒播 | 单仓 | 正常 |
| 🌟潇洒线路 ┃ 优质备用 | 单仓 | 正常 |
| 👿心魔线路 ┃ 极速专线 | 单仓 | 正常 |
| 📦小盒子线 ┃ 精品多线 | 单仓 | 正常 |
| 🚀周J线路 ┃ 备用维护 | 单仓 | 正常 |
| ☁️高天流云 ┃ 极速专线 | 单仓 | 正常 |
| 👑刘备线路 ┃ 经典整合 | 单仓 | 正常 |
| 🐴小马线路 ┃ 综合备用 | 单仓 | 正常 |
| 📛挺好线路 ┃ 优质备用 | 单仓 | 正常 |
| 🐺嗷呜线路 ┃ 原画秒播 | 单仓 | 正常 |
| 🌸香雅情线 ┃ 经典XYQ | 单仓 | 正常 |
| 🌱道长线路 ┃ DRPY旗舰 | 单仓 | 正常 |
| 🐼肥猫线路 ┃ 官方主力 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🍚饭太硬线 ┃ 旗舰片单 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🐟摸鱼接口 ┃ 4K极速 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 📺EasyTV ┃ 熵侦精选 | 打不开 | HTTPError |
| 🍃南风接口 ┃ 官方精选 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🚀王二小线 ┃ 综合推荐 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🐼肥猫线路 ┃ 备用镜像 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🍚饭太硬线 ┃ 备用镜像 | 打不开 | 非 JSON（可能是网页或加密内容） |
| svip | 单仓 | 正常 |
| 综艺XS | 单仓 | 正常 |
| 土拨鼠 | 单仓 | 正常 |
| xhztv 4K | 单仓 | 正常 |
| CatVod demo | 单仓 | 正常 |
| 奇迹库 | 单仓 | 正常 |
| 光影多仓 | 多仓（32 子仓） | 正常 |
| kgsp 666 | 单仓 | 正常 |
