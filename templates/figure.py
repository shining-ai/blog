"""記事用の図を、画像（WebP）と編集用スライド（pptx）の両方に描く。

同じ指示から両方を描くので、内容がずれない。手本は
ml_navi/docs/applications/10_画像解析/_assets/object_detection_*.webp。

使い方（単位はすべて cm。必要なもの: python-pptx, Pillow）:

    from figure import Deck
    deck = Deck()
    fig = deck.figure("step1", "画像から、見分ける手がかりを取り出す")
    left, right = fig.pair(("入力画像", photo), ("特徴マップ", feature_map),
                           foot="明るいところほど反応が強い")
    right.frame((10, 20, 200, 180), "#FF5A36", tag="カップ")   # 画像の画素で指定
    deck.save("docs/…/_assets", "object_detection")
    # → object_detection_step1.webp と object_detection.pptx
"""
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Cm

import make_template as T

MAIN, SUB, SUB_PALE = "#013CA6", "#BDE4FC", "#F3FAFE"
OK, NG, ACCENT = "#00B050", "#FF0000", "#EBA81A"
TEXT, GRAY, WHITE = "#333333", "#888888", "#FFFFFF"
# 写真の上に重ねる枠の色（背景に埋もれず、互いに見分けられる組）
FRAME_COLORS = ["#FF5A36", "#1FA8FF", "#FFD400", "#FFFFFF"]

W, MARGIN = T.W, T.MARGIN
TOP = T.CONTENT_TOP
FONT_FILES = {False: "/mnt/c/Windows/Fonts/meiryo.ttc",
              True: "/mnt/c/Windows/Fonts/meiryob.ttc"}
SCALE = 2            # この倍率で描いてから縮め、文字と線をなめらかにする
_ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}


def _rgb(color):
    return RGBColor.from_string(color.lstrip("#"))


def _image(src):
    """パス・PIL 画像・numpy 配列のどれでも受け取る。"""
    if isinstance(src, (str, Path)):
        return Image.open(src).convert("RGB")
    if isinstance(src, Image.Image):
        return src.convert("RGB")
    return Image.fromarray(src).convert("RGB")


class Panel:
    """図の中に置いた1枚の画像。元の画像の画素の座標で枠を重ねられる。"""

    def __init__(self, fig, x, y, w, h, size):
        self.fig, self.x, self.y, self.w, self.h = fig, x, y, w, h
        self.size = size

    def _cm(self, box):
        iw, ih = self.size
        x1, y1, x2, y2 = (float(v) for v in box)
        x1, x2 = (min(max(v, 0), iw) * self.w / iw for v in (x1, x2))
        y1, y2 = (min(max(v, 0), ih) * self.h / ih for v in (y1, y2))
        return self.x + x1, self.y + y1, self.x + x2, self.y + y2

    def frame(self, box, color, tag=None, width=5, dash=False, tag_at="top",
              tag_size=24):
        """box は (左, 上, 右, 下)。tag_at は top（枠の上端の内側）か bottom。"""
        x1, y1, x2, y2 = self._cm(box)
        self.fig.box(x1, y1, x2 - x1, y2 - y1, line=color, line_w=width, dash=dash)
        if tag:
            w = self.fig.text_width(tag, tag_size, True) + 0.8
            h = tag_size / 72 * 2.54 * 1.7
            x = min(x1, self.x + self.w - w)      # 画像の右端からはみ出さない
            y = y1 if tag_at == "top" else y2 - h
            self.fig.box(x, y, w, h, fill=color)
            self.fig.text(x, y, w, h, tag, tag_size, bold=True,
                          color=WHITE if color == MAIN else TEXT, align="center")


