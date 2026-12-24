import re

with open('考研史纲全景交互沙盘.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Check diorama data
print("Checking html content...")
print("DIORAMA_DATA present:", "DIORAMA_DATA" in html)
print("diorama-preview-img present:", "diorama-preview-img" in html)

