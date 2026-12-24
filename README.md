# ABI-DOS 运行时汉化注入

Steam 游戏 ABI-DOS（AppID 2180700，GameMaker）的汉化运行时注入方案：**不改游戏任何原文件**，Steam 更新游戏后依然生效。

## 原理

- 游戏文本外置在 `language.ini`，`scr_text()` 按存档 `language` 值选 section 读取（`*` = 换行，`[c=xxxxxx]` 颜色标记，`@` 结尾）。
- 中文字形只有 `global.cjk=1` 的 `*_CJK` 字体分支有，而该分支仅在语言为 `korean`/`japanese` 时加载 `NanumGothic-ExtraBold.ttf`（该文件本身无中文字形；同目录 `ARIALUNI.TTF` 有全量中日韩字形）。
- 因此把中文译文写进 `[korean]` 段（游戏内语言选 korean 槽位），字体用 **SimHei** 冒充 `NanumGothic-ExtraBold.ttf`（CJK 全宽、ASCII 半宽，排版稳定）。
- 注入层：游戏 exe 导入 `VERSION.dll`。用代理版 `version.dll`（导出 16 个标准 version 函数转发给系统 DLL）在 `DllMain` 里用 MinHook 挂 `kernelbase!CreateFileW/A`，把以 `language.ini` / `NanumGothic-ExtraBold.ttf` 结尾的**只读打开**重定向到 `游戏目录/abidos-zh/` 下的副本。写打开不拦（避免回写污染译文）。
- 加载：Proton 前缀 `HKCU\Software\Wine\DllOverrides` 写 `version=n,b`，Wine 加载游戏目录里的原生 `version.dll`。不需要改 Steam 启动选项。

## 文件

- `src/abidos_zh.c` hook 与重定向逻辑
- `src/version_proxy.c` version.dll 16 个导出转发
- `minhook/` MinHook 源码（BSD）
- `version.dll` 编译产物（x64）
- `build.sh` 编译（需 llvm-mingw，默认路径 `~/.tmp/abidos/mingw/...`，可用 `MINGW_BIN` 覆盖）
- `install.sh` 安装（拷贝 DLL 与副本目录、设只读、写 DllOverrides）
- `uninstall.sh` 卸载

## 用法

```sh
./install.sh      # 安装
# 启动游戏（游戏内语言保持 korean 槽位）
./uninstall.sh    # 卸载恢复原状
```

## 更新后需要做什么

- 注入层（version.dll + DllOverrides）不受 Steam 更新影响。
- 若新版本 `language.ini` 新增/修改了 key：从游戏新 `language.ini` 重新合入译文到 `abidos-zh/language.ini`（保留中文键、新增键先留英文）。
- 若 Steam「验证游戏文件完整性」清掉了 `version.dll`：重跑 `install.sh`。
- 注意：游戏实际读取路径是 `AppData\Local\ABI_DOS\language.ini`，DLL 按文件名拦截所有路径（含 `S:\steamapps\common\ABI-DOS\` 与 AppData），因此无论走哪条都命中副本。

## 验证记录（2026-12-23）

- 游戏原文件（language.ini / Nanum 字体 / ARIALUNI / ABI-DOS.exe / data.win / options.ini / quickref.pdf）SHA256 全部未变。
- 运行日志：136 次 `redirect ini` + 18 次 `redirectW font`，主界面左栏显示中文译文，无缺字。
- 副本 language.ini 运行前后 md5 一致（无回写）。

## 汉化内容（SimHei）

- 译文：`translation/language.zh.ini`，英文 414 条（413 个唯一 key）全部译为简体中文，写入 `[korean]` 段，保留全部 `[c=xxxxxx]` 颜色标记、`*` 断行与 `@` 结尾。
- 字体：SimHei（黑体，CJK 全宽、ASCII 半宽 0.5em），文件 `fonts/SimHei.ttf`。
  从系统复制：`cp /usr/share/fonts/winfonts/simhei.ttf fonts/SimHei.ttf`；系统没有时改用 MapleMono 子集（`fetch-font.sh` + `make_font.py`）。
- 断行说明：游戏的 justify 文本按空格与 `#` 换行，中文无空格不会自动折行，所以译文按各文本框宽度手动断行（说明面板约 19 字/行、图标提示约 28、杂项帮助约 30、关卡说明约 45）。
  用 `check_width.py` 按 SimHei 度量（pt→px 4/3 + 每字形 ceil）审计，413 条 0 违规。
