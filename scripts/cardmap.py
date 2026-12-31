#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cardmap.py — 参考文件卡片行号地图。

用途
    打印 `references/*.md` 中每张卡片的精确行区间，便于快速定位章节。

用法
    python cardmap.py                        # 全部 references
    python cardmap.py 01-格局.md             # 单册（可写前缀 01 或全名）
    python cardmap.py 01-格局.md 20          # 多册
    python cardmap.py --json                 # 机器可读
"""

import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.path.dirname(HERE), "references")

CARD_RE = re.compile(r"^###\s*卡片\s*(\d+)")
SECT_RE = re.compile(r"^##\s")


def scan_file(path):
    """返回 {file, lines, cards:[{no, start, end, title}]}"""
    with io.open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    total = len(lines)
    heads = []
    for i, ln in enumerate(lines, 1):
        m = CARD_RE.match(ln)
        if m:
            heads.append((int(m.group(1)), i, ln.strip().lstrip("# ").strip()))
    cards = []
    for idx, (no, start, title) in enumerate(heads):
        nxt = heads[idx + 1][1] if idx + 1 < len(heads) else None
        if nxt is None:
            # 到下一个二级标题或文末为止
            end = total
            for j in range(start, total):
                if SECT_RE.match(lines[j]):
                    end = j  # 0-based 下标 == 上一行的行号
                    break
        else:
            end = nxt - 1
        # 去掉尾部的分隔线 `---` 与空行
        while end > start and lines[end - 1].strip() in ("", "---", "***"):
            end -= 1
        cards.append({"no": no, "start": start, "end": end, "title": title})
    return {"file": os.path.basename(path), "lines": total, "cards": cards}


def pick(args):
    if not os.path.isdir(REF):
        sys.exit("找不到 references 目录：%s" % REF)
    files = sorted(f for f in os.listdir(REF) if f.endswith(".md"))
    if not args:
        return [os.path.join(REF, f) for f in files]
    out = []
    for a in args:
        hit = [f for f in files if f == a or f.startswith(a)]
        if not hit:
            sys.exit("未命中：%s（可选：%s）" % (a, "、".join(files)))
        out.extend(os.path.join(REF, f) for f in hit)
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def main():
    argv = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    data = [scan_file(p) for p in pick(argv)]

    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    for d in data:
        print("%s　共 %d 行｜%d 张卡片" % (d["file"], d["lines"], len(d["cards"])))
        if not d["cards"]:
            print("  （无卡片结构）")
        for c in d["cards"]:
            print("  卡片 %-2d L%-4d–L%-4d  %s"
                  % (c["no"], c["start"], c["end"],
                     re.sub(r"^卡片\s*\d+[｜|]\s*", "", c["title"])))
        print()


if __name__ == "__main__":
    main()
