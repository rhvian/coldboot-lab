# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image, ImageDraw
import sys, math
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import v2_motion as m
W,H=m.W,m.H
EXP=ROOT/"export"; EXP.mkdir(exist_ok=True)
img=m.make_bg(m.CYAN,m.AMBER,0).copy()
d=ImageDraw.Draw(img)
# extra vignette / dramatic amber glow right-bottom
# GPU motif right
cx,cy=1625,346
# outer glow halo
for r in range(290,120,-14):
    d.ellipse([cx-r,cy-r*0.86,cx+r,cy+r*0.86],outline=(17+int((290-r)*0.10),37+int((290-r)*0.14),52+int((290-r)*0.16)),width=8)
# pins
for i in range(11):
    xx=cx-170+i*34
    d.rounded_rectangle([xx-5,cy-232,xx+5,cy-170],radius=3,fill=(22+int(i*2),52+int(i*3),73),outline=(79,168,203),width=1)
    d.rounded_rectangle([xx-5,cy+170,xx+5,cy+232],radius=3,fill=(22+int(i*2),52+int(i*3),73),outline=(79,168,203),width=1)
for i in range(8):
    yy=cy-145+i*41
    d.rounded_rectangle([cx-218,yy-5,cx-170,yy+5],radius=3,fill=(22,52,73),outline=(79,168,203),width=1)
    d.rounded_rectangle([cx+170,yy-5,cx+218,yy+5],radius=3,fill=(22,52,73),outline=(79,168,203),width=1)
# chip body
d.rounded_rectangle([cx-178,cy-180,cx+178,cy+180],radius=34,fill=(8,19,32),outline=(73,182,216),width=5)
d.rounded_rectangle([cx-126,cy-130,cx+126,cy+130],radius=22,fill=(13,35,53),outline=(42,114,143),width=2)
d.text((cx,cy-88),"RTX",font=m.font(m.F_BOLD,58),fill=m.WHITE,anchor="mm")
d.text((cx,cy-8),"4080",font=m.font(m.F_BOLD,76),fill=m.CYAN,anchor="mm")
d.text((cx,cy+56),"SUPER",font=m.font(m.F_BOLD,31),fill=(194,224,238),anchor="mm")
d.text((cx,cy+103),"32GB vGPU",font=m.font(m.F_BOLD,31),fill=m.AMBER,anchor="mm")
# little status tags around chip
d.rounded_rectangle([cx-116,cy+198,cx+116,cy+248],radius=14,fill=(27,22,10),outline=m.AMBER,width=2)
d.text((cx,cy+224),"被它说“装不下”",font=m.font(m.F_BOLD,26),fill=(255,211,122),anchor="mm")

# brand
d.ellipse([88,72,104,88],fill=m.CYAN)
d.text((122,62),"冷启动实验室",font=m.font(m.F_BOLD,39),fill=m.WHITE)
d.text((376,69),"/  真机实测",font=m.font(m.F_REG,27),fill=m.MUTED)

# main title with subtle shadow
def big(xy,s,sz,col,anchor="la",shadow=True):
    f=m.font(m.F_BOLD,sz)
    if shadow: d.text((xy[0]+4,xy[1]+5),s,font=f,fill=(4,9,17),anchor=anchor)
    d.text(xy,s,font=f,fill=col,anchor=anchor)
big((84,146),"32G",180,m.CYAN)
d.text((514,142),"显卡",font=m.font(m.F_BOLD,174),fill=m.WHITE)
big((88,338),"硬开 100 万上下文",122,m.AMBER)
d.text((92,504),"Muse Glimmer 1.5 30B 实测",font=m.font(m.F_BOLD,48),fill=m.WHITE)
d.text((92+int(d.textlength("Muse Glimmer 1.5 30B 实测",font=m.font(m.F_BOLD,48)))+24,509),"/  Q6_K + q8_0 KV",font=m.font(m.F_BOLD,40),fill=m.CYAN)
# red quote + result
qx,qy=92,594
quote="“32GB 显存装不下，速度会暴跌。”"
fq=m.font(m.F_BOLD,43); qw=d.textlength(quote,font=fq)
d.rounded_rectangle([qx,qy,qx+qw+54,qy+66],radius=16,fill=(40,18,23),outline=(152,65,73),width=2)
d.text((qx+27,qy+12),quote,font=fq,fill=(255,176,181))
# strike just '32GB 显存装不下'? strike whole verdict in subtle red
# big hook
big((90,678),"模型说装不下，",80,m.WHITE)
# "结果它自己住进去了" as second line or same? Put ink + cyan
d.text((90,766),"结果，它自己住进去了。",font=m.font(m.F_BOLD,76),fill=(245,196,84))

# metrics bar bottom
# thin rule
d.line([(90,876),(1830,876)],fill=(55,73,100),width=2)
d.rounded_rectangle([90,904,830,1032],radius=20,fill=(8,19,32),outline=(37,106,134),width=2)
d.text((120,928),"实测显存占用",font=m.font(m.F_BOLD,33),fill=m.MUTED)
d.text((122,958),"92.4%",font=m.font(m.F_BOLD,70),fill=m.CYAN)
# small bar on right side card
d.rounded_rectangle([440,982,790,1002],radius=12,fill=(25,37,54))
d.rounded_rectangle([440,982,440+int(350*0.924),1002],radius=12,fill=m.CYAN)
d.text((442,1007),"30,281 / 32,760 MiB",font=m.font(m.F_MONO,19),fill=(172,196,218))
# second metric
d.rounded_rectangle([880,904,1830,1032],radius=20,fill=(28,22,11),outline=(125,91,33),width=2)
d.text((910,926),"Prefill · 首字前等待",font=m.font(m.F_BOLD,33),fill=(255,214,147))
d.text((912,954),"26:32",font=m.font(m.F_BOLD,78),fill=m.AMBER)
d.text((1260,972),"真 1M 上下文，读完这一篇才开口",font=m.font(m.F_REG,28),fill=(232,218,198))

# slight vignette corners
# top right label inside safe margins
d.text((W-72,66),"实测数据 · 真实日志 · 非剪辑特效",font=m.font(m.F_REG,24),fill=(116,138,164),anchor="ra")
cover=EXP/"EP05_MuseGlimmer_1M_HumanCut_v2_Cover.jpg"
img.save(cover,quality=95)
thumb=EXP/"EP05_MuseGlimmer_1M_HumanCut_v2_Thumbnail_1280x720.jpg"
img.resize((1280,720),Image.Resampling.LANCZOS).save(thumb,quality=93)
print(cover,thumb)
