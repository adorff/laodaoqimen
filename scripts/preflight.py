#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
加载清单生成器（preflight.py）——把「该读哪个文件」从判断题变成查表题

为什么要有这个脚本
------------------
SKILL.md §0.3 的路由矩阵回答的是同一个问题：
这一局该读哪几份 references。这张表要求模型「先扫盘、再比对、再决定」，
而扫盘（空亡/入墓/击刑/门迫/克应/诈假遁）恰恰是最容易漏的一步——漏了就没有第二次机会。

本脚本把这一步交给代码：起局 → 扫盘 → 命中事项 → 直接打印「必读 / 条件读 / 不读」清单。
模型只需照单 Read，不必再靠肉眼比对路由矩阵。

用法
----
    python "<SKILL_ROOT>/scripts/preflight.py"                       # 当前北京时间，不判事项
    python "<SKILL_ROOT>/scripts/preflight.py" 2026 11 16 0 20
    python "<SKILL_ROOT>/scripts/preflight.py" 2026 11 16 0 20 --ask "他还会回来吗，什么时候"
    python "<SKILL_ROOT>/scripts/preflight.py" ... --nian 丙          # 附年命落宫
    python "<SKILL_ROOT>/scripts/preflight.py" ... --json            # 机器可读

输出只含「读什么、为什么读」，不含断语。清单依据 SKILL.md §0.3，路由矩阵改动时本文件的
CATS / 触发映射须同步。
"""
from __future__ import annotations

import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qi_men  # noqa: E402
import chart  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PALACE_NAME = qi_men.PALACE_NAME
LAYOUT = [4, 9, 2, 3, 5, 7, 8, 1, 6]
OPPOSITE = {1: 9, 9: 1, 2: 8, 8: 2, 3: 7, 7: 3, 4: 6, 6: 4}

REF_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "references")


def file_lines(name):
    """返回参考文件总行数，便于清单展示文件规模。"""
    try:
        with open(os.path.join(REF_DIR, name), encoding="utf-8") as f:
            return len(f.read().split("\n"))
    except OSError:
        return 0


def _tag(name, must_read):
    n = file_lines(name)
    if not n:
        return "〔缺文件〕"
    return "〔全 %d 行｜必读＝全文〕" % n if must_read else "〔全 %d 行｜条件读＝仅所引卡片区间〕" % n

# 事项识别：按 §0.2 识别词表整理。顺序＝优先级，先命中先归（多命中按 §0.6 裁决）。
# 每项：(类别, 关键词, P1 文件, 用神提示, 章节)
CATS = [
    ("疾病健康", "病 生病 确诊 体检 手术 住院 ICU 抢救 病危 生死 治好 疼痛 吃药 绝症 身体 医院 健康",
     "10-疾病.md", "天芮（分伤/灾/病/害）", "卡片 1–12 / 索引"),
    ("胎产怀孕", "怀孕 备孕 保胎 胎停 流产 男孩女孩 预产期 顺产 剖腹产 几时生 试管 孩子能不能保住 胎",
     "40-胎产.md", "九地(胎神)·九天(产神)·子女星", "卡片 1–8 / 索引（Gate 1 空亡优先）"),
    ("婚姻感情", "分手 复合 在一起 喜欢我 表白 桃花 相亲 正缘 结婚 领证 离婚 出轨 外遇 外面有人 有人了 有别人 别人 第三者 小三 情人 二婚 冷暴力 暧昧 劈腿 多头 脚踏两只船 海王 感情 婚姻 还会回来吗 回心转意 回不回来 回来找我 复婚 断联 拉黑 冷淡 不理我 他还爱我 好感 有意思吗 对我有意思 有感觉 心动 喜欢我吗 中意 看上我 暧昧期 有没有戏",
     "20-婚姻.md", "六合·乙庚（问正缘/婚期加癸）", "§一 用神与判读速查 / 卡片 1–9 / 索引"),
    ("走失寻物", "丢了 找不着 走丢 失踪 寻人 寻物 失物 钥匙 证件 身份证 手机 钱包 跑丢 还能找到吗 找回来 还能找回来 丢的 在哪儿 被谁拿了",
     "50-出行走失.md", "六合+时干+卦气宫；结局复核九地＋天乙", "卡片 6–9（用神/核心判断/结局复核；Gate 5 必做）"),
    ("出行", "出差 旅游 搬家 归期 什么时候回来 航班 延误 能不能出发 路上 顺不顺 几时到 见面 会面 约见 碰面 碰头 拜访",
     "50-出行走失.md", "九天(出)·九地(归)·值使", "卡片 1–5（用神/核心判断/直使路线）"),
    ("考试升学", "考试 笔试 面试发挥 中考 高考 考研 考公 考编 考证 升学 录取 分数线 能不能过 答辩 论文发表 成绩",
     "70-考试.md", "景门·天辅·白虎/杜门", "卡片 1–7 / 索引"),
    ("官非诉讼", "官司 诉讼 被起诉 被告 纠纷 被抓 拘留 立案 举报 坐牢 牢狱 缓刑 自首 会不会有事",
     "100-办事官非.md", "辛·丙·白虎·伤门", "卡片 4–6（象意解读）"),
    ("办事托关系", "托关系 找人办 走后门 打点 求人 审批 盖章 签字 能不能办成 通融",
     "100-办事官非.md", "庚癸·值符死门（破局）", "卡片 1–3"),
    ("财运", "财运 赚钱 投资 炒股 股票 期货 生意 项目款 欠款 回款 讨债 借钱 分红 回本 合同款 这笔钱",
     "80-财运射覆.md", "财星(气运)／财宫(落地)", "卡片 1–5（用神与核心判断/完整断法）"),
    ("工作事业", "工作 求职 投递 offer 面试 升职 晋升 升迁 调岗 跳槽 转行 离职 辞职 被裁 裁员 失业 待业 降薪 停薪 竞标 投标 谈判 谈薪 工资 薪水 绩效 仕途 编制 考公 创业 副业 行业 事业 职业 职场 岗位 前景 合作 合伙 同事 小人 穿小鞋 领导态度 客户 甲方 乙方 洽谈 对接",
     "30-工作.md", "开门宫＋官鬼宫/星", "卡片 1–24 / 索引"),
    ("领导上司", "领导 老板 上司 一把手 二把手 顶头上司",
     "30-工作.md", "年干·壬·甲·丙·辛", "卡片 16（领导用神）"),
    ("射覆猜物", "猜 包里是什么 照片里是什么 这东西是什么 刚发生了什么 测来意 现在在干嘛 射覆",
     "80-财运射覆.md", "卦气宫＋常理", "卡片 6–8（核心判断/取象对照卡）"),
    ("术语机理", "空亡是什么意思 旬空 入墓怎么理解 墓库 寄宫 孤虚 反吟 伏吟 门迫 五不遇时 直符直使 值符值使 三元 十干克应 诈假遁 格局怎么解 什么意思",
     "00-核心概念.md", "视概念而定", "卡片 1–13（4.1–4.13）"),
]
OVERLAY = {"应期": "什么时候 多久 哪天 哪月 几号 应期 何时 多久能 "
                     "近期 最近 这阵子 这段时间 接下来 之后 后面 往后 下一步 未来 将来 "
                     "今年 明年 下半年 上半年 下个月 这个月 月底 年底 月初 年中 年前 开春",
           "运筹": "怎么办 如何化解 改善 选个日子 择吉 哪个方向 用什么办法 要不要 怎么弄"}


def _hit(text, words):
    return [w for w in words.split() if w and w in text]


def scan(r):
    """扫盘：返回 {标记: [说明]}，供清单触发使用。"""
    cells = {p: chart._palace_traits(r, p) for p in range(1, 10)}
    out = {}

    kong = []
    for p in LAYOUT:
        if p == 5:
            continue
        for t in cells[p]["tags"]:
            if "空亡" in t or "日空" in t:
                kong.append(f"{p}{PALACE_NAME[p]}·{t}")
    if kong:
        out["空亡"] = kong

    # 真空（S36）：日空宫与时空宫**同宫或互为对宫** → 空亡不可由填实/冲实化解。
    #   单列一档，供 TRIG_CARD 触发 `00` 卡片 12（S36）。结成真空的两宫都列出。
    _dkp = {chart.ZHI_PALACE[z] for z in r["day_kong"] if z in chart.ZHI_PALACE}
    _tkp = {chart.ZHI_PALACE[z] for z in r["kong"] if z in chart.ZHI_PALACE}
    _pair = (_dkp & _tkp) | {q for q in _dkp if OPPOSITE.get(q) in _tkp} | {q for q in _tkp if OPPOSITE.get(q) in _dkp}
    zhenkong = sorted(_pair)
    if zhenkong:
        out["真空"] = ["、".join(f"{p}{PALACE_NAME[p]}" for p in zhenkong)
                       + "·日空与时空同宫/对宫（填实冲实皆不可解）"]

    # ⚠️ 门迫/宫迫记在 cells[p]["men_gong"]，**不进 tags**（避免与 draw 的标记串重复）。
    #   故此处不能按 tags 扫，否则 TRIG_CARD 的「门迫/宫迫」两条永远不会触发。
    for key in ("入墓", "击刑", "门迫", "宫迫"):
        if key in ("门迫", "宫迫"):
            hit = [f"{p}{PALACE_NAME[p]}·{cells[p].get('men_gong')}"
                   for p in LAYOUT if p != 5 and cells[p].get("men_gong") == key]
        else:
            hit = [f"{p}{PALACE_NAME[p]}·{t}" for p in LAYOUT if p != 5
                   for t in cells[p]["tags"] if key in t]
        if hit:
            out[key] = hit

    ge = [f"{p}{PALACE_NAME[p]}·{cells[p].get('ge', '').split('｜')[0]}"
          for p in LAYOUT if p != 5 and cells[p].get("ge", "").split("（")[0].startswith(
              tuple(f"{a}+{b}" for (a, b) in chart.GE))]
    if ge:
        out["十干克应"] = ge

    fuyin = all(r["tian_gan"].get(p) == r["earth"].get(p) for p in range(1, 10) if p != 5)
    if fuyin:
        out["伏吟"] = ["全盘伏吟（天盘干＝地盘干）"]
    fanyin = all(r["tian_gan"].get(p) == r["earth"].get(OPPOSITE[p]) for p in range(1, 10) if p != 5)
    if fanyin:
        out["反吟"] = ["全盘反吟（天盘干＝对宫地盘干）"]

    zha = []
    for p in LAYOUT:
        if p == 5:
            continue
        c = cells[p]
        tg = (c["tg"] or "-")[0]
        if c["mn"] in ("开", "休", "生") and tg in "乙丙丁" and c["gd"] in ("太阴", "六合", "九地"):
            zha.append(f"{p}{PALACE_NAME[p]} 三诈")
        if c["mn"] == "景" and tg in "乙丙丁" and c["gd"] == "九天":
            zha.append(f"{p}{PALACE_NAME[p]} 天假")
        if c["mn"] == "杜" and tg in "丁己癸" and c["gd"] in ("九地", "太阴", "六合"):
            zha.append(f"{p}{PALACE_NAME[p]} 地假")
        if c["mn"] == "死" and tg in "丁己癸" and c["gd"] in ("九地", "太阴", "六合"):
            zha.append(f"{p}{PALACE_NAME[p]} 鬼假")
    if zha:
        out["诈假遁"] = zha

    # 寄宫：用神/元神落中五 → 寄坤二（中五无门无星无神）
    ji = []
    if r.get("yuan_shen_in_center"):
        ji.append("元神本在中宫（无气）→ 判读取寄宫坤二")
    if r.get("day_gan_in_center"):
        ji.append(f"日干{r['day_gan']}落中五 → 寄坤二")
    if r.get("time_gan_in_center"):
        ji.append(f"时干{r['time_gan']}落中五 → 寄坤二（天乙宫同）")
    if ji:
        out["寄宫"] = ji

    # 不遇时：时干同性克日干（阳克阳／阴克阴）
    _YANG = "甲丙戊庚壬"
    dg, tg_ = r["day_gan"], r["time_gan"]
    if (dg in chart.GAN_WX and tg_ in chart.GAN_WX
            and (dg in _YANG) == (tg_ in _YANG)
            and chart._ke(chart.GAN_WX[dg], chart.GAN_WX[tg_])):
        out["不遇时"] = [f"时干{tg_}同性克日干{dg}（五不遇时：违愿、推迟，非必凶）"]

    jigong = [f"{p}{PALACE_NAME[p]}" for p in LAYOUT if p != 5 and p in
              (r["zf_star_palace"], r["zf_men_palace"], r.get("yuan_shen_palace"), r.get("tian_yi_palace"))]
    out["_三元用神宫"] = jigong
    return out, cells


# 盘面触发 → `00` 卡片对应关系（§0.3 触发条件）
# ⚠️ 只放 `00-核心概念.md` 里**真有**的卡片。击刑/自刑 在 `00` 没有正文（只有卡片 2 的一句
#    「六仪击刑当该仪为旬首时更凶」），定义在 `01-格局.md` 卡片 8–10，故单列 TRIG_CARD_01，
#    否则会把「击刑」指去 `00` 卡片 12（该卡是入墓·空亡·寄宫精细化），读半天读不到击刑。
TRIG_CARD = {"空亡": "卡片 1", "真空": "卡片 12 S36（不可解者）", "入墓": "卡片 2",
             "寄宫": "卡片 3", "伏吟": "卡片 5", "反吟": "卡片 5",
             "门迫": "卡片 7", "宫迫": "卡片 7", "不遇时": "卡片 9"}

TRIG_CARD_01 = {"击刑": "卡片 8＝六仪击刑／卡片 9＝自刑／卡片 10＝巳申合刑"}


def route(ask, flags):
    """按 §0.3 触发条件出清单。返回 (必读, 条件读, 不读, 叠加)。"""
    txt = ask or ""
    must, cond = [], []
    cats = []
    for name, words, f, yong, sec in CATS:
        hits = _hit(txt, words)
        if hits:
            cats.append((name, f, yong, sec, hits))

    # 术语/机理：纯概念问句只读 `00`；与具体事项同问则 `00` 与 P1 并读
    names = [c[0] for c in cats]
    term = "术语机理" in names
    if term:
        cats = [c for c in cats if c[0] != "术语机理"]

    # 多事项：全部命中模块均为必读（🚀-4），§0.6 只裁主次、不裁读不读
    if cats:
        name, f, yong, sec, hits = cats[0]
        must.append((f, f"事项＝{name}（命中：{'、'.join(hits[:3])}）｜用神 {yong}｜{sec}"))
        for name, f, yong, sec, hits in cats[1:]:
            idx = next((i for i, m in enumerate(must) if m[0] == f), None)
            if idx is not None:
                # 出行/走失、办事/官非同属一册：合并为一条，但两事项都要断
                must[idx] = (f, must[idx][1] + f"｜并见{name}（{'、'.join(hits[:2])}，同册合并）")
            else:
                must.append((f, f"第二事项＝{name}（命中：{'、'.join(hits[:2])}）"
                                f"｜§0.6 裁主次、两册都须读完｜用神 {yong}｜{sec}"))
    if term:
        must.append(("00-核心概念.md",
                     "术语/机理（纯概念问句只读本册，不断事）" if not cats
                     else "同问术语/机理：先按 `00` 定概念，再回 P1 断事"))

    overlay = []
    for k, words in OVERLAY.items():
        if _hit(txt, words):
            overlay.append(k)

    # 「面试」常双看：录取归工作（开门），发挥归考试（景门/天辅）——§0.6-3
    if "面试" in txt and any(m[0] == "30-工作.md" for m in must):
        if not any(c[0] == "70-考试.md" for c in cond):
            cond.append(("70-考试.md", "面试常双看（§0.6-3）：录取看开门、发挥看景门/天辅，按问法取主次"))
        i30 = next(i for i, m in enumerate(must) if m[0] == "30-工作.md")
        must[i30] = (must[i30][0], must[i30][1] + "｜面试双看：同读 70")

    # P2：盘面触发（寄宫 / 不遇时 亦在 §0.3 触发词内）
    trig = [k for k in TRIG_CARD if k in flags]
    if trig:
        cond.append(("00-核心概念.md",
                     f"盘见 {'、'.join(trig)}（" + " / ".join(f"{TRIG_CARD[k]} {k}" for k in trig) + "）"))
    if "十干克应" in flags:
        cond.append(("01-格局.md", f"盘见专属克应 {len(flags['十干克应'])} 处（卡片 1–2 速查 / 卡片 12 主客方向）"))
    if "诈假遁" in flags:
        cond.append(("01-格局.md", f"盘见 {len(flags['诈假遁'])} 处成格候选（卡片 13–18 成格与效力）"))
    trig01 = [k for k in TRIG_CARD_01 if k in flags]
    if trig01:
        cond.append(("01-格局.md", "盘见 " + "、".join(trig01) + "（"
                     + " / ".join(TRIG_CARD_01[k] for k in trig01)
                     + "）——击刑只论六仪、只能上刑下（同宫地盘干不判，中五寄入的干可判），三奇不入击刑"))
    if overlay:
        _why = (f"叠加维度：{'、'.join(overlay)}"
                "（🚀-4-2：含时间表述即必读且串行——卡片 1 总纲 → 卡片 12 锚定 → 卡片 13–21 运筹）")
        if "应期" in overlay:
            must.append(("03-应期运筹.md", _why))
        else:
            cond.append(("03-应期运筹.md", _why))
    if any("领导" in c[0] or "小人" in c[0] for c in cats):
        cond.append(("100-办事官非.md", "领导/小人分支（庚癸破局 vs 辛丙因财）"))
    if any(c[0] in ("走失寻物", "射覆猜物") for c in cats):
        cond.append(("110-三元要诀.md", "活物/死物之辨、能量焦点（K91 / K96 复核）"))

    # 同一文件既进必读又触发条件读 → 合并进必读，避免同一册列两遍
    merged = []
    for f, why in cond:
        idx = next((i for i, m in enumerate(must) if m[0] == f), None)
        if idx is not None:
            must[idx] = (f, must[idx][1] + "｜另：" + why)
        else:
            merged.append((f, why))
    cond = merged

    # 条件读内部同文件也可能被多次触发（如 01 同时中「十干克应／诈假遁／击刑」）→ 合一行
    dedup = []
    for f, why in cond:
        idx = next((i for i, c in enumerate(dedup) if c[0] == f), None)
        if idx is not None:
            dedup[idx] = (f, dedup[idx][1] + "；" + why)
        else:
            dedup.append((f, why))
    cond = dedup

    allf = {m[0] for m in must} | {m[0] for m in cond}
    rest = [f for f in ["00-核心概念.md", "01-格局.md", "03-应期运筹.md",
                        "04-心法口诀.md", "10-疾病.md", "20-婚姻.md", "30-工作.md", "40-胎产.md",
                        "50-出行走失.md", "70-考试.md", "80-财运射覆.md",
                        "100-办事官非.md", "110-三元要诀.md"] if f not in allf]
    return must, cond, rest, overlay


def build(r, ask=None, nian=None):
    flags, cells = scan(r)
    must, cond, rest, overlay = route(ask, flags)
    ys, zf, ty = chart._sanyuan(r)
    lines = []
    A = lines.append

    A(f"【四柱】{r['year_gz']} {r['month_gz']} {r['day_gz']} {r['time_gz']}"
      f"｜{'阳' if r['yang'] else '阴'}遁{r['ju']}局·{r['yuan']}元（{r['jq']}）")
    A(f"【符使】值符 {r['zf_star']}{r['zf_star_palace']}{PALACE_NAME[r['zf_star_palace']]}"
      f"｜值使 {r['zf_men']}{r['zf_men_palace']}{PALACE_NAME[r['zf_men_palace']]}"
      f"｜旬首 {r['xunshou']}({r['xs_yi']})")
    A(f"【三元】元神 {ys}{PALACE_NAME[ys]} → 值符 {zf}{PALACE_NAME[zf]} → 天乙 {ty}{PALACE_NAME[ty]}"
      f"（{chart._flow(ys, zf, ty)}）")
    A(f"【空马】时空{''.join(r['kong'])}｜日空{''.join(r['day_kong'])}｜马星{r['ma']}")
    if nian:
        for p in range(1, 10):
            if r["tian_gan"].get(p) == nian:
                A(f"【年命】{nian} 落 {p}{PALACE_NAME[p]}（天盘）")
                break

    A("")
    A("【盘面触发】" + ("｜".join(
        f"{k}：" + "、".join(v[:4]) for k, v in flags.items() if not k.startswith("_")) or "无"))
    A(f"【事项】{'（未给原话，只按盘面出 P2 清单）' if not ask else ' / '.join([m[1].split('（')[0].replace('第二事项＝', '').replace('事项＝', '') for m in must])}")
    A("")
    A("【必读】" + ("（未识别事项 —— 先按 §0.2 手工归类，再回填本清单）" if not must else ""))
    for f, why in must:
        A(f"  references/{f} {_tag(f, True)} —— {why}")
    A("【条件读】" + ("（无）" if not cond else ""))
    for f, why in cond:
        A(f"  references/{f} {_tag(f, False)} —— {why}")
    if overlay:
        A(f"【叠加】{'、'.join(overlay)}（必答，不可省略）")
    A(f"【不读】{'、'.join(x.split('-')[0] for x in rest) if rest else '无'}")
    A("")
    A("【应跑】" + ("draw.py 出图 ＋ chart.py 内检（Step 1）")
      + ("＋ calendar_check.py 日期锚定（要给具体公历应期）" if "应期" in overlay else ""))
    return "\n".join(lines)


def main_cli():
    import argparse
    ap = argparse.ArgumentParser(description="奇门加载清单生成器（读哪个文件、为什么读）")
    ap.add_argument("Y", nargs="?", type=int)
    ap.add_argument("M", nargs="?", type=int)
    ap.add_argument("D", nargs="?", type=int)
    ap.add_argument("H", nargs="?", type=int)
    ap.add_argument("Min", nargs="?", type=int, default=0)
    ap.add_argument("--ask", type=str, default=None, help="用户原话（用于事项归类与叠加维度）")
    ap.add_argument("--nian", type=str, default=None, help="年命天干")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        dt = (datetime.now(qi_men.CN_TZ).replace(tzinfo=None) if a.Y is None
              else datetime(a.Y, a.M, a.D, a.H or 0, a.Min or 0))
        r = qi_men.main(dt)
        r["dt"] = dt
        if a.json:
            import json
            flags, cells = scan(r)
            must, cond, rest, overlay = route(a.ask, flags)
            ys, zf, ty = chart._sanyuan(r)
            print(json.dumps({
                "dt": dt.strftime("%Y-%m-%d %H:%M"),
                "sizhu": [r["year_gz"], r["month_gz"], r["day_gz"], r["time_gz"]],
                "ju": f"{'阳' if r['yang'] else '阴'}{r['ju']}",
                "sanyuan": {"yuanshen": ys, "zhifu": zf, "tianyi": ty},
                "flags": {k: v for k, v in flags.items() if not k.startswith("_")},
                "must": [f for f, _ in must], "cond": [f for f, _ in cond],
                "skip": rest, "overlay": overlay,
            }, ensure_ascii=False))
        else:
            print(build(r, a.ask, a.nian))
    except Exception as exc:
        print(f"[preflight] 生成失败：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
