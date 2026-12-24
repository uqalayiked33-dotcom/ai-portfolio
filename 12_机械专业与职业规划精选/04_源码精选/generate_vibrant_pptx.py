import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def build_vibrant_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # --- Vibrant Neo-Pop Creative Palette (明亮·活力·灵动·新潮) ---
    C_BG_LIGHT     = RGBColor(248, 250, 254)    # #F8FAFE - 极净轻盈冰霜白
    C_WHITE        = RGBColor(255, 255, 255)    # 卡片纯白底
    C_CARD_BORDER  = RGBColor(230, 235, 245)    # 柔和描边
    
    # 灵动活力核心色
    C_VIOLET       = RGBColor(108, 92, 231)     # #6C5CE7 - 潮酷活力紫
    C_CORAL        = RGBColor(255, 107, 107)    # #FF6B6B - 元气珊瑚红
    C_CYAN         = RGBColor(0, 184, 212)      # #00B8D4 - 清爽灵动青
    C_YELLOW       = RGBColor(255, 177, 0)      # #FFB100 - 阳光波普黄
    C_GREEN        = RGBColor(16, 172, 132)     # #10AC84 - 鲜活翡翠绿
    
    # 文字层级
    C_TEXT_TITLE   = RGBColor(28, 30, 48)       # #1C1E30 - 潮黑/深靛蓝
    C_TEXT_BODY    = RGBColor(74, 85, 104)      # #4A5568 - 柔和深灰
    C_TEXT_MUTED   = RGBColor(140, 150, 170)    # #8C96AA - 浅灰微注

    FONT_TITLE = "PingFang SC"
    FONT_BODY  = "PingFang SC"

    def set_slide_bg(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = C_BG_LIGHT
        bg.line.color.rgb = C_BG_LIGHT
        return bg

    def draw_top_nav(slide, page_str, tag_str, slide_title, subtitle=""):
        # Tag Badge (灵动彩色小胶囊)
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.42), Inches(2.2), Inches(0.35))
        pill.fill.solid()
        pill.fill.fore_color.rgb = C_VIOLET
        pill.line.color.rgb = C_VIOLET
        tf_pill = pill.text_frame
        tf_pill.word_wrap = False
        tf_pill.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_pill = tf_pill.paragraphs[0]
        p_pill.alignment = PP_ALIGN.CENTER
        p_pill.text = f"{page_str} ✦ {tag_str}"
        p_pill.font.size = Pt(10)
        p_pill.font.bold = True
        p_pill.font.color.rgb = C_WHITE
        p_pill.font.name = FONT_BODY

        # Title
        tb_title = slide.shapes.add_textbox(Inches(0.8), Inches(0.82), Inches(9.8), Inches(0.65))
        tf_title = tb_title.text_frame
        tf_title.word_wrap = True
        p_t = tf_title.paragraphs[0]
        p_t.text = slide_title
        p_t.font.size = Pt(22)
        p_t.font.bold = True
        p_t.font.color.rgb = C_TEXT_TITLE
        p_t.font.name = FONT_TITLE

        # Subtitle
        if subtitle:
            tb_sub = slide.shapes.add_textbox(Inches(0.8), Inches(1.45), Inches(9.8), Inches(0.32))
            tf_sub = tb_sub.text_frame
            p_s = tf_sub.paragraphs[0]
            p_s.text = subtitle.upper()
            p_s.font.size = Pt(9)
            p_s.font.bold = True
            p_s.font.color.rgb = C_CYAN
            p_s.font.name = FONT_BODY

        # Top Right Fun Pill
        fun_pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.0), Inches(0.42), Inches(2.53), Inches(0.35))
        fun_pill.fill.solid()
        fun_pill.fill.fore_color.rgb = RGBColor(238, 242, 255)
        fun_pill.line.color.rgb = RGBColor(210, 220, 250)
        tf_fp = fun_pill.text_frame
        tf_fp.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_fp = tf_fp.paragraphs[0]
        p_fp.alignment = PP_ALIGN.CENTER
        p_fp.text = "“阅见新时代”第12周 · 青年开放麦"
        p_fp.font.size = Pt(9.5)
        p_fp.font.bold = True
        p_fp.font.color.rgb = C_VIOLET
        p_fp.font.name = FONT_BODY

    # =========================================================================
    # SLIDE 1 / 5: VIBRANT COVER (元气满满·青春浪潮·波普质感)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1)

    # Decorative bright colored backdrop card
    back_card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.8), Inches(11.73), Inches(5.9))
    back_card.fill.solid()
    back_card.fill.fore_color.rgb = C_WHITE
    back_card.line.color.rgb = C_CARD_BORDER
    back_card.line.width = Pt(1.5)

    # Top colorful category pill
    top_badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.3), Inches(1.3), Inches(3.2), Inches(0.42))
    top_badge.fill.solid()
    top_badge.fill.fore_color.rgb = C_CORAL
    top_badge.line.color.rgb = C_CORAL
    tf_tb = top_badge.text_frame
    tf_tb.vertical_anchor = MSO_ANCHOR.MIDDLE
    ptb = tf_tb.paragraphs[0]
    ptb.alignment = PP_ALIGN.CENTER
    ptb.text = "✦ 研究生思政专题 · 社会主义文化强国"
    ptb.font.size = Pt(11)
    ptb.font.bold = True
    ptb.font.color.rgb = C_WHITE
    ptb.font.name = FONT_BODY

    # Main Headline
    tb_c = s1.shapes.add_textbox(Inches(1.3), Inches(1.9), Inches(10.7), Inches(2.8))
    tf_c = tb_c.text_frame
    tf_c.word_wrap = True

    p_t1 = tf_c.paragraphs[0]
    p_t1.text = "野生、解构与活人感："
    p_t1.font.size = Pt(36)
    p_t1.font.bold = True
    p_t1.font.color.rgb = C_TEXT_TITLE
    p_t1.font.name = FONT_TITLE

    p_t2 = tf_c.add_paragraph()
    p_t2.text = "当青年“玩”出新大众文艺！"
    p_t2.font.size = Pt(40)
    p_t2.font.bold = True
    p_t2.font.color.rgb = C_VIOLET
    p_t2.font.name = FONT_TITLE
    p_t2.space_after = Pt(16)

    p_tags = tf_c.add_paragraph()
    p_tags.text = "POP ART ｜ ANIME ｜ MICRO-DRAMA ｜ UP-CREATORS ｜ CULTURAL CONFIDENCE"
    p_tags.font.size = Pt(10)
    p_tags.font.bold = True
    p_tags.font.color.rgb = C_CYAN
    p_tags.font.name = FONT_BODY

    # Floating vibrant sticker chips
    stickers = [
        ("🎬 动漫《牛来》", C_YELLOW, Inches(1.3), Inches(4.5)),
        ("💌 《给阿嬷的情书》", C_CORAL, Inches(3.2), Inches(4.5)),
        ("🏛️ 《逃出大英博物馆》", C_VIOLET, Inches(5.3), Inches(4.5)),
        ("📺 各领域做UP主", C_GREEN, Inches(7.5), Inches(4.5)),
        ("🎨 波普艺术共创", C_CYAN, Inches(9.5), Inches(4.5))
    ]
    for text_s, color_s, left_s, top_s in stickers:
        stk = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left_s, top_s, Inches(1.85), Inches(0.42))
        stk.fill.solid()
        stk.fill.fore_color.rgb = RGBColor(245, 248, 255)
        stk.line.color.rgb = color_s
        stk.line.width = Pt(1.5)
        tf_s = stk.text_frame
        tf_s.vertical_anchor = MSO_ANCHOR.MIDDLE
        ps = tf_s.paragraphs[0]
        ps.alignment = PP_ALIGN.CENTER
        ps.text = text_s
        ps.font.size = Pt(10)
        ps.font.bold = True
        ps.font.color.rgb = color_s
        ps.font.name = FONT_BODY

    # Bottom team card inside
    team_bar = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.3), Inches(5.25), Inches(10.73), Inches(0.95))
    team_bar.fill.solid()
    team_bar.fill.fore_color.rgb = RGBColor(240, 244, 255)
    team_bar.line.color.rgb = RGBColor(215, 225, 250)
    team_bar.line.width = Pt(1)

    tf_tb = team_bar.text_frame
    tf_tb.word_wrap = True
    tf_tb.vertical_anchor = MSO_ANCHOR.MIDDLE
    pf1 = tf_tb.paragraphs[0]
    pf1.text = "🎯 汇报小组：黄川琪  张骏杰  章文博  胡浩宸  丰怡馨"
    pf1.font.size = Pt(12)
    pf1.font.bold = True
    pf1.font.color.rgb = C_VIOLET
    pf1.font.name = FONT_BODY

    pf2 = tf_tb.add_paragraph()
    pf2.text = "⏱️ 限时 3~5 分钟互动研讨  ｜  📑 课件严格遵守 5 页规范  ｜  💡 拒绝死板照本宣科，重在鲜活思辨"
    pf2.font.size = Pt(10)
    pf2.font.color.rgb = C_TEXT_BODY
    pf2.font.name = FONT_BODY

    # =========================================================================
    # SLIDE 2 / 5: VIBRANT PHENOMENA (四个“野生”高能文化现场)
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2)
    draw_top_nav(s2, "02 / 05", "文化现场", "四个“野生”高能现场：当代年轻人正在玩一种很新的文艺！", "Wild Culture Scenes: 手搓动漫、侨批家书、微剧破圈与B站UP主")

    phenomena = [
        ("01 / 手搓野性", "动漫《牛来》逆袭", C_CORAL,
         "🔥 关键词：草根逆袭、荒诞解构、二创狂欢\n\n打破传统3A大作院线宣发垄断！凭借野生‘手搓感’与无厘头玩梗切中当代青年的精神自嘲与真实‘活人感’，引发千万级自发二创。"),
        ("02 / 素人真诚", "电影《给阿嬷的情书》", C_YELLOW,
         "💌 关键词：全素人出演、侨批家书、在地共情\n\n零流量明星、零夸张特效！以一封封潮汕‘侨批’为纽带串起半个世纪的海外乡愁，证明了在新大众文艺中‘真诚才是最高级技巧’！"),
        ("03 / 微剧破圈", "《逃出大英博物馆》", C_VIOLET,
         "🏛️ 关键词：自下而上、轻量叙事、家国心弦\n\n年轻自媒体博主自费拍摄，将文物拟人化赋予灵性。短剧不再是低俗土味的代名词，以极度鲜活的网感点燃了全网亿级青年的民族自信！"),
        ("04 / 破圈赋能", "各行各业“做UP主”", C_GREEN,
         "📺 关键词：象牙塔破壁、跨界科普、平民狂欢\n\n历史学者、非遗传人、打工工人在B站、小红书化身UP主。高冷严肃的学术殿堂彻底解构，以生动网感飞入寻常百姓家！")
    ]

    card_w = Inches(2.75)
    card_h = Inches(4.9)
    card_top = Inches(1.9)
    gap = Inches(0.24)

    for i, (badge_str, title_str, accent_c, body_str) in enumerate(phenomena):
        card_x = Inches(0.8) + i * (card_w + gap)
        card = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, card_x, card_top, card_w, card_h)
        card.fill.solid()
        card.fill.fore_color.rgb = C_WHITE
        card.line.color.rgb = accent_c
        card.line.width = Pt(1.5)

        # Header tag pill inside
        hpill = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, card_x + Inches(0.18), card_top + Inches(0.2), card_w - Inches(0.36), Inches(0.42))
        hpill.fill.solid()
        hpill.fill.fore_color.rgb = accent_c
        hpill.line.color.rgb = accent_c
        tf_hp = hpill.text_frame
        tf_hp.vertical_anchor = MSO_ANCHOR.MIDDLE
        php = tf_hp.paragraphs[0]
        php.alignment = PP_ALIGN.CENTER
        php.text = badge_str
        php.font.size = Pt(10.5)
        php.font.bold = True
        php.font.color.rgb = C_WHITE
        php.font.name = FONT_BODY

        # Text box
        tb_box = s2.shapes.add_textbox(card_x + Inches(0.18), card_top + Inches(0.8), card_w - Inches(0.36), card_h - Inches(0.95))
        tf_b = tb_box.text_frame
        tf_b.word_wrap = True

        p1 = tf_b.paragraphs[0]
        p1.text = title_str
        p1.font.size = Pt(13.5)
        p1.font.bold = True
        p1.font.color.rgb = C_TEXT_TITLE
        p1.font.name = FONT_TITLE
        p1.space_after = Pt(10)

        p2 = tf_b.add_paragraph()
        p2.text = body_str
        p2.font.size = Pt(10)
        p2.font.color.rgb = C_TEXT_BODY
        p2.font.name = FONT_BODY

    # =========================================================================
    # SLIDE 3 / 5: VIBRANT THEORY (双向奔赴：从“延安讲话”到“数字波普艺术”)
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3)
    draw_top_nav(s3, "03 / 05", "学理碰撞", "双向奔赴：从「延安讲话」人民性，到「波普艺术」万物皆可创", "Theoretical Dialogue: Yan'an Discourse Meets Pop Art & Digital Vernacular")

    col_w3 = Inches(5.72)
    col_h3 = Inches(4.9)
    top_3 = Inches(1.9)

    # Left Column: 延安文艺座谈会
    c_left = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), top_3, col_w3, col_h3)
    c_left.fill.solid()
    c_left.fill.fore_color.rgb = C_WHITE
    c_left.line.color.rgb = C_CORAL
    c_left.line.width = Pt(1.5)

    badge_l = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.1), top_3 + Inches(0.3), Inches(3.2), Inches(0.4))
    badge_l.fill.solid()
    badge_l.fill.fore_color.rgb = C_CORAL
    badge_l.line.color.rgb = C_CORAL
    tf_bl = badge_l.text_frame
    tf_bl.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_bl = tf_bl.paragraphs[0]
    p_bl.alignment = PP_ALIGN.CENTER
    p_bl.text = "🚩 理论之锚 · 延安文艺座谈会精神"
    p_bl.font.size = Pt(10.5)
    p_bl.font.bold = True
    p_bl.font.color.rgb = C_WHITE
    p_bl.font.name = FONT_BODY

    tb_tl = s3.shapes.add_textbox(Inches(1.1), top_3 + Inches(0.85), col_w3 - Inches(0.6), col_h3 - Inches(1.0))
    tf_tl = tb_tl.text_frame
    tf_tl.word_wrap = True

    ptl1 = tf_tl.paragraphs[0]
    ptl1.text = "“文艺为什么人的问题，是一个根本的问题，原则的问题。”"
    ptl1.font.size = Pt(12)
    ptl1.font.bold = True
    ptl1.font.italic = True
    ptl1.font.color.rgb = C_CORAL
    ptl1.font.name = FONT_TITLE
    ptl1.space_after = Pt(12)

    ptl2 = tf_tl.add_paragraph()
    ptl2.text = "• 从‘被书写’到‘自己写’的大众觉醒：\n过去老百姓是台下的看客；数智时代的今天，人人手握手机，外卖员写诗、老农打铁、青年做动漫，大众真正成为了时代舞台的‘一号主角’！\n\n• 为文化强国注入充沛的‘活人感’：\n不再是闭门造车的悬浮说教，源自泥土与市井的喜怒哀乐，构成了社会主义文化最强韧的生命力。"
    ptl2.font.size = Pt(11)
    ptl2.font.color.rgb = C_TEXT_BODY
    ptl2.font.name = FONT_BODY

    # Right Column: 波普艺术视角
    c_right = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), top_3, col_w3, col_h3)
    c_right.fill.solid()
    c_right.fill.fore_color.rgb = C_WHITE
    c_right.line.color.rgb = C_VIOLET
    c_right.line.width = Pt(1.5)

    badge_r = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.1), top_3 + Inches(0.3), Inches(3.4), Inches(0.4))
    badge_r.fill.solid()
    badge_r.fill.fore_color.rgb = C_VIOLET
    badge_r.line.color.rgb = C_VIOLET
    tf_br = badge_r.text_frame
    tf_br.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_br = tf_br.paragraphs[0]
    p_br.alignment = PP_ALIGN.CENTER
    p_br.text = "🎨 学术借镜 ·「波普艺术（Pop Art）」"
    p_br.font.size = Pt(10.5)
    p_br.font.bold = True
    p_br.font.color.rgb = C_WHITE
    p_br.font.name = FONT_BODY

    tb_tr = s3.shapes.add_textbox(Inches(7.1), top_3 + Inches(0.85), col_w3 - Inches(0.6), col_h3 - Inches(1.0))
    tf_tr = tb_tr.text_frame
    tf_tr.word_wrap = True

    ptr1 = tf_tr.paragraphs[0]
    ptr1.text = "“将日常通俗符号转化为艺术，解构精英殿堂，人人都是艺术家。”"
    ptr1.font.size = Pt(12)
    ptr1.font.bold = True
    ptr1.font.italic = True
    ptr1.font.color.rgb = C_VIOLET
    ptr1.font.name = FONT_TITLE
    ptr1.space_after = Pt(12)

    ptr2 = tf_tr.add_paragraph()
    ptr2.text = "• 当代年轻人的‘数字波普狂欢’：\n弹幕二创、鬼畜视频、表情包与梗文化（如《牛来》全网解构），本质上就是一场平民夺回文化阐释权的‘数字波普浪潮’。\n\n• 警惕‘泛波普化’与文化工业虚无：\n如果文艺只剩下恶搞解构与资本变现，就会沦为感官快餐；因此新大众文艺绝不能只有波普的‘壳’，更要有精神的‘魂’！"
    ptr2.font.size = Pt(11)
    ptr2.font.color.rgb = C_TEXT_BODY
    ptr2.font.name = FONT_BODY

    # =========================================================================
    # SLIDE 4 / 5: VIBRANT DIALECTICS (拒绝非黑即白：在“狂欢”与“留白”之间)
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4)
    draw_top_nav(s4, "04 / 05", "思辨交锋", "拒绝非黑即白：在“感官爽点”与“精神留白”之间思辨", "Dialectical Reflections: Cultural Vitality vs. Algorithmic Alienation")

    col_w4 = Inches(5.72)
    col_h4 = Inches(4.2)
    top_4 = Inches(1.9)

    # Left Positive
    c_pos = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), top_4, col_w4, col_h4)
    c_pos.fill.solid()
    c_pos.fill.fore_color.rgb = C_WHITE
    c_pos.line.color.rgb = C_GREEN
    c_pos.line.width = Pt(1.5)

    badge_pos = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.1), top_4 + Inches(0.25), Inches(2.6), Inches(0.38))
    badge_pos.fill.solid()
    badge_pos.fill.fore_color.rgb = C_GREEN
    badge_pos.line.color.rgb = C_GREEN
    tf_bp = badge_pos.text_frame
    tf_bp.vertical_anchor = MSO_ANCHOR.MIDDLE
    pbp = tf_bp.paragraphs[0]
    pbp.alignment = PP_ALIGN.CENTER
    pbp.text = "⚡ 灵动脉搏 · 时代生机"
    pbp.font.size = Pt(10.5)
    pbp.font.bold = True
    pbp.font.color.rgb = C_WHITE
    pbp.font.name = FONT_BODY

    tb_p4 = s4.shapes.add_textbox(Inches(1.1), top_4 + Inches(0.8), col_w4 - Inches(0.6), col_h4 - Inches(0.95))
    tf_p4 = tb_p4.text_frame
    tf_p4.word_wrap = True

    pos_points = [
        ("活人感与情感疗愈", "打破高高在上的说教，《阿嬷的情书》用方言侨批抚慰了年轻人的精神内耗。"),
        ("新质生产力与文旅共振", "微短剧、动画衍生出‘跟着短剧去打卡’，以极佳灵活性赋能实体文旅与乡村振兴。"),
        ("民间叙事惊艳文化出海", "抛开意识形态壁垒，海外网民为中国网文、短剧、黑神话如痴如醉，民间叙事最能打动人心。")
    ]
    for k, (t_val, d_val) in enumerate(pos_points):
        p_t = tf_p4.paragraphs[0] if k == 0 else tf_p4.add_paragraph()
        p_t.text = f"✨ {t_val}"
        p_t.font.size = Pt(12)
        p_t.font.bold = True
        p_t.font.color.rgb = C_GREEN
        p_t.font.name = FONT_TITLE

        p_d = tf_p4.add_paragraph()
        p_d.text = d_val
        p_d.font.size = Pt(10.5)
        p_d.font.color.rgb = C_TEXT_BODY
        p_d.font.name = FONT_BODY
        p_d.space_after = Pt(8)

    # Right Negative
    c_neg = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), top_4, col_w4, col_h4)
    c_neg.fill.solid()
    c_neg.fill.fore_color.rgb = C_WHITE
    c_neg.line.color.rgb = C_CORAL
    c_neg.line.width = Pt(1.5)

    badge_neg = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.1), top_4 + Inches(0.25), Inches(2.6), Inches(0.38))
    badge_neg.fill.solid()
    badge_neg.fill.fore_color.rgb = C_CORAL
    badge_neg.line.color.rgb = C_CORAL
    tf_bn = badge_neg.text_frame
    tf_bn.vertical_anchor = MSO_ANCHOR.MIDDLE
    pbn = tf_bn.paragraphs[0]
    pbn.alignment = PP_ALIGN.CENTER
    pbn.text = "⚠️ 警惕陷阱 · 算法异化"
    pbn.font.size = Pt(10.5)
    pbn.font.bold = True
    pbn.font.color.rgb = C_WHITE
    pbn.font.name = FONT_BODY

    tb_n4 = s4.shapes.add_textbox(Inches(7.1), top_4 + Inches(0.8), col_w4 - Inches(0.6), col_h4 - Inches(0.95))
    tf_n4 = tb_n4.text_frame
    tf_n4.word_wrap = True

    neg_points = [
        ("流量绑架与无底线爽感", "部分微短剧为了3秒留存率，充斥复仇拜金、擦边恶俗，使受众陷入精神浅表化。"),
        ("泛娱乐化解构历史崇高", "如果波普解构失去分寸，容易滑向历史虚无主义，模糊大是大非与英雄底线。"),
        ("AIGC 工业洗稿挤压原创", "算法流水线量产劣质快餐，真正沉心创作的素人与艺术家的智力成果面临被掠夺风险。")
    ]
    for k, (t_val, d_val) in enumerate(neg_points):
        p_t = tf_n4.paragraphs[0] if k == 0 else tf_n4.add_paragraph()
        p_t.text = f"🛑 {t_val}"
        p_t.font.size = Pt(12)
        p_t.font.bold = True
        p_t.font.color.rgb = C_CORAL
        p_t.font.name = FONT_TITLE

        p_d = tf_n4.add_paragraph()
        p_d.text = d_val
        p_d.font.size = Pt(10.5)
        p_d.font.color.rgb = C_TEXT_BODY
        p_d.font.name = FONT_BODY
        p_d.space_after = Pt(8)

    # Bottom summary punchline
    sum_bar = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.25), Inches(11.73), Inches(0.65))
    sum_bar.fill.solid()
    sum_bar.fill.fore_color.rgb = RGBColor(238, 242, 255)
    sum_bar.line.color.rgb = C_VIOLET
    sum_bar.line.width = Pt(1)

    tf_sb = sum_bar.text_frame
    tf_sb.vertical_anchor = MSO_ANCHOR.MIDDLE
    psb = tf_sb.paragraphs[0]
    psb.alignment = PP_ALIGN.CENTER
    psb.text = "🎯 青年思辨态度：以包容心拥抱草根创新，以理性锚定精神高度，绝不在资本算法前丢掉灵魂！"
    psb.font.size = Pt(11.5)
    psb.font.bold = True
    psb.font.color.rgb = C_VIOLET
    psb.font.name = FONT_TITLE

    # =========================================================================
    # SLIDE 5 / 5: VIBRANT DISCUSSION (青年开放麦：新时代我们怎么用网感讲好长征？)
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5)
    draw_top_nav(s5, "05 / 05", "开放麦研讨", "重磅研讨：新时代，我们如何用“网感”讲好长征故事与解放军形象？", "Interactive Discussion: Red Narratives, Long March & PLA Image in Modern Media")

    # Main Discussion Card (Fun speech bubble feel)
    disc_card = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.85), Inches(11.73), Inches(2.35))
    disc_card.fill.solid()
    disc_card.fill.fore_color.rgb = RGBColor(255, 250, 235)
    disc_card.line.color.rgb = C_YELLOW
    disc_card.line.width = Pt(2)

    tb_disc = s5.shapes.add_textbox(Inches(1.15), Inches(1.95), Inches(11.0), Inches(2.15))
    tf_disc = tb_disc.text_frame
    tf_disc.word_wrap = True

    p_dt = tf_disc.paragraphs[0]
    p_dt.text = "🎙️【全班开放麦互动】当红色叙事遇到新大众文艺，怎样让年轻人真正“心流共振”？"
    p_dt.font.size = Pt(15)
    p_dt.font.bold = True
    p_dt.font.color.rgb = RGBColor(180, 110, 0)
    p_dt.font.name = FONT_TITLE
    p_dt.space_after = Pt(8)

    p_db = tf_disc.add_paragraph()
    p_db.text = "1. 去悬浮与活人感：像电影《给阿嬷的情书》那样，还原当年红军战士同为18、19岁年轻人的热血、朴素牵挂与生死考验，有血有肉才更有感召力；\n2. 形式破壁与叙事转译：借鉴微短剧、动画《牛来》与B站UP主二创思维，用沉浸式微短剧、漫画让红色基因跨越次元壁；\n3. 守住精神底线：可以接地气通俗化，但绝不能低俗化；解构的是呆板形式，铸牢的是崇高军魂！"
    p_db.font.size = Pt(11)
    p_db.font.color.rgb = C_TEXT_TITLE
    p_db.font.name = FONT_BODY

    # Three Action Pillars
    p_w = Inches(3.72)
    p_h = Inches(1.85)
    p_top = Inches(4.35)
    p_gap = Inches(0.28)

    act_pillars = [
        ("01 / 价值铸魂", "把稳思想之舵", C_CORAL, "坚持以人民为中心，推动红色文旅融合与传统文化数字化活化。"),
        ("02 / 制度护航", "践行算法向善", C_VIOLET, "压实平台主体责任，建立破除‘唯流量论’的多元推流生态与版权法治。"),
        ("03 / 双向奔赴", "学院与民间融通", C_GREEN, "高校学者与艺术大家主动下沉‘做UP主’，与广大素人创作者共铸时代经典。")
    ]

    for idx, (tag_val, title_val, c_val, desc_val) in enumerate(act_pillars):
        card_pos = Inches(0.8) + idx * (p_w + p_gap)
        c_box = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, card_pos, p_top, p_w, p_h)
        c_box.fill.solid()
        c_box.fill.fore_color.rgb = C_WHITE
        c_box.line.color.rgb = c_val
        c_box.line.width = Pt(1.2)

        tb_c = s5.shapes.add_textbox(card_pos + Inches(0.2), p_top + Inches(0.18), p_w - Inches(0.4), p_h - Inches(0.35))
        tf_c = tb_c.text_frame
        tf_c.word_wrap = True

        p1_c = tf_c.paragraphs[0]
        p1_c.text = f"{tag_val} ｜ {title_val}"
        p1_c.font.size = Pt(12)
        p1_c.font.bold = True
        p1_c.font.color.rgb = c_val
        p1_c.font.name = FONT_TITLE
        p1_c.space_after = Pt(6)

        p2_c = tf_c.add_paragraph()
        p2_c.text = desc_val
        p2_c.font.size = Pt(10)
        p2_c.font.color.rgb = C_TEXT_BODY
        p2_c.font.name = FONT_BODY

    # Footer note: AI generated disclosure tag (Mandatory by Teacher's rubric)
    ai_tag = s5.shapes.add_textbox(Inches(0.8), Inches(6.45), Inches(11.73), Inches(0.5))
    tf_ai = ai_tag.text_frame
    p_ai = tf_ai.paragraphs[0]
    p_ai.alignment = PP_ALIGN.CENTER
    p_ai.text = "【课程教学规范声明】本课件设计由 AI 辅助整理生成，素材源自国家主流理论期刊、公开文艺作品与学术研讨案例。"
    p_ai.font.size = Pt(9)
    p_ai.font.color.rgb = C_TEXT_MUTED
    p_ai.font.name = FONT_BODY

    output_pptx = "~/Desktop/项目/开发/新大众文艺与文化强国建设_汇报演示文稿.pptx"
    prs.save(output_pptx)
    print("SUCCESS: Vibrant 5-page presentation saved at:", output_pptx)

if __name__ == "__main__":
    build_vibrant_deck()
