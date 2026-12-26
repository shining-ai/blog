"""図解用 PowerPoint 雛形 (diagram_template.pptx) を生成する。

使い方: python3 templates/make_template.py
配色・サイズ・保存方法は .claude/skills/slides のルールに従う。
実際の結果や写真を使う図は、同じ配色の figure.py で作る。
"""
import copy
import uuid
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Cm, Pt

# ---- 配色（slides スキルのカラールールの6色 + 文字用のグレー） ----
MAIN = RGBColor(0x01, 0x3C, 0xA6)       # メイン（ナビバーと同じ青）
SUB = RGBColor(0xBD, 0xE4, 0xFC)        # 補助（水色）
SUB_PALE = RGBColor(0xF3, 0xFA, 0xFE)   # 補助（ごく薄い水色）
OK = RGBColor(0x00, 0xB0, 0x50)         # 成功
NG = RGBColor(0xFF, 0x00, 0x00)         # 注意
ACCENT = RGBColor(0xEB, 0xA8, 0x1A)     # 強調
TEXT = RGBColor(0x33, 0x33, 0x33)       # 本文
GRAY = RGBColor(0x88, 0x88, 0x88)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Meiryo"
W, H = 59.14, 28.86          # cm（幅は固定。高さは図に合わせて変えてよい）
MARGIN = 1.5
MESSAGE_H = 2.7              # 上端の「伝えることを1行で」の帯
CONTENT_TOP = MESSAGE_H + 1.0  # 帯の下から図を置く
MESSAGE_SIZE = 30

THEME_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme'
DML_NS = 'http://schemas.openxmlformats.org/drawingml/2006/main'
THEME_COLORS = {
    'dk2': '013CA6', 'lt2': 'F3FAFE',
    'accent1': '013CA6', 'accent2': 'BDE4FC', 'accent3': 'F3FAFE',
    'accent4': 'EBA81A', 'accent5': '00B050', 'accent6': 'FF0000',
}


def save_pptx(prs, path):
    """保存とテーマカラー登録を一括で行う（slides スキル指定の関数）。"""
    prs.save(path)
    prs2 = Presentation(path)
    for master in prs2.slide_masters:
        theme_part = None
        for rel in master.part.rels.values():
            if rel.reltype == THEME_REL:
                theme_part = rel.target_part
                break
        if theme_part is None:
            continue
        root = etree.fromstring(theme_part.blob)
        clr_scheme = root.find(f'.//{{{DML_NS}}}clrScheme')
        if clr_scheme is None:
            continue
        for slot in clr_scheme:
            tag = slot.tag.split('}')[-1]
            if tag not in THEME_COLORS:
                continue
            for child in list(slot):
                slot.remove(child)
            srgb = etree.SubElement(slot, f'{{{DML_NS}}}srgbClr')
            srgb.set('val', THEME_COLORS[tag])
        theme_part.blob = etree.tostring(root, xml_declaration=True,
                                         encoding='UTF-8', standalone=True)
    prs2.save(path)


# ---- 共通ヘルパー ----
def set_font_xml(rpr):
    """defRPr / rPr に日本語・英字フォントを指定する。"""
    for tag in ('a:latin', 'a:ea', 'a:cs'):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set('typeface', FONT)


def style_text(tf, text, size, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
               anchor=MSO_ANCHOR.TOP):
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = FONT
        set_font_xml(r._r.get_or_add_rPr())


