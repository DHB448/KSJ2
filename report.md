# 影视仓点播源测速报告

- 生成时间: 2026-12-13 13:33:52（耗时 93s）
- 主力清单 sources.json: 9 条 → 测到 11 条（写入 channels.json）
- 备选池 pool.json: 22 条 → 测到 12 条（写入 channels_pool.json）
- 合并去重后共测 50 条点播源，可用 23 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条
- 失败判定：换 gh-proxy.org / gh-proxy.com / ghfast.top 等前缀各试一次，全都不通才计 1 次失败

## 主力档（channels.json，11 条）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | svip | 1324 KB/s | 稳98% | 100% | 246 | 1/1 | 2.5s | — | 1.0 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 2 | 综艺XS | 2688 KB/s | 稳14% | 100% | 66 | 0/2 | — | — | 0.7 | https://cyao2q.github.io/files/xs.json |
| 3 | xhztv 4K | 1083 KB/s | 稳77% | 100% | 53 | 0/1 | — | — | 0.7 | http://xhztv.top/4k.json |
| 4 | 🚀高天流云 | 1001 KB/s | 稳46% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 5 | CatVod demo | 521 KB/s | 稳94% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 6 | 土拨鼠 | 481 KB/s | 稳84% | 100% | 32 | 0/1 | — | 9769ms | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 7 | kgsp 666 | 149 KB/s | 稳22% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 8 | 奇迹库 | 17 KB/s | 稳97% | 100% | 33 | 0/1 | — | 3422ms | 0.7 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |
| 9 | 🚀小马线路 | 19 KB/s | 稳66% | 100% | 62 | 0/2 | — | — | 0.7 | https://szyyds.cn/tv/x.json |
| 10 | 🚀俊佬在线 | 18 KB/s | 稳30% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 11 | 📛挺好分享 | 12 KB/s | 稳23% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |

## 备选档（channels_pool.json，12 条）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | 👑刘备线路 ┃ 经典整合 | 6678 KB/s | 稳95% | 100% | 234 | 0/1 | — | — | 0.7 | http://raw.liucn.cc/box/m.json |
| 2 | 🐯牛虎 ┃ 豆瓣热播 | 1975 KB/s | 稳53% | 100% | 197 | 1/2 | 1.6s | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/niubihu1/tvbox/ |
| 3 | ☁️高天流云 ┃ 极速专线 | 1349 KB/s | 稳90% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/gaotianliuyun/g |
| 4 | 🌱道长线路 ┃ DRPY旗舰 | 1302 KB/s | 稳75% | 100% | 152 | 0/2 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/qist/tvbox/mast |
| 5 | 👿心魔线路 ┃ 极速专线 | 1343 KB/s | 稳64% | 100% | 151 | 0/2 | — | — | 0.7 | https://gh-proxy.org/raw.githubusercontent.com/yw88075/tvbox/main/yw.j |
| 6 | 📦小盒子线 ┃ 精品多线 | 670 KB/s | 稳66% | 100% | 53 | 不可测 | — | — | 0.85 | http://xhztv.top/dc/%E9%A5%AD%E5%A4%AA%E7%A1%AC/api.json |
| 7 | 🌸香雅情线 ┃ 经典XYQ | 614 KB/s | 稳74% | 100% | 48 | 0/1 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/xyq254245/xyqon |
| 8 | 🌟潇洒线路 ┃ 优质备用 | 346 KB/s | 稳90% | 100% | 111 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/refs |
| 9 | 🍵荷城茶秀 ┃ 道长经典 | 273 KB/s | 稳98% | 100% | 68 | 不可测 | — | — | 0.85 | https://ghfast.top/https://raw.githubusercontent.com/HeChengChaXiu/tvb |
| 10 | 🚀周J线路 ┃ 备用维护 | 191 KB/s | 稳92% | 100% | 26 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/zhoujck/config/ |
| 11 | 🐺嗷呜线路 ┃ 原画秒播 | 59 KB/s | 稳61% | 100% | 87 | 不可测 | — | — | 0.85 | https://9763.kstore.vip/aowu.json |
| 12 | 🐴小马线路 ┃ 综合备用 | 12 KB/s | 稳50% | 100% | 62 | 0/2 | — | — | 0.7 | http://szyyds.cn/tv/x.json |

