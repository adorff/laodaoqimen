#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
奇门遁甲 · 完整排盘渲染（四柱 / 九宫表 / 星门神干全层 / 门迫宫迫入墓击刑 / 空亡马星 / 十干克应 / 格局扫描 / 三元 / 用神定位）

为什么要有这个脚本
------------------
qi_men.py 只负责「算局」，输出是行的清单；真正排盘时最容易漏的是
  · 九宫格 Markdown 表格（要手工摆，一忙就少摆一行、少标一个空亡）
  · 门迫 / 宫迫 / 入墓 / 击刑 / 六仪击刑（要逐宫比五行，漏一条结论就偏）
  · 十干克应方向（天盘干 vs 地盘干，写反了主客就反）
  · 三元宫（元神/值符/天乙）落在哪一宫、卦气是贯通还是收敛
本脚本把这些一次性算完并直接输出可粘贴的 Markdown，**排盘板块不靠手工摆**。

用法
----
    python "<SKILL_ROOT>/scripts/chart.py"                     # 当前北京时间
    python "<SKILL_ROOT>/scripts/chart.py" 2026 11 12 15 5     # 指定时刻
    python "<SKILL_ROOT>/scripts/chart.py" --json              # 机器可读
    python "<SKILL_ROOT>/scripts/chart.py" --compact           # 省掉克应/格局明细，只留盘
    python "<SKILL_ROOT>/scripts/chart.py" --nian 丙           # 附带年命落宫

零依赖，可被 import：from chart import render; render(2026,11,12,15,5)

规则来源
--------
门迫/宫迫：八门五行克宫 = 门迫（`00` 卡片 7）；宫克门 = 宫迫
入墓：墓＝干在地支的十二长生墓位（阳干顺行、阴干逆行）——甲未 乙戌 丙戌 丁丑 戊戌
      己丑 庚丑 辛辰 壬辰 癸未；三奇另兼五行墓（乙未 丙戌 丁戌），六仪只论干墓。
      三层判定：宫墓（落宫地支＝墓位）／时支墓（时支＝墓位）／真墓（天盘干两墓同犯）
六仪击刑：戊落震3（卯刑）、己落坤2（未刑）、庚落艮8（寅刑）、辛落离9（午刑）、壬落巽4（辰刑）、癸落巽4（巳刑）
      ⚠ 只上刑下：只有天盘六仪能刑落宫地支。同宫地盘干**不判**（地盘为静，且
         「宫支刑天干」方向相反）。唯一例外是中五寄入的干——它随天禽（禽芮）落宫，
         相对该宫为外来者，可刑（书例：中五壬寄巽四 →「巽宫寄入壬击刑」）。
十干克应：天盘干为动为发起方、地盘干为静为承受方（§01 S01/S08）
三元：元神宫 = 旬首六仪地盘落宫（中五寄坤2）、值符宫 = 值符落宫（时干地盘宫）、
      天乙宫 = 时干天盘落宫（时干甲则同值符宫）
