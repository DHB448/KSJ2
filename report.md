# 影视仓点播源测速报告

- 生成时间: 2026-12-13 12:53:49（耗时 36s）
- 清单: 22 个地址（多仓/单仓混填），展开后 14 条点播源，可用 14 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条
- 失败判定：换 gh-proxy.org / gh-proxy.com / ghfast.top 等前缀各试一次，全都不通才计 1 次失败

## 排名（channels.json 的内容）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | 👑刘备线路 ┃ 经典整合 [在线] | 1518 KB/s | 稳86% | 100% | 234 | 0/1 | — | — | 0.7 | http://raw.liucn.cc/box/m.json |
| 2 | 🐯牛虎 ┃ 豆瓣热播 [在线] | 762 KB/s | 稳70% | 100% | 197 | 1/2 | 1.3s | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/niubihu1/tvbox/ |
| 3 | ☁️高天流云 ┃ 极速专线 [在线] | 402 KB/s | 稳81% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/gaotianliuyun/g |
| 4 | 👿心魔线路 ┃ 极速专线 [在线] | 409 KB/s | 稳80% | 100% | 151 | 0/2 | — | — | 0.7 | https://gh-proxy.org/raw.githubusercontent.com/yw88075/tvbox/main/yw.j |
| 5 | 🌟潇洒线路 ┃ 优质备用 [在线] | 236 KB/s | 稳94% | 100% | 111 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/refs |
| 6 | 🌱道长线路 ┃ DRPY旗舰 [在线] | 296 KB/s | 稳66% | 100% | 152 | 0/2 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/qist/tvbox/mast |
| 7 | 🌸香雅情线 ┃ 经典XYQ [在线] | 216 KB/s | 稳97% | 100% | 48 | 0/1 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/xyq254245/xyqon |
| 8 | 🍵荷城茶秀 ┃ 道长经典 [在线] | 105 KB/s | 稳96% | 100% | 68 | 不可测 | — | — | 0.85 | https://ghfast.top/https://raw.githubusercontent.com/HeChengChaXiu/tvb |
| 9 | 📦小盒子线 ┃ 精品多线 [在线] | 75 KB/s | 稳60% | 100% | 53 | 不可测 | — | — | 0.85 | http://xhztv.top/dc/%E9%A5%AD%E5%A4%AA%E7%A1%AC/api.json |
| 10 | 🚀周J线路 ┃ 备用维护 [在线] | 56 KB/s | 稳97% | 100% | 26 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/zhoujck/config/ |
| 11 | 🐺嗷呜线路 ┃ 原画秒播 [在线] | 24 KB/s | 稳90% | 100% | 87 | 不可测 | — | — | 0.85 | https://9763.kstore.vip/aowu.json |
| 12 | ⚡俊宇线路 ┃ 蓝光秒播 [在线] | 16 KB/s | 稳83% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 13 | 🐴小马线路 ┃ 综合备用 [在线] | 21 KB/s | 稳47% | 100% | 62 | 0/2 | — | — | 0.7 | http://szyyds.cn/tv/x.json |
| 14 | 📛挺好线路 ┃ 优质备用 [在线] | 12 KB/s | 稳40% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |

## 清单地址探测结果

| 地址 | 类型 | 结果 |
|---|---|---|
| 🐯牛虎 ┃ 豆瓣热播 [在线] | 单仓 | 正常 |
| 🐼肥猫线路 ┃ 官方主力 [在线] | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🍚饭太硬线 ┃ 旗舰片单 [在线] | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🐟摸鱼接口 ┃ 4K极速 [在线] | 打不开 | 非 JSON（可能是网页或加密内容） |
| 📺EasyTV ┃ 熵侦精选 [在线] | 打不开 | HTTPError |
| 🍃南风接口 ┃ 官方精选 [在线] | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🍵荷城茶秀 ┃ 道长经典 [在线] | 单仓 | 正常 |
| ⚡俊宇线路 ┃ 蓝光秒播 [在线] | 单仓 | 正常 |
| 🚀王二小线 ┃ 综合推荐 [在线] | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🌟潇洒线路 ┃ 优质备用 [在线] | 单仓 | 全部子源不可用 |
| 👿心魔线路 ┃ 极速专线 [在线] | 单仓 | 正常 |
| 📦小盒子线 ┃ 精品多线 [在线] | 单仓 | 正常 |
| 🐼肥猫线路 ┃ 备用镜像 [在线] | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🍚饭太硬线 ┃ 备用镜像 [在线] | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🚀周J线路 ┃ 备用维护 [在线] | 单仓 | 正常 |
| ☁️高天流云 ┃ 极速专线 [在线] | 单仓 | 正常 |
| 👑刘备线路 ┃ 经典整合 [在线] | 单仓 | 正常 |
| 🐴小马线路 ┃ 综合备用 [在线] | 单仓 | 正常 |
| 📛挺好线路 ┃ 优质备用 [在线] | 单仓 | 正常 |
| 🐺嗷呜线路 ┃ 原画秒播 [在线] | 单仓 | 正常 |
| 🌸香雅情线 ┃ 经典XYQ [在线] | 单仓 | 正常 |
| 🌱道长线路 ┃ DRPY旗舰 [在线] | 单仓 | 正常 |

## 清单地址已自动换成能通的加速前缀

- https://raw.githubusercontent.com/qist/tvbox/refs/heads/master/xiaosa/  →  https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/refs
