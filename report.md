# 影视仓点播源测速报告

- 生成时间: 2026-12-14 08:11:32（耗时 94s）
- 主力清单 sources.json: 9 条 → 测到 11 条（写入 channels.json）
- 备选池 pool.json: 22 条 → 测到 12 条（写入 channels_pool.json）
- 合并去重后共测 50 条点播源，可用 23 条
- 每源测 3 轮；排序 = 中位速度 × 稳定性 × 成功率 × 播放系数
- 播放抽测：每个源挑最多 2 个 http 接口，搜「庆余年」→ 取播放地址 → 试拉首字节
- 黑名单: 1 条；永不删除: 0 条
- 失败判定：换 gh-proxy.org / gh-proxy.com / ghfast.top 等前缀各试一次，全都不通才计 1 次失败

## 主力档（channels.json，11 条）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | svip | 2012 KB/s | 稳92% | 100% | 246 | 1/1 | 2.2s | — | 1.0 | https://gh-proxy.com/https://raw.githubusercontent.com/xmbjm/svip/refs |
| 2 | 综艺XS | 2109 KB/s | 稳97% | 100% | 66 | 0/2 | — | — | 0.7 | https://cyao2q.github.io/files/xs.json |
| 3 | 🚀高天流云 | 1035 KB/s | 稳58% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/gaotianliuyun/g |
| 4 | xhztv 4K | 143 KB/s | 稳96% | 100% | 53 | 0/1 | — | — | 0.7 | http://xhztv.top/4k.json |
| 5 | CatVod demo | 92 KB/s | 稳87% | 100% | 47 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/ggrrttyyiii/Cat |
| 6 | kgsp 666 | 82 KB/s | 稳95% | 100% | 28 | 不可测 | — | — | 0.85 | https://jihulab.com/kgsp/tv/raw/box/666.json |
| 7 | 土拨鼠 | 86 KB/s | 稳94% | 100% | 32 | 0/1 | — | 12887ms | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/redscarful/xpg/ |
| 8 | 🚀小马线路 | 29 KB/s | 稳94% | 100% | 62 | 0/2 | — | — | 0.7 | https://szyyds.cn/tv/x.json |
| 9 | 🚀俊佬在线 | 15 KB/s | 稳98% | 100% | 24 | 不可测 | — | — | 0.85 | http://home.jundie.top:81/top98.json |
| 10 | 📛挺好分享 | 12 KB/s | 稳96% | 100% | 48 | 不可测 | — | — | 0.85 | https://ztha.top/TVBox/thdjk.json |
| 11 | 奇迹库 | 7 KB/s | 稳95% | 100% | 33 | 0/1 | — | 2666ms | 0.7 | https://700sjro44343.vicp.fun/eggp/qzku/tv.json |

## 备选档（channels_pool.json，12 条）

