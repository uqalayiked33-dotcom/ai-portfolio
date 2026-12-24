with open('考研史纲全景交互沙盘.html', 'r', encoding='utf-8') as f:
    text = f.read()

s_start = text.find('<style>')
s_end = text.find('</style>')
css = text[s_start+7:s_end]

classes_to_check = [
    'btn-action',
    'stat-badge',
    'act-btn',
    'act-nav-bar',
    'top-header',
    'main-title',
    'sandtable-box',
    'dossier-card',
    'center-diorama-hud',
    'badge-stamp'
]

for c in classes_to_check:
    print(f".{c} in CSS:", f".{c}" in css)
