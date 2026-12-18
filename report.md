# 影视仓点播源测速报告

- 生成时间: 2026-12-18 01:41:17（耗时 149s）
- 累积库 pool.json: 原有 30 条 + 本次新增 12 条 = 42 条
- 展开去重后共测 54 条点播源，可用 27 条，写入 channels.json 27 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条；永不删除: 4 条
- 失败判定：换 gh-proxy.org / gh-proxy.com / ghfast.top 等前缀各试一次，全都不通才计 1 次失败
- 本次并入的新地址: 🚀2-饭太硬推荐、🚀3-小饭太硬备用、🚀4-星光影库、🚀5-Clun在线、🚀6-FongMI线路、🚀8-巧计线路、🚀9-欧歌4K、🚀11-高天流云 XYQ、🚀12-影探线路、🚀13-南风、🚀14-无意线路、🚀15-健康家用

## 排名（channels.json，27 条）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | 👑刘备线路 ┃ 经典整合 | 1696 KB/s | 稳67% | 100% | 234 | 0/1 | — | — | 0.7 | http://raw.liucn.cc/box/m.json |
| 2 | svip | 997 KB/s | 稳77% | 100% | 246 | 1/1 | 1.0s | — | 1.0 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 3 | 综艺XS | 1168 KB/s | 稳94% | 100% | 66 | 0/2 | — | — | 0.7 | https://cyao2q.github.io/files/xs.json |
| 4 | 🚀高天流云 | 483 KB/s | 稳89% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 5 | 🚀15-健康家用 | 648 KB/s | 稳32% | 100% | 64 | 不可测 | — | — | 0.85 | https://gitlab.com/noimank/tvbox/-/raw/main/tvbox1.json |
| 6 | 🐯牛虎 ┃ 豆瓣热播 | 450 KB/s | 稳86% | 100% | 197 | 1/2 | 2.8s | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/niubihu1/tvbox/ |
| 7 | 🌟潇洒线路 ┃ 优质备用 | 403 KB/s | 稳55% | 100% | 111 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/refs |
| 8 | 🚀11-高天流云 XYQ | 266 KB/s | 稳95% | 100% | 49 | 不可测 | — | — | 0.85 | https://gh-proxy.com/raw.githubusercontent.com/gaotianliuyun/gao/maste |
| 9 | ☁️高天流云 ┃ 极速专线 | 236 KB/s | 稳96% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/gaotianliuyun/g |
| 10 | 🚀5-Clun在线 | 236 KB/s | 稳94% | 100% | 103 | 1/2 | 1.2s | — | 0.85 | https://clun.top/box.json |
| 11 | 👿心魔线路 ┃ 极速专线 | 210 KB/s | 稳90% | 100% | 151 | 0/2 | — | — | 0.7 | https://gh-proxy.org/raw.githubusercontent.com/yw88075/tvbox/main/yw.j |
| 12 | 🍵荷城茶秀 ┃ 道长经典 | 220 KB/s | 稳46% | 100% | 68 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/HeChengChaXiu/t |
| 13 | 🌱道长线路 ┃ DRPY旗舰 | 167 KB/s | 稳96% | 100% | 153 | 0/2 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/qist/tvbox/mast |
| 14 | xhztv 4K | 139 KB/s | 稳98% | 100% | 53 | 0/1 | — | — | 0.7 | http://xhztv.top/4k.json |
| 15 | 🚀6-FongMI线路 | 157 KB/s | 稳67% | 100% | 33 | 0/2 | — | — | 0.7 | https://gh-proxy.com/raw.githubusercontent.com//gaotianliuyun/gao/mast |
| 16 | 🌸香雅情线 ┃ 经典XYQ | 120 KB/s | 稳89% | 100% | 48 | 0/1 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/xyq254245/xyqon |
| 17 | 土拨鼠 | 106 KB/s | 稳65% | 100% | 41 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 18 | CatVod demo | 84 KB/s | 稳96% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 19 | 📦小盒子线 ┃ 精品多线 | 76 KB/s | 稳99% | 100% | 53 | 不可测 | — | — | 0.85 | http://xhztv.top/dc/%E9%A5%AD%E5%A4%AA%E7%A1%AC/api.json |
| 20 | kgsp 666 | 83 KB/s | 稳22% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 21 | 🚀小马线路 | 28 KB/s | 稳100% | 100% | 62 | 0/2 | — | — | 0.7 | https://szyyds.cn/tv/x.json |
| 22 | 🚀周J线路 ┃ 备用维护 | 23 KB/s | 稳96% | 100% | 20 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/zhoujck/config/ |
| 23 | 🐺嗷呜线路 ┃ 原画秒播 | 24 KB/s | 稳89% | 100% | 88 | 不可测 | — | — | 0.85 | https://9763.kstore.vip/aowu.json |
| 24 | 🐴小马线路 ┃ 综合备用 | 19 KB/s | 稳97% | 100% | 62 | 0/2 | — | — | 0.7 | http://szyyds.cn/tv/x.json |
| 25 | ⚡俊宇线路 ┃ 蓝光秒播 | 15 KB/s | 稳98% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 26 | 📛挺好线路 ┃ 优质备用 | 12 KB/s | 稳100% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |
| 27 | 奇迹库 | 14 KB/s | 稳100% | 100% | 33 | 0/1 | — | 1887ms | 0.7 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |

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

## 本次自动删除（连续 4 次探测失败）

- 🐟摸鱼接口 ┃ 4K极速 —— 连续失败 4 次：http://xn--ihqu10cn4c.xn--v4q818bf34b.top
- 📺EasyTV ┃ 熵侦精选 —— 连续失败 4 次：https://15318.kstore.space/easytv.jpg
- 🍃南风接口 ┃ 官方精选 —— 连续失败 4 次：https://gh-proxy.org/raw.githubusercontent.com/yoursmile66/TVBox/refs/heads/main/XC.json

## 永不删除（已在 pinned.json，失败也不删）

- 🐼肥猫线路 ┃ 官方主力 —— 已连续失败 4 次，按名单保留：https://d.kstore.dev/download/6296/fm.gif
- 🍚饭太硬线 ┃ 旗舰片单 —— 已连续失败 4 次，按名单保留：http://www.xn--sss604efuw.cc/tv
- 🚀王二小线 ┃ 综合推荐 —— 已连续失败 4 次，按名单保留：http://new.xn--4kq62z5rby2qupq9ub.top/
- 🐼肥猫线路 ┃ 备用镜像 —— 已连续失败 4 次，按名单保留：https://w.junce.dpdns.org/fm.gif
- 🍚饭太硬线 ┃ 备用镜像 —— 已连续失败 4 次，按名单保留：http://www.xn--sss604efuw.net/tv
