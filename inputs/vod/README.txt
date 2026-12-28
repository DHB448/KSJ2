# 输入口 B：点播源 JSON 配置内容
# 把一段点播源 JSON 配置（含 sites 字段）保存为本目录下的 .json 文件，
# 例如 my_vod.json。程序会自动把它的 GitHub raw 地址加入清单并测试排序。
#
# 也可以在 GitHub Actions 页面手动触发时用 vod_json 参数直接粘贴 JSON 内容，
# 程序会保存为 inputs/vod/custom_<时间戳>.json 并随仓库回推。