class Figure:
    """1枚の図。box / text / image / line を画像とスライドの両方に描く。"""

    def __init__(self, deck, name, message, px_width):
        self.name, self.px_width, self.bottom = name, px_width, 0
        self.k = px_width * SCALE / W                      # cm → 描画時の px
        self.canvas = Image.new("RGB", (px_width * SCALE, round(60 * self.k)), WHITE)
        self.draw = ImageDraw.Draw(self.canvas)
        self._fits(message, T.MESSAGE_SIZE, False, W - MARGIN * 2)
        # 上端の1行。スライド側はマスターの帯とタイトル欄をそのまま使う
        self.slide = T.new_slide(deck.prs, name)
        T.summary(self.slide, message)
        self._rect(0, 0, W, T.MESSAGE_H, SUB_PALE)
        self._text(MARGIN, 0, W - MARGIN * 2, T.MESSAGE_H, message,
                   T.MESSAGE_SIZE, TEXT, False, "left")

    # ---- 文字の大きさ ----
    def _font(self, size, bold):
        return ImageFont.truetype(FONT_FILES[bold], round(size / 72 * 2.54 * self.k))

    def text_width(self, text, size, bold=False):
        """1行の幅（cm）。"""
        return self._font(size, bold).getlength(text) / self.k

    def _fits(self, text, size, bold, w):
        for line in text.split("\n"):
            if self.text_width(line, size, bold) > w:
                raise ValueError(f"文字が枠からはみ出す: 「{line}」 "
                                 f"{self.text_width(line, size, bold):.1f}cm > {w:.1f}cm")

    # ---- 画像側の描画 ----
    def _rect(self, x, y, w, h, fill=None, line=None, line_w=2, dash=False):
        k = self.k
        x1, y1, x2, y2 = (round(v * k) for v in (x, y, x + w, y + h))
        if fill:
            self.draw.rectangle((x1, y1, x2 - 1, y2 - 1), fill=fill)
        if line:
            lw = max(1, round(line_w / 72 * 2.54 * k))
            if dash:
                for a, b in [((x, y), (x + w, y)), ((x + w, y), (x + w, y + h)),
                             ((x + w, y + h), (x, y + h)), ((x, y + h), (x, y))]:
                    self._segment(a, b, line, lw, True)
            else:                                  # スライドと同じく線の中央を辺に合わせる
                o = lw // 2
                self.draw.rectangle((x1 - o, y1 - o, x2 + o, y2 + o), outline=line, width=lw)
        self.bottom = max(self.bottom, y + h)

    def _segment(self, a, b, color, lw, dash):
        k = self.k
        (x1, y1), (x2, y2) = ((p[0] * k, p[1] * k) for p in (a, b))
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        if not length:
            return
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        on, off = (lw * 4, lw * 3) if dash else (length, 0)
        t = 0
        while t < length:
            e = min(t + on, length)
            self.draw.line((x1 + ux * t, y1 + uy * t, x1 + ux * e, y1 + uy * e),
                           fill=color, width=lw)
            t += on + off

    def _text(self, x, y, w, h, text, size, color, bold, align):
        f, k = self._font(size, bold), self.k
        lines, lh = text.split("\n"), size / 72 * 2.54 * 1.5
        pad = 0.25
        tx = {"left": x + pad, "center": x + w / 2, "right": x + w - pad}[align]
        for i, line in enumerate(lines):
            cy = y + h / 2 + (i - (len(lines) - 1) / 2) * lh
            self.draw.text((tx * k, cy * k), line, font=f, fill=color,
                           anchor={"left": "l", "center": "m", "right": "r"}[align] + "m")
        self.bottom = max(self.bottom, y + h)

    # ---- 部品（画像とスライドの両方に描く） ----
    def box(self, x, y, w, h, fill=None, line=None, line_w=2, dash=False):
        self._rect(x, y, w, h, fill, line, line_w, dash)
        shp = T.box(self.slide, x, y, w, h, fill=_rgb(fill) if fill else None,
                    line=_rgb(line) if line else None, line_w=line_w)
        if dash:
            shp.line.dash_style = T.MSO_LINE.DASH
        return shp

    def text(self, x, y, w, h, text, size=22, color=TEXT, bold=False, align="left"):
        """枠 (x, y, w, h) の縦中央に書く。枠に入らないときは例外にする。"""
        self._fits(text, size, bold, w)
        self._text(x, y, w, h, text, size, color, bold, align)
        tb = T.label(self.slide, x, y, w, h, text, size, _rgb(color), bold,
                     _ALIGN[align], MSO_ANCHOR.MIDDLE)
        tf = tb.text_frame
        tf.word_wrap = False
        tf.margin_left = tf.margin_right = Cm(0.25)
        tf.margin_top = tf.margin_bottom = 0
        return tb

    def image(self, x, y, w, h, src):
        img = _image(src)
        k = self.k
        self.canvas.paste(img.resize((round((x + w) * k) - round(x * k),
                                      round((y + h) * k) - round(y * k)), Image.LANCZOS),
                          (round(x * k), round(y * k)))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=90)
        buf.seek(0)
        self.slide.shapes.add_picture(buf, Cm(x), Cm(y), Cm(w), Cm(h))
        self.bottom = max(self.bottom, y + h)
        return Panel(self, x, y, w, h, img.size)

    def line(self, points, color=MAIN, width=4, dash=False, head=True):
        """折れ線。head=True なら最後に矢じりを付ける。"""
        lw = max(1, round(width / 72 * 2.54 * self.k))
        for i, (a, b) in enumerate(zip(points, points[1:])):
            last = head and i == len(points) - 2
            end = b
            if last:
                d = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
                ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
                s = width / 72 * 2.54 * 3                    # 矢じりの長さ
                end = (b[0] - ux * s * 0.8, b[1] - uy * s * 0.8)
                back = (b[0] - ux * s, b[1] - uy * s)
                self._polygon([b, (back[0] - uy * s / 2, back[1] + ux * s / 2),
                               (back[0] + uy * s / 2, back[1] - ux * s / 2)], color)
            self._segment(a, end, color, lw, dash)
            T.arrow(self.slide, *a, *b, color=_rgb(color), width=width, head=last, dash=dash)
        self.bottom = max(self.bottom, *(p[1] for p in points))

    def _polygon(self, points, color):
        self.draw.polygon([(x * self.k, y * self.k) for x, y in points], fill=color)

    def triangle(self, cx, cy, size=2.8):
        """図と図をつなぐ右向きの三角。"""
        hw = size * 0.27
        self._polygon([(cx - hw, cy - size / 2), (cx + hw, cy), (cx - hw, cy + size / 2)], MAIN)
        T.triangle(self.slide, cx, cy, size)

    def foot(self, text, y=None, size=30):
        """図の下の補足（1行）。"""
        self.text(MARGIN, self.bottom + 0.4 if y is None else y, W - MARGIN * 2, 2.2,
                  text, size, align="center")

    # ---- よく使う形 ----
    def pair(self, left, right, foot=None, w=26.4):
        """基本形1: 入力 → 結果。left / right は (見出し, 画像)。
        画像が None のときは淡い面だけを置く（中身は box / text で描く）。"""
        ratio = [_image(p[1]).height / _image(p[1]).width for p in (left, right)
                 if p[1] is not None]
        h = w * (ratio[0] if ratio else 2 / 3)
        if any(abs(r - ratio[0]) > 0.01 for r in ratio):
            raise ValueError("左右の画像の縦横比をそろえてください")
        panels = []
        for x, (head, src) in ((MARGIN, left), (W - MARGIN - w, right)):
            self.box(x, TOP, w, 2.2, fill=MAIN)
            self.text(x, TOP, w, 2.2, head, 32, WHITE, True, "center")
            y = TOP + 2.2
            if src is None:
                self.box(x, y, w, h, fill=SUB_PALE)
                panels.append(Panel(self, x, y, w, h, (w, h)))
            else:
                panels.append(self.image(x, y, w, h, src))
        self.triangle(W / 2, TOP + 2.2 + h / 2)
        if foot:
            self.foot(foot)
        return panels

    def overview(self, cells, columns=3):
        """基本形2: 全体の流れ。cells は (見出し, 画像, やること, 図の見方) の並び。
        最初の1つは入力として淡い色にする。図の見方は改行で2行まで。"""
        cw = 17.4 if columns == 3 else (W - MARGIN * 2 - 2.0 * (columns - 1)) / columns
        gx = (W - MARGIN * 2 - cw * columns) / (columns - 1)
        iw = cw * 0.74
        panels, y = [], TOP
        for r in range(0, len(cells), columns):
            row = cells[r:r + columns]
            ih = max(iw * _image(c[1]).height / _image(c[1]).width for c in row)
            ch = 1.6 + ih + 3.5
            for c, (head, src, do, look) in enumerate(row):
                x, first = MARGIN + c * (cw + gx), r + c == 0
                self.box(x, y, cw, ch, fill=SUB_PALE)
                self.box(x, y, cw, 1.6, fill=SUB if first else MAIN)
                self.text(x, y, cw, 1.6, head, 28, TEXT if first else WHITE, True, "center")
                panels.append(self.image(x + (cw - iw) / 2, y + 1.6, iw, ih, src))
                self.text(x, y + 1.6 + ih + 0.1, cw, 1.1, do, 22, MAIN, True, "center")
                self.text(x, y + 1.6 + ih + 1.2, cw, 2.1, look, 20, align="center")
                if c < len(row) - 1:
                    self.triangle(x + cw + gx / 2, y + ch / 2, 2.2)
            y += ch + 0.6
        return panels

    def render(self):
        """余白を付けて高さを図に合わせ、画像にする。"""
        h = self.bottom + 0.8
        img = self.canvas.crop((0, 0, self.canvas.width, round(h * self.k)))
        return img.resize((self.px_width, round(img.height / SCALE)), Image.LANCZOS)


class Deck:
    """1記事分の図。スライドは1つの pptx にまとめる。"""

    def __init__(self):
        self.prs = Presentation()
        T.setup_master(self.prs)
        self.figures = []

    def figure(self, name, message, px_width=1600):
        """name は画像のファイル名の後ろに付く。message は上端の1行。
        文字の多い全体図や系統図は px_width=2100 にする。"""
        if any(f.name == name for f in self.figures):
            raise ValueError(f"図の名前が重複しています: {name}")
        self.figures.append(Figure(self, name, message, px_width))
        return self.figures[-1]

    def save(self, folder, prefix, quality=82):
        folder = Path(folder)
        paths = []
        for f in self.figures:
            paths.append(folder / f"{prefix}_{f.name}.webp")
            f.render().save(paths[-1], quality=quality, method=6)
        # スライドの高さは1つしか持てないので、一番高い図に合わせる
        self.prs.slide_height = Cm(max(f.bottom for f in self.figures) + 0.8)
        T.add_sections(self.prs)
        paths.append(folder / f"{prefix}.pptx")
        T.save_pptx(self.prs, str(paths[-1]))
        return paths
