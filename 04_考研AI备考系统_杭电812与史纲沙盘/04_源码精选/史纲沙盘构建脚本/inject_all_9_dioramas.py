import os
import re
import base64
import json

diorama_mapping = {
    "humen": "diorama_humen.jpg",
    "nanjing_early": "diorama_humen.jpg",
    "wuchang_1911": "diorama_wuchang.jpg",
    "guangzhou_coop": "diorama_humen.jpg",
    "beijing_1921": "diorama_redboat.jpg",
    "hankou_wenjiashi": "diorama_wuchang.jpg",
    "jinggangshan": "diorama_jinggangshan.jpg",
    "zunyi_1935": "diorama_zunyi.jpg",
    "yanan_1937": "diorama_yanan.jpg",
    "xibaipo_1949": "diorama_xibaipo.jpg",
    "beijing_1949_1956": "diorama_beijing.jpg",
    "beijing_1978": "diorama_beijing.jpg",
    "shenzhen_1992": "diorama_shenzhen.jpg",
    "beijing_new_era": "diorama_beijing.jpg"
}

all_9_b64 = {}
for cp_id, fname in diorama_mapping.items():
    if os.path.exists(fname):
        with open(fname, 'rb') as f:
            all_9_b64[cp_id] = f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode('utf-8')}"
        print(f"Mapped {cp_id} -> {fname}")
    else:
        print(f"File missing: {fname}")

html_path = '考研史纲全景交互沙盘.html'
with open(html_path, 'r', encoding='utf-8') as f:
    text = f.read()

pattern = r'const DIORAMA_DATA = \{[\s\S]*?\};\s*let appState ='
replacement = f'const DIORAMA_DATA = {json.dumps(all_9_b64, ensure_ascii=False)};\n\n    let appState ='

text = re.sub(pattern, replacement, text, count=1)

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(text)

print(f"Successfully injected all 9 Dioramas! Final size: {os.path.getsize(html_path):,} bytes")
