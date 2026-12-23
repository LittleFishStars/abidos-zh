#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 ABI-DOS 快速参考指南中文版 PDF（复刻原版版式）。"""
import subprocess, sys, re
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
OUT = BASE / "out"
OUT.mkdir(exist_ok=True)

FONT = "'Noto Sans CJK SC','Noto Sans',sans-serif"

CSS = f"""
@page {{ size: A4; }}
* {{ box-sizing: border-box; }}
body {{ font-family: {FONT}; font-size: 10.5pt; line-height: 1.5; color: #111; margin: 0; }}
h1.sec {{ font-size: 23pt; font-weight: 700; margin: 0 0 6px 0; padding-bottom: 6px; border-bottom: 2.2px solid #111; letter-spacing: 1px; }}
h1.sec.newpage {{ page-break-before: always; }}
h2.bar {{ background: #111; color: #fff; font-size: 12pt; font-weight: 700; margin: 14px 0 8px 0; padding: 2px 8px; page-break-after: avoid; }}
h3.sub {{ font-size: 10.5pt; font-weight: 400; margin: 14px 0 6px 0; padding-bottom: 2px; border-bottom: 3px double #111; letter-spacing: .5px; page-break-after: avoid; }}
p {{ margin: 5px 0; text-align: justify; }}
ul, ol {{ margin: 5px 0 5px 0; padding-left: 22px; }}
li {{ margin: 2px 0; }}
ul ul {{ list-style-type: circle; }}
ul ul ul {{ list-style-type: square; }}
.callout {{ border: 3px double #333; background: #ececec; padding: 4px 10px; margin: 10px 0; font-size: 10pt; page-break-inside: avoid; }}
.callout p {{ margin: 2px 0; }}
.toc-title {{ font-size: 16pt; margin: 0 0 14px 0; }}
.toc {{ list-style: none; padding-left: 0; }}
.toc li {{ margin: 3px 0; }}
.toc li.l2 {{ padding-left: 22px; font-size: 10pt; }}
.toc a {{ color: #111; text-decoration: none; }}
.toc .row {{ display: flex; align-items: baseline; }}
.toc .dots {{ flex: 1; border-bottom: 1px dotted #999; margin: 0 4px 3px 4px; min-width: 20px; }}
.toc .pg {{ min-width: 14px; text-align: right; }}
table.oe {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 10pt; }}
table.oe th {{ background: #111; color: #fff; text-align: left; padding: 6px 10px; font-weight: 700; }}
table.oe td {{ border-bottom: 1px solid #111; padding: 6px 10px; vertical-align: middle; }}
table.oe td.oe {{ background: #e6e6e6; width: 30%; }}
table.oe img.icon {{ width: 46px; height: 46px; margin-right: 14px; vertical-align: middle; }}
table.oe tr {{ page-break-inside: avoid; }}
.glyphbox {{ border: 1.5px solid #111; padding: 8px 10px; margin: 10px 0 12px 36px; width: 78%; }}
.glyphbox img {{ width: 100%; display: block; }}
.caption {{ font-size: 10pt; margin: 8px 0 4px 0; }}
ol.steps {{ padding-left: 22px; }}
ol.steps li {{ margin: 2px 0; }}
.k {{ font-size: 0.5pt; color: #fff; letter-spacing: 0 !important; }}
"""

COVER_CSS = f"""
@page {{ size: A4; margin: 0; }}
html, body {{ margin: 0; padding: 0; font-family: {FONT}; }}
.cover {{ width: 210mm; height: 297mm; background: #fff; position: relative; }}
.black {{ position: absolute; left: 13mm; top: 13mm; right: 13mm; bottom: 13mm; background: #000; color: #fff; padding: 18mm 14mm 14mm 14mm; display: flex; flex-direction: column; justify-content: flex-end; }}
.logo {{ width: 52mm; margin-bottom: 6mm; }}
.logo img {{ width: 100%; display: block; }}
.t1 {{ font-size: 30pt; font-weight: 400; letter-spacing: 1px; margin: 0; }}
.t2 {{ font-size: 12pt; margin: 2mm 0 0 0; letter-spacing: .5px; }}
.spacer {{ flex: 1; }}
.by {{ font-size: 12pt; margin: 0; }}
.org {{ font-size: 9pt; margin: 1mm 0 0 0; }}
"""


