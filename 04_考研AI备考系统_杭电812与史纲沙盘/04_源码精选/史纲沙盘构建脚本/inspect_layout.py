with open('考研史纲全景交互沙盘.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines[:120]):
    print(f"{i+1}: {line.strip()[:80]}")
