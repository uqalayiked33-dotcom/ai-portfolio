from PIL import Image

img = Image.open('modern_chinese_history_3d_sandtable.jpg')
w, h = img.size

# Let's crop several bounding boxes and save them as test crops to accurately locate the buildings
# Beijing Tiananmen is in upper right
img.crop((850, 150, 1150, 350)).save('crop_beijing.jpg')
# Yanan Pagoda is upper center
img.crop((600, 180, 850, 400)).save('crop_yanan.jpg')
# Zunyi building is center
img.crop((550, 380, 750, 560)).save('crop_zunyi.jpg')
# Wuhan/Hubei is center-right
img.crop((700, 350, 920, 520)).save('crop_wuhan.jpg')
# South / Humen / Battleship is bottom center-right
img.crop((650, 550, 950, 750)).save('crop_south.jpg')
# Shenzhen is near bottom right coast
img.crop((850, 480, 1050, 680)).save('crop_shenzhen.jpg')

print("Cropped regions successfully.")
