from pathlib import Path
from PIL import Image,ImageOps
import json,sys,shutil,hashlib,datetime
P=Path(__file__).resolve().parents[1]
payload=json.loads(sys.argv[1]);rid=payload['id'];status=payload.get('status','已生成')
assets=json.loads((P/'资产索引.json').read_text());shots=json.loads((P/'00_制作规范/storyboard.json').read_text())
reviewfile=P/'08_审核记录/reviews.json';reviews=json.loads(reviewfile.read_text()) if reviewfile.exists() else []
if rid.startswith('S') and rid[1:].isdigit():
 item=next(s for s in shots if s['id']==rid);ver=payload.get('version',item['version']+1)
 rel=f"04_分镜首帧/A{item['act']:02}_{rid}_v{ver:02}.png"
else:
 item=next((s for s in assets if s['id']==rid),None)
 if item is None:item={'id':rid};assets.append(item)
 ver=payload.get('version',item.get('version',0)+1)
 folder='01_角色资产' if rid.startswith('CHAR') else '02_武器资产' if rid.startswith('WPN') else '03_场景资产' if rid.startswith('ENV') else '04_分镜首帧'
 rel=f'{folder}/{rid}_v{ver:02}.png'
src=payload.get('source');dest=P/rel
if src:
 shutil.copy2(src,dest)
 if rid.startswith('S') and rid[1:].isdigit():
  raw=dest.with_name(dest.stem+'_raw.png');shutil.copy2(dest,raw)
  im=Image.open(dest).convert('RGB');im=ImageOps.fit(im,(1920,1080),method=Image.Resampling.LANCZOS,centering=(.5,.5));im.save(dest)
 im=Image.open(dest);size=im.size
 sha=hashlib.sha256(dest.read_bytes()).hexdigest()
else:rel=item.get('path',item.get('image_path',''));size=None;sha=None
note=payload.get('review','待实际查看')
if rid.startswith('S') and rid[1:].isdigit():item.update(image_status=status,image_path=rel,version=ver,review=note)
else:item.update(status=status,path=rel,version=ver,review=note,references=payload.get('references',item.get('references',[])))
reviews.append(dict(id=rid,version=ver,status=status,actual_visual_review=payload.get('viewed',False),path=rel,source=src,size=size,sha256=sha,note=note,time=datetime.datetime.now().isoformat()))
for file,data in [('资产索引.json',assets),('00_制作规范/storyboard.json',shots),('08_审核记录/reviews.json',reviews)]:
 (P/file).write_text(json.dumps(data,ensure_ascii=False,indent=2))
counts={x:sum(s['image_status']==x for s in shots) for x in ['待制作','已生成','审核不通过','通过','受阻']}
(P/'PROGRESS.md').write_text('# 制作进度\n\n56镜 / 300秒分镜已保存。\n\n'+str(counts)+'\n\n资产状态：\n'+''.join(f"- {a['id']}：{a['status']}；{a.get('path','')}；{a.get('review','')}\n" for a in assets)+'\n视频尚未生成：缺少可用视频工具。白剑首次生成被服务拒绝，详见工具能力与审核记录。\n下一步：继续未制作首帧及受影响资产；每批实际查看，保存后推进。\n',encoding='utf-8')
print(rid,status,rel)
