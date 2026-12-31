#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
奇门遁甲 · 九宫格卡片式排盘图（HTML/SVG 内联可视化）

用途
----
配合 `chart.py`：chart.py 出 Markdown 文本盘（可粘贴），本脚本出**可内联展示的九宫格卡片图**
（提问人一眼能看懂版式；每宫一行区块：宫位·五行 / 天盘干·地盘干 / 星·门 / 神 / 暗干·标记）。

为什么单独成脚本
----------------
九宫格版式每次手工写 HTML 都靠临场发挥，格子顺序、标记位置、配色（红＝凶标、蓝＝值符值使用神）
每次都不一样。本脚本固定版式，**只换数据不换结构**，保证同一技能输出的盘长得一样。

用法
----
    python "<SKILL_ROOT>/scripts/draw.py"                       # 当前北京时间
    python "<SKILL_ROOT>/scripts/draw.py" 2026 11 12 15 13
    python "<SKILL_ROOT>/scripts/draw.py" --nian 丙             # 附带年命高亮
    python "<SKILL_ROOT>/scripts/draw.py" --out chart.html      # 同时写文件（便于 present_files）

输出为**HTML 片段**（不含 html/head/body），可直接喂给 show_widget 内联渲染。

配色约定（与 §四-0 术语降级无关，仅版式层）
  · 中性：普通宫 —— 白底 + 0.5px 边框
  · 蓝（info）：值符/值使/日干所在宫 —— 淡蓝底
  · 红（danger）：空亡/击刑/入墓 —— 文字标红（不整格涂色，避免视觉噪音）
  · 灰（tertiary）：天盘干后的「/地盘干」、暗干行
