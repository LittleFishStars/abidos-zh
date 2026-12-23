#!/usr/bin/env python3
"""ABI-DOS data.win 硬编码字符串汉化补丁（等字节长度原地替换，可 --revert）。

未解锁关卡标题里的 " SEG-" / " REQ. SEG." 以及统计面板的 "N/A" 是编译进 data.win
STRING 表的常量，不在 language.ini 里。这里按原字节长度替换为中文（UTF-8），
因此不会改变任何偏移，也不需要重打包。Steam 更新还原 data.win 后重跑本脚本即可。

用法:
    patch-datawin.py [data.win路径]           打补丁（幂等）
    patch-datawin.py --revert [data.win路径]  还原英文
"""
import struct
import sys
from pathlib import Path

PATCHES = [
    # (原文, 中文) —— 必须字节长度相等
    (" SEG-", " 段-"),          # 5 -> 5
    (" REQ. SEG.", " 需解锁"),   # 10 -> 10
    ("N/A", "无"),               # 3 -> 3
]


def find_strg(data: bytes):
    """返回 (chunk_offset, strings_dict: bytes->offset)"""
    i = 8  # 跳过 FORM 头（FORM + size）
    while i + 8 <= len(data):
        tag = data[i:i + 4]
        size = struct.unpack("<I", data[i + 4:i + 8])[0]
        if tag == b"STRG":
            base = i + 8
            cnt = struct.unpack("<I", data[base:base + 4])[0]
            offs = struct.unpack(f"<{cnt}I", data[base + 4:base + 4 + 4 * cnt])
            out = {}
            for o in offs:
                if o + 4 > len(data):
                    continue
                l = struct.unpack("<I", data[o:o + 4])[0]
                if 0 < l < 200:
                    out[data[o + 4:o + 4 + l]] = o
            return i, out
        i += 8 + size
    raise SystemExit("未找到 STRG 块")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    revert = "--revert" in sys.argv
    path = Path(args[0]) if args else Path.home() / ".local/share/Steam/steamapps/common/ABI-DOS/data.win"
    raw = path.read_bytes()
    _, strs = find_strg(raw)
    changed = 0
    for src, dst in PATCHES:
        s, d = src.encode("utf-8"), dst.encode("utf-8")
        if len(s) != len(d):
            raise SystemExit(f"长度不等: {src!r} -> {dst!r}")
        a, b = (d, s) if revert else (s, d)
        off = strs.get(a)
        if off is None:
            # 已经是目标态或不存在
            if b in strs:
                print(f"已是目标态: {a.decode()!r}")
            else:
                print(f"未找到: {a.decode()!r}")
            continue
        with open(path, "r+b") as f:  # 原地只改这几个字节，不重写 478MB 文件
            f.seek(off + 4)
            f.write(b)
        changed += 1
        print(f"{a.decode()!r} -> {b.decode()!r}")
    print(f"完成，改动 {changed} 处，文件 {path}")


if __name__ == "__main__":
    main()