def li(items, cls=""):
    return "<ul>" + "".join(items) + "</ul>"


# ---------- 内容 ----------
S = []  # (key, level, title, html)


def sec(key, title, html, newpage=True):
    S.append((key, title, html, newpage))


BODY = f"""
<h1 class="sec" id="s-ubits">UBITS<span class="k">【K:ubits】</span></h1>

<h2 class="bar" id="s-summary">概述<span class="k">【K:summary】</span></h2>
<p>UBITS 是 ABI-DOS 系统中的基本信息块。它们沿着芯片板上指定的路径（导线）移动，携带一个数值和一种颜色。在移动过程中，它们与图标交互以执行各种功能。</p>

<h2 class="bar" id="s-props">UBIT 的属性<span class="k">【K:props】</span></h2>
<ul>
<li><b>数值</b>：每个 UBIT 保存一个 -999 到 999 之间的整数。若某次运算使数值超出此范围，则会被相应限制在最大值或最小值。</li>
<li><b>倒计时</b>：当 UBIT 被阻挡器阻挡时，会显示倒计时。移动时则显示省略号（…）。</li>
<li><b>颜色</b>：UBIT 可以是中性的（无色），或具有以下由 RGB 分量定义的颜色之一：
<ul>
<li>红色</li><li>蓝色</li><li>绿色</li>
<li>品红（红 + 蓝）</li><li>青色（绿 + 蓝）</li><li>黄色（红 + 绿）</li>
<li>灰色（红 + 绿 + 蓝）</li>
</ul></li>
</ul>

<h2 class="bar" id="s-move">移动规则<span class="k">【K:move】</span></h2>
<ul>
<li><b>初始方向</b>：UBIT 沿其生成时的方向开始移动，除非被特定图标阻挡，否则会一直继续。</li>
<li><b>持续运动</b>：UBIT 不会自行停下。若到达死路，它会掉头并沿相反方向继续移动。</li>
<li><b>寻路逻辑</b>：无法前进时，UBIT 会依次尝试：
<ol><li>右转</li><li>左转</li><li>掉头</li></ol></li>
<li><b>注意</b>：在垂直的 T 型路口，UBIT 默认右转，除非用户手动将其镜像。</li>
</ul>
<div class="callout"><p>在“绘制”模式下双击左键（或按 Q）作用于 T 型路口，可将其镜像。</p></div>

<h2 class="bar" id="s-inter">与图标的交互<span class="k">【K:inter】</span></h2>
<p>当 UBIT 触碰图标时，会执行该图标关联的功能。例如，若 UBIT 与加法器图标交互，该图标的数值会被加到 UBIT 的当前值上。</p>

<h2 class="bar" id="s-ioports">输入与输出端口<span class="k">【K:ioports】</span></h2>
<h3 class="sub" id="s-simstart">模拟开始<span class="k">【K:simstart】</span></h3>
<ul>
<li><b>UBIT 生成</b>：模拟开始时，每个输入端口都会生成一个 UBIT，继承与该端口相连信号的指针所指字符或数值的值和颜色。</li>
<li><b>初始移动</b>：每个 UBIT 沿其对应输入端口指定的方向移动。</li>
</ul>
<h3 class="sub" id="s-outbeh">输出行为<span class="k">【K:outbeh】</span></h3>
<ul>
<li>当 UBIT 到达输出端口时：
<ul>
<li>其数值和颜色被发送到对应信号，并写入该信号屏幕指针指定的位置。</li>
<li>随后该 UBIT 被销毁。</li>
</ul></li>
</ul>

<h2 class="bar" id="s-collision">UBIT 碰撞<span class="k">【K:collision】</span></h2>
<h3 class="sub" id="s-collmech">碰撞机制<span class="k">【K:collmech】</span></h3>
<ul>
<li><b>合并 UBIT</b>：当两个或多个 UBIT 同时到达同一格时，它们合并为一个 UBIT。</li>
<li><b>数值相加</b>：碰撞 UBIT 的数值相加，必要时限制在 -999 到 999 范围内。</li>
<li><b>颜色相加</b>：UBIT 颜色的 RGB 分量合并。例如红色 UBIT 与蓝色 UBIT 碰撞得到品红 UBIT。</li>
<li><b>倒计时行为</b>：被阻挡器阻挡的 UBIT 与另一 UBIT 合并时，新 UBIT 继承被挡 UBIT 的倒计时，并从该点继续，直到归零。</li>
</ul>
<h3 class="sub" id="s-dirafter">碰撞后的方向<span class="k">【K:dirafter】</span></h3>
<ul>
<li><b>数值不同</b>：合并后的 UBIT 沿数值较大的原 UBIT 的方向移动。</li>
<li><b>数值相同</b>：合并后的 UBIT 方向从各来向中随机选取。</li>
</ul>

<h1 class="sec newpage" id="s-wires">导线<span class="k">【K:wires】</span></h1>
<p>导线对 UBIT 的移动以及传感器与可触发图标之间的信号传输至关重要。共有三种类型：</p>
<ol>
<li><b>白色导线</b>：UBIT 移动的路径。</li>
<li><b>红色导线</b>：将信号从传感器传输到可触发图标。</li>
<li><b>蓝色导线</b>：额外的信号路径，功能与红色导线相同。</li>
</ol>
<div class="callout"><p>按住 ALT 键进入“绘制”模式。按住 ALT 时，用鼠标左键创建导线，或用鼠标右键删除导线。</p></div>

<h2 class="bar" id="s-wwires">白色导线<span class="k">【K:wwires】</span></h2>
<ul>
<li><b>功能</b>：仅用于 UBIT 移动。</li>
<li><b>特性</b>：
<ul>
<li>只能绘制在支持 UBIT 路径的格子上。</li>
<li>UBIT 沿白色导线移动，忽略红色和蓝色导线。</li>
</ul></li>
</ul>
<div class="callout"><p>按住 ALT 键并按 1 选择此导线类型。也可以按住 ALT 并滚动鼠标滚轮选择。</p></div>

<h2 class="bar" id="s-rwires">红色导线<span class="k">【K:rwires】</span></h2>
<ul>
<li><b>功能</b>：将信号从传感器传输到可触发图标。</li>
<li><b>特性</b>：
<ul>
<li>UBIT 忽略红色导线，不与其交互。</li>
<li>当 UBIT 与传感器交互时，信号通过红色导线传到相连的图标。</li>
</ul></li>
</ul>
<div class="callout"><p>按住 ALT 键并按 2 选择此导线类型。也可以按住 ALT 并滚动鼠标滚轮选择。</p></div>

<h2 class="bar" id="s-bwires">蓝色导线<span class="k">【K:bwires】</span></h2>
<ul>
<li><b>功能</b>：作为额外的信号路径，类似红色导线。</li>
<li><b>特性</b>：
<ul>
<li>UBIT 忽略蓝色导线。</li>
<li>蓝色导线可与红色导线重叠而不干扰信号。</li>
</ul></li>
</ul>
<div class="callout"><p>按住 ALT 键并按 3 选择此导线类型。也可以按住 ALT 并滚动鼠标滚轮选择。</p></div>

<h1 class="sec newpage" id="s-signals">信号<span class="k">【K:signals】</span></h1>
<h2 class="bar" id="s-sigintro">简介<span class="k">【K:sigintro】</span></h2>
<p>信号是显示在板子右侧屏幕上的信息数组。信号有两类：</p>
<ul>
<li><b>输入信号</b>：与输入端口相连，只读。</li>
<li><b>输出信号</b>：与输出端口相连，可写入。</li>
</ul>
<h2 class="bar" id="s-sigstruct">信号结构<span class="k">【K:sigstruct】</span></h2>
<ul>
<li><b>槽位</b>：每个信号由多个槽位组成，索引从 0 开始。</li>
<li><b>值</b>：每个槽位保存一个特定值，可以是数字或字符。</li>
</ul>
<h2 class="bar" id="s-sigtypes">信号类型<span class="k">【K:sigtypes】</span></h2>
<ol>
<li><b>电信号</b>
<ul>
<li>表现形式：数值显示为水平条。</li>
<li>着色：为清晰起见条形可带颜色，但不携带固有颜色值。</li>
<li>用途：适合可视化数值或模拟数据。</li>
</ul></li>
<li><b>标准信号</b>
<ul>
<li>表现形式：数值显示为带颜色的字符。</li>
<li>字符一致性：无论颜色如何，每个字符代表相同的值。</li>
<li>颜色含义：颜色对应 UBIT 与端口交互时的颜色。</li>
</ul></li>
</ol>
<h2 class="bar" id="s-siginter">与 UBIT 的交互<span class="k">【K:siginter】</span></h2>
<h3 class="sub" id="s-outports">输出端口<span class="k">【K:outports】</span></h3>
<p>当 UBIT 到达与某信号相连的输出端口时：</p>
<ol class="steps">
<li><b>数值转换</b>：UBIT 的数值被转换为字符（标准信号）。</li>
<li><b>写入信号</b>：
<ul>
<li>字符写入屏幕指针指示的位置。</li>
<li>采用 UBIT 的颜色（标准信号）。</li>
</ul></li>
<li><b>指针移动</b>：
<ul>
<li>屏幕指针向右移动一格，必要时在屏幕上循环（除非另有配置）。</li>
</ul></li>
</ol>
<h3 class="sub" id="s-inports">输入端口<span class="k">【K:inports】</span></h3>
<p>当输入端口被触发时：</p>
<ol class="steps">
<li><b>读取信号</b>：读取屏幕指针位置的字符。
<ol>
<li>标准信号：创建具有对应字符数值和颜色的 UBIT。</li>
<li>电信号：生成无色（中性）UBIT，携带对应数值。</li>
</ol></li>
<li><b>指针移动</b>：屏幕指针右移一格，必要时循环（除非另有配置）。</li>
<li><b>自动生成</b>：模拟开始时，输入端口会自动以这种方式生成 UBIT。</li>
</ol>
<h2 class="bar" id="s-pointer">屏幕指针<span class="k">【K:pointer】</span></h2>
<ul>
<li><b>定义</b>：突出显示信号中当前槽位的可视标记。</li>
<li><b>功能</b>：
<ul>
<li>指示字符从何处读取或写入。</li>
<li>每次操作后自动移动，除非另有配置。</li>
</ul></li>
</ul>
<h2 class="bar" id="s-userport">用户对端口的操作<span class="k">【K:userport】</span></h2>
<h3 class="sub" id="s-semimode">半激活模式<span class="k">【K:semimode】</span></h3>
<ul>
<li><b>输入端口</b>：
<ul>
<li>用户可将输入端口设为半激活模式。</li>
<li>阻止模拟开始时自动生成 UBIT，从而手动控制。</li>
</ul></li>
<li><b>输出端口</b>：
<ul>
<li>用户可将输出端口设为半激活模式。</li>
<li>写入后阻止屏幕指针自动移动，便于控制指针移动或覆盖。</li>
</ul></li>
</ul>
<div class="callout"><p>要使端口（输入或输出）变为半激活，只需右键点击该端口。注意：部分区段不支持此功能。</p></div>

<h1 class="sec newpage" id="s-icons">图标<span class="k">【K:icons】</span></h1>
<h2 class="bar" id="s-icoover">概览<span class="k">【K:icoover】</span></h2>
<p>图标是在 ABI-DOS 系统中对 UBIT 执行动作的静态方块。它们主要位于工具栏中，可单独放置到主板上。端口例外，它们已预先放在板上。</p>
<h2 class="bar" id="s-icotypes">图标类型<span class="k">【K:icotypes】</span></h2>
<p>主要有四类图标：</p>
<ol class="steps">
<li><b>输入与输出端口</b>
<ul>
<li>位置：已在板上，无法删除。</li>
<li>数量：每个信号一个端口。</li>
<li>半激活模式：可按“信号”一节所述设为半激活。</li>
</ul>
<div class="callout"><p>要使端口（输入或输出）变为半激活，只需右键点击该端口。注意：部分区段不支持此功能。</p></div></li>
<li><b>传感器</b>
<ul>
<li>功能：检测触发它们的 UBIT 是否满足特定条件。</li>
<li>行为：
<ul>
<li>若 UBIT 满足条件，相连的可触发图标切换到状态 B。</li>
<li>若不满足，相连的可触发图标切换到状态 A。</li>
</ul></li>
<li>连接：通过红色或蓝色导线与可触发图标相连。</li>
</ul></li>
<li><b>可触发图标</b>
<ul>
<li>初始状态：模拟以状态 A 开始，用户可将其设为激活或停用。</li>
<li>状态切换：
<ul>
<li>状态 A 与状态 B 的激活性相反（一个激活则另一个停用）。</li>
<li>当被满足条件的传感器触发时，图标切换到状态 B。</li>
<li>若条件不满足，则切回状态 A。</li>
</ul></li>
<li>自定义：用户定义开始时状态 A 是激活还是停用。</li>
</ul>
<div class="callout"><p>双击可触发图标可设置其状态 A（激活或停用）。阻挡器例外：其初始状态 A 始终激活，无法手动更改。</p></div></li>
<li><b>普通图标</b>
<ul>
<li>描述：不属于以上类别的图标。</li>
<li>行为：具有标准功能，无特殊行为。</li>
</ul></li>
</ol>
<p>有些图标带有变体——功能相近的替代版本。这些会在其工具栏说明中以“变体”标签标出。</p>

<h2 class="bar" id="s-writable">可写图标<span class="k">【K:writable】</span></h2>
<p>有些图标可写，允许直接向其中输入数字。</p>
<div class="callout"><p>光标悬停在图标上时，输入要赋予它的数字。需要时可包含正号（+）或负号（–）。按退格键删除单个数字。</p></div>
<p>注意：输入的数字会被限制在图标说明中指定的范围内。务必检查该范围以确保输入有效。</p>

<h2 class="bar" id="s-manage">管理图标<span class="k">【K:manage】</span></h2>
<ul>
<li><b>添加图标</b>：从工具栏拖动图标，放到主板上所需位置。</li>
<li><b>删除图标</b>：除输入和输出端口外，所有图标都可手动删除。</li>
<li><b>连接图标</b>：用红色或蓝色导线连接传感器与可触发图标，实现基于 UBIT 条件的动态响应。</li>
</ul>
<div class="callout">
<p><b>添加图标</b>：从工具栏左键拖拽到主板。</p>
<p><b>删除图标</b>：右键点击板上的图标（端口除外）。</p>
<p><b>选择图标变体</b>：在主板上滚动鼠标滚轮悬停于图标，选择不同版本。</p>
</div>

<h1 class="sec newpage" id="s-order">执行顺序<span class="k">【K:order】</span></h1>
<p>每次模拟中，交互顺序总是如下：</p>
<ol class="steps">
<li>UBIT 之间相互碰撞。</li>
<li>UBIT 按执行顺序（OE）升序与图标交互：先 OE 0，再 OE 1、OE 2……当多个相同 OE 的图标同时被触发时，按从上到下、从左到右的顺序。</li>
<li>输出端口被触发。</li>
</ol>
<p class="caption">表 1. 执行顺序。右列数值与左列图标的顺序一致。</p>
<table class="oe">
<thead><tr><th>图标</th><th>OE</th></tr></thead>
<tbody>
{''.join(f'<tr><td>{"".join(f"<img class=icon src=assets/icon{i:02d}.png>" for i in icons)}</td><td class="oe">{oe}</td></tr>' for icons, oe in [
    ([1,2,3,4], "0, 1, 2, 3"),
    ([5,6,7,8], "4, 5, 6, 7"),
    ([9,10], "8, 9"),
    ([11,12], "10, 11"),
    ([13,14], "12, 13"),
    ([15,16,17,18], "14, 15, 16, 17"),
    ([19,20], "18, 19"),
    ([21,22,23,24], "20"),
    ([25,26,27,28], "20"),
    ([29,30,31,32], "20"),
    ([33,34,35,36], "20"),
    ([37], "21"),
    ([38,39,40,41], "22, 23, 24, 25"),
    ([42,43,44], "26, 27, 28"),
    ([45], "29"),
    ([46], "30"),
    ([47], "31"),
    ([48], "32"),
])}
</tbody>
</table>

<h1 class="sec newpage" id="s-glyph">字符映射表<span class="k">【K:glyph】</span></h1>
<p>每个字符转换为 UBIT 或从 UBIT 转换时，始终映射到相同的值。此规则仅适用于标准信号，不适用于电信号。映射如下：</p>
<ul>
<li>0 到 99 的值直接显示为数字本身，唯一例外是 0：若值为 0 且为中性色，则显示为空单元格；若值为 0 但为非中性色，则显示为带颜色的 0。</li>
<li>100 到 126 的值对应字母。</li>
</ul>
<div class="glyphbox"><img src="assets/glyph_az.png"></div>
<ul>
<li>127 到 153 的值对应各种符号。</li>
</ul>
<div class="glyphbox"><img src="assets/glyph_sym.png"></div>
<ul>
<li>154 到 181 的值对应进度符号。大于 181 的值总是被限制为 181。</li>
</ul>
<div class="glyphbox"><img src="assets/glyph_prog.png"></div>

<h1 class="sec newpage" id="s-alt">替代操作与实用功能<span class="k">【K:alt】</span></h1>
<p>本节介绍各种旨在提升游戏体验的操作方案：</p>
<h2 class="bar" id="s-altwires">导线<span class="k">【K:altwires】</span></h2>
<ol class="steps">
<li>在“绘制”模式下双击左键（或按 Q）作用于 T 型路口：镜像该路口。垂直进入 T 型路口的 UBIT 到达死路后会右转；镜像后改为左转。</li>
<li>按鼠标中键（或按 W）：在“绘制”与“普通”模式间切换。</li>
<li>ALT + 1/2/3：在白/红/蓝导线间切换。</li>
</ol>
<h2 class="bar" id="s-alticons">图标<span class="k">【K:alticons】</span></h2>
<ol class="steps">
<li>Ctrl + 左键点击图标：复制图标。端口不可复制。</li>
<li>右键点击端口：
<ol>
<li>输入端口：停用首次自动输入。模拟开始时每个端口会自动生成一个 UBIT；右键点击端口后进入半激活状态，只有被输入图标触发时才生成 UBIT。部分区段不允许。</li>
<li>输出端口：停用处理完 UBIT 后屏幕指针的自动右移。部分区段不允许。</li>
</ol></li>
</ol>
<h2 class="bar" id="s-altsel">选择<span class="k">【K:altsel】</span></h2>
<ol class="steps">
<li>左键点击空白处：创建选区。</li>
<li>Shift + 左键：强制创建选区。</li>
<li>右键点击选区：删除选区。</li>
<li>在选区上按住鼠标左键：拖动选区。</li>
<li>Ctrl + 松开鼠标左键：复制选区。</li>
<li>Ctrl + C：复制选区。</li>
<li>Ctrl + X：剪切选区。</li>
</ol>
<h2 class="bar" id="s-altother">其他<span class="k">【K:altother】</span></h2>
<ol class="steps">
<li>模拟中按住 Q：使 UBIT 透明。</li>
<li>Ctrl + Z 或鼠标侧键 2：撤销。</li>
<li>Ctrl + Y 或鼠标侧键 1：重做。</li>
<li>F9：切换全屏与窗口模式。</li>
</ol>
"""