"""
from __future__ import annotations

import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qi_men  # noqa: E402
from chart import _palace_traits, _sanyuan, _flow, PALACE_NAME, ZHI_PALACE  # noqa: E402

# 显示顺序：巽离坤 / 震中兑 / 艮坎乾
LAYOUT = [4, 9, 2, 3, 5, 7, 8, 1, 6]
WX = {1: "水", 2: "土", 3: "木", 4: "木", 5: "土", 6: "金", 7: "金", 8: "土", 9: "火"}
CN_NUM = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九"}
BAD_KEYS = ("空亡", "日空", "击刑", "入墓", "墓")


def _is_bad(tag: str) -> bool:
    return any(k in tag for k in BAD_KEYS)


def _cell(p, r, cells, dz, nian_palace=None):
    """生成单宫 HTML。p=5 出中五宫特殊样式。"""
    if p == 5:
        c = r["earth"].get(5, "-")
        qin = r.get("jiru_palace") or next((k for k, v in r["tian_star"].items() if "芮" in str(v)), 2)
        return (
            '<div style="border:0.5px solid var(--color-border-secondary); border-radius: var(--border-radius-md); '
            'padding:10px 12px; background: var(--color-background-secondary); display:flex; '
            'flex-direction:column; justify-content:center;">'
            '<div style="font-size:11px; color: var(--color-text-tertiary);">中五宫</div>'
            f'<div style="font-size:13px; color: var(--color-text-secondary); margin-top:6px; line-height:1.7;">'
            f'地盘{c}<br>无门无星无神<br>干随天禽寄入{PALACE_NAME[qin]}宫</div></div>'
        )

    c = cells[p]
    tg, dg = c["tg"], c["dg"]
    highlight = (p == r["zf_star_palace"]) or (p == r["zf_men_palace"]) or (p == r["day_gan_palace"])
    if highlight:
        box = ("border:0.5px solid var(--color-border-info); background: var(--color-background-info);")
        main_color = "color: var(--color-text-info);"
        sub_color = "color: var(--color-text-info);"
        hint_color = "color: var(--color-text-info);"
        sep = "var(--color-border-info)"
    else:
        box = "border:0.5px solid var(--color-border-tertiary); background: var(--color-background-primary);"
        main_color = ""
        sub_color = "color: var(--color-text-secondary);"
        hint_color = "color: var(--color-text-tertiary);"
        sep = "var(--color-border-tertiary)"

    # 标记串：凶标标红，马星标蓝，其余中性
    parts = []
    # 中五寄入的干：随天禽（禽芮）落于本宫，原书体例即记在该宫门旁。
    # 此处只标「位置」，成败仍由下方 tags 里的「寄入X击刑」等判定表达。
    if p == r.get("jiru_palace") and r.get("jiru_gan"):
        parts.append(f'<span style="opacity:.75;">寄入{r["jiru_gan"]}</span>')
    for t in c["tags"]:
        if t in ("值符", "值使"):
            continue  # 已由高亮与底部信息表达
        color = "#A32D2D" if _is_bad(t) else ("#185FA5" if "马星" in t else "inherit")
        parts.append(f'<span style="color:{color};">{t}</span>')
    if nian_palace == p:
        parts.append('<span style="color:#185FA5;">年命</span>')
    tags_html = " · ".join(parts)
    ge = (c.get("ge") or "").split("｜")[0]
    foot = "　".join(x for x in [f"暗{dz[p]}" if dz.get(p) else "", tags_html] if x)

    return (
        f'<div style="{box} border-radius: var(--border-radius-md); padding:10px 12px;">'
        f'<div style="display:flex; justify-content:space-between; font-size:11px; {hint_color}">'
        f'<span>{PALACE_NAME[p]}{CN_NUM[p]}宫</span><span>{WX[p]}</span></div>'
        f'<div style="font-size:22px; font-weight:500; margin-top:6px; letter-spacing:1px; {main_color}">'
        f'{tg}<span style="opacity:.5; font-size:16px;">/{dg}</span></div>'
        f'<div style="font-size:13px; {sub_color} margin-top:6px;">天{c["st"]} · {c["mn"]}门</div>'
        f'<div style="font-size:13px; {sub_color}">{c["gd"]}</div>'
        f'<div style="font-size:11px; {hint_color} margin-top:6px; border-top:0.5px dashed {sep}; '
        f'padding-top:6px; line-height:1.7;">{foot or "—"}</div>'
        f'</div>'
    )


def render(y=None, m=None, d=None, h=None, mi=0, nian=None):
    if y is None:
        dt = datetime.now(qi_men.CN_TZ).replace(tzinfo=None)
    else:
        dt = datetime(y, m, d, h or 0, mi or 0)
    r = qi_men.main(dt)
    r["dt"] = dt
    cells = {p: _palace_traits(r, p) for p in range(1, 10)}
    dz = r.get("an_gan", {})
    nian_palace = None
    if nian:
        for p in range(1, 10):
            if p != 5 and r["tian_gan"].get(p) == nian:
                nian_palace = p
                break
        if nian_palace is None:
            for p in range(1, 10):
                if p != 5 and r["earth"].get(p) == nian:
                    nian_palace = p
                    break
        # 年命恰为中五那颗干：中五无门无星无神，按「干随天禽寄入」之宫高亮
        if nian_palace is None and r.get("jiru_gan") == nian:
            nian_palace = r.get("jiru_palace")

    ys, zf, ty = _sanyuan(r)
    flow = _flow(ys, zf, ty)

    # 格局扫描（与 chart.py 同口径，但只留标题级结论）
    geji = []
    if all(r["tian_gan"].get(p) == r["earth"].get(p) for p in range(1, 10) if p != 5):
        geji.append("全盘伏吟（天盘干＝地盘干，星门俱在本位）")
    for p in LAYOUT:
        if p == 5:
            continue
        c = cells[p]
        tg = (c["tg"] or "-")[0]
        if c["mn"] in ("开", "休", "生") and tg in "乙丙丁" and c["gd"] in ("太阴", "六合", "九地"):
            geji.append(f"{PALACE_NAME[p]}{CN_NUM[p]}三诈格")
        if c["mn"] == "景" and tg in "乙丙丁" and c["gd"] == "九天":
            geji.append(f"{PALACE_NAME[p]}{CN_NUM[p]}天假格")
        if c["mn"] == "杜" and tg in "丁己癸" and c["gd"] in ("九地", "太阴", "六合"):
            geji.append(f"{PALACE_NAME[p]}{CN_NUM[p]}地假格")
        if c["mn"] == "死" and tg in "丁己癸" and c["gd"] in ("九地", "太阴", "六合"):
            geji.append(f"{PALACE_NAME[p]}{CN_NUM[p]}鬼假格")
        if tg in "乙丙丁" and c["mn"] in ("开", "休", "生"):
            geji.append(f"{PALACE_NAME[p]}{CN_NUM[p]}{tg}奇临{c['mn']}门（三奇到吉门）")
    # 门迫/宫迫
    po = [f"{PALACE_NAME[p]}{CN_NUM[p]}（{cells[p].get('men_gong')}）"
          for p in LAYOUT if p != 5 and cells[p].get("men_gong") in ("门迫", "宫迫")]

    H = []
    A = H.append
    A('<div style="font-family: var(--font-sans); color: var(--color-text-primary); max-width: 660px;">')
    A('<h2 class="sr-only">奇门遁甲排盘九宫格</h2>')

    # ── 头部
    A('<div style="background: var(--color-background-primary); border:0.5px solid var(--color-border-tertiary); '
      'border-radius: var(--border-radius-lg); padding:1rem 1.25rem; margin-bottom:12px;">')
    A('<div style="display:flex; justify-content:space-between; align-items:baseline; gap:12px; flex-wrap:wrap;">')
    A('<div><div style="font-size:15px; font-weight:500;">奇门遁甲 · 排盘</div>'
      f'<div style="font-size:12px; color: var(--color-text-secondary); margin-top:2px;">'
      f'{dt.year}-{dt.month:02d}-{dt.day:02d} {dt.hour:02d}:{dt.minute:02d}　北京时间 UTC+8</div></div>')
    _jm = (r["jq_moment"].strftime("%Y-%m-%d %H:%M") if r.get("jq_moment") else "—")
    A(f'<div style="font-size:12px; color: var(--color-text-secondary); text-align:right;">'
      f'{r["jq"]} · {r["yuan"]}元<br>交接 {_jm}<br>'
      f'{"阳" if r["yang"] else "阴"}遁 {r["ju"]} 局 · 拆补法·符头定元（{r["fht"]}）</div>')
    A('</div>')
    A('<div style="display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin-top:12px;">')
    for label, val in (("年柱", r["year_gz"]), ("月柱", r["month_gz"]), ("日柱", r["day_gz"]), ("时柱", r["time_gz"])):
        A('<div style="background: var(--color-background-secondary); border-radius: var(--border-radius-md); padding:8px 10px;">'
          f'<div style="font-size:11px; color: var(--color-text-tertiary);">{label}</div>'
          f'<div style="font-size:15px; font-weight:500;">{val}</div></div>')
    A('</div></div>')

    # ── 九宫
    A('<div style="display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px;">')
    for p in LAYOUT:
        A(_cell(p, r, cells, dz, nian_palace))
    A('</div>')

    # ── 三块摘要
    A('<div style="display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; margin-top:12px;">')
    _dg_p = r.get("day_gan_palace") or 2
    _tg_p = r.get("time_gan_palace") or 2
    _dg_tail = ("（甲遁%s·中五寄坤二）" % r.get("day_gan_eff", "")
                 if r.get("day_gan_in_center") else
                 ("（甲遁%s）" % r.get("day_gan_eff", "") if r["day_gan"] == "甲" else ""))
    _tg_tail = "（中五寄坤二）" if r.get("time_gan_in_center") else ("（时干甲＝旬首·同值符宫）" if r["time_gan"] == "甲" else "")
    _ys_tail = "（本在中宫·无气）" if r.get("yuan_shen_in_center") else ""
    summ = [
        ("值符 / 值使", f'天{r["zf_star"]} · {r["zf_men"]}门',
         f'同落{PALACE_NAME[r["zf_star_palace"]]}{CN_NUM[r["zf_star_palace"]]}宫 · 旬首{r["xunshou"]}'
         if r["zf_star_palace"] == r["zf_men_palace"] else
         f'值符{PALACE_NAME[r["zf_star_palace"]]}宫 · 值使{PALACE_NAME[r["zf_men_palace"]]}宫 · 旬首{r["xunshou"]}'),
        ("空亡 / 马星", f'{"".join(r["day_kong"])} / {r["ma"]}',
         ("日空与时空相同" if set(r["kong"]) == set(r["day_kong"])
          else f'日空{"".join(r["day_kong"])} · 时空{"".join(r["kong"])}')
         + f'｜马星{r["ma"]}在{PALACE_NAME[ZHI_PALACE[r["ma"]]]}{ZHI_PALACE[r["ma"]]}宫'),
        ("三元", f'元神{PALACE_NAME[ys] if ys else "—"} · 符{PALACE_NAME[zf]} · 乙{PALACE_NAME[ty]}',
         flow + (f'｜元神{_ys_tail}' if _ys_tail else '')),
        ("用神落宫", f'日干 {r["day_gan"]}→{PALACE_NAME[_dg_p]}｜时干 {r["time_gan"]}→{PALACE_NAME[_tg_p]}',
         f'日{_dg_p}{PALACE_NAME[_dg_p]}宫{_dg_tail}　时{_tg_p}{PALACE_NAME[_tg_p]}宫{_tg_tail}'),
    ]
    for label, big, sub in summ:
        A('<div style="background: var(--color-background-secondary); border-radius: var(--border-radius-md); padding:10px 12px;">'
          f'<div style="font-size:11px; color: var(--color-text-tertiary);">{label}</div>'
          f'<div style="font-size:14px; font-weight:500; margin-top:3px;">{big}</div>'
          f'<div style="font-size:11px; color: var(--color-text-secondary);">{sub}</div></div>')
    A('</div>')

    # ── 格局与门宫
    A('<div style="margin-top:10px; padding:10px 12px; border:0.5px solid var(--color-border-tertiary); '
      'border-radius: var(--border-radius-md); font-size:12px; color: var(--color-text-secondary); line-height:1.8;">')
    A('<span style="font-weight:500; color: var(--color-text-primary);">格局：</span>'
      + ("　·　".join(geji) if geji else "无成格") + '<br>')
    A('<span style="font-weight:500; color: var(--color-text-primary);">门宫：</span>'
      + (f'{"、".join(po)}' if po else "八门与落宫皆比和或相生，无门迫、无宫迫") + '<br>')
    _ke = [f'{p}{PALACE_NAME[p]} {cells[p]["ge"].split("｜")[0]}'
           for p in LAYOUT if p != 5 and cells[p].get("ge")]
    A('<span style="font-weight:500; color: var(--color-text-primary);">克应：</span>'
      + ("　·　".join(_ke) if _ke else "—"))
    A('</div>')

    # ── 图例
    A('<div style="display:flex; gap:14px; flex-wrap:wrap; margin-top:10px; font-size:11px; '
      'color: var(--color-text-tertiary);">'
      '<span>天盘干 / 地盘干</span><span>· 暗＝暗干</span>'
      '<span>· 蓝格＝值符／值使／日干所在</span><span>· 红色＝空亡／击刑／入墓</span></div>')
    A('</div>')
    return "".join(H)


def main_cli():
    import argparse
    ap = argparse.ArgumentParser(description="奇门遁甲九宫格卡片式排盘图（HTML 片段）")
    ap.add_argument("Y", nargs="?", type=int)
    ap.add_argument("M", nargs="?", type=int)
    ap.add_argument("D", nargs="?", type=int)
    ap.add_argument("H", nargs="?", type=int)
    ap.add_argument("Min", nargs="?", type=int, default=0)
    ap.add_argument("--nian", type=str, default=None, help="年命天干（如 丙），高亮其落宫")
    ap.add_argument("--out", type=str, default=None, help="另存为 .html 文件（包一层 html/body）")
    a = ap.parse_args()
    try:
        html = render(a.Y, a.M, a.D, a.H, a.Min, nian=a.nian)
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
                        '<title>奇门排盘</title></head><body style="padding:16px;background:#fff;">'
                        + html + '</body></html>')
            # 存文件时不再往 stdout 喷一大坨 HTML，只给路径
            print(f"[draw] 已写出 {a.out}（{len(html)} 字符；如需内联渲染请去掉 --out 重新运行取 HTML）")
        else:
            print(html)
    except Exception as exc:
        print(f"[draw] 生成失败：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main_cli())
