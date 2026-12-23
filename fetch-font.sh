#!/bin/sh
# 下载 MapleMono CN（Bold 字重），作为中文/韩文字体副本
set -eu
DIR=$(cd "$(dirname "$0")" && pwd)
VER=v7.9
URL="https://github.com/subframe7536/maple-font/releases/download/$VER/MapleMono-CN.zip"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
curl -sL --retry 5 -o "$TMP/MapleMono-CN.zip" "$URL"
python3 - "$TMP/MapleMono-CN.zip" "$DIR/MapleMono-CN-Bold.ttf" << 'PY'
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
with z.open('MapleMono-CN-Bold.ttf') as src, open(sys.argv[2], 'wb') as dst:
    dst.write(src.read())
PY
echo "已获取 MapleMono-CN-Bold.ttf"
