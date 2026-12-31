#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
奇门起局「日期锚定」校验工具  (奇门遁甲技能)

解决的高频错误
--------------
排盘软件多在 23:00 起按「子初换日」把日柱归到次日，但界面仍显示原始时间戳。
若直接把该时间戳当作日柱的公历基准日往后顺推干支日，所有应期节点会整体错位一天
（例：2026-11-06 23:02 的盘标乙酉日丙子时，真实乙酉日其实是 11-07，
     以 11-06 为基准推出的 11/11 庚寅 … 11/18 丁酉 全部早了一天）。

本工具做四件事：
  1. 用历法算法（内置 1949-10-01 甲子日锚点，1900–2100 有效；
     安装了 lunar_python 则自动交叉验证）算出起局日 / 次日的真实日柱、月柱；
  2. 用「五鼠遁」反查时柱对应的日干，判定该局日柱到底归属哪一天；
  3. 输出完整四柱与**邻近 24 节气交接时刻**（内置 1900–2100 时刻表，零依赖，
     北京时间），交接日前后按时刻分判月柱，不再只在冬半年可用；
  4. 以「日柱对应的真实公历日」为基准，逐日列出指定地支的应期节点，
     杜绝手工顺推干支。

用法（脚本一律用绝对路径，见 SKILL.md §🚀-1）
----
  python "<SKILL_ROOT>/scripts/calendar_check.py" 2026 11 6 23 2 --day-gz 乙酉 --time-gz 丙子 \
      --zhi 寅,卯,申,酉,未 --days 45

  python "<SKILL_ROOT>/scripts/calendar_check.py" 2026 11 7 9 30 --day-gz 乙酉 --time-gz 辛巳

参数
----
  位置参数        Y M D H [Min]   起局时刻（公历，北京时间；Min 默认 0）
  --day-gz       盘面日柱（如 乙酉），用于判定日柱归属的公历日
  --time-gz      盘面时柱（如 丙子），用于五鼠遁自洽反查
  --zhi          需要列出的应期地支，逗号分隔（默认全部十二支）
  --days         从基准日起向后扫描的天数（默认 45）

零依赖；若已安装 lunar_python 会附加月柱、日柱与节气交接时刻交叉验证。
换日口径：全技能统一采用「子初换日」（23:00 起四柱归次日），与 qi_men.py 一致；
          lunar_python 的 getDayInGanZhiExact() 即此派，取为准。
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# 同目录模块（内置节气时刻表 + 四柱算法）；兼容直接运行 / import / runpy。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jieqi_table
import qi_men

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
GZ60 = [GAN[i % 10] + ZHI[i % 12] for i in range(60)]

# 锚点：1949-10-01 为甲子日（与万年历 / lunar_python 一致；适用于 1900–2100）
ANCHOR_JIAZI = date(1949, 10, 1)

# 五鼠遁：日干 -> 子时天干
WUSHU = {
    "甲": "甲", "己": "甲",
    "乙": "丙", "庚": "丙",
    "丙": "戊", "辛": "戊",
    "丁": "庚", "壬": "庚",
    "戊": "壬", "癸": "壬",
}

# 覆盖全部 24 节气交接时刻：春夏季交接日同样可校验月柱
JIEQI_NAMES = list(jieqi_table.JIEQI_ORDER)


def gz_day(d: date) -> str:
    """公历日 -> 干支日（默认派：以午夜换日）"""
    return GZ60[(d - ANCHOR_JIAZI).days % 60]


