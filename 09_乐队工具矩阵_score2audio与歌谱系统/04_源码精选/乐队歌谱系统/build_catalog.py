import os
import json
import socket

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INSTRUMENTS_META = {
    '小号': {'group': '铜管组', 'icon': '🎺', 'order': 1},
    '长号': {'group': '铜管组', 'icon': '🎷', 'order': 2},
    '大号': {'group': '铜管组', 'icon': '📯', 'order': 3},
    '上低音': {'group': '铜管组', 'icon': '📯', 'order': 4},
    '次中音': {'group': '铜管组', 'icon': '📯', 'order': 5},
    '短号': {'group': '铜管组', 'icon': '🎺', 'order': 6},
    '高萨': {'group': '木管组', 'icon': '🎷', 'order': 7},
    '中萨': {'group': '木管组', 'icon': '🎷', 'order': 8},
    '次萨': {'group': '木管组', 'icon': '🎷', 'order': 9},
    '黑管': {'group': '木管组', 'icon': '🥖', 'order': 10},
    '长笛': {'group': '木管组', 'icon': '🥢', 'order': 11},
    '小鼓': {'group': '打击乐组', 'icon': '🥁', 'order': 12},
    '大鼓': {'group': '打击乐组', 'icon': '🥁', 'order': 13},
    '大镲': {'group': '打击乐组', 'icon': '🔔', 'order': 14}
}

PINYIN_MAP = {
    '哈利路亚': 'hlly',
    '耶稣得胜': 'ysds',
    '宝血洗净': 'bxxj',
    '尽忠': 'jz',
    '尽忠尽忠': 'jzjz',
    '我们不必长等待': 'wmbbzdd',
    '救主领我免迷途': 'jzlwmmt',
    '青春': 'qc',
    '青春青春': 'qcqc',
    '家乡': 'jx',
    '亲爱的朋友': 'qadpy',
    '神爱世人': 'sasr',
    '你们要赞美耶和华': 'nmyzmyhh',
    '家乡啊家乡': 'jxajx',
    '我不为自己活': 'wbwzjh',
    '弟兄和睦同居': 'dxhmtj',
    '我今愿跟随救主': 'wjygsjz',
    '慈父真神': 'cfzs',
    '失迷的羊': 'smdy',
    '这些人是谁、安渡约但波': 'zxrssadydb',
    '有一血泉': 'yyxq',
    '无论何人': 'wlhr',
    '荒漠甘泉': 'hmgq',
    '弟兄姐妹们活在神家里': 'dxjmmhzsjl',
    '快营救灭亡人': 'kyjmwr',
    '亲爱主、宝贝主！': 'qazbbz',
    '慢调子': 'mdz',
    '自伯大尼': 'zbdn',
    '末日迫近了': 'mrpjl',
    '愿神同在': 'ystz',
    '有一地比正午更光明': 'yydbzwggm',
    '复兴你工作主': 'fxngzz',
    '怎能忘记弟兄姐妹': 'znwjdxjm',
    '耶稣今留步': 'ysjlb',
    '有权能！': 'yqn',
    '请你该注意': 'qngzy',
    '被杀羔羊': 'bsgy',
    '神的帐幕啊！': 'sdzma',
    '智慧知识比珍珠更美': 'zhzsbzzgm',
    '我是一只': 'wsyz',
    '路只有两条路': 'lzyltl',
    '我们照你恩惠话语': 'wmznehhy',
    '父神那里天上耶路撒冷城': 'fsnltnylslc'
}

