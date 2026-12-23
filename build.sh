#!/bin/sh
# 编译 ABI-DOS 汉化注入 DLL（输出 version.dll）
# 需要 llvm-mingw（x86_64-w64-mingw32-clang）；路径可用 MINGW_BIN 覆盖。
set -eu
DIR=$(cd "$(dirname "$0")" && pwd)
MINGW_BIN=${MINGW_BIN:-$HOME/.tmp/abidos/mingw/llvm-mingw-20261215-ucrt-ubuntu-22.04-x86_64/bin}
CC="$MINGW_BIN/x86_64-w64-mingw32-clang"
MH="$DIR/minhook"
"$CC" -O2 -shared -o "$DIR/version.dll" \
    "$DIR/src/abidos_zh.c" "$DIR/src/version_proxy.c" \
    "$MH/src/hook.c" "$MH/src/buffer.c" "$MH/src/trampoline.c" "$MH/src/hde/hde64.c" \
    -I"$MH/include" -Wl,--enable-auto-import
echo "built $DIR/version.dll"
