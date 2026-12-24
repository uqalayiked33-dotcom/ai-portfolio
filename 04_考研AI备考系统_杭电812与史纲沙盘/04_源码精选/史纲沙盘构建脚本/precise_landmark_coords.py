from PIL import Image
import numpy as np

img = Image.open('modern_chinese_history_3d_sandtable.jpg')
arr = np.array(img)

# Let's inspect the exact pixel features
# 1. Yanan Pagoda: tall octagonal tower with concentric rings around it
# 2. Beijing Tiananmen: golden roof with red walls around (980, 260)
# 3. Zunyi: two-story building with red flag around (690, 460)
# 4. Humen Battleship: dark ship in dark blue water around (820, 680)
# 5. Shenzhen Modern towers: tall glass towers around (960, 560)

print("Image shape:", arr.shape)
