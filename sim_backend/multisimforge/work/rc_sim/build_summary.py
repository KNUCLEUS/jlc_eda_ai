# -*- coding: utf-8 -*-
import os
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

OUT = os.environ.get('RC_SUMMARY_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', '姓名-班级-章节小结.docx'))
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21); sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.3); sec.left_margin = Cm(2.8); sec.right_margin = Cm(2.5)
st = doc.styles['Normal']; st.font.name='宋体'; st.font.size=Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')


def rf(r, size=10.5, bold=False, name='宋体'):
    r.font.name = name; r._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    r.font.size = Pt(size); r.bold = bold


def p(text='', size=10.5, bold=False, name='宋体', align=None, indent=True, before=0, after=0, line=1.5):
    q = doc.add_paragraph(); pf = q.paragraph_format
    pf.first_line_indent = Pt(size*2) if indent else Pt(0)
    pf.space_before = Pt(before); pf.space_after = Pt(after); pf.line_spacing = line
    if align is not None: q.alignment = align
    r = q.add_run(text); rf(r, size, bold, name); return q


p('《电路分析》章节小结', size=22, bold=True, name='黑体', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, before=30)
p('—— 一阶电路的时域分析', size=16, bold=True, name='黑体', align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=20)
p('姓名：____________　　学号：____________　　班级：____________', 11, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=16)

for h, t in [
 ('1. 换路定则与初始值', '换路瞬间，电容电压和电感电流不能突变：u_C(0+) = u_C(0−)，i_L(0+) = i_L(0−)（换路瞬间无冲激时）。求初始值时，先画出 0− 等效电路求 u_C(0−)、i_L(0−)，再把电容换成电压源、电感换成电流源得到 0+ 等效电路，求其他电压、电流的初始值。'),
 ('2. 一阶电路与时间常数', '只含一个独立储能元件的电路叫一阶电路。RC 串联电路的时间常数 τ = RC；RL 电路为 τ = L/R。τ 的单位是秒，它只由电路的结构和参数决定，与激励无关；τ 越大，过渡过程越慢。'),
 ('3. 零输入、零状态与全响应', '零输入响应是电路在没有外加激励时由初始储能引起的响应，按指数规律衰减：u_C(t) = U₀e^(−t/τ)。零状态响应是初始储能为零、由外加激励引起的响应：u_C(t) = E(1−e^(−t/τ))。两者的叠加就是完全响应：u_C(t) = E + (U₀−E)e^(−t/τ)。'),
 ('4. 三要素法', '对直流激励下的一阶电路，任一响应都可写成 f(t) = f(∞) + [f(0₊) − f(∞)]e^(−t/τ)。三要素是初始值 f(0₊)、稳态值 f(∞) 和时间常数 τ；求出这三者，整个响应就写出来了。'),
 ('5. 时间常数的测定', '由零输入响应（衰减到 0.368U₀）或零状态响应（上升到 0.632E）所对应的时间都可读出 τ。实验中用方波的上升沿/下降沿分别模拟零状态响应与零输入响应，把示波器时基调到合适档位，用光标读出 0.632E 或 0.368U₀ 对应的时刻。τ 较小时，光标读数误差相对较大，应多次读数取平均。'),
 ('6. 微分电路与积分电路', 'RC 串联电路从 R 端输出，当 τ ≪ T/2 时构成微分电路，输出正比于输入电压的微分；方波激励下输出为一对正负尖脉冲。从 C 端输出、且 τ ≫ T/2 时构成积分电路，输出正比于输入电压的积分；方波激励下输出近似为三角波。'),
 ('7. 学习体会', '通过这次仿真与整理，我理解了“电容电压不能突变”的本质和换路定则的用法；用指数曲线和三要素法能很快写出一阶电路的响应；也明白了时间常数 τ 与输入周期 T/2 的比值，直接决定了输出的形状——从接近方波到畸变，再到近似三角波。仿真可以方便地改变参数，但要结合实物实验，才能发现仪器、内阻、容差等带来的实际误差。'),
]:
    q = doc.add_paragraph(); q.paragraph_format.space_before=Pt(8); q.paragraph_format.space_after=Pt(2)
    q.paragraph_format.keep_with_next=True
    r = q.add_run(h); rf(r, 12, True)
    p(t)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
doc.save(OUT)
print('saved', OUT)
