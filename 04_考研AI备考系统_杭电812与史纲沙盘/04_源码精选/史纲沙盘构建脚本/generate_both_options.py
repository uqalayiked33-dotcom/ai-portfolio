import json

print("Loading resources for Option A and Option C...")

with open('extracted_map_bg_b64.txt', 'r', encoding='utf-8') as f:
    map_bg_b64 = f.read().strip()

with open('extracted_diorama_scenes.json', 'r', encoding='utf-8') as f:
    scenes_diorama_dict = json.load(f)

with open('hero_b64.json', 'r', encoding='utf-8') as f:
    hero_diorama_dict = json.load(f)

with open('full_25_nodes.json', 'r', encoding='utf-8') as f:
    nodes_data = json.load(f)

with open('extracted_drawer_data.json', 'r', encoding='utf-8') as f:
    drawer_data = json.load(f)

# Coordinates for smooth spread across China map
coords_map = {
    "humen_1840": (865, 665),
    "tianjing_1851": (755, 635),
    "yangwu_wuxu_1898": (1020, 310),
    "xinhai_1911": (910, 490),
    "mayfourth_1919": (960, 270),
    "gmd_first_1924": (840, 620),
    "cpc_first_1921": (1095, 480),
    "nanchang_1927": (965, 530),
    "baci_1927": (895, 510),
    "jinggangshan_1928": (940, 565),
    "gutian_1929": (1000, 580),
    "zunyi_1935": (765, 535),
    "wayaobao_1935": (805, 360),
    "luochuan_1937": (820, 390),
    "chijiuzhan_1938": (790, 345),
    "zhengfeng_qida_1945": (835, 340),
    "chongqing_1945": (770, 485),
    "tudi_dabieshan_1947": (920, 445),
    "xibaipo_1949": (935, 325),
    "kaiguo_1949": (1010, 260),
    "yihuasangai_1956": (1075, 240),
    "sanzhong_1978": (975, 310),
    "shierd_shisand_1982": (945, 290),
    "nanfang_1992": (910, 650),
    "xindai_2026": (650, 380)
}

for n in nodes_data:
    if n['id'] in coords_map:
        n['x'], n['y'] = coords_map[n['id']]

print("Resources loaded successfully!")
