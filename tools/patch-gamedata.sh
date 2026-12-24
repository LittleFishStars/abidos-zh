#!/bin/sh
# Steam 更新还原 data.win 后，用本脚本重新打全部 GML 补丁（幂等）：
#   fix_gif.csx     胜利 GIF 录制 gif_close + o_shader surface_free(surf1) 笔误
#   fix_help.csx    o_help_Step_0 悬停空图标时每帧 scr_text 的缓存修复
#   fix_justify.csx justify_draw_text_coloredv2/v3 行首超宽词导致的无限循环护栏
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
cp "$GAME/data.win" "$TMP/data.win.bak"
cp "$GAME/data.win" "$TMP/data.win.work"
for s in fix_gif.csx fix_help.csx fix_justify.csx; do
    "$CLI" load "$TMP/data.win.work" -s "$DIR/$s" -f -o "$TMP/data.win.next" | grep -E 'patched|already|PATTERN' || true
    mv "$TMP/data.win.next" "$TMP/data.win.work"
done
cp "$TMP/data.win.work" "$GAME/data.win"
echo "已修补 data.win（备份：$TMP/data.win.bak）"
