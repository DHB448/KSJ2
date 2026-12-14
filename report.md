# 影视仓点播源测速报告

- 生成时间: 2026-12-14 17:11:06（耗时 374s）
- 累积库 pool.json: 原有 22 条 + 本次新增 8 条 = 30 条
- 展开去重后共测 50 条点播源，可用 23 条，写入 channels.json 23 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条；永不删除: 4 条
- 失败判定：换 gh-proxy.org / gh-proxy.com / ghfast.top 等前缀各试一次，全都不通才计 1 次失败
- 本次并入的新地址: svip、综艺XS、土拨鼠、xhztv 4K、CatVod demo、奇迹库、光影多仓、kgsp 666

## 排名（channels.json，23 条）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | 👑刘备线路 ┃ 经典整合 | 201 KB/s | 稳48% | 100% | 234 | 不可测 | — | — | 0.85 | http://raw.liucn.cc/box/m.json |
| 2 | ⚡俊宇线路 ┃ 蓝光秒播 | 123 KB/s | 稳89% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 3 | 综艺XS | 101 KB/s | 稳97% | 100% | 66 | 不可测 | — | — | 0.85 | https://cyao2q.github.io/files/xs.json |
| 4 | 🐺嗷呜线路 ┃ 原画秒播 | 99 KB/s | 稳75% | 100% | 87 | 不可测 | — | — | 0.85 | https://9763.kstore.vip/aowu.json |
| 5 | 🐯牛虎 ┃ 豆瓣热播 | 83 KB/s | 稳65% | 100% | 197 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/niubihu1/tvbox/ |
| 6 | 📛挺好线路 ┃ 优质备用 | 76 KB/s | 稳76% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |
| 7 | kgsp 666 | 78 KB/s | 稳68% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 8 | svip | 71 KB/s | 稳83% | 100% | 246 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 9 | 🌱道长线路 ┃ DRPY旗舰 | 55 KB/s | 稳70% | 100% | 152 | 1/1 | 0.8s | — | 1.0 | https://gh-proxy.org/https://raw.githubusercontent.com/qist/tvbox/mast |
| 10 | ☁️高天流云 ┃ 极速专线 | 58 KB/s | 稳89% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/gaotianliuyun/g |
| 11 | 👿心魔线路 ┃ 极速专线 | 46 KB/s | 稳90% | 100% | 151 | 不可测 | — | — | 0.85 | https://gh-proxy.org/raw.githubusercontent.com/yw88075/tvbox/main/yw.j |
| 12 | 奇迹库 | 60 KB/s | 稳28% | 100% | 33 | 不可测 | — | 572ms | 0.85 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |
| 13 | 🌸香雅情线 ┃ 经典XYQ | 36 KB/s | 稳40% | 100% | 48 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/xyq254245/xyqon |
| 14 | CatVod demo | 29 KB/s | 稳68% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 15 | 🍵荷城茶秀 ┃ 道长经典 | 32 KB/s | 稳39% | 100% | 68 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/HeChengChaXiu/t |
| 16 | 土拨鼠 | 22 KB/s | 稳92% | 100% | 32 | 不可测 | — | 1476ms | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 17 | 📦小盒子线 ┃ 精品多线 | 23 KB/s | 稳61% | 100% | 53 | 不可测 | — | — | 0.85 | http://xhztv.top/dc/%E9%A5%AD%E5%A4%AA%E7%A1%AC/api.json |
| 18 | xhztv 4K | 26 KB/s | 稳38% | 100% | 53 | 0/1 | — | — | 0.7 | http://xhztv.top/4k.json |
| 19 | 🌟潇洒线路 ┃ 优质备用 | 16 KB/s | 稳35% | 100% | 111 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/refs |
| 20 | 🚀高天流云 | 13 KB/s | 稳43% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 21 | 🚀周J线路 ┃ 备用维护 | 9 KB/s | 稳98% | 100% | 26 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/zhoujck/config/ |
| 22 | 🚀小马线路 | 2 KB/s | 稳100% | 100% | 62 | 不可测 | — | — | 0.85 | https://szyyds.cn/tv/x.json |
| 23 | 🐴小马线路 ┃ 综合备用 | 1 KB/s | 稳100% | 100% | 62 | 不可测 | — | — | 0.85 | http://szyyds.cn/tv/x.json |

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
| 🐼肥猫线路 ┃ 官方主力 | 打不开 | URLError |
| 🍚饭太硬线 ┃ 旗舰片单 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🐟摸鱼接口 ┃ 4K极速 | 打不开 | URLError |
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

## 清单地址已自动换成能通的加速前缀

- https://ghfast.top/https://raw.githubusercontent.com/HeChengChaXiu/tvb  →  https://gh-proxy.com/https://raw.githubusercontent.com/HeChengChaXiu/t
