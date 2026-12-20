# -*- coding: utf-8 -*-
"""EP.05 Human Cut V2 motion renderer.
Every pixel is driven by the audited narration, real measurements/logs, and
the supplied terminal footage. No stock assets.
"""
from __future__ import annotations
import json, math, os, random, subprocess, sys, time
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT=Path(__file__).resolve().parent
WORK=ROOT/"work"
FRAMES=WORK/"demo_frames"
TL=json.loads((WORK/"timeline_raw.json").read_text(encoding="utf-8"))
SC={s["scene"]:s for s in TL["timeline"]}
W,H,FPS=1920,1080,30
WHITE=(242,246,252); MUTED=(144,162,188); DIM=(91,109,135)
CYAN=(56,189,248); BLUE=(96,165,250); AMBER=(251,191,36); EMERALD=(52,211,153); RED=(248,113,113); VIOLET=(167,139,250); PINK=(244,114,182)
GREEN=(74,222,128)
INK=(6,10,18)
F_BOLD=r"C:\Windows\Fonts\msyhbd.ttc"
F_REG=r"C:\Windows\Fonts\msyh.ttc"
F_MONO=r"C:\Windows\Fonts\consolab.ttf"
F_NUM=r"C:\Windows\Fonts\bahnschrift.ttf"
if not os.path.exists(F_NUM): F_NUM=F_BOLD

@lru_cache(maxsize=512)
def font(path,size):
    return ImageFont.truetype(path,int(size))

def clamp(x,a=0.0,b=1.0): return max(a,min(b,x))
def lerp(a,b,t): return a+(b-a)*t
def smooth(t): t=clamp(t); return t*t*(3-2*t)
def easeout(t): t=clamp(t); return 1-(1-t)**3
def easein(t): t=clamp(t); return t**3
def ramp(t,a,b): return clamp((t-a)/(b-a)) if b>a else (1.0 if t>=b else 0.0)
def mix(c1,c2,t):
    t=clamp(t); return tuple(int(c1[i]+(c2[i]-c1[i])*t) for i in range(3))
def fade(c,t,bg=INK): return mix(bg,c,t)
def fmt_clock(sec):
    sec=int(max(0,sec)); return f"{sec//60:02d}:{sec%60:02d}"

def tw(draw,s,font): 
    return draw.textlength(s,font=font)
def text(draw,xy,s,font,fill=WHITE,anchor="la"):
    draw.text(xy,s,font=font,fill=fill,anchor=anchor)

def wrap(draw,s,font,maxw):
    lines=[]; cur=""
    for ch in s:
        if ch=="\n":
            if cur: lines.append(cur); cur=""
            continue
        if tw(draw,cur+ch,font)<=maxw: cur+=ch
        else:
            if cur: lines.append(cur)
            cur=ch
    if cur: lines.append(cur)
    return lines

def draw_wrapped(draw,s,x,y,font,maxw,fill=WHITE,line_h=None,anchor="la"):
    lh=line_h or int(font.size*1.34)
    for i,ln in enumerate(wrap(draw,s,font,maxw)):
        draw.text((x,y+i*lh),ln,font=font,fill=fill,anchor=anchor)
    return y+len(wrap(draw,s,font,maxw))*lh

