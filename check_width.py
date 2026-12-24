#!/usr/bin/env python3
"""审计 language.ini [korean] 段：每个不可断 token 的宽度是否超过其绘制框上限。
justify_draw_text_coloredv2 的 get_line() 在「行首第一个词就超宽」时返回
end_index = i-1，主循环 i = end_index 后 i++ 回到原位 → 死循环 + 每帧内存暴涨。
用法: check_width.py [ini路径] [字体路径]
"""
import re, sys, math
from pathlib import Path
from fontTools.ttLib import TTFont

INI = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home()/".local/share/Steam/steamapps/common/ABI-DOS/abidos-zh/language.ini"
FONT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent/"fonts/SimHei.ttf"
HSPACE = 6  # justify_draw_text_coloredv2 的词间距

f = TTFont(FONT)
cm = f.getBestCmap(); hmtx = f['hmtx']; upem = f['head'].unitsPerEm

def sw(s, size):
    # GameMaker 的 font_add(size) 以 pt 计，96dpi 下 1pt=4/3px；每个字形宽度向上取整
    w = 0
    for ch in s:
        g = cm.get(ord(ch))
        if g is not None:
            w += math.ceil(hmtx[g][0] / upem * size * 4 / 3)
    return w

clean = lambda s: re.sub(r'\[c=[0-9a-fA-F]{6}\]', '', s)

def ctxs(k):
    if k == 'lit_documentation': return [('menu', 14, 272)]
    if k == 'o_help2': return [('help2', 14, 425)]
    if k == 'o_level1box': return [('help2tuto', 14, 438)]
    if k.startswith('o_intro'): return [('intro', 30, 2710)]
    if k == 'o_skip3': return [('warn/intro', 24, 640)]
    if k == 'o_skip4': return [('options', 24, 3436)]
    if k == 'lit_warning': return [('warn', 24, 640)]
    if k == 'credits': return [('credits', 14, 636)]
    if re.match(r'^prompt\d+$', k) or k == 'event0': return [('story', 14, 636)]
    if re.match(r'^level\d+$', k): return [('desc', 14, 548)]
    if re.match(r'^level\d+t[1-9]?$', k): return [('title/tutorial', 14, 636)]
    if k.startswith('o_'): return [('tooltip', 14, 400)]
    return [('default', 14, 636)]

t = INI.read_bytes().decode('utf-8-sig')
sec = re.search(r'^\[korean\](.*?)(?=^\[french\])', t, re.M | re.S).group(1)
items = re.findall(r'^([A-Za-z0-9_]+)=(.*)$', sec, re.M)
bad = []
for k, v in items:
    s = v.replace('@', '').replace('*', '#')
    for label, size, maxw in ctxs(k):
        for line in s.split('#'):
            line = clean(line)
            if not line.strip():
                continue
            for tok in line.split(' '):
                if not tok:
                    continue
                w = sw(tok, size) + HSPACE
                if w > maxw:
                    bad.append((round(w, 1), maxw, size, k, label, tok[:60]))
bad.sort(reverse=True)
# 两端对齐拉伸检测：被折行的行会被 justify 拉到满宽，中文词少时拉出大空。
stretch = []
for k, v in items:
    s = v.replace('@', '').replace('*', '#')
    for label, size, maxw in ctxs(k):
        for line in s.split('#'):
            words = [w for w in line.split(' ') if w]
            if len(words) < 2:
                continue
            seg = []
            segw = 0
            first = True
            for w in words:
                ww = sw(clean(w), size)
                if not first and segw + HSPACE + ww > maxw:
                    # 软折行：此行会被两端对齐拉伸
                    if len(seg) >= 2:
                        textw = segw - (len(seg) - 1) * HSPACE
                        space = (maxw - textw) / (len(seg) - 1)
                        if space > HSPACE * 2.5:
                            stretch.append((round(space, 1), maxw, size, k, label, ' '.join(seg)))
                    seg = [w]
                    segw = ww
                    first = True
                else:
                    seg.append(w)
                    segw += (0 if first else HSPACE) + ww
                    first = False
stretch.sort(reverse=True)
print(f"keys={len(items)} violations={len(bad)} stretched={len(stretch)}")
for b in bad:
    print('OVER ', b)
for b in stretch:
    print('STRET', b)
sys.exit(1 if (bad or stretch) else 0)
