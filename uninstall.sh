#!/bin/sh
# 卸载 ABI-DOS 运行时汉化注入，恢复游戏原状
set -eu
GAME=${1:-$HOME/.local/share/Steam/steamapps/common/ABI-DOS}
PFX="$HOME/.local/share/Steam/steamapps/compatdata/2180700/pfx"
WINEBIN="$HOME/.local/share/Steam/steamapps/common/Proton - Experimental/files/bin/wine"
rm -f "$GAME/version.dll"
rm -rf "$GAME/abidos-zh"
# 还原 data.win 硬编码字符串补丁
if [ -f "$DIR/patch-datawin.py" ] && [ -f "$GAME/data.win" ]; then
    python3 "$DIR/patch-datawin.py" --revert "$GAME/data.win" || true
fi
if [ -x "$WINEBIN" ] && [ -d "$PFX" ]; then
    WINEPREFIX="$PFX" WINEARCH=win64 "$WINEBIN" reg delete 'HKCU\Software\Wine\DllOverrides' /v version /f || true
fi
echo "已卸载。"
