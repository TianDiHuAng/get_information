"""生成「信息雷达」项目技术路线 PPT（面试用）。

六项核心设计 → 7 页：总览 1 页 + 六个设计点各 1 页（每页含痛点/做法/证据）。
"""

from __future__ import annotations

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# —— 配色（与站点品牌一致：靛蓝主色 + 暖白底） ——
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

W, H = Inches(13.333), Inches(7.5)
FONT = "Microsoft YaHei"


def _set_font(run, size: int, bold: bool = False, color=INK):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = FONT


def text(slide, x, y, w, h, content, size=14, bold=False, color=INK,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.15):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = content if isinstance(content, list) else [content]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        _set_font(r, size, bold, color)
    return box


def card(slide, x, y, w, h, fill=CARD, line=LINE, radius=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = line
    shp.line.width = Pt(1)
    shp.shadow.inherit = False
    if radius is not None:
        shp.adjustments[0] = radius
    return shp


def bg(slide):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    shp.fill.solid()
    shp.fill.fore_color.rgb = BG
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def header(slide, kicker: str, title: str, page: str):
    text(slide, Inches(0.7), Inches(0.45), Inches(9), Inches(0.3),
         kicker, 11, True, ACCENT)
    text(slide, Inches(0.7), Inches(0.72), Inches(11), Inches(0.6),
         title, 26, True, INK)
    text(slide, Inches(11.6), Inches(0.5), Inches(1.1), Inches(0.3),
         page, 10, False, INK3, align=PP_ALIGN.RIGHT)
    # 分隔线
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(1.42),
                                Inches(11.9), Pt(2))
    ln.fill.solid()
    ln.fill.fore_color.rgb = ACCENT
    ln.line.fill.background()
    ln.shadow.inherit = False


def new_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    return s


# ============================================================ 第 1 页：封面
def cover(prs):
    s = new_slide(prs)
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(2.9))
    band.fill.solid()
    band.fill.fore_color.rgb = ACCENT
    band.line.fill.background()
    band.shadow.inherit = False

    text(s, Inches(0.9), Inches(0.85), Inches(11), Inches(0.4),
         "面试作品 · 技术路线", 13, True, RGBColor(0xDD, 0xDD, 0xFA))
    text(s, Inches(0.9), Inches(1.25), Inches(11), Inches(0.9),
         "信息雷达：多源采集 + LLM 评分的信息聚合系统", 32, True,
         RGBColor(0xFF, 0xFF, 0xFF))
    text(s, Inches(0.9), Inches(2.1), Inches(11), Inches(0.4),
         "六个核心设计 · 每个设计解决一个具体问题", 14, False,
         RGBColor(0xDD, 0xDD, 0xFA))

    # 底部三块数据
    stats = [("49", "接入信源"), ("15", "今日聚簇事件"), ("2600+", "生成页面")]
    for i, (num, label) in enumerate(stats):
        x = Inches(0.9 + i * 4.1)
        text(s, x, Inches(3.5), Inches(3.6), Inches(0.8), num, 40, True, ACCENT)
        text(s, x, Inches(4.25), Inches(3.6), Inches(0.4), label, 13, False, INK3)

    text(s, Inches(0.9), Inches(5.5), Inches(11.5), Inches(1.2), [
        "同一套引擎驱动两个行业站：AI 情报站（Z-Bit）与 AI 制药站（AIDD），",
        "行业包可替换分类体系、词表与提示词，不改代码即可换赛道。",
    ], 13, False, INK2, spacing=1.5)
    return s


