#!/usr/bin/env python3
"""修复 credits 测试人员名单：名字之间只加空格，让 justify 引擎自动折行。
根因：顿号连成的整串是一个不可断 token（972px > 框宽 636px），
justify_draw_text_coloredv2 的 get_line() 行首即溢出 → end_index=i-1 → 主循环死循环。
"""
import re
from pathlib import Path

TARGETS = [
    Path.home()/".local/share/Steam/steamapps/common/ABI-DOS/abidos-zh/language.ini",
    Path(__file__).resolve().parent/"translation/language.zh.ini",
]
PAT = re.compile(r'(\[c=58ff61\]测试人员\[c=fff9d0\]：)(.*?)(。\* \*使用)')

def rebuild(m):
    head, names_raw, tail = m.group(1), m.group(2), m.group(3)
    names = [n.strip() for n in names_raw.split('、') if n.strip()]
    print(f"  名字 {len(names)} 个 → 空格分隔自动折行")
    return head + '、 '.join(names) + tail

for p in TARGETS:
    raw = p.read_bytes()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if not PAT.search(t):
        print(f"{p}: 未找到目标，跳过"); continue
    new, n = PAT.subn(rebuild, t, count=1)
    mode = p.stat().st_mode & 0o777
    if mode & 0o200 == 0:
        p.chmod(mode | 0o200)
    p.write_bytes(new.encode('utf-8-sig' if bom else 'utf-8'))
    if mode & 0o200 == 0:
        p.chmod(mode)
    print(f"{p}: 已更新 (BOM={bom}, mode={oct(mode)})")
