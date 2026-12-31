# -*- coding: utf-8 -*-
"""奇门遁甲起局排盘（拆补法 · 转盘 · 中五寄坤／禽芮同宫）

口径（当前唯一实现，不设其它选项）
  * 定局：拆补法·符头定元。节气取 `scripts/jieqi_table.py` 内嵌的 1900–2100 二十四节气
    **交接时刻表**（北京时间、精度到分钟、零依赖）；表外年份走通用近似兜底。
    交接日按**时刻**分判前后，不按整日换节气。
  * 换日：「子初换日」——23:00 起四柱归次日日柱，与 `03-应期运筹.md` 卡片 12 及日期锚定同源；
    节气判定仍用原始时刻，不受换日影响。
  * 地盘三奇六仪：戊起【局数所落之宫】，阳遁按宫数 1..9 顺布、阴遁逆布（9→1 循环）。
  * 天盘干／九星：沿**洛书八宫环**（坎1→艮8→震3→巽4→离9→坤2→兑7→乾6）前进 k 步，
    k＝旬首宫→值符宫；中五不转，禽芮同宫（禽随芮）。
  * 人盘八门：值使自旬首宫起，按宫数阳顺阴逆数至时支定落宫（中五计入，落中五者寄坤二），
    其余七门沿八宫环同幅跟转——**符使各走各的，不强行同宫**。
  * 八神：起于值符宫，阳遁顺环、阴遁逆环，依次安值符→腾蛇→太阴→六合→白虎→玄武→九地→九天。
  * 三元：元神＝旬首六仪地盘宫（中五寄坤二）、天乙＝时干天盘宫（时干为甲则同值符宫）。
  * 空亡：日柱旬空与时柱旬空分列；马星按时支。
  * 暗干（旁参层）：时干加值使宫，阳顺阴逆飞布九宫；时干为甲时改用旬首仪飞布。
  * 四柱：年柱以立春交接为界、月柱按十二节交接时刻＋五虎遁，日柱按换日后日期。
  * 时区：无参数起局固定北京时间 UTC+8，不随宿主机时区漂移；异常输出可读提示、不抛 traceback。

依赖：无（`lunar_python` 仅用于表外年份补充校验，装与不装结果一致）。
用法：`python "<SKILL_ROOT>/scripts/qi_men.py" [Y M D H [Min]] [--json]`；可被其它脚本 import。
"""
from datetime import datetime, date, timedelta, timezone
import os
import sys

CN_TZ = timezone(timedelta(hours=8))   # 北京时间 UTC+8，无需 tzdata

# 同目录数据模块（零依赖节气时刻表）。兼容直接运行 / import / runpy 三种加载方式。
try:
    import jieqi_table
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import jieqi_table

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
GZ60 = [GAN[i % 10] + ZHI[i % 12] for i in range(60)]
# 六甲遁六仪：日干为甲时，按该甲所遁之仪取天盘宫（甲不出现在天盘，必须换干再找）
JIA_DUN = {"甲子": "戊", "甲戌": "己", "甲申": "庚",
           "甲午": "辛", "甲辰": "壬", "甲寅": "癸"}

ANCHOR = date(1949, 10, 1)  # 甲子日

# 洛书八宫顺序（阳顺：坎1→艮8→震3→巽4→离9→坤2→兑7→乾6）
LUO_SHUN = [1, 8, 3, 4, 9, 2, 7, 6]
LUO_NI = [6, 7, 2, 9, 4, 3, 8, 1]   # 阴逆（LUO_SHUN 的反向）

PALACE_NAME = {1: "坎", 2: "坤", 3: "震", 4: "巽", 5: "中", 6: "乾", 7: "兑", 8: "艮", 9: "离"}
STAR_BASE = {1: "蓬", 2: "芮", 3: "冲", 4: "辅", 5: "禽", 6: "心", 7: "柱", 8: "任", 9: "英"}
MEN_BASE = {1: "休", 2: "死", 3: "伤", 4: "杜", 6: "开", 7: "惊", 8: "生", 9: "景"}  # 5空
GODS = ["值符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"]
SYMBOLS = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]  # 三奇六仪