def scan_all():
    inst_dir = os.path.join(BASE_DIR, '大诗歌', '乐器分布')
    instruments = []
    if os.path.exists(inst_dir):
        instruments = sorted([d for d in os.listdir(inst_dir) if not d.startswith('.') and os.path.isdir(os.path.join(inst_dir, d))])

    da_songs_keys = ['哈利路亚', '宝血洗净', '尽忠', '我们不必长等待', '救主领我免迷途', '青春', '家乡']
    da_songs_list = []

    for idx, song in enumerate(da_songs_keys, 1):
        aliases = []
        if song == '哈利路亚': aliases = ['耶稣得胜']
        elif song == '青春': aliases = ['青春青春']
        elif song == '尽忠': aliases = ['尽忠尽忠']
        elif song == '家乡': aliases = ['家乡啊家乡']

        full_scores = []
        # 1. 查找歌曲子目录中的总谱
        s_path = os.path.join(BASE_DIR, '大诗歌', song)
        if os.path.exists(s_path):
            for root, dirs, files in os.walk(s_path):
                for f in files:
                    if f.endswith('.pdf'):
                        rel_p = os.path.relpath(os.path.join(root, f), BASE_DIR)
                        badge = 'A3横向单页' if 'A3' in f else ('A4双面左右拼接' if 'A4' in f else '总谱')
                        full_scores.append({
                            'title': f.replace('.pdf', ''),
                            'path': '/' + rel_p,
                            'badge': badge,
                            'format': 'A3' if 'A3' in f else 'A4'
                        })
        
        # 2. 查找 图像 目录中的高保真PDF
        img_dir = os.path.join(BASE_DIR, '图像')
        if os.path.exists(img_dir):
            for f in sorted(os.listdir(img_dir)):
                if f.endswith('.pdf') and (song in f or any(a in f for a in aliases)):
                    rel_p = os.path.relpath(os.path.join(img_dir, f), BASE_DIR)
                    badge = 'A3高清单页' if 'A3' in f else ('A4高清拼接' if 'A4' in f else '高保真版')
                    full_scores.append({
                        'title': f.replace('.pdf', ''),
                        'path': '/' + rel_p,
                        'badge': badge,
                        'format': 'A3' if 'A3' in f else 'A4'
                    })

        # 3. 查找 乐器分布 下各分谱
        parts = {}
        for inst in instruments:
            ip = os.path.join(inst_dir, inst, song)
            if os.path.exists(ip):
                for f in sorted(os.listdir(ip)):
                    if f.endswith('.pdf'):
                        rel_p = os.path.relpath(os.path.join(ip, f), BASE_DIR)
                        parts[inst] = {
                            'title': f.replace('.pdf', ''),
                            'path': '/' + rel_p,
                            'instrument': inst
                        }

        # 4. 音频关联检查
        audio_list = []
        if song == '青春':
            audio_p = '大诗歌/音乐制作/青春/全曲制作/青春青春_全曲合奏_试听.m4a'
            if os.path.exists(os.path.join(BASE_DIR, audio_p)):
                audio_list.append({
                    'title': '青春全曲合奏试听 (带管乐+打击乐)',
                    'path': '/' + audio_p
                })

        da_songs_list.append({
            'id': f'da_{idx}',
            'order': idx,
            'title': song,
            'category': '大诗歌',
            'pinyin': PINYIN_MAP.get(song, ''),
            'aliases': aliases,
            'full_scores': full_scores,
            'parts': parts,
            'part_count': len(parts),
            'audio': audio_list
        })

    # 扫描小诗歌
    xiao_songs_list = []
    xiao_json_path = os.path.join(BASE_DIR, '小诗歌', '融合版', '融合版目录.json')
    if os.path.exists(xiao_json_path):
        with open(xiao_json_path, 'r', encoding='utf-8') as f:
            xiao_catalog = json.load(f)

        audio_dir = os.path.join(BASE_DIR, '音频')
        audio_files_all = os.listdir(audio_dir) if os.path.exists(audio_dir) else []

        for item in xiao_catalog:
            num = item.get('order')
            title = item.get('title')
            pdf_path = item.get('pdf')
            if os.path.isabs(pdf_path):
                rel_pdf = os.path.relpath(pdf_path, BASE_DIR)
            else:
                rel_pdf = pdf_path

            # 匹配音频
            matched_audio = []
            for af in audio_files_all:
                if af.endswith('.mp3') and title in af:
                    matched_audio.append({
                        'title': af.replace('.mp3', ''),
                        'path': '/音频/' + af
                    })

            xiao_songs_list.append({
                'id': f'xiao_{num}',
                'order': num,
                'title': title,
                'category': '小诗歌',
                'label': item.get('label', ''),
                'pinyin': PINYIN_MAP.get(title, ''),
                'aliases': [],
                'full_scores': [{
                    'title': f'{title}（{item.get("label", "融合版")}）',
                    'path': '/' + rel_pdf,
                    'badge': item.get('label', '单曲PDF')
                }],
                'parts': {},
                'part_count': 0,
                'audio': matched_audio
            })

    # 统计乐器列表
    instruments_data = []
    for inst, meta in sorted(INSTRUMENTS_META.items(), key=lambda x: x[1]['order']):
        songs_for_inst = []
        for s in da_songs_list:
            if inst in s['parts']:
                songs_for_inst.append({
                    'song_id': s['id'],
                    'song_title': s['title'],
                    'category': s['category'],
                    'score_title': s['parts'][inst]['title'],
                    'path': s['parts'][inst]['path']
                })
        instruments_data.append({
            'name': inst,
            'group': meta['group'],
            'icon': meta['icon'],
            'song_count': len(songs_for_inst),
            'songs': songs_for_inst
        })

    catalog = {
        'total_songs': len(da_songs_list) + len(xiao_songs_list),
        'da_count': len(da_songs_list),
        'xiao_count': len(xiao_songs_list),
        'instruments': instruments_data,
        'da_songs': da_songs_list,
        'xiao_songs': xiao_songs_list,
        'full_books': [
            {
                'title': '大诗歌简谱总谱全集 (横版双面打印版)',
                'path': '/大诗歌/2_横版简谱总谱双面打印版.pdf',
                'category': '大诗歌'
            },
            {
                'title': '小诗歌融合版完整谱集 (34首全集成)',
                'path': '/小诗歌/融合版/小诗歌融合版_完整谱集.pdf',
                'category': '小诗歌'
            }
        ]
    }

    out_file = os.path.join(os.path.dirname(__file__), 'catalog.json')
    with open(out_file, 'w', encoding='utf-8') as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
    print(f"Catalog generated successfully: {out_file}")
    return catalog

if __name__ == '__main__':
    scan_all()
