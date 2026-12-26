# -*- coding: utf-8 -*-
"""Build the RC first-order circuit simulation report (docx)."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'report_assets')
OUTDIR = os.environ.get('RC_REPORT_OUTDIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output'))
os.makedirs(OUTDIR, exist_ok=True)
OUT = os.path.join(OUTDIR, '姓名-班级-仿真报告.docx')

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.3)
sec.left_margin = Cm(2.8); sec.right_margin = Cm(2.5)

st = doc.styles['Normal']
st.font.name = '宋体'; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')


def rfont(run, name='宋体', size=10.5, bold=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def para(text='', size=10.5, bold=False, name='宋体', align=None,
         indent=True, before=0, after=0, line=1.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0)
    pf.space_before = Pt(before); pf.space_after = Pt(after)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    rfont(r, name, size, bold)
    return p


def h1(text):
    p = para(text, size=15, bold=True, name='黑体', indent=False, before=10, after=4, line=1.3)
    p.paragraph_format.keep_with_next = True
    return p


def h2(text):
    p = para(text, size=12, bold=True, name='宋体', indent=False, before=8, after=2, line=1.3)
    p.paragraph_format.keep_with_next = True
    return p


def h3(text):
    p = para(text, size=10.5, bold=True, name='宋体', indent=False, before=5, after=1, line=1.3)
    p.paragraph_format.keep_with_next = True
    return p


def pic(fname, width_cm, caption):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(); run.add_picture(os.path.join(A, fname), width=Cm(width_cm))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(4)
    r = c.add_run(caption); rfont(r, '宋体', 9)
    return p


def caption(text):
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_before = Pt(4); c.paragraph_format.space_after = Pt(2)
    c.paragraph_format.keep_with_next = True
    r = c.add_run(text); rfont(r, '宋体', 9)


def table(headers, rows, widths=None, font=9, align=None):
    tb = doc.add_table(rows=1+len(rows), cols=len(headers))
    tb.style = 'Table Grid'
    tb.alignment = 1
    for i,row in enumerate([headers]+rows):
        for j,t in enumerate(row):
            cell = tb.cell(i,j)
            if widths:
                cell.width = Cm(widths[j])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (i==0 or align is None or align[j]=='c') else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            r = p.add_run(str(t)); rfont(r,'宋体',font, i==0)
    for i,row in enumerate(tb.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement('w:cantSplit'))
        if i == 0:
            trPr.append(OxmlElement('w:tblHeader'))
        if i < len(tb.rows) - 1:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True
    # small spacer
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(''); rfont(r,'宋体',3)
    return tb


def add_page_number_footer():
    for s in doc.sections:
        p = s.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(); rfont(r,'宋体',9)
        fc = OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'),'begin')
        it = OxmlElement('w:instrText'); it.set(qn('xml:space'),'preserve'); it.text = 'PAGE'
        fc2 = OxmlElement('w:fldChar'); fc2.set(qn('w:fldCharType'),'end')
        r._r.append(fc); r._r.append(it); r._r.append(fc2)


def circuit_panel_table():
    """2x2 panel of clean Multisim schematic screenshots for 图 1."""
    items = [
        ('circuit_basic.png', '（a）基本 RC 电路：R₁ = 10 kΩ，C₁ = 1000 pF'),
        ('circuit_diff.png', '（b）微分电路：C₁ = 3300 pF，R₁ = 30 kΩ'),
        ('circuit_integrator.png', '（c）积分电路：R₁ = 10 kΩ，C₁ = 1 μF'),
        ('circuit_full.png', '（d）全响应电路：C₁ = 10000 pF，方波 5 kHz'),
    ]
    tb = doc.add_table(rows=2, cols=2)
    tb.alignment = 1
    for i, (fn, lab) in enumerate(items):
        cell = tb.cell(i // 2, i % 2)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(os.path.join(A, fn), width=Cm(7.3))
        q = cell.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        q.paragraph_format.space_before = Pt(0); q.paragraph_format.space_after = Pt(1)
        q.paragraph_format.line_spacing = 1.0
        rfont(q.add_run(lab), '宋体', 8.5)

# ---------------------------------------------------------------- cover
for _ in range(3):
    para('', indent=False, after=0)
para('《电路分析》课程电路仿真报告', size=26, bold=True, name='黑体', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=24)
para('', indent=False)
para('仿真题目：RC 一阶电路的响应测试', size=20, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=60)
for t in ['课程名称：电路分析', '姓    名：________________', '学    号：________________', '班    级：________________', '指导教师：________________']:
    para(t, size=14, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=10)
para('', indent=False, after=30)
para('2026 年 12 月 21 日', size=12, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
doc.add_page_break()

# ---------------------------------------------------------------- body
h1('一、实验名称')
para('RC 一阶电路的响应测试仿真。')

h1('二、实验目的与实验仪器')
for s in ['1．测定一阶电路的零输入响应、零状态响应及完全响应。',
          '2．学习电路时间常数 τ 的测定方法。',
          '3．掌握微分电路和积分电路的概念，观察它们的波形变换作用。',
          '4．进一步熟悉用示波器测绘波形以及使用仿真软件 Multisim 的方法。']:
    para(s)
para('实验仪器：安装有 Multisim 14.3 的计算机一台；仿真中用虚拟电阻、虚拟电容、脉冲电压源（代替函数信号发生器）和虚拟双踪示波器 XSC1（代替示波器）进行测量。')

h1('三、实验原理')
h2('3.1  RC 一阶电路的响应')
para('在 RC 串联电路中，电容电压不能突变。设电容初始电压为 U₀，在阶跃电压 E 作用下，电容电压的完全响应为')
para('u_C(t) = E + (U₀ − E)e^(−t/τ)', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, bold=True)
para('其中 τ = RC 叫时间常数。当 U₀ = 0 时为零状态响应：')
para('u_C(t) = E(1 − e^(−t/τ)),    u_R(t) = E·e^(−t/τ)', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
para('当没有外加激励、只靠初始储能放电时为零输入响应：')
para('u_C(t) = U₀·e^(−t/τ)', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
para('完全响应也可以看成零输入响应与零状态响应的叠加：u_C(t) = U₀e^(−t/τ) + E(1−e^(−t/τ)) = E + (U₀−E)e^(−t/τ)。')
para('由上式可见，经过一个 τ 的时间，零状态响应中的电容电压上升到 0.632E，零输入响应中的电容电压衰减到 0.368U₀。因此，只要在示波器上测出这两个特征点对应的时间，就能由波形读出时间常数 τ。τ 越大，充放电过程越慢；τ 越小，过渡过程越短。')
h2('3.2  用方波激励观察一阶响应')
para('实际电路的过渡过程很短，用普通示波器不容易直接观察。实验用方波来模拟反复通断的直流电源：只要方波的半周期 T/2 远大于 τ，就可以把方波的上升沿看成零状态响应的正阶跃信号（电容充电），把下降沿看成零输入响应（电容经 R 放电）。本实验的方波频率为 1 kHz，T = 1 ms，T/2 = 0.5 ms。')
h2('3.3  微分电路和积分电路')
para('由 C 和 R 组成的串联电路，输入为方波，若电阻 R 两端取输出电压，当 τ = RC 远小于 T/2 时，输出电压主要正比于输入电压的微分，称为微分电路。方波的上升沿和下降沿会在输出端产生一对正负尖脉冲。')
para('若把 R 和 C 的位置对调，从电容两端取输出，并满足 τ = RC 远大于 T/2，则电容电压近似正比于输入电压的积分，称为积分电路；方波激励下输出近似为三角波。')

h1('四、实验内容')
for s in ['1．R = 10 kΩ、C = 1000 pF，组成 RC 充放电电路。输入方波 Um = 3 V、f = 1 kHz。用示波器同时观察激励电压 u_i 和电容电压 u_C 的波形，测出 τ，并描绘 u_i 和 u_C 的波形。',
          '2．保持 R = 10 kΩ 不变，换 C = 3300 pF，观察并比较响应波形；继续增大 C（本仿真取 10000 pF、0.1 μF），定性地观察 C 对响应的影响。',
          '3．组成微分电路：C = 3300 pF，R = 30 kΩ，用同样的方波激励，观察并描绘激励与响应（电阻两端电压 u_R）的波形。',
          '4．拓展：用 R = 10 kΩ、C = 1 μF 组成积分电路，观察方波经过 RC 积分后的波形。',
          '5．补充：保持 R = 10 kΩ、C = 10000 pF，把方波频率提高到 5 kHz（T/2 = τ），观察初始电压不为零时的全响应。']:
    para(s)

h1('五、仿真过程')
h2('5.1  仿真软件和电路搭建')
para('仿真软件采用 NI Multisim 14.3。元件库中选择虚拟电阻、虚拟电容、脉冲电压源（PULSE_VOLTAGE）和示波器（XSC1）。按图 1(a) 连接电路：电压源 V1 正端接 R1 左端，R1 右端为输出节点 vout，C1 从 vout 接到地；电压源负端接地。示波器 XSC1 的 A 通道接输入信号 vin，B 通道接 vout，A、B 通道的负端均接地，使信号源、示波器和电路共地。')
para('几种典型测试电路的 Multisim 原理图放在一起见图 1：(a) 是测量 u_C 的基本 RC 电路；(b) 是微分电路（电容串联、从电阻两端取 u_R）；(c) 是把 R、C 位置对调、从电容两端取输出的积分电路；(d) 是 C 取 10000 pF、方波取 5 kHz 时测量全响应的电路。')
circuit_panel_table()
caption('图 1  仿真电路（Multisim 14.3 屏幕截图）：(a) 基本 RC 电路；(b) 微分电路；(c) 积分电路；(d) 全响应电路')
para('V1 设置为脉冲电压源以模拟函数信号发生器的方波输出：低电平 0 V、高电平 3 V、延迟 0、上升/下降时间 100 ns、脉宽 0.5 ms、周期 1 ms（幅值 3 V、频率 1 kHz、占空比 50%）。仿真采用交互式仿真；为便于在示波器上观察，按不同 C 值分别设置合适的时基与垂直灵敏度。图 1(a) 中蓝色导线为输出节点 vout，红色导线为输入 vin；示波器上 A 通道（红）显示 u_i，B 通道（蓝）显示 u_C。')
para('其余各组仿真电路的搭法与此相同，只是 R、C 的数值或位置不同，见表 1。其中微分电路如图 1(b) 那样把 C、R 的位置互换，改从电阻两端取输出；积分电路如图 1(c) 那样从电容两端取输出。')
caption('表 1  仿真项目及元件参数')
table(['组别','电路/观察量','R','C','τ = RC','示波器 B 通道接法'], [
 ['1','RC 充电（u_C）','10 kΩ','1000 pF','10 μs','电容两端（vout 对地）'],
 ['2','RC 充电（u_C）','10 kΩ','3300 pF','33 μs','电容两端'],
 ['3','RC 充电（u_C）','10 kΩ','10000 pF','100 μs','电容两端'],
 ['4','RC 充电（u_C）','10 kΩ','0.1 μF','1 ms','电容两端'],
 ['5','微分电路（u_R）','30 kΩ','3300 pF','99 μs','电阻两端'],
 ['6','积分电路（u_C，拓展）','10 kΩ','1 μF','10 ms','电容两端'],
 ['7','全响应（u_C，补充）','10 kΩ','10000 pF','100 μs','电容两端'],
 ], widths=[1.0,2.7,1.4,1.5,1.5,4.2], font=8.8)

h2('5.2  仿真参数设置')
for s in ['（1）输入方波：高电平 3 V，低电平 0 V，频率 1 kHz，脉宽 0.5 ms，上升/下降时间约 100 ns（用来近似理想阶跃）；',
          '（2）示波器工作方式：Y/T 方式，A、B 通道均用直流耦合，触发方式“无”；A 通道垂直刻度取 5 V/Div，B 通道取 2 V/Div（微分电路取 1 V/Div），这样波形大小合适、不会削顶；',
          '（3）时基：观察整个周期时取 100 μs/Div（C = 0.1 μF 和积分电路取 200 μs/Div）；观察上升沿细节时把时基放大到 5～20 μs/Div。测量时保持“X 轴位移”为 0，并记下每格的刻度；',
          '（4）为便于打印，将示波器显示屏背景用“反向”按钮反成白底；图 4～图 15 即采用白底显示。']:
    para(s)
pic('fig_param_v1.png', 8.0, '图 2  脉冲电压源 V1 的参数设置（PULSE_VOLTAGE 对话框）')
para('图 2 是信号源 V1 的参数对话框。初始值 0 V、脉冲值 3 V，延时 0 s，上升时间 100 ns、下降时间 100 ns，脉冲宽度 500 μs、周期 1 ms；对应空占比 50%、频率 1 kHz 的 0～3 V 方波。上升、下降时间取 100 ns 是为了尽量接近理想阶跃，同时又让仿真容易收敛。')
pic('fig_param_sim.png', 13.5, '图 3  交互式仿真参数设置（Analyses and Simulation → Interactive Simulation，End time TSTOP = 0.002 s）')
para('图 3 是菜单“仿真 → 分析与仿真”中的 Interactive Simulation（交互式仿真）设置。初始条件选“自动确定初始条件”，End time（TSTOP）一栏为 0.002 s，即仿真时间设为 2 ms，约等于方波的两个周期；最大时间步长 TMAX 不勾选，由仿真器自动选取。这个停止时间刚好让示波器显示一个完整周期。')

h2('5.3  仿真步骤与注意事项')
for s in ['（1）新建一张原理图。按图 1(a) 放置脉冲电压源 V1、电阻 R1、电容 C1 和示波器 XSC1，并按图连线。V1 负端、C1 下端和 XSC1 的 A−、B−、T− 都接地。',
          '（2）双击 V1，设置方波：低电平 0 V，高电平 3 V，延迟 0，上升/下降时间 100 ns，脉宽 0.5 ms，周期 1 ms。',
          '（3）双击 XSC1，把时基和 A、B 通道的垂直刻度调到合适档位，A、B 都选直流耦合；按运行按钮，待波形稳定后暂停，读取光标数值和波形。',
          '（4）保持 V1 不变，依次把 C 改为 3300 pF、10000 pF、0.1 μF，每次重新运行，记下该组的时基、垂直刻度、T1 的时间和 B 通道电压。',
          '（5）按图 1(b) 改接微分电路（C = 3300 pF、R = 30 kΩ），按图 1(c) 改接积分电路（R = 10 kΩ、C = 1 μF），按图 1(d) 改接全响应电路（R = 10 kΩ、C = 10000 pF、5 kHz 方波），分别观察、记录波形。',
          '（6）把要用的波形截图保存；为便于打印，点击示波器的“反向”按钮把背景变为白底。测得的数据填入表 3。']:
    para(s)
para('注意事项：信号源的地、示波器 A、B 通道的负端必须接在一起（共地），否则示波器读数没有意义；垂直刻度和时基要选得合适，使波形既不超出屏幕也不过于密集；读出的电压还要除以垂直刻度、时间还要乘上时基才能换算成实际值。若做实物实验，还要注意示波器辉度不要过亮、旋钮动作不要过猛、触发开关和电平旋钮要配合，使波形稳定；作定量测量时应把“t/div”的微调旋钮放在“校准”位置，函数信号发生器的地要与示波器的地相连。仿真中的“反向”只改变显示颜色，不会改变数值和波形。')

h1('六、仿真结果')
h2('6.1  R = 10 kΩ、C = 1000 pF 的响应')
para('图 4 是 τ = 10 μs 时输入电压 u_i（红）与电容电压 u_C（蓝）的完整波形。在 t = 2.0 ms 处输入从 0 V 跳到 3 V，u_C 从 0 很快按指数规律充到 3 V，这一段从零初始状态开始，是零状态响应；到 t = 2.5 ms 输入回到 0 V，u_C 又从 3 V 按指数规律放电到 0，这一段没有外加激励，是零输入响应。因为半周期 0.5 ms 比 τ 大得多（50 倍），每个半周期内电容都能充、放完全，波形看着像方波，只在前后沿能看出一点圆弧。')
pic('fig_1000p.png', 13.5, '图 4  R = 10 kΩ、C = 1000 pF 时 u_i（红）和 u_C（蓝）的波形（时基 100 μs/Div；A 5 V/Div，B 2 V/Div）')
para('把时间轴展开后用光标读数（图 5）：T1 处 t = 2.015 ms，B 通道 u_C = 2.298 V。方波上升沿在 t₀ = 2.000 ms，经过 Δt = 15 μs，由 u_C = E(1 − e^(−Δt/τ)) 得')
para('τ = −Δt / ln(1 − u_C/E) = −15 μs / ln(1 − 2.298/3) ≈ 10.33 μs', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, bold=True)
para('与理论值 RC = 10 μs 相比，相对误差约 +3.3%。另一组光标读数（t = 2.021 ms，u_C = 2.666 V）算得 τ ≈ 9.57 μs，两次结果平均约 9.95 μs。误差主要来自光标的时间读数只显示到 1 μs（0.001 ms）——对 10 μs 的 τ 来说，1 μs 的读数误差就会带来约 5% 的偏差。')
pic('fig_1000p_zoom.png', 10.5, '图 5  C = 1000 pF 时放大后的 u_C 波形和光标读数（时基 5 μs/Div；A 5 V/Div，B 2 V/Div）')
para('在串联电路中 u_R = u_i − u_C。为了把电阻两端电压的变化曲线也测出来，我保持 R = 10 kΩ、C = 1000 pF 不变，把示波器 B 通道改接在 R 两端（接法同图 1(b)，但 R 用 10 kΩ、C 用 1000 pF），测得 u_R 如图 6。')
pic('fig_ur_1000p.png', 13.5, '图 6  R = 10 kΩ、C = 1000 pF 时电阻两端电压 u_R 的波形（时基 100 μs/Div；A 5 V/Div，B 2 V/Div）')
para('充电时（输入从 0 跳到 3 V），u_R 在上升沿处立刻跳到 +3 V，然后按 u_R = E·e^(−t/τ) 衰减到 0；放电时（输入回 0），电容已有的电压使 u_R 跳变到 −3 V，再按指数规律从负值衰减到 0。图 6 中可以看到一正一负两个尖峰，正好和 u_C 的充放电过程对应。当 t = τ 时，|u_R| 应衰减到 0.368E = 1.104 V，而 u_C 同时上升到 0.632E = 1.896 V，两者之和始终等于输入电压 E（在纯电阻、电容的串联电路中 u_i = u_R + u_C），从曲线上也能看出这种互补关系。')
para('从图 6 也可以由 u_R 的曲线读 τ：从尖峰顶点 3 V 衰减到 1.104 V 所需的时间就是一个 τ。因为本组 τ 只有 10 μs，尖峰在 100 μs/Div 的屏上很窄；若把时基调到 5～10 μs/Div，就可以更清楚地读出衰减到 0.368 的位置。')

h2('6.2  C = 3300 pF 及继续增大 C 时的响应')
para('图 7 是 C = 3300 pF 时的波形，τ = 33 μs。和 1000 pF 时相比，上升/下降沿的圆弧更明显：波形在上升沿后约 0.33 个 100 μs 格内完成充电。用光标读得 t = 2.021 ms 时 u_C = 1.402 V，得 τ = 21 μs / [−ln(1−1.402/3)] ≈ 33.34 μs，与理论值 33 μs 相差 +1.0%（见图 8）。')
pic('fig_3300p.png', 13.5, '图 7  R = 10 kΩ、C = 3300 pF 时的 u_C 波形（时基 100 μs/Div）')
pic('fig_3300p_zoom.png', 10.5, '图 8  C = 3300 pF 放大波形与光标读数（时基 10 μs/Div）')
para('把 C 继续增大到 10000 pF 时，τ = 100 μs，如图 9：波形已能明显看出一条指数上升的曲线，不再像“竖线”。此时半周期 0.5 ms 是 τ 的 5 倍，仍能充到 3(1−e⁻⁵) = 2.98 V，接近 3 V。用下降段的光标读数（t = 1.980 ms 时 u_C = 23.342 mV）计算：从 1.5 ms 的 3 V 开始经 480 μs 衰减到 23.342 mV，τ = 480 μs / ln(3/0.023342) ≈ 98.84 μs，与 100 μs 相差 −1.2%（见图 10）。')
pic('fig_10000p.png', 13.5, '图 9  R = 10 kΩ、C = 10000 pF 时的 u_C 波形（时基 100 μs/Div）')
pic('fig_10000p_zoom.png', 10.5, '图 10  C = 10000 pF 放大波形与光标读数（时基 20 μs/Div）')
para('再把 C 增大到 0.1 μF，τ = 1 ms，已经与半周期 0.5 ms 相当（τ = 2·T/2）。图 11 的波形发生了明显变化：半周期内电容电压只能从 0 升到 E(1−e⁻⁰·⁵) = 3×0.3935 ≈ 1.18 V，远未充到 3 V；输入变低后又按指数规律下降一部分。波形变成幅值只有 1.18 V 左右的“锯齿状”指数曲线，这就是时间常数增大后过渡过程变慢的结果。')
pic('fig_100n.png', 13.5, '图 11  R = 10 kΩ、C = 0.1 μF 时的 u_C 波形（时基 200 μs/Div；τ = 1 ms，半周期内充不满）')
caption('表 2  不同时间常数下半周期末电容电压的理论值（E = 3 V，T/2 = 0.5 ms）')
table(['C','τ = RC','τ /(T/2)','半周期末 u_C = E(1−e^(−T/2τ))','波形特征'], [
 ['1000 pF','10 μs','0.02','3.000 V','几乎垂直上升，接近方波'],
 ['3300 pF','33 μs','0.066','3.000 V','上升沿略圆，很快到 3 V'],
 ['10000 pF','100 μs','0.2','2.980 V','明显的指数曲线，半周期内基本充满'],
 ['0.1 μF','1 ms','2','1.180 V','充不到稳态，幅值下降，波形畸变'],
 ['1 μF（积分）','10 ms','20','0.146 V','近似三角波，积分电路'],
], widths=[1.8,1.5,1.4,4.3,3.8], font=9)

h2('6.3  微分电路（C = 3300 pF，R = 30 kΩ）')
para('微分电路的接法是把 3300 pF 的电容串联在信号源与输出之间，30 kΩ 的电阻从输出端接地，示波器 B 通道改接电阻两端电压 u_R。此时 τ = RC = 30 kΩ×3300 pF = 99 μs。因为输出是电阻上的电压，u_R 与流过电容的电流成正比；方波边沿处的电流很大，所以输出是一对尖脉冲。')
para('图 12 是时基 200 μs/Div 下的微分波形，屏幕内能看到完整的一正一负两个尖峰：输入上升沿的瞬间 u_R 跳到 +3 V，随后按 e^(−t/τ) 的指数规律衰减回 0；输入下降沿的瞬间 u_R 跳到 −3 V，随后也按指数规律衰减回 0。因为 τ = 99 μs，尖峰不是理想的“冲激”，而是有一个约 0.1～0.2 ms 的指数尾巴。图 13 是上升沿后正尖峰的衰减段和光标读数：T1 处 t = 2.088 ms，u_R = 1.247 V，即上升沿后 Δt = 88 μs，τ = −88 μs / ln(1.247/3) ≈ 100.2 μs，与理论值 99 μs 的相对误差约 +1.3%。')
pic('fig_diff.png', 13.5, '图 12  微分电路的 u_R 完整波形（时基 200 μs/Div；A 5 V/Div，B 1 V/Div）')
pic('fig_diff_zoom.png', 10.5, '图 13  微分电路放大波形与光标读数（时基 5 μs/Div；A 5 V/Div，B 1 V/Div）')
para('需要说明的是，本实验给的 RC 时间常数 99 μs 与半周期 500 μs 的比值 τ/(T/2) ≈ 0.2，并不是特别小。因此输出尖脉冲的衰减还比较慢，大约要几个 τ 才落到零。这时的电路是“近似微分”，要得到更理想的尖脉冲，应把 τ 减小到 T/2 的 1/10 以下，例如保持 R = 30 kΩ 不变时把 C 减小到 1000 pF 左右（τ = 30 μs）。')

h2('6.4  积分电路拓展（R = 10 kΩ，C = 1 μF）')
para('将 R、C 位置对调，从电容两端输出电压，并取 R = 10 kΩ、C = 1 μF，此时 τ = 10 ms，远大于方波的半周期 0.5 ms（τ/(T/2) = 20）。图 14 的波形表明：电容电压在每个半周期里只是近似直线地缓慢上升和下降，幅值很小，整体呈三角波的样子，这就是 RC 积分电路的波形变换作用。由于 τ 很大，电容在半个周期内充不满，它只是把输入的方波“平滑”成三角波。')
pic('fig_integrator.png', 13.5, '图 14  积分电路（R = 10 kΩ、C = 1 μF）的 u_C 波形（时基 200 μs/Div）')

h2('6.5  全响应（补充仿真）')
para('前面 6.1 节的上升沿和下降沿分别对应零状态响应和零输入响应。如果电容在换路前已经有初始电压 U₀，换路后同时又有外加激励 E，那么响应中既有初始储能的作用，也有外加激励的作用，这就是完全响应，u_C(t) = E + (U₀−E)e^(−t/τ)。')
para('为了在示波器上看到“初始电压不为零”的阶跃响应，我把 R = 10 kΩ、C = 10000 pF（τ = 100 μs）的方波频率提高到 5 kHz，此时 T = 0.2 ms，T/2 = 0.1 ms = τ。这样每半个周期电容来不及放完，下一个上升沿前还保留着约 0.81 V 的电压，再加上 3 V 的阶跃，就是全响应。按周期稳态计算，上升沿前 u_C = U₁ ≈ 0.81 V，下降沿前 u_C = U₂ ≈ 2.19 V，上升沿后的全响应为 u_C(t) = 3 + (0.81−3)e^(−t/100 μs)。')
para('图 15 是这组仿真的波形。可以看到每个上升沿后 u_C 从约 0.81 V（不是 0 V）按指数规律向 3 V 上升，到下降沿前约为 2.19 V；下降沿后又按指数规律下降到约 0.81 V，如此重复。波形起点不为零，正说明它是零输入响应与零状态响应共同作用的结果。图中光标在 t = 902.960 μs 时读出 u_C = 2.135 V；这个时刻是下降沿后 2.96 μs，按 2.193e^(−2.96/100) ≈ 2.13 V 计算，与读数吻合，说明全响应的三个要素（初始值、稳态值、时间常数）都对得上。')
pic('fig_full_response.png', 13.5, '图 15  R = 10 kΩ、C = 10000 pF 时的全响应波形（方波 5 kHz，T/2 = τ = 100 μs；时基 50 μs/Div；A 5 V/Div，B 2 V/Div）')

h2('6.6  时间常数测量结果汇总')
caption('表 3  时间常数 τ 的理论值与仿真测量值')
table(['组别','R / C','τ 理论值','光标读数','由读数算出的 τ','相对误差'], [
 ['1','10 kΩ / 1000 pF','10 μs','2.015 ms，2.298 V','10.33 μs','+3.3%'],
 ['2','10 kΩ / 3300 pF','33 μs','2.021 ms，1.402 V','33.34 μs','+1.0%'],
 ['3','10 kΩ / 10000 pF','100 μs','1.980 ms，23.342 mV','98.84 μs','−1.2%'],
 ['5','30 kΩ / 3300 pF（微分）','99 μs','2.088 ms，1.247 V','100.2 μs','+1.3%'],
], widths=[0.7,2.7,1.4,2.6,2.0,1.3], font=8.8)
para('注：第 1 组的另一组读数（2.021 ms、2.666 V）得 9.57 μs，两组平均约 9.95 μs；第 3 组用的是放电段（1.5 ms 时 3 V → 1.98 ms 时 23.342 mV）的读数；第 5 组是微分输出 u_R 的读数。')

h1('七、结果分析与讨论')
h2('7.1  仿真波形与理论波形的比较')
para('从图 4～图 11 和表 3 可以看出，仿真波形与理论公式计算出的指数曲线形状一致，时间常数测量值也都和 RC 的理论值相近（误差在 ±5% 以内）。τ = 10 μs、33 μs 时，半周期是 τ 的几十倍，电容能很快充满，波形的前沿很陡；C 增大到 0.1 μF 时（τ = 1 ms），一周期内充不满，幅值明显下降，波形畸变；τ 再大到 10 ms 时，输出已经接近三角波。这与“τ 越大，过渡过程越长”的结论完全相符。')
para('补充的全响应实验（图 15）中，u_C 不是从 0 V 开始，而是从约 0.81 V 开始按指数规律上升到约 2.19 V，再指数下降到约 0.81 V。按 u_C(t) = E + (U₀−E)e^(−t/τ) 计算，t = 0 时 u_C = U₀ = 0.81 V，t → ∞ 时趋于 3 V，不同时刻的数值与仿真读数相符。这说明全响应中既有初始电压的贡献，也有外加激励的贡献，二者可以分开计算再叠加。')
h2('7.2  误差产生的原因')
for s in ['（1）光标读数分辨率不够。本实验 τ 最小只有 10 μs，而示波器“时间”读数显示为 ms、3 位小数（1 μs 的分辨率）；±1 μs 的读数误差对 10 μs 就是 ±10%。第 1 组的 +3.3% 误差主要就是读数取整造成的。可用多次读数取平均（如上面的 10.33 和 9.57 平均得 9.95 μs）来减小。',
          '（2）信号源不是理想阶跃。仿真设置方波上升/下降时间为 100 ns，而理论公式假定的是 τ 时刻的瞬时阶跃；这对 10 μs 来说约为 1% 的影响，对 33 μs 和 100 μs 的影响更小。',
          '（3）示波器的显示分辨率、扫描线的粗细，以及用眼睛判断“读数的位置”也有影响；把时基调大虽能减少时间读数误差，但会丢掉起始段。',
          '（4）理论计算时用的是标称值 R、C，未考虑器件的容差和温度系数；仿真中用的是理想 R、C 模型（没有串联电感、漏电阻）。若做实物实验，信号源内阻、示波器的输入电阻（1 MΩ）和输入电容（约 20 pF）都会对被测 RC 产生负载效应，使测得的时间常数偏大。',
          '（5）线路连接、引线电感和接触电阻等分布参数在仿真中没有体现；实验中应注意信号源与示波器共地，避免引入干扰。']:
    para(s)
h2('7.3  时间常数对暂态过程的影响')
para('（1）当 τ ≪ T/2 时（本实验 10 μs、33 μs、100 μs），电容在半周期内能完成充放电，u_C 的波形接近方波，仅在上升、下降沿处按指数规律变化；τ 越小，上升沿越陡，输出越接近输入的方波。')
para('（2）当 τ 与 T/2 可比时（如 1 ms 与 0.5 ms），半周期内电容电压只充到 1.18 V 左右，远小于 3 V，输出的幅值明显减小，波形变为“小锯齿状”，失真明显。')
para('（3）当 τ ≫ T/2 时（如 10 ms 与 0.5 ms），电容只来得及作幅度很小的缓慢变化，输出近似为三角波（积分电路）。')
para('（4）τ 的大小只由电路参数 R、C 决定：增大 C 或 R 都会使 τ 增大、过渡过程变慢。本实验中把 C 从 1000 pF 增加到 3300 pF、10000 pF、0.1 μF，波形从“几乎是方波”逐渐变为“指数曲线”再到“锯齿”，直观验证了这一点。')
h2('7.4  微分、积分电路的形成条件')
para('微分电路要求 τ ≪ T/2：此时电容在很短时间内就充满，输入电压的变化几乎全部落在电容上，电阻上的电压与输入电压的微分成正比。积分电路要求 τ ≫ T/2：电容充放电很慢，其电压是输入电压的积分，输出近似三角波。本实验的微分电路 τ = 99 μs、T/2 = 500 μs，τ/(T/2) = 0.2，属于近似微分，输出是较宽的指数尖脉冲而不是很窄的冲激，这一点也从波形中看出来了。')

h1('八、反思与拓展')
h2('8.1  与实物实验的比较')
para('用 Multisim 做这个实验的优点是很明显的：元件参数可以精确设定，读数没有探头干扰，波形干净、可以放大细看，还能很快地把 C 换成不同值比较。缺点是仿真过于理想，没有温度、容差、噪声、寄生参数和负载效应，测量结果会比实际实验“漂亮”。实物实验虽然麻烦，但能亲手体会示波器的调节、共地、探头补偿和读数误差等问题，两者结合更容易把概念弄明白。')
h2('8.2  工程应用')
para('RC 一阶电路是很多电路的基础：RC 充放电可用于延时、定时和波形产生；RC 低通/高通滤波可用于信号滤波和抗混叠；微分电路可用于提取脉冲边沿（如触发脉冲的形成），积分电路可用于把方波变三角波、做斜坡发生器；示波器探头里的可调电容补偿、开机复位电路、RC 消抖等也都与 RC 的暂态过程有关。此外，555 定时器、单稳态触发器等也都是利用 RC 充放电来定时的。')
h2('8.3  改进方向')
for s in ['（1）测量 τ 时可多用几组读数，并对数据取平均；或使用仿真软件的测量光标/导出数据工具，以减小读数误差。',
          '（2）可在电路中串入信号源内阻、给电阻电容设置容差，观察参数分散性对 τ 的影响。',
          '（3）改变方波的频率和占空比，观察不同 T/2 与 τ 比值下波形的变化，验证微分、积分电路的适用条件。',
          '（4）在实物实验中，应选用合适的示波器探头倍数（如 10×）和合适的时基，并注意信号源与示波器共地。']:
    para(s)
para('通过这次仿真，我对 RC 一阶电路的零输入响应、零状态响应、时间常数 τ 和微积分电路的条件有了比较直观的认识：以前只是在书上推导 e 的指数公式，这次在示波器上看到它从 0 升到 3 V 的圆弧、看到时间常数变大后波形怎样一步步变形，理解深多了。', before=3)

h1('参考资料')
for s in ['[1] 《电路分析实验》指导书，实验四：RC 一阶电路的响应测试。',
          '[2] 邱关源，罗先觉．电路（第五版）[M]．北京：高等教育出版社，2006．',
          '[3] 李瀚荪．电路分析基础（第四版）[M]．北京：高等教育出版社，2006．',
          '[4] NI Multisim 14.3 使用手册．']:
    para(s, indent=False, size=9.5, after=1)

h1('附图材料')
para('附：本报告的仿真电路文件为 rc_1000p.ms14、rc_3300p.ms14、rc_10000p.ms14、rc_100n.ms14、rc_diff.ms14、rc_integrator.ms14、rc_full_5k.ms14、rc_ur_1000p.ms14（均为 Multisim 14.3 格式）；示波器白底截图、放大波形截图也放在同一个文件夹的“仿真截图”里，可用于核对。', indent=False)

add_page_number_footer()
doc.save(OUT)
print('saved', OUT, os.path.getsize(OUT))