# 节气 -> (阴阳遁, [上,中,下]局)
JIEQI_JU = {
    "冬至": ("阳", [1, 7, 4]), "小寒": ("阳", [2, 8, 5]), "大寒": ("阳", [3, 9, 6]),
    "立春": ("阳", [8, 5, 2]), "雨水": ("阳", [9, 6, 3]), "惊蛰": ("阳", [1, 7, 4]),
    "春分": ("阳", [3, 9, 6]), "清明": ("阳", [4, 1, 7]), "谷雨": ("阳", [5, 2, 8]),
    "立夏": ("阳", [4, 1, 7]), "小满": ("阳", [5, 2, 8]), "芒种": ("阳", [6, 3, 9]),
    "夏至": ("阴", [9, 3, 6]), "小暑": ("阴", [8, 2, 5]), "大暑": ("阴", [7, 1, 4]),
    "立秋": ("阴", [2, 5, 8]), "处暑": ("阴", [1, 4, 7]), "白露": ("阴", [9, 3, 6]),
    "秋分": ("阴", [7, 1, 4]), "寒露": ("阴", [6, 9, 3]), "霜降": ("阴", [5, 8, 2]),
    "立冬": ("阴", [6, 9, 3]), "小雪": ("阴", [5, 8, 2]), "大雪": ("阴", [4, 7, 1]),
}

# 节气数据统一由 scripts/jieqi_table.py 提供：1900–2100 全 24 节气交接时刻，
# 北京时间、精度到分钟、零依赖；装不装 lunar_python 结果一致。

# 表外年份（<1900 或 >2100）兜底：24 节气通用近似日期（公历，误差约 1 天）。
# 仅在「年份超出 1900–2100 且无 lunar_python」时启用，来源标记 approx。
APPROX_JIEQI = [
    ("小寒", 1, 5), ("大寒", 1, 20), ("立春", 2, 4), ("雨水", 2, 19),
    ("惊蛰", 3, 5), ("春分", 3, 20), ("清明", 4, 5), ("谷雨", 4, 20),
    ("立夏", 5, 5), ("小满", 5, 21), ("芒种", 6, 6), ("夏至", 6, 21),
    ("小暑", 7, 7), ("大暑", 7, 23), ("立秋", 8, 7), ("处暑", 8, 23),
    ("白露", 9, 7), ("秋分", 9, 23), ("寒露", 10, 8), ("霜降", 10, 23),
    ("立冬", 11, 7), ("小雪", 11, 22), ("大雪", 12, 7), ("冬至", 12, 21),
]


def approx_jieqi(y, m, d):
    """通用近似节气：1900–2100 任意年份均返回距起局日最近的节气名。"""
    cur = date(y, m, d)
    cands = []
    for yy in (y - 1, y, y + 1):
        for name, mm, dd in APPROX_JIEQI:
            try:
                dt = date(yy, mm, dd)
            except ValueError:
                continue
            if dt <= cur:
                cands.append((name, dt))
    if not cands:
        return None
    return max(cands, key=lambda x: x[1])[0]


def gz_day(d: date) -> str:
    return GZ60[(d - ANCHOR).days % 60]


def gz_hour(day_gan: str, hour: int) -> str:
    WUSHU = {"甲": "甲", "己": "甲", "乙": "丙", "庚": "丙", "丙": "戊", "辛": "戊",
             "丁": "庚", "壬": "庚", "戊": "壬", "癸": "壬"}
    zi = (hour + 1) // 2 % 12
    start = GAN.index(WUSHU[day_gan])
    return GAN[(start + zi) % 10] + ZHI[zi]


_LUNAR_TABLE_CACHE = {}   # yy -> {节气名: date}


