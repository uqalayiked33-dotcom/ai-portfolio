# OOXML 安全改稿与 `pptxgenjs` / `python-pptx` 避坑指南

> 提炼自 `anthropics/skills` (`skills/pptx`) 工程实践。

---

## 一、已有 PPTX / `.potx` 解包改稿标准流程

1. **先摸底，后动手**：
   ```bash
   python3 scripts/slide_text.py input.pptx
   python3 scripts/thumbnail.py input.pptx input_thumbs
   ```
   - 切勿直接猜测模板页码与占位结构；先看文本与缩略图网格，将内容章节映射到不同母版页型。
2. **解包与结构操作（先做结构，再改内容）**：
   ```bash
   python3 -c "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall('unpacked')" input.pptx
   python3 scripts/add_slide.py unpacked/ slide2.xml --after slide2.xml
   # 如需重排或删页：修改 unpacked/ppt/presentation.xml 中的 <p:sldIdLst>
   python3 scripts/clean.py unpacked/
   ```
   - **禁止手动直接复制 `slideN.xml`**：`add_slide.py` 会同步登记 `.rels` 与 `Content_Types`。注意复制出来的页面仍共享原图表/SmartArt 部件，修改图表前需确认是否独立。
   - **删除带动画的元素时**：同步删除该页的 `<p:timing>` 节点，否则 PowerPoint 打开会报错提示修复。
3. **改写 XML 的安全规范**：
   - **严禁用 `xml.etree.ElementTree.tostring()` 直接回写整张幻灯片 XML**：它会重写 `p14`/`a16`/`mc` 等命名空间前缀导致平滑切换（Morph）或扩展属性失效。优先用 `defusedxml.minidom` 或精准正则/字符串替换，再用 `ET.fromstring()` 只读校验。
   - 列表每一项保持独立 `<a:p>`，复制同级 `<a:pPr>` 保留间距；项目符号优先继承版式或用 `<a:buChar>`/`<a:buAutoNum>`，不要往文本里硬写 `•`（会出现双圆点）。
   - 含首尾空格的 `<a:t>` 必须加 `xml:space="preserve"`。
   - 替换模板人数/条目时（如模板 4 人，实际 3 人），连同第 4 项的整组图形/头像一起删除，不要只清空文字留空框。
4. **重打包与 Schema 校验**：
   ```bash
   (cd unpacked && rm -f ../output.pptx && zip -XrDy ../output.pptx .)
   python3 scripts/office/validate.py output.pptx --original input.pptx
   ```
   - 基于旧模板改稿时**必须传 `--original`**，用来屏蔽模板本身的历史 XSD 噪音，只抓出本次改动引入的新错误。
   - 若要将旧版 `.ppt` 转为 `.pptx`：`python3 scripts/office/soffice.py --headless --convert-to pptx file.ppt`。

---

## 二、`python-pptx` 三大局限

1. **不能安全复制幻灯片**：`python-pptx` 只有 `add_slide(layout)`，直接搬运形状会漏掉关系与主题引用；复制页请用 `scripts/add_slide.py`。
2. **`text_frame.text = "..."` 会毁掉格式**：它会把段落折叠成单个无样式 `run`；改字应逐个修改 `run.text`。
3. **无法直接插入模板常用 SVG/EMF**：`add_picture()` 遇到矢量图会报 `UnidentifiedImageError`，需先高分辨率栅格化或通过 OOXML 替换关系。

---

## 三、`pptxgenjs` 常见致毁暗坑（Footguns）

1. **画布尺寸**：默认 `LAYOUT_16x9` 是 `10" × 5.625"`，宽屏 `13.333" × 7.5"` 必须显式设 `pres.layout = "LAYOUT_WIDE"`（且在加页面前设置）。
2. **颜色禁止带 `#` 与 8 位透明通道**：必须写 `"FF0000"`，写 `"#FF0000"` 或 `"00000020"` 会直接损坏文件；半透明请用 `transparency: 0-100`（填充/图片）或 `opacity: 0.0-1.0`（阴影）。
3. **配置对象会就地变更**：`pptxgenjs` 首次使用会把 `shadow`/样式对象转成 EMU，**严禁两个图形共用同一个 options 对象**，每次必须构造新对象。
4. **阴影与间距**：阴影 `offset` 必须 `>= 0`（向上投阴影用 `angle: 270` + 正数 `offset`）；字距用 `charSpacing`（`letterSpacing` 会被静默忽略）。
5. **文本对齐与无障碍**：独立 `addText` 务必加 `isTextBox: true`；文本框默认带内边距，与线条/形状左对齐时加 `margin: 0`。
6. **图表防损坏**：
   - 堆叠柱状图 `dataLabelPosition` 只能用 `ctr`、`inEnd`、`inBase`，用 `outEnd` 会损坏文件。
   - 双轴组合图若用到 `secondaryValAxis`/`secondaryCatAxis`，`valAxes` 和 `catAxes` 必须各配两项，否则 PowerPoint 会直接丢弃整张图表。
   - **绝对不要重排 `<p:presentation>` 子节点顺序**（如移动 `<p:notesMasterIdLst>` 会导致文件无法打开）。
7. **XML 特殊字符**：`pres.company` 与 `defineSlideMaster()` 的 `title`/`masterName` 不会被自动转义，含 `&` 时必须手动写 `&amp;`。
