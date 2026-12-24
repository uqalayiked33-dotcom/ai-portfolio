import subprocess
import os

chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# 1. Option A: Pure map
cmd_a_map = f'"{chrome}" --headless --disable-gpu --screenshot=shot_option_a_map.png --window-size=1440,900 file://{os.path.abspath("史纲沙盘_方案A_战役双视窗.html")}'
subprocess.run(cmd_a_map, shell=True)

# 2. Option A: Click node (e.g. Zunyi 1935, Red Army Mao)
with open('史纲沙盘_方案A_战役双视窗.html', 'r', encoding='utf-8') as f:
    text_a = f.read()

text_a_click = text_a.replace("selectNode('humen_1840');", "selectNode('zunyi_1935');")
with open('temp_a_click.html', 'w', encoding='utf-8') as f:
    f.write(text_a_click)

cmd_a_card = f'"{chrome}" --headless --disable-gpu --screenshot=shot_option_a_card.png --window-size=1440,900 file://{os.path.abspath("temp_a_click.html")}'
subprocess.run(cmd_a_card, shell=True)
if os.path.exists('temp_a_click.html'):
    os.remove('temp_a_click.html')

# 3. Option C: Pure map
cmd_c_map = f'"{chrome}" --headless --disable-gpu --screenshot=shot_option_c_map.png --window-size=1440,900 file://{os.path.abspath("史纲沙盘_方案C_全屏沉浸剧场.html")}'
subprocess.run(cmd_c_map, shell=True)

# 4. Option C: In theater mode (e.g. Zunyi 1935)
with open('史纲沙盘_方案C_全屏沉浸剧场.html', 'r', encoding='utf-8') as f:
    text_c = f.read()

text_c_theater = text_c.replace("showToast('欢迎进入方案C：全屏沉浸历史剧场沙盘！');", "enterTheaterForNode('zunyi_1935');")
with open('temp_c_theater.html', 'w', encoding='utf-8') as f:
    f.write(text_c_theater)

cmd_c_theater = f'"{chrome}" --headless --disable-gpu --screenshot=shot_option_c_theater.png --window-size=1440,900 file://{os.path.abspath("temp_c_theater.html")}'
subprocess.run(cmd_c_theater, shell=True)
if os.path.exists('temp_c_theater.html'):
    os.remove('temp_c_theater.html')

print("All screenshots for Option A and Option C captured successfully!")
