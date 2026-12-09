#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
复合信号发生器 —— 设计参数复算脚本
==================================
把设计报告里的公式变成可以一键复算的代码，任何人拿到仓库都能验证"这些数值是怎么来的"，
而不必相信报告里写的数字。

覆盖内容：
    1. 方波振荡器：T = 2.2(R12+R2)C1，R2 与频率的关系（对应报告表 2.1）
    2. 窄脉冲：RC 积分三角波的稳态峰谷值、比较阈值 VREF 与占空比（对应表 2.2）
    3. 两级 RC 低通：幅频特性、基波输出幅度、三次谐波抑制与 THD 估算
    4. 积分移相器：幅值比 |Au| 与相位 φ（正交性误差）
    5. 实测对照：读取 test/measurements.csv，输出"指标要求 vs 实测"判定表

用法：
    python calc/design_calc.py              # 全部复算 + 实测对照
    python calc/design_calc.py --osc        # 只看振荡器
    python calc/design_calc.py --csv out.csv

约定：电阻 Ω、电容 F、频率 Hz，打印时换算成 kHz / μs / μF。
"""

import argparse
import csv
import math
import os

# ============================ 电路参数（与元器件清单一致） ============================
R12 = 150.0          # 定时电阻 Ω
R2_MAX = 100.0       # 频率调节电位器 Ω
C1 = 0.1e-6          # 定时电容 F

VOH = 3.4            # 74LS00 输出高电平（实测平顶约 3.4 V）
VOL = 0.2            # 输出低电平
VCC = 5.0

R3 = 80.0            # 窄脉冲积分的电阻 Ω
C2 = 470e-9          # 积分电容 F
R4 = 1000.0          # 阈值分压下臂 Ω
R1_MAX = 1000.0      # 占空比调节电位器 Ω

F1_R9C6 = 1.6e3 * 10e-9     # 第一级低通时间常数
F2_R11C8 = 8.2e3 * 1e-9     # 第二级低通时间常数

R7, C5, R8 = 1e3, 10e-9, 50e3   # 积分器
R6, R5 = 1e3, 950.0             # 积分器同相端偏置（R5 为 1kΩ 电位器，调到 95% = 950Ω）

RL = 1000.0          # 各路输出负载


# ============================ 1. 方波振荡器 ============================
def osc_period(r2):
    """多谐振荡器周期 T = 2.2(R12+R2)C1"""
    return 2.2 * (R12 + r2) * C1


def osc_table():
    rows = []
    for pct in (0, 25, 50, 66.4, 70, 75, 89.5, 100):
        r2 = R2_MAX * pct / 100.0
        T = osc_period(r2)
        rows.append((pct, r2, R12 + r2, T, 1.0 / T))
    return rows


def osc_range():
    """电位器两端对应的频率范围"""
    return 1.0 / osc_period(R2_MAX), 1.0 / osc_period(0.0)


# ============================ 2. 窄脉冲占空比 ============================
def pulse_model(vref, T=None, voh=VOH, vol=VOL, tau=None):
    """
    RC 积分 + 比较的占空比模型。
    u+ 在 C2 上做指数充放电，稳态峰谷值 V2/V1 由充放电平衡解出；
    比较器在 u+ > VREF 时输出高电平，高电平时间 = (Th - tr) + tf。
    返回 (V1, V2, tr, tf, duty)
    """
    if T is None:
        T = osc_period(R2_MAX * 0.70)
    if tau is None:
        tau = R3 * C2
    Th = T / 2.0
    a = math.exp(-Th / tau)

    # 稳态峰谷值（由 V2 = VOH-(VOH-V1)a、V1 = VOL+(V2-VOL)a 联立）
    V1 = (vol + (voh - vol) * a - voh * a * a) / (1.0 - a * a)
    V2 = voh - (voh - V1) * a

    if vref >= V2:
        return V1, V2, 0.0, 0.0, 0.0            # 阈值高于峰值，几乎无输出
    if vref <= V1:
        return V1, V2, 0.0, Th, 1.0             # 阈值低于谷值，一直为高

    tr = tau * math.log((voh - V1) / (voh - vref))      # 上升段越过阈值的时间
    tf = tau * math.log((V2 - vol) / (vref - vol))      # 下降段越过阈值的时间
    thi = (Th - tr) + tf
    return V1, V2, tr, tf, thi / T


def pulse_table():
    rows = []
    for vref in (2.15, 2.18, 2.20, 2.25, 2.30):
        V1, V2, tr, tf, d = pulse_model(vref)
        # 反推对应的电位器位置：VREF = 5*R1/(R4+R1)
        r1 = vref * R4 / (VCC - vref) if vref < VCC else float("inf")
        rows.append((vref, r1, d * 100))
    return rows


# ============================ 3. 两级 RC 低通 ============================
def lp_stage(f, tau):
    """一阶 RC 低通的幅频特性 |H| = 1/sqrt(1+(2πfτ)²)"""
    return 1.0 / math.sqrt(1.0 + (2 * math.pi * f * tau) ** 2)


def lp_total(f):
    return lp_stage(f, F1_R9C6) * lp_stage(f, F2_R11C8)


def lp_cutoffs():
    return 1.0 / (2 * math.pi * F1_R9C6), 1.0 / (2 * math.pi * F2_R11C8)


def sine_output(f, vpp_square=None):
    """
    方波经两级低通后的基波峰峰值。
    方波幅度 A（峰峰值）的基波峰值为 2A/π，即峰峰 4A/π。
    """
    if vpp_square is None:
        vpp_square = VOH - VOL                    # 3.2 V
    fund_pp = 4.0 * vpp_square / math.pi
    return fund_pp * lp_total(f), fund_pp


def thd_estimate(f):
    """
    只计三次谐波时的 THD 估算：THD ≈ (1/3)·|H(3f)|/|H(f)|
    真实方波边沿不是理想阶跃，高频分量小于理想值，故实际 THD 更低（仿真实测 1.314%）。
    """
    return (1.0 / 3.0) * lp_total(3 * f) / lp_total(f)


# ============================ 4. 积分移相器 ============================
def integrator(f):
    """返回 (幅值比 |Au|, 相位 φ(度), 相位误差(度))"""
    w = 2 * math.pi * f
    au = 1.0 / (w * R7 * C5)
    phi = 180.0 - math.degrees(math.atan(w * R8 * C5))
    return au, phi, abs(90.0 - phi)


def integrator_bias():
    """同相端直流偏置 V+ = 5·R5/(R6+R5)"""
    return VCC * R5 / (R6 + R5)


# ============================ 5. 实测对照 ============================
def load_measurements(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def print_measurements(rows):
    if not rows:
        print("（未找到 test/measurements.csv）")
        return
    print("%-6s %-8s %-12s %-18s %-16s %s" %
          ("编号", "输出端", "参数", "指标要求", "实测结果", "判定"))
    print("-" * 96)
    for r in rows:
        print("%-6s %-8s %-12s %-18s %-16s %s" % (
            r.get("编号", ""), r.get("输出端", ""), r.get("参数", ""),
            r.get("指标要求", ""), r.get("实测结果", ""), r.get("判定", "")))
    ok = sum(1 for r in rows if r.get("判定", "").startswith("满足"))
    print("-" * 96)
    print("合计 %d 项，满足 %d 项，未满足/超限 %d 项" % (len(rows), ok, len(rows) - ok))


# ============================ 主流程 ============================
def main():
    ap = argparse.ArgumentParser(description="复合信号发生器设计参数复算")
    ap.add_argument("--osc", action="store_true", help="只算方波振荡器")
    ap.add_argument("--pulse", action="store_true", help="只算窄脉冲占空比")
    ap.add_argument("--filter", action="store_true", help="只算低通滤波与 THD")
    ap.add_argument("--integ", action="store_true", help="只算积分移相器")
    ap.add_argument("--csv", metavar="PATH", help="把振荡器与占空比表导出为 CSV")
    args = ap.parse_args()
    only = args.osc or args.pulse or args.filter or args.integ

    f_work = 1.0 / osc_period(R2_MAX * 0.70)

    if not only or args.osc:
        print("\n=== 1. 方波振荡器：T = 2.2(R12+R2)C1 ===")
        print("R12=%.0fΩ  C1=%.2fμF  电位器 0~%.0fΩ\n" % (R12, C1 * 1e6, R2_MAX))
        print("%-10s %-8s %-10s %-10s %-10s" % ("R2/%", "R2/Ω", "R/Ω", "T/μs", "f/kHz"))
        for pct, r2, R, T, f in osc_table():
            print("%-10.1f %-8.1f %-10.1f %-10.1f %-10.2f" % (pct, r2, R, T * 1e6, f / 1e3))
        fmin, fmax = osc_range()
        print("\n频率调节范围：%.2f ~ %.2f kHz（指标 19~21 kHz，工作点 %.2f kHz）"
              % (fmin / 1e3, fmax / 1e3, f_work / 1e3))
        print("对应 21 kHz / 19 kHz 的 R2：%.1f Ω / %.1f Ω，即电位器 %.1f%% / %.1f%%"
              % (osc_period(0) and (1 / 21000.0 / (2.2 * C1) - R12),
                 1 / 19000.0 / (2.2 * C1) - R12,
                 (1 / 21000.0 / (2.2 * C1) - R12) / R2_MAX * 100,
                 (1 / 19000.0 / (2.2 * C1) - R12) / R2_MAX * 100))

    if not only or args.pulse:
        print("\n=== 2. 窄脉冲：RC 积分 + 比较，τ = R3·C2 = %.1f μs ===" % (R3 * C2 * 1e6))
        V1, V2, _, _, d0 = pulse_model(2.14)
        print("u+ 稳态谷值 V1=%.2f V，峰值 V2=%.2f V（方波 %.1f/%.1f V）"
              % (V1, V2, VOH, VOL))
        print("\n%-10s %-10s %-12s" % ("VREF/V", "R1/Ω", "占空比/%"))
        for vref, r1, d in pulse_table():
            print("%-10.2f %-10.0f %-12.1f" % (vref, r1, d))
        print("\nVREF=2.14 V（R1≈750Ω）时占空比 %.1f%%（报告手算 16.3%%，实测 17.35%%）"
              % (d0 * 100))
        print("注：手算 16.3%% 与脚本 %.1f%% 的差异来自中途取整（V1 取 1.30、V2 取 2.30），"
              "不影响结论方向。" % (d0 * 100))

    if not only or args.filter:
        f1, f2 = lp_cutoffs()
        print("\n=== 3. 两级 RC 低通滤波 ===")
        print("第一级 f1 = 1/(2πR9C6) = %.2f kHz" % (f1 / 1e3))
        print("第二级 f2 = 1/(2πR11C8) = %.2f kHz" % (f2 / 1e3))
        print("\n%-12s %-10s %-10s %-10s %-14s" %
              ("f/kHz", "|H1|", "|H2|", "|H|", "正弦峰峰/V"))
        for f in (17.6e3, 20.7e3, 21.0e3, 62.0e3):
            vpp, fund = sine_output(f)
            print("%-12.2f %-10.3f %-10.3f %-10.3f %-14.2f"
                  % (f / 1e3, lp_stage(f, F1_R9C6), lp_stage(f, F2_R11C8),
                     lp_total(f), vpp))
        print("\n方波 %.1f V 峰峰 → 基波峰峰 %.2f V（2A/π）" % (VOH - VOL, sine_output(f_work)[1]))
        print("三次谐波抑制：|H(3f)|/|H(f)| = %.3f，THD 估算 %.1f%%（指标 ≤5%%，仿真实测 1.314%%）"
              % (lp_total(3 * f_work) / lp_total(f_work), thd_estimate(f_work) * 100))

    if not only or args.integ:
        au, phi, err = integrator(f_work)
        print("\n=== 4. 积分移相器（余弦波） ===")
        print("R7=%.0fΩ  C5=%.0f nF  R8=%.0f kΩ" % (R7, C5 * 1e9, R8 / 1e3))
        print("|Au| = 1/(ωR7C5) = %.3f" % au)
        print("φ = 180° - arctan(ωR8C5) = %.1f°，正交误差 %.1f°（指标 ≤5°）" % (phi, err))
        print("同相端偏置 V+ = 5·R5/(R6+R5) = %.2f V" % integrator_bias())
        print("正弦 1.76 V 峰峰 → 余弦约 %.2f V 峰峰（指标 ≥1 V）" % (1.76 * au))

    if not only:
        print("\n=== 5. 指标要求 vs 实测 ===")
        rows = load_measurements(os.path.join(os.path.dirname(__file__), "..", "test", "measurements.csv"))
        print_measurements(rows)

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["R2比例%", "R2/Ω", "R/Ω", "周期T/μs", "频率/kHz", "VREF/V", "占空比/%"])
            pt = pulse_table()
            for i, (pct, r2, R, T, fq) in enumerate(osc_table()):
                vref, _, d = pt[i] if i < len(pt) else ("", "", "")
                w.writerow([pct, r2, R, round(T * 1e6, 1), round(fq / 1e3, 2), vref, d and round(d, 1)])
        print("\n已导出：%s" % args.csv)


if __name__ == "__main__":
    main()
