from pathlib import Path
import json,csv,html,hashlib
P=Path(__file__).resolve().parents[1]
shots=json.loads((P/'00_制作规范/storyboard.json').read_text());assets=json.loads((P/'资产索引.json').read_text())
fields=['id','act','duration','start','end','title','purpose','scale','camera','start_pose','action','end_pose','direction','first_frame','reference_assets','transition','sound','risk','fallback','suggested_generation_seconds','trim_in','trim_out']
with (P/'00_制作规范/56镜分镜表.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
 for s in shots:w.writerow({k:('|'.join(s[k]) if isinstance(s[k],list) else s[k]) for k in fields})
md='# 《墨间双锋》完整分镜 · 当前版本\n\n56镜，300秒；幕时长45/55/65/75/60秒。\n\n'
for s in shots:
 md+=f"## {s['id']} · 第{s['act']}幕 · {s['start']}–{s['end']}s · {s['title']}\n\n成片{s['duration']}秒；建议生成{s['suggested_generation_seconds']}秒，取1至{s['trim_out']}秒。叙事作用：{s['purpose']}。\n\n- 景别：{s['scale']}；机位：{s['camera']}。\n- 首帧/起始位置：{s['first_frame']}。\n- 主动作：{s['action']}。\n- 动作结果/结束姿态：{s['end_pose']}。\n- 运动方向：{s['direction']}。\n- 参考：{'、'.join(s['reference_assets'])}。\n- 转场：{s['transition']}；声音：{s['sound']}。\n- 风险：{s['risk']}；替代：{s['fallback']}。\n- 首帧：{s['image_status']}；{s['image_path']}。\n\n"
(P/'00_制作规范/56镜完整分镜.md').write_text(md,encoding='utf-8')
assetmap={a['id']:a for a in assets}
styles='精细古风人物线描与中国水墨薄染，形体清楚而边缘松动。角色面手、发冠、持剑手与直剑结构稳定。发丝细碎、袖摆薄层叠边、断续细线、干笔飞白，局部虚实轮廓。黑白灰，既有青玉暗金可保留。不可均匀硬描边、绒毛、全图模糊、摄影皮肤、三维、文字水印、雨雷、橙色火花、霓虹光束。'
constraints='保持人物脸型、五官、体型、发冠、束发与服装层次，白袍白玉冠与山墨下摆、黑袍黑冠暗金与窄袖护腕均不得改变。双剑在S010/S011凝成后始终由右手持有；S001–009均为空手，凝剑首帧也为空手；白剑银白细直刃、白玉柄、小青玉珠白穗；黑剑宽直玄铁刃、简单护手深柄。剑不可弯折复制、手指不可增生、不得身体穿模。镜头不越轴，白左向右、黑右向左（第一幕按分镜指定）。墨效不遮脸手剑；无人受伤，不发生穿刺。'
styles+=' 保留角色身份骨相，但面部以淡墨块面、简练线条和留白表现，去浓唇色、皮肤精修高光和写实渐变。近景只强调眉眼或下颌一项，中景概括五官，远景只读头向剪影。朦胧来自省笔，不能失焦。'
allprompts=[];jobs=[];timeline=[]
for s in shots:
 refs=[];refdesc=[];missing=[]
 for r in s['reference_assets']:
  a=assetmap.get(r)
  if a and a['status']=='通过' and a.get('path'):
   refs.append(str(P/a['path']));refdesc.append(f"图{len(refs)}={r}；角色图仅参考角色身份与服装，场景图仅参考环境，武器图仅参考剑结构")
  else:missing.append(r)
 # Keep missing weapon references explicit, do not pretend supplied.
 imageprompt=f'''《墨间双锋》分镜首帧 {s['id']}，第{s['act']}幕。独立一张横向16:9电影分镜画面，无拼图、文字、标签、边框。参考角色图是同一人物的四视图，只取本镜所需人物，绝不能复制成四个人。仅改变姿态、观察角与场景，不重新设计人物。参考分工：{'；'.join(refdesc)}。
景别：{s['scale']}。机位与构图：{s['camera']}；画面必须固定在以下起始状态：{s['first_frame']}。
只绘制上述起始状态，不额外完成后续动作，保留可启动动作的屈肘、屈膝与空间余量。只出现本镜叙事所需人物，无多余人。面部中性自然，闭口，发丝细碎，不强风。环境留白、人物与背景分离。
{styles}
{constraints if int(s['id'][1:])>=12 else '本镜首帧尚未凝出剑：双手空着，画面绝对不出现剑、剑柄、剑鞘或武器，主角保持定稿服饰，不加配件。'}
若本镜是剑刃特写，优先保证直刃宽度、材质、方向与清楚空隙，不强行塞人物脸。若本镜为环境或脚部特写，尊重景别而不塞入全身。不要血、伤、爆炸或死亡。最终S056两剑尖必须有明确白隙、尚未碰触。'''
 jobs.append(dict(id=s['id'],prompt=imageprompt,refs=refs,missing_refs=missing,path=s['image_path'],status=s['image_status']))
 prompt=f'''# {s['id']} · {s['title']} · 图生视频提示词

首帧：{str(P/s['image_path']) if s['image_path'] else '待实际生成/通过；不得声称已提供'}
首帧审核：{s['image_status']}；{s['review']}
参考：{'；'.join(refs)}
缺失参考：{'、'.join(missing) if missing else '无'}

成片时长{s['duration']}秒，建议生成{s['suggested_generation_seconds']}秒，入点1秒、出点{s['trim_out']}秒；实际模型时长上限与首尾帧能力均待接入后核实，不假定存在。当前视频尚未生成。

起始姿态：{s['start_pose']}。
单一主要动作：{s['action']}。
结束姿态与结果：{s['end_pose']}。
角色运动方向：{s['direction']}。
摄影机：{s['camera']}。不额外环绕或突然跳切。
衣发与墨尾：缓步游丝贴近衣发微滞后；加速时由发梢袖口衣摆沿运动反向拉长，近清远断；转向先保留惯性再弯折，急停人物先停而衣发墨尾后收。白尾细长淡并带飞白间隙，黑尾厚沉积墨；挥剑墨痕沿实际剑路，接触点与受力先可见再散墨。静止准备首帧无高速墨尾，不生分身、不遮剑路、不变烟雾尾焰。动作开始后0.15秒跟随惯性轻动，主束稳定，边缘游丝和薄衣层轻微延迟，收势后逐渐停下。没有强风或衣发闪烁。
水墨与环境：{'第2秒后剑气随本次动作沿既定方向出现，在人物后方或剑刃轨迹侧面铺开；先动作后墨效，末段回落，不遮脸手剑' if 19<=int(s['id'][1:])<=45 else '首段不新增墨效；环境只按分镜所述轻动，交点仅少量散墨与短促留白，禁止橙色火花'}。环境变化限定为本镜主动作引发的变化，不突然生成新建筑或人物。
必须保持不变：{constraints}
风格：{styles}
禁止错误：身份漂移、换脸换冠、换手、剑身弯折、两剑粘连、额外肢体、手指畸形、穿模、方向反转、墨雾盖住关键动作、无故快速运动、尾部失控。{('终局绝不接触，绝不补撞，绝无爆炸穿刺胜负。' if int(s['id'][1:])>=54 else '')}
声音标记：{s['sound']}。
风险：{s['risk']}。备选：{s['fallback']}。
尾姿约束：以以上结束姿态为验收依据；仅当工具真实支持首尾帧时使用额外尾帧，未支持不得声称已施加约束。
'''
 if s['id'] in ['S010','S011']:prompt+='\n凝剑专项：'+s['action']+'。墨从袖边或掌外聚集，绝不穿皮肤；实体完成后匹配武器定稿并稳定保持。禁止剑鞘、激光、雷火、传送门、科技粒子。成形结束参考：'+s.get('formation_end_reference','')+'；仅实际工具支持时使用首尾帧约束。\n'
 if s['id']=='S056':prompt+='\n特别实施：首帧本身是独立终局锚点。优先本地静帧悬停4秒+淡白2秒，无需生成两剑接近动作。整段静音。\n'
 (P/'05_视频提示词'/f"{s['id']}_图生视频.md").write_text(prompt,encoding='utf-8');allprompts.append(prompt)
 timeline.append(dict(shot=s['id'],start_seconds=s['start'],duration_seconds=s['duration'],start_frame=s['start']*24,end_frame_exclusive=s['end']*24,source=s['image_path'],source_type='静态首帧' if s['image_path'] else '缺失',video_generated=False,audio_cue=s['sound'],transition=s['transition']))
(P/'05_视频提示词/56镜提示词全集.md').write_text('\n\n---\n\n'.join(allprompts),encoding='utf-8')
(P/'scripts/image_jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=2))
(P/'07_剪辑与预演/timeline.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=2))
with (P/'资产索引.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['编号','类型','状态','路径','版本','审核'])
 for a in assets:w.writerow([a['id'],'资产',a['status'],a.get('path',''),a.get('version',0),a.get('review','')])
 for s in shots:w.writerow([s['id'],'首帧',s['image_status'],s['image_path'],s['version'],s['review']])
cards=[]
for s in shots:
 im=f'<img loading="lazy" src="{html.escape(s["image_path"])}">' if s['image_path'] else '<div class="missing">尚无首帧</div>'
 cards.append(f'<article>{im}<div><b>{s["id"]} · {s["title"]}</b><span>{s["start"]}–{s["end"]}s · {s["image_status"]}</span><p>{html.escape(s["action"])}</p><p class="note">{html.escape(s["review"])}</p><a href="05_视频提示词/{s["id"]}_图生视频.md">视频提示词</a></div></article>')
acards=''.join(f'<article><img loading="lazy" src="{html.escape(a.get("path",""))}"><div><b>{a["id"]}</b><span>{a["status"]}</span><p>{html.escape(a.get("review",""))}</p></div></article>' for a in assets if a.get('path'))
passed=sum(s['image_status']=='通过' for s in shots);exists=sum(bool(s['image_path']) for s in shots)
page=f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>墨间双锋 · 制作浏览</title><style>body{{margin:0;background:#efeee8;color:#242622;font:15px/1.7 -apple-system,BlinkMacSystemFont,sans-serif}}header,main{{max-width:1440px;margin:auto;padding:40px}}h1{{font-family:serif;font-weight:400;font-size:48px;margin:0}}small,.note{{color:#72766d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px}}article{{background:white;border:1px solid #dadbd3}}article img{{width:100%;aspect-ratio:16/9;object-fit:contain;background:white}}article div{{padding:16px}}span{{display:block;color:#6b715f}}p{{margin:8px 0}}a{{color:#56634b}}.missing{{height:180px;background:#ddd}}video{{width:100%;max-height:650px;background:white}}</style><header><small>PRODUCTION ARCHIVE · 300 SECONDS / 56 SHOTS</small><h1>墨间双锋</h1><p>前期素材与分镜浏览。首帧实际存在 {exists}/56；审核通过 {passed}/56。角色动作视频尚未生成。</p><p><a href="PROGRESS.md">进度</a> · <a href="00_制作规范/56镜完整分镜.md">完整分镜</a> · <a href="资产索引.csv">素材索引</a> · <a href="08_审核记录/审核报告.md">审核报告</a></p></header><main><h2>静态分镜动态预演</h2><p>如文件存在，以下是静帧推拉与临时节奏预演，不是角色动画。</p><video controls preload="metadata" src="07_剪辑与预演/墨间双锋_300秒静态分镜动态预演.mp4"></video><h2>资产</h2><div class="grid">{acards}</div><h2>56镜首帧</h2><div class="grid">{''.join(cards)}</div></main></html>'''
(P/'预览入口.html').write_text(page,encoding='utf-8')
reviews=json.loads((P/'08_审核记录/reviews.json').read_text()) if (P/'08_审核记录/reviews.json').exists() else []
report='# 审核记录\n\n人工视觉审核为实际查看工具输出的图片；尺寸及路径校验另行执行，不替代视觉判断。\n\n'
for r in reviews:report+=f"- {r['id']} v{r['version']}：{r['status']}；实际查看={r['actual_visual_review']}；{r['note']}\n"
(P/'08_审核记录/审核报告.md').write_text(report,encoding='utf-8')
print('Updated',len(shots),'prompts and timeline; images',exists,'passed',passed)