def _get_jieqi_dates(yy):
    """取某公历年的节气「时刻」表（缓存，datetime 精度），仅保留中文 24 节气。"""
    if yy in _LUNAR_TABLE_CACHE:
        return _LUNAR_TABLE_CACHE[yy]
    moments = {}
    try:
        from lunar_python import Solar, Lunar
        for mm in (6, 12):
            try:
                s = Solar.fromYmdHms(yy, mm, 15, 12, 0, 0)
                l = s.getLunar()
                t = l.getJieQiTable()
            except Exception:
                continue
            for name in t:
                if name not in JIEQI_JU:
                    continue
                v = t.get(name)
                if v is None:
                    continue
                try:
                    dt = datetime(int(v.getYear()), int(v.getMonth()), int(v.getDay()),
                                  int(v.getHour() or 0), int(v.getMinute() or 0),
                                  int(v.getSecond() or 0))
                except Exception:
                    continue
                if 1900 <= dt.year <= 2100:
                    moments[name] = dt
    except Exception:
        pass
    _LUNAR_TABLE_CACHE[yy] = moments
    return moments


# ---- 四柱（年柱 / 月柱）-------------------------------------------------
# 十二「节」为月建分界；按公历年内先后排列。
JIE_12 = [("小寒", "丑"), ("立春", "寅"), ("惊蛰", "卯"), ("清明", "辰"),
          ("立夏", "巳"), ("芒种", "午"), ("小暑", "未"), ("立秋", "申"),
          ("白露", "酉"), ("寒露", "戌"), ("立冬", "亥"), ("大雪", "子")]
# 五虎遁：年干 -> 正月（寅月）月干
WUHU = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚",
        "辛": "庚", "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}
# 月建顺序，用于从正月顺推月干
YUE_JIAN = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]


def gz_year(cur: datetime) -> str:
    """年柱：以立春交接时刻为界，立春之前属上一年。"""
    lichun = jieqi_table.jieqi_moment(cur.year, "立春")
    yy = cur.year if (lichun is None or cur >= lichun) else cur.year - 1
    return GZ60[(yy - 4) % 60]


def gz_month(cur: datetime, year_gz: str) -> str | None:
    """月柱：按十二节交接时刻定月建，五虎遁定月干（交接前后分判，非整日换月）。"""
    cands = []
    for yy in (cur.year - 1, cur.year, cur.year + 1):
        for nm, zhi in JIE_12:
            dt = jieqi_table.jieqi_moment(yy, nm)
            if dt is not None and dt <= cur:
                cands.append((dt, nm, zhi))
    if not cands:
        return None
    zhi = max(cands, key=lambda x: x[0])[2]
    start = GAN.index(WUHU[year_gz[0]])
    return GAN[(start + YUE_JIAN.index(zhi)) % 10] + zhi


def four_pillars(cur: datetime, pillar_date: date):
    """返回 (年柱, 月柱, 日柱, 时柱)。

    年/月柱按起局实际时刻与节气交接时刻分判；日/时柱按 pillar_date
    （子初换日后的四柱归属日）计算，与 calendar_check.py 口径一致。
    """
    yg = gz_year(cur)
    mg = gz_month(cur, yg)
    dg = gz_day(pillar_date)
    tg = gz_hour(dg[0], cur.hour)
    return yg, mg, dg, tg


def current_jieqi(y, m, d, h=0, mi=0):
    """返回 (节气名, 来源, 交接时刻)。

    统一以 scripts/jieqi_table.py 的 1900–2100 交接时刻表为准（北京时间、精度到分钟、
    零依赖）：装不装 lunar_python 都走同一份数据，不存在「有库按时刻、无库按整日」的分叉。
    """
    cur = datetime(y, m, d, h, mi)
    # 1) 内嵌时刻表（1900–2100，含跨年的上一年冬至）
    pairs = []
    for yy in (y - 1, y, y + 1):
        for name, dt in jieqi_table.moments_of(yy).items():
            pairs.append((name, dt))
    hit = [p for p in pairs if p[1] <= cur]
    if hit:
        name, dt = max(hit, key=lambda x: x[1])
        return name, "jieqi_table", dt
    # 2) 表外年份（<1900 / >2100）：尝试 lunar_python 实时表
    lib_pairs = []
    for yy in (y - 1, y, y + 1, y + 2):
        for name, dt in _get_jieqi_dates(yy).items():
            lib_pairs.append((name, dt))
    hit2 = [p for p in lib_pairs if p[1] <= cur]
    if hit2:
        name, dt = max(hit2, key=lambda x: x[1])
        return name, "lunar_python", dt
    # 3) 通用近似：仍给出可用节气，避免崩溃
    approx = approx_jieqi(y, m, d)
    if approx:
        return approx, "approx", None
    return None, "none", None


