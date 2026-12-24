#!/bin/sh
# 安装 ABI-DOS 运行时汉化注入（不改任何游戏原文件）
# 用法: ./install.sh [游戏目录]
# 原理:
#   1) 把编译好的 version.dll 放到游戏目录（游戏 exe 本来就导入 VERSION.dll），
#      它 hook CreateFileW/A，把 language.ini 与 NanumGothic-ExtraBold.ttf 的
#      **只读**打开重定向到 游戏目录/abidos-zh/ 下的副本；
#   2) 在 Proton 前缀的 HKCU\Software\Wine\DllOverrides 写 version=n,b，
#      Wine 就会优先加载我们这份原生 version.dll；
#   3) 副本目录 abidos-zh/ 放中文 language.ini 和伪装成韩文字体的中文字体。
#      （游戏在 korean 槽位才启用 *_CJK 字体，中文译文写入 [korean] 段）
set -eu
DIR=$(cd "$(dirname "$0")" && pwd)
GAME=${1:-$HOME/.local/share/Steam/steamapps/common/ABI-DOS}
APPID=2180700
PFX="$HOME/.local/share/Steam/steamapps/compatdata/$APPID/pfx"
WINEBIN="$HOME/.local/share/Steam/steamapps/common/Proton - Experimental/files/bin/wine"
[ -f "$GAME/ABI-DOS.exe" ] || { echo "找不到游戏目录: $GAME"; exit 1; }
[ -f "$DIR/version.dll" ] || { echo "缺少 $DIR/version.dll，先运行 build.sh"; exit 1; }

cp "$DIR/version.dll" "$GAME/version.dll"
mkdir -p "$GAME/abidos-zh"
# 先解锁旧副本（之前安装会设为只读）
chmod 644 "$GAME/abidos-zh/language.ini" "$GAME/abidos-zh/NanumGothic-ExtraBold.ttf" 2>/dev/null || true
# 副本 language.ini：优先用仓库内中文译文，否则保留已有副本，最后回退游戏原版
if [ -f "$DIR/translation/language.zh.ini" ]; then
    cp "$DIR/translation/language.zh.ini" "$GAME/abidos-zh/language.ini"
elif [ ! -f "$GAME/abidos-zh/language.ini" ]; then
    cp "$GAME/language.ini" "$GAME/abidos-zh/language.ini"
fi
# 字体副本：优先 SimHei（CJK 全宽、ASCII 半宽，排版稳定），
# 其次 MapleMono 1em 归一化子集，最后回退 ARIALUNI
if [ -f "$DIR/fonts/SimHei.ttf" ]; then
    cp "$DIR/fonts/SimHei.ttf" "$GAME/abidos-zh/NanumGothic-ExtraBold.ttf"
elif [ -f "$DIR/fonts/MapleMono-CN-Bold-1em.ttf" ]; then
    cp "$DIR/fonts/MapleMono-CN-Bold-1em.ttf" "$GAME/abidos-zh/NanumGothic-ExtraBold.ttf"
elif [ -f "$DIR/MapleMono-CN-Bold.ttf" ]; then
    cp "$DIR/MapleMono-CN-Bold.ttf" "$GAME/abidos-zh/NanumGothic-ExtraBold.ttf"
elif [ ! -f "$GAME/abidos-zh/NanumGothic-ExtraBold.ttf" ]; then
    cp "$GAME/ARIALUNI.TTF" "$GAME/abidos-zh/NanumGothic-ExtraBold.ttf"
fi
# 副本只读：防止任何写回污染译文（DLL 只拦截只读打开，双保险）
chmod 444 "$GAME/abidos-zh/language.ini" "$GAME/abidos-zh/NanumGothic-ExtraBold.ttf"
# 中文版手册副本
if [ -f "$DIR/translation/quickref.zh.pdf" ]; then
    cp "$DIR/translation/quickref.zh.pdf" "$GAME/abidos-zh/quickref.zh.pdf"
fi

# Wine DLL 覆盖（写进 Proton 前缀，Steam 更新游戏不会碰它）
if [ -x "$WINEBIN" ] && [ -d "$PFX" ]; then
    WINEPREFIX="$PFX" WINEARCH=win64 "$WINEBIN" reg add 'HKCU\Software\Wine\DllOverrides' /v version /t REG_SZ /d 'n,b' /f
else
    echo "警告: 未找到 wine 或前缀，手动设置 WINEDLLOVERRIDES=version=n,b 也可生效"
fi
# data.win 硬编码字符串补丁（SEG- / REQ. SEG. / N/A）；Steam 更新还原后重跑本脚本即可
if [ -f "$DIR/patch-datawin.py" ] && [ -f "$GAME/data.win" ]; then
    python3 "$DIR/patch-datawin.py" "$GAME/data.win" || echo "警告: data.win 补丁失败"
fi
echo "安装完成。启动游戏即生效（游戏内语言保持 korean 槽位）。"
echo "提示：若 Steam 更新还原了 data.win，请运行 tools/patch-gamedata.sh 重新打 GML 资源泄漏补丁。"
