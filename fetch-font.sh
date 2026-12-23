#!/bin/sh
# 下载 MapleMono CN（Bold）并生成游戏用字体 fonts/MapleMono-CN-Bold-1em.ttf
# 注意：必须经 make_font.py 归一化 CJK 字宽（1.2em -> 1em），否则游戏内存会持续泄漏。
set -eu
DIR=$(cd "$(dirname "$0")" && pwd)
VER=v7.9
URL="https://github.com/subframe7536/maple-font/releases/download/$VER/MapleMono-CN.zip"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
curl -sL --retry 5 -o "$TMP/MapleMono-CN.zip" "$URL"
python3 - "$TMP/MapleMono-CN.zip" "$TMP/MapleMono-CN-Bold.ttf" << 'PY'
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
with z.open('MapleMono-CN-Bold.ttf') as src, open(sys.argv[2], 'wb') as dst:
    dst.write(src.read())
PY
python3 "$DIR/make_font.py" "$TMP/MapleMono-CN-Bold.ttf" "$DIR/fonts/MapleMono-CN-Bold-1em.ttf"