def main(dt: datetime):
    Y, M, D, H, MIN = dt.year, dt.month, dt.day, dt.hour, dt.minute
    stamp_date = date(Y, M, D)
    # 「子初换日」：23:00 起四柱归次日（与 calendar_check.py / 03-应期运筹.md 卡片 12 同源）。
    # 节气判定仍用原始时刻，不受换日影响。
    zi_chu = (H >= 23)
    pillar_date = stamp_date + timedelta(days=1) if zi_chu else stamp_date
    day_gz = gz_day(pillar_date)
    day_gan, day_zhi = day_gz[0], day_gz[1]
    time_gz = gz_hour(day_gan, H)
    time_gan, time_zhi = time_gz[0], time_gz[1]
    year_gz, month_gz, _, _ = four_pillars(dt, pillar_date)

    jq, jq_src, jq_moment = current_jieqi(Y, M, D, H, MIN)
    if jq is None:
        # 极端兜底：宁可标注近似口径，也不让流程因缺依赖而中断
        jq, jq_src, jq_moment = (approx_jieqi(Y, M, D) or "冬至"), "approx", None
    yinyang, jus = JIEQI_JU[jq]
    # 符头（甲/己日）-> 上中下元：四仲(子午卯酉)上元、四孟(寅申巳亥)中元、四季(辰戌丑未)下元
    day_idx = GZ60.index(day_gz)
    fht = GZ60[day_idx - (day_idx % 5)]
    fht_zhi = fht[1]
    si_zhong = set("子午卯酉")
    si_meng = set("寅申巳亥")
    yuan = "上" if fht_zhi in si_zhong else ("中" if fht_zhi in si_meng else "下")
    ju = jus[{"上": 0, "中": 1, "下": 2}[yuan]]
    yang = (yinyang == "阳")

    # 1) 地盘三奇六仪：戊起【局数所落之宫】，阳遁按宫数 1..9 顺布、阴遁逆布（9→1 循环）。
    #    起点必须随局数走；写死「阳1宫／阴9宫」会让除阳遁1局、阴遁9局外的整盘错位。
    seq = []
    _p = ju
    for _ in range(9):
        seq.append(_p)
        _p = (_p % 9 + 1) if yang else ((_p - 2) % 9 + 1)
    earth = {p: SYMBOLS[i] for i, p in enumerate(seq)}

    # 2) 旬首（时辰）
    t_idx = GZ60.index(time_gz)
    xunshou = GZ60[t_idx - (t_idx % 10)]
    xs_yi = {"甲子": "戊", "甲戌": "己", "甲申": "庚", "甲午": "辛", "甲辰": "壬", "甲寅": "癸"}[xunshou]
    xunshou_palace = [p for p in range(1, 10) if earth.get(p) == xs_yi][0]

    # 3) 值符星 / 值使门（地盘旬首宫之星辰门）
    #    旬首落中五时，中宫无门，按"中五寄坤二"取坤二之死门为值使
    zf_star = STAR_BASE[xunshou_palace]
    zf_men = MEN_BASE.get(xunshou_palace) or MEN_BASE[2]

    # 3.1) 值使门落宫：自旬首宫起，按阳顺阴逆数宫数（1..9，中五计入）至时支当值。
    #     符与使各走各的：把值使与值符当同宫处理，等于强行「符使同宫」。
    _step = (ZHI.index(time_zhi) - ZHI.index(xunshou[1])) % 12
    _ps = xunshou_palace
    for _ in range(_step):
        _ps = (_ps % 9 + 1) if yang else ((_ps - 2) % 9 + 1)
    shi_center = 2 if _ps == 5 else _ps          # 值使落中五者寄坤二

    # 4) 时干宫 = 地盘时干所在 -> 值符随时干
    #    时干为甲（甲子/甲戌/甲申/甲午/甲辰/甲寅时）：甲遁不见，寄于值符（旬首）之下
    if time_gan == "甲":
        time_gan_palace = xunshou_palace
    else:
        time_gan_palace = [p for p in range(1, 10) if earth.get(p) == time_gan][0]
    zf_star_palace = time_gan_palace

    # 中五寄坤：值符/旬首落中五宫时，寄于坤二宫（转盘铁律），避免旋转序无 5
    zf_in_center = (zf_star_palace == 5)
    xs_in_center = (xunshou_palace == 5)
    zf_center = 2 if zf_in_center else zf_star_palace
    xs_center = 2 if xs_in_center else xunshou_palace

    # 旋转顺序：阳用 LUO_SHUN，阴用 LUO_NI；内容沿该顺序"前进 k 步"
    order = LUO_SHUN if yang else LUO_NI
    # k = 旬首宫 -> 值符宫 在该顺序中的前进步数（值符星与值使门同宫，k 共用）
    k = (order.index(zf_center) - order.index(xs_center)) % 8

    # 5) 天盘干 + 天盘星：地盘/星基 沿 order 前进 k
    tian_gan, tian_star = {}, {}
    for j, p in enumerate(order):
        src = order[(j - k) % 8]          # 从 src 宫转来
        tian_gan[p] = earth[src]
        tian_star[p] = STAR_BASE[src]
    tian_gan[5] = earth[5]                # 中五不转，壬寄

    # 6) 八门（人盘）：整体随「值使门」转——值使自旬首宫走到值使落宫，其余七门同幅跟转。
    #    人盘的步长 k_men 由「旬首宫→值使落宫」的洛书顺位差得出，与天盘的 k 分开算；
    #    若跟着天盘的 k 转，等于把天盘与人盘绑死，值使永远与值符同宫。
    k_men = (LUO_SHUN.index(shi_center) - LUO_SHUN.index(xs_center)) % 8
    men = {}
    for j, hp in enumerate(LUO_SHUN):
        door = MEN_BASE.get(hp)
        if door is None:
            continue
        men[LUO_SHUN[(j + k_men) % 8]] = door

    # 7) 八神：值符在 zf_center（中五寄坤后实为坤二），沿 order 依次安八神。
    #    八神须随遁阴阳定顺逆：阳遁顺环、阴遁逆环——固定按阳遁序排会让阴遁局整圈反向错位。
    gods = {}

    # 阴遁时 order 已是 LUO_NI（逆），八神须随之逆转；阳遁用 LUO_SHUN 正转
    _GO_ORDER = [order[(order.index(zf_center) + i) % 8] for i in range(8)]
    for _i, _p in enumerate(_GO_ORDER):
        gods[_p] = GODS[_i]

    # 8) 中五 禽：禽芮同宫（禽落到芮旋转后所在宫）
    #    中五的地盘干随之寄入该宫（口诀：中宫寄干）——书例三则互证：中五壬、禽芮落巽四，
    #    书面记作「壬开门丙／禽芮癸」并断「巽宫寄入壬击刑」（壬之本刑即在巽四）；
    #    另两例中五丁、禽芮落乾六/巽四，书面同样把「丁」写在该宫门旁。
    #    故此干落宫 = 禽芮宫，可参与击刑判定（寄入＝相对该宫为外来者，方向仍是「外刑内」）。
    rui_home = 2  # 芮固定坤2
    rui_target_palace = order[(order.index(rui_home) + k) % 8]
    tian_star[rui_target_palace] = "芮/禽"
    jiru_gan = earth[5]
    jiru_palace = rui_target_palace

    # 9) 空亡、马星
    xs_zi = ZHI.index(xunshou[1])
    kong = [ZHI[(xs_zi + 10) % 12], ZHI[(xs_zi + 11) % 12]]   # 时空
    day_xs = GZ60[day_idx - (day_idx % 10)]
    dx_zi = ZHI.index(day_xs[1])
    day_kong = [ZHI[(dx_zi + 10) % 12], ZHI[(dx_zi + 11) % 12]]  # 日空
    ma_map = {"寅": "申", "午": "申", "戌": "申", "申": "寅", "子": "寅", "辰": "寅",
              "巳": "亥", "酉": "亥", "丑": "亥", "亥": "巳", "卯": "巳", "未": "巳"}
    ma = ma_map[time_zhi]

    # 10) 暗干（飞干）：时干加值使宫，阳顺阴逆飞布九宫（三奇六仪循环：戊己庚辛壬癸丁丙乙）。
    #     仅作旁参层，不参与用神/三元判断。时干为甲（甲遁不见）时改用旬首仪飞布，
    #     否则甲时（约 1/10 的局）暗干层会整层缺失。
    an_gan = {}
    _ag_src = time_gan if time_gan in SYMBOLS else (xs_yi if xs_yi in SYMBOLS else None)
    if _ag_src:
        _i0 = SYMBOLS.index(_ag_src)
        _ap = shi_center
        for _i in range(9):
            an_gan[_ap] = SYMBOLS[(_i0 + _i) % 9]
            _ap = (_ap % 9 + 1) if yang else ((_ap - 2) % 9 + 1)

    # 甲遁不见：甲不出现在天盘干集合中，须先按「六甲遁六仪」换成该甲所遁之仪再找天盘宫。
    #     日干甲→查日柱所在旬的旬首（甲子/甲戌/甲申/甲午/甲辰/甲寅）→ 对应 戊/己/庚/辛/壬/癸。
    #     ⚠ 不可一律取值符宫：值符所携之仪是「时旬」的甲，与日柱之甲常非同一甲
    #     （如甲午日 + 甲子时旬，值符携戊属甲子，日干应取辛），取错即整段主客颠倒。
    _day_xs = GZ60[day_idx - (day_idx % 10)]
    _day_eff = JIA_DUN[_day_xs] if day_gan == "甲" else day_gan
    day_raw = next((p for p in range(1, 10) if tian_gan.get(p) == _day_eff), None)
    if day_raw is None:
        day_raw = zf_center
    # 时干甲则必为时旬旬首（甲子/甲戌/…本身即旬首），值符所携之仪与之同，
    #     故天乙宫＝值符宫，直接取 zf_center 成立。
    time_raw = zf_center if time_gan == "甲" else next(
        (p for p in range(1, 10) if tian_gan.get(p) == time_gan), None)
    # 中五无门无星无神，天盘干/地盘干皆寄坤二（口诀：中宫寄干，地盘就在坤宫）。
    # 用神落中五一律按坤二判读，另留 *_in_center 标记，供正文注明「中五寄坤二」。
    day_gan_palace = 2 if day_raw == 5 else day_raw
    time_gan_palace_out = 2 if time_raw == 5 else time_raw

    # 11) 三元宫定位：元神＝旬首仪地盘宫、天乙＝时干天盘宫
    #     元神宫取「时辰定旬首」所得之宫（中五寄坤二），是符使的出发点，也是气运之根；
    #     天乙宫取「时干在天盘」所落之宫（时干为甲则遁于值符，同值符宫）。
    #     两处都不可取近似：元神按「日干地盘宫」取，甲日无解（约 10% 的局整段三元缺失）；
    #     天乙按「值符对宫」取，值符震时会把天乙判到兑，整条时间线错宫。
    # 元神本在中宫＝元神无气（口诀：真元神是中宫，元神也无气），判读宫仍取寄宫坤二
    yuan_shen_palace = 2 if xunshou_palace == 5 else xunshou_palace
    tian_yi_palace = time_gan_palace_out

    return dict(yang=yang, ju=ju, jq=jq, jq_src=jq_src, jq_moment=jq_moment,
                yuan=yuan, fht=fht, day_gz=day_gz, time_gz=time_gz,
                year_gz=year_gz, month_gz=month_gz,
                stamp_date=stamp_date, pillar_date=pillar_date, zi_chu=zi_chu,
                day_gan_palace=day_gan_palace, time_gan_palace=time_gan_palace_out,
                day_gan_eff=_day_eff, time_gan_eff=time_gan,
                yuan_shen_palace=yuan_shen_palace, tian_yi_palace=tian_yi_palace,
                day_gan_in_center=(day_raw == 5), time_gan_in_center=(time_raw == 5),
                yuan_shen_in_center=(xunshou_palace == 5),
                jiru_gan=jiru_gan, jiru_palace=jiru_palace,
                earth=earth, tian_gan=tian_gan, tian_star=tian_star, men=men, gods=gods, an_gan=an_gan,
                xunshou=xunshou, xs_yi=xs_yi, xunshou_palace=xunshou_palace,
                zf_star=zf_star, zf_men=zf_men, zf_star_palace=zf_center, zf_in_center=zf_in_center, k=k,
                zf_men_palace=shi_center, k_men=k_men,
                kong=kong, day_kong=day_kong, ma=ma, day_gan=day_gan, time_gan=time_gan,
                time_zhi=time_zhi, dt=dt)


