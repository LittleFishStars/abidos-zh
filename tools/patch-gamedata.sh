#!/bin/sh
# Steam 更新还原 data.win 后，用本脚本重新打 GML 资源泄漏补丁。
# 需要联网下载 UndertaleModCli（约 65MB，缓存到 ~/.tmp/abidos/utmt）。
set -eu
DIR=$(cd "$(dirname "$0")/.." && pwd)
GAME=${1:-$HOME/.local/share/Steam/steamapps/common/ABI-DOS}
TMP=${TMPDIR:-$HOME/.tmp/abidos}
CLI="$TMP/utmt/UndertaleModCli"
if [ ! -x "$CLI" ]; then
    mkdir -p "$TMP/utmt"
    URL="https://github.com/UnderminersTeam/UndertaleModTool/releases/download/0.9.2.0/UTMT_CLI_v0.9.2.0-Ubuntu.zip"
    echo "下载 UndertaleModCli..."
    curl -sSL -o "$TMP/utmt/cli.zip" "$URL"
    unzip -oq "$TMP/utmt/cli.zip" -d "$TMP/utmt"
    chmod +x "$CLI"
fi
cp "$GAME/data.win" "$TMP/data.win.work"
"$CLI" load "$TMP/data.win.work" -s "$DIR/fix_gif.csx" -f -o "$TMP/data.win.fixed" | tail -5
cp "$GAME/data.win" "$TMP/data.win.bak"
cp "$TMP/data.win.fixed" "$GAME/data.win"
echo "已修补 data.win（备份：$TMP/data.win.bak）"
