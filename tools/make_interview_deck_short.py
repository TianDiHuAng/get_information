"""生成「信息雷达」项目技术路线 PPT（精简版，3 页）。

标题采用技术方案命名，避免对仗式和凑数式表达。
"""

from __future__ import annotations

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

INK = RGBColor(0x1B, 0x1A, 0x17)
INK2 = RGBColor(0x3B, 0x38, 0x33)
INK3 = RGBColor(0x6B, 0x66, 0x5E)
ACCENT = RGBColor(0x5B, 0x5B, 0xD6)
ACCENT_SOFT = RGBColor(0xEE, 0xEE, 0xFB)
BG = RGBColor(0xFB, 0xFA, 0xF8)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xE2, 0xDD, 0xD2)
OK = RGBColor(0x2F, 0x7D, 0x5C)
WARN = RGBColor(0xB3, 0x40, 0x2A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

W, H = Inches(13.333), Inches(7.5)
FONT = "Microsoft YaHei"


def _font(run, size, bold=False, color=INK):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = FONT


def text(slide, x, y, w, h, content, size=14, bold=False, color=INK,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.2):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, line in enumerate(content if isinstance(content, list) else [content]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        _font(r, size, bold, color)
    return box


def card(slide, x, y, w, h, fill=CARD, line=LINE, radius=0.06):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = line
    shp.line.width = Pt(1)
    shp.shadow.inherit = False
    shp.adjustments[0] = radius
    return shp


def new_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    bg.line.fill.background()
    bg.shadow.inherit = False
    return s


def header(slide, kicker, title, page):
    text(slide, Inches(0.7), Inches(0.42), Inches(9), Inches(0.3), kicker, 11, True, ACCENT)
    text(slide, Inches(0.7), Inches(0.68), Inches(11), Inches(0.6), title, 24, True, INK)
    text(slide, Inches(11.6), Inches(0.48), Inches(1.1), Inches(0.3), page, 10, False, INK3,
         align=PP_ALIGN.RIGHT)
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(1.36),
                                Inches(11.9), Pt(2))
    ln.fill.solid()
    ln.fill.fore_color.rgb = ACCENT
    ln.line.fill.background()
    ln.shadow.inherit = False


# ============================================================ 第 1 页：系统架构
def page1(prs):
    s = new_slide(prs)
    header(s, "信息雷达", "多源采集与 LLM 评分的信息聚合系统：设计与实现", "01")

    steps = ["采集", "去重", "评分", "聚簇", "成刊", "输出"]
    gap = Inches(0.16)
    bw = int((Inches(11.9) - gap * 5) / 6)
    y = Inches(1.62)
    for i, name in enumerate(steps):
        x = Inches(0.7) + i * (bw + gap)
        box = card(s, x, y, bw, Inches(0.52), ACCENT_SOFT, ACCENT, radius=0.2)
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = name
        _font(r, 15, True, ACCENT)

    # 六行：模块 → 解决的问题 → 实现手段
    rows = [
        ("信源分层", "信源可信度不可比", "T1 一手源单独过门槛，T2 只作热度证据"),
        ("条目身份与去重", "同一新闻跨天重复出刊", "URL 规范化 + 平台 ID + 标题相似度，7 天抑制"),
        ("五轴评分", "单次 LLM 打分方差过大", "五维拆解，独立两次调用取稳"),
        ("事件聚簇", "模型两两判定成本过高", "IDF 粗排预筛，只判定候选对"),
        ("版位编排", "出刊结果不可复现", "纯规则编排，不调用模型"),
        ("导读校验", "模型生成内容失实", "专名与数字须在原文出现，否则弃用"),
    ]
    cw, ch = Inches(3.88), Inches(1.08)
    gx, gy = Inches(0.14), Inches(0.12)
    for i, (name, prob, how) in enumerate(rows):
        row, col = divmod(i, 3)
        x = Inches(0.7) + col * (cw + gx)
        yy = Inches(2.42) + row * (ch + gy)
        card(s, x, yy, cw, ch)
        text(s, x + Inches(0.2), yy + Inches(0.1), cw - Inches(0.4), Inches(0.3),
             name, 13.5, True, INK)
        text(s, x + Inches(0.2), yy + Inches(0.4), cw - Inches(0.4), Inches(0.26),
             f"针对：{prob}", 10, True, WARN)
        text(s, x + Inches(0.2), yy + Inches(0.66), cw - Inches(0.4), Inches(0.38),
             how, 10.5, False, INK3, spacing=1.25)

    text(s, Inches(0.7), Inches(6.05), Inches(11.9), Inches(0.9), [
        "同一引擎通过行业包切换驱动两个站点：AI 情报站与 AI 制药站。",
        "行业包可替换分类体系、词表与提示词，无需修改代码。",
    ], 12.5, False, INK2, spacing=1.5)
    return s


# ============================================================ 第 2 页：两个技术点
def page2(prs):
    s = new_slide(prs)
    header(s, "关键实现", "事件聚簇与五轴评分的工程实现", "02")

    # 左：事件聚簇
    lx, lw = Inches(0.7), Inches(5.85)
    card(s, lx, Inches(1.62), lw, Inches(5.3))
    text(s, lx + Inches(0.3), Inches(1.76), lw - Inches(0.6), Inches(0.3),
         "模块一 · 事件聚簇", 11, True, ACCENT)
    text(s, lx + Inches(0.3), Inches(2.04), lw - Inches(0.6), Inches(0.5),
         "IDF 预筛 + LLM 关系判定", 17, True, INK)

    text(s, lx + Inches(0.3), Inches(2.62), lw - Inches(0.6), Inches(0.28),
         "背景", 10, True, WARN)
    text(s, lx + Inches(0.3), Inches(2.88), lw - Inches(0.6), Inches(0.7),
         "两两送入模型判定同一事件，400 条即 8 万对调用，成本不可接受。",
         11.5, False, INK2, spacing=1.4)

    text(s, lx + Inches(0.3), Inches(3.58), lw - Inches(0.6), Inches(0.28),
         "实现", 10, True, OK)
    text(s, lx + Inches(0.3), Inches(3.84), lw - Inches(0.6), Inches(1.5), [
        "IDF 加权词重合度粗排，仅候选对进入判定；",
        "模型输出四类关系与置信度，结果落表避免重复付费；",
        "置信度低于 0.85 的合并以独立提示词复核；",
        "热度按独立参与方计数，24 小时半衰期衰减。",
    ], 11, False, INK2, spacing=1.4)

    box = card(s, lx + Inches(0.3), Inches(5.62), lw - Inches(0.6), Inches(1.05),
               ACCENT_SOFT, ACCENT)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "215 条 → 24 次判定 → 9 个事件"
    _font(r, 14.5, True, ACCENT)

    # 右：五轴评分
    rx, rw = Inches(6.78), Inches(5.85)
    card(s, rx, Inches(1.62), rw, Inches(5.3))
    text(s, rx + Inches(0.3), Inches(1.76), rw - Inches(0.6), Inches(0.3),
         "模块二 · 五轴评分", 11, True, ACCENT)
    text(s, rx + Inches(0.3), Inches(2.04), rw - Inches(0.6), Inches(0.5),
         "多维度分解与双次采样", 17, True, INK)

    text(s, rx + Inches(0.3), Inches(2.62), rw - Inches(0.6), Inches(0.28),
         "背景", 10, True, WARN)
    text(s, rx + Inches(0.3), Inches(2.88), rw - Inches(0.6), Inches(0.7),
         "单次 LLM 打分波动可达 20 分，门槛附近条目稳定性差。",
         11.5, False, INK2, spacing=1.4)

    text(s, rx + Inches(0.3), Inches(3.58), rw - Inches(0.6), Inches(0.28),
         "实现", 10, True, OK)
    text(s, rx + Inches(0.3), Inches(3.84), rw - Inches(0.6), Inches(1.5), [
        "分解为重要性、新颖度、可信度、传播力、可操作性；",
        "按内容类型加权，同一输入以不同 variant 独立调用两次；",
        "两次结果取稳，偏差过大时以首次为准；",
        "模型不可用时降级为规则打分，不阻断出刊。",
    ], 11, False, INK2, spacing=1.4)

    box = card(s, rx + Inches(0.3), Inches(5.62), rw - Inches(0.6), Inches(1.05),
               ACCENT_SOFT, ACCENT)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "每条保留五维数值与中文判据"
    _font(r, 14.5, True, ACCENT)
    return s


# ============================================================ 第 3 页：总结
def page3(prs):
    s = new_slide(prs)
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(2.5))
    band.fill.solid()
    band.fill.fore_color.rgb = ACCENT
    band.line.fill.background()
    band.shadow.inherit = False

    text(s, Inches(0.9), Inches(0.7), Inches(11), Inches(0.4),
         "总结", 12, True, RGBColor(0xDD, 0xDD, 0xFA))
    text(s, Inches(0.9), Inches(1.02), Inches(11.5), Inches(0.6),
         "系统的价值在于把不可控的环节变得可控", 26, True, WHITE)
    text(s, Inches(0.9), Inches(1.72), Inches(11.5), Inches(0.4),
         "评分口径、出刊规则与导读校验均可复现；模型调用成本有明确上限。",
         13, False, RGBColor(0xDD, 0xDD, 0xFA))

    stats = [("49", "接入信源"), ("15", "当日聚簇事件"), ("2600+", "生成页面"), ("0", "模型参与版位决策")]
    for i, (num, label) in enumerate(stats):
        x = Inches(0.9 + i * 3.0)
        text(s, x, Inches(2.9), Inches(2.8), Inches(0.8), num, 34, True, ACCENT)
        text(s, x, Inches(3.62), Inches(2.8), Inches(0.4), label, 12, False, INK3)

    ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(4.25),
                            Inches(11.5), Pt(1))
    ln.fill.solid()
    ln.fill.fore_color.rgb = LINE
    ln.line.fill.background()

    text(s, Inches(0.9), Inches(4.48), Inches(11.5), Inches(1.2), [
        "演示站  tiandihuang.github.io/get_information",
        "源码    github.com/TianDiHuAng/get_information",
    ], 14, False, INK2, spacing=1.9)

    text(s, Inches(0.9), Inches(6.3), Inches(11.5), Inches(0.5),
         "现场可演示：双站切换、事件页多源对照、条目的评分依据", 11.5, True, ACCENT)
    return s


def build(out):
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    page1(prs)
    page2(prs)
    page3(prs)
    prs.save(out)
    print(f"已生成 {out}（{len(prs.slides)} 页）")


if __name__ == "__main__":
    build(r"E:\ai_project\Get_Information\信息雷达-技术路线-精简版.pptx")
