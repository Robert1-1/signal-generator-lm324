# -*- coding: utf-8 -*-
"""绘图基础库：统一配色/字体/圆角框/箭头，输出 2x 超采样 PNG"""
import os, math
from PIL import Image, ImageDraw, ImageFont

S = 2  # 超采样倍数

# ---------- 配色 ----------
BG      = "#FFFFFF"
INK     = "#1F2328"
INK2    = "#57606A"
LINE    = "#D0D7DE"
BLUE    = "#0969DA"
BLUE_BG = "#EAF3FF"
TEAL    = "#0E7C86"
TEAL_BG = "#E4F6F7"
ORANGE  = "#BC4C00"
ORANGE_BG = "#FFF1E5"
PURPLE  = "#8250DF"
PURPLE_BG = "#F3EEFF"
GREEN   = "#1A7F37"
GREEN_BG = "#E9F7EC"
RED     = "#CF222E"
RED_BG  = "#FFEBE9"
GRAY_BG = "#F6F8FA"

FONT_DIR = "C:/Windows/Fonts"
_cache = {}

def font(size, bold=False):
    key = (size, bold)
    if key not in _cache:
        path = os.path.join(FONT_DIR, "msyhbd.ttc" if bold else "msyh.ttc")
        _cache[key] = ImageFont.truetype(path, size * S)
    return _cache[key]


class Canvas:
    def __init__(self, w, h, bg=BG):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w * S, h * S), bg)
        self.d = ImageDraw.Draw(self.im)

    # ---------- 基本图元 ----------
    def rect(self, x1, y1, x2, y2, fill=None, outline=None, width=1.5, r=0):
        box = [x1 * S, y1 * S, x2 * S, y2 * S]
        if r:
            self.d.rounded_rectangle(box, radius=r * S, fill=fill,
                                     outline=outline, width=int(width * S))
        else:
            self.d.rectangle(box, fill=fill, outline=outline, width=int(width * S))

    def line(self, pts, color=LINE, width=1.5, dash=None):
        P = [(x * S, y * S) for x, y in pts]
        if dash:
            for i in range(len(P) - 1):
                self._dash(P[i], P[i + 1], color, width, dash)
        else:
            self.d.line(P, fill=color, width=int(width * S), joint="curve")

    def _dash(self, p1, p2, color, width, dash):
        on, off = dash
        x1, y1 = p1; x2, y2 = p2
        L = math.hypot(x2 - x1, y2 - y1)
        if L == 0: return
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        t = 0
        while t < L:
            e = min(t + on * S, L)
            self.d.line([(x1 + ux * t, y1 + uy * t), (x1 + ux * e, y1 + uy * e)],
                        fill=color, width=int(width * S))
            t = e + off * S

    def text(self, x, y, s, size=18, color=INK, bold=False, anchor="la", spacing=4):
        f = font(size, bold)
        if "\n" in s:
            y0 = y
            for line in s.split("\n"):
                self.d.text((x * S, y0 * S), line, font=f, fill=color, anchor=anchor)
                y0 += size * 1.55
            return
        self.d.text((x * S, y * S), s, font=f, fill=color, anchor=anchor, spacing=spacing)

    def tw(self, s, size, bold=False):
        """文本宽度（设计单位）"""
        f = font(size, bold)
        b = self.d.textbbox((0, 0), s, font=f)
        return (b[2] - b[0]) / S

    # ---------- 复合图元 ----------
    def arrow(self, pts, color=INK2, width=1.8, head=9, dash=None):
        """折线箭头，箭头画在最后一段末端"""
        self.line(pts[:-1] + [pts[-1]] if len(pts) > 1 else pts,
                  color=color, width=width, dash=dash)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        self._head(x1, y1, x2, y2, color, head)

    def _head(self, x1, y1, x2, y2, color, head):
        ang = math.atan2(y2 - y1, x2 - x1)
        a1, a2 = ang + math.radians(152), ang - math.radians(152)
        p1 = (x2 + head * math.cos(a1), y2 + head * math.sin(a1))
        p2 = (x2 + head * math.cos(a2), y2 + head * math.sin(a2))
        self.d.polygon([(x2 * S, y2 * S), (p1[0] * S, p1[1] * S), (p2[0] * S, p2[1] * S)],
                       fill=color)

    def card(self, x, y, w, h, title, lines=(), fill=BG, edge=LINE,
             tcolor=INK, tsize=21, lsize=15.5, lcolor=INK2, r=10, badge=None,
             badge_color=None, icon=None):
        self.rect(x, y, x + w, y + h, fill=fill, outline=edge, width=1.5, r=r)
        ty = y + 14
        if icon:
            self.text(x + 16, ty + 2, icon, tsize, tcolor, bold=True)
            self.text(x + 16 + self.tw(icon, tsize, True) + 8, ty, title, tsize, tcolor, bold=True)
        else:
            self.text(x + 16, ty, title, tsize, tcolor, bold=True)
        yy = ty + tsize + 12
        for ln in lines:
            self.text(x + 16, yy, ln, lsize, lcolor)
            yy += lsize * 1.62
        if badge:
            bw = self.tw(badge, 13.5, True) + 16
            self.rect(x + w - bw - 10, y + 10, x + w - 10, y + 32,
                      fill=badge_color or BLUE_BG, outline=None, r=11)
            self.text(x + w - bw / 2 - 10, y + 21, badge, 13.5,
                      badge_color and "#FFFFFF" or BLUE, bold=True, anchor="mm")

    def tag(self, x, y, s, color=BLUE, bg=BLUE_BG):
        w = self.tw(s, 14, True) + 18
        self.rect(x, y, x + w, y + 24, fill=bg, outline=None, r=12)
        self.text(x + w / 2, y + 12, s, 14, color, bold=True, anchor="mm")
        return w

    def pill(self, x, y, w, h, s, fill, color, size=15):
        self.rect(x, y, x + w, y + h, fill=fill, outline=None, r=h / 2)
        self.text(x + w / 2, y + h / 2, s, size, color, bold=True, anchor="mm")

    def save(self, path):
        out = self.im.resize((self.w, self.h), Image.LANCZOS)
        os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
        out.save(path, quality=95)
        return path
