# 影视仓点播源测速报告

- 生成时间: 2026-12-18 07:09:20（耗时 142s）
- 累积库 pool.json: 原有 39 条 + 本次新增 0 条 = 39 条
- 展开去重后共测 54 条点播源，可用 27 条，写入 channels.json 27 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条；永不删除: 4 条
- 失败判定：换 gh-proxy.org / gh-proxy.com / ghfast.top 等前缀各试一次，全都不通才计 1 次失败

## 排名（channels.json，27 条）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | svip | 905 KB/s | 稳86% | 100% | 246 | 1/1 | 1.5s | — | 1.0 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 2 | 🐯牛虎 ┃ 豆瓣热播 | 939 KB/s | 稳94% | 100% | 197 | 1/2 | 2.7s | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/niubihu1/tvbox/ |
| 3 | 👑刘备线路 ┃ 经典整合 | 1246 KB/s | 稳57% | 100% | 234 | 0/1 | — | — | 0.7 | http://raw.liucn.cc/box/m.json |
| 4 | ☁️高天流云 ┃ 极速专线 | 575 KB/s | 稳87% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/gaotianliuyun/g |
| 5 | 🚀15-健康家用 | 695 KB/s | 稳46% | 100% | 64 | 不可测 | — | — | 0.85 | https://gitlab.com/noimank/tvbox/-/raw/main/tvbox1.json |
| 6 | 👿心魔线路 ┃ 极速专线 | 631 KB/s | 稳76% | 100% | 151 | 0/2 | — | — | 0.7 | https://gh-proxy.org/raw.githubusercontent.com/yw88075/tvbox/main/yw.j |
| 7 | 🚀高天流云 | 476 KB/s | 稳89% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 8 | 综艺XS | 655 KB/s | 稳47% | 100% | 66 | 0/2 | — | — | 0.7 | https://cyao2q.github.io/files/xs.json |
| 9 | 🌱道长线路 ┃ DRPY旗舰 | 472 KB/s | 稳90% | 100% | 153 | 0/2 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/qist/tvbox/mast |
| 10 | 🌟潇洒线路 ┃ 优质备用 | 252 KB/s | 稳86% | 100% | 111 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/refs |
| 11 | 🚀5-Clun在线 | 219 KB/s | 稳80% | 100% | 103 | 2/2 | 0.4s | — | 1.0 | https://clun.top/box.json |
| 12 | 土拨鼠 | 243 KB/s | 稳91% | 100% | 41 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 13 | CatVod demo | 241 KB/s | 稳82% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 14 | 🌸香雅情线 ┃ 经典XYQ | 260 KB/s | 稳99% | 100% | 48 | 0/1 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/xyq254245/xyqon |
| 15 | 🚀11-高天流云 XYQ | 196 KB/s | 稳87% | 100% | 49 | 不可测 | — | — | 0.85 | https://gh-proxy.com/raw.githubusercontent.com/gaotianliuyun/gao/maste |
| 16 | 🍵荷城茶秀 ┃ 道长经典 | 173 KB/s | 稳77% | 100% | 68 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/HeChengChaXiu/t |
| 17 | xhztv 4K | 130 KB/s | 稳99% | 100% | 53 | 0/1 | — | — | 0.7 | http://xhztv.top/4k.json |
| 18 | 📦小盒子线 ┃ 精品多线 | 71 KB/s | 稳99% | 100% | 53 | 不可测 | — | — | 0.85 | http://xhztv.top/dc/%E9%A5%AD%E5%A4%AA%E7%A1%AC/api.json |
| 19 | kgsp 666 | 69 KB/s | 稳100% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 20 | 🚀6-FongMI线路 | 86 KB/s | 稳93% | 100% | 33 | 0/2 | — | — | 0.7 | https://gh-proxy.com/raw.githubusercontent.com//gaotianliuyun/gao/mast |
| 21 | 🚀周J线路 ┃ 备用维护 | 59 KB/s | 稳84% | 100% | 20 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/zhoujck/config/ |
| 22 | 🐺嗷呜线路 ┃ 原画秒播 | 33 KB/s | 稳70% | 100% | 88 | 不可测 | — | — | 0.85 | https://9763.kstore.vip/aowu.json |
| 23 | 🚀小马线路 | 32 KB/s | 稳100% | 100% | 62 | 0/2 | — | — | 0.7 | https://szyyds.cn/tv/x.json |
| 24 | 🐴小马线路 ┃ 综合备用 | 21 KB/s | 稳99% | 100% | 62 | 0/2 | — | — | 0.7 | http://szyyds.cn/tv/x.json |
| 25 | 📛挺好线路 ┃ 优质备用 | 13 KB/s | 稳100% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |
| 26 | 奇迹库 | 14 KB/s | 稳90% | 100% | 33 | 0/1 | — | 1701ms | 0.7 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |
| 27 | ⚡俊宇线路 ┃ 蓝光秒播 | 13 KB/s | 稳62% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |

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
| 🚀2-饭太硬推荐 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🚀3-小饭太硬备用 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🚀4-星光影库 | 无可用站点 | 点播站点仅 0 个、没有子仓 |
| 🚀5-Clun在线 | 单仓 | 正常 |
| 🚀6-FongMI线路 | 单仓 | 正常 |
| 🚀8-巧计线路 | 打不开 | URLError |
| 🚀9-欧歌4K | 打不开 | HTTPError |
| 🚀11-高天流云 XYQ | 单仓 | 正常 |
| 🚀12-影探线路 | 打不开 | HTTPError |
| 🚀13-南风 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 🚀14-无意线路 | 打不开 | HTTPError |
| 🚀15-健康家用 | 单仓 | 正常 |

## 永不删除（已在 pinned.json，失败也不删）

- 🐼肥猫线路 ┃ 官方主力 —— 已连续失败 5 次，按名单保留：https://d.kstore.dev/download/6296/fm.gif
- 🍚饭太硬线 ┃ 旗舰片单 —— 已连续失败 5 次，按名单保留：http://www.xn--sss604efuw.cc/tv
- 🚀王二小线 ┃ 综合推荐 —— 已连续失败 5 次，按名单保留：http://new.xn--4kq62z5rby2qupq9ub.top/
- 🐼肥猫线路 ┃ 备用镜像 —— 已连续失败 5 次，按名单保留：https://w.junce.dpdns.org/fm.gif
- 🍚饭太硬线 ┃ 备用镜像 —— 已连续失败 5 次，按名单保留：http://www.xn--sss604efuw.net/tv
