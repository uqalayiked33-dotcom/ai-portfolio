---
name: pptx-production-craft
description: PPTX 工程化制作、既有模板/旧稿底层修改（OOXML 解包重构）、商业咨询逻辑骨架、CJK 中文排版防溢出门禁与参考图分层复刻工作流。整合自 anthropics/skills (pptx)、hugohe3/ppt-master 与 likaku/Mck-ppt-design-skill 的核心工程规范与脚本。当需要修改已有复杂母版 PPTX、从零用代码生成商业汇报/咨询级 PPTX、将参考图还原为可编辑原生分层 PPTX，或在生成后做 OOXML 结构校验时触发；视觉美学与风格排版搭配 kenneth-editorial-design，交付前原生化清洗与时间线锚定搭配 pptx-native-polish。
---

# pptx-production-craft

面向真实交付的 PPTX 工程化制作与改稿工作流，覆盖四条核心能力：
1. **已有 PPTX / `.potx` 安全改稿（OOXML 手术）**：解包、复制页、删孤立资源、精准 XML 改写与 Schema 校验。
2. **商业咨询逻辑骨架与结构化门禁**：金字塔结构、Action Title、数据出处与机读化 QA（严禁口头宣布通过）。
3. **CJK 中文渲染与防溢出硬约束**：东亚字体 `a:ea` 显式写入、中文 `1.4×` 行高估算、图表系列与字符上限。
4. **参考图逆向分层复刻（Image-to-PPTX）**：去字底图 + 原生可编辑文本 + 矢量/图表 + 对齐图层，严禁整页截图敷衍。

## 与本地现有技能的分工

- **视觉与风格设计** → `kenneth-editorial-design`（12 栏非对称网格、格式塔无框留白、东方极简/极简科技/瑞士国际风格）
- **工程建造、改旧稿与防翻车门禁** → **本技能 (`pptx-production-craft`)**
- **交付前去 AI/代码痕迹与时间线锚定** → `pptx-native-polish`（审计、属性清洗、元数据规范化、`cNvPr` 中文化）

## 内置脚本速查（`scripts/`）

| 脚本 | 用途 |
|---|---|
| `scripts/slide_text.py <deck.pptx>` | 导出全卷文本、表格、图表数据、图片 Alt-Text 与演讲者备注（支持 `.potx`） |
| `scripts/thumbnail.py <deck.pptx> [prefix]` | 生成带页码编号的缩略图拼图网格，用于快速挑版式（务必传 `prefix` 防覆盖） |
| `scripts/add_slide.py <unpacked/> <slide2.xml> [--after slideN.xml]` | 安全复制幻灯片或版式并自动登记包关系（直接传 `.pptx` 时加 `-o out.pptx`） |
| `scripts/clean.py <unpacked/>` | 编辑 `<p:sldIdLst>` 删页后，自动清理未引用的孤立 slide、媒体和 `.rels` |
| `scripts/office/validate.py <deck.pptx> [--original src.pptx]` | 校验 OOXML Schema、包关系、Content-Types 与图表结构；基于模板改稿务必加 `--original` |

## 任务路由

| 场景 | 执行路径与必读参考 |
|---|---|
| **修改现有 PPTX / 套用 `.potx` 母版** | 先跑 `slide_text.py` 与 `thumbnail.py` 选版式 → 解包按顺序改结构再改内容 → 跑 `clean.py` 与 `validate.py --original`。<br>必读：[ooxml_surgery_and_pptxgenjs.md](references/ooxml_surgery_and_pptxgenjs.md) |
| **商业汇报 / 咨询风战略或数据 PPT** | 按「需求定义 → 大纲（Action Title）→ 内容填数（查字数/图表上限）→ 渲染 → 机读校验」五步走。<br>必读：[cjk_overflow_and_chart_guardrails.md](references/cjk_overflow_and_chart_guardrails.md) |
| **用 `pptxgenjs` / `python-pptx` 从零生成** | 先读避坑清单（颜色禁带 `#`、共享 options 浅拷贝坑、CJK `a:ea` 字体、图表轴声明），生成后必跑 `validate.py`。<br>必读：[ooxml_surgery_and_pptxgenjs.md](references/ooxml_surgery_and_pptxgenjs.md) & [cjk_overflow_and_chart_guardrails.md](references/cjk_overflow_and_chart_guardrails.md) |
| **参考图 / 渲染图还原为可编辑 PPTX** | 逐页拆解 `去字底图 + 独立主体图层 + 精确标志/图表 + 原生文本`，严禁把原图当背景再叠隐形字。<br>必读：[image_to_pptx_reconstruction.md](references/image_to_pptx_reconstruction.md) |

## 三条不可规避的工程铁律

1. **先结构调整，后内容编辑**：新增、复制、重排、删除页面（`<p:sldIdLst>`）并运行 `clean.py` 之后，再修改各页 `slideN.xml` 的文本和图片。
2. **禁止口头宣布 QA 通过**：必须实际运行 `validate.py`、`slide_text.py` 或视觉渲染（`qlmanage` / `soffice`）并检查真实输出后，才能交付。
3. **跨环境字体与中文对齐**：正文同时写入 `a:latin` 与 `a:ea` 东亚字体；避免使用 `Aptos` 等老版本缺失字体；对齐线条或图形与文本框边缘时，务必把文本框内边距清零（`margin: 0`）。