- 已知未译/保留：`level92` 的乱码文本、制作人员名单中的英文人名、`lit_documentation` 末尾无 `@`（与英文原版一致）；
  制作人员中 `©` 在 SimHei 中缺字形，已改为 `(c)`。
- 安装：`./install.sh`（SimHei 已入库；无 SimHei 时自动回退 MapleMono 子集）。
## data.win 硬编码字符串补丁

未解锁关卡标题里的 ` SEG-` / ` REQ. SEG.`、统计面板的 `N/A` 是编译进 `data.win` 字符串表的常量（不在 language.ini），
用 `patch-datawin.py` 等字节长度原地替换为 ` 段-` / ` 需解锁` / `无`，可 `--revert` 还原；`install.sh` 会自动执行。
Steam 更新还原 data.win 后重跑 `install.sh` 即恢复中文。

注：`TOTAL AREA`、`TOTAL POWER`、`UBITS NMB.`、`MIXT`、`TEST CASE`、`SEGMENT MAPPER VISUALIZER`、`OPTIONS`、`CRT` 等
是烘焙在界面贴图（sprite）里的字或技术术语，不在文本表内，未翻译。

## 手册（quickref.pdf 中文版）

- `translation/quickref.zh.pdf`：ABI-DOS 快速参考指南中文版（13 页 A4，含封面/目录/正文），
  版式复刻原版（黑底封面、黑条小节标题、双线子标题、双边框提示框、执行顺序图标表、字符映射表），
  48 个图标、3 张字形表与 Logo 均取自原 PDF。
- `manual-src/`：生成源（`build_manual.py` + `assets/`），用 Playwright+Chromium 打印为 PDF；
  修改文案后 `python3 build_manual.py` 重新生成（目录页码自动两遍计算）。
- 安装时 `install.sh` 会把 `quickref.zh.pdf` 复制到 `abidos-zh/` 目录，游戏目录下原版 `quickref.pdf` 保持不变。

## 内存泄漏修复（2026-12-24）

- 现象：用完整 MapleMono CN Bold 字体时游戏启动后 RSS 持续上涨（约 1 分钟从 ~1GB 涨到 8GB+），
  对照实验：禁用注入（原版 Nanum 字体）849MB 稳定、注入但换回原版 Nanum 847MB 稳定、换 SimHei 923MB 稳定；
  完整/子集/去 GSUB 的 MapleMono 均泄漏。
- 根因：MapleMono CN 的 CJK 字宽是 1.2em（advance 1200/1000），比 Nanum/SimHei 的 1em 宽 20%，
  中文行超出布局宽度后触发 GameMaker 文本布局的重复分配（smaps 可见反复出现的 ~89MB 匿名块）。
- 修复：`make_font.py` 把 CJK 字宽归一为 1em（1000/1000）并子集化到实际用字（967 字符，~578KB）。
  归一化后内存稳定在 ~830MB。
- 字体文件：`fonts/MapleMono-CN-Bold-1em.ttf`；`fetch-font.sh` 重新生成时也会经过 `make_font.py`。

## 内存泄漏的真正根因与修复（2026-12-24 补充）

- 上节「1.2em 字宽」只是让几乎所有中文行都超框，从而频繁触发真正的问题；
  1em 归一化后仍会在个别超宽文本处复现（例如制作人员名单）。
- 真正根因：`justify_draw_text_coloredv2` / `v3` 的 `get_line()` 在「行首第一个词就超宽」时
  返回 `end_index = i - 1`，调用方主循环 `i = data.end_index; ... i++` 回到原位 → 死循环，
  每帧反复绘制/分配内存，RSS 持续暴涨（smaps 中大量 ~89MB 匿名块）。
- 中文没有空格，一整段是一个不可断 token，所以只要某行宽度超过所在文本框（如 credits 框 636px、
  关卡说明 548px、图标提示 400px 等）就会触发。
- 修复：把超宽 token 拆开——制作人员名单的顿号连接改为「顿号+空格」，让引擎按空格自动折行
  （`fix_credits.py`）；并加入 `check_width.py` 审计脚本，按实际字体度量逐个 token 检查是否超框，
  当前 413 条译文 0 违规。