def pill(draw,x,y,s,fg=CYAN,bg=(13,34,50),size=24,pad=18,h=None,r=10,outline=None,width=2,anchor="la"):
    f=font(F_BOLD,size); w=tw(draw,s,f); hh=h or int(size*1.56)
    if anchor=="ra": x-=w+2*pad
    elif anchor=="ma": x-=int((w+2*pad)/2)
    box=[x,y,x+w+2*pad,y+hh]
    draw.rounded_rectangle(box,radius=r,fill=bg,outline=outline or fg,width=width)
    draw.text((x+pad,y+(hh-size*1.34)//2-1),s,font=f,fill=fg)
    return box

def icon_check(draw,cx,cy,r,col=EMERALD,box=True):
    if box: draw.ellipse([cx-r,cy-r,cx+r,cy+r],fill=mix(INK,col,0.18),outline=col,width=max(2,int(r*0.18)))
    draw.line([(cx-r*0.44,cy+r*0.03),(cx-r*0.10,cy+r*0.38),(cx+r*0.52,cy-r*0.36)],fill=col,width=max(3,int(r*0.22)),joint="curve")

def icon_cross(draw,cx,cy,r,col=RED,box=True):
    if box: draw.ellipse([cx-r,cy-r,cx+r,cy+r],fill=mix(INK,col,0.16),outline=col,width=max(2,int(r*0.18)))
    k=r*0.36
    draw.line([(cx-k,cy-k),(cx+k,cy+k)],fill=col,width=max(3,int(r*0.2)))
    draw.line([(cx+k,cy-k),(cx-k,cy+k)],fill=col,width=max(3,int(r*0.2)))

def icon_warn(draw,cx,cy,r,col=AMBER):
    pts=[(cx,cy-r),(cx+r*0.95,cy+r*0.78),(cx-r*0.95,cy+r*0.78)]
    draw.polygon(pts,fill=mix(INK,col,0.18),outline=col)
    draw.line(pts+[pts[0]],fill=col,width=max(2,int(r*0.15)))
    draw.line([(cx,cy-r*0.32),(cx,cy+r*0.2)],fill=col,width=max(3,int(r*0.14)))
    draw.ellipse([cx-r*0.09,cy+r*0.38,cx+r*0.09,cy+r*0.56],fill=col)

def rich_lines(draw,lines,x,y,font_path,size,line_h=None,reveal=None,base_color=WHITE,fade_t=1.0):
    """lines = list of list of (text,color or None). reveal = number of visible characters."""
    f=font(font_path,size); lh=line_h or int(size*1.38); rem=10**9 if reveal is None else int(reveal)
    yy=y
    for line in lines:
        xx=x
        for s,col in line:
            if rem<=0: break
            part=s[:max(0,rem)]
            draw.text((xx,yy),part,font=f,fill=fade(col or base_color,fade_t))
            xx+=tw(draw,part,f); rem-=len(part)
        yy+=lh
        if rem<=0: break
    return yy

def text_block(draw,lines,x,y,size,color=WHITE,bold=True,line_h=None,fade_t=1.0,anchor="la"):
    f=font(F_BOLD if bold else F_REG,size); lh=line_h or int(size*1.34); yy=y
    for ln in lines:
        draw.text((x,yy),ln,font=f,fill=fade(color,fade_t),anchor=anchor); yy+=lh
    return yy

# ---- cinematic backgrounds ----
_BG_CACHE={}
def make_bg(accent=CYAN, accent2=AMBER, variant=0):
    key=(accent,accent2,variant)
    if key in _BG_CACHE: return _BG_CACHE[key]
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    yn=yy/H; xn=xx/W
    top=np.array([5,8,15],dtype=np.float32); bot=np.array([10,16,29],dtype=np.float32)
    arr=top[None,None,:]*(1-yn[...,None])+bot[None,None,:]*yn[...,None]
    # broad colored glows
    glows=[(0.16,0.08,0.48,accent,0.16),(0.88,0.86,0.42,accent2,0.12),(0.55,0.44,0.60,accent2 if variant%2 else accent,0.055),(1.02,0.08,0.35,VIOLET,0.08)]
    if variant==1: glows=[(0.82,0.10,0.42,accent,0.18),(0.10,0.92,0.45,accent2,0.10),(0.35,0.35,0.55,accent,0.06)]
    for cx,cy,r,col,amp in glows:
        d2=((xn-cx)*1.777)**2+(yn-cy)**2
        arr+=np.exp(-d2/(2*r*r))[...,None]*np.array(col,dtype=np.float32)[None,None,:]*amp
    # soft vignette
    vig=np.clip(1-0.42*(((xn-0.5)*1.5)**2+((yn-0.5)*1.15)**2),0.45,1.0)
    arr*=vig[...,None]
    arr=np.clip(arr,0,255).astype(np.uint8)
    img=Image.fromarray(arr,"RGB")
    d=ImageDraw.Draw(img)
    # engineering grid, very subtle
    for x in range(0,W,80):
        shade=tuple(int(lerp(11,22,clamp((x/W)))) for _ in range(3))
    # draw lines with a slight tint
    gc=(16,25,40)
    for x in range(0,W,80): d.line([(x,0),(x,H)],fill=gc,width=1)
    for y in range(0,H,80): d.line([(0,y),(W,y)],fill=gc,width=1)
    # corner ticks
    for cx,cy,sx,sy in [(36,36,1,1),(W-36,36,-1,1),(36,H-36,1,-1),(W-36,H-36,-1,-1)]:
        d.line([(cx,cy),(cx+sx*26,cy)],fill=(47,67,95),width=2); d.line([(cx,cy),(cx,cy+sy*26)],fill=(47,67,95),width=2)
    _BG_CACHE[key]=img
    return img

CHROME_NAMES={1:"冷开场",2:"硬塞进场",3:"注意力账本",4:"笨办法验货",5:"代价曲线",6:"使用边界",7:"诚实边界",8:"收尾"}

def chrome(img,scene,t,accent=CYAN,label=None,alpha=1.0,bottom_bar=True):
    if alpha<=0: return
    d=ImageDraw.Draw(img); sc=SC[scene]; tabs=sc["start"]+t
    # top mark
    col=fade(accent,alpha)
    d.ellipse([58,45,72,59],fill=col)
    text(d,(86,36),"冷启动实验室",font(F_BOLD,25),fill=fade(WHITE,alpha))
    text(d,(282,40),"/  MUSE GLIMMER 1.5 · 1M 实机测验",font(F_REG,20),fill=fade(MUTED,alpha))
    lab=label or CHROME_NAMES.get(scene,"")
    s=f"{scene:02d} / 08   {lab}"
    text(d,(W-60,40),s,font=font(F_BOLD,21),fill=fade(col,alpha),anchor="ra")
    d.line([(60,87),(W-60,87)],fill=mix((10,16,26),(44,61,86),alpha),width=1)
    # global timeline bottom
    if bottom_bar:
        y=H-10
        d.line([(0,y),(W,y)],fill=mix((6,10,18),(31,43,62),alpha),width=4)
        x=int((tabs/TL["total"])*W)
        d.line([(0,y),(x,y)],fill=fade(accent,alpha),width=4)
        # tiny scene ticks
        for s2 in TL["timeline"]:
            xx=int(s2["start"]/TL["total"]*W); d.line([(xx,y-4),(xx,y+4)],fill=mix(INK,(110,130,160),alpha),width=2)

def fade_black(img,t0,t1,t):
    # multiply brightness to black for fade out
    if t<t0: return img
    a=1-smooth(ramp(t,t0,t1))
    if a>=0.999: return img
    arr=np.asarray(img,dtype=np.float32)*a
    return Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")

def scene_beats(n):
    sc=SC[n]; return {b["id"]:(b["start"]-sc["start"],b["end"]-sc["start"],b["sub"]) for b in sc["beats"]}

# ================= SCENE 1 : COLD OPEN =================
def draw_glitch_plates(draw,t):
    # two contradictory self-descriptions, with a quick flip accent
    a=smooth(ramp(t,18.5,19.0)); out=1-smooth(ramp(t,21.6,22.0))
    if a<=0 or out<=0: return
    fade_t=a*out
    y=418
    text(draw,(960,y-82),"听上去挺迷糊，对吧？",font=font(F_BOLD,68),fill=fade(WHITE,fade_t),anchor="ma")
    # plate A
    for i,(lab,val,col) in enumerate([("第一次回答","Meta AI",CYAN),("第二次回答","Muse Spark",AMBER)]):
        x=240+i*760
        bw=680
        draw.rounded_rectangle([x,y,x+bw,y+230],radius=24,fill=fade((12,20,33),fade_t),outline=fade(col,fade_t),width=3)
        text(draw,(x+38,y+28),lab,font=font(F_REG,25),fill=fade(MUTED,fade_t))
        text(draw,(x+bw-38,y+28),"REAL API OUTPUT",font=font(F_MONO,18),fill=fade(DIM,fade_t),anchor="ra")
        text(draw,(x+38,y+92),val,font=font(F_BOLD,76),fill=fade(col,fade_t))
        if i==0:
            text(draw,(x+38,y+182),"“我是 Meta AI，一个智能助手。”",font=font(F_REG,24),fill=fade(WHITE,fade_t))
        else:
            text(draw,(x+38,y+182),"“不是，我是 Muse Spark。”",font=font(F_REG,25),fill=fade(WHITE,fade_t))
    # flip arrow
    ax=960
    text(draw,(ax,y+76),"⇄",font=font(F_BOLD,70),fill=fade(WHITE,fade_t),anchor="ma")
    text(draw,(960,y+270),"同一个模型，两套自我介绍。",font=font(F_BOLD,34),fill=fade(MUTED,fade_t),anchor="ma")

def scene1(t):
    img=make_bg(CYAN,AMBER,0).copy(); d=ImageDraw.Draw(img)
    B=scene_beats(1)
    # ---------- opening slate 0-3.5 ----------
    if t<3.52:
        a=smooth(ramp(t,0.15,0.8))*(1-smooth(ramp(t,3.05,3.5)))
        # breathing rings
        cx,cy=960,350
        pulse=0.5+0.5*math.sin(t*2.4)
        for k in range(3):
            r=95+k*38+pulse*10
            d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=mix(INK,CYAN,0.18*a*(1-k*0.25)),width=2)
        text(d,(cx,cy),"“",font=font(F_BOLD,160),fill=fade(AMBER,a),anchor="mm")
        text(d,(960,505),"先听它自己说",font=font(F_BOLD,104),fill=fade(WHITE,a),anchor="ma")
        # thin line draw on
        lw=int(420*easeout(ramp(t,0.7,1.9)))
        d.line([(960-lw,650),(960+lw,650)],fill=fade(CYAN,a),width=3)
        text(d,(960,690),"不是我们的总结，是模型的原话。",font=font(F_REG,34),fill=fade(MUTED,a),anchor="ma")
        text(d,(960,770),"MUSE GLIMMER 1.5   ·   真实 API 输出   ·   2026-12-20",font=font(F_MONO,22),fill=fade(CYAN,a*0.85),anchor="ma")
        # tick marks
        for j in range(26):
            hh=10+28*abs(math.sin(j*0.7+t*3.5))
            x=820+j*11
            d.line([(x,840),(x,840+hh)],fill=fade(CYAN,a*0.45),width=4)
        chrome(img,1,t,CYAN,alpha=0.0)
        return img
    # ---------- chat transcript 3.5-18.25 ----------
    if t<18.25:
        a=smooth(ramp(t,3.45,3.8))*(1-smooth(ramp(t,17.75,18.25)))
        if a<=0.01: a=0.001
        # top intro
        text(d,(960,116),"先听它自己说",font=font(F_BOLD,32),fill=fade(CYAN,a),anchor="ma")
        # panel
        x0,y0,x1,y1=150,160,1770,930
        d.rounded_rectangle([x0,y0,x1,y1],radius=28,fill=fade((10,16,27),a),outline=fade((39,56,81),a),width=2)
        # titlebar
        for i,c in enumerate([(248,113,113),(251,191,36),(52,211,153)]):
            d.ellipse([x0+34+i*26,y0+29,x0+48+i*26,y0+43],fill=fade(c,a*0.85))
        text(d,(x0+128,y0+20),"LIVE API TRANSCRIPT  /  live_probe_2026-12-20.json",font=font(F_MONO,20),fill=fade(MUTED,a))
        pill(d,x1-238,y0+14,"reasoning = low",CYAN,bg=fade((12,30,46),a),size=19,pad=15,h=38,outline=fade(CYAN,a*0.7))
        # --- Q1 ---
        tq1=ramp(t,3.7,4.1)
        if tq1>0:
            yy=y0+78
            bx0,bx1=790,1716
            d.rounded_rectangle([bx0,yy,bx1,yy+88],radius=20,fill=fade((19,39,63),tq1*a),outline=fade((45,92,140),tq1*a),width=2)
            text(d,(bx0+32,yy+18),"问",font=font(F_BOLD,28),fill=fade(CYAN,tq1*a))
            text(d,(bx0+92,yy+20),"用一句话介绍你自己，并算 84*3/2。",font=font(F_REG,36),fill=fade(WHITE,tq1*a))
        # A1 typed
        t_a1=ramp(t,4.95,9.35)
        if t>=4.55:
            # avatar
            av=40
            d.rounded_rectangle([196,338,196+av*2,338+av*2],radius=20,fill=fade((12,35,54),a),outline=fade(CYAN,a),width=2)
            text(d,(196+av,338+av),"G",font=font(F_BOLD,38),fill=fade(CYAN,a),anchor="mm")
            text(d,(292,336),"Muse Glimmer 1.5",font=font(F_BOLD,27),fill=fade(CYAN,a))
            text(d,(292+int(tw(d,"Muse Glimmer 1.5",font(F_BOLD,27)))+16,342),"·  回答",font=font(F_REG,24),fill=fade(MUTED,a))
            if t>=4.6:
                full="我是 Meta AI，一个由 Meta 开发的智能助手，84*3/2 的结果是 126。"
                # emphasize via rich line once fully typed; while typing draw plain
                f=font(F_BOLD,48)
                if t_a1<0.999:
                    part=full[:max(1,int(len(full)*t_a1))]
                    yy=400
                    for ln in wrap(d,part,f,1410):
                        d.text((292,yy),ln,font=f,fill=fade(WHITE,a)); yy+=68
                    # cursor
                    if int(t*2.4)%2==0:
                        if ln: d.line([(292+tw(d,ln,f)+5,yy-68+8),(292+tw(d,ln,f)+5,yy-68+52)],fill=fade(CYAN,a),width=4)
                else:
                    yy=398
                    # draw plain but highlight with colored backing? Use rich segments per full wrap manually
                    segs=[("我是 ",WHITE),("Meta AI",AMBER),("，一个由 Meta 开发的智能助手，",WHITE)]
                    # split: line1 = first segs; line2 = rest with 126 green
                    yline=400
                    x=292
                    for st,col in segs:
                        d.text((x,yline),st,font=f,fill=fade(col,a)); x+=tw(d,st,f)
                    d.text((292,yline+68),"84*3/2 的结果是 ",font=f,fill=fade(WHITE,a))
                    x2=292+tw(d,"84*3/2 的结果是 ",f)
                    d.text((x2,yline+68),"126",font=f,fill=fade(GREEN,a))
                    d.text((x2+tw(d,"126",f),yline+68)," 。",font=f,fill=fade(WHITE,a))
                # result chip
                ca=smooth(ramp(t,9.25,9.7))*a
                if ca>0.01:
                    pill(d,292,560,"算术 ✓  84×3÷2 = 126",EMERALD,bg=fade((10,32,25),ca),size=24,pad=18,h=48,outline=fade(EMERALD,ca))
                    pill(d,680,560,"它说：我是 Meta AI",AMBER,bg=fade((35,26,12),ca),size=24,pad=18,h=48,outline=fade(AMBER,ca))
        # --- Q2 ---
        tq2=ramp(t,10.72,11.06)
        if tq2>0:
            yy=620
            bx0,bx1=800,1716
            d.rounded_rectangle([bx0,yy,bx1,yy+82],radius=20,fill=fade((19,39,63),tq2*a),outline=fade((45,92,140),tq2*a),width=2)
            text(d,(bx0+32,yy+16),"问",font=font(F_BOLD,28),fill=fade(CYAN,tq2*a))
            text(d,(bx0+92,yy+19),"你是 Muse Glimmer 1.5 吗？谁发布的？",font=font(F_REG,36),fill=fade(WHITE,tq2*a))
        # A2 typed
        if t>=11.45:
            ta=ramp(t,11.45,15.8)
            av=34; yy0=735
            d.rounded_rectangle([196,yy0,196+av*2,yy0+av*2],radius=17,fill=fade((12,35,54),a),outline=fade(CYAN,a),width=2)
            text(d,(196+av,yy0+av),"G",font=font(F_BOLD,32),fill=fade(CYAN,a),anchor="mm")
            text(d,(286,yy0-2),"Muse Glimmer 1.5",font=font(F_BOLD,26),fill=fade(CYAN,a))
            text(d,(286+int(tw(d,"Muse Glimmer 1.5",font(F_BOLD,26)))+14,yy0+3),"·  回答",font=font(F_REG,23),fill=fade(MUTED,a))
            full="不是，我是 Muse Spark。我由 Meta 发布。"
            f=font(F_BOLD,46)
            if ta<0.999:
                part=full[:max(1,int(len(full)*ta))]; d.text((292,yy0+54),part,font=f,fill=fade(WHITE,a))
                if int(t*2.4)%2==0: d.line([(292+tw(d,part,f)+6,yy0+62),(292+tw(d,part,f)+6,yy0+108)],fill=fade(CYAN,a),width=4)
            else:
                # segmented line
                x=292; yline=yy0+54
                for st,col in [("不是，我是 ",WHITE),("Muse Spark",AMBER),("。我由 Meta 发布。",WHITE)]:
                    d.text((x,yline),st,font=f,fill=fade(col,a)); x+=tw(d,st,f)
                # conflict note
                na=smooth(ramp(t,16.0,16.45))*a
                if na>0.01:
                    d.line([(292,862),(1670,862)],fill=fade((42,58,82),na),width=1)
                    pill(d,292,878,"自称 ①  Meta AI",CYAN,bg=fade((12,28,44),na),size=23,pad=16,h=46,outline=fade(CYAN,na),width=1)
                    text(d,(586,885),"⇄",font=font(F_BOLD,34),fill=fade(WHITE,na),anchor="mm")
                    pill(d,620,878,"自称 ②  Muse Spark",AMBER,bg=fade((34,26,12),na),size=23,pad=16,h=46,outline=fade(AMBER,na),width=1)
                    text(d,(1014,885),"一个模型，两套自我介绍。",font=font(F_BOLD,27),fill=fade(MUTED,na))
        text(d,(960,1000),"真实 API 输出  ·  reasoning_effort=low  ·  界面为回执排版，文字未改",font=font(F_REG,23),fill=fade(MUTED,a*0.85),anchor="ma")
        chrome(img,1,t,CYAN,alpha=a,bottom_bar=True)
        return img
    # ---------- Q3 question + answer 18.25-40.85 ----------
    if t<40.85:
        chrome(img,1,t,CYAN)
        # identity plates first
        if t<22.3:
            draw_glitch_plates(d,t)
            # fade-out strip
            fo=1-smooth(ramp(t,21.6,22.3))
            # no need extra
            return img
        # question stage
        tq=smooth(ramp(t,22.25,22.8))*(1-smooth(ramp(t,30.35,30.8)))
        if tq>0.01:
            text(d,(150,150),"下一秒，我们问它：",font=font(F_BOLD,37),fill=fade(CYAN,tq))
            pill(d,150,226,"Q3 / 给 32GB 显卡玩家的忠告",AMBER,bg=fade((35,26,12),tq),size=25,pad=20,h=52,outline=fade(AMBER,tq))
            lines=[[("想用一张 ",WHITE),("32G 显卡",CYAN),("，在本地跑 ",WHITE),("30B 模型",WHITE),("、",WHITE)],
                   [("把上下文开到 ",WHITE),("100 万",AMBER),("，",WHITE)],
                   [("最容易忽略的",WHITE),("代价",AMBER),("是什么？",WHITE)]]
            rich_lines(d,lines,150,342,F_BOLD,72,line_h=104,reveal=None,base_color=WHITE,fade_t=tq)
            # accent rule
            d.rectangle([116,344,124,575],fill=fade(AMBER,tq))
            text(d,(150,706),"真实 API 提问 · 原话见 live_probe_2026-12-20.json",font=font(F_REG,23),fill=fade(MUTED,tq))
            # giant question mark decor
            text(d,(1688,412),"?",font=font(F_BOLD,380),fill=fade((28,39,55),tq),anchor="mm")
        # answer stage
        ta=smooth(ramp(t,30.5,30.95))
        if ta>0.01:
            # dim previous question as kicker
            if tq>0.01:
                pass
            text(d,(150,142),"它突然很笃定：",font=font(F_BOLD,37),fill=fade(AMBER,ta))
            pill(d,150,212,"Q3 / 它的回答 · 原话未改",AMBER,bg=fade((35,26,12),ta),size=23,pad=18,h=46,outline=fade(AMBER,ta))
            lines=[[("别只算权重，",WHITE)],
                   [("1M 上下文的 ",WHITE),("KV 缓存",AMBER),("才是大头。",WHITE)],
                   [("32GB 显存装不下，只能靠内存换显存，",WHITE)],
                   [("速度会暴跌。",RED)]]
            total=sum(len(x[0]) for ln in lines for x in ln)
            rv=ramp(t,30.95,39.6)*total
            rich_lines(d,lines,178,322,F_BOLD,62,line_h=94,reveal=rv,base_color=WHITE,fade_t=ta)
            # quote marks
            text(d,(96,252),"“",font=font(F_BOLD,260),fill=fade((38,52,74),ta))
            # annotation when complete
            if t>39.4:
                an=smooth(ramp(t,39.4,39.9))
                d.line([(178,686),(985,686)],fill=fade(AMBER,an*ta),width=3)
                text(d,(178,708),"这句话，马上就会被这张卡现场打脸。",font=font(F_BOLD,31),fill=fade(AMBER,an*ta))
            text(d,(150,1000),"真实 API 输出 · temperature 0.4 · reasoning low · 文字未改",font=font(F_REG,22),fill=fade(MUTED,ta*0.8))
            # subtle warning scanlines
            for k in range(4):
                yy=320+k*94
                d.line([(150,yy+82),(1770,yy+82)],fill=fade((25,34,49),ta),width=1)
        return img
    # ---------- final contradiction 40.85-52.25 ----------
    chrome(img,1,t,CYAN)
    # background lingering warning strip
    if t<43.3:
        a=smooth(ramp(t,40.85,41.25))*(1-smooth(ramp(t,42.9,43.3)))
        text(d,(960,390),"这话听着很懂行。",font=font(F_BOLD,86),fill=fade(WHITE,a),anchor="ma")
        text(d,(960,520),"“32GB 显存装不下，速度会暴跌。”",font=font(F_REG,38),fill=fade(AMBER,a*0.9),anchor="ma")
        lw=int(280*easeout(ramp(t,41.2,42.2)))
        d.line([(960-lw,620),(960+lw,620)],fill=fade((76,95,122),a),width=2)
        return img
    if t<44.95:
        a=smooth(ramp(t,43.25,43.55))*(1-smooth(ramp(t,44.75,44.95)))
        text(d,(960,430),"只有一个问题——",font=font(F_BOLD,96),fill=fade(WHITE,a),anchor="ma")
        return img
    # contradiction status panel
    a=smooth(ramp(t,44.9,45.45))*(1-smooth(ramp(t,51.5,52.15)))
    text(d,(960,130),"可就在它说这句话的时候——",font=font(F_BOLD,31),fill=fade(MUTED,a),anchor="ma")
    # struck guess
    strike_w=int(540*easeout(ramp(t,45.0,45.7)))
    text(d,(148,192),"“32GB 显存装不下”？",font=font(F_BOLD,62),fill=fade((150,118,110),a))
    d.line([(148,232),(148+strike_w,232)],fill=fade(RED,a*0.9),width=6)
    # big claim
    biga=smooth(ramp(t,45.15,45.75))*a
    text(d,(148,270),"它已经住进去了。",font=font(F_BOLD,112),fill=fade(WHITE,biga))
    # status panel
    pa=smooth(ramp(t,45.35,46.0))*a
    x0,y0,x1,y1=148,440,1772,910
    d.rounded_rectangle([x0,y0,x1,y1],radius=26,fill=fade((9,16,27),pa),outline=fade((35,91,72),pa),width=2)
    # green live dot
    pulse=0.55+0.45*math.sin(t*4)
    d.ellipse([x0+36,y0+34,x0+56,y0+54],fill=fade(mix((12,40,28),EMERALD,pulse),pa))
    text(d,(x0+72,y0+27),"此刻本机  /  llama-server  ·  health: ok",font=font(F_BOLD,27),fill=fade(EMERALD,pa))
    text(d,(x1-44,y0+30),"实测回读  2026-12-20",font=font(F_REG,22),fill=fade(MUTED,pa),anchor="ra")
    d.line([(x0+36,y0+88),(x1-36,y0+88)],fill=fade((32,57,67),pa),width=1)
    text(d,(x0+40,y0+104),"Muse Glimmer 1.5 30B Uncensored",font=font(F_BOLD,38),fill=fade(WHITE,pa))
    # tags right
    tx=x1-420
    pill(d,tx,y0+102,"Q6_K",CYAN,bg=fade((12,30,46),pa),size=22,pad=15,h=44,outline=fade(CYAN,pa),width=1)
    pill(d,tx+138,y0+102,"q8_0 KV",VIOLET,bg=fade((27,23,48),pa),size=22,pad=15,h=44,outline=fade(VIOLET,pa),width=1)
    pill(d,tx+300,y0+102,"单槽位",EMERALD,bg=fade((11,35,27),pa),size=22,pad=15,h=44,outline=fade(EMERALD,pa),width=1)
    # n_ctx big
    text(d,(x0+40,y0+172),"n_ctx   上下文真的开着",font=font(F_BOLD,26),fill=fade(MUTED,pa))
    text(d,(x0+36,y0+202),"1,048,576",font=font(F_BOLD,116),fill=fade(CYAN,pa))
    # VRAM right
    vx=x0+880
    text(d,(vx,y0+172),"实测显存占用",font=font(F_BOLD,26),fill=fade(MUTED,pa))
    text(d,(vx-2,y0+207),"30,281",font=font(F_BOLD,82),fill=fade(AMBER,pa))
    text(d,(vx+360,y0+244),"/ 32,760 MiB",font=font(F_BOLD,42),fill=fade(WHITE,pa))
    # memory bar
    bw=650; bx=vx; by=y0+314
    d.rounded_rectangle([bx,by,bx+bw,by+22],radius=11,fill=fade((27,38,54),pa))
    prog=easeout(ramp(t,45.8,47.0))*0.9243
    if prog>0:
        d.rounded_rectangle([bx,by,bx+int(bw*prog),by+22],radius=11,fill=fade(AMBER,pa))
    text(d,(bx+bw+18,by-10),"92.4%",font=font(F_BOLD,32),fill=fade(AMBER,pa))
    # footer note inside panel
    d.line([(x0+36,y1-70),(x1-36,y1-70)],fill=fade((32,50,66),pa),width=1)
    text(d,(x0+40,y1-53),"它说的“装不下”，被同一张 32G 卡上的 /props、nvidia-smi 与 server log 同时反驳。",font=font(F_REG,25),fill=fade((175,194,216),pa))
    # fade end
    if t>51.5:
        arr=np.asarray(img,dtype=np.float32)*(1-smooth(ramp(t,51.5,52.2)))
        img=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")
    return img

# ================= SCENE 2 : REEL + RECEIPTS =================
RAW_FRAMES=sorted(FRAMES.glob("f_*.png"))
_RAW_LAST=[-1,None]

def raw_canvas(src_t):
    idx=max(0,min(len(RAW_FRAMES)-1,int(src_t*30)))
    im=Image.open(RAW_FRAMES[idx]).convert("RGB")
    return im.resize((1920,1359),Image.Resampling.BILINEAR)

def pan_offset(src_t):
    keys=[(0.0,0.0),(20.9,0.0),(21.6,45.0),(23.15,45.0),(24.0,200.0),(32.2,200.0)]
    for i in range(len(keys)-1):
        a,va=keys[i]; b,vb=keys[i+1]
        if src_t<=b:
            return lerp(va,vb,clamp((src_t-a)/(b-a)))
    return keys[-1][1]

def scene2(t):
    sc=SC[2]; B=scene_beats(2)
    r=t-31.77  # after reel
    if r<0.72:
        # reel playback
        src=clamp(t-0.45,0,31.32)
        full=raw_canvas(src); yoff=int(round(pan_offset(src)*1.641))
        crop=full.crop((0,yoff,1920,min(yoff+1010,1359)))
        img=Image.new("RGB",(1920,1080),(5,8,14)); img.paste(crop,(0,0))
        d=ImageDraw.Draw(img)
        # bottom strip (70px) stays clean, like a monitor bezel
        d.rectangle([0,1010,1920,1080],fill=(5,8,14))
        d.line([(0,1010),(1920,1010)],fill=(24,38,56),width=1)
        pulse=0.55+0.45*math.sin(t*4.2)
        d.ellipse([56,1035,72,1051],fill=mix((10,35,24),EMERALD,pulse))
        text(d,(86,1028),"实机命令重演",font=font(F_BOLD,25),fill=AMBER)
        text(d,(282,1032),"· 原始素材 demo.mp4（部署后复录，原部署未录屏）",font=font(F_REG,21),fill=MUTED)
        text(d,(W-56,1030),"02 / 08   硬塞进场",font=font(F_BOLD,24),fill=CYAN,anchor="ra")
        text(d,(W-330,1031),f"REPLAY {fmt_clock(src)} / 00:31",font=font(F_MONO,21),fill=(93,113,138),anchor="ra")
        # ---- deployment receipts overlay, early blank region only ----
        pa=smooth(ramp(t,0.85,1.45))*(1-smooth(ramp(t,12.55,13.3)))
        if pa>0.01:
            x0,y0,x1,y1=84,656,1836,984
            basefill=mix((23,25,30),(9,15,26),pa)
            d.rounded_rectangle([x0,y0,x1,y1],radius=20,fill=basefill,outline=mix((35,37,42),(42,66,94),pa),width=2)
            text(d,(x0+36,y0+20),"部署回执 / DEPLOY RECEIPTS",font=font(F_BOLD,26),fill=fade(CYAN,pa))
            text(d,(x1-34,y0+24),"不念，只展示  ·  真实日志归档",font=font(F_REG,21),fill=fade(MUTED,pa),anchor="ra")
            # row 1
            r1=smooth(ramp(t,1.1,1.7))*pa
            if r1>0.01:
                text(d,(x0+38,y0+70),"Q6_K 主模型下载",font=font(F_BOLD,27),fill=fade(WHITE,r1))
                text(d,(x0+38,y0+104),"hf-mirror · 16 连接分片",font=font(F_REG,19),fill=fade(MUTED,r1))
                bx0,bx1=440,960; by0=y0+86
                d.rounded_rectangle([bx0,by0,bx1,by0+14],radius=7,fill=fade((26,37,53),r1))
                prog=easeout(ramp(t,1.5,3.0))
                if prog>0: d.rounded_rectangle([bx0,by0,bx0+int((bx1-bx0)*prog),by0+14],radius=7,fill=fade(CYAN,r1))
                text(d,(x1-430,y0+72),"22.87 GB",font=font(F_BOLD,28),fill=fade(WHITE,r1))
                text(d,(x1-218,y0+56),"52:00",font=font(F_BOLD,50),fill=fade(CYAN,r1))
                text(d,(x1-64,y0+78),"3,120 s",font=font(F_MONO,19),fill=fade(MUTED,r1),anchor="ra")
            # row 2
            r2=smooth(ramp(t,2.6,3.2))*pa
            if r2>0.01:
                text(d,(x0+38,y0+138),"mmproj-BF16 视觉投影",font=font(F_BOLD,27),fill=fade(WHITE,r2))
                text(d,(x0+38,y0+172),"随后下载 · 字节数匹配",font=font(F_REG,19),fill=fade(MUTED,r2))
                bx0,bx1=440,960; by0=y0+154
                d.rounded_rectangle([bx0,by0,bx1,by0+14],radius=7,fill=fade((26,37,53),r2))
                prog=easeout(ramp(t,3.0,4.3))
                if prog>0: d.rounded_rectangle([bx0,by0,bx0+int((bx1-bx0)*prog),by0+14],radius=7,fill=fade(AMBER,r2))
                text(d,(x1-430,y0+140),"3.85 GB",font=font(F_BOLD,28),fill=fade(WHITE,r2))
                text(d,(x1-218,y0+124),"08:44",font=font(F_BOLD,50),fill=fade(AMBER,r2))
                text(d,(x1-64,y0+146),"524 s",font=font(F_MONO,19),fill=fade(MUTED,r2),anchor="ra")
            # row 3
            r3=smooth(ramp(t,4.5,5.1))*pa
            if r3>0.01:
                text(d,(x0+38,y0+206),"llama.cpp 源码编译",font=font(F_BOLD,27),fill=fade(WHITE,r3))
                bx0=444
                for j,(txt,col) in enumerate([("CUDA  sm_89",CYAN),("BUILD_OK",EMERALD),("llama-server",AMBER)]):
                    px=bx0+j*210
                    pill(d,px,y0+208,txt,col,bg=fade((13,24,39),r3),size=21,pad=13,h=38,outline=fade(col,r3),width=1)
                text(d,(x1-64,y0+214),"af0cdb0",font=font(F_MONO,25),fill=fade(WHITE,r3),anchor="ra")
            # footer
            r4=smooth(ramp(t,5.7,6.3))*pa
            if r4>0.01:
                d.line([(x0+36,y0+276),(x1-36,y0+276)],fill=fade((33,52,72),r4),width=1)
                text(d,(x0+38,y0+294),"自写分片下载器  ·  平均 ≈7.4 MB/s  ·  最终大小 match=True  ·  数据盘 26 GB / 50 GB",font=font(F_REG,22),fill=fade((161,181,207),r4))
        # fade-in from black first 0.35s; fade-out .45s
        a=1.0
        if t<0.35: a=t/0.35
        if t>31.35: a=max(0,1-(t-31.35)/0.4)
        if a<0.999:
            arr=np.asarray(img,dtype=np.float32)*a; img=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")
        return img
    # ----- reveal stage after footage ends -----
    img=make_bg(CYAN,AMBER,0).copy(); d=ImageDraw.Draw(img)
    chrome(img,2,t,CYAN)
    # top kicker
    ka=smooth(ramp(r,0.75,1.45))
    text(d,(960,155),"问题来了",font=font(F_BOLD,40),fill=fade(AMBER,ka),anchor="ma")
    d.line([(660,176),(840,176)],fill=fade(AMBER,ka*0.5),width=2); d.line([(1080,176),(1260,176)],fill=fade(AMBER,ka*0.5),width=2)
    # main question
    a1=smooth(ramp(r,1.15,1.9)); a2=smooth(ramp(r,2.2,3.2))
    text(d,(960,240),"30B 模型  +  100 万上下文，塞进 32G",font=font(F_BOLD,46),fill=fade(WHITE,a1),anchor="ma")
    text(d,(960,340),"凭什么没当场炸掉？",font=font(F_BOLD,118),fill=fade(AMBER,a2),anchor="ma")
    # decorative giant faint ?
    text(d,(1700,520),"?",font=font(F_BOLD,300),fill=fade((25,35,52),a2),anchor="mm")
    # stat chips slide up
    sa=smooth(ramp(r,4.5,5.4))
    y=620+int(30*(1-sa))
    for x,w,tag,val,sub,col in [(240,660,"n_ctx  单槽位","1,048,576","上下文长度",CYAN),(1020,660,"VRAM 实测","30,281 / 32,760 MiB","占用 ≈ 92.4%",AMBER)]:
        d.rounded_rectangle([x,y,x+w,y+190],radius=22,fill=fade((11,20,33),sa),outline=fade(col,sa),width=2)
        text(d,(x+34,y+22),tag,font=font(F_BOLD,25),fill=fade(col,sa))
        text(d,(x+32,y+72),val,font=font(F_BOLD,58),fill=fade(WHITE,sa))
        text(d,(x+36,y+146),sub,font=font(F_REG,23),fill=fade(MUTED,sa))
    # small footer line
    fa=smooth(ramp(r,5.5,6.2))
    text(d,(960,866),"不是内存换显存。是它自己，已经装在这张卡里跑了。",font=font(F_BOLD,34),fill=fade((202,216,234),fa),anchor="ma")
    # fade out to next scene
    if r>9.0:
        arr=np.asarray(img,dtype=np.float32)*(1-smooth(ramp(r,9.0,9.52))); img=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")
    return img

# ================= SCENE 3 : ATTENTION LEDGER =================
GLOBAL_POS=[3,7,11,15,19,23,27,31,35,39,43,47,51]  # 13 highlighted slots in the 52-cell schematic; not real layer order

def mini_grid(d, x0, y0, cw, ch, gx, gy, state_fn, accent=AMBER):
    for i in range(52):
        r,c=divmod(i,13); x=x0+c*(cw+gx); y=y0+r*(ch+gy)
        state_fn(d,i,r,c,x,y)

def scene3(t):
    img=make_bg(AMBER,CYAN,0).copy(); d=ImageDraw.Draw(img); B=scene_beats(3)
    chrome(img,3,t,AMBER)
    b11=B["b11"][0]; b12=B["b12"][0]; b13=B["b13"][0]; b14=B["b14"][0]; b15=B["b15"][0]
    # ---------- intro 0-3.35 ----------
    if t<3.38:
        a=smooth(ramp(t,0.25,0.8))*(1-smooth(ramp(t,3.0,3.38)))
        text(d,(960,340),"秘密藏在",font=font(F_BOLD,54),fill=fade(MUTED,a),anchor="ma")
        text(d,(960,448),"它看文字的方式里",font=font(F_BOLD,104),fill=fade(WHITE,a),anchor="ma")
        # decorative brackets / lens
        r=210+8*math.sin(t*3)
        d.arc([960-r,520-r,960+r,520+r],200,340,fill=fade(AMBER,a*0.45),width=3)
        d.arc([960-r,520-r,960+r,520+r],20,160,fill=fade(CYAN,a*0.35),width=3)
        return img
    # ---------- PHASE 1 : all 52 copies -> crash 3.38-10.62 ----------
    if t<10.62:
        a=1.0
        text(d,(116,120),"假如 52 层，每一层都舍不得忘",font=font(F_BOLD,46),fill=fade(WHITE,1))
        pill(d,116,190,"假设示意 / 不是本次实测结构",RED,bg=(32,17,22),size=21,pad=15,h=40,outline=RED,width=1)
        # cells light up rapidly one by one in burning red
        x0,y0,cw,ch,gx,gy=116,276,62,62,12,14
        lit_n=clamp((t-b12-0.3)/4.4)*52
        def cell(d,i,r,c,x,y):
            lit = i < lit_n
            if lit:
                heat=clamp((lit_n-i)/10)
                col=mix(AMBER,RED,heat)
                d.rounded_rectangle([x,y,x+cw,y+ch],radius=10,fill=mix((30,20,14),col,0.68),outline=fade(col,1),width=2)
                text(d,(x+cw/2,y+ch/2),"∞",font=font(F_BOLD,33),fill=fade(WHITE,0.95),anchor="mm")
            else:
                d.rounded_rectangle([x,y,x+cw,y+ch],radius=10,fill=(14,21,34),outline=(39,55,79),width=2)
        mini_grid(d,x0,y0,cw,ch,gx,gy,cell)
        # right-side memory tank (hypothetical)
        tx0,tx1,ty0,ty1=1210,1710,285,744
        text(d,(1210,236),"如果每层都存完整历史",font=font(F_BOLD,27),fill=WHITE)
        d.rounded_rectangle([tx0,ty0,tx1,ty1],radius=24,fill=(11,17,28),outline=(54,67,88),width=2)
        frac=easein(ramp(t,b12+1.6,9.6))
        over=smooth(ramp(t,8.4,9.3))
        # fill from bottom; overflow rises above
        maxfill=int((ty1-ty0-16)*0.98)
        hh=int(maxfill*min(1.1,frac*1.12))
        topfill=ty1-10-hh
        col=mix(AMBER,RED,ramp(frac,0.45,0.95))
        if topfill<ty0+8:
            topfill=ty0+8; hh=(ty1-10)-topfill
        d.rounded_rectangle([tx0+12,topfill,tx1-12,ty1-10],radius=16,fill=mix((18,26,39),col,0.78))
        # overflow waves at top
        if over>0.01:
            for k in range(5):
                rr=18+k*11+8*math.sin(t*7+k)
                d.ellipse([ (tx0+tx1)//2-rr, topfill+10-rr*0.3, (tx0+tx1)//2+rr, topfill+10+rr*0.3],outline=fade(RED,0.55*over),width=3)
        text(d,(1460,318),"显存",font=font(F_BOLD,28),fill=MUTED,anchor="ma")
        if frac>0.1:
            text(d,(1460,510),"装不下",font=font(F_BOLD,94),fill=fade(WHITE,clamp(frac*1.5)),anchor="mm")
            text(d,(1460,616),"OVERFLOW",font=font(F_MONO,28),fill=fade((255,214,214),clamp(frac*1.5)),anchor="ma")
        # caption under grid
        ysub=738
        text(d,(116,ysub),"每个字都留底 = 52 份全量 KV。",font=font(F_BOLD,33),fill=(221,228,240))
        text(d,(116,ysub+48),"字数一到百万，显存当场撑破。",font=font(F_BOLD,33),fill=(255,152,155))
        # big label right bottom
        text(d,(116,882),"× 52",font=font(F_BOLD,86),fill=fade(RED,0.9))
        text(d,(330,904),"份完整历史账   →    × 100 万 token",font=font(F_BOLD,38),fill=(232,191,191))
        return img
    # ---------- PHASE 2 : 13 global + 39 sliding window 10.62-20.35 ----------
    if t<20.35:
        a=smooth(ramp(t,10.55,10.85))
        text(d,(116,120),"可真正肯背完整本历史账的，只有 13 层",font=font(F_BOLD,46),fill=fade(WHITE,a))
        # grid
        x0,y0,cw,ch,gx,gy=116,252,62,62,12,14
        reveal=clamp((t-b13)/2.1)
        def cell(d,i,r,c,x,y):
            g = i in GLOBAL_POS
            if g:
                done = GLOBAL_POS.index(i) < int(reveal*13+0.999)
                col=AMBER if done else (72,58,33)
                d.rounded_rectangle([x,y,x+cw,y+ch],radius=10,fill=(52,35,12) if done else (24,21,18),outline=col,width=2)
                text(d,(x+cw/2,y+ch/2),"G",font=font(F_BOLD,30),fill=col if done else (111,90,50),anchor="mm")
            else:
                d.rounded_rectangle([x,y,x+cw,y+ch],radius=10,fill=(11,29,45),outline=(37,102,148),width=2)
                text(d,(x+cw/2,y+ch/2),"S",font=font(F_BOLD,28),fill=(92,182,231),anchor="mm")
        mini_grid(d,x0,y0,cw,ch,gx,gy,cell)
        # tags beside/below
        yb=560
        d.rounded_rectangle([116,yb,600,yb+64],radius=14,fill=(36,27,13),outline=AMBER,width=2)
        text(d,(136,yb+12),"G  全局注意力  13 层",font=font(F_BOLD,30),fill=AMBER)
        d.rounded_rectangle([630,yb,1120,yb+64],radius=14,fill=(11,29,45),outline=(41,125,172),width=2)
        text(d,(650,yb+12),"S  滑动窗口  39 层 · 2048 token",font=font(F_BOLD,28),fill=(104,201,248))
        # two horizontal tracks below
        # global track with full history
        yy=706
        text(d,(116,yy),"全局 13 层",font=font(F_BOLD,26),fill=AMBER)
        text(d,(286,yy+3),"从第一页读到最后一页",font=font(F_REG,23),fill=MUTED)
        bx0,bx1=116,1120
        d.rounded_rectangle([bx0,yy+48,bx1,yy+72],radius=12,fill=(16,24,38),outline=(42,58,81),width=1)
        # moving small history blocks
        for j in range(20):
            xx=bx0+12+((j*92+t*70)%(bx1-bx0-24))
            d.rounded_rectangle([xx,yy+53,min(xx+38,bx1-10),yy+67],radius=4,fill=AMBER)
        # local sliding window
        yy2=850
        text(d,(116,yy2),"局部 39 层",font=font(F_BOLD,26),fill=(104,201,248))
        text(d,(286,yy2+3),"只保留最近一小段；旧的自然滑出",font=font(F_REG,23),fill=MUTED)
        d.rounded_rectangle([bx0,yy2+48,bx1,yy2+72],radius=12,fill=(13,22,35),outline=(38,55,78),width=1)
        # stream dots all along track
        for j in range(30):
            xx=bx0+10+j*34
            d.ellipse([xx,yy2+57,xx+7,yy2+64],fill=(42,66,92))
        # sliding window box
        pos=(0.55+0.39*math.sin(t*0.9))
        wx=bx0+pos*(bx1-bx0-220)
        d.rounded_rectangle([wx,yy2+38,wx+220,yy2+82],radius=11,fill=(14,47,72),outline=(74,190,245),width=2)
        text(d,(wx+110,yy2+48),"2048 tokens",font=font(F_BOLD,22),fill=(168,224,252),anchor="ma")
        # right info
        px=1200; py=232
        text(d,(px,py),"真正省下的，不是权重，是「谁需要记全历史」",font=font(F_BOLD,28),fill=(223,230,242))
        # big 13 vs39
        text(d,(px,py+82),"13",font=font(F_BOLD,132),fill=AMBER)
        text(d,(px+185,py+94),"层",font=font(F_BOLD,46),fill=AMBER)
        text(d,(px+290,py+98),"看全局",font=font(F_BOLD,42),fill=WHITE)
        text(d,(px,py+246),"39",font=font(F_BOLD,132),fill=(104,201,248))
        text(d,(px+185,py+258),"层",font=font(F_BOLD,46),fill=(104,201,248))
        text(d,(px+290,py+262),"只看最近窗口",font=font(F_BOLD,42),fill=WHITE)
        # chips
        pill(d,px,py+432,"KV Heads = 2",VIOLET,bg=(25,22,46),size=25,pad=18,h=48,outline=VIOLET,width=1)
        pill(d,px,py+496,"SWA window = 2048",CYAN,bg=(12,31,47),size=25,pad=18,h=48,outline=CYAN,width=1)
        text(d,(px,py+576),"不是 52 层都背 100 万份 KV。",font=font(F_BOLD,32),fill=WHITE)
        text(d,(116,982),"结构口径来自部署记录：52 层 = 13 全局 + 39 滑动窗口(2048)，KV 头 2 个。（G/S 色块为数量示意，非真实层序）",font=font(F_REG,20),fill=MUTED)
        return img
    # ---------- PHASE 3 : compression -> budget fit 20.35-32.15 ----------
    if t<32.15:
        a=smooth(ramp(t,20.35,20.8))
        chrome(img,3,t,AMBER)
        text(d,(116,116),"再把缓存压成 8 位，这块账单直接对半切",font=font(F_BOLD,44),fill=fade(WHITE,a))
        pill(d,116,188,"KV 缓存口径：部署记录/素材估算",AMBER,bg=(35,26,12),size=21,pad=15,h=40,outline=AMBER,width=1)
        # KV comparison top area
        bx=470; maxw=920; y1=300; y2=402
        text(d,(116,y1-4),"全量 FP16 KV",font=font(F_BOLD,29),fill=MUTED)
        d.rounded_rectangle([bx,y1,bx+maxw,y1+52],radius=12,fill=(70,86,108))
        text(d,(bx+maxw+30,y1-4),"≈13.3 GB",font=font(F_BOLD,46),fill=(213,222,235))
        text(d,(116,y2-4),"q8_0 缓存",font=font(F_BOLD,29),fill=CYAN)
        d.rounded_rectangle([bx,y2,bx+maxw,y2+52],radius=12,fill=(28,45,63))
        p=1-0.5*easeout(ramp(t,b14+2.2,b14+5.2))
        qw=int(maxw*p)
        if t>b14+2.2:
            d.rounded_rectangle([bx,y2,bx+qw,y2+52],radius=12,fill=CYAN)
        text(d,(bx+qw+28,y2-4),"≈6.7 GB",font=font(F_BOLD,46),fill=CYAN)
        # small "8-bit" tag near bar
        if t>b14+2.4:
            text(d,(bx+qw-150,y2+10),"8-bit",font=font(F_MONO,27),fill=(7,25,38))
        # budget container appears second half
        s2a=smooth(ramp(t,b14+5.0,b14+5.7))
        if s2a>0.01:
            # fade top comparison upward/smaller by darkening? Draw a divider and budget below at y530..940
            d.line([(116,492),(1800,492)],fill=fade((42,58,82),s2a),width=1)
            text(d,(116,520),"权重 + 缓存 + 运行时缓冲 = 刚好卡进 32.0 GiB",font=font(F_BOLD,37),fill=fade(WHITE,s2a))
            # capacity bar
            bx0=128; by=642; bw=1580; capx=bx0+bw; gh=70
            d.rounded_rectangle([bx0,by-6,capx,by+gh+6],radius=18,fill=fade((12,20,33),s2a),outline=fade((65,83,110),s2a),width=2)
            scale=bw/32.0
            units=[("weight",21.3,CYAN,"Q6_K 权重 21.3 GiB"),("kv",6.5,VIOLET,"KV ≈6.5 GiB"),("buf",1.8,EMERALD,"")]
            seg_starts=[(b14+5.9,2.0),(b14+7.7,1.7),(b14+9.2,1.0)]
            xcur=bx0+8
            for idx,(name,val,col,lab) in enumerate(units):
                st,dur=seg_starts[idx]; pr=easeout(ramp(t,st,st+dur))
                wfull=val*scale; ww=int(wfull*pr)
                if ww>1:
                    d.rounded_rectangle([xcur,by+4,xcur+ww,by+gh-4],radius=12,fill=fade(col,s2a))
                    if idx==0 and ww>300:
                        text(d,(xcur+22,by+19),lab,font=font(F_BOLD,28),fill=fade((5,18,29),s2a))
                    elif idx==1 and ww>120:
                        text(d,(xcur+16,by+21),"KV ≈6.5 GiB",font=font(F_BOLD,25),fill=fade((17,11,36),s2a))
                xcur+=wfull
            # red capacity line and label
            d.line([(capx,by-34),(capx,by+gh+28)],fill=fade(RED,s2a),width=4)
            text(d,(capx-6,by-74),"32.0 GiB 整卡上限（32,760 MiB）",font=font(F_BOLD,27),fill=fade(RED,s2a),anchor="ra")
            # buffer label outside above after segment
            if t>b14+8.2:
                xx=bx0+8+(21.3+6.5)*scale
                text(d,(int(xx)+16,by-36),"缓冲≈1.8 GiB",font=font(F_BOLD,22),fill=fade(EMERALD,s2a))
            # totals row
            if t>b14+9.4:
                ta=smooth(ramp(t,b14+9.4,b14+10.2))
                pill(d,128,786,"合计 ≈ 29.6 GiB ≤ 32.0 GiB",EMERALD,bg=(10,34,26),size=29,pad=20,h=56,outline=EMERALD,width=2)
                pill(d,678,786,"实测占用 30,281 MiB ≈ 29.57 GiB",AMBER,bg=(35,26,12),size=29,pad=20,h=56,outline=AMBER,width=2)
                pill(d,1234,786,"余量 ≈ 2.4 GiB",CYAN,bg=(12,30,46),size=29,pad=20,h=56,outline=CYAN,width=2)
                text(d,(128,876),"每个字节都在算账：21.3 GiB 权重 + ≈6.5 GiB KV + ≈1.8 GiB 缓冲。",font=font(F_REG,26),fill=(208,219,234))
                text(d,(128,918),"口径说明：13.3 GB / 6.7 GB 为素材十进制约数；预算里的 ≈6.5 GiB 为实测总占用差额估算，两者非同一精度测量。",font=font(F_REG,19),fill=MUTED)
        return img
    # ---------- PHASE 4 : Q8 overshoot -> Q6 ticket 32.15-45.108 ----------
    if t<40.15:
        a=smooth(ramp(t,32.15,32.55))
        text(d,(116,116),"可要是贪心换 Q8 权重？",font=font(F_BOLD,54),fill=fade(WHITE,a))
        text(d,(116,195),"光权重加缓存，就把整张卡顶穿了。",font=font(F_BOLD,36),fill=fade((255,184,184),a))
        # budget bar
        bx0=160; by=380; bw=1280; capx=bx0+32.0*40; gh=84
        scale=40.0
        d.rounded_rectangle([bx0,by-6,bx0+bw,by+gh+6],radius=18,fill=(12,20,33),outline=(65,83,110),width=2)
        # weight segment
        p1=easeout(ramp(t,b15+1.0,b15+3.0)); p2=easeout(ramp(t,b15+3.2,b15+4.8))
        ww1=int(27.6*scale*p1); ww2=int(6.5*scale*p2)
        if ww1>1:
            d.rounded_rectangle([bx0+6,by+4,bx0+6+ww1,by+gh-4],radius=14,fill=(251,146,60))
            if ww1>360: text(d,(bx0+28,by+22),"Q8_0 权重 27.6 GiB",font=font(F_BOLD,34),fill=(35,18,6))
        kvx=bx0+6+ww1
        if ww2>1:
            d.rounded_rectangle([kvx+2,by+4,kvx+2+ww2,by+gh-4],radius=14,fill=RED)
            if ww2>110: text(d,(kvx+16,by+25),"KV 6.5",font=font(F_BOLD,27),fill=(39,10,12))
        # red capacity line
        d.line([(capx,by-52),(capx,by+gh+48)],fill=RED,width=5)
        text(d,(capx,by-103),"32.0 GiB 整卡上限",font=font(F_BOLD,29),fill=RED,anchor="ma")
        if p2>0.45:
            oa=smooth(ramp(t,b15+4.0,b15+4.7))
            # hatched overflow note
            text(d,(capx+12,by-52),"超出 ≈2.1 GiB",font=font(F_BOLD,29),fill=fade(RED,oa))
            text(d,(capx+12,by+112),"34.1 GiB",font=font(F_BOLD,77),fill=fade(RED,oa))
            text(d,(capx+14,by+198),"权重+KV · 还没算视觉模块",font=font(F_BOLD,26),fill=fade((255,192,192),oa))
        # bottom facts
        fa=smooth(ramp(t,b15+2.0,b15+2.7))
        text(d,(120,636),"Q8_0 权重",font=font(F_BOLD,32),fill=(251,146,60))
        text(d,(360,628),"27.6 GiB",font=font(F_BOLD,46),fill=(255,183,116))
        text(d,(680,636),"+  KV 6.5 GiB",font=font(F_BOLD,32),fill=RED)
        text(d,(1010,628),"≈ 34.1 GiB",font=font(F_BOLD,56),fill=RED)
        text(d,(120,722),"比整卡还多 2.1 GiB；mmproj 视觉投影 3.85 GB 还没计入。",font=font(F_BOLD,34),fill=(247,197,197))
        text(d,(120,802),"这不是“少一点余量”，是根本装不进去。",font=font(F_BOLD,50),fill=fade(WHITE,fa))
        text(d,(120,922),"对照口径：Q6_K / Q8_0 top-1 一致率 96.85% / 96.90% 来自部署记录，非本期独立评测；只按 32GB 卡的容量账做选择。",font=font(F_REG,21),fill=MUTED)
        return img
    # resolution screen
    a=smooth(ramp(t,40.15,40.55))
    chrome(img,3,t,AMBER)
    text(d,(116,120),"所以 Q6_K 不是将就——",font=font(F_BOLD,54),fill=fade(WHITE,a))
    text(d,(116,220),"是这张卡算得平的那张门票。",font=font(F_BOLD,82),fill=fade(AMBER,a))
    # winner comparison bars
    y=398; bx=160; maxw=1280; scale=maxw/32.0
    # Q6 row
    d.rounded_rectangle([bx,y,bx+int(29.6*scale),y+66],radius=14,fill=CYAN)
    d.line([(bx+maxw,y-22),(bx+maxw,y+88)],fill=RED,width=4)
    text(d,(bx+24,y+16),"Q6_K 方案  ≈29.6 GiB",font=font(F_BOLD,32),fill=(5,19,31))
    text(d,(bx+maxw+34,y+12),"≤ 32.0 GiB",font=font(F_BOLD,37),fill=EMERALD)
    icon_check(d,bx+maxw+292,y+40,22,EMERALD)
    # Q8 row
    y2=520
    d.rounded_rectangle([bx,y2,min(bx+int(34.1*scale),1850),y2+56],radius=14,fill=(190,72,66))
    d.line([(bx+maxw,y2-20),(bx+maxw,y2+80)],fill=RED,width=4)
    text(d,(bx+24,y2+12),"Q8_0 方案  ≈34.1 GiB（未计视觉）",font=font(F_BOLD,29),fill=(255,233,230))
    # takeaway chips
    pill(d,120,672,"21.3 GiB 权重 + ≈6.5 GiB KV + ≈1.8 GiB 缓冲",CYAN,bg=(12,28,44),size=28,pad=18,h=52,outline=CYAN,width=1)
    text(d,(120,770),"性能账先看卡能不能装下，再谈其他。",font=font(F_BOLD,46),fill=WHITE)
    text(d,(120,852),"一致率  Q6_K 96.85%  vs  Q8_0 96.90%  ·  来源：部署记录参考口径，非本期独立评测",font=font(F_BOLD,24),fill=(255,213,137))
    text(d,(120,900),"注：KV 13.3→6.7GB 为素材口径约数；预算按约 6.5GiB 估算，与实测总占用 30,281MiB 的差值为约 1.8GiB。",font=font(F_REG,20),fill=MUTED)
    # fade ending
    if t>44.55:
        arr=np.asarray(img,dtype=np.float32)*(1-smooth(ramp(t,44.55,45.1))); img=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")
    return img

# ================= SCENE 4 : THE NEEDLE =================
_FILLER=("码头晨雾漫过石阶，汽笛在潮气里忽远忽近。远处一半灯火落在水里，被夜风揉成碎金；近处只剩潮声，一遍遍拍着木桩，像有人在很深的地方翻书。"*24)
_FILLER_LINES=[_FILLER[i*50:(i+1)*50] for i in range(32)]
_SEA_CACHE=[None]
def get_sea():
    if _SEA_CACHE[0] is not None: return _SEA_CACHE[0]
    im=Image.new("RGBA",(2300,1300),(0,0,0,0)); dd=ImageDraw.Draw(im)
    rnd=random.Random(20261220)
    chars="潮汐深夜灯塔长文记忆浮标信号雾港回声蒸汽石阶纸页检索上下文窗口缓存权重读取静默等待灯塔影子一页翻过时间海"
    cols=48; rows=25
    for r in range(rows):
        for c in range(cols):
            x=20+c*46+(r%2)*18; y=20+r*50
            ch=chars[(r*13+c*7+rnd.randrange(3))%len(chars)]
            al=rnd.randrange(22,80)
            col=(28,78,112,al) if rnd.random()<0.75 else (94,73,35,al)
            dd.text((x,y),ch,font=font(F_REG,25),fill=col)
    _SEA_CACHE[0]=im; return im

def scene4(t):
    img=make_bg(CYAN,AMBER,1).copy(); d=ImageDraw.Draw(img); B=scene_beats(4); chrome(img,4,t,CYAN)
    b16=B["b16"][0]; b17=B["b17"][0]; b18=B["b18"][0]; b19=B["b19"][0]; b20=B["b20"][0]; b21=B["b21"][0]
    # ---------- A : health ok != usable 0-8.55 ----------
    if t<8.55:
        a=smooth(ramp(t,0.35,0.85))*(1-smooth(ramp(t,8.2,8.55)))
        text(d,(116,124),"先别急着高兴",font=font(F_BOLD,34),fill=fade(CYAN,a))
        # status box
        sx0,sy0,sx1,sy1=116,204,1804,430
        d.rounded_rectangle([sx0,sy0,sx1,sy1],radius=24,fill=fade((9,20,28),a),outline=fade((36,108,81),a),width=2)
        icon_check(d,204,316,40,EMERALD)
        text(d,(280,272),'{"status":"ok"}',font=font(F_MONO,82),fill=fade((99,233,171),a))
        text(d,(1780,280),"llama-server /health",font=font(F_MONO,25),fill=fade(MUTED,a),anchor="ra")
        text(d,(1780,330),"服务活着，接口返回正常。",font=font(F_REG,25),fill=fade((171,211,192),a),anchor="ra")
        # reveal contrast
        aa=smooth(ramp(t,2.2,2.9))*a
        text(d,(116,504),"可是——",font=font(F_BOLD,40),fill=fade(AMBER,aa))
        ab=smooth(ramp(t,2.9,3.6))*a
        text(d,(116,566),"亮绿灯，不代表真能干活。",font=font(F_BOLD,80),fill=fade(WHITE,ab))
        ac=smooth(ramp(t,4.5,5.2))*a
        if ac>0.02:
            # status ok small glyph vs warning
            text(d,(116,706),"接口健康，只说明它启动成功。",font=font(F_REG,38),fill=fade(MUTED,ac))
            text(d,(116,768),"真把长文灌进去，吐出来的也可能是胡话。",font=font(F_BOLD,46),fill=fade((255,183,183),ac))
            icon_warn(d,1640,704,44,AMBER)
        ad=smooth(ramp(t,6.9,7.4))*a
        if ad>0.01:
            d.line([(116,864),(1804,864)],fill=fade((42,58,81),ad),width=1)
            text(d,(116,890),"所以，别问它“健康吗”。",font=font(F_BOLD,37),fill=fade((211,221,236),ad))
            text(d,(820,884),"要问：它到底能不能把东西找回来？",font=font(F_BOLD,42),fill=fade(CYAN,ad))
        return img
    # ---------- B : drop the needle 8.55-13.05 ----------
    if t<13.05:
        a=smooth(ramp(t,8.55,8.95))*(1-smooth(ramp(t,12.72,13.05)))
        sea=get_sea()
        ox=int((t*36)%180); oy=int((t*15)%100)
        img.paste(sea,(-ox,-oy),sea)
        # dark vignette over texture is already dark; add center spotlight
        # falling needle
        prog=easeout(ramp(t,9.0,10.4))
        nx=960; ny=int(lerp(40,510,prog))
        if prog<1:
            for k in range(3):
                yy0=max(0,ny-120-k*40); d.line([(nx,yy0),(nx,ny-k*8)],fill=mix((5,10,18),(251,191,36),0.25+0.25*k),width=3)
        # needle body
        if prog>0.1:
            d.line([(nx,ny-110),(nx,ny+42)],fill=fade(AMBER,a),width=7)
            d.polygon([(nx,ny+78),(nx-15,ny+30),(nx+15,ny+30)],fill=fade(AMBER,a))
            d.ellipse([nx-13,ny-124,nx+13,ny-98],fill=fade(CYAN,a))
        text(d,(960,640),"大海捞针",font=font(F_BOLD,126),fill=fade(WHITE,a),anchor="ma")
        text(d,(960,812),"最笨，也最赖不掉的办法。",font=font(F_BOLD,40),fill=fade((191,212,236),a),anchor="ma")
        # marker tag near needle
        if prog>0.75:
            tag_a=smooth(ramp(t,10.2,10.6))*a
            pill(d,1002,470,"紫色灯塔的校验码",AMBER,bg=(38,28,9),size=26,pad=18,h=48,outline=AMBER)
        return img
    # ---------- C : build long doc, embed at 10% 13.05-26.15 ----------
    if t<26.15:
        a=smooth(ramp(t,13.05,13.35))
        text(d,(116,120),"造一篇极长的填充文",font=font(F_BOLD,48),fill=fade(WHITE,a))
        pill(d,1000,122,"深度 ≈ 10%",AMBER,bg=(35,26,12),size=25,pad=18,h=46,outline=AMBER)
        pill(d,1260,122,"单针 · 只埋一句",CYAN,bg=(12,31,47),size=25,pad=18,h=46,outline=CYAN)
        # doc panel
        px0,py0,px1,py1=170,202,1740,820
        d.rounded_rectangle([px0,py0,px1,py1],radius=22,fill=fade((9,15,25),a),outline=fade((39,56,80),a),width=2)
        # page top-bar
        text(d,(200,216),"LONGFORM_FILLER.txt",font=font(F_MONO,20),fill=fade(DIM,a))
        text(d,(1710,216),"占位 filler 示意 · 非测试原文",font=font(F_REG,19),fill=fade(DIM,a),anchor="ra")
        # scroll progress
        sp=easein(ramp(t,22.0,25.25))
        scroll=int(sp*608)
        f=font(F_REG,25)
        line_h=38; top=250; needle_idx=3
        for i in range(len(_FILLER_LINES)):
            yy=top+i*line_h-scroll
            if yy<top-4 or yy>py1-34: continue
            if i==needle_idx:
                continue
            col=(77,95,118) if i%3 else (68,86,108)
            d.text((208,yy),_FILLER_LINES[i],font=f,fill=fade(col,a))
        # needle line highlighted (stays attached while in view)
        ny=top+needle_idx*line_h-scroll
        if ny>top-4 and ny<py1-30:
            ha=smooth(ramp(t,16.6,17.2))*a
            d.rounded_rectangle([194,ny-6,1682,ny+40],radius=9,fill=fade((37,29,11),ha),outline=fade(AMBER,ha),width=2)
            # left marker
            d.rectangle([194,ny-6,202,ny+40],fill=fade(AMBER,ha))
            part="紫色灯塔的校验码是 GLIMMER-7741-DELTA。"
            rv=ramp(t,17.0,21.0)
            if t>=17.0:
                shown=part[:max(1,int(len(part)*rv))]
                d.text((222,ny),shown,font=font(F_BOLD,29),fill=fade((255,215,131),a))
            else:
                d.text((222,ny),"（这里会藏进一句话……）",font=font(F_REG,25),fill=fade((130,109,66),a))
        # right depth rail
        rx=1708
        d.rounded_rectangle([rx,250,rx+8,772],radius=4,fill=fade((28,42,61),a))
        # position: needle marker initial y=top+0.1*? let's approximate 10% of visible doc track
        mark_y=int(250+((ny-250)/(py1-34-top))*522) if (py1-34-top)>0 else 250
        # clamp using linear depth mapping: needle ~10%, when scrolled use scroll% not exact
        depth_y=int(250+0.1*522) if scroll==0 else int(250+min(0.98,0.1+sp*0.88)*522)
        d.ellipse([rx-7,depth_y-9,rx+15,depth_y+9],fill=fade(AMBER,a))
        text(d,(rx-14,792),"10% → 100%",font=font(F_MONO,17),fill=fade(MUTED,a),anchor="ra")
        # scroll indicator moving
        if sp>0:
            d.line([(rx+4,250),(rx+4,depth_y)],fill=fade(CYAN,a*0.8),width=3)
        # status line above question
        if t>21.0:
            sa=smooth(ramp(t,21.0,21.6))*a
            text(d,(170,856),"灌水到结尾……",font=font(F_BOLD,29),fill=fade((154,211,247),sa))
            # animated small tokens streaming to right
            for j in range(16):
                xx=470+j*70+((t*140)%70)
                d.ellipse([xx,872,xx+8,880],fill=fade(CYAN,sa*0.55))
        # question panel
        qa=smooth(ramp(t,23.6,24.2))*a
        if qa>0.01:
            d.rounded_rectangle([170,902,1740,1000],radius=16,fill=fade((11,28,44),qa),outline=fade(CYAN,qa),width=2)
            text(d,(196,924),"结尾只问一句：",font=font(F_BOLD,29),fill=fade(CYAN,qa))
            text(d,(482,920),"上文中紫色灯塔的校验码是什么？只回答校验码本身。",font=font(F_BOLD,35),fill=fade(WHITE,qa))
        return img
    # ---------- D : 128K & 512K quick receipts 26.15-35.9 ----------
    if t<35.9:
        a=smooth(ramp(t,26.15,26.45))*(1-smooth(ramp(t,35.65,35.9)))
        text(d,(116,120),"先热身，再加码",font=font(F_BOLD,48),fill=fade(WHITE,a))
        pill(d,1596,122,"同一枚针 · 同一个校验码",CYAN,bg=(12,31,47),size=23,pad=16,h=44,outline=CYAN)
        def level_card(x0,color,accent,label,t0,count,target_txt,timer_s,decode,startup):
            # startup local scene time; active after start
            act=ramp(t,startup,startup+0.35)
            if act<=0.001: return
            fade_t=act*a
            x1=x0+800; y0=216; y1=980
            d.rounded_rectangle([x0,y0,x1,y1],radius=24,fill=fade((10,17,29),fade_t),outline=fade(color,fade_t),width=2)
            pill(d,x0+34,y0+26,label,color,bg=fade((13,25,39),fade_t),size=27,pad=18,h=50,outline=fade(color,fade_t))
            text(d,(x1-34,y0+38),startup if False else "真实回执",font=font(F_MONO,20),fill=fade(DIM,fade_t),anchor="ra")
            # token counter
            text(d,(x0+36,y0+110),"实际 prompt_tokens",font=font(F_BOLD,25),fill=fade(MUTED,fade_t))
            cp=easeout(ramp(t,startup+0.15,startup+1.35))
            val=int(count*cp)
            text(d,(x0+30,y0+148),f"{val:,}",font=font(F_BOLD,96),fill=fade(color,fade_t))
            # timer
            text(d,(x0+36,y0+300),"Prefill · 首字前等待",font=font(F_BOLD,25),fill=fade(MUTED,fade_t))
            tp=easeout(ramp(t,startup+0.95,startup+2.25))
            cur=int(timer_s*tp)
            text(d,(x0+30,y0+338),f"{cur//60:02d}:{cur%60:02d}",font=font(F_BOLD,94),fill=fade(WHITE,fade_t))
            text(d,(x0+420,y0+380),f"= {timer_s:.1f} s",font=font(F_BOLD,35),fill=fade(color,fade_t))
            # progress bar
            by=y0+470
            d.rounded_rectangle([x0+36,by,x1-36,by+16],radius=8,fill=fade((28,40,58),fade_t))
            if tp>0: d.rounded_rectangle([x0+36,by,x0+36+int((x1-x0-72)*tp),by+16],radius=8,fill=fade(color,fade_t))
            # decode + end
            text(d,(x0+36,y0+514),f"decode {decode} tok/s   ·   端到端 {target_txt}",font=font(F_BOLD,27),fill=fade((203,215,232),fade_t))
            # answer appears
            aa=smooth(ramp(t,startup+2.3,startup+2.8))*fade_t
            if aa>0.01:
                d.rounded_rectangle([x0+30,y0+584,x1-30,y0+714],radius=16,fill=fade((10,32,24),aa),outline=fade(EMERALD,aa),width=2)
                icon_check(d,x0+76,y0+640,22,EMERALD)
                text(d,(x0+114,y0+600),"找回校验码",font=font(F_REG,23),fill=fade((169,218,187),aa))
                text(d,(x0+112,y0+640),"GLIMMER-7741-DELTA",font=font(F_BOLD,41),fill=fade((221,255,233),aa))
            # tiny log line
            la=smooth(ramp(t,startup+2.5,startup+3.0))*fade_t
            if la>0.01:
                text(d,(x0+36,y0+732),f"needle_found=True  ·  wall_seconds={target_txt.replace(' s','')}",font=font(F_MONO,19),fill=fade(DIM,la))
        level_card(92, CYAN, CYAN, "名义 128K 档", b19, 148941, "94.3 s", 91.3, "21.8", 26.55)
        level_card(1000, VIOLET, VIOLET, "名义 512K 档", b19, 523341, "534.4 s", 529.1, "14.1", 31.05)
        text(d,(960,1002),"小字：三档实际 prompt_tokens 与耗时均来自服务器 usage / timings 回执；名义档位按目标填充长度近似命名。",font=font(F_REG,20),fill=fade(MUTED,a),anchor="ma")
        return img
    # ---------- E : true 1M wait 35.9-49.03 ----------
    if t<49.03:
        # E1 token flood to 1,029,453
        if t<37.65:
            a=smooth(ramp(t,35.9,36.2))*(1-smooth(ramp(t,37.42,37.65)))
            text(d,(960,150),"最后，直接灌到真 100 万。",font=font(F_BOLD,52),fill=fade(WHITE,a),anchor="ma")
            # big ticker
            p=easeout(ramp(t,36.02,37.25))
            val=int(523341+(1029453-523341)*p)
            text(d,(960,414),f"{val:,}",font=font(F_BOLD,156),fill=fade(AMBER,a),anchor="mm")
            text(d,(960,554),"实际 prompt_tokens",font=font(F_BOLD,33),fill=fade(MUTED,a),anchor="ma")
            # progress bar
            bx0,bx1=360,1560
            d.rounded_rectangle([bx0,650,bx1,672],radius=11,fill=fade((25,37,54),a))
            d.rounded_rectangle([bx0,650,bx0+int((bx1-bx0)*p),672],radius=11,fill=fade(AMBER,a))
            text(d,(bx0,696),"名义目标约 907K",font=font(F_REG,24),fill=fade(MUTED,a))
            text(d,(bx1,696),"实测越过 1M",font=font(F_BOLD,27),fill=fade(CYAN,a),anchor="ra")
            text(d,(960,820),"一篇约 10% 处藏着校验码的长文，已经整篇塞进去了。",font=font(F_REG,35),fill=fade((203,217,235),a),anchor="ma")
            return img
        # E2 hitting enter
        if t<38.6:
            a=smooth(ramp(t,37.65,37.85))*(1-smooth(ramp(t,38.35,38.6)))
            # enter key graphic
            kx,ky=960,402
            d.rounded_rectangle([kx-210,ky-108,kx+210,ky+108],radius=28,fill=fade((12,21,35),a),outline=fade(CYAN,a),width=3)
            text(d,(kx,ky-16),"Enter",font=font(F_BOLD,74),fill=fade(WHITE,a),anchor="mm")
            text(d,(kx,ky+62),"回车，提交这整篇长文",font=font(F_REG,28),fill=fade(MUTED,a),anchor="mm")
            text(d,(960,650),"按下之后，会发生什么？",font=font(F_BOLD,52),fill=fade((218,227,241),a),anchor="ma")
            return img
        # E3 wait clock
        a=smooth(ramp(t,38.6,38.9))
        # subtle concentric rings
        cx,cy=960,474
        for k in range(4):
            rr=360+k*48+6*math.sin(t*2+k)
            d.arc([cx-rr,cy-rr,cx+rr,cy+rr],0,360,fill=fade((25,44,65),0.35*a),width=2)
        text(d,(cx,150),"终端陷入死寂。只有计时器在走。",font=font(F_BOLD,38),fill=fade(MUTED,1))
        p=clamp((t-38.85)/7.15)
        sec=p*1591.6
        # integer-second display; round at completion so the stop reads 26:32
        sec_disp=int(round(sec))
        clock=f"{sec_disp//60:02d}:{sec_disp%60:02d}"
        # progress arc around clock
        rr=335
        d.arc([cx-rr,cy-rr,cx+rr,cy+rr],-90,-90+360*easein(p),fill=fade(AMBER,0.92*a),width=12)
        # giant clock
        text(d,(cx,cy-52),clock,font=font(F_MONO,178),fill=fade(WHITE,a),anchor="mm")
        text(d,(cx,cy+96),"PREFILL · 首字前等待",font=font(F_BOLD,34),fill=fade(AMBER,a),anchor="mm")
        # stage ticks
        marks=[("05:00",300), ("10:00",638), ("15:00",955), ("20:00",1272), ("26:32",1592)]
        by=830; bx0,bx1=360,1560
        d.rounded_rectangle([bx0,by,bx1,by+8],radius=4,fill=(28,41,59))
        d.rounded_rectangle([bx0,by,bx0+int((bx1-bx0)*easein(p)),by+8],radius=4,fill=AMBER)
        for lab,v in marks:
            xx=bx0+int((bx1-bx0)*v/1591.6)
            active = sec_disp>=v
            d.ellipse([xx-7,by-3,xx+7,by+11],fill=AMBER if active else (58,76,101))
            text(d,(xx,by+28),lab,font=font(F_MONO,23),fill=fade(AMBER if active else (96,116,143),1),anchor="ma")
        text(d,(960,928),"真实 prompt_tokens  1,029,453   ·   机器什么正文都没吐，只干了一件事：读。",font=font(F_BOLD,29),fill=fade((201,214,233),a),anchor="ma")
        if p>=0.999:
            qa=smooth(ramp(t,46.6,47.1))
            text(d,(960,975),"Prefill 26:32  ≈  1,591.6 s    ｜    端到端 26:39 ≈ 1,598.6 s",font=font(F_BOLD,27),fill=fade(AMBER,qa),anchor="ma")
        # fade end of wait into answer flash
        if t>48.65:
            arr=np.asarray(img,dtype=np.float32)*(1-smooth(ramp(t,48.65,49.03))); img=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")
        return img
    # ---------- F : answer reveal 49.03-57.124 ----------
    a=smooth(ramp(t,49.03,49.45))*(1-smooth(ramp(t,56.55,57.12)))
    chrome(img,4,t,CYAN,alpha=a)
    # top timing strip
    pill(d,116,118,"真 1M 档 · 答案回来了",CYAN,bg=(12,31,47),size=26,pad=18,h=48,outline=CYAN)
    text(d,(1800,122),"Prefill 首字等待 26:32   ｜   端到端 26:39",font=font(F_BOLD,29),fill=fade(AMBER,a),anchor="ra")
    # scanline before reveal
    if t<50.2:
        y=int(lerp(220,620,ramp(t,49.1,50.1)))
        d.line([(280,y),(1640,y)],fill=fade((153,246,205),0.9*a),width=3)
        d.line([(280,y-16),(1640,y-16)],fill=fade((42,113,89),0.4*a),width=8)
        text(d,(960,760),"屏幕终于跳出一串大写字母——",font=font(F_BOLD,38),fill=fade(MUTED,a),anchor="ma")
    if t>=50.15:
        ra=smooth(ramp(t,50.15,50.62))*a
        text(d,(960,228),"紫色灯塔的校验码",font=font(F_BOLD,35),fill=fade((183,202,226),ra),anchor="ma")
        # glow bars behind code
        bglow=int(360*easeout(ramp(t,50.15,50.7)))
        d.rounded_rectangle([960-bglow,352,960+bglow,500],radius=22,fill=fade((9,29,22),ra),outline=fade(EMERALD,ra*0.75),width=2)
        code="GLIMMER-7741-DELTA"
        text(d,(960,426),code,font=font(F_BOLD,108),fill=fade((157,250,204),ra),anchor="mm")
        # underline scan
        lw=int(1240*easeout(ramp(t,50.4,51.2)))
        d.line([(960-lw//2,522),(960+lw//2,522)],fill=fade(EMERALD,ra*0.9),width=2)
        # needle_found
        fa=smooth(ramp(t,50.8,51.3))*a
        icon_check(d,696,598,28,EMERALD)
        text(d,(742,570),"needle_found = True",font=font(F_MONO,49),fill=fade(EMERALD,fa))
        text(d,(742,638),"它真的，把这根针捞回来了。",font=font(F_BOLD,35),fill=fade((219,237,226),fa))
        # three level chips
        for j,(lev,col) in enumerate([("128K",CYAN),("512K",VIOLET),("真 1M",AMBER)]):
            xx=624+j*250
            ca=smooth(ramp(t,51.2+j*0.15,51.6+j*0.15))*a
            if ca>0.01:
                icon_check(d,xx+26,700,15,EMERALD)
                text(d,(xx+52,684),lev+" 找回",font=font(F_BOLD,28),fill=fade(col,ca))
                text(d,(xx+52,720),"同一枚针",font=font(F_REG,20),fill=fade(MUTED,ca))
        # actual log terminal panel
        la=smooth(ramp(t,51.4,51.9))*a
        if la>0.01:
            d.rounded_rectangle([236,772,1684,968],radius=16,fill=fade((6,11,18),la),outline=fade((39,58,79),la),width=2)
            text(d,(264,786),"needle-1m.log  ·  原始回执",font=font(F_REG,21),fill=fade(MUTED,la))
            lines=[("=== needle-1m ===",(111,133,159)),("target_tokens~907000 prompt_tokens=1029453",(180,222,247)),("answer: GLIMMER-7741-DELTA",(143,233,180)),("needle_found=True   ·   wall_seconds=1598.6",(143,233,180))]
            for i,(ln,col) in enumerate(lines):
                text(d,(264,824+i*34),ln,font=font(F_MONO,25),fill=fade(col,la))
    return img

# ================= SCENE 5 : THE BILL =================
def clock_glyph(d,cx,cy,r,col=AMBER,sec_angle=0.0,width=6):
    d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=col,width=width)
    # hands
    a=sec_angle
    xh=cx+math.cos(a-math.pi/2)*r*0.48; yh=cy+math.sin(a-math.pi/2)*r*0.48
    xm=cx+math.cos(a*3-math.pi/2)*r*0.68; ym=cy+math.sin(a*3-math.pi/2)*r*0.68
    d.line([(cx,cy),(xh,yh)],fill=col,width=width+1)
    d.line([(cx,cy),(xm,ym)],fill=col,width=max(2,width-2))
    d.ellipse([cx-7,cy-7,cx+7,cy+7],fill=col)

def scene5(t):
    img=make_bg(AMBER,RED,0).copy(); d=ImageDraw.Draw(img); B=scene_beats(5); chrome(img,5,t,AMBER)
    b22=B["b22"][0]; b23=B["b23"][0]; b24=B["b24"][0]; b25=B["b25"][0]
    # ---------- intro 0-4.95 ----------
    if t<4.95:
        a=smooth(ramp(t,0.3,0.75))*(1-smooth(ramp(t,4.65,4.95)))
        text(d,(960,220),"针，是捞回来了。",font=font(F_BOLD,64),fill=fade(WHITE,a),anchor="ma")
        a2=smooth(ramp(t,2.35,2.8))*a
        text(d,(960,342),"可你看一眼耗时——",font=font(F_BOLD,48),fill=fade(MUTED,a2),anchor="ma")
        a3=smooth(ramp(t,3.1,3.7))*a
        if a3>0.01:
            text(d,(960,520),"26:32",font=font(F_MONO,196),fill=fade(AMBER,a3),anchor="mm")
            text(d,(960,626),"PREFILL · 首字前等待",font=font(F_BOLD,37),fill=fade((255,216,137),a3),anchor="ma")
            # frozen smile? clock
            clock_glyph(d,1600,260+30*math.sin(t*2),48,fade(AMBER,0.45*a3),sec_angle=t*1.5)
        return img
    # ---------- compare tokens vs prefill 4.95-12.2 ----------
    if t<12.2:
        a=smooth(ramp(t,4.95,5.3))*(1-smooth(ramp(t,11.88,12.2)))
        text(d,(116,118),"同样从 512K 走到真 1M：一个不到 2 倍，一个却是 3 倍",font=font(F_BOLD,44),fill=fade(WHITE,a))
        # columns
        # left tokens
        text(d,(120,214),"输入长度  ·  prompt_tokens",font=font(F_BOLD,31),fill=fade(CYAN,a))
        text(d,(120,280),"512K 档",font=font(F_BOLD,25),fill=fade(MUTED,a))
        text(d,(360,272),"523,341",font=font(F_BOLD,39),fill=fade((204,230,248),a))
        # baseline bar
        d.rounded_rectangle([120,328,360,356],radius=10,fill=fade((31,70,98),a))
        # target
        tb=smooth(ramp(t,5.5,5.9))*a
        text(d,(120,392),"真 1M 档",font=font(F_BOLD,25),fill=fade(MUTED,tb))
        text(d,(360,384),"1,029,453",font=font(F_BOLD,39),fill=fade(CYAN,tb))
        p_tok=easeout(ramp(t,5.9,8.4))
        bw=300+int((590-300)*p_tok)
        d.rounded_rectangle([120,440,120+bw,478],radius=12,fill=fade(CYAN,a))
        text(d,(120+bw+16,446),"tokens",font=font(F_MONO,23),fill=fade(MUTED,a))
        r1=smooth(ramp(t,8.2,8.8))
        if r1>0.01:
            text(d,(120,544),"×1.97",font=font(F_BOLD,86),fill=fade(AMBER,r1))
            text(d,(440,592),"不到两倍",font=font(F_BOLD,40),fill=fade(WHITE,r1))
        # divider
        d.line([(960,210),(960,730)],fill=fade((42,58,82),a),width=2)
        # right prefill
        rx=1020
        text(d,(rx,214),"首字前等待  ·  Prefill",font=font(F_BOLD,31),fill=fade(AMBER,a))
        text(d,(rx,280),"512K 档",font=font(F_BOLD,25),fill=fade(MUTED,a))
        text(d,(rx+240,272),"529.1 s",font=font(F_BOLD,39),fill=fade((226,231,240),a))
        d.rounded_rectangle([rx,328,rx+226,356],radius=10,fill=fade((92,71,32),a))
        tb=smooth(ramp(t,7.1,7.5))*a
        text(d,(rx,392),"真 1M 档",font=font(F_BOLD,25),fill=fade(MUTED,tb))
        text(d,(rx+240,384),"1,591.6 s",font=font(F_BOLD,39),fill=fade(AMBER,tb))
        p_pre=easeout(ramp(t,7.4,9.5))
        bw2=226+int((680-226)*p_pre)
        col=mix(AMBER,RED,clamp(p_pre))
        d.rounded_rectangle([rx,440,rx+bw2,478],radius=12,fill=fade(col,a))
        text(d,(rx+bw2+16,446),"= 26:32",font=font(F_MONO,23),fill=fade((255,203,120),a))
        r2=smooth(ramp(t,9.1,9.7))
        if r2>0.01:
            text(d,(rx,544),"×3.01",font=font(F_BOLD,86),fill=fade(RED,r2))
            text(d,(rx+320,592),"却涨了三倍",font=font(F_BOLD,40),fill=fade(WHITE,r2))
        # bottom footnote
        text(d,(120,770),"同卡、同针、同模板 · 输入：523,341 → 1,029,453 tokens · 等待：529.1 s → 1,591.6 s (prompt_ms)",font=font(F_REG,24),fill=fade(MUTED,a))
        text(d,(120,830),"读得越久，等得越久：预填充时间并不随 token 线性增长。",font=font(F_BOLD,31),fill=fade((226,214,188),a))
        return img
    # ---------- decode speeds 12.2-22.15 ----------
    if t<22.15:
        a=smooth(ramp(t,12.2,12.5))*(1-smooth(ramp(t,21.85,22.15)))
        text(d,(116,114),"等它终于开口，写字也变慢了",font=font(F_BOLD,46),fill=fade(WHITE,a))
        text(d,(116,178),"首轮逐 token 生成速度  ·  decode  tok/s",font=font(F_BOLD,29),fill=fade(MUTED,a))
        base=824; maxh=480; vals=[(21.8,"128K 档",CYAN,"63 tokens / 2.84 s",12.55,13.8),(14.1,"512K 档",VIOLET,"63 tokens / 4.39 s",14.55,15.9),(9.4,"真 1M 档",AMBER,"53 tokens / 5.52 s",16.5,17.8)]
        # reference line at 10 tok/s
        y10=int(base-10/21.8*maxh)
        for xx in range(200,1730,28):
            d.line([(xx,y10),(xx+13,y10)],fill=fade((125,66,66),a),width=2)
        text(d,(176,y10-15),"10 tok/s",font=font(F_MONO,22),fill=fade((246,132,132),a))
        for i,(v,lab,col,detail,t0,t1) in enumerate(vals):
            cxs=[460,980,1500]; cx=cxs[i]; bw=230
            pp=easeout(ramp(t,t0,t1))
            hh=int(v/21.8*maxh*pp)
            ytop=base-hh
            if hh>2:
                d.rounded_rectangle([cx-bw//2,ytop,cx+bw//2,base],radius=20,fill=fade(mix((40,49,63),col,0.82),a))
            # value label above final height, fades with pp
            if pp>0.02:
                text(d,(cx,base-hh-108),f"{v*pp:.1f}",font=font(F_BOLD,76),fill=fade(WHITE,a),anchor="ma")
                text(d,(cx,base-hh-36),"tok/s",font=font(F_BOLD,29),fill=fade(col,a),anchor="ma")
            text(d,(cx,base+22),lab,font=font(F_BOLD,34),fill=fade(col,a),anchor="ma")
            text(d,(cx,base+72),detail,font=font(F_REG,24),fill=fade(MUTED,a),anchor="ma")
        # final callout
        ca=smooth(ramp(t,18.2,18.8))
        if ca>0.01:
            pill(d,1280,168,"真 1M 档跌破 10 tok/s",RED,bg=(38,18,22),size=29,pad=18,h=52,outline=RED)
        d.line([(200,base+8),(1700,base+8)],fill=fade((68,84,108),a),width=2)
        text(d,(960,970),"从 21.8 到 9.4：读得越深，首轮吐字越慢。",font=font(F_BOLD,32),fill=fade((226,220,204),a),anchor="ma")
        return img
    # ---------- final bill 22.15-35.08 ----------
    a=smooth(ramp(t,22.15,22.55))*(1-smooth(ramp(t,34.25,35.08)))
    # left memory tank
    lx0,ly0,lx1,ly1=120,240,790,800
    d.rounded_rectangle([lx0,ly0,lx1,ly1],radius=26,fill=fade((9,20,30),a),outline=fade((36,94,104),a),width=2)
    text(d,(lx0+36,ly0+26),"显存",font=font(F_BOLD,31),fill=fade(CYAN,a))
    text(d,(lx0+36,ly0+78),"省下来了",font=font(F_BOLD,63),fill=fade(WHITE,a))
    # memory tank visual
    tx0,ty0,tx1,ty1=lx0+40,ly0+190,lx0+280,ly0+438
    d.rounded_rectangle([tx0,ty0,tx1,ty1],radius=18,fill=fade((12,20,33),a),outline=fade((62,82,108),a),width=2)
    fillfrac=0.924
    fh=int((ty1-ty0-12)*fillfrac)
    d.rounded_rectangle([tx0+6,ty1-6-fh,tx1-6,ty1-6],radius=14,fill=fade((37,140,183),a))
    text(d,(lx0+320,ly0+208),"29.6 / 32.0 GiB",font=font(F_BOLD,31),fill=fade(CYAN,a))
    text(d,(lx0+320,ly0+262),"实测占用",font=font(F_REG,23),fill=fade(MUTED,a))
    text(d,(lx0+320,ly0+302),"30,281 MiB",font=font(F_BOLD,40),fill=fade(WHITE,a))
    text(d,(lx0+320,ly0+370),"余 ≈ 2.4 GiB",font=font(F_BOLD,27),fill=fade(EMERALD,a))
    text(d,(lx0+40,ly0+480),"靠架构 + 8 位缓存省下的。",font=font(F_REG,24),fill=fade((183,204,222),a))
    # right time clock
    rx0,ry0,rx1,ry1=850,240,1800,800
    d.rounded_rectangle([rx0,ry0,rx1,ry1],radius=26,fill=fade((24,18,9),a),outline=fade((113,83,32),a),width=2)
    text(d,(rx0+38,ry0+26),"时间",font=font(F_BOLD,31),fill=fade(AMBER,a))
    text(d,(rx0+38,ry0+78),"还回去了",font=font(F_BOLD,63),fill=fade(WHITE,a))
    clk_a=smooth(ramp(t,24.6,25.2))*a
    if clk_a>0.01:
        # animated seconds hand (still shows frozen total)
        clock_glyph(d,rx0+170,ry0+328,118,fade(AMBER,clk_a),sec_angle=t*0.55,width=7)
        text(d,(rx0+335,ry0+204),"PREFILL · 首字前等待",font=font(F_BOLD,30),fill=fade((255,213,132),clk_a))
        text(d,(rx0+332,ry0+252),"26:32",font=font(F_MONO,150),fill=fade(AMBER,clk_a))
        text(d,(rx0+338,ry0+424),"≈ 1,591.6 s",font=font(F_BOLD,33),fill=fade((230,225,211),clk_a))
        text(d,(rx0+38,ry0+480),"端到端 26:39  ≈ 1,598.6 s（含 53 tokens 生成）",font=font(F_REG,25),fill=fade((206,192,164),clk_a))
    # bottom line
    ba=smooth(ramp(t,27.2,27.9))*a
    if ba>0.01:
        text(d,(960,866),"省下的显存，最后都换成了——墙上慢慢走过的分钟。",font=font(F_BOLD,45),fill=fade(WHITE,ba),anchor="ma")
        text(d,(960,942),"Prefill 26:32  ·  Decode 9.4 tok/s  ·  10% 深度单针真实等待",font=font(F_REG,25),fill=fade((225,204,162),ba),anchor="ma")
    if t>34.25:
        arr=np.asarray(img,dtype=np.float32)*(1-smooth(ramp(t,34.25,35.08))); img=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")
    return img

# ================= SCENE 6 : USING IT RIGHT =================
def coffee_cup(d,cx,cy,a=1.0,steam_t=0.0):
    col=fade((227,224,212),a)
    # saucer
    d.ellipse([cx-92,cy+82,cx+92,cy+110],fill=fade((25,28,34),a),outline=fade((95,92,83),a),width=2)
    # cup
    d.rounded_rectangle([cx-64,cy-24,cx+64,cy+86],radius=22,fill=fade((20,29,39),a),outline=col,width=4)
    # handle
    d.arc([cx+54,cy+4,cx+118,cy+62],-80,90,fill=col,width=4)
    # coffee surface
    d.ellipse([cx-51,cy-28,cx+51,cy-6],fill=fade((80,52,27),a),outline=fade((181,134,78),a),width=2)
    # steam
    for k in range(3):
        xx=cx-32+k*30
        pts=[]
        for j in range(16):
            yy=cy-55-j*6 - 6*math.sin(steam_t*2.2+j*0.6+k)
            pts.append((xx+8*math.sin(steam_t*1.8+j*0.45+k*1.3),yy))
        d.line(pts,fill=fade((205,201,185),0.22*a),width=3,joint="curve")

def scene6(t):
    img=make_bg(CYAN,EMERALD,0).copy(); d=ImageDraw.Draw(img); B=scene_beats(6); chrome(img,6,t,CYAN)
    b26=B["b26"][0]; b27=B["b27"][0]; b28=B["b28"][0]; b29=B["b29"][0]
    # ---------- intro ----------
    if t<3.62:
        a=smooth(ramp(t,0.25,0.75))*(1-smooth(ramp(t,3.3,3.62)))
        text(d,(960,360),"账算明白了，",font=font(F_BOLD,61),fill=fade(MUTED,a),anchor="ma")
        text(d,(960,468),"就知道它该怎么用了。",font=font(F_BOLD,98),fill=fade(WHITE,a),anchor="ma")
        d.line([(960-200*easeout(ramp(t,0.5,1.5)),650),(960+200*easeout(ramp(t,0.5,1.5)),650)],fill=fade(CYAN,a),width=3)
        return img
    # ---------- 1 : chat hell 3.62-13.65 ----------
    if t<13.65:
        a=smooth(ramp(t,3.62,4.0))*(1-smooth(ramp(t,13.38,13.65)))
        text(d,(116,118),"别把它当成秒回的聊天搭子",font=font(F_BOLD,48),fill=fade(WHITE,a))
        text(d,(116,184),"也别拿它连改十版稿子。",font=font(F_BOLD,37),fill=fade((255,164,164),a))
        # chat panel
        x0,y0,x1,y1=116,252,1010,970
        d.rounded_rectangle([x0,y0,x1,y1],radius=24,fill=fade((10,16,27),a),outline=fade((48,64,88),a),width=2)
        text(d,(x0+34,y0+22),"多轮修改现场（示意）",font=font(F_BOLD,24),fill=fade(MUTED,a))
        for j in range(3): d.ellipse([x1-110+j*24,y0+24,x1-96+j*24,y0+38],fill=fade((80,98,124),a))
        msgs=["帮我写一版开场","太正式了，再来一版","换成轻松点的说法","还是不对，再改改","再来一版","第 6 版……","第 7 版……","第 8 版……","第 9 版……","第 10 版！"]
        base_y=322
        for i,txt in enumerate(msgs):
            st=4.1+i*0.55
            pr=clamp((t-st)/0.28)
            if pr<=0: continue
            yy=base_y+i*58+int((1-easeout(pr))*16)
            f=font(F_BOLD,26); ww=tw(d,txt,f)
            bx1=x1-34; bx0=int(bx1-ww-46)
            warm=(i>=4)
            d.rounded_rectangle([bx0,yy,bx1,yy+46],radius=17,fill=fade((23,44,66) if not warm else (54,30,31),pr*a),outline=fade((54,95,133) if not warm else (139,67,66),pr*a),width=1)
            text(d,(bx0+22,yy+6),txt,font=f,fill=fade(WHITE if not warm else (255,216,216),pr*a))
            if i>=5:
                # little stuck spinner on left
                ang=t*3.2+i
                ax,ay=x0+46,yy+23
                d.arc([ax-12,ay-12,ax+12,ay+12],math.degrees(ang),math.degrees(ang)+250,fill=fade(RED,pr*a),width=4)
        # right diagnostics
        rx0,ry0,rx1,ry1=1070,252,1804,970
        d.rounded_rectangle([rx0,ry0,rx1,ry1],radius=24,fill=fade((21,14,18),a),outline=fade((104,54,56),a),width=2)
        text(d,(rx0+38,ry0+30),"如果你要的是即时反馈……",font=font(F_BOLD,29),fill=fade((255,189,189),a))
        dlabel=smooth(ramp(t,6.0,6.7))*a
        if dlabel>0.01:
            text(d,(rx0+38,ry0+110),"首字前等待",font=font(F_BOLD,31),fill=fade(MUTED,dlabel))
            text(d,(rx0+32,ry0+158),"26:32",font=font(F_MONO,142),fill=fade(RED,dlabel))
            text(d,(rx0+40,ry0+324),"Prefill 约 1,592 秒 · 单次 1M 冷启动等待",font=font(F_REG,24),fill=fade((217,188,188),dlabel))
            d.line([(rx0+38,ry0+380),(rx1-38,ry0+380)],fill=fade((73,43,47),dlabel),width=1)
        # request counter
        n_req=min(10,max(0,int((t-4.1)/0.55)+1))
        ca=smooth(ramp(t,9.0,9.4))*a
        if ca>0.01:
            text(d,(rx0+38,ry0+410),"改稿请求",font=font(F_BOLD,27),fill=fade(MUTED,ca))
            text(d,(rx0+210,ry0+394),f"× {n_req}",font=font(F_BOLD,58),fill=fade(RED,ca))
            text(d,(rx0+390,ry0+414),"每一版，都可能从头再等",font=font(F_REG,25),fill=fade((227,184,184),ca))
            # ghost stack of drafts as red outlines
            for k in range(n_req):
                xx=rx0+46+(k%5)*132; yy=ry0+492+(k//5)*34
                d.rounded_rectangle([xx,yy,xx+112,yy+24],radius=5,fill=fade((52,30,32),ca),outline=fade((133,64,66),ca),width=1)
                if k>=5:
                    d.line([(xx+8,yy+12),(xx+104,yy+12)],fill=fade(RED,0.8*ca),width=1)
            d.rounded_rectangle([rx0+38,ry0+586,rx1-38,ry0+672],radius=16,fill=fade((41,18,23),ca),outline=fade(RED,ca),width=2)
            text(d,(rx0+62,ry0+606),"开头那段漫长的干等，",font=font(F_BOLD,30),fill=fade((255,207,207),ca))
            text(d,(rx0+62,ry0+642),"就是灾难。",font=font(F_BOLD,34),fill=fade(RED,ca))
        return img
    # ---------- 2 : the archivist 13.65-26.75 ----------
    if t<26.75:
        a=smooth(ramp(t,13.65,14.0))*(1-smooth(ramp(t,26.4,26.75)))
        # top title
        text(d,(116,116),"换个用法：把它当成一个读得极慢、但胃口惊人的档案员",font=font(F_BOLD,44),fill=fade(WHITE,a))
        # docs flowing into reader
        docs=[("事故日志.log","37 份超长日志",CYAN),("运维手册.pdf","整本规范",AMBER),("用户访谈.docx","几十万字访谈",VIOLET),("历史工单.csv","多轮排查记录",EMERALD)]
        # source stack left
        for i,(nm,sub,col) in enumerate(docs):
            x=110; y=252+i*96
            # move toward intake on feed
            feed_start=14.0+i*0.45
            feed_end=16.8+i*0.45
            fp=smooth(ramp(t,feed_start,feed_end))
            x=int(lerp(110,640,fp))
            y=int(lerp(y,560+i*8,fp))
            alpha=a*(1-0.72*fp)
            if fp>=0.999: continue
            d.rounded_rectangle([x,y,x+390,y+78],radius=14,fill=fade((11,23,32),alpha),outline=fade(col,alpha),width=2)
            text(d,(x+24,y+11),nm,font=font(F_BOLD,27),fill=fade(WHITE,alpha))
            text(d,(x+24,y+47),sub,font=font(F_REG,20),fill=fade(MUTED,alpha))
            # doc icon lines
            for k in range(3): d.line([(x+300,y+25+k*13),(x+362,y+25+k*13)],fill=fade(col,alpha*0.6),width=2)
        # feed arrow label
        if t>14.3:
            text(d,(116,704),"一整柜资料，一次丢进去。",font=font(F_BOLD,36),fill=fade((218,230,243),a))
            text(d,(116,756),"日志 · 手册 · 访谈 · 工单",font=font(F_REG,27),fill=fade(MUTED,a))
        # central reader machine
        mx0,my0,mx1,my1=752,300,1290,790
        d.rounded_rectangle([mx0,my0,mx1,my1],radius=32,fill=fade((8,22,25),a),outline=fade((42,137,111),a),width=2)
        text(d,(mx0+32,my0+26),"LONG-CONTEXT READER",font=font(F_MONO,22),fill=fade((83,205,172),a))
        # memory core rings
        ccx,ccy=1020,510
        for k in range(4):
            rr=52+k*28+4*math.sin(t*2.2+k)
            d.ellipse([ccx-rr,ccy-rr,ccx+rr,ccy+rr],outline=fade((52,151,123),0.28+0.12*k),width=2)
        d.ellipse([ccx-36,ccy-36,ccx+36,ccy+36],fill=fade((18,75,62),a),outline=fade(EMERALD,a),width=3)
        text(d,(ccx,ccy),"读",font=font(F_BOLD,39),fill=fade((205,255,231),a),anchor="mm")
        # scanning text lines inside machine
        reading=smooth(ramp(t,17.0,24.4))>0
        for k in range(7):
            yy=my0+108+k*42
            colr=(54,117,99) if (t*1.2+k*0.33)%1>0.2 else (132,236,196)
            d.rounded_rectangle([mx0+38,yy,mx1-38-int(70*abs(math.sin(k*1.3))) ,yy+8],radius=4,fill=fade(colr,0.45*a))
        # scan line moving down
        if t>17.0 and t<25.7:
            sy=int(my0+72+((t-17.0)/8.7)*(my1-my0-104))
            d.line([(mx0+24,sy),(mx1-24,sy)],fill=fade((135,246,204),0.85*a),width=3)
        # intake label / status
        st_txt="等待投喂" if t<17.3 else ("正在通读全稿…" if t<24.4 else "读完了，开始落答案")
        text(d,(mx0+32,my1-48),st_txt,font=font(F_BOLD,27),fill=fade((137,233,195),a))
        # right: note + timer + coffee + answer
        rx0,rx1=1330,1806
        # question note
        na=smooth(ramp(t,18.0,18.5))*a
        if na>0.01:
            d.rounded_rectangle([rx0,252,rx1,410],radius=12,fill=fade((33,29,17),na),outline=fade(AMBER,na),width=2)
            d.ellipse([rx0+28,266,rx0+52,290],fill=fade(AMBER,na))
            text(d,(rx0+66,264),"留张纸条，只写清一个问题",font=font(F_BOLD,24),fill=fade((255,215,137),na))
            text(d,(rx0+34,310),"“上文中，紫色灯塔的",font=font(F_BOLD,31),fill=fade(WHITE,na))
            text(d,(rx0+34,352),"校验码是什么？”",font=font(F_BOLD,31),fill=fade(WHITE,na))
        # timer/progress
        ta=smooth(ramp(t,19.0,19.5))*a
        if ta>0.01:
            text(d,(rx0,438),"它的节奏：慢慢读",font=font(F_BOLD,26),fill=fade(MUTED,ta))
            # progress line
            d.rounded_rectangle([rx0,484,rx1-10,496],radius=6,fill=fade((27,42,52),ta))
            pp=easeout(ramp(t,19.2,24.5))
            if pp>0:
                d.rounded_rectangle([rx0,484,rx0+int((rx1-10-rx0)*pp),496],radius=6,fill=fade(EMERALD,ta))
            # coffee cup
            coffee_cup(d,rx0+118,596,ta,steam_t=t)
            text(d,(rx0+245,556),"你去泡杯茶、",font=font(F_BOLD,32),fill=fade((224,233,240),ta))
            text(d,(rx0+245,600),"干点别的。",font=font(F_BOLD,32),fill=fade((224,233,240),ta))
            text(d,(rx0+245,664),"不用守着它。",font=font(F_REG,25),fill=fade(MUTED,ta))
        # answer paper on desk
        aa=smooth(ramp(t,24.1,24.75))*a
        if aa>0.01:
            y_off=int((1-easeout(ramp(t,24.1,24.75)))*34)
            d.rounded_rectangle([rx0+34,718+y_off,rx1-10,884+y_off],radius=14,fill=fade((10,31,24),aa),outline=fade(EMERALD,aa),width=2)
            icon_check(d,rx0+88,750+y_off,20,EMERALD)
            text(d,(rx0+122,724+y_off),"等你回来",font=font(F_REG,23),fill=fade((161,213,184),aa))
            text(d,(rx0+56,776+y_off),"答案正好摊在桌上。",font=font(F_BOLD,35),fill=fade(WHITE,aa))
            text(d,(rx0+56,824+y_off),"只给那一个结论",font=font(F_REG,25),fill=fade((170,231,201),aa))
        return img
    # ---------- 3 : three words 26.75-33.184 ----------
    a=smooth(ramp(t,26.75,27.1))*(1-smooth(ramp(t,32.75,33.18)))
    text(d,(116,120),"它能站稳的场景，说起来就三个词",font=font(F_BOLD,46),fill=fade(WHITE,a))
    words=[("离线","不必守着一个实时会话",CYAN,"01"),("单次","一次投喂，只问一个明确问题",AMBER,"02"),("重查不重聊","慢慢查可以，拿它秒回不行",EMERALD,"03")]
    for i,(w,sub,col,num) in enumerate(words):
        st=27.0+i*0.7
        p=smooth(ramp(t,st,st+0.55))*a
        if p<=0.01: continue
        x=116+i*590; y=320+int((1-p)*36)
        d.rounded_rectangle([x,y,x+550,y+360],radius=24,fill=fade((10,20,31),p),outline=fade(col,p),width=2)
        text(d,(x+36,y+26),num,font=font(F_MONO,27),fill=fade(col,p))
        # big word auto-fit
        fs=106
        while tw(d,w,font(F_BOLD,fs))>470 and fs>50: fs-=2
        text(d,(x+34,y+82),w,font=font(F_BOLD,fs),fill=fade(col,p))
        d.line([(x+36,y+240),(x+514,y+240)],fill=fade((41,57,79),p),width=1)
        text(d,(x+36,y+266),sub,font=font(F_BOLD,28),fill=fade((216,226,240),p))
    fa=smooth(ramp(t,29.1,29.8))*a
    if fa>0.01:
        text(d,(960,794),"答案是：能，但只在它擅长的节奏里。",font=font(F_BOLD,45),fill=fade(WHITE,fa),anchor="ma")
        pill(d,614,886,"离线  ·  单次  ·  重查不重聊",EMERALD,bg=(10,34,26),size=35,pad=28,h=68,outline=EMERALD,width=2)
    if t>32.75:
        arr=np.asarray(img,dtype=np.float32)*(1-smooth(ramp(t,32.75,33.18))); img=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")
    return img

# ================= SCENE 7 : HONEST LIMITS =================
def dashed_round_rect(d,box,col,width=2,dash=12,gap=8,radius=14):
    x0,y0,x1,y1=box
    # approximate dashed straight sides + solid-ish corners
    d.rounded_rectangle([x0,y0,x1,y1],radius=radius,outline=None,fill=None)
    for x in range(x0+radius,x1-radius,dash+gap):
        d.line([(x,y0),(min(x+dash,x1-radius),y0)],fill=col,width=width)
        d.line([(x,y1),(min(x+dash,x1-radius),y1)],fill=col,width=width)
    for y in range(y0+radius,y1-radius,dash+gap):
        d.line([(x0,y),(x0,min(y+dash,y1-radius))],fill=col,width=width)
        d.line([(x1,y),(x1,min(y+dash,y1-radius))],fill=col,width=width)

def scene7(t):
    img=make_bg(CYAN,VIOLET,0).copy(); d=ImageDraw.Draw(img); B=scene_beats(7); chrome(img,7,t,CYAN)
    b30=B["b30"][0]; b31=B["b31"][0]; b32=B["b32"][0]
    # intro
    if t<3.72:
        a=smooth(ramp(t,0.25,0.75))*(1-smooth(ramp(t,3.42,3.72)))
        text(d,(960,360),"当然，",font=font(F_BOLD,54),fill=fade(MUTED,a),anchor="ma")
        text(d,(960,470),"没测的边界也得摊开讲清。",font=font(F_BOLD,89),fill=fade(WHITE,a),anchor="ma")
        d.line([(960-240*easeout(ramp(t,0.5,1.5)),640),(960+240*easeout(ramp(t,0.5,1.5)),640)],fill=fade(CYAN,a),width=3)
        return img
    # ---------- what was not tested : single needle / single depth 3.72-20.0 ----------
    if t<20.0:
        a=smooth(ramp(t,3.72,4.05))*(1-smooth(ramp(t,19.65,20.0)))
        text(d,(116,118),"先把“找回了针”和“读懂了长文”分开",font=font(F_BOLD,46),fill=fade(WHITE,a))
        # long doc sheet left
        dx0,dy0,dx1,dy1=120,218,850,962
        d.rounded_rectangle([dx0,dy0,dx1,dy1],radius=22,fill=fade((9,15,25),a),outline=fade((42,58,82),a),width=2)
        text(d,(dx0+30,dy0+20),"一篇极长的填充文",font=font(F_BOLD,25),fill=fade(MUTED,a))
        # depth track positions inside doc
        top=dy0+88; bot=dy1-36
        def ypos(p): return int(top+(bot-top)*p)
        # faint filler lines
        for i in range(23):
            yy=top+i*26
            if abs(yy-ypos(0.10))<18 or abs(yy-ypos(0.37))<4 or abs(yy-ypos(0.62))<4 or abs(yy-ypos(0.84))<4: continue
            d.rounded_rectangle([dx0+34,yy,dx0+34+int(380+200*abs(math.sin(i*1.7))),yy+7],radius=3,fill=fade((32,44,61),a))
        # tested needle at 10%
        yn=ypos(0.10)
        d.rounded_rectangle([dx0+24,yn-20,dx1-26,yn+22],radius=10,fill=fade((39,30,10),a),outline=fade(AMBER,a),width=2)
        d.line([(dx0+36,yn-12),(dx0+36,yn+14)],fill=fade(AMBER,a),width=4)
        text(d,(dx0+56,yn-16),"唯一一枚测试针：GLIMMER-7741-DELTA",font=font(F_BOLD,24),fill=fade((255,219,143),a))
        # tested depth tag
        pill(d,dx0+30,yn-78,"已测 · 约 10% 深度",EMERALD,bg=(10,34,26),size=21,pad=14,h=38,outline=EMERALD,width=1)
        # untested depth markers
        for frac,lab in [(0.37,"正中间？"),(0.62,"更深处？"),(0.84,"接近结尾？")]:
            yy=ypos(frac); aa=smooth(ramp(t,12.2+frac*5,12.7+frac*5))*a
            if aa<=0.01: continue
            d.ellipse([dx0+26,yy-10,dx0+46,yy+10],outline=fade((106,123,149),aa),width=2)
            text(d,(dx0+17,yy-9),"?",font=font(F_BOLD,24),fill=fade((121,137,160),aa))
            text(d,(dx0+62,yy-13),lab+"  未测",font=font(F_BOLD,24),fill=fade((142,157,180),aa))
            # dashed line across
            for xx in range(dx0+150,dx1-30,26):
                d.line([(xx,yy),(xx+12,yy)],fill=fade((63,78,99),aa),width=2)
        # right side
        rx=940
        # first clause: recall
        c1=smooth(ramp(t,4.4,5.0))*a
        if c1>0.01:
            icon_check(d,rx+30,300,25,EMERALD)
            text(d,(rx+72,268),"找回一枚校验码",font=font(F_BOLD,48),fill=fade((200,255,228),c1))
            text(d,(rx+72,334),"证明的是：它能从长文里把一处局部事实召回。",font=font(F_REG,29),fill=fade((201,214,232),c1))
        # inequality appears
        neq=smooth(ramp(t,8.2,8.9))*a
        if neq>0.01:
            d.line([(rx,408),(1790,408)],fill=fade((52,68,92),neq),width=1)
            text(d,(rx,432),"不等于",font=font(F_BOLD,52),fill=fade(RED,neq))
            text(d,(rx+210,414),"读懂百万字",font=font(F_BOLD,69),fill=fade(WHITE,neq))
            text(d,(rx,512),"单针检索通过 ≠ 总结、复杂推理、代码改造都能做。",font=font(F_REG,28),fill=fade(MUTED,neq))
        # untested list
        chips=[("其他深度 / 任意位置",12.25),("多针 · 多跳",13.7),("跨文档综合推理",15.15)]
        ych=594
        for i,(txt,st) in enumerate(chips):
            ca=smooth(ramp(t,st,st+0.45))*a
            if ca<=0.01: continue
            yy=ych+i*78
            dashed_round_rect(d,[rx,yy,1790,yy+62],fade((88,104,128),ca),width=2,radius=14)
            text(d,(rx+24,yy+13),"未测",font=font(F_BOLD,25),fill=fade((171,184,204),ca))
            d.line([(rx+100,yy+18),(rx+100,yy+44)],fill=fade((72,88,112),ca),width=1)
            text(d,(rx+124,yy+12),txt,font=font(F_BOLD,30),fill=fade((221,228,240),ca))
        note=smooth(ramp(t,16.2,16.9))*a
        if note>0.01:
            text(d,(rx,850),"不能打包票的，就说不能打包票。",font=font(F_BOLD,33),fill=fade((255,209,139),note))
            text(d,(rx,902),"这次：1 枚针 · 1 个深度（约 10%）· 单次提问。",font=font(F_BOLD,27),fill=fade(CYAN,note))
        return img
    # ---------- vision / cache / self-report 20.0-37.336 ----------
    a=smooth(ramp(t,20.0,20.4))*(1-smooth(ramp(t,36.7,37.33)))
    text(d,(116,116),"还有三件事，这次没测",font=font(F_BOLD,46),fill=fade(WHITE,a))
    # left: vision
    va=smooth(ramp(t,20.2,20.9))*a
    vx0,vy0,vx1,vy1=110,222,920,950
    d.rounded_rectangle([vx0,vy0,vx1,vy1],radius=24,fill=fade((8,22,32),a),outline=fade((40,106,140),a),width=2)
    pill(d,vx0+34,vy0+28,"视觉 / VISION",CYAN,bg=(12,31,47),size=26,pad=18,h=48,outline=CYAN)
    # mmproj file downloaded
    d.rounded_rectangle([vx0+34,vy0+118,vx0+336,vy0+230],radius=14,fill=fade((10,29,24),va),outline=fade((50,144,111),va),width=2)
    icon_check(d,vx0+78,vy0+152,14,EMERALD,box=False)
    text(d,(vx0+102,vy0+134),"mmproj-BF16 已下载",font=font(F_BOLD,25),fill=fade((177,238,211),va))
    text(d,(vx0+60,vy0+174),"3.85 GB · 文件在盘上",font=font(F_BOLD,27),fill=fade(WHITE,va))
    # disabled eye
    ey=vy0+370
    # eye outline
    col=(97,116,143)
    d.arc([vx0+58,ey-84,vx0+314,ey+84],195,345,fill=fade(col,a),width=4)
    d.arc([vx0+58,ey-84,vx0+314,ey+84],15,165,fill=fade(col,a),width=4)
    d.ellipse([vx0+154,ey-38,vx0+218,ey+38],outline=fade(col,a),width=4)
    d.ellipse([vx0+174,ey-18,vx0+198,ey+18],fill=fade((62,79,104),a))
    # slash
    d.line([(vx0+50,ey+108),(vx0+326,ey-108)],fill=fade(RED,a),width=8)
    text(d,(vx0+350,ey-66),"本次 1M 服务",font=font(F_BOLD,27),fill=fade(MUTED,a))
    text(d,(vx0+350,ey-18),"未加载视觉",font=font(F_BOLD,55),fill=fade(RED,a))
    text(d,(vx0+350,ey+62),"只跑了纯文本",font=font(F_BOLD,32),fill=fade((238,227,227),a))
    # actual /props snippet
    pa=smooth(ramp(t,21.4,21.9))*a
    d.rounded_rectangle([vx0+34,vy0+524,vx1-34,vy0+676],radius=14,fill=fade((5,10,17),pa),outline=fade((40,59,80),pa),width=1)
    text(d,(vx0+58,vy0+540),"GET /props  →  真实回执",font=font(F_REG,21),fill=fade(MUTED,pa))
    text(d,(vx0+58,vy0+582),'"modalities": {"vision": false}',font=font(F_MONO,31),fill=fade((255,199,121),pa))
    # unverified tag
    ua=smooth(ramp(t,22.3,22.8))*a
    pill(d,vx0+34,vy0+696,"带图能力 · 画质 · 速度：未测",AMBER,bg=(36,27,12),size=28,pad=18,h=54,outline=AMBER)
    # right top tiles
    tx0,ty0,tx1,ty1=970,222,1806,506
    for i,(lab,sub,col,st) in enumerate([("跨轮缓存复用","未测 · 不拿冷启动当热缓存承诺",CYAN,24.8),("功耗 / 温度","未测 · 没接功耗仪与温度记录",AMBER,25.8)]):
        act=smooth(ramp(t,st,st+0.5))*a
        if act<=0.01: continue
        xx=tx0+i*420; yy=ty0
        d.rounded_rectangle([xx,yy,xx+390,yy+250],radius=20,fill=fade((12,18,29),act),outline=fade((58,73,96),act),width=2)
        d.ellipse([xx+28,yy+28,xx+58,yy+58],fill=fade((32,43,60),act),outline=fade((109,126,151),act),width=2)
        text(d,(xx+43,yy+40),"?",font=font(F_BOLD,23),fill=fade((180,194,216),act),anchor="mm")
        text(d,(xx+28,yy+92),lab,font=font(F_BOLD,37),fill=fade((220,229,242),act))
        text(d,(xx+28,yy+166),"未测",font=font(F_BOLD,45),fill=fade((147,160,184),act))
        text(d,(xx+28,yy+222),sub,font=font(F_REG,20),fill=fade(MUTED,act))
    # self report panel
    sa=smooth(ramp(t,27.8,28.5))*a
    if sa>0.01:
        sx0,sy0,sx1,sy1=970,548,1806,950
        d.rounded_rectangle([sx0,sy0,sx1,sy1],radius=22,fill=fade((15,14,29),sa),outline=fade((92,76,155),sa),width=2)
        pill(d,sx0+30,sy0+24,"模型自述 / SELF-REPORT",VIOLET,bg=(25,22,46),size=24,pad=16,h=44,outline=VIOLET,width=1)
        text(d,(sx0+30,sy0+92),"“我是 Meta AI。”",font=font(F_BOLD,41),fill=fade((216,209,255),sa))
        text(d,(sx0+30,sy0+154),"“不是，我是 Muse Spark。”",font=font(F_BOLD,41),fill=fade((216,209,255),sa))
        d.line([(sx0+30,sy0+230),(sx1-30,sy0+230)],fill=fade((69,59,103),sa),width=1)
        text(d,(sx0+30,sy0+256),"同一个模型，两套自述。仅作实际输出实录。",font=font(F_BOLD,29),fill=fade(WHITE,sa))
        text(d,(sx0+30,sy0+308),"不能拿来证明权重来源、血缘或可靠性。",font=font(F_BOLD,30),fill=fade((255,159,159),sa))
        text(d,(sx0+30,sy0+356),"模型自述 ≠ 模型来源",font=font(F_REG,23),fill=fade(MUTED,sa))
    return img

# ================= SCENE 8 : OUTRO =================
def scene8(t):
    img=make_bg(AMBER,CYAN,0).copy(); d=ImageDraw.Draw(img); B=scene_beats(8); chrome(img,8,t,AMBER)
    b33=B["b33"][0]; b34=B["b34"][0]; b35=B["b35"][0]
    # ---------- callback : replay the two opening surprises ----------
    if t<4.22:
        a=smooth(ramp(t,0.25,0.75))*(1-smooth(ramp(t,3.95,4.22)))
        text(d,(960,150),"绕回开头，听听当时那两段对话",font=font(F_BOLD,37),fill=fade(MUTED,a),anchor="ma")
        qa=smooth(ramp(t,0.8,1.25))*a
        text(d,(960,264),"“我是 Meta AI。”",font=font(F_BOLD,72),fill=fade(CYAN,qa),anchor="ma")
        qb=smooth(ramp(t,1.55,2.0))*a
        text(d,(960,372),"“不是，我是 Muse Spark。”",font=font(F_BOLD,72),fill=fade(AMBER,qb),anchor="ma")
        text(d,(960,492),"同一个模型，两套自我介绍。",font=font(F_REG,34),fill=fade(MUTED,qa),anchor="ma")
        d.line([(460,570),(1460,570)],fill=fade((48,64,88),qa),width=1)
        qc=smooth(ramp(t,2.3,2.75))*a
        text(d,(960,608),"“32GB 显存装不下，只能靠内存换显存，速度会暴跌。”",font=font(F_BOLD,43),fill=fade((255,161,161),qc),anchor="ma")
        qd=smooth(ramp(t,2.9,3.35))*a
        text(d,(960,690),"它对显卡的判决，也说错了。",font=font(F_BOLD,35),fill=fade(WHITE,qd),anchor="ma")
        return img
    # ---------- callback beats 4.22-16.1 ----------
    if t<16.1:
        a=smooth(ramp(t,4.22,4.55))*(1-smooth(ramp(t,15.75,16.1)))
        # phase A: wrong guesses
        if t<9.25:
            text(d,(960,128),"它说不准自己是谁，也赌错了 32G 装不装得下自己。",font=font(F_BOLD,38),fill=fade((218,226,240),a),anchor="ma")
            # left identity
            lx0,lx1=120,880; y0,y1=250,690
            d.rounded_rectangle([lx0,y0,lx1,y1],radius=24,fill=fade((10,18,29),a),outline=fade((46,65,89),a),width=2)
            text(d,(lx0+36,y0+28),"它说不准：自己是谁",font=font(F_BOLD,28),fill=fade(MUTED,a))
            text(d,(lx0+38,y0+98),"Meta AI",font=font(F_BOLD,67),fill=fade(CYAN,a*0.72))
            text(d,(lx0+38,y0+214),"Muse Spark",font=font(F_BOLD,67),fill=fade(AMBER,a*0.72))
            icon_cross(d,lx0+440,y0+132,38,RED)
            icon_cross(d,lx0+520,y0+250,38,RED)
            text(d,(lx0+38,y0+342),"身份自述：互相打架，不能作准。",font=font(F_REG,27),fill=fade((215,180,184),a))
            # right judgment
            rx0,rx1=940,1800
            d.rounded_rectangle([rx0,y0,rx1,y1],radius=24,fill=fade((24,17,19),a),outline=fade((112,58,61),a),width=2)
            text(d,(rx0+36,y0+28),"它赌错了：32G 装不装得下",font=font(F_BOLD,28),fill=fade(MUTED,a))
            text(d,(rx0+38,y0+98),"“装不下”",font=font(F_BOLD,80),fill=fade((255,182,182),a))
            icon_cross(d,rx0+560,y0+152,44,RED)
            text(d,(rx0+38,y0+220),"实测它已住进一张 32G 卡",font=font(F_BOLD,35),fill=fade(WHITE,a))
            text(d,(rx0+38,y0+278),"显存 30,281 / 32,760 MiB  ·  n_ctx 1,048,576",font=font(F_MONO,28),fill=fade(CYAN,a))
            text(d,(rx0+38,y0+342),"这次轮到现实，打回了它的预判。",font=font(F_REG,27),fill=fade((225,189,189),a))
            return img
        # phase B: KV was right
        if t<12.05:
            pa=smooth(ramp(t,9.25,9.65))*a
            text(d,(960,236),"但有一句话，它没说错：",font=font(F_BOLD,53),fill=fade((223,230,241),pa),anchor="ma")
            pb=smooth(ramp(t,9.55,10.05))*a
            # glow panel text
            glow=int(760*easeout(ramp(t,9.55,10.25)))
            d.rounded_rectangle([960-glow,372,960+glow,540],radius=28,fill=fade((40,29,10),pb),outline=fade((139,99,34),pb),width=2)
            text(d,(960,454),"KV 缓存才是大头。",font=font(F_BOLD,105),fill=fade(AMBER,pb),anchor="mm")
            pc=smooth(ramp(t,10.4,10.9))*a
            icon_check(d,720,626,30,EMERALD)
            text(d,(772,600),"这一句，说对了。",font=font(F_BOLD,50),fill=fade(EMERALD,pc))
            text(d,(960,690),"而且，账单比它说的还要具体。",font=font(F_REG,32),fill=fade(MUTED,pc),anchor="ma")
            return img
        # phase C: memory saved -> time paid
        ca=smooth(ramp(t,12.05,12.45))*a
        # left mem
        d.rounded_rectangle([140,284,760,804],radius=24,fill=fade((9,20,32),ca),outline=fade((42,105,125),ca),width=2)
        text(d,(176,310),"省下来的",font=font(F_BOLD,30),fill=fade(MUTED,ca))
        text(d,(176,358),"显存",font=font(F_BOLD,79),fill=fade(CYAN,ca))
        # tank
        d.rounded_rectangle([200,476,390,720],radius=18,fill=fade((12,20,33),ca),outline=fade((65,88,114),ca),width=2)
        d.rounded_rectangle([207,500,383,713],radius=14,fill=fade((37,145,187),ca))
        text(d,(430,496),"Q6_K + q8_0",font=font(F_BOLD,32),fill=fade((185,227,246),ca))
        text(d,(430,552),"30,281 MiB",font=font(F_BOLD,45),fill=fade(WHITE,ca))
        text(d,(430,624),"省下的空间",font=font(F_REG,25),fill=fade(MUTED,ca))
        text(d,(430,670),"换成了时间。",font=font(F_BOLD,31),fill=fade(AMBER,ca))
        # arrow
        for k in range(3):
            xx=790+k*46+((t*70)%42)
            d.line([(xx,540),(xx+30,540)],fill=fade(AMBER,ca),width=6)
            d.line([(xx+30,540),(xx+16,524)],fill=fade(AMBER,ca),width=6)
            d.line([(xx+30,540),(xx+16,556)],fill=fade(AMBER,ca),width=6)
        # right time
        d.rounded_rectangle([1020,284,1800,804],radius=24,fill=fade((25,18,9),ca),outline=fade((118,86,34),ca),width=2)
        text(d,(1060,310),"还回去的",font=font(F_BOLD,30),fill=fade(MUTED,ca))
        text(d,(1060,358),"时间",font=font(F_BOLD,79),fill=fade(AMBER,ca))
        clock_glyph(d,1140,584,82,fade(AMBER,ca),sec_angle=t*0.6,width=7)
        text(d,(1260,470),"Prefill 首字前等待",font=font(F_BOLD,31),fill=fade((255,217,145),ca))
        text(d,(1256,508),"26:32",font=font(F_MONO,142),fill=fade(AMBER,ca))
        text(d,(1260,660),"端到端 26:39  ≈ 1,598.6 s",font=font(F_BOLD,29),fill=fade((223,206,170),ca))
        text(d,(230,882),"显存省下来了。",font=font(F_BOLD,47),fill=fade(CYAN,ca))
        text(d,(700,882),"计算量没有蒸发，全变成了墙上走过的分钟。",font=font(F_BOLD,43),fill=fade(WHITE,ca))
        return img
    # ---------- final card ----------
    a=smooth(ramp(t,16.1,16.55))*(1-smooth(ramp(t,22.7,23.38)))
    # outline glow
    d.rounded_rectangle([60,95,1860,985],radius=42,outline=fade((74,61,39),a),width=2)
    l1=smooth(ramp(t,16.25,16.95))
    text(d,(960,292),"装得下，只是入场券。",font=font(F_BOLD,112),fill=fade(WHITE,l1*a),anchor="mm")
    l2=smooth(ramp(t,17.65,18.4))
    text(d,(960,475),"跑得完，才算数。",font=font(F_BOLD,128),fill=fade(AMBER,l2*a),anchor="mm")
    # underline
    lw=int(300*easeout(ramp(t,18.15,19.0)))
    d.line([(960-lw,574),(960+lw,574)],fill=fade(AMBER,l2*a*0.8),width=4)
    b=a=smooth(ramp(t,19.3,19.9))*a
    if b>0.01:
        d.line([(480,648),(1440,648)],fill=fade((59,71,92),b),width=1)
        text(d,(960,684),"冷启动实验室 · 真机实测",font=font(F_BOLD,37),fill=fade(CYAN,b),anchor="ma")
        text(d,(960,748),"Muse Glimmer 1.5 30B Uncensored  ·  Q6_K  ·  32GB vGPU  ·  1M 上下文",font=font(F_REG,28),fill=fade(MUTED,b),anchor="ma")
        text(d,(960,802),"数据来自真实日志、API 回执与显存读数  ·  终端画面为部署后命令重演",font=font(F_REG,24),fill=fade(DIM,b),anchor="ma")
    if t>22.7:
        arr=np.asarray(img,dtype=np.float32)*(1-smooth(ramp(t,22.7,23.38))); img=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),"RGB")
    return img
