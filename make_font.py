#!/usr/bin/env python3
"""从完整 MapleMono CN 字体生成游戏用字体：
1) 把 CJK 字宽从 1.2em(1200/1000) 归一为 1em(1000/1000)，与 Nanum/SimHei 一致。
   （不归一的话，中文行宽超出布局宽度会触发 GameMaker 的重复分配，内存持续上涨）
2) 子集化到实际用到的字符：language.ini [korean] 段 + ASCII + data.win 补丁字符 + 字形表符号。

用法: make_font.py <MapleMono-CN-Bold.ttf> <输出.ttf>
"""
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

BASE = Path(__file__).resolve().parent
EXTRA = "段需解锁无Ññ✓¶●○μ×÷≠…—–“”‘’（）【】《》、。，：；！？·～"


def collect_chars() -> str:
    t = (BASE / "translation" / "language.zh.ini").read_bytes().decode("utf-8-sig")
    sec = re.search(r"^\[korean\](.*?)(?=^\[french\])", t, re.M | re.S).group(1)
    sec = re.sub(r"\[c=[0-9a-f]{6}\]", "", sec)
    chars = set(sec) | {chr(c) for c in range(32, 127)} | set(EXTRA)
    chars.discard("\r")
    chars.discard("\n")
    return "".join(sorted(chars))


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    txt = collect_chars()
    tmp = dst.with_suffix(".tmp.ttf")
    # 子集化
    args = [str(src), f"--text={txt}", f"--output-file={tmp}", "--no-hinting"]
    subset.main(args)
    # 归一化 CJK 字宽 1200 -> 1000
    f = TTFont(tmp)
    hmtx = f["hmtx"]
    n = 0
    for g, (adv, lsb) in list(hmtx.metrics.items()):
        if adv == 1200:
            hmtx.metrics[g] = (1000, lsb)
            n += 1
    f.save(dst)
    tmp.unlink(missing_ok=True)
    print(f"已生成 {dst}（归一化 {n} 个 CJK 字形宽度，字符数 {len(txt)}）")


if __name__ == "__main__":
    main()