## 清单地址探测结果

| 档位 | 地址 | 类型 | 结果 |
|---|---|---|---|
| 主力 | svip | 单仓 | 正常 |
| 主力 | 综艺XS | 单仓 | 正常 |
| 主力 | 土拨鼠 | 单仓 | 正常 |
| 主力 | xhztv 4K | 单仓 | 正常 |
| 主力 | CatVod demo | 单仓 | 正常 |
| 主力 | 奇迹库 | 单仓 | 正常 |
| 主力 | 光影多仓 | 多仓（32 子仓） | 正常 |
| 主力 | 挺好 | 单仓 | 正常 |
| 主力 | kgsp 666 | 单仓 | 正常 |
| 备选 | 🐯牛虎 ┃ 豆瓣热播 | 单仓 | 正常 |
| 备选 | 🐼肥猫线路 ┃ 官方主力 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🍚饭太硬线 ┃ 旗舰片单 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🐟摸鱼接口 ┃ 4K极速 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 📺EasyTV ┃ 熵侦精选 | 打不开 | HTTPError |
| 备选 | 🍃南风接口 ┃ 官方精选 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🍵荷城茶秀 ┃ 道长经典 | 单仓 | 正常 |
| 备选 | ⚡俊宇线路 ┃ 蓝光秒播 | 单仓 | 正常 |
| 备选 | 🚀王二小线 ┃ 综合推荐 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🌟潇洒线路 ┃ 优质备用 | 单仓 | 正常 |
| 备选 | 👿心魔线路 ┃ 极速专线 | 单仓 | 正常 |
| 备选 | 📦小盒子线 ┃ 精品多线 | 单仓 | 正常 |
| 备选 | 🐼肥猫线路 ┃ 备用镜像 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🍚饭太硬线 ┃ 备用镜像 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🚀周J线路 ┃ 备用维护 | 单仓 | 正常 |
| 备选 | ☁️高天流云 ┃ 极速专线 | 单仓 | 正常 |
| 备选 | 👑刘备线路 ┃ 经典整合 | 单仓 | 正常 |
| 备选 | 🐴小马线路 ┃ 综合备用 | 单仓 | 正常 |
| 备选 | 📛挺好线路 ┃ 优质备用 | 单仓 | 正常 |
| 备选 | 🐺嗷呜线路 ┃ 原画秒播 | 单仓 | 正常 |
| 备选 | 🌸香雅情线 ┃ 经典XYQ | 单仓 | 正常 |
| 备选 | 🌱道长线路 ┃ DRPY旗舰 | 单仓 | 正常 |

## 本次自动删除（连续 2 次探测失败）

- [备选] 🐼肥猫线路 ┃ 官方主力 —— 连续失败 2 次：https://d.kstore.dev/download/6296/fm.gif
- [备选] 🍚饭太硬线 ┃ 旗舰片单 —— 连续失败 2 次：http://www.xn--sss604efuw.cc/tv
- [备选] 🐟摸鱼接口 ┃ 4K极速 —— 连续失败 2 次：http://xn--ihqu10cn4c.xn--v4q818bf34b.top
- [备选] 📺EasyTV ┃ 熵侦精选 —— 连续失败 2 次：https://15318.kstore.space/easytv.jpg
- [备选] 🍃南风接口 ┃ 官方精选 —— 连续失败 2 次：https://gh-proxy.org/raw.githubusercontent.com/yoursmile66/TVBox/refs/heads/main/XC.json
- [备选] 🚀王二小线 ┃ 综合推荐 —— 连续失败 2 次：http://new.xn--4kq62z5rby2qupq9ub.top/
- [备选] 🐼肥猫线路 ┃ 备用镜像 —— 连续失败 2 次：https://w.junce.dpdns.org/fm.gif
- [备选] 🍚饭太硬线 ┃ 备用镜像 —— 连续失败 2 次：http://www.xn--sss604efuw.net/tv