# ============================================================ 第 2 页：总览
def overview(prs):
    s = new_slide(prs)
    header(s, "OVERVIEW", "一条流水线，六个关键决策", "02")

    steps = ["采集", "去重", "评分", "聚簇", "成刊", "输出"]
    n = len(steps)
    total_w = Inches(11.9)
    gap = Inches(0.18)
    bw = int((total_w - gap * (n - 1)) / n)
    y = Inches(1.85)
    for i, name in enumerate(steps):
        x = Inches(0.7) + i * (bw + gap)
        box = card(s, x, y, bw, Inches(0.62), ACCENT_SOFT, ACCENT, radius=0.18)
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = name
        _set_font(r, 15, True, ACCENT)
        if i < n - 1:
            text(s, x + bw, y + Inches(0.1), gap, Inches(0.4), "›", 18, True, INK3,
                 align=PP_ALIGN.CENTER)

    # 六个设计点，两行三列
    items = [
        ("01", "分层信源", "T1 一手源权重高，T2 广谱源只作热度证据"),
        ("02", "稳定身份去重", "URL 规范化 + 平台原生 ID + 标题相似度"),
        ("03", "五轴双次评分", "独立打两次分，压住单次 LLM 的方差"),
        ("04", "事件聚簇省成本", "粗排挡在模型前，只把够像的对送进去"),
        ("05", "成刊不调模型", "纯规则编排，同一批内容排出同一期"),
        ("06", "防幻觉导读", "专名与数字必须能在原文里找到"),
    ]
    cw, ch = Inches(3.86), Inches(1.42)
    gx, gy = Inches(0.18), Inches(0.16)
    for i, (num, name, desc) in enumerate(items):
        row, col = divmod(i, 3)
        x = Inches(0.7) + col * (cw + gx)
        yy = Inches(2.85) + row * (ch + gy)
        card(s, x, yy, cw, ch)
        text(s, x + Inches(0.22), yy + Inches(0.14), Inches(0.6), Inches(0.34),
             num, 16, True, ACCENT)
        text(s, x + Inches(0.75), yy + Inches(0.13), cw - Inches(0.95), Inches(0.36),
             name, 14, True, INK)
        text(s, x + Inches(0.75), yy + Inches(0.58), cw - Inches(0.95), Inches(0.7),
             desc, 11, False, INK3, spacing=1.35)
    return s


# ============================================================ 设计点详情页
def detail(prs, page, num, kicker, title, problem, solve, metric, evidence):
    s = new_slide(prs)
    header(s, f"设计 {num} · {kicker}", title, page)

    # 左：痛点 + 做法
    lw = Inches(7.1)
    card(s, Inches(0.7), Inches(1.75), lw, Inches(1.62), RGBColor(0xFD, 0xF6, 0xF4), WARN)
    text(s, Inches(0.95), Inches(1.9), Inches(1.2), Inches(0.3), "问题", 11, True, WARN)
    text(s, Inches(0.95), Inches(2.22), lw - Inches(0.5), Inches(1.05),
         problem, 12.5, False, INK2, spacing=1.45)

    card(s, Inches(0.7), Inches(3.52), lw, Inches(3.4))
    text(s, Inches(0.95), Inches(3.68), Inches(1.2), Inches(0.3), "做法", 11, True, OK)
    text(s, Inches(0.95), Inches(4.0), lw - Inches(0.5), Inches(2.8),
         solve, 12.5, False, INK2, spacing=1.5)

    # 右：证据
    rx = Inches(8.02)
    rw = Inches(4.6)
    card(s, rx, Inches(1.75), rw, Inches(5.17), ACCENT_SOFT, ACCENT)
    text(s, rx + Inches(0.28), Inches(1.95), rw - Inches(0.56), Inches(0.3),
         "证据", 11, True, ACCENT)
    text(s, rx + Inches(0.28), Inches(2.3), rw - Inches(0.56), Inches(1.0),
         metric, 30, True, ACCENT)
    text(s, rx + Inches(0.28), Inches(3.05), rw - Inches(0.56), Inches(3.6),
         evidence, 12, False, INK2, spacing=1.55)
    return s