def zhi_index(hour: int) -> int:
    """23 点起算子时（归次日）；返回地支序号"""
    return ((hour + 1) // 2) % 12


def gz_hour(day_gan: str, hour: int) -> str:
    """由日干 + 钟点算时柱（五鼠遁）"""
    zi = zhi_index(hour)
    start = GAN.index(WUSHU[day_gan])
    return GAN[(start + zi) % 10] + ZHI[zi]


def reverse_hour(time_gz: str, hour: int) -> set[str]:
    """反查：哪些日干能生出这个时柱"""
    return {g for g in GAN if gz_hour(g, hour) == time_gz}


def gz_xunkong(gz: str) -> str:
    """由日/时干支求旬空（旬首天干+地支序号 => 空亡两支）"""
    if len(gz) != 2 or gz not in GZ60:
        return "（干支无效）"
    i = GZ60.index(gz)
    xun_start = (i // 10) * 10          # 该旬首在 60 甲子中的下标
    kong = (xun_start + 10) % 12        # 旬首地支往后数 10、11 位即旬空
    return ZHI[kong] + ZHI[(kong + 1) % 12]


def lunar_crosscheck(d: date, hour: int, minute: int) -> dict | None:
    """lunar_python 交叉验证：月柱、节气交接时刻、Exact 派日柱"""
    try:
        from lunar_python import Solar
    except ImportError:
        return None
    l = Solar.fromYmdHms(d.year, d.month, d.day, hour, minute, 0).getLunar()
    table = l.getJieQiTable()
    jieqi = {}
    for name in JIEQI_NAMES:
        s = table.get(name)
        if s is not None:
            jieqi[name] = s.toYmdHms()
    return {
        # getMonthInGanZhi() 按节气「日」整天换月；奇门四柱须用按交接时刻分判的 Exact 口径
        "month_gz": l.getMonthInGanZhi(),
        "month_gz_exact": l.getMonthInGanZhiExact(),
        "day_gz_lib": l.getDayInGanZhi(),
        "day_gz_exact": l.getDayInGanZhiExact(),
        "time_gz_lib": l.getTimeInGanZhi(),
        "jieqi": jieqi,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="奇门起局日期锚定校验")
    ap.add_argument("Y", type=int)
    ap.add_argument("M", type=int)
    ap.add_argument("D", type=int)
    ap.add_argument("H", type=int)
    ap.add_argument("Min", type=int, nargs="?", default=0)
    ap.add_argument("--day-gz", default="", help="盘面日柱，如 乙酉")
    ap.add_argument("--time-gz", default="", help="盘面时柱，如 丙子")
    ap.add_argument("--zhi", default=",".join(ZHI),
                    help="要列出的应期地支，逗号分隔（默认全部十二支）")
    ap.add_argument("--days", type=int, default=45)
    a = ap.parse_args()

    stamp = date(a.Y, a.M, a.D)
    nxt = stamp + timedelta(days=1)
    gz0, gz1 = gz_day(stamp), gz_day(nxt)

    print("=" * 68)
    print("奇门起局 · 日期锚定校验")
    print("=" * 68)
    print(f"盘面时间戳      : {stamp} {a.H:02d}:{a.Min:02d}（北京时间 UTC+8）")
    # 完整四柱（与 qi_men.py 同源：子初换日 + 节气交接时刻分月），零依赖可得
    cur_dt = datetime(a.Y, a.M, a.D, a.H, a.Min)
    p_date = nxt if a.H >= 23 else stamp
    yg, mg, dg, tg = qi_men.four_pillars(cur_dt, p_date)
    print(f"  四柱（子初换日口径）: {yg} {mg or '??'} {dg} {tg}"
          + ("  ← 23:00 起归次日" if a.H >= 23 else ""))
    print(f"  该日(午夜换日)日柱 : {gz0}   旬空 {gz_xunkong(gz0)}")
    print(f"  次日          日柱 : {gz1}   旬空 {gz_xunkong(gz1)}")
    if a.H >= 23:
        print("  ⚠ 23:00–24:00 起局：按「子初换日」把四柱归到次日，"
              "界面却仍显示原时间戳")

    cross = lunar_crosscheck(stamp, a.H, a.Min)
    if cross:
        print(f"  历法库校验    : 日柱 {cross['day_gz_lib']} / Exact派 {cross['day_gz_exact']} "
              f"｜时柱 {cross['time_gz_lib']}  ← 奇门四柱取 Exact 派（子初换日）")
        print(f"  月柱          : 按交接时刻 {cross['month_gz_exact']} ／ "
              f"按节气日整日 {cross['month_gz']}  ← 奇门四柱取前者")
        if cross["day_gz_lib"] != gz0 or cross["day_gz_exact"] not in (gz0, gz1):
            print("  ⚠ 内置锚点与历法库不一致，请以历法库为准并复核锚点")
    else:
        print("  历法库        : 未安装 lunar_python（四柱与节气交接时刻已由内置 "
              "1900–2100 时刻表计算，无需额外依赖）")

    # 邻近 24 节气交接时刻（内置表，零依赖，与 qi_men.py 同源）
    lo, hi = stamp - timedelta(days=40), stamp + timedelta(days=75)
    near = []
    for yy in (stamp.year - 1, stamp.year, stamp.year + 1):
        for k, v in jieqi_table.moments_of(yy).items():
            if lo <= v.date() <= hi:
                near.append((v, k))
    if near:
        print("  邻近节气交接（内置表·北京时间）: " + "；".join(
            f"{k} {v.strftime('%Y-%m-%d %H:%M')}" for v, k in sorted(near)))
        print("  ⚠ 节气交接日：月柱按交接「时刻」分判，勿按整日换月、勿写错月干；"
              "交接前仍属上月，交接后才转新月")

    # ---- 判定该局日柱对应的真实公历日 ----
    base = None
    reasons = []
    if a.day_gz:
        if a.day_gz == gz0:
            base = stamp
            reasons.append(f"盘面日柱 {a.day_gz} = 时间戳当日日柱")
        elif a.day_gz == gz1:
            base = nxt
            reasons.append(f"盘面日柱 {a.day_gz} = 次日日柱 → 子初换日，四柱属次日")
        else:
            print(f"  ❌ 盘面日柱 {a.day_gz} 与当日({gz0})、次日({gz1})皆不符，"
                  "请核对盘面干支或起局日期")

    if a.time_gz:
        cand = reverse_hour(a.time_gz, a.H)
        hit0, hit1 = gz0[0] in cand, gz1[0] in cand
        print(f"  五鼠遁反查    : 时柱 {a.time_gz} 对应日干 ∈ {{{''.join(sorted(cand))}}}；"
              f"当日日干 {gz0[0]} {'✓' if hit0 else '✗'} / 次日日干 {gz1[0]} {'✓' if hit1 else '✗'}")
        if hit1 and not hit0:
            reasons.append("时柱自洽只指向次日 → 该局确属子初换日")
            if base is None:
                base = nxt
        elif hit0 and not hit1 and base is None:
            base = stamp
        elif not hit0 and not hit1:
            print("  ⚠ 时柱与两日日干均不自洽：盘面干支可能抄错，或与起局钟点不符")

    if base is None:
        # 默认基准日同样遵循子初换日，与上方四柱保持同源
        base = nxt if a.H >= 23 else stamp
        print("  ⚠ 未给出盘面日柱/时柱，默认按四柱归属日取基准（不推荐）")

    print("-" * 68)
    print(f"✅ 应期基准日（该局日柱对应的真实公历日）: {base}  {gz_day(base)}")
    if reasons:
        print("   依据：" + "；".join(reasons))
    if base != stamp:
        print(f"   🚫 禁止以 {stamp} 为基准手工顺推干支日；"
              f"否则所有应期节点整体早 { (base-stamp).days } 天")
    print(f"   日空（基准日旬空）: {gz_xunkong(gz_day(base))}")
    if a.time_gz:
        sky = gz_xunkong(a.time_gz)
        print(f"   时空（时柱旬空）: {sky}")
        if gz_day(base)[1] in sky:
            print("   注：基准日地支本身即时空之支，属当下状态，不作「未来填实」论；"
                  "应期须取后续同支／冲支之日")
    print("-" * 68)

    # ---- 逐日列出应期节点 ----
    want = [z.strip() for z in a.zhi.split(",") if z.strip()]
    want_set = set(want)
    want = [z for z in ZHI if z in want_set]  # 按十二地支序规范化输出
    print(f"应期候选日（基准日之后 {a.days} 天内，地支 ∈ {''.join(want)}）：")
    print(f"  {base} {gz_day(base)}  ← 起局基准日")
    cnt = 0
    for i in range(1, a.days + 1):
        d = base + timedelta(days=i)
        g = gz_day(d)
        if g[1] in want_set:
            print(f"  {d} {g}")
            cnt += 1
    print(f"  共 {cnt} 个候选日；逐日均由历法算法生成，未手工顺推。")
    print("=" * 68)
    print("红线：输出具体公历应期日期前，必须先用本工具核对基准日；"
          "起局日与日柱不同日时，以「日柱对应真实公历日」为准"
          "（≥23:00 统一按子初换日归次日，与 qi_men.py 同源）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
