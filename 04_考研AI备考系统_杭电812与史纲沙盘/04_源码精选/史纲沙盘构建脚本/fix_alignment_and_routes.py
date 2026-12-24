import re

html_path = "考研史纲全景交互沙盘.html"
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

# 1. Update CHECKPOINTS coordinates to exact 1376x768 3D building centers
coords_map = {
    "humen": (795, 635),
    "nanjing_early": (960, 440),
    "wuchang_1911": (825, 442),
    "guangzhou_coop": (795, 645),
    "beijing_1921": (1045, 445),
    "hankou_wenjiashi": (825, 455),
    "jinggangshan": (815, 535),
    "zunyi_1935": (692, 472),
    "yanan_1937": (706, 315),
    "xibaipo_1949": (885, 345),
    "beijing_1949_1956": (990, 270),
    "beijing_1978": (990, 270),
    "shenzhen_1992": (975, 575),
    "beijing_new_era": (990, 270)
}

for cp_id, (nx, ny) in coords_map.items():
    # replace "id": "cp_id", ..., "x": old_x, "y": old_y
    pattern = rf'("id":\s*"{cp_id}",[\s\S]*?"x":\s*)\d+,(\s*"y":\s*)\d+'
    replacement = rf'\g<1>{nx},\g<2>{ny}'
    html = re.sub(pattern, replacement, html)

# 2. Update SVG viewBox from "0 0 1020 720" to "0 0 1376 768" to match 3D image 1:1
html = html.replace('viewBox="0 0 1020 720"', 'viewBox="0 0 1376 768"')
html = html.replace('width="1020" height="720"', 'width="1376" height="768"')

# 3. In 3D mode, completely hide the vector duplicate rivers and flat landmass outline
hide_duplicates_css = """
    /* When in 3D Realistic View, hide duplicate flat vector rivers and land outline */
    body.realistic-3d-active #landmass-base,
    body.realistic-3d-active #terrain-relief-group,
    body.realistic-3d-active #river-yellow-flow,
    body.realistic-3d-active #river-yangtze-flow {
      display: none !important;
    }
"""

if '/* Map Terrain Palette */' in html:
    html = html.replace('/* Map Terrain Palette */', hide_duplicates_css + '\n    /* Map Terrain Palette */')

# Make body have realistic-3d-active class by default
html = html.replace('<body class="theme-military">', '<body class="theme-military realistic-3d-active">')

# Update toggle3DRealisticView function to toggle realistic-3d-active on body
old_toggle_func = """function toggle3DRealisticView() {"""
new_toggle_func = """function toggle3DRealisticView() {
      document.body.classList.toggle('realistic-3d-active');"""
html = html.replace(old_toggle_func, new_toggle_func)

# 4. Update route rendering logic to use smooth curved bezier paths that hug the 3D terrain
smooth_route_js = """
      // Build curved smooth lines hugging 3D topography
      function buildSmoothPath(points) {
        if (!points || points.length < 2) return '';
        let d = `M ${points[0].x},${points[0].y}`;
        for (let i = 0; i < points.length - 1; i++) {
          const p0 = points[i];
          const p1 = points[i + 1];
          // Curve slightly along mountain passes and river valleys
          const midX = (p0.x + p1.x) / 2 - (p1.y - p0.y) * 0.12;
          const midY = (p0.y + p1.y) / 2 + (p1.x - p0.x) * 0.12;
          d += ` Q ${midX},${midY} ${p1.x},${p1.y}`;
        }
        return d;
      }
"""

if 'const line1 = document.getElementById(\'route-line-act1\');' in html:
    # replace the straight polyline logic with smooth curved path logic
    html = html.replace('if (line1) line1.setAttribute(\'d\', act1Points.length > 1 ? `M ${act1Points.join(\' L \')}` : \'\');',
                        'if (line1) line1.setAttribute(\'d\', buildSmoothPath(act1ObjPoints));')
    html = html.replace('if (line2) line2.setAttribute(\'d\', act2Points.length > 1 ? `M ${act2Points.join(\' L \')}` : \'\');',
                        'if (line2) line2.setAttribute(\'d\', buildSmoothPath(act2ObjPoints));')
    html = html.replace('if (line3) line3.setAttribute(\'d\', act3Points.length > 1 ? `M ${act3Points.join(\' L \')}` : \'\');',
                        'if (line3) line3.setAttribute(\'d\', buildSmoothPath(act3ObjPoints));')

# Replace points collection
html = html.replace('const act1Points = [];', 'const act1Points = []; const act1ObjPoints = [];')
html = html.replace('const act2Points = [];', 'const act2Points = []; const act2ObjPoints = [];')
html = html.replace('const act3Points = [];', 'const act3Points = []; const act3ObjPoints = [];')

html = html.replace('if (cp.act === 1) act1Points.push(`${cp.x},${cp.y}`);', 'if (cp.act === 1) { act1Points.push(`${cp.x},${cp.y}`); act1ObjPoints.push({x: cp.x, y: cp.y}); }')
html = html.replace('if (cp.act === 2) act2Points.push(`${cp.x},${cp.y}`);', 'if (cp.act === 2) { act2Points.push(`${cp.x},${cp.y}`); act2ObjPoints.push({x: cp.x, y: cp.y}); }')
html = html.replace('if (cp.act === 3) act3Points.push(`${cp.x},${cp.y}`);', 'if (cp.act === 3) { act3Points.push(`${cp.x},${cp.y}`); act3ObjPoints.push({x: cp.x, y: cp.y}); }')

# Insert buildSmoothPath
if 'function buildSmoothPath' not in html:
    html = html.replace('function renderSandtableMap() {', 'function renderSandtableMap() {\n' + smooth_route_js)

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)

print("Alignment and route smoothing script finished successfully!")
