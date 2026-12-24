import os
import json

# Check the diorama images we have
diorama_files = [
    "diorama_humen.jpg",
    "diorama_wuchang.jpg",
    "diorama_redboat.jpg",
    "diorama_jinggangshan.jpg",
    "diorama_zunyi.jpg",
    "diorama_yanan.jpg",
    "diorama_xibaipo.jpg",
    "diorama_beijing.jpg",
    "diorama_shenzhen.jpg"
]

for f in diorama_files:
    if os.path.exists(f):
        print(f"OK: {f} ({os.path.getsize(f):,} bytes)")
    else:
        print(f"MISSING: {f}")
