# -*- coding: utf-8 -*-
"""图：测试连接示意图 + 四路信号链路与波形"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from draw import *

AMP = 46          # 波形半高
CY = 0            # 波形中心线（相对）


def wave_box(c, x, y, w, h, kind, color):
    """在 (x,y) 处画 w×h 的波形小图"""
    c.rect(x, y, x + w, y + h, fill="#FFFFFF", outline="#E4E8EC", width=1.2, r=6)
    cy = y + h / 2
    # 中心线
    c.line([(x + 6, cy), (x + w - 6, cy)], "#F0F2F4", 1)

    def px(t):      # t: 0..1 归一化时间
        return x + 8 + (w - 16) * t

    def py(v):      # v: -1..1 归一化幅度
        return cy - (h - 16) / 2 * v

    pts = []
    N = 240
    for i in range(N + 1):
        t = i / N
        if kind == "square":
            v = 1.0 if (t * 2) % 1 < 0.5 else -1.0
        elif kind == "pulse":
            v = 1.0 if (t * 2) % 1 < 0.174 else -1.0
        elif kind == "sine":
            v = math.sin(2 * math.pi * 2 * t)
        elif kind == "cos":
            v = math.cos(2 * math.pi * 2 * t)
        else:
            v = 0
        pts.append((px(t), py(v) if kind not in ("square", "pulse") else py(v)))
    if kind in ("square", "pulse"):
        # 阶跃：用折线重画，插入垂直段
        pts = []
        for i in range(N + 1):
            t = i / N
            th = 0.174 if kind == "pulse" else 0.5
            v = 1.0 if (t * 2) % 1 < th else -1.0
            pts.append((px(t), py(v)))
    c.line(pts, color, 2.4)


def fig_test():
    c = Canvas(1280, 720)
    c.text(40, 30, "测试连接：单 +5 V 供电、四路同时带载、双通道示波器", 32, INK, bold=True)
    c.text(40, 76, "四路输出同时接 1 kΩ 负载并同时测量，符合测评「同时工作、同时测试」的约束", 15, INK2)

    # 电源
    c.rect(60, 200, 300, 400, fill="#F7FDF9", outline=INK, width=1.8, r=10)
    c.text(180, 218, "直流稳压电源", 17, "#14532D", bold=True, anchor="ma")
    c.text(180, 246, "输出 +5 V / ≥200 mA", 12, INK2, anchor="ma")
    c.rect(120, 272, 240, 344, fill="#FFFFFF", outline="#B7DDC4", width=1.4, r=6)
    c.text(180, 288, "5.00 V", 26, "#14532D", bold=True, anchor="ma")
    c.text(180, 328, "限流 0.5 A", 11, INK2, anchor="ma")
    for i, (lab, col) in enumerate([("+5V", RED), ("GND", "#333333")]):
        yy = 348 + i * 26
        c.line([(240, yy), (262, yy)], col, 2.6)
        c.text(266, yy, lab, 11, col, bold=True, anchor="lm")

    # 被测板
    c.rect(430, 190, 830, 430, fill="#F4FBF6", outline=INK, width=1.8, r=10)
    c.rect(430, 190, 830, 232, fill="#E8F5EC", outline=None, r=10)
    c.rect(430, 218, 830, 232, fill="#E8F5EC", outline=None, r=0)
    c.text(630, 202, "被测电路（洞洞板）", 17, "#14532D", bold=True, anchor="ma")
    c.text(630, 254, "U1 SN74LS00D ｜ U2~U5 LM324AD", 13, INK2, anchor="ma")
    c.text(630, 282, "方波振荡 → 窄脉冲 / 正弦 / 余弦", 13, INK2, anchor="ma")
    c.text(630, 310, "四路输出分别引出到测试点", 13, INK2, anchor="ma")

    outs = [("Uo1 方波", 350), ("Uo2 窄脉冲", 372), ("Uo3 正弦", 394), ("Uo4 余弦", 416)]
    for lab, yy in outs:
        c.d.ellipse([(816 - 7) * S, (yy - 7) * S, (816 + 7) * S, (yy + 7) * S],
                    fill="#FFFFFF", outline=INK, width=int(2 * S))
        c.text(806, yy, lab, 11.5, INK, bold=True, anchor="rm")

    # 负载
    c.rect(880, 320, 1010, 470, fill="#FFFFFF", outline=LINE, width=1.4, r=8)
    c.text(945, 334, "负载 1 kΩ ×4", 12.5, INK, bold=True, anchor="ma")
    for i in range(4):
        yy = 362 + i * 26
        c.line([(836, yy), (890, yy)], "#8C959F", 2)
        c.rect(896, yy - 7, 926, yy + 7, fill="#FFF1E5", outline=ORANGE, width=1.2, r=3)
        c.line([(926, yy), (944, yy)], "#8C959F", 2)
        c.line([(944, yy), (944, yy + 10)], "#8C959F", 2)
        c.line([(938, yy + 10), (950, yy + 10)], "#333333", 2.2)
        c.line([(940, yy + 13), (948, yy + 13)], "#333333", 2)
        c.line([(942, yy + 16), (946, yy + 16)], "#333333", 2)

    # 示波器
    c.rect(1060, 180, 1240, 470, fill="#FCFCFD", outline=INK, width=1.8, r=10)
    c.text(1150, 196, "RIGOL DS1104Z", 14, INK, bold=True, anchor="ma")
    c.text(1150, 218, "100 MHz / 1 GSa/s", 11, INK2, anchor="ma")
    c.rect(1074, 236, 1226, 356, fill="#1F2328", outline="#333", width=1, r=4)
    c.text(1150, 262, "CH1 方波", 11, "#7CE38B", anchor="ma")
    c.text(1150, 286, "CH2 正弦", 11, "#FFD866", anchor="ma")
    c.text(1150, 314, "直流耦合 / 1×探头", 10, "#9AA6B2", anchor="ma")
    c.text(1150, 336, "时基 5 μs/div", 10, "#9AA6B2", anchor="ma")
    for i, (lab, bg) in enumerate([("CH1 探头", "#FFF8E5"), ("CH2 探头", "#FFF8E5"), ("GND 地夹", "#F0F2F4")]):
        yy = 382 + i * 26
        c.d.ellipse([1074 * S, (yy - 6) * S, 1086 * S, (yy + 6) * S],
                    fill=bg, outline="#8C959F", width=int(1.2 * S))
        c.text(1094, yy, lab, 11, INK2, anchor="lm")

    # 连线：板 → 负载
    c.text(945, 484, "四路同时带载", 10.5, INK2, anchor="ma")
    # 连线：板 → 示波器
    c.arrow([(1010, 232), (1056, 232)], "#B58B00", 1.8, 8, dash=(5, 4))
    c.text(1033, 220, "探头", 10, "#B58B00", anchor="mb", bold=True)
    # 电源 → 板
    c.arrow([(302, 360), (426, 360)], GREEN, 2.2, 10)
    c.text(364, 348, "+5 V / GND", 11, GREEN, bold=True, anchor="mb")

    c.text(60, 520, "测量设置要点", 15, INK, bold=True)
    tips = ["① 探头用 1× 档时地线要尽量短，否则快速边沿处会出现过冲，Vpp 读数偏大（实测 6.16 V > 5 V 电源即由此而来）",
            "② 时基调到屏幕显示 2~3 个完整周期，频率读数最稳；读数以平顶（Top）为幅度依据",
            "③ 四路必须同时工作、同时测量，单路空载测得的幅度不代表整机指标",
            "④ 每项指标测 3 次取中位数，单次读数不作为结论"]
    for i, s in enumerate(tips):
        c.text(60, 550 + i * 26, s, 12.5, INK2)

    c.text(60, 672, "对照：本图的测量纪律与实车路测的「固定环境、固定条件、多次取样」是同一套思路——"
                    "条件不固定，数据就不可比。", 12.5, "#8C959F")

    c.save("doc/img/19-测试连接示意图.png")


def fig_chain():
    c = Canvas(1280, 800)
    c.text(40, 30, "四路信号的生成链路与相互关系", 32, INK, bold=True)
    c.text(40, 76, "四路同源于一个多谐振荡器，因此频率严格一致；正交性由积分器的 90° 移相保证，不需要额外同步", 15, INK2)

    # 源头
    c.rect(60, 150, 250, 700, fill="#EAF3FF", outline="#9BCBFA", width=1.8, r=10)
    c.text(155, 172, "74LS00", 20, "#0B4F9E", bold=True, anchor="ma")
    c.text(155, 198, "RC 多谐振荡器", 13, "#2A5F91", anchor="ma")
    c.text(155, 300, "f ≈ 20.7 kHz", 13, INK, bold=True, anchor="ma")
    c.text(155, 322, "Vpp 3.2 V", 12, INK2, anchor="ma")
    c.text(155, 344, "占空比 ≈50%", 12, INK2, anchor="ma")
    wave_box(c, 80, 400, 150, 110, "square", BLUE)
    c.text(155, 528, "振荡源", 11.5, "#2A5F91", anchor="ma")

    rows = [
        ("Uo1", "方波", "与非门缓冲", 150, "square", BLUE, BLUE_BG, "#9BCBFA", "#0B4F9E",
         ["20.70 kHz", "Vpp 6.16 V（含过冲）", "平顶约 3.4 V"]),
        ("Uo2", "窄脉冲", "RC 积分 + 比较 + 与非整形", 285, "pulse", ORANGE, ORANGE_BG, "#F3CBA6", "#8A3A00",
         ["20.70 kHz（同频）", "占空比 17.35%", "Vpp 6.60 V"]),
        ("Uo3", "正弦波", "两级 RC 低通（f1 9.95k / f2 19.4k）", 420, "sine", TEAL, TEAL_BG, "#8FD9DD", "#0A5F67",
         ["20.7 kHz：1.20 Vpp", "17.6 kHz：1.76 Vpp", "THD 1.314%（仿真）"]),
        ("Uo4", "余弦波", "积分移相 −90°（R7 1k / C5 10n / R8 50k）", 555, "cos", PURPLE, PURPLE_BG, "#CDBBF5", "#553098",
         ["与正弦正交 90.9°", "正交误差 0.9°", "约 1.1 Vpp（实测）"]),
    ]

    for tag, name, circuit, y0, kind, color, bg, edge, tcolor, notes in rows:
        c.rect(300, y0, 720, y0 + 100, fill=bg, outline=edge, width=1.5, r=8)
        c.text(316, y0 + 14, tag, 17, tcolor, bold=True)
        c.text(316, y0 + 44, name, 15, INK, bold=True)
        c.text(316, y0 + 70, circuit, 11.5, tcolor)
        # 箭头：振荡器 -> 环节
        c.arrow([(252, y0 + 50), (296, y0 + 50)], color, 2, 9)
        # 环节 -> 波形
        c.arrow([(722, y0 + 50), (762, y0 + 50)], color, 2, 9)
        wave_box(c, 766, y0 + 6, 200, 88, kind, color)
        # 参数
        for j, n in enumerate(notes):
            c.text(986, y0 + 18 + j * 22, "· " + n, 11.5, INK2)

    c.text(300, 120, "电路环节", 12, "#8C959F", bold=True)
    c.text(766, 120, "输出波形（示意）", 12, "#8C959F", bold=True)
    c.text(986, 120, "实测参数", 12, "#8C959F", bold=True)

    c.text(60, 742, "为什么四路都从方波派生：一个振荡源 → 四路频率天然一致，"
                    "省掉同步电路，也避免了「两路频率略有差异导致相位关系漂移」的隐患。", 12.5, INK2)
    c.text(60, 768, "代价是正弦波的幅度与失真度互相制约：截止频率压低能降失真，但会把高端幅度也压下去（见 doc/06）。",
           12.5, INK2)

    c.save("doc/img/20-信号链路与波形.png")


fig_test()
fig_chain()
print("ok")