# 目录条目：(层级, 标题, 锚点 key)
TOC = [
    (1, "UBITS", "ubits"),
    (2, "概述", "summary"),
    (2, "UBIT 的属性", "props"),
    (2, "移动规则", "move"),
    (2, "与图标的交互", "inter"),
    (2, "输入与输出端口", "ioports"),
    (2, "UBIT 碰撞", "collision"),
    (1, "导线", "wires"),
    (2, "白色导线", "wwires"),
    (2, "红色导线", "rwires"),
    (2, "蓝色导线", "bwires"),
    (1, "信号", "signals"),
    (2, "简介", "sigintro"),
    (2, "信号结构", "sigstruct"),
    (2, "信号类型", "sigtypes"),
    (2, "与 UBIT 的交互", "siginter"),
    (2, "屏幕指针", "pointer"),
    (2, "用户对端口的操作", "userport"),
    (1, "图标", "icons"),
    (2, "概览", "icoover"),
    (2, "图标类型", "icotypes"),
    (2, "可写图标", "writable"),
    (2, "管理图标", "manage"),
    (1, "执行顺序", "order"),
    (1, "字符映射表", "glyph"),
    (1, "替代操作与实用功能", "alt"),
    (2, "导线", "altwires"),
    (2, "图标", "alticons"),
    (2, "选择", "altsel"),
    (2, "其他", "altother"),
]


