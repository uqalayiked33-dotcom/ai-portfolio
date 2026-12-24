# 恢复与后续制作

根目录 ~/Desktop/设计/墨间双锋_制作。

先读交付报告.md、PROGRESS.md、00_制作规范/storyboard.json、资产索引.json、08_审核记录/连续性终检.md。当前56首帧全部通过，不再从头生成。

S010/S011已改为由墨气凝剑，formation_end_reference及TAIL_S010/011是完成参考；S001–009空手。终局为S056，END_ANCHOR不另计镜号。

300秒静态分镜动态预演已存在。若首帧修改需先删除07_剪辑与预演/segments中对应镜号MP4缓存，再运行scripts/render_animatic.py；最终用完整解码检查帧数7200、总时长300秒、24fps，并检查尾段未触和淡白。

当前缺少已授权视频生成工具，角色动作视频未生成。工具可用后先试S010/S015/S019/S056，读取对应05_视频提示词；仅真实支持时用首尾帧。不购买、不发布，不绕过服务限制。通过实际动态审核后再生产其他镜头并作动作视频粗剪。

不要运行scripts/build_project.py覆盖当前状态。scripts/update_deliverables.py更新派生分镜、提示词、索引和浏览页；核心状态是storyboard.json及资产索引.json。图像参考最多5张。历史候选保留。
