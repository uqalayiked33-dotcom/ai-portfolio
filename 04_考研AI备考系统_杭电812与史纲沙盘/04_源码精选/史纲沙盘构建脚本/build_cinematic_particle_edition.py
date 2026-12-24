import json
import os

print("=== Starting Assembly of Cinematic Golden Particle Immersive System ===")

ROOT = '~/Desktop/考研计划/政治'
RAW_DIR = os.path.join(ROOT, '沙盘开发工程与素材归档', '原始素材与数据')

with open(os.path.join(RAW_DIR, 'extracted_map_bg_b64.txt'), 'r', encoding='utf-8') as f:
    map_bg_b64 = f.read().strip()

with open(os.path.join(RAW_DIR, 'extracted_diorama_scenes.json'), 'r', encoding='utf-8') as f:
    scenes_diorama_dict = json.load(f)

with open(os.path.join(RAW_DIR, 'hero_b64.json'), 'r', encoding='utf-8') as f:
    hero_diorama_dict = json.load(f)

with open(os.path.join(RAW_DIR, 'nodes_v4_rich.json'), 'r', encoding='utf-8') as f:
    nodes_data = json.load(f)

with open(os.path.join(RAW_DIR, 'extracted_drawer_data.json'), 'r', encoding='utf-8') as f:
    drawer_data = json.load(f)

# Acoustic persona presets mapped to hero keys
acoustic_personas = {
    "linzexu_1840": {"pitch": 0.82, "rate": 0.88, "style": "深沉忠毅·钦差督抚声线"},
    "sun_1911": {"pitch": 0.98, "rate": 0.96, "style": "意气风发·辛亥革命领袖声线"},
    "sun_1924": {"pitch": 0.84, "rate": 0.88, "style": "银发沧桑·晚年刚毅博爱声线"},
    "mao_1921": {"pitch": 1.12, "rate": 0.98, "style": "风华正茂·青年学子铿锵声线"},
    "mao_1928_1935": {"pitch": 0.88, "rate": 0.90, "style": "沉稳深邃·红军转折破局声线"},
    "mao_1938_1945": {"pitch": 0.88, "rate": 0.90, "style": "气定神闲·延安窑洞持久战声线"},
    "mao_1949": {"pitch": 0.82, "rate": 0.85, "style": "庄严洪亮·开国大典宣告大国声线"},
    "deng_1978": {"pitch": 0.84, "rate": 0.95, "style": "实事求是·改革总设计师睿智声线"},
    "deng_1992": {"pitch": 0.76, "rate": 0.86, "style": "言简意赅·南方谈话果决长者声线"}
}

for n in nodes_data:
    for h in n.get('heroes', []):
        img_k = h.get('hero_img_key', '')
        if img_k in acoustic_personas:
            h['voice_config'] = acoustic_personas[img_k]
        else:
            h['voice_config'] = {"pitch": 0.88, "rate": 0.92, "style": "沉稳历史原声"}

print("Assets and acoustic mapping loaded successfully!")