def _palace_of_gan(r, gan):
    for p in range(1, 10):
        if r['tian_gan'].get(p) == gan:
            return 2 if p == 5 else p   # 中五寄坤二
    return None


def print_chart(r):
    dt = r['dt']
    _pn = lambda p: PALACE_NAME.get(p, "?")
    print("=== 四柱与排盘基础信息 ===")
    print(f"公历 {dt.year}-{dt.month:02d}-{dt.day:02d} {dt.hour:02d}:{dt.minute:02d}（北京时间 UTC+8）  "
          f"四柱 {r['year_gz']} {r['month_gz'] or '??'} {r['day_gz']} {r['time_gz']}  "
          f"节气 {r['jq']}({r['jq_src']})  {r['yuan']}元")
    if r.get('zi_chu'):
        print(f"子初换日：23:00 起四柱归次日 {r['pillar_date']}（日柱 {r['day_gz']}）；"
              "节气判定仍用原时刻，应期基准日取该日")
    if r.get('jq_moment'):
        _m = r['jq_moment']
        print(f"节气交接：{r['jq']} {_m.year}-{_m.month:02d}-{_m.day:02d} "
              f"{_m.hour:02d}:{_m.minute:02d}:{_m.second:02d}（按交接时刻定局，非整日换节气）")
    print(f"定局：{'阳遁' if r['yang'] else '阴遁'}{r['ju']}局"
          f"｜起局口径：拆补法·符头定元｜符头 {r['fht']}")
    print(f"值符 {r['zf_star']}（落{r['zf_star_palace']}{PALACE_NAME[r['zf_star_palace']]}宫"
          + ("·中五寄坤" if r.get('zf_in_center') else "") + f"）  "
          f"值使 {r['zf_men']}（落{r['zf_men_palace']}{PALACE_NAME[r['zf_men_palace']]}宫）  "
          f"旬首 {r['xunshou']}({r['xs_yi']})")
    _ys_note = "·本在中宫、元神无气、寄坤二" if r.get('yuan_shen_in_center') else "（旬首地盘）"
    _ty_note = "·中五寄坤二" if r.get('time_gan_in_center') else "（时干天盘）"
    print(f"三元：元神 {r['yuan_shen_palace']}{PALACE_NAME[r['yuan_shen_palace']]}宫{_ys_note} → "
          f"值符 {r['zf_star_palace']}{PALACE_NAME[r['zf_star_palace']]}宫（时干地盘） → "
          f"天乙 {r['tian_yi_palace']}{PALACE_NAME[r['tian_yi_palace']]}宫{_ty_note}")
    print(f"旋转步数 k(天盘)={r['k']}  k(人盘/门)={r['k_men']}（{'阳顺' if r['yang'] else '阴逆'}）")
    print(f"空亡：时空{'、'.join(r['kong'])}  日空{'、'.join(r['day_kong'])}  马星 {r['ma']}")
    if r.get('xunshou_palace') == 5:
        print("⚠ 旬首落中五（寄坤二）：值符取天禽、值使取死门，天盘干中信仪是否随禽同移"
              "各派不一（约 11% 的局会遇到）。此盘与排盘软件对照时可能出现一宫差异，宜以对方盘为准。")
    print("\n=== 九宫排盘（宫：天盘干/地盘干 · 星 · 门 · 神）===")
    layout = [4, 9, 2, 3, 5, 7, 8, 1, 6]  # 显示顺序 巽离坤/震中兑/艮坎乾
    zhi_palace = {"子": 1, "丑": 8, "寅": 8, "卯": 3, "辰": 4, "巳": 4,
                  "午": 9, "未": 2, "申": 2, "酉": 7, "戌": 6, "亥": 6}
    for p in layout:
        if p == 5:
            print(f"  中⑤：地盘{r['earth'][5]}(寄坤)")
            continue
        tg = r['tian_gan'].get(p, '-')
        dg = r['earth'].get(p, '-')
        st = r['tian_star'].get(p, '-')
        mn = r['men'].get(p, '-')
        gd = r['gods'].get(p, '-')
        tags = []
        if p == r['zf_star_palace']:
            tags.append("值符")
        if p == r['zf_men_palace']:
            tags.append("值使")
        if zhi_palace.get(r['ma']) == p:
            tags.append("马星")
        kong_hit = []
        for z in list(r['kong']) + list(r['day_kong']):
            if zhi_palace.get(z) == p and z not in kong_hit:
                kong_hit.append(z)
        if kong_hit:
            tags.append("空亡" + "".join(sorted(kong_hit, key=ZHI.index)))
        line = f"{p}{PALACE_NAME[p]}：{tg}/{dg} · {st} · {mn} · {gd}"
        if r.get('an_gan', {}).get(p):
            line += f" · 暗干{r['an_gan'][p]}"
        if tags:
            line += "  「" + "、".join(tags) + "」"
        print(line)
    _dg_ji = "·中五寄坤二" if r.get('day_gan_in_center') else ""
    _tg_ji = "·中五寄坤二" if r.get('time_gan_in_center') else ""
    tg_p = r.get('time_gan_palace') or _palace_of_gan(r, r['time_gan'])
    tg_note = (f"时干 {r['time_gan']}（遁于值符，落{tg_p}{_pn(tg_p)}宫）"
               if r['time_gan'] == '甲' else
               f"时干 {r['time_gan']}（天盘在 {tg_p}{_pn(tg_p)}宫{_tg_ji}）")
    dg_p = r.get('day_gan_palace') or _palace_of_gan(r, r['day_gan'])
    dg_note = (f"日干 {r['day_gan']}（甲遁{r.get('day_gan_eff','')}，天盘落{dg_p}{_pn(dg_p)}宫{_dg_ji}）"
               if r['day_gan'] == '甲' else
               f"日干 {r['day_gan']}（天盘在 {dg_p}{_pn(dg_p)}宫{_dg_ji}）")
    print(f"\n{dg_note}  {tg_note}")


def main_cli():
    import argparse
    ap = argparse.ArgumentParser(description="奇门遁甲起局排盘（拆补法·转盘）")
    ap.add_argument("Y", nargs="?", type=int, help="年")
    ap.add_argument("M", nargs="?", type=int, help="月")
    ap.add_argument("D", nargs="?", type=int, help="日")
    ap.add_argument("H", nargs="?", type=int, help="时")
    ap.add_argument("Min", nargs="?", type=int, default=0, help="分（默认0）")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出结果（便于被其它脚本调用）")
    args = ap.parse_args()
    try:
        if args.Y is None:
            # 无参数时固定用北京时间，不随宿主机/沙箱时区漂移
            dt = datetime.now(CN_TZ).replace(tzinfo=None)
        else:
            dt = datetime(args.Y, args.M, args.D, args.H or 0, args.Min or 0)
        r = main(dt)
        if args.json:
            import json
            print(json.dumps({k: v for k, v in r.items() if k != 'dt'},
                             ensure_ascii=False, default=str))
        else:
            print_chart(r)
    except Exception as exc:
        print(f"[qi_men] 起局失败：{exc}", file=sys.stderr)
        print("请检查输入是否为有效公历时间（1900–2100）；本工具无需安装第三方依赖。", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
