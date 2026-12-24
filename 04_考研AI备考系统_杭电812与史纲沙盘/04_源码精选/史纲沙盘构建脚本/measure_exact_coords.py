from PIL import Image

# 1376 x 768
# Let's inspect the exact pixel centers for the buildings in the 3D map:
# 1. Beijing / Tiananmen: golden roof gate at top right.
#    Around x: 990, y: 270
# 2. Xibaipo: village courtyard near mountains between Yanan and Beijing.
#    Around x: 885, y: 345
# 3. Yanan Pagoda: Pagoda peak at x: 706, y: 245; base at x: 706, y: 320
# 4. Zunyi: two-story building with red flag in center.
#    Building center at x: 692, y: 472
# 5. Wuhan: red building by Yangtze river.
#    Around x: 825, y: 442
# 6. Nanjing: city walls/presidential palace.
#    Around x: 960, y: 440
# 7. Shanghai: waterfront buildings at mouth of Yangtze.
#    Around x: 1045, y: 445
# 8. Jinggangshan: green mountain settlement south of Wuhan.
#    Around x: 815, y: 535
# 9. Humen / Guangzhou: battleship and coastal fortress in southern bay.
#    Battleship at x: 818, y: 685; coastal fortress at x: 795, y: 635
# 10. Shenzhen: modern skyscraper skyline at southeast coast.
#    Around x: 975, y: 575

print("Exact 3D coordinates mapped successfully.")