# ============================================================ 组装
def build(out: str) -> None:
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H

    cover(prs)
    overview(prs)

    detail(prs, "03", "01", "SOURCES", "分层信源：不是所有源都同等可信",
           ["如果把官方博客和二手转述放在同一个池子里按热度排序，",
            "最先浮上来的往往是标题最耸动的转载，而不是最可信的那条。"],
           ["按可信度分三层：T1 一手源头（官方博客、论文、监管公告）、",
            "T1.5 专业媒体、T2 广谱资讯。",
            "同样的分数，T1 源进精选的门槛更低；T2 源主要充当",
            "「有多少家在说」的热度证据，不单独立榜。",
            "每个源还标注参与方式：editorial（可进精选）、",
            "hot_signal（只算热度）、isolated（独立频道）。"],
           "49 个源分三层",
           ["AIDD 站另有 53 个行业源，通过行业包替换，不改代码。",
            "打分后按层过不同门槛：T1 门槛最低，T2 最高。",
            "同一引擎，两种行业包，站点结构完全一致。"])

    detail(prs, "04", "02", "IDENTITY", "稳定身份去重：同一条新闻只算一次",
           ["同一件事会被多个站转载，标题各不相同；",
            "第二天再抓到同一条，就被当成新内容又出一遍。",
            "只按标题判重，改个标点就漏了。"],
           ["给每个条目算一个稳定身份（identity）：",
            "① URL 规范化——去追踪参数、统一协议与末尾斜杠；",
            "② 平台原生 ID——arXiv 取 abs/pdf 归一、知乎/微博取帖子 ID；",
            "③ 标题相似度兜底——上面都拿不到时用 bigram Jaccard。",
            "库里记 first_seen / last_seen，最近 7 天进过日报的不再出现。",
            "媒体补了正文或改了标题时，内容指纹变化 → 修订号 +1，值得重新判定。"],
           "539 → 424 条",
           ["原始 539 条，去重后 424 条。",
            "每条有稳定身份，跨天去重；已报 7 天抑制避免旧闻重发。",
            "媒体补正文/改标题时修订号 +1，值得重新判定。"])

    detail(prs, "05", "03", "SCORING", "五轴双次评分：压住 LLM 打分的方差",
           ["让模型直接给一个 0-100 分，两次调用可能差 20 分。",
            "一旦分差大，门槛附近那批条目就在「进」和「不进」之间反复横跳，",
            "今天出刊、明天不出，读者会觉得这站不稳定。"],
           ["把「值不值得看」拆成五个可独立判断的轴：",
            "significance 重要性 / novelty 新颖度 / credibility 可信度 /",
            "resonance 传播力 / actionability 可操作性。",
            "每条按内容类型（模型发布、论文、融资…）用不同权重加权。",
            "关键：同一输入用不同 variant 独立问两次，两次必须拿到不同回执，",
            "再取稳（第 2 次分数偏离过大时以第 1 次为准）。",
            "模型不可用时自动退回关键词/时效打分，任何情况下都不阻断出刊。"],
           "210 条打分",
           ["其中 48 条过门槛，0 条失败。",
            "每条留下五轴数值 + 中文理由，前端直接展示「为什么选它」。",
            "模型不可用时自动退回关键词打分，不阻断出刊。"])

    detail(prs, "06", "04", "CLUSTERING", "事件聚簇：把 200 次模型调用压到 24 次",
           ["要判断「两篇报道是不是同一件事」，最直接的做法是两两送进模型。",
            "400 条就是 8 万对，成本不可接受，而且大部分对根本不相似，",
            "送进去纯属浪费。"],
           ["把粗排挡在模型前面：先用 IDF 加权的 token 重合算相似度，",
            "只把超过阈值的「够像」的对送进模型判定，其余直接跳过。",
            "模型只回答四类关系：SAME_OCCURRENCE / SAME_STORY /",
            "UNRELATED / ROUNDUP。",
            "判定结果落 event_pairs 表，同一对永不重复付费。",
            "低置信度的对再走一次复核，之后才做合并与热度计算。",
            "事件热度按独立参与方算（48h 窗口、24h 半衰期），不按篇数堆。"],
           "24 次判定",
           ["早期实测：215 条只需 24 次模型判定，聚出 9 个多篇事件。",
            "今日：73 对判定，聚出 15 个事件，合并 33 条重复报道。",
            "同一对落 event_pairs，永不重复付费。"])

    detail(prs, "07", "05", "EDITION", "规则成刊：同一批内容永远排出同一期",
           ["如果让模型决定「哪条上头条、哪条放快讯」，",
            "同一批内容换个抓取顺序就能排出两套版，",
            "既没法复盘，也没法解释给读者。"],
           ["成刊这一步完全不调模型，纯规则编排：",
            "头条 → 3 条看点 → 正文 → 快讯，按固定优先级依次填。",
            "两条硬约束：一件事只出一条（同事件只出代表稿），",
            "单一来源最多 2 条（防止某个源刷屏）。",
            "代表稿的选法：官方一手 > 有全文 > 高分 > 早发。",
            "模型只负责写导读，且要过防幻觉校验——职责分离。"],
           "零模型调用",
           ["出刊逻辑可复现、可解释、零成本。",
            "同一批 items 无论抓取顺序如何，arrange() 都产出同一期编号与版位。",
            "规则：一件事一条、单源最多 2 条。"])

    detail(prs, "08", "06", "GROUNDING", "防幻觉导读：模型写的每句话都要能在原文找到",
           ["导读由模型撰写，很容易写出「业内普遍认为」「据知情人士透露」，",
            "或者把不存在的数字、公司名说得很确定。",
            "这类内容一旦发出去，损害的是整个站的信誉。"],
           ["导读里出现的公司名与数字，必须能在原文中找到，",
            "否则整段丢弃（grounding 校验）。",
            "两步落实：① 提示词层面明确禁止无依据表述；",
            "② 代码层面逐条核对专名与数字是否落在原文语料里。",
            "信源自身的名称作为豁免项（「据 Latent Space 报道」是合法的），",
            "避免把正常导读误判成编造。",
            "同样规则用在周报/月报的综述段。"],
           "100% 校验",
           ["导读必须过 grounding 校验才发布，不达标整段丢弃。",
            "不达标不打补丁、不修修饰，直接弃用。",
            "任何情况下不让模型碰「出刊决策」。"])

    # 尾页
    s = new_slide(prs)
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(2.6))
    band.fill.solid()
    band.fill.fore_color.rgb = ACCENT
    band.line.fill.background()
    band.shadow.inherit = False
    text(s, Inches(0.9), Inches(0.85), Inches(11), Inches(0.6),
         "回顾：六个设计对应六个具体问题", 28, True, RGBColor(0xFF, 0xFF, 0xFF))
    pairs = [
        ("源不可比", "分层信源 + 按层过门槛"),
        ("重复出刊", "稳定身份 + 7 天抑制"),
        ("分数不稳", "五轴拆解 + 双次取稳"),
        ("成本失控", "粗排挡在模型前"),
        ("版面无据", "规则成刊，不调模型"),
        ("内容失真", "grounding 校验，不达标即弃"),
    ]
    for i, (prob, fix) in enumerate(pairs):
        y = Inches(2.95) + i * Inches(0.68)
        text(s, Inches(1.2), y, Inches(3.2), Inches(0.4), prob, 14, True, WARN)
        text(s, Inches(4.3), y, Inches(0.5), Inches(0.4), "→", 14, True, INK3)
        text(s, Inches(4.9), y, Inches(7.2), Inches(0.4), fix, 14, False, INK2)

    ok_z = s.shapes.add_textbox(Inches(0.9), Inches(7.0), Inches(11.5), Inches(0.3))
    tf = ok_z.text_frame
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "演示站  tiandihuang.github.io/get_information   ·   源码  github.com/TianDiHuAng/get_information"
    _set_font(r, 11, False, INK3)

    prs.save(out)
    print(f"已生成 {out}（{len(prs.slides)} 页）")


if __name__ == "__main__":
    build(r"E:\ai_project\Get_Information\信息雷达-技术路线.pptx")