def make_toc(pages):
    out = []
    for lvl, title, key in TOC:
        pg = pages.get(key, "")
        cls = "l2" if lvl == 2 else ""
        out.append(
            f'<li class="{cls}"><a href="#s-{key}"><div class="row"><span>{title}</span>'
            f'<span class="dots"></span><span class="pg">{pg}</span></div></a></li>'
        )
    return "<ul class='toc'>" + "".join(out) + "</ul>"


def body_html(pages):
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<h1 class="sec">目录<span class="k">【K:toc】</span></h1>
{make_toc(pages)}
<div style="page-break-before: always"></div>
{BODY}
</body></html>"""


COVER_HTML = f"""<!doctype html><html><head><meta charset="utf-8"><style>{COVER_CSS}</style></head><body>
<div class="cover"><div class="black">
<div class="spacer"></div>
<div class="logo"><img src="assets/logo_white.png"></div>
<div class="t1">ABI-DOS</div>
<div class="t2">快速参考指南</div>
<div style="height:16mm"></div>
<div class="by">系统管理员</div>
<div class="org">ABI-DOS SOFTWARE</div>
</div></div></body></html>"""


def render(pw_browser, html, out_pdf, header_footer=False, tmp_html=None):
    tmp_html = tmp_html or (BASE / "body_tmp.html")
    tmp_html.write_text(html, encoding="utf-8")
    page = pw_browser.new_page()
    page.goto(tmp_html.as_uri())
    page.wait_for_timeout(300)
    kw = dict(path=str(out_pdf), format="A4", print_background=True,
              margin={"top": "2.0cm", "bottom": "1.8cm", "left": "2.3cm", "right": "2.3cm"})
    if header_footer:
        kw.update(display_header_footer=True,
                  header_template=f"<div style=\"font-size:8pt;width:100%;font-family:{FONT};padding:0 2.3cm;\">ABI-DOS | 快速参考指南</div>",
                  footer_template="<div style=\"font-size:9pt;width:100%;text-align:center;\"><span class=\"pageNumber\"></span></div>")
    page.pdf(**kw)
    page.close()


def page_map(pdf):
    txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    pages = txt.split("\f")
    out = {}
    for i, ptxt in enumerate(pages, 1):
        ptxt = ptxt.replace(" ", "")
        for m in re.finditer(r"【K:(\w+)】", ptxt):
            out[m.group(1)] = i
    return out


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=["--no-sandbox"])
        # 封面
        cover_pdf = OUT / "cover.pdf"
        page = b.new_page(); (BASE / "cover_tmp.html").write_text(COVER_HTML, encoding="utf-8")
        page.goto((BASE / "cover_tmp.html").as_uri()); page.wait_for_timeout(300)
        page.pdf(path=str(cover_pdf), format="A4", print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        page.close()
        # 正文：两遍确定目录页码
        pages = {}
        body_pdf = OUT / "body.pdf"
        for it in range(4):
            render(b, body_html(pages), body_pdf, header_footer=True)
            pm = page_map(body_pdf)
            new_pages = {k: pm.get(k, "") for _, _, k in TOC}
            if new_pages == pages:
                break
            pages = new_pages
        b.close()
    final = OUT / "ABI-DOS-QuickReference-zh.pdf"
    subprocess.run(["qpdf", "--empty", "--pages", str(cover_pdf), str(body_pdf), "--", str(final)], check=True)
    print("pages map:", pages)
    print("done:", final, final.stat().st_size)


if __name__ == "__main__":
    main()
