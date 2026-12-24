#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
楚宴 · docx 转文本工具（零依赖，只用 Python 标准库）

用途：
  把 `改后正文/` 里的 .docx 定稿转成纯文本（.md），输出到 `草稿/`，
  供 AI 助手直接读取（AI 读不了压缩的 docx 二进制）。

用法（在楚宴项目根目录执行）：
  python3 工具/docx转文本.py

  只转某一份：
  python3 工具/docx转文本.py "改后正文/第一卷 第二章《沙丘》.docx"

  指定输出目录：
  python3 工具/docx转文本.py --out 草稿

说明：
  - 只读取 docx，绝不修改/写入 `改后正文/`（那是作者定稿区）。
  - 输出文件名为 `定稿-<原文件名>.md`，例如 `草稿/定稿-第一卷 第二章《沙丘》.md`。
  - 若输出文件已存在，默认跳过；加 `--force` 覆盖。
"""

import argparse
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

# docx 正文所在的 XML 命名空间
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

DOCX_DIR_DEFAULT = "改后正文"
OUT_DIR_DEFAULT = "草稿"


def _paragraph_text(p):
    """抽取一个 <w:p> 段落里的全部文字（含多个 run）。"""
    parts = []
    for node in p.iter():
        tag = node.tag
        if tag == W + "t":                     # 普通文本
            parts.append(node.text or "")
        elif tag == W + "tab":                 # 制表符
            parts.append("\t")
        elif tag in (W + "br", W + "cr"):      # 换行
            parts.append("\n")
    return "".join(parts)


def docx_to_text(path):
    """把 docx 转成纯文本，保留段落换行。返回 (text, 段落数)。"""
    with zipfile.ZipFile(path) as z:
        try:
            xml_bytes = z.read("word/document.xml")
        except KeyError:
            raise ValueError("不是有效的 docx（缺少 word/document.xml）：%s" % path)

    root = ET.fromstring(xml_bytes)
    body = root.find(W + "body")
    if body is None:
        return "", 0

    lines = []
    for child in body:
        if child.tag == W + "p":
            lines.append(_paragraph_text(child))
        elif child.tag == W + "tbl":           # 表格：逐行逐格
            for row in child.findall(W + "tr"):
                cells = []
                for cell in row.findall(W + "tc"):
                    cell_text = "".join(
                        _paragraph_text(p) for p in cell.findall(W + "p")
                    )
                    cells.append(cell_text.strip())
                lines.append(" | ".join(cells))

    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    return text, len(lines)


def convert_one(docx_path, out_dir, force=False):
    base = os.path.splitext(os.path.basename(docx_path))[0]
    out_path = os.path.join(out_dir, "定稿-%s.md" % base)

    if os.path.exists(out_path) and not force:
        print("跳过（已存在，加 --force 覆盖）：%s" % out_path)
        return out_path, False

    text, n = docx_to_text(docx_path)
    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("> 来源：`%s`（由 工具/docx转文本.py 自动提取，仅供 AI 阅读对照）\n"
                "> 正文以作者 `改后正文/` 的 docx 为最终权威。\n\n---\n\n" % docx_path)
        f.write(text)

    print("已转换：%s  →  %s  （%d 段，%d 字）"
          % (docx_path, out_path, n, len(text)))
    return out_path, True


def main():
    ap = argparse.ArgumentParser(description="把《楚宴》改后正文的 docx 转成纯文本")
    ap.add_argument("files", nargs="*", help="要转换的 docx 路径；不填则转换整个目录")
    ap.add_argument("--dir", default=DOCX_DIR_DEFAULT, help="docx 所在目录（默认 改后正文）")
    ap.add_argument("--out", default=OUT_DIR_DEFAULT, help="输出目录（默认 草稿）")
    ap.add_argument("--force", action="store_true", help="覆盖已存在的输出文件")
    args = ap.parse_args()

    targets = args.files
    if not targets:
        if not os.path.isdir(args.dir):
            print("找不到目录：%s（请在楚宴项目根目录执行）" % args.dir)
            return 1
        targets = [
            os.path.join(args.dir, n)
            for n in sorted(os.listdir(args.dir))
            if n.lower().endswith(".docx") and not n.startswith("~$")
        ]

    if not targets:
        print("没有找到 .docx 文件。")
        return 1

    ok = 0
    for t in targets:
        try:
            _, changed = convert_one(t, args.out, args.force)
            ok += 1 if changed else 0
        except Exception as e:
            print("失败：%s —— %s" % (t, e))

    print("\n完成：转换 %d 份，输出目录：%s" % (ok, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