- 验证：打开制作人员面板 RSS 稳定在 ~784MB，不再上涨；模拟运行中 RSS 稳定。
- 以后修改译文后先跑 `python3 check_width.py` 再安装。

## 内存泄漏最终根因：胜利 GIF 录制未释放（2026-12-25 补充）

- 现象：长时间游玩、多次通关后 RSS 涨到 6–8 GB、VSZ 40+ GB 并 OOM；日志中反复出现
  `ini(70)/l2save(5)` 的关卡进出循环，但单独进出关卡/切语言/分辨率/运行模拟均不泄漏。
- 根因：每次通关触发胜利界面的 GIF 录制：`o_simulate_Alarm_6` 调 `gif_open` 后，
  `o_simulate_Draw_77` 每 3 帧把 `application_surface`（3120×2080×4 ≈ 26MB）塞进 GIF 缓冲，
  `gif_maxcountdown=500` → 约 167 帧 ≈ 4.3GB；`o_simulate_Other_15` 只 `gif_save`，
  **从不 `gif_close`**，GIF 对象与帧缓冲留在内存里，每次通关累积数 GB，最终 OOM。
  这解释了为什么空关卡/单次操作测试都稳定：它们都不会触发胜利。
- 修复：用 UndertaleModCli 修改 `gml_Object_o_simulate_Other_15`，在 `gif_save` 后补
  `gif_close(gif)`；顺手修正 `gml_Object_o_shader_Other_5` 的 `surface_free(surf)` 笔误
  （应为 `surface_free(surf1)`）。补丁脚本：`fix_gif.csx` + `tools/patch-gamedata.sh`
  （Steam 更新还原 data.win 后运行一次即可）。
- 注入 DLL 新增内存监控：每 30–120 秒记录 RSS 到 `abidos_zh.log`；跟踪 ≥64MB 的
  `NtAllocateVirtualMemory` 分配并把调用栈写入 `abidos_zh_mem.log`，便于以后定位。
- 验证：修补后游戏启动、进入关卡、模拟运行正常，RSS 稳定在约 400MB（本机窗口环境）。

## 悬停图标 tooltip 溢出（2026-12-25 补充）

- 现象：鼠标悬停到关卡工具栏的某个图标（如颜色传感器 O 图标）后，游戏卡死、RSS 每秒涨 ~200MB。
- 根因：`justify_draw_text_coloredv2/v3` 的 `get_line()` 在「行首第一个词超宽」时返回
  `end_index = i - 1`，调用方主循环 `i = data.end_index; i++` 原地打转 → 死循环 + 每轮分配 struct。
- 触发点：`o_colorsw` 最后一行在真实渲染字号下超宽（GameMaker `font_add(...,14)` 按 pt 计，
  96dpi 下 14pt=18.67px，且每字形宽度向上取整；之前审计按 14px 低估了宽度）。
- 修复：
  1) `data.win` 给 `get_line`/`get_line3` 加护栏：行首溢出时强制 `end_index = i` 保证推进
     （`fix_justify.csx`）；
  2) 修正 `o_colorsw` 断行，并在 `lit_warning`/`prompt6-9` 超宽行插 `*` 或空格；
  3) `check_width.py` 改用真实字号模型（pt→px 4/3 + 每字形 ceil），413 条 0 违规；
  4) `fix_help.csx` 缓存悬停的 o_deactivator，避免每帧 scr_text（此前修补）。
- 验证：修补后悬停 O 图标 tooltip 正常显示、RSS 稳定 ~100MB，不再暴涨。

## tooltip 两端对齐拉伸（2026-12-25 补充）

- 现象：悬停图标时某行出现大段空白，如颜色传感器提示中「被触发时，若……UBIT」。
- 根因：`justify_draw_text_coloredv2` 对**被折行的行**做两端对齐（把词间距拉到满框）。
  中文以空格分词、词少，被拉出的间距可达数百 px（如该行被拉到 246px）。
- 修复：在软折行处补 `*`，让折行成为段落末行（段落末行不做两端对齐拉伸）。
  本次修了 `o_colorsw`、`prompt6-9`、`credits` 中被拉伸的行。
- `check_width.py` 新增 `stretched` 检测：模拟折行并计算拉伸后的词间距，
  超过阈值即报错，避免以后改译文再次出现大空。当前 413 条 0 违规 / 0 拉伸。
- 验证：实机悬停颜色传感器 O 图标，tooltip「被触发时，若 UBIT」间距正常。
