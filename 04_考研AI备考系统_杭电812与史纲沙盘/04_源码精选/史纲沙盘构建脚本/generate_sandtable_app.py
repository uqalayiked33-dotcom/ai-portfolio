# coding: utf-8
import os
import json
import base64
import re

print("Starting generation of perfect single-file Sandtable application...")

# 1. Base64 encode images
def get_b64(path):
    with open(path, 'rb') as f:
        return 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode('utf-8')

print("Encoding 3D Sandtable base image...")
b64_sandtable = get_b64('modern_chinese_history_3d_sandtable.jpg')

print("Encoding 3D Diorama closeup images...")
diorama_file_map = {
    'humen': 'diorama_humen.jpg',
    'nanjing_early': 'diorama_humen.jpg',
    'wuchang_1911': 'diorama_wuchang.jpg',
    'guangzhou_coop': 'diorama_wuchang.jpg',
    'beijing_1921': 'diorama_redboat.jpg',
    'hankou_wenjiashi': 'diorama_wuchang.jpg',
    'jinggangshan': 'diorama_jinggangshan.jpg',
    'zunyi_1935': 'diorama_zunyi.jpg',
    'yanan_1937': 'diorama_yanan.jpg',
    'xibaipo_1949': 'diorama_xibaipo.jpg',
    'beijing_1949_1956': 'diorama_beijing.jpg',
    'beijing_1978': 'diorama_beijing.jpg',
    'shenzhen_1992': 'diorama_shenzhen.jpg',
    'beijing_new_era': 'diorama_beijing.jpg'
}

cached_images = {}
for fname in set(diorama_file_map.values()):
    cached_images[fname] = get_b64(fname)

diorama_data_json = {}
for cid, fname in diorama_file_map.items():
    diorama_data_json[cid] = cached_images[fname]

# 2. Checkpoints Data with calibrated 3D coordinates
from builder_parts.part3_checkpoints import CHECKPOINTS_DATA
from builder_parts.part4_drawer_data import DRAWER_DATA_DICT

coords_map = {
    "humen": (795, 635),
    "nanjing_early": (960, 440),
    "wuchang_1911": (825, 442),
    "guangzhou_coop": (795, 645),
    "beijing_1921": (1045, 445),
    "hankou_wenjiashi": (825, 455),
    "jinggangshan": (815, 535),
    "zunyi_1935": (692, 472),
    "yanan_1937": (706, 315),
    "xibaipo_1949": (885, 345),
    "beijing_1949_1956": (990, 270),
    "beijing_1978": (990, 270),
    "shenzhen_1992": (975, 575),
    "beijing_new_era": (990, 270)
}

# Tag labels matching Reference Image
tag_labels = {
    "humen": "虎门销烟",
    "nanjing_early": "天京悲歌",
    "wuchang_1911": "辛亥革命",
    "guangzhou_coop": "国共合作",
    "beijing_1921": "中共一大",
    "hankou_wenjiashi": "八七惊雷",
    "jinggangshan": "井冈星火",
    "zunyi_1935": "遵义会议",
    "yanan_1937": "延安宝塔",
    "xibaipo_1949": "进京赶考",
    "beijing_1949_1956": "新中国成立",
    "beijing_1978": "伟大转折",
    "shenzhen_1992": "特区春潮",
    "beijing_new_era": "史纲总揽"
}

for cp in CHECKPOINTS_DATA:
    cid = cp["id"]
    if cid in coords_map:
        cp["x"], cp["y"] = coords_map[cid]
    cp["tag"] = tag_labels.get(cid, cp["name"])

checkpoints_json_str = json.dumps(CHECKPOINTS_DATA, ensure_ascii=False)
drawer_data_json_str = json.dumps(DRAWER_DATA_DICT, ensure_ascii=False)
diorama_json_str = json.dumps(diorama_data_json, ensure_ascii=False)

print("Data structures prepared. Composing HTML...")