| # | 名称 | 速度 | 稳定性 | 成功率 | 站点数 | 可播/可达 | 起播 | 资源加载 | 播放系数 | 来源地址 |
|---|------|------|--------|--------|--------|-----------|------|----------|----------|----------|
| 1 | 👑刘备线路 ┃ 经典整合 | 6486 KB/s | 稳98% | 100% | 234 | 0/1 | — | — | 0.7 | http://raw.liucn.cc/box/m.json |
| 2 | 🌟潇洒线路 ┃ 优质备用 | 684 KB/s | 稳44% | 100% | 111 | 不可测 | — | — | 0.85 | https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/refs |
| 3 | 🐯牛虎 ┃ 豆瓣热播 | 558 KB/s | 稳70% | 100% | 197 | 1/2 | 2.4s | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/niubihu1/tvbox/ |
| 4 | ☁️高天流云 ┃ 极速专线 | 326 KB/s | 稳62% | 100% | 298 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/gaotianliuyun/g |
| 5 | 👿心魔线路 ┃ 极速专线 | 211 KB/s | 稳93% | 100% | 151 | 0/2 | — | — | 0.7 | https://gh-proxy.org/raw.githubusercontent.com/yw88075/tvbox/main/yw.j |
| 6 | 🌱道长线路 ┃ DRPY旗舰 | 221 KB/s | 稳84% | 100% | 152 | 0/2 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/qist/tvbox/mast |
| 7 | 🌸香雅情线 ┃ 经典XYQ | 117 KB/s | 稳96% | 100% | 48 | 0/1 | — | — | 0.7 | https://gh-proxy.org/https://raw.githubusercontent.com/xyq254245/xyqon |
| 8 | 📦小盒子线 ┃ 精品多线 | 77 KB/s | 稳97% | 100% | 53 | 不可测 | — | — | 0.85 | http://xhztv.top/dc/%E9%A5%AD%E5%A4%AA%E7%A1%AC/api.json |
| 9 | 🍵荷城茶秀 ┃ 道长经典 | 78 KB/s | 稳93% | 100% | 68 | 不可测 | — | — | 0.85 | https://ghfast.top/https://raw.githubusercontent.com/HeChengChaXiu/tvb |
| 10 | 🚀周J线路 ┃ 备用维护 | 31 KB/s | 稳95% | 100% | 26 | 不可测 | — | — | 0.85 | https://gh-proxy.org/https://raw.githubusercontent.com/zhoujck/config/ |
| 11 | 🐺嗷呜线路 ┃ 原画秒播 | 26 KB/s | 稳98% | 100% | 87 | 不可测 | — | — | 0.85 | https://9763.kstore.vip/aowu.json |
| 12 | 🐴小马线路 ┃ 综合备用 | 19 KB/s | 稳100% | 100% | 62 | 0/2 | — | — | 0.7 | http://szyyds.cn/tv/x.json |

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
| 备选 | 🍵荷城茶秀 ┃ 道长经典 | 单仓 | 正常 |
| 备选 | ⚡俊宇线路 ┃ 蓝光秒播 | 单仓 | 正常 |
| 备选 | 🌟潇洒线路 ┃ 优质备用 | 单仓 | 正常 |
| 备选 | 👿心魔线路 ┃ 极速专线 | 单仓 | 正常 |
| 备选 | 📦小盒子线 ┃ 精品多线 | 单仓 | 正常 |
| 备选 | 🚀周J线路 ┃ 备用维护 | 单仓 | 正常 |
| 备选 | ☁️高天流云 ┃ 极速专线 | 单仓 | 正常 |
| 备选 | 👑刘备线路 ┃ 经典整合 | 单仓 | 正常 |
| 备选 | 🐴小马线路 ┃ 综合备用 | 单仓 | 正常 |
| 备选 | 📛挺好线路 ┃ 优质备用 | 单仓 | 正常 |
| 备选 | 🐺嗷呜线路 ┃ 原画秒播 | 单仓 | 正常 |
| 备选 | 🌸香雅情线 ┃ 经典XYQ | 单仓 | 正常 |
| 备选 | 🌱道长线路 ┃ DRPY旗舰 | 单仓 | 正常 |
| 备选 | 🐼肥猫线路 ┃ 官方主力 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🍚饭太硬线 ┃ 旗舰片单 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🐟摸鱼接口 ┃ 4K极速 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 📺EasyTV ┃ 熵侦精选 | 打不开 | HTTPError |
| 备选 | 🍃南风接口 ┃ 官方精选 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🚀王二小线 ┃ 综合推荐 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🐼肥猫线路 ┃ 备用镜像 | 打不开 | 非 JSON（可能是网页或加密内容） |
| 备选 | 🍚饭太硬线 ┃ 备用镜像 | 打不开 | 非 JSON（可能是网页或加密内容） |

## 本次自动删除（连续 4 次探测失败）

- [备选] 🐼肥猫线路 ┃ 官方主力 —— 连续失败 4 次：https://d.kstore.dev/download/6296/fm.gif
- [备选] 🍚饭太硬线 ┃ 旗舰片单 —— 连续失败 4 次：http://www.xn--sss604efuw.cc/tv
- [备选] 🐟摸鱼接口 ┃ 4K极速 —— 连续失败 4 次：http://xn--ihqu10cn4c.xn--v4q818bf34b.top
- [备选] 📺EasyTV ┃ 熵侦精选 —— 连续失败 4 次：https://15318.kstore.space/easytv.jpg
- [备选] 🍃南风接口 ┃ 官方精选 —— 连续失败 4 次：https://gh-proxy.org/raw.githubusercontent.com/yoursmile66/TVBox/refs/heads/main/XC.json
- [备选] 🚀王二小线 ┃ 综合推荐 —— 连续失败 4 次：http://new.xn--4kq62z5rby2qupq9ub.top/
- [备选] 🐼肥猫线路 ┃ 备用镜像 —— 连续失败 4 次：https://w.junce.dpdns.org/fm.gif
- [备选] 🍚饭太硬线 ┃ 备用镜像 —— 连续失败 4 次：http://www.xn--sss604efuw.net/tv