def box(slide, x, y, w, h, fill=None, line=None, text="", size=20,
        color=TEXT, bold=False, shape=MSO_SHAPE.RECTANGLE,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_w=2.25):
    shp = slide.shapes.add_shape(shape, Cm(x), Cm(y), Cm(w), Cm(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = 0.12
    tf = shp.text_frame
    for side in ('margin_left', 'margin_right'):
        setattr(tf, side, Cm(0.6))
    if text:
        style_text(tf, text, size, color, bold, align, anchor)
    return shp


def label(slide, x, y, w, h, text, size=20, color=TEXT, bold=False,
          align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    style_text(tb.text_frame, text, size, color, bold, align, anchor)
    return tb


def arrow(slide, x1, y1, x2, y2, color=MAIN, width=4, head=True, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Cm(x1), Cm(y1),
                                   Cm(x2), Cm(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    if not head:
        return c
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn('a:tailEnd'))
    tail.set('type', 'triangle')
    tail.set('w', 'med')
    tail.set('len', 'med')
    return c


def new_slide(prs, name):
    """name はパターン名。図には出さず、スライドのノートとセクション名に入れる。"""
    layout = prs.slide_layouts.get_by_name("Title Only")
    s = prs.slides.add_slide(layout)
    s.notes_slide.notes_text_frame.text = name
    return s


def summary(slide, text):
    """上端の帯に、この図で伝えることを1行で書く（1画像 = 1メッセージ）。"""
    slide.shapes.title.text = text


def add_sections(prs):
    """パターン名のセクションを付け、スライド一覧で探せるようにする。"""
    ns = 'http://schemas.microsoft.com/office/powerpoint/2010/main'
    root = prs.part._element
    ext_lst = root.find(qn('p:extLst'))
    if ext_lst is None:
        ext_lst = etree.SubElement(root, qn('p:extLst'))
    uri = '{521415D9-36F7-43E2-AB2F-B90AF26B5E84}'
    for old in ext_lst.findall(qn('p:ext')):         # 作り直すときに二重にしない
        if old.get('uri') == uri:
            ext_lst.remove(old)
    ext = etree.SubElement(ext_lst, qn('p:ext'))
    ext.set('uri', uri)
    sec_lst = etree.SubElement(ext, f'{{{ns}}}sectionLst', nsmap={'p14': ns})
    for slide, sld_id in zip(prs.slides, prs.slides._sldIdLst):
        sec = etree.SubElement(sec_lst, f'{{{ns}}}section')
        sec.set('name', slide.notes_slide.notes_text_frame.text)
        sec.set('id', '{%s}' % str(uuid.uuid5(uuid.NAMESPACE_URL, sec.get('name'))).upper())
        ids = etree.SubElement(sec, f'{{{ns}}}sldIdLst')
        etree.SubElement(ids, f'{{{ns}}}sldId').set('id', str(sld_id.id))


# ---- スライドマスターの設定 ----
def setup_master(prs):
    prs.slide_width = Cm(W)
    prs.slide_height = Cm(H)
    master = prs.slide_masters[0]

    # 背景を白に固定
    master.background.fill.solid()
    master.background.fill.fore_color.rgb = WHITE

    # 上端の淡い帯を一時スライドで作りマスターへ移植。記事の青い見出しと重なって
    # 見えるので、青いタイトル帯は付けない
    tmp = prs.slides.add_slide(prs.slide_layouts.get_by_name("Blank"))
    band = tmp.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Cm(W), Cm(MESSAGE_H))
    band.fill.solid()
    band.fill.fore_color.rgb = SUB_PALE
    band.line.fill.background()
    band.shadow.inherit = False
    band.name = "MessageBand"
    sp_tree = master.shapes._spTree
    sp_tree.insert(2, copy.deepcopy(band._element))   # 背面（プレースホルダーより前）
    # 一時スライドを削除
    sld_id = prs.slides._sldIdLst[-1]
    prs.part.drop_rel(sld_id.rId)
    prs.slides._sldIdLst.remove(sld_id)

    # タイトルプレースホルダーを帯の中へ（1行のメッセージ欄として使う）
    for ph in master.placeholders:
        t = ph.placeholder_format.type
        if t == 1:  # TITLE
            ph.left, ph.top = Cm(MARGIN), Cm(0)
            ph.width, ph.height = Cm(W - MARGIN * 2), Cm(MESSAGE_H)
            ph.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        elif t == 2:  # BODY
            ph.left, ph.top = Cm(MARGIN), Cm(CONTENT_TOP)
            ph.width, ph.height = Cm(W - MARGIN * 2), Cm(H - CONTENT_TOP - MARGIN)

    # テキストスタイル（メッセージ: 30pt 左寄せ / 本文: 24pt）
    tx = master._element.find(qn('p:txStyles'))
    specs = {
        'p:titleStyle': (MESSAGE_SIZE * 100, '333333', False),
        'p:bodyStyle': (2400, '333333', False),
        'p:otherStyle': (2000, '333333', False),
    }
    for tag, (sz, clr, bold) in specs.items():
        style = tx.find(qn(tag))
        for lvl in style:
            if not lvl.tag.endswith('pPr'):
                continue
            if tag == 'p:titleStyle':
                lvl.set('algn', 'l')
            rpr = lvl.find(qn('a:defRPr'))
            if rpr is None:
                rpr = etree.SubElement(lvl, qn('a:defRPr'))
            if lvl.tag == qn('a:lvl1pPr'):
                rpr.set('sz', str(sz))
            rpr.set('b', '1' if bold else '0')
            for c in rpr.findall(qn('a:solidFill')):
                rpr.remove(c)
            fill = etree.Element(qn('a:solidFill'))
            etree.SubElement(fill, qn('a:srgbClr')).set('val', clr)
            rpr.insert(0, fill)
            set_font_xml(rpr)

    # テキストボックス既定フォント（presentation.xml の defaultTextStyle）
    dts = prs.part._element.find(qn('p:defaultTextStyle'))
    for lvl in dts:
        rpr = lvl.find(qn('a:defRPr'))
        if rpr is not None:
            set_font_xml(rpr)

    # レイアウト側の位置上書きを消してマスターの位置を継承させる
    for layout in prs.slide_layouts:
        for ph in layout.placeholders:
            if ph.placeholder_format.type == 1:
                xfrm = ph._element.spPr.find(qn('a:xfrm'))
                if xfrm is not None:
                    ph._element.spPr.remove(xfrm)


# ---- サンプルスライド ----
def slide_guide(prs):
    s = new_slide(prs, "使い方とカラーパレット")
    summary(s, "使い方とカラーパレット（このスライドは削除して使う）")
    colors = [
        (MAIN, "メイン", "#013CA6", WHITE),
        (SUB, "補助", "#BDE4FC", TEXT),
        (SUB_PALE, "補助(淡)", "#F3FAFE", TEXT),
        (OK, "成功", "#00B050", WHITE),
        (NG, "注意", "#FF0000", WHITE),
        (ACCENT, "強調", "#EBA81A", WHITE),
    ]
    n = len(colors)
    gap = 0.8
    cw = (W - MARGIN * 2 - gap * (n - 1)) / n
    for i, (rgb, name, hexv, fg) in enumerate(colors):
        x = MARGIN + i * (cw + gap)
        box(s, x, CONTENT_TOP + 0.3, cw, 5.0, fill=rgb, line=SUB, text=name,
            size=24, color=fg, bold=True, line_w=1)
        label(s, x, CONTENT_TOP + 5.5, cw, 1.5, hexv, size=20, color=TEXT,
              align=PP_ALIGN.CENTER)
    rules = (
        "● 幅は 59.14cm 固定。高さは図に合わせて詰める。背景は白\n"
        "● 1画像 = 1メッセージ。上端の淡い帯に、伝えることを1行で書く（青いタイトル帯は付けない）\n"
        "● 文字サイズ: 上端の1行 30pt / 見出し 24〜32pt / 本文 20pt 以上\n"
        "● 色はメインの青を中心に。成功=緑、注意=赤、強調=黄は「ここだけ」に使う\n"
        "● 流れは左→右。線を交差させない。手順は STEP 形式\n"
        "● 説明用に選んだ数（「4つの候補」など）は、処理の一部だと誤解されるので書かない\n"
        "● テーマカラーにも登録済み（色の選択パレットの上段から選べる）"
    )
    box(s, MARGIN, CONTENT_TOP + 7.8, W - MARGIN * 2, 15.8, fill=SUB_PALE,
        line=SUB, text=rules, size=24, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.MIDDLE, line_w=1.5)


def triangle(slide, cx, cy, size=2.8):
    """右向きの三角（図と図のつなぎ）。cx, cy は中心、size は高さ。"""
    # 上向きの三角形を90度回すので、置くときの幅と高さは回転後と逆になる
    t = box(slide, cx - size / 2, cy - size * 0.27, size, size * 0.54,
            fill=MAIN, shape=MSO_SHAPE.ISOSCELES_TRIANGLE)
    t.rotation = 90
    return t


def slide_pair(prs):
    s = new_slide(prs, "基本形1: 入力 → 結果")
    summary(s, "ここに1行で要点を書く。例: 画像から、見分ける手がかりを取り出す")
    pw, hh, foot_h = 26.4, 2.2, 2.6
    ph = H - CONTENT_TOP - hh - foot_h - 1.0
    for x, head, text in [(MARGIN, "入力（処理の前）", "処理の前の画像や図"),
                          (W - MARGIN - pw, "結果（処理の後）",
                           "実際に動かした結果の画像や図")]:
        box(s, x, CONTENT_TOP, pw, hh, fill=MAIN, text=head, size=32,
            color=WHITE, bold=True)
        box(s, x, CONTENT_TOP + hh, pw, ph, fill=SUB_PALE, line=SUB, text=text,
            size=24, color=GRAY, line_w=1.5)
    triangle(s, W / 2, CONTENT_TOP + hh + ph / 2)
    label(s, MARGIN, H - foot_h - 0.5, W - MARGIN * 2, foot_h,
          "見どころや補足を1行で書く", size=30, align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE)


def slide_overview(prs):
    s = new_slide(prs, "基本形2: 全体の流れ（6コマ）")
    summary(s, "ここに1行で要点を書く。例: 1枚の写真から、物体を見つけるまでの流れ")
    cw, gx, gy = 17.4, (W - MARGIN * 2 - 17.4 * 3) / 2, 0.6
    ch = (H - CONTENT_TOP - 0.8 - gy) / 2
    for i in range(6):
        x, y = MARGIN + (i % 3) * (cw + gx), CONTENT_TOP + (i // 3) * (ch + gy)
        box(s, x, y, cw, ch, fill=SUB_PALE)
        box(s, x, y, cw, 1.6, fill=MAIN if i else SUB, size=28, bold=True,
            text=f"{i}. 工程の名前" if i else "入力", color=WHITE if i else TEXT)
        box(s, x + 2.4, y + 1.6, cw - 4.8, ch - 1.6 - 3.4, fill=WHITE, line=SUB,
            text="途中の結果", size=20, color=GRAY, line_w=1)
        label(s, x, y + ch - 3.3, cw, 1.3, "やることを1行で", size=22, color=MAIN,
              bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        label(s, x, y + ch - 2.0, cw, 1.8, "図の見方を1〜2行で", size=20,
              align=PP_ALIGN.CENTER)
        if i % 3 < 2:
            triangle(s, x + cw + gx / 2, y + ch / 2, size=2.2)


def slide_cards(prs):
    s = new_slide(prs, "パターン1: 並列する概念（カード）")
    summary(s, "ここに1行で要点を書く。例: トランザクションが満たすべき3つの性質")
    n, gap = 3, 1.5
    cw = (W - MARGIN * 2 - gap * (n - 1)) / n
    ch = H - CONTENT_TOP - MARGIN
    heads = ["項目A", "項目B", "項目C"]
    for i, head in enumerate(heads):
        x = MARGIN + i * (cw + gap)
        box(s, x, CONTENT_TOP, cw, ch, fill=WHITE, line=SUB,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=2)
        box(s, x, CONTENT_TOP, cw, 3.2, fill=MAIN, text=head, size=28,
            color=WHITE, bold=True)
        label(s, x + 1.0, CONTENT_TOP + 4.2, cw - 2.0, ch - 5.0,
              "短い説明を2〜3行で書く。\n長文は記事本文へ。", size=22)


def slide_steps(prs):
    s = new_slide(prs, "パターン2: 手順（STEP 形式・左→右）")
    summary(s, "ここに1行で要点を書く。例: リクエストは4段階で処理される")
    n, gap = 4, 2.6
    cw = (W - MARGIN * 2 - gap * (n - 1)) / n
    y = CONTENT_TOP + 1.0
    for i in range(n):
        x = MARGIN + i * (cw + gap)
        highlight = (i == 2)
        box(s, x, y, cw, 2.2, fill=ACCENT if highlight else MAIN,
            text=f"STEP {i + 1}", size=24, color=WHITE, bold=True,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        box(s, x, y + 2.8, cw, 12.5, fill=SUB_PALE,
            line=ACCENT if highlight else SUB,
            text="処理の名前", size=28, bold=True,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=3 if highlight else 2)
        label(s, x, y + 16.0, cw, 4.0,
              "補足を1〜2行" if not highlight else "重要な STEP は\n強調色で示す",
              size=20, align=PP_ALIGN.CENTER,
              color=ACCENT if highlight else TEXT, bold=highlight)
        if i < n - 1:
            ax = x + cw + 0.4
            arrow(s, ax, y + 9.05, ax + gap - 0.8, y + 9.05)


def slide_compare(prs):
    s = new_slide(prs, "パターン3: 比較（NG / OK）")
    summary(s, "ここに1行で要点を書く。例: インデックスを使うと全件走査を避けられる")
    gap = 4.0
    cw = (W - MARGIN * 2 - gap) / 2
    ch = H - CONTENT_TOP - MARGIN
    for i, (col, head) in enumerate([(NG, "× NG: 改善前"), (OK, "○ OK: 改善後")]):
        x = MARGIN + i * (cw + gap)
        box(s, x, CONTENT_TOP, cw, ch, fill=WHITE, line=col,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=3)
        box(s, x, CONTENT_TOP, cw, 3.0, fill=col, text=head, size=28,
            color=WHITE, bold=True)
        box(s, x + 2.0, CONTENT_TOP + 4.5, cw - 4.0, ch - 9.5, fill=SUB_PALE,
            line=SUB, text="図をここに置く", size=24, color=GRAY,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.5)
        label(s, x + 2.0, CONTENT_TOP + ch - 4.3, cw - 4.0, 3.0,
              "違いを1行で", size=22, align=PP_ALIGN.CENTER, bold=True, color=col)
    arrow(s, MARGIN + cw + 0.6, CONTENT_TOP + ch / 2, MARGIN + cw + gap - 0.6,
          CONTENT_TOP + ch / 2, color=MAIN, width=6)


def slide_arch(prs):
    s = new_slide(prs, "パターン4: 構成図（コンポーネントと流れ）")
    summary(s, "ここに1行で要点を書く。例: キャッシュがDBへのアクセスを肩代わりする")
    bw, bh = 13.0, 6.0
    area_h = H - MARGIN - CONTENT_TOP
    cy = CONTENT_TOP + (area_h - (bh + 4.0 + 5.0)) / 2   # 図全体を上下中央に
    gap = (W - MARGIN * 2 - bw * 3) / 2
    xs = [MARGIN + i * (bw + gap) for i in range(3)]
    names = ["クライアント", "サーバー", "データベース"]
    for x, name in zip(xs, names):
        box(s, x, cy, bw, bh, fill=MAIN, text=name, size=28, color=WHITE,
            bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    for i in range(2):
        x1 = xs[i] + bw + 0.4
        x2 = xs[i + 1] - 0.4
        arrow(s, x1, cy + bh / 2, x2, cy + bh / 2)
        label(s, x1, cy + bh / 2 - 2.6, x2 - x1, 1.8,
              ["リクエスト", "SQL"][i], size=20, align=PP_ALIGN.CENTER)
    # 強調したい補助コンポーネント
    cx = xs[1]
    box(s, cx, cy + bh + 4.0, bw, 5.0, fill=SUB_PALE, line=ACCENT,
        text="キャッシュ", size=26, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        line_w=3)
    arrow(s, cx + bw / 2, cy + bh + 0.3, cx + bw / 2, cy + bh + 3.7, color=ACCENT)
    label(s, cx + bw + 0.8, cy + bh + 5.3, 20.0, 2.5,
          "← 注目させたい部分だけ強調色", size=22, color=ACCENT, bold=True)


AREA_H = H - MARGIN - CONTENT_TOP          # 図を置ける高さ
CX = W / 2                                 # 左右中央


def slide_layers(prs):
    s = new_slide(prs, "パターン5: レイヤー（積み上げ）")
    summary(s, "ここに1行で要点を書く。例: 上の層は下の層の機能だけを使う")
    names = ["アプリケーション層", "トランスポート層", "ネットワーク層", "リンク層"]
    n, gap = len(names), 0.8
    lh = (AREA_H - gap * (n - 1)) / n
    lw = 16.0
    for i, name in enumerate(names):
        y = CONTENT_TOP + i * (lh + gap)
        hl = (i == 1)
        box(s, MARGIN, y, lw, lh, fill=ACCENT if hl else MAIN, text=name,
            size=26, color=WHITE, bold=True)
        box(s, MARGIN + lw, y, W - MARGIN * 2 - lw, lh, fill=SUB_PALE,
            line=ACCENT if hl else SUB, text="この層の役割を1行で",
            size=22, align=PP_ALIGN.LEFT, line_w=3 if hl else 1.5)


def slide_table(prs):
    s = new_slide(prs, "パターン9: 表・マトリクス（観点ごとの比較）")
    summary(s, "ここに1行で要点を書く。例: 分離レベルが上がるほど起きる異常が減る")
    rows = [
        ["", "観点1", "観点2", "観点3"],
        ["手法A", "×", "×", "×"],
        ["手法B", "○", "×", "×"],
        ["手法C", "○", "○", "×"],
        ["手法D", "○", "○", "○"],
    ]
    nr, nc = len(rows), len(rows[0])
    tw, th = W - MARGIN * 2, AREA_H - 1.0
    gf = s.shapes.add_table(nr, nc, Cm(MARGIN), Cm(CONTENT_TOP), Cm(tw), Cm(th))
    tbl = gf.table
    tbl.columns[0].width = Cm(14.0)
    for j in range(1, nc):
        tbl.columns[j].width = Cm((tw - 14.0) / (nc - 1))
    for i in range(nr):
        tbl.rows[i].height = Cm(th / nr)
    hl_row = 3
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            if i == 0:
                cell.fill.fore_color.rgb = MAIN
                fg, bold = WHITE, True
            elif j == 0:
                cell.fill.fore_color.rgb = ACCENT if i == hl_row else SUB
                fg, bold = (WHITE if i == hl_row else TEXT), True
            else:
                cell.fill.fore_color.rgb = SUB_PALE if i % 2 == 0 else WHITE
                fg = OK if text == "○" else NG if text == "×" else TEXT
                bold = True
            cell.text_frame.text = ""
            style_text(cell.text_frame, text, 28 if j else 24, fg, bold,
                       PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE


def slide_array(prs):
    s = new_slide(prs, "パターン12: 配列・メモリ図（データ構造の中身）")
    summary(s, "ここに1行で要点を書く。例: 添字を使えば任意の要素へ直接アクセスできる")
    vals = ["3", "8", "1", "9", "4", "7", "2", "6"]
    n = len(vals)
    cw = 5.2
    x0 = CX - cw * n / 2 + 4.0                    # 左の「配列 a」の分だけ右へ
    y = CONTENT_TOP + AREA_H / 2 - cw / 2 + 1.0
    hl = 3
    label(s, x0 - 9.5, y, 8.5, cw, "配列 a", size=26, bold=True, color=MAIN,
          align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    for i, v in enumerate(vals):
        x = x0 + i * cw
        box(s, x, y, cw, cw, fill=ACCENT if i == hl else WHITE, line=MAIN,
            text=v, size=32, bold=True, color=WHITE if i == hl else TEXT,
            line_w=3)
        label(s, x, y + cw + 0.3, cw, 1.8, f"[{i}]", size=20, color=GRAY,
              align=PP_ALIGN.CENTER)
    px = x0 + hl * cw + cw / 2
    label(s, px - 5.0, y - 6.5, 10.0, 2.0, "a[3] を参照", size=24,
          color=ACCENT, bold=True, align=PP_ALIGN.CENTER)
    arrow(s, px, y - 4.2, px, y - 0.3, color=ACCENT, width=5)


def slide_graph(prs):
    s = new_slide(prs, "パターン14: グラフ（ノードとエッジ）")
    summary(s, "ここに1行で要点を書く。例: 重みの合計が最小になる経路を選ぶ")
    cy = CONTENT_TOP + AREA_H / 2
    nodes = {
        "A": (MARGIN + 5.0, cy),
        "B": (MARGIN + 19.0, cy - 7.0),
        "C": (MARGIN + 19.0, cy + 7.0),
        "D": (MARGIN + 37.0, cy - 7.0),
        "E": (MARGIN + 37.0, cy + 7.0),
        "F": (W - MARGIN - 5.0, cy),
    }
    edges = [("A", "B", 4), ("A", "C", 2), ("B", "C", 1), ("B", "D", 5),
             ("C", "E", 3), ("D", "F", 2), ("E", "F", 1), ("D", "E", 6)]
    path = {("A", "C"), ("C", "E"), ("E", "F")}   # 強調する経路
    for a, b, w in edges:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        hl = (a, b) in path
        arrow(s, x1, y1, x2, y2, color=ACCENT if hl else MAIN,
              width=7 if hl else 3, head=False)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        box(s, mx - 1.2, my - 1.2, 2.4, 2.4, fill=WHITE, text=str(w), size=22,
            bold=True, color=ACCENT if hl else TEXT, shape=MSO_SHAPE.OVAL)
    d = 4.4
    for name, (x, y) in nodes.items():
        on_path = name in {"A", "C", "E", "F"}
        box(s, x - d / 2, y - d / 2, d, d, fill=MAIN,
            line=ACCENT if on_path else None, text=name, size=28,
            color=WHITE, bold=True, shape=MSO_SHAPE.OVAL, line_w=5)


def set_alpha(shape, alpha):
    """塗りに透明度を付ける（alpha: 0〜100 の不透明度%）。"""
    clr = shape.fill._xPr.find(qn('a:solidFill')).find(qn('a:srgbClr'))
    etree.SubElement(clr, qn('a:alpha')).set('val', str(int(alpha * 1000)))


def slide_venn(prs):
    s = new_slide(prs, "パターン15: ベン図（集合の重なり）")
    summary(s, "ここに1行で要点を書く。例: 両方の性質を持つものだけが条件を満たす")
    d = AREA_H - 3.0
    off = d * 0.32
    cy = CONTENT_TOP + 2.5 + d / 2
    for i, sign in enumerate((-1, 1)):
        c = box(s, CX + sign * off - d / 2, cy - d / 2, d, d, fill=SUB,
                line=MAIN, shape=MSO_SHAPE.OVAL, line_w=3)
        set_alpha(c, 60)
        label(s, CX + sign * (off + d * 0.18) - 5.0, CONTENT_TOP - 0.3, 10.0, 2.4,
              ["集合A", "集合B"][i], size=28, color=MAIN, bold=True,
              align=PP_ALIGN.CENTER)
    for sign, text in ((-1, "Aだけ"), (1, "Bだけ")):
        label(s, CX + sign * (off + d * 0.24) - 5.0, cy - 1.5, 10.0, 3.0, text,
              size=26, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    label(s, CX - 4.5, cy - 1.5, 9.0, 3.0, "共通部分", size=28, color=ACCENT,
          bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


# =====================================================================
# 詳細版（情報量が多い場合）: 要素数を増やし、各要素に説明を付ける。
# 本文は 18pt を下限にする。
# =====================================================================
DETAIL_MIN = 18


def bullets(*lines):
    return "\n".join("・" + l for l in lines)


def detail_slide(prs, num, name, msg):
    s = new_slide(prs, f"パターン{num} 詳細版: {name}")
    summary(s, msg)
    return s


def simple_table(slide, x, y, w, h, rows, col_w, hl_rows=(), size=DETAIL_MIN,
                 color_fn=None):
    """見出し行つきの表。col_w は各列の幅(cm)。"""
    nr, nc = len(rows), len(rows[0])
    gf = slide.shapes.add_table(nr, nc, Cm(x), Cm(y), Cm(w), Cm(h))
    tbl = gf.table
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Cm(cw)
    for i in range(nr):
        tbl.rows[i].height = Cm(h / nr)
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            if i == 0:
                cell.fill.fore_color.rgb = MAIN
                fg, bold = WHITE, True
            elif i in hl_rows:
                cell.fill.fore_color.rgb = WHITE
                fg, bold = ACCENT, True
            else:
                cell.fill.fore_color.rgb = SUB_PALE if i % 2 == 0 else WHITE
                fg, bold = TEXT, (j == 0)
            if color_fn and i > 0:
                fg = color_fn(text, fg)
            cell.text_frame.text = ""
            cell.margin_left = cell.margin_right = Cm(0.4)
            style_text(cell.text_frame, text, size if i else size + 2, fg, bold,
                       PP_ALIGN.CENTER if j else PP_ALIGN.LEFT,
                       MSO_ANCHOR.MIDDLE)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    return tbl


def clip(cx, cy, hw, hh, tx, ty, pad=0.3):
    """箱 (中心 cx,cy / 半幅 hw,hh) の縁で、tx,ty へ向かう線の出発点を返す。"""
    dx, dy = tx - cx, ty - cy
    t = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    L = (dx * dx + dy * dy) ** 0.5
    return cx + dx * t + dx / L * pad, cy + dy * t + dy / L * pad


def d_cards(prs):
    s = detail_slide(prs, 1, "カード（8項目）",
                     "ここに1行で要点を書く。例: 主なデザインパターン8種の特徴")
    cols, rows, gap = 4, 2, 1.0
    cw = (W - MARGIN * 2 - gap * (cols - 1)) / cols
    ch = (AREA_H - gap * (rows - 1)) / rows
    for r in range(rows):
        for c in range(cols):
            k = r * cols + c
            x, y = MARGIN + c * (cw + gap), CONTENT_TOP + r * (ch + gap)
            hl = (k == 5)
            box(s, x, y, cw, ch, fill=WHITE, line=ACCENT if hl else SUB,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=3 if hl else 1.5)
            box(s, x, y, cw, 2.4, fill=ACCENT if hl else MAIN,
                text=f"項目{k + 1}", size=22, color=WHITE, bold=True)
            label(s, x + 0.5, y + 2.9, cw - 1.0, ch - 5.2,
                  bullets("特徴を短く", "使う場面", "注意点"), size=DETAIL_MIN)
            label(s, x + 0.5, y + ch - 2.2, cw - 1.0, 1.8, "例: 具体例を1つ",
                  size=DETAIL_MIN, color=MAIN, bold=True)


def d_steps(prs):
    s = detail_slide(prs, 2, "手順（6 STEP・説明つき）",
                     "ここに1行で要点を書く。例: ビルドからデプロイまでの6段階")
    n, gap = 6, 1.6
    cw = (W - MARGIN * 2 - gap * (n - 1)) / n
    y = CONTENT_TOP
    for i in range(n):
        x = MARGIN + i * (cw + gap)
        hl = (i == 3)
        col = ACCENT if hl else MAIN
        box(s, x, y, cw, 2.0, fill=col, text=f"STEP {i + 1}", size=20,
            color=WHITE, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        box(s, x, y + 2.5, cw, 3.2, fill=SUB_PALE, line=col, text="処理の名前",
            size=22, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            line_w=3 if hl else 1.5)
        if i < n - 1:
            arrow(s, x + cw + 0.2, y + 4.1, x + cw + gap - 0.2, y + 4.1, width=3)
        box(s, x, y + 6.3, cw, 12.0, fill=WHITE, line=SUB,
            text=bullets("やること1", "やること2", "やること3", "やること4"),
            size=DETAIL_MIN, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
            line_w=1.5)
        box(s, x, y + 18.9, cw, AREA_H - 18.9, fill=SUB_PALE,
            text="出力:\n成果物の名前", size=DETAIL_MIN, color=col, bold=True,
            align=PP_ALIGN.LEFT)


def d_arch(prs):
    s = detail_slide(prs, 4, "構成図（領域と番号つきの流れ）",
                     "ここに1行で要点を書く。例: 読み込みはキャッシュ、書き込みは主DBへ")
    zb = H - MARGIN - 3.6                  # 領域の下端（下に凡例）
    zones = [(MARGIN, 11.5, "利用者"), (15.0, 21.0, "アプリケーション層"),
             (38.5, W - MARGIN - 38.5, "データ層")]
    for x, w, name in zones:
        z = box(s, x, CONTENT_TOP, w, zb - CONTENT_TOP, line=MAIN,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=2)
        z.line.dash_style = MSO_LINE.DASH
        label(s, x + 0.6, CONTENT_TOP + 0.2, w - 1.2, 1.6, name, size=20,
              color=MAIN, bold=True)

    # 縦位置は図の上端（CONTENT_TOP）からの距離で書く
    def comp(x, y, w, h, text, hl=False, light=False):
        y += CONTENT_TOP
        box(s, x, y, w, h, fill=SUB_PALE if light else (ACCENT if hl else MAIN),
            line=SUB if light else None, text=text, size=20,
            color=TEXT if light else WHITE, bold=True,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        return (x, y, w, h)

    def num(x, y, n, hl=False):
        box(s, x - 0.9, y - 0.9, 1.8, 1.8, fill=WHITE, line=ACCENT if hl else MAIN,
            text=str(n), size=DETAIL_MIN, bold=True,
            color=ACCENT if hl else MAIN, shape=MSO_SHAPE.OVAL, line_w=2)

    br = comp(2.5, 3.4, 9.5, 4.0, "ブラウザ")
    sp = comp(2.5, 11.4, 9.5, 4.0, "スマホアプリ")
    lb = comp(17.0, 2.9, 5.5, 13.0, "負荷\n分散")
    a1 = comp(25.0, 2.4, 9.5, 4.5, "APサーバー1")
    a2 = comp(25.0, 11.9, 9.5, 4.5, "APサーバー2")
    ca = comp(41.0, 1.9, 14.0, 4.0, "キャッシュ", hl=True)
    db = comp(41.0, 8.9, 14.0, 4.0, "DB（主）")
    rp = comp(41.0, 15.9, 14.0, 3.0, "DB（複製）", light=True)
    flows = [  # (始点, 終点, 番号, 強調)
        ((12.3, 5.4), (16.7, 6.9), 1, False),
        ((12.3, 13.4), (16.7, 11.9), 1, False),
        ((22.8, 6.9), (24.7, 4.65), 2, False),
        ((22.8, 11.9), (24.7, 14.15), 2, False),
        ((34.8, 4.5), (40.7, 3.9), 3, True),
        ((34.8, 5.9), (40.7, 10.3), 4, False),
        ((34.8, 14.1), (40.7, 11.9), 4, False),
        ((48.0, 13.2), (48.0, 15.6), 5, False),
    ]
    flows = [((x1, y1 + CONTENT_TOP), (x2, y2 + CONTENT_TOP), n, hl)
             for (x1, y1), (x2, y2), n, hl in flows]
    shown = set()
    for (x1, y1), (x2, y2), n, hl in flows:
        arrow(s, x1, y1, x2, y2, color=ACCENT if hl else MAIN, width=3)
    for (x1, y1), (x2, y2), n, hl in flows:
        if n in shown:
            continue
        shown.add(n)
        mx_, my_ = (x1 + x2) / 2, (y1 + y2) / 2
        if n == 5:
            mx_ += 1.8
        num(mx_, my_ - (1.2 if n in (1, 2) else 0), n, hl)
    legend = ("① HTTPS で要求　② サーバーへ振り分け　③ キャッシュを参照"
              "　④ 読み書き　⑤ 複製へ反映")
    box(s, MARGIN, zb + 0.6, W - MARGIN * 2, 2.8, fill=SUB_PALE, line=SUB,
        text=legend, size=20, align=PP_ALIGN.LEFT, line_w=1)


def d_sequence(prs):
    s = detail_slide(prs, 6, "シーケンス図（4者・繰り返しつき）",
                     "ここに1行で要点を書く。例: 認可コードをトークンに交換してからAPIを呼ぶ")
    actors = ["ユーザー", "クライアント", "認可サーバー", "APIサーバー"]
    aw, ah = 10.0, 2.6
    gap = (W - MARGIN * 2 - aw * 4) / 3
    centers = []
    for i, a in enumerate(actors):
        x = MARGIN + i * (aw + gap)
        box(s, x, CONTENT_TOP, aw, ah, fill=MAIN, text=a, size=22,
            color=WHITE, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        cx = x + aw / 2
        centers.append(cx)
        arrow(s, cx, CONTENT_TOP + ah, cx, H - MARGIN, color=GRAY, width=1.5,
              head=False, dash=True)
    msgs = [
        (0, 1, "① ログイン", False, False),
        (1, 2, "② 認可を要求", False, False),
        (2, 1, "③ 認可コード", True, False),
        (1, 2, "④ コードをトークンに交換", False, True),
        (2, 1, "⑤ アクセストークン", True, True),
        (1, 3, "⑥ API呼び出し（トークン付き）", False, False),
        (3, 1, "⑦ データ", True, False),
    ]
    top = CONTENT_TOP + ah + 2.2
    step = (H - MARGIN - 0.6 - top) / (len(msgs) - 1)
    ys = []
    for i, (a, b, text, ret, hl) in enumerate(msgs):
        y = top + i * step
        ys.append(y)
        col = ACCENT if hl else MAIN
        x1, x2 = centers[a], centers[b]
        pad = 0.25 if x2 > x1 else -0.25
        arrow(s, x1 + pad, y, x2 - pad, y, color=col, width=3, dash=ret)
        label(s, min(x1, x2), y - 1.75, abs(x2 - x1), 1.5, text,
              size=DETAIL_MIN, align=PP_ALIGN.CENTER,
              color=col if hl else TEXT, bold=hl)
    # ④⑤ を囲む枠（繰り返し・条件つきなど、まとまりを示す）
    fx1, fx2 = centers[1] - 4.0, centers[2] + 3.0
    fy1, fy2 = ys[3] - 2.3, ys[4] + 0.7
    f = box(s, fx1, fy1, fx2 - fx1, fy2 - fy1, line=ACCENT, line_w=2)
    f.line.dash_style = MSO_LINE.DASH
    box(s, fx2 + 0.3, fy1, 10.5, 1.6, fill=ACCENT, text="初回のみ（トークン取得）",
        size=DETAIL_MIN, color=WHITE, bold=True)   # 枠の右外に置いて文字と重ねない


def d_tree(prs):
    s = detail_slide(prs, 7, "ツリー（4段・分岐条件つき）",
                     "ここに1行で要点を書く。例: 3つの条件で8クラスに分かれる")
    levels = 4
    leaf_n = 2 ** (levels - 1)
    gap = 0.8
    lw = (W - MARGIN * 2 - gap * (leaf_n - 1)) / leaf_n
    bh = [3.0, 3.0, 3.0, 4.2]
    ys = [CONTENT_TOP + 0.2, CONTENT_TOP + 6.6, CONTENT_TOP + 13.0,
          CONTENT_TOP + 19.2]
    # 各段の箱の中心 x（葉から上へ平均を取る）
    xs = [[MARGIN + lw / 2 + i * (lw + gap) for i in range(leaf_n)]]
    for _ in range(levels - 1):
        prev = xs[0]
        xs.insert(0, [(prev[2 * i] + prev[2 * i + 1]) / 2
                      for i in range(len(prev) // 2)])
    path = [0, 1, 2, 5]                         # 各段で強調する箱の番号
    bw = [12.0, 11.0, 10.0, lw]
    for lv in range(levels - 1):
        for i, px in enumerate(xs[lv]):
            for k, cxv in enumerate((xs[lv + 1][2 * i], xs[lv + 1][2 * i + 1])):
                hl = path[lv] == i and path[lv + 1] == 2 * i + k
                y1, y2 = ys[lv] + bh[lv], ys[lv + 1]
                arrow(s, px, y1, cxv, y2, color=ACCENT if hl else MAIN,
                      width=4 if hl else 2, head=False)
                if lv < 2:
                    lx = (px + cxv) / 2 + (-3.4 if k == 0 else 0.4)
                    label(s, lx, (y1 + y2) / 2 - 0.9, 3.0, 1.6,
                          "Yes" if k == 0 else "No", size=DETAIL_MIN,
                          color=ACCENT if hl else MAIN, bold=True,
                          align=PP_ALIGN.RIGHT if k == 0 else PP_ALIGN.LEFT)
    names = [["条件1?"], ["条件2?", "条件3?"],
             ["条件4?", "条件5?", "条件6?", "条件7?"],
             [f"葉{i + 1}\nクラス{chr(65 + i)}" for i in range(leaf_n)]]
    for lv in range(levels):
        for i, cxv in enumerate(xs[lv]):
            hl = path[lv] == i
            leaf = (lv == levels - 1)
            box(s, cxv - bw[lv] / 2, ys[lv], bw[lv], bh[lv],
                fill=(SUB_PALE if leaf else MAIN),
                line=ACCENT if hl else (SUB if leaf else None),
                text=names[lv][i], size=DETAIL_MIN if leaf else 20,
                color=(ACCENT if hl else TEXT) if leaf else WHITE, bold=True,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=4 if hl else 1.5)


def d_state(prs):
    s = new_slide(prs, "パターン8: 状態遷移図（5状態・双方向の遷移）")
    summary(s, "ここに1行で要点を書く。例: プロセスは実行中と待機を行き来する")
    sw, sh_ = 10.0, 5.0
    ty, by = CONTENT_TOP + 2.0, CONTENT_TOP + 14.5
    tcy = ty + sh_ / 2
    st = {"新規": (5.0, ty), "実行可能": (19.0, ty), "実行中": (33.0, ty),
          "終了": (47.5, ty), "待機": (26.0, by)}
    box(s, MARGIN, tcy - 0.8, 1.6, 1.6, fill=MAIN, shape=MSO_SHAPE.OVAL)
    arrow(s, MARGIN + 1.8, tcy, 4.7, tcy)
    for name, (x, y) in st.items():
        hl = name == "待機"
        box(s, x, y, sw, sh_, fill=ACCENT if hl else MAIN, text=name, size=24,
            color=WHITE, bold=True, shape=MSO_SHAPE.OVAL)

    def tr(x1, y1, x2, y2, text, lx, ly, lw=7.0, align=PP_ALIGN.CENTER,
           hl=False):
        arrow(s, x1, y1, x2, y2, color=ACCENT if hl else MAIN, width=3)
        label(s, lx, ly, lw, 1.6, text, size=DETAIL_MIN, align=align,
              color=ACCENT if hl else TEXT, bold=hl)

    tr(15.2, tcy, 18.8, tcy, "生成", 13.5, tcy - 2.2)
    tr(29.0, tcy - 1.0, 33.0, tcy - 1.0, "割り当て", 27.5, tcy - 3.6)
    tr(33.0, tcy + 1.0, 29.0, tcy + 1.0, "横取り", 27.5, tcy + 1.3)
    tr(43.2, tcy, 47.3, tcy, "終了", 41.8, tcy - 2.2)
    tr(36.5, ty + sh_ + 0.1, 34.0, by - 0.2, "I/O待ち", 35.8, (ty + sh_ + by) / 2 - 0.8,
       lw=6.0, align=PP_ALIGN.LEFT, hl=True)
    tr(28.0, by - 0.2, 25.5, ty + sh_ + 0.1, "I/O完了", 18.4, (ty + sh_ + by) / 2 - 0.8,
       lw=6.5, align=PP_ALIGN.RIGHT, hl=True)
    box(s, 40.0, by, W - MARGIN - 40.0, AREA_H - (by - CONTENT_TOP),
        fill=SUB_PALE, line=SUB,
        text=bullets("横取り: 持ち時間を使い切ると\n　CPU を返す",
                     "I/O待ち: ディスクや通信の\n　完了を待つ"),
        size=DETAIL_MIN, align=PP_ALIGN.LEFT, line_w=1)


def d_table(prs):
    s = detail_slide(prs, 9, "表・マトリクス（多観点・備考つき）",
                     "ここに1行で要点を書く。例: 用途に応じてソート手法を選ぶ")
    rows = [["手法", "平均計算量", "最悪計算量", "追加メモリ", "安定", "備考"],
            ["バブルソート", "O(n²)", "O(n²)", "O(1)", "○", "教育用"],
            ["挿入ソート", "O(n²)", "O(n²)", "O(1)", "○", "ほぼ整列済みに強い"],
            ["マージソート", "O(n log n)", "O(n log n)", "O(n)", "○", "外部ソートに使う"],
            ["クイックソート", "O(n log n)", "O(n²)", "O(log n)", "×", "実用上は最速"],
            ["ヒープソート", "O(n log n)", "O(n log n)", "O(1)", "×", "最悪でも O(n log n)"],
            ["計数ソート", "O(n + k)", "O(n + k)", "O(k)", "○", "値の範囲が狭いとき"]]
    tw = W - MARGIN * 2
    cw = [10.0, 8.5, 8.5, 7.5, 4.5]
    cw.append(tw - sum(cw))
    th = AREA_H - 2.4

    def col(text, fg):
        return OK if text == "○" else NG if text == "×" else fg
    simple_table(s, MARGIN, CONTENT_TOP, tw, th, rows, cw, hl_rows=(4,),
                 color_fn=col)
    label(s, MARGIN, CONTENT_TOP + th + 0.4, tw, 1.8,
          "○: 安定（同じ値の順序を保つ）　×: 不安定　n: 要素数　k: 値の範囲",
          size=DETAIL_MIN, color=GRAY)


def d_nest(prs):
    s = new_slide(prs, "パターン10: 包含（4段の入れ子）")
    summary(s, "ここに1行で要点を書く。例: 公開サブネットだけがインターネットと通信できる")
    # 外部
    ix, iw = MARGIN, 7.0
    rx = ix + iw + 2.5
    rw, rh = W - MARGIN - rx, AREA_H
    box(s, rx, CONTENT_TOP, rw, rh, line=GRAY, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        line_w=2)
    label(s, rx + 0.6, CONTENT_TOP + 0.2, 20.0, 1.6, "リージョン", size=20,
          color=GRAY, bold=True)
    vx, vy = rx + 0.8, CONTENT_TOP + 2.0
    vw, vh = rw - 1.6, rh - 2.8
    box(s, vx, vy, vw, vh, line=MAIN, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        line_w=3)
    label(s, vx + 0.6, vy + 0.2, 20.0, 1.6, "VPC（10.0.0.0/16）", size=20,
          color=MAIN, bold=True)
    gap = 1.0
    aw = (vw - 1.6 - gap) / 2
    ay, ah = vy + 2.0, vh - 2.8
    for a in range(2):
        ax = vx + 0.8 + a * (aw + gap)
        z = box(s, ax, ay, aw, ah, line=MAIN, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                line_w=1.5)
        z.line.dash_style = MSO_LINE.DASH
        label(s, ax + 0.5, ay + 0.1, aw - 1.0, 1.5, f"アベイラビリティゾーン{a + 1}",
              size=DETAIL_MIN, color=MAIN, bold=True)
        sh2 = (ah - 2.0 - 0.8 - 0.6) / 2
        for k, (sname, fill_hl) in enumerate((("公開サブネット", True),
                                              ("非公開サブネット", False))):
            sy = ay + 1.8 + k * (sh2 + 0.6)
            box(s, ax + 0.6, sy, aw - 1.2, sh2, fill=SUB_PALE, line=SUB,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.5)
            label(s, ax + 1.0, sy + 0.1, aw - 2.0, 1.5, sname, size=DETAIL_MIN,
                  bold=True)
            ew = (aw - 1.2 - 1.2 - 0.8) / 2
            elems = (["Webサーバー", "NAT"] if k == 0 else ["APサーバー", "DB"])
            for e, ename in enumerate(elems):
                hl = (k == 0 and e == 0 and a == 0)
                box(s, ax + 1.2 + e * (ew + 0.8), sy + 1.8, ew, sh2 - 2.4,
                    fill=ACCENT if hl else MAIN, text=ename, size=DETAIL_MIN,
                    color=WHITE, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    # インターネット → 公開サブネット
    iy = CONTENT_TOP + 7.0
    box(s, ix, iy, iw, 4.0, fill=WHITE, line=MAIN, text="インター\nネット",
        size=20, color=MAIN, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        line_w=2)
    arrow(s, ix + iw + 0.2, iy + 2.0, vx + 0.8 + 1.0, iy + 2.0, color=ACCENT,
          width=4)


def d_timeline(prs):
    s = new_slide(prs, "パターン11: タイムライン（複数レーン・期間つき）")
    summary(s, "ここに1行で要点を書く。例: Bは Aがコミットするまでロックを待つ")
    lx, lw_ = MARGIN, 10.0
    x0, x1 = lx + lw_ + 1.5, W - MARGIN
    ticks = 6
    tx = [x0 + (x1 - x0) * i / (ticks - 1) for i in range(ticks)]
    ay = CONTENT_TOP + 1.2
    arrow(s, x0 - 0.5, ay, x1, ay, width=3)
    lanes = ["トランザクションA", "トランザクションB", "行Xの値"]
    ly0, lh, lg = CONTENT_TOP + 3.0, 6.0, 0.7
    for i, t in enumerate(tx):
        label(s, min(t - 2.0, W - 4.2), CONTENT_TOP - 0.6, 4.0, 1.5, f"t{i + 1}", size=DETAIL_MIN,
              color=MAIN, bold=True, align=PP_ALIGN.CENTER)
        arrow(s, t, ay, t, ly0 + 3 * lh + 2 * lg, color=SUB, width=1.5,
              head=False, dash=True)
    for k, name in enumerate(lanes):
        y = ly0 + k * (lh + lg)
        box(s, lx, y, lw_, lh, fill=MAIN, text=name, size=20, color=WHITE,
            bold=True)
        box(s, lx + lw_, y, x1 - lx - lw_, lh, fill=SUB_PALE, line=SUB,
            line_w=1)

    def span(lane, a, b, text, fill=None, line=None, fg=WHITE, dash=False):
        y = ly0 + lane * (lh + lg) + 1.2
        shp = box(s, tx[a], y, tx[b] - tx[a], lh - 2.4, fill=fill, line=line,
                  text=text, size=DETAIL_MIN, color=fg, bold=True,
                  shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=2.5)
        if dash:
            shp.line.dash_style = MSO_LINE.DASH

    span(0, 0, 3, "行Xをロック → 更新 → コミット", fill=MAIN)
    span(1, 1, 3, "ロック待ち", fill=WHITE, line=ACCENT, fg=ACCENT, dash=True)
    span(1, 3, 5, "ロック取得 → 更新", fill=MAIN)
    span(2, 0, 2, "100", fill=WHITE, line=MAIN, fg=MAIN)
    span(2, 2, 4, "150（Aが更新）", fill=WHITE, line=MAIN, fg=MAIN)
    span(2, 4, 5, "180", fill=WHITE, line=ACCENT, fg=ACCENT)


def d_array(prs):
    s = detail_slide(prs, 12, "配列・メモリ図（ハッシュ表とチェイン）",
                     "ここに1行で要点を書く。例: 衝突したキーはリストでつないで格納する")
    n = 8
    bx, bw = 22.0, 4.0
    ch = (AREA_H - 1.7) / n
    by0 = CONTENT_TOP + 1.2
    hl = 3
    for i in range(n):
        y = by0 + i * ch
        box(s, bx, y, bw, ch, fill=ACCENT if i == hl else WHITE, line=MAIN,
            text=str(i), size=20, bold=True,
            color=WHITE if i == hl else GRAY, line_w=2.5)
    label(s, bx - 1.0, CONTENT_TOP - 0.6, bw + 2.0, 1.7, "バケット", size=DETAIL_MIN,
          color=MAIN, bold=True, align=PP_ALIGN.CENTER)
    chains = {0: ["cat"], 3: ["apple", "melon", "kiwi"], 5: ["dog", "lion"],
              6: ["pear"]}
    nw, ngap = 7.0, 2.2
    for i, keys in chains.items():
        y = by0 + i * ch
        prev_x = bx + bw
        for j, k in enumerate(keys):
            x = bx + bw + ngap + j * (nw + ngap)
            found = (i == hl and j == 1)
            arrow(s, prev_x + 0.1, y + ch / 2, x - 0.15, y + ch / 2,
                  color=ACCENT if i == hl and j <= 1 else MAIN, width=2.5)
            box(s, x, y + 0.25, nw, ch - 0.5, fill=ACCENT if found else SUB_PALE,
                line=ACCENT if i == hl else SUB, text=k, size=DETAIL_MIN,
                bold=True, color=WHITE if found else TEXT,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=2)
            prev_x = x + nw
    y3 = by0 + hl * ch + ch / 2
    box(s, MARGIN, y3 - 2.0, 7.5, 4.0, fill=WHITE, line=MAIN,
        text="キー\n\"melon\"", size=20, bold=True, color=MAIN,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=2)
    arrow(s, MARGIN + 7.7, y3, 11.8, y3, width=3)
    box(s, 12.0, y3 - 2.0, 7.5, 4.0, fill=MAIN, text="hash()\n→ 3", size=20,
        color=WHITE, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    arrow(s, 19.7, y3, bx - 0.15, y3, color=ACCENT, width=3)
    box(s, MARGIN, by0 + 6 * ch, 19.0, 2 * ch, fill=SUB_PALE, line=SUB,
        text=bullets("ハッシュ値でバケットを決める", "同じバケットは先頭から順にたどる"),
        size=DETAIL_MIN, align=PP_ALIGN.LEFT, line_w=1)


def d_cycle(prs):
    import math
    s = detail_slide(prs, 13, "サイクル（6段階・説明つき）",
                     "ここに1行で要点を書く。例: 学習の1周は6つの処理でできている")
    cy = CONTENT_TOP + AREA_H / 2
    rx, ry = 20.0, 8.6
    bw, bh = 14.0, 4.6
    names = ["データを読む", "予測する", "誤差を計算", "勾配を計算", "重みを更新",
             "評価する"]
    descs = ["ミニバッチ単位", "順伝播", "損失関数", "逆伝播", "最適化手法",
             "検証データで確認"]
    pts = []
    for i in range(6):
        a = math.radians(-90 + 60 * i)
        pts.append((CX + rx * math.cos(a), cy + ry * math.sin(a)))
    for i in range(6):
        (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % 6]
        sx, sy = clip(xa, ya, bw / 2, bh / 2, xb, yb)
        ex, ey = clip(xb, yb, bw / 2, bh / 2, xa, ya)
        arrow(s, sx, sy, ex, ey, width=3)
    for i, (x, y) in enumerate(pts):
        hl = (i == 3)
        b = box(s, x - bw / 2, y - bh / 2, bw, bh, fill=ACCENT if hl else MAIN,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        style_text(b.text_frame, f"{'①②③④⑤⑥'[i]} {names[i]}", 22, WHITE, True,
                   PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        p = b.text_frame.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = descs[i]
        r.font.size = Pt(DETAIL_MIN)
        r.font.color.rgb = WHITE
        r.font.name = FONT
        set_font_xml(r._r.get_or_add_rPr())
    box(s, CX - 7.0, cy - 2.5, 14.0, 5.0, fill=SUB_PALE, line=SUB,
        text="1周 = 1ステップ\n損失が下がるまで繰り返す", size=20, color=MAIN,
        bold=True, shape=MSO_SHAPE.OVAL, line_w=1.5)


def d_graph(prs):
    s = detail_slide(prs, 14, "グラフ（8ノード・計算結果の表つき）",
                     "ここに1行で要点を書く。例: ダイクストラ法でAから各ノードへの最短距離を求める")
    c = CONTENT_TOP + AREA_H / 2
    nodes = {"A": (4.0, c), "B": (13.0, c - 8.0), "C": (13.0, c),
             "D": (13.0, c + 8.0), "E": (24.0, c - 8.0), "F": (24.0, c + 8.0),
             "G": (34.5, c), "H": (34.5, c - 8.0)}
    edges = [("A", "B", 4), ("A", "C", 2), ("A", "D", 5), ("B", "C", 1),
             ("C", "D", 2), ("B", "E", 3), ("C", "E", 6), ("C", "F", 7),
             ("D", "F", 3), ("E", "F", 2), ("E", "G", 4), ("F", "G", 1),
             ("E", "H", 2), ("H", "G", 5)]
    # 最短距離を実際に計算して、表と強調経路をそろえる
    adj = {k: [] for k in nodes}
    for a, b, w in edges:
        adj[a].append((b, w))
        adj[b].append((a, w))
    dist = {k: float("inf") for k in nodes}
    prev = {k: None for k in nodes}
    dist["A"] = 0
    todo = set(nodes)
    while todo:
        u = min(todo, key=lambda k: dist[k])
        todo.remove(u)
        for v, w in adj[u]:
            if dist[u] + w < dist[v]:
                dist[v], prev[v] = dist[u] + w, u
    goal = "G"
    path = set()
    v = goal
    while prev[v]:
        path.add(frozenset((v, prev[v])))
        v = prev[v]
    on_path = {n for e in path for n in e}
    for a, b, w in edges:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        hl = frozenset((a, b)) in path
        arrow(s, x1, y1, x2, y2, color=ACCENT if hl else MAIN,
              width=6 if hl else 2.5, head=False)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        box(s, mx - 1.0, my - 1.0, 2.0, 2.0, fill=WHITE, text=str(w),
            size=DETAIL_MIN, bold=True, color=ACCENT if hl else TEXT,
            shape=MSO_SHAPE.OVAL)
    d = 3.6
    for name, (x, y) in nodes.items():
        box(s, x - d / 2, y - d / 2, d, d, fill=MAIN,
            line=ACCENT if name in on_path else None, text=name, size=24,
            color=WHITE, bold=True, shape=MSO_SHAPE.OVAL, line_w=4)
    rows = [["ノード", "最短距離", "直前"]]
    rows += [[k, str(dist[k]), prev[k] or "-"] for k in nodes]
    tx = 39.5
    simple_table(s, tx, CONTENT_TOP, W - MARGIN - tx, AREA_H, rows,
                 [5.5, 6.84, 5.8],
                 hl_rows=tuple(i + 1 for i, k in enumerate(nodes) if k == goal))


def d_venn(prs):
    s = detail_slide(prs, 15, "ベン図（3集合・7領域）",
                     "ここに1行で要点を書く。例: 3つのスキルが重なる人材は少ない")
    d = 14.0
    r = d / 2
    c = CONTENT_TOP + 1.8 + 9.4 + 0.2
    vcx = MARGIN + 21.0
    centers = [(vcx - 4.2, c - 2.4), (vcx + 4.2, c - 2.4), (vcx, c + 4.85)]
    for (x, y) in centers:
        o = box(s, x - r, y - r, d, d, fill=SUB, line=MAIN,
                shape=MSO_SHAPE.OVAL, line_w=2.5)
        set_alpha(o, 45)
    set_labels = [("集合A", vcx - 4.2 - r - 6.5, c - 2.4 - r),
                  ("集合B", vcx + 4.2 + r + 0.5, c - 2.4 - r),
                  ("集合C", vcx + r + 0.5, c + 4.85 + r - 2.0)]
    for t, x, y in set_labels:
        label(s, x, y, 6.0, 2.0, t, size=24, color=MAIN, bold=True,
              align=PP_ALIGN.CENTER)
    regions = [("Aのみ", vcx - 7.6, c - 4.2), ("Bのみ", vcx + 7.6, c - 4.2),
               ("Cのみ", vcx, c + 8.6), ("A∩B", vcx, c - 5.4),
               ("A∩C", vcx - 5.0, c + 3.0), ("B∩C", vcx + 5.0, c + 3.0)]
    for t, x, y in regions:
        label(s, x - 3.0, y - 0.8, 6.0, 1.6, t, size=DETAIL_MIN, bold=True,
              align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    label(s, vcx - 3.0, c - 0.6, 6.0, 1.8, "全部", size=22, color=ACCENT,
          bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    lx = 42.0
    items = [("集合A", "条件Aを満たすもの"), ("集合B", "条件Bを満たすもの"),
             ("集合C", "条件Cを満たすもの"), ("全部", "3つすべてを満たすもの")]
    ih = (AREA_H - 0.6 * 3) / 4
    for i, (k, v) in enumerate(items):
        y = CONTENT_TOP + i * (ih + 0.6)
        hl = (k == "全部")
        box(s, lx, y, W - MARGIN - lx, ih, fill=SUB_PALE,
            line=ACCENT if hl else SUB, line_w=3 if hl else 1)
        label(s, lx + 0.6, y + 0.4, W - MARGIN - lx - 1.2, 1.8, k, size=22,
              color=ACCENT if hl else MAIN, bold=True)
        label(s, lx + 0.6, y + 2.3, W - MARGIN - lx - 1.2, ih - 2.6, v,
              size=DETAIL_MIN)


def d_funnel(prs):
    s = detail_slide(prs, 16, "ファネル（6段・件数と理由つき）",
                     "ここに1行で要点を書く。例: 前処理で半分以上のデータが除外される")
    steps = [("収集", 10000, "-"), ("形式チェック", 9200, "壊れたファイル"),
             ("欠損除去", 8000, "必須項目が空"), ("重複除去", 6500, "同じIDが複数"),
             ("外れ値除去", 5600, "範囲外の値"), ("学習に使用", 5000, "検証用に1割分割")]
    n = len(steps)
    hh, gap = 2.2, 0.4
    lh = (AREA_H - hh - gap * n) / n
    fcx = MARGIN + 13.0
    cols = [(28.5, 6.5, "件数"), (35.5, 6.0, "残存率"),
            (42.0, W - MARGIN - 42.0, "除外理由")]
    for x, w, t in cols:
        label(s, x, CONTENT_TOP, w, hh, t, size=20, color=MAIN, bold=True,
              align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    for i, (name, cnt, why) in enumerate(steps):
        w = 26.0 - (26.0 - 10.0) * i / (n - 1)
        y = CONTENT_TOP + hh + gap + i * (lh + gap)
        hl = (i == n - 1)
        box(s, fcx - w / 2, y, w, lh, fill=ACCENT if hl else MAIN, text=name,
            size=20, color=WHITE, bold=True)
        vals = [f"{cnt:,}", f"{cnt / steps[0][1]:.0%}", why]
        for (x, w2, _), v in zip(cols, vals):
            box(s, x, y, w2, lh, fill=SUB_PALE, line=ACCENT if hl else SUB,
                text=v, size=DETAIL_MIN, bold=(v != why),
                color=ACCENT if hl else TEXT,
                align=PP_ALIGN.LEFT if v == why else PP_ALIGN.CENTER,
                line_w=3 if hl else 1)



# =====================================================================
# 実践パターン: 本番の記事でそのまま使える密度・構成の図
# =====================================================================
def conclusion(slide, text, y=None):
    """図の下端に置く結論の帯（図全体から言えることを1文で）。"""
    h = 2.3
    y = H - MARGIN - h if y is None else y
    box(slide, MARGIN, y, W - MARGIN * 2, h, fill=MAIN, text=text, size=22,
        color=WHITE, bold=True, align=PP_ALIGN.LEFT)
    return y


def phase_matrix(s, phases, periods, goal, rows, hl_col=None, label_w=7.5,
                 top=None, bottom=None):
    """フェーズ（列）× 観点（行）の表。
    phases: 列見出し / periods: 列見出しの下の時期 / goal: 枠で囲む行
    rows: [(観点名, [各列の文]), ...]"""
    top = CONTENT_TOP if top is None else top
    bottom = H - MARGIN if bottom is None else bottom
    n = len(phases)
    gap = 0.4
    x0 = MARGIN + label_w + gap
    cw = (W - MARGIN - x0 - gap * (n - 1)) / n
    xs = [x0 + i * (cw + gap) for i in range(n)]
    ch_h, pd_h, goal_h = 2.0, 1.5, 2.6
    # 列見出し（矢印形）と時期
    for i, (x, ph, pd) in enumerate(zip(xs, phases, periods)):
        hl = (i == hl_col)
        box(s, x, top, cw, ch_h, fill=ACCENT if hl else MAIN,
            text=ph, size=20, color=WHITE, bold=True,
            shape=MSO_SHAPE.PENTAGON, align=PP_ALIGN.LEFT)
        box(s, x, top + ch_h + 0.3, cw, pd_h, fill=SUB, text=pd,
            size=DETAIL_MIN, bold=True, align=PP_ALIGN.LEFT)
    y = top + ch_h + 0.3 + pd_h + 0.4
    all_rows = [(goal[0], goal[1], True)] + [(r, v, False) for r, v in rows]
    rest = bottom - y - goal_h
    row_h = rest / len(rows)
    for k, (name, vals, is_goal) in enumerate(all_rows):
        h_ = goal_h if is_goal else row_h
        box(s, MARGIN, y + 0.15, label_w, h_ - 0.3, fill=SUB_PALE, text=name,
            size=DETAIL_MIN, bold=True, color=MAIN, align=PP_ALIGN.LEFT)
        for i, (x, v) in enumerate(zip(xs, vals)):
            hl = (i == hl_col)
            if is_goal:
                box(s, x, y + 0.15, cw, h_ - 0.3, fill=WHITE,
                    line=ACCENT if hl else MAIN, text=v, size=DETAIL_MIN,
                    bold=True, align=PP_ALIGN.LEFT, line_w=2 if hl else 1.25)
            else:
                label(s, x, y + 0.15, cw, h_ - 0.3, v, size=DETAIL_MIN,
                      anchor=MSO_ANCHOR.MIDDLE,
                      color=TEXT, bold=False)
        y += h_
        if k < len(all_rows) - 1:
            arrow(s, MARGIN, y, W - MARGIN, y, color=GRAY, width=1,
                  head=False, dash=True)


def p_phase(prs):
    s = new_slide(prs, "実践パターン1: フェーズ × 観点（ロードマップ表）")
    summary(s, "HTTP は約30年で5つの版を経て、通信の待ち時間を減らす方向に進化してきた")
    cy = conclusion(s, "HTTP の進化は「接続確立の待ち」と「前の応答による詰まり"
                       "（HOL ブロッキング）」を一段ずつ取り除いてきた歴史")
    phase_matrix(
        s,
        phases=["HTTP/0.9", "HTTP/1.0", "HTTP/1.1", "HTTP/2", "HTTP/3"],
        periods=["1991年", "1996年（RFC 1945）", "1997年（RFC 2068）",
                 "2015年（RFC 7540）", "2022年（RFC 9114）"],
        goal=("ねらい", ["文書を取得する", "多様なデータを送る", "接続を使い回す",
                        "1本の接続で並列化", "TCP の制約をなくす"]),
        rows=[
            ("主な変更", ["GET のみ\nHTML だけを返す", "ヘッダーと\nステータスコード",
                       "持続的接続を既定に\nHost ヘッダー必須", "バイナリフレーム\nストリーム多重化",
                       "QUIC（UDP上）\nTLS 1.3 を統合"]),
            ("接続", ["1往復で切断", "1往復で切断", "持続的接続", "1本を共有",
                    "QUIC 接続\n（移動しても継続）"]),
            ("多重化", ["なし", "なし", "なし（順番に処理）", "あり", "あり\n（ストリームが独立）"]),
            ("ヘッダー", ["なし", "テキスト", "テキスト", "HPACK で圧縮", "QPACK で圧縮"]),
            ("残った課題", ["画像などを\n送れない", "毎回の接続確立が\n遅い",
                        "前の応答待ちで\n詰まる", "パケット損失で\n全ストリームが停止",
                        "UDP を通さない\n環境がある"]),
        ],
        hl_col=4, bottom=cy - 0.5)


def hbar_chart(s, x, y, w, h, data, unit="", hl=0, fmt="{:,}"):
    """横棒グラフ（1系列・大きい順）。data: [(項目名, 値), ...]
    色は青1色、注目させたい1本だけ強調色。値は本文の色で棒の右に書く。"""
    n = len(data)
    name_w = w * 0.36
    val_w = 4.2
    bar_x = x + name_w + 0.3
    bar_wmax = w - name_w - 0.3 - val_w
    row = h / n
    bh = min(row * 0.55, 1.6)
    vmax = max(v for _, v in data)
    # 基準線（控えめなグレー）
    arrow(s, bar_x, y, bar_x, y + h, color=GRAY, width=1, head=False)
    for i, (name, v) in enumerate(data):
        cy = y + row * i + row / 2
        label(s, x, cy - 0.9, name_w, 1.8, name, size=DETAIL_MIN,
              align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
        bw = max(bar_wmax * v / vmax, 0.15)
        box(s, bar_x, cy - bh / 2, bw, bh, fill=ACCENT if i == hl else MAIN)
        label(s, bar_x + bw + 0.2, cy - 0.9, val_w, 1.8, fmt.format(v) + unit,
              size=DETAIL_MIN, bold=(i == hl), anchor=MSO_ANCHOR.MIDDLE)


def p_drilldown(prs):
    s = new_slide(prs, "実践パターン2: 結果 → 原因（グラフ入りカードをつなぐ）")
    summary(s, "API が遅い原因を、遅い入口 → 時間の内訳 → クエリの中身の順に絞り込む")
    cy = conclusion(s, "遅さの主因は /search の全件走査。検索条件の列にインデックスを"
                       "追加すれば大きく改善できる見込み")
    cards = [
        ("遅いエンドポイント", "応答時間（p95）",
         [("/search", 1200), ("/orders", 850), ("/users", 320), ("/health", 15)],
         "ms", "{:,}"),
        ("/search の時間の内訳", "処理時間に占める割合",
         [("DB クエリ", 78), ("シリアライズ", 12), ("アプリ処理", 7),
          ("ネットワーク", 3)], "%", "{}"),
        ("DB クエリの内訳", "実行計画の処理ごとの割合",
         [("全件走査", 64), ("ソート", 22), ("インデックス検索", 9),
          ("その他", 5)], "%", "{}"),
    ]
    n, ag = len(cards), 3.4                 # ag: カード間（▶ を置く幅）
    cw = (W - MARGIN * 2 - ag * (n - 1)) / n
    top, bottom = CONTENT_TOP, cy - 2.2
    for i, (title, sub, data, unit, fmt) in enumerate(cards):
        x = MARGIN + i * (cw + ag)
        box(s, x, top, cw, bottom - top, fill=WHITE, line=SUB,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.5)
        label(s, x + 0.6, top + 0.4, cw - 1.2, 2.0, title, size=24, color=MAIN,
              bold=True, align=PP_ALIGN.CENTER)
        box(s, x + cw / 2 - 6.0, top + 2.6, 12.0, 1.6, line=MAIN, text=sub,
            size=DETAIL_MIN, color=MAIN, bold=True,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.5)
        hbar_chart(s, x + 0.6, top + 5.0, cw - 1.2, bottom - top - 5.8, data,
                   unit=unit, fmt=fmt)
        if i < n - 1:                        # ▶▶ でつなぐ
            for k in range(2):
                tx = x + cw + 0.5 + k * 1.3
                # 上向きの三角形を90度回して右向きに（回転後は幅1.1・高さ1.4）
                t = box(s, tx, (top + bottom) / 2 - 0.55, 1.4, 1.1, fill=MAIN,
                        shape=MSO_SHAPE.ISOSCELES_TRIANGLE)
                t.rotation = 90
    label(s, MARGIN, bottom + 0.2, W - MARGIN * 2, 1.6,
          "※ 数値は説明のための例。実際の計測値に差し替えて使う", size=DETAIL_MIN,
          color=GRAY)


def lineage(s, years, lanes, nodes, edges, hl=(), top=None, bottom=None):
    """系統図: 横軸が年、縦が系統のレーン。手法の箱を矢印でつなぎ、分岐・合流を表す。
    nodes: {id: (表示名, レーン番号, 年, 段)}  段は None=レーン中央 / 0=上 / 1=下
    edges: [(元id, 先id, 種類, ラベル)]  種類は "dev"(発展) / "merge"(合流)
           / "branch"(分岐: 下へ降りてから右へ曲がる線。途中の箱を避ける)"""
    top = CONTENT_TOP if top is None else top
    bottom = H - MARGIN if bottom is None else bottom
    lab_w, axis_h, legend_h = 9.0, 1.8, 2.0
    x0 = MARGIN + lab_w + 0.4
    colw = (W - MARGIN - x0) / len(years)
    lane_top = top + axis_h
    lane_h = (bottom - legend_h - 0.4 - lane_top) / len(lanes)
    nw = colw - 0.5
    # 年の目盛りと縦の補助線
    for i, yr in enumerate(years):
        cx = x0 + colw * i + colw / 2
        label(s, cx - colw / 2, top, colw, axis_h, str(yr), size=20,
              color=MAIN, bold=True, align=PP_ALIGN.CENTER,
              anchor=MSO_ANCHOR.MIDDLE)
    # レーン
    for k, name in enumerate(lanes):
        y = lane_top + k * lane_h
        box(s, MARGIN, y + 0.1, lab_w, lane_h - 0.2, fill=MAIN, text=name,
            size=20, color=WHITE, bold=True)
        box(s, x0, y + 0.1, W - MARGIN - x0, lane_h - 0.2,
            fill=SUB_PALE if k % 2 == 0 else WHITE, line=SUB, line_w=0.75)
    for i in range(1, len(years)):
        x = x0 + colw * i
        arrow(s, x, lane_top, x, lane_top + lane_h * len(lanes), color=SUB,
              width=1, head=False, dash=True)

    def geom(nid):
        _, lane, yr, sub = nodes[nid]
        cx = x0 + colw * years.index(yr) + colw / 2
        y = lane_top + lane * lane_h
        if sub is None:
            nh = min(lane_h - 0.9, 3.0)
            cy = y + lane_h / 2
        else:
            nh = lane_h / 2 - 0.45
            cy = y + lane_h / 4 + (lane_h / 2 if sub else 0) + (0.1 if sub else -0.1)
        return cx, cy, nw / 2, nh / 2

    # 矢印を先に描き、箱を上に重ねる
    for a, b, kind, text in edges:
        ax_, ay, ahw, ahh = geom(a)
        bx_, by_, bhw, bhh = geom(b)
        if kind == "branch":
            arrow(s, ax_, ay + ahh, ax_, by_, width=2.5, head=False)
            arrow(s, ax_, by_, bx_ - bhw - 0.15, by_, width=2.5)
            if text:
                label(s, ax_ + 0.3, by_ - 1.8, bx_ - bhw - ax_ - 0.5, 1.6, text,
                      size=DETAIL_MIN, color=MAIN, bold=True)
            continue
        sx, sy = clip(ax_, ay, ahw, ahh, bx_, by_, pad=0.05)
        ex, ey = clip(bx_, by_, bhw, bhh, ax_, ay, pad=0.15)
        merge = (kind == "merge")
        arrow(s, sx, sy, ex, ey, color=ACCENT if merge else MAIN,
              width=3.5 if merge else 2.5, dash=merge)
        if text:
            mx, my = (sx + ex) / 2, (sy + ey) / 2
            label(s, mx + 0.2, my - 1.7, 6.0, 1.6, text, size=DETAIL_MIN,
                  color=MAIN, bold=True)
    for nid, (name, lane, yr, sub) in nodes.items():
        cx, cy, hw, hh = geom(nid)
        on = nid in hl
        nb = box(s, cx - hw, cy - hh, hw * 2, hh * 2,
                 fill=ACCENT if on else WHITE, line=ACCENT if on else MAIN,
                 text=name, size=DETAIL_MIN, bold=True,
                 color=WHITE if on else TEXT,
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=2)
        nb.text_frame.margin_top = nb.text_frame.margin_bottom = Cm(0.05)
    # 凡例
    ly = bottom - legend_h
    arrow(s, MARGIN, ly + 1.0, MARGIN + 3.0, ly + 1.0, color=MAIN, width=2.5)
    label(s, MARGIN + 3.3, ly + 0.2, 16.0, 1.6, "発展・分岐（元にした手法から）",
          size=DETAIL_MIN, anchor=MSO_ANCHOR.MIDDLE)
    arrow(s, MARGIN + 21.0, ly + 1.0, MARGIN + 24.0, ly + 1.0, color=ACCENT,
          width=3.5, dash=True)
    label(s, MARGIN + 24.3, ly + 0.2, 24.0, 1.6, "合流（別の系統の技術を取り込む）",
          size=DETAIL_MIN, anchor=MSO_ANCHOR.MIDDLE)


def p_lineage(prs):
    s = new_slide(prs, "実践パターン3: 系統図（技術の分岐と合流）")
    summary(s, "物体検出は Two-stage と One-stage に分かれて発展し、"
               "2020年に Transformer と合流して DETR が生まれた")
    lineage(
        s,
        years=list(range(2014, 2022)),
        lanes=["Two-stage", "共通の部品", "One-stage", "Transformer 系",
               "他分野・基盤"],
        nodes={
            "rcnn": ("R-CNN", 0, 2014, None),
            "fast": ("Fast R-CNN", 0, 2015, 0),
            "faster": ("Faster R-CNN", 0, 2015, 1),
            "mask": ("Mask R-CNN", 0, 2017, None),
            "fpn": ("FPN", 1, 2017, None),
            "ssd": ("SSD", 2, 2016, 0),
            "yolo": ("YOLO", 2, 2016, 1),
            "retina": ("RetinaNet", 2, 2017, 0),
            "yolo3": ("YOLOv3", 2, 2018, 1),
            "detr": ("DETR", 3, 2020, None),
            "ddetr": ("Deformable\nDETR", 3, 2021, None),
            "resnet": ("ResNet", 4, 2016, 0),
            "trans": ("Transformer", 4, 2017, 1),
        },
        edges=[
            ("rcnn", "fast", "dev", ""), ("fast", "faster", "dev", ""),
            ("faster", "mask", "dev", ""),
            ("rcnn", "yolo", "branch", "分岐: 1段で直接予測"),
            ("ssd", "retina", "dev", ""), ("yolo", "yolo3", "dev", ""),
            ("fpn", "mask", "merge", ""), ("fpn", "retina", "merge", ""),
            ("resnet", "detr", "merge", ""), ("trans", "detr", "merge", ""),
            ("detr", "ddetr", "dev", ""),
        ],
        hl=("detr",))



def slide_blank(prs):
    s = new_slide(prs, "白紙（自由に図を配置）")
    summary(s, "ここに1行で要点を書く")


def main():
    prs = Presentation()
    setup_master(prs)
    slide_guide(prs)
    slide_pair(prs)
    slide_overview(prs)
    # 基本版のすぐ後ろに詳細版（情報量が多い場合）を置く
    pairs = [
        (slide_cards, d_cards), (slide_steps, d_steps),
        (slide_compare, None), (slide_arch, d_arch),
        (slide_layers, None), (None, d_sequence),
        (None, d_tree), (None, d_state),
        (slide_table, d_table), (None, d_nest),
        (None, d_timeline), (slide_array, d_array),
        (None, d_cycle), (slide_graph, d_graph),
        (slide_venn, d_venn), (None, d_funnel),
    ]
    for simple, detail in pairs:
        for fn in (simple, detail):
            if fn is None:
                continue
            fn(prs)
            if simple is None:               # 基本版がないときは「詳細版」を外す
                t = prs.slides[-1].notes_slide.notes_text_frame
                t.text = t.text.replace(" 詳細版:", ":")
    p_phase(prs)
    p_drilldown(prs)
    p_lineage(prs)
    slide_blank(prs)
    add_sections(prs)
    out = Path(__file__).with_name("diagram_template.pptx")
    save_pptx(prs, str(out))
    print(f"saved: {out}")


if __name__ == "__main__":
    main()