"""
from __future__ import annotations

import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qi_men  # noqa: E402

PALACE_NAME = qi_men.PALACE_NAME
LAYOUT = [4, 9, 2, 3, 5, 7, 8, 1, 6]          # 巽离坤 / 震中兑 / 艮坎乾
PALACE_WX = {1: "水", 2: "土", 3: "木", 4: "木", 5: "土", 6: "金", 7: "金", 8: "土", 9: "火"}
ZHI_PALACE = {"子": 1, "丑": 8, "寅": 8, "卯": 3, "辰": 4, "巳": 4,
              "午": 9, "未": 2, "申": 2, "酉": 7, "戌": 6, "亥": 6}
GAN_WX = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
          "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
# 十干入墓：墓＝干在地支的十二长生墓位（阳干顺行、阴干逆行）
#   甲未 乙戌 丙戌 丁丑 戊戌 己丑 庚丑 辛辰 壬辰 癸未
#   注：乙丁的墓位与「五行墓」（木未、火戌）不同，故三奇另加五行墓一层（见 GAN_MU_WX）。
GAN_MU = {"甲": "未", "乙": "戌", "丙": "戌", "丁": "丑", "戊": "戌",
          "己": "丑", "庚": "丑", "辛": "辰", "壬": "辰", "癸": "未"}
# 三奇兼论五行墓（三奇为贵人，精神层受影响波及面大）；六仪只论干墓，不论五行墓
GAN_MU_WX = {"乙": "未", "丙": "戌", "丁": "戌"}
MEN_WX = {"休": "水", "生": "土", "伤": "木", "杜": "木",
          "景": "火", "死": "土", "惊": "金", "开": "金"}
STAR_WX = {"蓬": "水", "芮": "土", "冲": "木", "辅": "木", "禽": "土",
           "心": "金", "柱": "金", "任": "土", "英": "火"}
# 六仪击刑：只能「上刑下」——天盘六仪刑落宫地支（三奇不入击刑）。
#   同宫地盘干**不判**：地盘为静，且「宫支刑天干」方向相反，原书明确否定。
#   唯一例外：中五的干（随天禽落宫）——寄入＝相对该宫为外来者，可刑，标签写「寄入X击刑」。
JI_XING = {"戊": 3, "己": 2, "庚": 8, "辛": 9, "壬": 4, "癸": 4}

# 十干克应（天盘＋地盘 → 象意）。只收高频正解，未收的按「干象组合」直读并标 ※
GE = {
    ("乙", "乙"): "日奇伏吟，只宜安分守己", ("乙", "丙"): "奇仪顺遂，吉星迁官进职",
    ("乙", "丁"): "奇仪相佐，文书事吉", ("乙", "戊"): "阴害阳门，不利求财",
    ("乙", "己"): "日奇入墓，门凶事凶", ("乙", "庚"): "日奇被刑，争讼不休",
    ("乙", "辛"): "青龙逃走，奴仆拐带、六畜皆伤",
    ("乙", "壬"): "日奇入天罗，尊卑悖乱", ("乙", "癸"): "华盖逢星，宜遁迹修道",
    ("丙", "乙"): "日月并行，公私皆吉", ("丙", "丙"): "月奇悖师，文书逼迫",
    ("丙", "丁"): "月奇朱雀，文书信息至", ("丙", "戊"): "飞鸟跌穴，谋为洞彻",
    ("丙", "己"): "火悖入墓，文书阻隔", ("丙", "庚"): "荧入太白，贼必退（火克金，主退守）",
    ("丙", "辛"): "丙辛相合，谋事可成但须防私情", ("丙", "壬"): "火入天罗，为客不利",
    ("丙", "癸"): "华盖悖师，阴人害事",
    ("丁", "乙"): "人遁吉格，贵人加官进爵", ("丁", "丙"): "星随月转，贵人越级高升",
    ("丁", "丁"): "奇入太阴，文书即至", ("丁", "戊"): "青龙转光，官人升迁",
    ("丁", "己"): "火入勾陈，奸私仇冤", ("丁", "庚"): "文书阻隔（半路夫妻之象）",
    ("丁", "辛"): "朱雀入狱，罪人释囚", ("丁", "壬"): "五神互合，丁壬合化木，感情回暖",
    ("丁", "癸"): "朱雀投江，文书口舌、信息隔绝",
    ("戊", "乙"): "青龙合灵，门吉事吉", ("戊", "丙"): "青龙返首，大吉之格",
    ("戊", "丁"): "青龙耀明，谒贵求名", ("戊", "戊"): "伏吟，凡事不利",
    ("戊", "己"): "贵神入狱，公私皆不吉", ("戊", "庚"): "值符飞宫，吉事不吉",
    ("戊", "辛"): "青龙折足，吉门生助尚可谋", ("戊", "壬"): "龙入天牢，凡事不吉",
    ("戊", "癸"): "青龙华盖，合中有冲",
    ("己", "乙"): "墓神不明，宜遁迹藏形", ("己", "丙"): "火悖地户，男吉女凶",
    ("己", "丁"): "朱雀入墓，文书词讼", ("己", "戊"): "犬遇青龙，谋为遂意",
    ("己", "己"): "地户逢鬼，病者难愈", ("己", "庚"): "刑格，求谋不利",
    ("己", "辛"): "游魂入墓，易招阴人", ("己", "壬"): "地网高张，奸私仇冤",
    ("己", "癸"): "地刑玄武，词讼不休",
    ("庚", "乙"): "太白逢星，退吉进凶", ("庚", "丙"): "太白入荧，贼必来（须防患）",
    ("庚", "丁"): "亭亭之格，因私害事、官讼", ("庚", "戊"): "伏宫格，破财、被压制伏藏难受",
    ("庚", "己"): "官符刑格，官讼不休", ("庚", "庚"): "太白同宫，战则两伤",
    ("庚", "辛"): "白虎干格，凶事牵连", ("庚", "壬"): "太白入天牢，退守为宜",
    ("庚", "癸"): "大格，冲突阻隔、规则被破坏",
    ("辛", "乙"): "白虎猖狂，家败人亡（婚恋主分手）", ("辛", "丙"): "干合悖师，因财致讼",
    ("辛", "丁"): "狱神得奇，囚人释囚", ("辛", "戊"): "困龙被伤，破财、事受阻",
    ("辛", "己"): "入狱自刑，错误行为招致不良后果", ("辛", "庚"): "白虎出力，凶事不退",
    ("辛", "辛"): "伏吟自刑，自我损耗", ("辛", "壬"): "凶蛇入狱，内部恶性竞争",
    ("辛", "癸"): "天牢华盖，日月失明、裁决判定",
    ("壬", "乙"): "小蛇得势，事有生机", ("壬", "丙"): "水蛇入火，有理说不出",
    ("壬", "丁"): "干合蛇刑，牵连易生", ("壬", "戊"): "小蛇化龙，谋求升华",
    ("壬", "己"): "凶蛇入狱（壬己置换，主变动、交换）", ("壬", "庚"): "太白擒蛇，刑狱公平",
    ("壬", "辛"): "腾蛇相缠，纵得吉门亦难安", ("壬", "壬"): "蛇入地罗，内忧外患",
    ("壬", "癸"): "幼女奸淫，丑闻不利",
    ("癸", "乙"): "华盖逢星，贵人得手", ("癸", "丙"): "华盖悖师，贵贱不择",
    ("癸", "丁"): "腾蛇夭矫，文书口舌（家宅制度气氛异常）", ("癸", "戊"): "天乙会合，吉门事吉",
    ("癸", "己"): "华盖地户，公私皆阻", ("癸", "庚"): "太白入网，是非缠绕",
    ("癸", "辛"): "网盖天牢，裁决、判定、下岗", ("癸", "壬"): "复见腾蛇，嫁娶不宜",
    ("癸", "癸"): "天网四张，病讼皆凶",
}

def _gen(target: str, src: str) -> bool:
    """五行相生：src 生 target"""
    s = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
    return s.get(src) == target


def _ke(target: str, src: str) -> bool:
    """五行相克：src 克 target"""
    s = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
    return s.get(src) == target


def _palace_traits(r, p):
    """单宫派生属性：门迫/宫迫/入墓/击刑/空亡/马星/值符/值使/天盘地盘关系"""
    tg = r["tian_gan"].get(p, "-")
    dg = r["earth"].get(p, "-")
    st = r["tian_star"].get(p, "-")
    mn = r["men"].get(p, "-")
    gd = r["gods"].get(p, "-")
    wx = PALACE_WX[p]
    out = {"tg": tg, "dg": dg, "st": st, "mn": mn, "gd": gd, "wx": wx, "tags": []}

    # 门宫关系
    if mn in MEN_WX:
        mwx = MEN_WX[mn]
        # ⚠️ 方向易错：_gen(target, src) 是「src 生 target」，_ke 同理。
        #   门克宫＝门迫｜宫克门＝宫迫｜门生宫｜宫生门｜比和。
        if _ke(wx, mwx):
            out["men_gong"] = "门迫"          # 门克宫
        elif _ke(mwx, wx):
            out["men_gong"] = "宫迫"          # 宫克门
        elif _gen(wx, mwx):
            out["men_gong"] = "门生宫"        # 门生宫
        elif _gen(mwx, wx):
            out["men_gong"] = "宫生门"        # 宫生门
        else:
            out["men_gong"] = "比和"

    # 星宫关系（§00 S06：星能给予落宫多少）
    if st:
        swx = STAR_WX.get(st.split("/")[0], "")
        if swx:
            # ⚠️ 方向易错：_gen(target, src) ＝ src 生 target，_ke 同理。
            #   原文只给两支带「态」的判语：**星生宫＝旺**、**宫生星＝废**；
            #   星克宫／宫克星 原书未定义旺衰态，只标关系名，不自造后缀。
            #   边界：星在宫论的是九星旺衰（我生之月），与八节旺衰无关，两把尺不可串。
            if _gen(wx, swx):        # swx 生 wx ＝ 星生宫
                out["star_gong"] = "星生宫（旺）"
            elif _gen(swx, wx):      # wx 生 swx ＝ 宫生星
                out["star_gong"] = "宫生星（废）"
            elif _ke(wx, swx):       # swx 克 wx ＝ 星克宫（原书未定义态，只标关系）
                out["star_gong"] = "星克宫"
            elif _ke(swx, wx):       # wx 克 swx ＝ 宫克星（原书未定义态，只标关系）
                out["star_gong"] = "宫克星"
            else:
                out["star_gong"] = "比和"

    # 入墓（三层）：宫墓（落宫地支＝墓位）／时支墓（时支＝墓位，只论时干）／真墓（两墓同犯）
    #   「时支墓」按「时干入墓」立义：只有当干即本局时干时才成立——
    #   否则戌时会把乙丙戊三个干的每一处落宫都标成时支墓，噪声淹没主线。
    mu_palace, mu_hour, zhen_mu = [], [], []
    for label, gan in (("天盘", tg), ("地盘", dg)):
        g = (gan or "-")[0]
        if g not in GAN_MU:
            continue
        in_palace = ZHI_PALACE.get(GAN_MU[g]) == p
        in_hour = (GAN_MU[g] == r["time_zhi"] and g == r["time_gan"])
        if in_palace:
            mu_palace.append(f"{label}{g}入墓")
        elif g in GAN_MU_WX and ZHI_PALACE.get(GAN_MU_WX[g]) == p:
            mu_palace.append(f"{label}{g}入五行墓")
        if in_hour:
            mu_hour.append(f"{label}{g}入时支墓")
        if label == "天盘" and in_palace and in_hour:
            zhen_mu.append(g)
    if mu_palace:
        out["tags"].append("、".join(mu_palace))
    if mu_hour:
        out["tags"].append("、".join(mu_hour))
    if zhen_mu:
        out["tags"].append("真墓" + "".join(zhen_mu) + "（宫墓＋时支墓，冲不开）")

    # 六仪击刑：只能「上刑下」——天盘六仪刑落宫地支。
    #   同宫地盘干**不判**（地盘为静；「宫支刑天干」方向相反，原书明确否定）。
    #   唯一例外：中五的地盘干（寄入那一位）——寄入＝相对该宫为外来者，可刑。
    #   书例：中五壬寄入巽四 → 「巽宫寄入壬击刑」；中五己寄入坤二 → 「己寄入在坤击刑」。
    ji_labels = []
    g = (tg or "-")[0]
    if g in JI_XING and JI_XING[g] == p:
        ji_labels.append(f"{g}击刑")
    jg = (r.get("jiru_gan") or "-")[0]
    if jg in JI_XING and JI_XING[jg] == p and r.get("jiru_palace") == p and jg != g:
        ji_labels.append(f"寄入{jg}击刑")
    if ji_labels:
        out["tags"].append("、".join(ji_labels))

    # 空亡 / 马星 / 值符值使
    kong = [z for z in set(list(r["kong"]) + list(r["day_kong"])) if ZHI_PALACE.get(z) == p]
    if kong:
        day_only = all(z in r["day_kong"] for z in kong) and not any(z in r["kong"] for z in kong)
        tag = "日空" if day_only else "空亡"
        out["tags"].append(tag + "".join(sorted(kong, key="子丑寅卯辰巳午未申酉戌亥".index)))
    if ZHI_PALACE.get(r["ma"]) == p:
        out["tags"].append("马星")
    if p == r["zf_star_palace"]:
        out["tags"].append("值符")
    if p == r["zf_men_palace"]:
        out["tags"].append("值使")

    # 真空（S36）：日空宫与时空宫**同宫或互为对宫** → 填实/冲实皆不可解，
    #   定应期时不得再取填冲为节点（`00` 卡片 12 S36）。**关系两端都标**，便于一眼看出是
    #   哪两宫结成真空（同宫时只一处）。
    _OPP = {1: 9, 9: 1, 2: 8, 8: 2, 3: 7, 7: 3, 4: 6, 6: 4}
    _dkp = {ZHI_PALACE[z] for z in r["day_kong"] if z in ZHI_PALACE}
    _tkp = {ZHI_PALACE[z] for z in r["kong"] if z in ZHI_PALACE}
    _zk = (_dkp & _tkp) | ({_OPP[q] for q in _dkp} & _tkp)
    if _zk:
        _zk = _zk | {q for q in _dkp if _OPP[q] in _tkp or q in _tkp}
    if p in _zk:
        out["tags"].append("真空")

    # 天盘 / 地盘 十干关系
    a, b = (tg or "-")[0], (dg or "-")[0]
    if a != "-" and b != "-":
        out["ge"] = GE.get((a, b)) or (
            f"{a}+{b}" + ("（{a}生{b}）".format(a=a, b=b) if _gen(GAN_WX.get(b, ""), GAN_WX.get(a, "")) else "") )
        if (a, b) not in GE:
            aw, bw = GAN_WX.get(a, ""), GAN_WX.get(b, "")
            if _gen(aw, bw):
                out["ge"] = f"{a}+{b}（天盘生地盘，我付出/推动）"
            elif _ke(aw, bw):
                out["ge"] = f"{a}+{b}（天盘克地盘，我主动压制）"
            elif _gen(bw, aw):
                out["ge"] = f"{a}+{b}（地盘生天盘，我得助）"
            elif _ke(bw, aw):
                out["ge"] = f"{a}+{b}（地盘克天盘，我受制）"
            else:
                out["ge"] = f"{a}+{b}（同气比和，未通气）"
        if a == b:
            out["ge"] += "｜伏吟（同宫同干）"
    return out


LIUQIN_ORDER = ["父母", "兄弟", "子孙", "妻财", "官鬼"]


def _liuqin(r):
    """六亲宫位／六亲星（唯一口径：以「值符星」五行为我）。

    原文「符星在宫化六亲」「直符星入宫化六亲」——
      **生我＝父母｜同我＝兄弟｜我生＝子孙｜我克＝妻财｜克我＝官鬼**。
    ⚠️ 不可拿「值符宫」的五行当「我」：宫与星五行常不同
       （如天心金落离九火宫），错认则官鬼整盘错位。
    中五无星无门无神，判读寄坤二，故宫位列表不含 5。
    """
    star = (r["zf_star"] or "").split("/")[0]
    me = STAR_WX.get(star, "")
    out = {"star": star, "wx": me, "gong": {}, "star_of": {}}
    if not me:
        return out
    rev_sheng = {v: k for k, v in _SHENG.items()}   # 生我者
    rev_ke = {v: k for k, v in _KE.items()}         # 克我者
    rel_wx = {
        "父母": rev_sheng[me],   # 生我
        "兄弟": me,              # 同我
        "子孙": _SHENG[me],      # 我生
        "妻财": _KE[me],         # 我克
        "官鬼": rev_ke[me],      # 克我
    }
    for qin, wx in rel_wx.items():
        out["gong"][qin] = [p for p in (1, 2, 3, 4, 6, 7, 8, 9) if PALACE_WX[p] == wx]
        out["star_of"][qin] = [s for s, swx in STAR_WX.items() if swx == wx]
    return out


def _sanyuan(r):
    """三元宫（唯一口径）：
    元神＝旬首六仪在地盘所落之宫（中五寄坤二）——时辰定旬首，旬首为气运之根；
    值符＝值符星落宫（即时干在地盘之宫）；
    天乙＝时干在天盘所落之宫（时干为甲则遁于值符，同值符宫）。
    """
    yuan_shen = r.get("yuan_shen_palace")
    zf = r["zf_star_palace"]
    ty = r.get("tian_yi_palace")
    return yuan_shen, zf, ty


WX_PALACE = {1: "水", 2: "土", 3: "木", 4: "木", 6: "金", 7: "金", 8: "土", 9: "火"}
_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def _rel(a, b):
    """b 对 a 的作用：生我 / 我生 / 克我 / 我克 / 比和。"""
    wa, wb = WX_PALACE.get(a), WX_PALACE.get(b)
    if not wa or not wb:
        return ""
    if wa == wb:
        return "比和"
    if _SHENG[wb] == wa:
        return "生"      # b 生 a
    if _SHENG[wa] == wb:
        return "泄"      # a 生 b
    if _KE[wb] == wa:
        return "克"      # b 克 a
    return "耗"          # a 克 b


def _flow(y, z, t):
    """卦气形态（三元两两生克 · §1.1 ＋《随师录》「三元卦气」段）。

    方向口径：
      **顺（递）**＝元神→值符→天乙，气往外走；**回**＝天乙→值符→元神，气往回聚。
      · 递生＝元神生值符、值符生天乙          → 顺生，越走越旺
      · 递克＝元神克值符、值符克天乙          → 以克推进（原文「步步推进、稳打稳扎、不可急进」）
      · 回生＝值符生元神、天乙生值符          → 聚气于元神（原文「能量汇聚在元神，需要重头开始」）
      · 回克＝值符克元神、天乙克值符          → 克气逆回元神
    纯生或纯克（同一机制）＝一气贯通、能量纯清；同向生克并见＝值符宫为能量转换器；
    一去一回＝收敛（两端皆汇聚值符）或发散（自值符分向两端）。

    ⚠️ 判据只看三元两两生克（§1.1），不以九宫环形相邻替代——相邻≠生克。
    """
    if None in (y, z, t):
        return "（三日元不全，略）"
    wy, wz, wt = WX_PALACE.get(y), WX_PALACE.get(z), WX_PALACE.get(t)
    if not all((wy, wz, wt)):
        return "中点落中五（寄坤二），按寄宫论"

    r1, r2 = _rel(y, z), _rel(z, t)      # r1: 值符对元神的作用；r2: 天乙对值符的作用
    #   泄＝元神生值符 / 耗＝元神克值符 / 生＝值符生元神 / 克＝值符克元神
    #   泄＝值符生天乙 / 耗＝值符克天乙 / 生＝天乙生值符 / 克＝天乙克值符
    parts = [f"元神{PALACE_NAME[y]}{wy}", f"值符{PALACE_NAME[z]}{wz}", f"天乙{PALACE_NAME[t]}{wt}"]

    tags = []
    if len({y, z, t}) < 3:
        tags.append("三元有重合宫（能量集中一处）")
    if y == t:
        tags.append("首尾同位")

    # ① 一气贯通 · 能量纯清（三元纯生或纯克，推动方式唯一）
    if r1 == "泄" and r2 == "泄":
        core = "三元顺生（一气贯通：元神生值符、值符生天乙，越走越旺）"
    elif r1 == "生" and r2 == "生":
        core = "三元回生（一气贯通：气逆流聚于元神，底子厚、须从头补）"
    elif r1 == "耗" and r2 == "耗":
        core = "三元递克（一气贯通：以克推进，步步推进、稳打稳扎，不可急进）"
    elif r1 == "克" and r2 == "克":
        core = "三元回克（一气贯通：克气逆回元神）"
    # ② 同向生克并见：仍属一气贯通，值符宫转为能量转换器
    elif {r1, r2} == {"泄", "耗"}:
        core = "一气贯通·顺向生克并见（值符宫为能量转换器，过程波折但仍畅通）"
    elif {r1, r2} == {"生", "克"}:
        core = "一气贯通·回向生克并见（值符宫为能量转换器，过程波折但仍畅通）"
    # ③ 一去一回：收敛（两端皆汇聚值符）/ 发散（自值符分向两端）
    elif r1 in ("泄", "耗") and r2 in ("生", "克"):
        core = "卦气收敛（元神与天乙的信息皆汇聚值符宫）：阻滞、困顿、束缚"
    elif r1 in ("生", "克") and r2 in ("泄", "耗"):
        core = "卦气发散（信息自值符宫分向元神与天乙）：扩散、耗损、多头推进"
    # ④ 比和段：不通气
    elif r1 == "比和" and r2 == "比和":
        core = "三元全比和（不通气、混沌，须引动破局）"
    elif r1 == "比和" or r2 == "比和":
        core = "三元含比和段（一段不通气，须引动）"
    else:
        core = "三元生克混杂（中段见阻，流通不畅）"

    head = " → ".join(parts)
    tail = "；".join(tags)
    return f"{head}｜{core}" + (f"；{tail}" if tail else "")


def render(y=None, m=None, d=None, h=None, mi=0, nian=None, compact=False):
    if y is None:
        dt = datetime.now(qi_men.CN_TZ).replace(tzinfo=None)
    else:
        dt = datetime(y, m, d, h or 0, mi or 0)
    r = qi_men.main(dt)
    r["dt"] = dt
    R = []
    P = R.append
    ZHI = "子丑寅卯辰巳午未申酉戌亥"

    # ── 一、基础信息
    P("## 📋 排盘")
    P("")
    P(f"**四柱**：{r['year_gz']} {r['month_gz']} {r['day_gz']} {r['time_gz']}"
      f"（年/月/日/时，北京时间 UTC+8）｜**节气**：{r['jq']}"
      f"（交接 {r['jq_moment'].strftime('%Y-%m-%d %H:%M') if r.get('jq_moment') else '—'}）"
      f"｜**{'阳' if r['yang'] else '阴'}遁{r['ju']}局**｜起局口径 **拆补法·符头定元（符头{r['fht']}）**")
    P(f"｜**值符**：{r['zf_star']}（{r['zf_star_palace']}{PALACE_NAME[r['zf_star_palace']]}宫）"
      f"｜**值使**：{r['zf_men']}（{r['zf_men_palace']}{PALACE_NAME[r['zf_men_palace']]}宫）"
      f"｜**旬首**：{r['xunshou']}（{r['xs_yi']}）"
      f"｜**日空**：{''.join(r['day_kong'])}／**时空**：{''.join(r['kong'])}"
      f"｜**马星**：{r['ma']}（{PALACE_NAME[ZHI_PALACE[r['ma']]]}{ZHI_PALACE[r['ma']]}）")
    if r.get("an_gan"):
        P("｜**暗干层**：已布（见表格各宫「暗」字）")
    P("")

    # ── 二、九宫表
    cells = {p: _palace_traits(r, p) for p in range(1, 10)}
    dz = r.get("an_gan", {})
    head = "| 巽4 | 离9 | 坤2 |\n|---|---|---|"
    P(head)
    def cell(p):
        c = cells[p]
        s = f"**{c['tg']}/{c['dg']}** · {c['st']} · **{c['mn']}** · {c['gd']}"
        if dz.get(p):
            s += f" · 暗{c['tg'] and dz[p] or dz[p]}"
        if c["tags"]:
            s += "｜「" + "、".join(c["tags"]) + "」"
        return s
    P(f"| {cell(4)} | {cell(9)} | {cell(2)} |")
    P(f"| 震3 | 中5 | 兑7 |")
    _jp = r.get("jiru_palace") or 2
    P(f"| {cell(3)} | 地盘{r['earth'][5]}（无门无星无神）· 干随天禽寄入{PALACE_NAME[_jp]}{_jp}宫 | {cell(7)} |")
    P(f"| 艮8 | 坎1 | 乾6 |")
    P(f"| {cell(8)} | {cell(1)} | {cell(6)} |")
    P("")

    # ── 三、门星宫关系表
    P("**门·星·宫关系（门迫/宫迫/星旺衰）**")
    P("")
    P("| 宫 | 门 | 门↔宫 | 星 | 星↔宫 | 天盘/地盘克应 |")
    P("|---|---|---|---|---|---|")
    for p in LAYOUT:
        if p == 5:
            continue
        c = cells[p]
        P(f"| {p}{PALACE_NAME[p]}（{c['wx']}） | {c['mn']}（{MEN_WX.get(c['mn'],'—')}） | "
          f"{c.get('men_gong','—')} | {c['st']} | {c.get('star_gong','—')} | {c.get('ge','—')} |")
    P("")

    # ── 四、十干克应逐条（不重复上表，只列有专属象意的）
    named = [(p, cells[p]["ge"]) for p in LAYOUT if p != 5 and (cells[p]["ge"] or "").split("（")[0] in
             {f"{a}+{b}" for (a, b) in GE}]
    if named and not compact:
        P("**十干克应（有专属象意者）**")
        P("")
        for p, ge in named:
            P(f"- {p}{PALACE_NAME[p]}：{ge}")
        P("")

    # ── 五、格局扫描（诈假遁 / 三奇 / 伏吟）
    if not compact:
        P("**格局扫描**")
        P("")
        hits = []
        # 全盘伏吟：天盘干与地盘干逐宫相同
        fuyin = all(r["tian_gan"].get(p) == r["earth"].get(p) for p in range(1, 10) if p != 5)
        if fuyin:
            hits.append("**全盘伏吟**：九宫天盘干＝地盘干，星门俱在本地——事多是「原地打转、有心未动」；"
                        "伏吟局要动，须在局上找动宫（马星/值使）或以人动破之")
        # 三诈：三吉门（开休生）+ 三奇（乙丙丁）+ 三隐神（太阴/六合/九地）
        for p in LAYOUT:
            if p == 5:
                continue
            c = cells[p]
            tg = (c["tg"] or "-")[0]
            if c["mn"] in ("开", "休", "生") and tg in "乙丙丁" and c["gd"] in ("太阴", "六合", "九地"):
                hits.append(f"{p}{PALACE_NAME[p]}：三诈之格（{c['mn']}门+{tg}+{c['gd']}）——真实意图不外露，"
                            f"宜{'借智谋' if c['gd']=='太阴' else ('借势合作' if c['gd']=='六合' else '借环境低调')}")
            # 五假·天假：景门+三奇+九天
            if c["mn"] == "景" and tg in "乙丙丁" and c["gd"] == "九天":
                hits.append(f"{p}{PALACE_NAME[p]}：天假格——宜公开、按程序、公事公办")
            # 五假·地假：杜门+丁己癸+三隐神
            if c["mn"] == "杜" and tg in "丁己癸" and c["gd"] in ("九地", "太阴", "六合"):
                hits.append(f"{p}{PALACE_NAME[p]}：地假格——宜暗中进行、私下协调，不宜公开")
            # 五假·鬼假：死门+丁己癸+三隐神
            if c["mn"] == "死" and tg in "丁己癸" and c["gd"] in ("九地", "太阴", "六合"):
                hits.append(f"{p}{PALACE_NAME[p]}：鬼假格——附带阴影/旧事未了，事有隐情")
        # 三奇临吉门：文档里只有「三奇到（吉星吉门三奇到，八神虽凶亦无妨之一）」这一口径
        #   （见 `00` S23），并没有叫「三奇得使／三奇升殿」的格局——不得自造格名。
        for p in LAYOUT:
            if p == 5:
                continue
            c = cells[p]
            tg = (c["tg"] or "-")[0]
            if tg in "乙丙丁" and c["mn"] in ("开", "休", "生"):
                hits.append(f"{p}{PALACE_NAME[p]}：{tg}奇临{c['mn']}门（三奇到吉门，吉象加成）")
        if hits:
            for x in hits:
                P(f"- {x}")
        else:
            P("- 无诈/假/遁成格")
        P("")

    # ── 六、三元与卦气
    ys, zf, ty = _sanyuan(r)
    P("**三元与卦气**")
    P("")
    _ys_ji = ("｜⚠ 元神本在中宫＝**元神无气**，判读宫取寄宫坤二"
              if r.get("yuan_shen_in_center") else "")
    P(f"- 元神宫（旬首{r['xunshou']}之{r['xs_yi']}地盘位＝根源/过去）：**{ys}{PALACE_NAME[ys]}宫**"
      f"（{r['earth'].get(ys)}/{cells[ys]['tg']}·{cells[ys]['mn']}）{_ys_ji}")
    P(f"- 值符宫（现在/中期枢纽）：**{zf}{PALACE_NAME[zf]}宫**（{cells[zf]['tg']}/{cells[zf]['dg']}·{cells[zf]['mn']}）")
    _ty_ji = ("｜⚠ 时干落中五，中五无门无星无神，**按寄宫坤二判读**"
              if r.get("time_gan_in_center") else "")
    P(f"- 天乙宫（时干{r['time_gan']}天盘位＝未来/结果）：**{ty}{PALACE_NAME[ty]}宫**"
      f"（{cells[ty]['tg']}/{cells[ty]['dg']}·{cells[ty]['mn']}）{_ty_ji}")
    P(f"- 卦气形态：{_flow(ys, zf, ty)}")
    P("")

    # ── 七、用神落宫速查
    P("**用神落宫速查**")
    P("")
    dg = r["day_gan"]
    tg = r["time_gan"]
    def loc(gan, in_center=False, palace=None, note=""):
        if gan == "甲":
            # 日干甲按「六甲遁六仪」取宫（palace 由 qi_men 算好）；
            # 时干甲＝时旬旬首，其天盘宫即值符宫。
            if palace:
                return f"{palace}{PALACE_NAME[palace]}宫{note}"
            return f"{r['zf_star_palace']}{PALACE_NAME[r['zf_star_palace']]}宫（时干甲＝旬首，同值符宫）"
        for p in range(1, 10):
            if p != 5 and r["tian_gan"].get(p) == gan:
                return f"{p}{PALACE_NAME[p]}宫"
        if in_center:
            return "2坤二宫（中五寄坤二；中五无门无星无神，按坤二判读）"
        for p in range(1, 10):
            if p != 5 and (r["tian_gan"].get(p) or "").startswith(gan):
                return f"{p}{PALACE_NAME[p]}宫"
        # 天盘不见 → 查地盘。中五那颗干不落在中五，按「干随天禽寄入」之宫定
        if r.get("jiru_gan") == gan:
            _jp = r.get("jiru_palace") or 2
            return f"{_jp}{PALACE_NAME[_jp]}宫（中五寄入，随天禽）"
        for p in range(1, 10):
            if p != 5 and r["earth"].get(p) == gan:
                return f"{p}{PALACE_NAME[p]}宫（仅在地盘）"
        return "—"
    _dg_p = r.get("day_gan_palace")
    _tg_p = r.get("time_gan_palace")
    _dg_note = ("（甲午之甲遁辛；中五寄坤二）" if dg == "甲" and r.get("day_gan_in_center")
                else ("（甲遁六仪：查日旬旬首所遁之仪）" if dg == "甲" else ""))
    P(f"- 日干 **{dg}**（自己）：**{loc(dg, r.get('day_gan_in_center'), _dg_p, _dg_note)}**")
    P(f"- 时干 **{tg}**（所问之事）：**{loc(tg, r.get('time_gan_in_center'), _tg_p)}**")
    P(f"- 值符 {r['zf_star']}：**{r['zf_star_palace']}{PALACE_NAME[r['zf_star_palace']]}宫**"
      f"｜值使 {r['zf_men']}：**{r['zf_men_palace']}{PALACE_NAME[r['zf_men_palace']]}宫**")
    open_p = next((p for p in range(1, 10) if r["men"].get(p) == "开"), None)
    sheng_p = next((p for p in range(1, 10) if r["men"].get(p) == "生"), None)
    xiu_p = next((p for p in range(1, 10) if r["men"].get(p) == "休"), None)
    liuhe_p = next((p for p in range(1, 10) if r["gods"].get(p) == "六合"), None)
    if open_p:
        P(f"- 开门（工作/公事）：**{open_p}{PALACE_NAME[open_p]}宫**")
    if sheng_p:
        P(f"- 生门（财利/生机）：**{sheng_p}{PALACE_NAME[sheng_p]}宫**")
    if xiu_p:
        P(f"- 休门（休养/低调）：**{xiu_p}{PALACE_NAME[xiu_p]}宫**")
    if liuhe_p:
        P(f"- 六合（合作/感情/婚姻）：**{liuhe_p}{PALACE_NAME[liuhe_p]}宫**")
    if nian:
        P(f"- 年命 **{nian}**：**{loc(nian)}**")
    # 六亲宫位（以符星五行为我；供工作/婚姻/疾病等取用神）
    lq = _liuqin(r)
    if lq["wx"]:
        _g = lambda ps: "、".join(f"{p}{PALACE_NAME[p]}" for p in ps) or "—"
        P(f"- **六亲（以值符星 {lq['star']}＝{lq['wx']} 为我）**："
          f"官鬼 {_g(lq['gong']['官鬼'])}（克我）｜"
          f"父母 {_g(lq['gong']['父母'])}（生我）｜"
          f"子孙 {_g(lq['gong']['子孙'])}（我生）｜"
          f"妻财 {_g(lq['gong']['妻财'])}（我克）｜"
          f"兄弟 {_g(lq['gong']['兄弟'])}（同我）")
        P(f"  - 官鬼星：{'、'.join('天' + s for s in lq['star_of']['官鬼']) or '—'}"
          f"｜父母星：{'、'.join('天' + s for s in lq['star_of']['父母']) or '—'}"
          f"｜子孙星：{'、'.join('天' + s for s in lq['star_of']['子孙']) or '—'}"
          f"｜妻财星：{'、'.join('天' + s for s in lq['star_of']['妻财']) or '—'}")
        if r["zf_star_palace"] in lq["gong"]["官鬼"]:
            P("  - ⚠ **符入官鬼宫**：晋升/求职氛围吻合，按 `30-工作.md` 卡片 2 判")
        P("  - 值使门不论六亲（只论生克与执行力）；六亲以符星定，**不可拿值符宫五行当我**")
    P("")
    P("> 排盘由 scripts/chart.py 生成；结论按 §四-0 段式写法（一问一段＋结论），不在此处下断语。")
    return "\n".join(R)


def main_cli():
    import argparse
    ap = argparse.ArgumentParser(description="奇门遁甲完整排盘渲染（Markdown）")
    ap.add_argument("Y", nargs="?", type=int)
    ap.add_argument("M", nargs="?", type=int)
    ap.add_argument("D", nargs="?", type=int)
    ap.add_argument("H", nargs="?", type=int)
    ap.add_argument("Min", nargs="?", type=int, default=0)
    ap.add_argument("--nian", type=str, default=None, help="年命天干（如 丙）")
    ap.add_argument("--compact", action="store_true", help="只出盘与三元，省略克应/格局明细")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        if a.json:
            import json
            dt = datetime.now(qi_men.CN_TZ).replace(tzinfo=None) if a.Y is None else \
                datetime(a.Y, a.M, a.D, a.H or 0, a.Min or 0)
            r = qi_men.main(dt)
            r["dt"] = dt
            ys, zf, ty = _sanyuan(r)
            out = {k: v for k, v in r.items() if k != "dt"}
            out["dt"] = dt.strftime("%Y-%m-%d %H:%M")
            out["palaces"] = {str(p): {k: v for k, v in _palace_traits(r, p).items()} for p in range(1, 10)}
            out["sanyuan"] = {"yuanshen": ys, "zhifu": zf, "tianyi": ty, "flow": _flow(ys, zf, ty)}
            print(json.dumps(out, ensure_ascii=False, default=str))
        else:
            print(render(a.Y, a.M, a.D, a.H, a.Min, nian=a.nian, compact=a.compact))
    except Exception as exc:
        print(f"[chart] 排盘失败：{exc}", file=sys.stderr)
        return 2
    return 0



if __name__ == "__main__":
    raise SystemExit(main_cli())
