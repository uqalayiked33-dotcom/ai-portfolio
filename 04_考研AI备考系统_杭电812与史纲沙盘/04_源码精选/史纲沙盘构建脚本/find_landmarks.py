from PIL import Image

img = Image.open('modern_chinese_history_3d_sandtable.jpg')
w, h = img.size

# We can crop regions around expected areas and examine them
# Let's inspect coordinates on 1376 x 768 grid:
# Beijing/Tiananmen: top-right around x: 900-1100, y: 150-300
# Yanan Pagoda: upper-center around x: 650-800, y: 180-320
# Zunyi building: center around x: 600-750, y: 400-530
# Humen / Guangzhou / Battleship: bottom-center around x: 750-900, y: 550-700
# Shenzhen: bottom-right coast around x: 880-1000, y: 550-680
# Wuhan: center-right around x: 750-900, y: 380-480
# Nanjing / Shanghai: right around x: 950-1100, y: 360-480

print(f"Image loaded: {w}x{h}")
