from __future__ import annotations
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
CARDS_DIR = ROOT / "04_cards"
CARDS_DIR.mkdir(exist_ok=True)
SEGS = {s["id"]: s for s in json.loads((ROOT / "segments_ep05.json").read_text(encoding="utf-8"))}
W, H = 1920, 1080
BG = (11, 15, 23); PANEL = (18, 25, 38); PANEL_ALT = (24, 34, 52); PANEL_DEEP = (14, 20, 31)
BORDER = (48, 64, 92); TEXT = (240, 244, 250); MUTED = (148, 163, 184)
CYAN = (56, 189, 248); EMERALD = (34, 197, 94); AMBER = (245, 158, 11); RED = (239, 68, 68)
VIOLET = (167, 139, 250); BLUE = (96, 165, 250)
FONT_ZH_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_ZH_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_MONO = r"C:\Windows\Fonts\consolab.ttf"
_FONT_CACHE = {}

def gf(path, size):
    key=(path,size)
    if key not in _FONT_CACHE: _FONT_CACHE[key]=ImageFont.truetype(path,size)
    return _FONT_CACHE[key]

def new_canvas(rgba=False):
    if rgba:
        img=Image.new("RGBA",(W,H),(0,0,0,0)); return img,ImageDraw.Draw(img)
    img=Image.new("RGB",(W,H),BG); draw=ImageDraw.Draw(img)
    for x in range(0,W,64): draw.line([(x,0),(x,H)],fill=(17,23,35),width=1)
    for y in range(0,H,64): draw.line([(0,y),(W,y)],fill=(17,23,35),width=1)
    return img,draw

def text_w(draw,text,font):
    b=draw.textbbox((0,0),text,font=font); return b[2]-b[0]

def draw_header(draw, chapter, idx, total, title, subtitle="", translucent=False):
    if translucent:
        draw.rectangle([0,0,W,172],fill=(10,14,22,232))
    bar_w=int((W-160)*((idx+1)/total))
    draw.rounded_rectangle([80,20,W-80,28],radius=4,fill=(26,35,52))
    draw.rounded_rectangle([80,20,80+max(bar_w,16),28],radius=4,fill=CYAN)
    fp=gf(FONT_ZH_BOLD,20); pill_txt=f"  {chapter}  "
    pw=draw.textbbox((0,0),pill_txt,font=fp)[2]+18
    draw.rounded_rectangle([80,40,80+pw,74],radius=8,fill=(18,40,64),outline=CYAN,width=2)
    draw.text((89,44),pill_txt,font=fp,fill=CYAN)
    right="冷启动实验室 · 真机实测档案"
    f_counter=gf(FONT_ZH_BOLD,20); cw=text_w(draw,right,f_counter)
    draw.text((W-80-cw,45),right,font=f_counter,fill=MUTED)
    # title auto-fit
    ts=38
    while text_w(draw,title,gf(FONT_ZH_BOLD,ts))>W-160 and ts>30: ts-=1
    draw.text((80,86),title,font=gf(FONT_ZH_BOLD,ts),fill=TEXT)
    if subtitle: draw.text((80,136),subtitle,font=gf(FONT_ZH_REG,22),fill=MUTED)

def wrap_lines(draw,text,font,max_w):
    out=[]; cur=""
    for ch in text:
        if ch=="\n":
            if cur: out.append(cur); cur=""
            continue
        if draw.textbbox((0,0),cur+ch,font=font)[2]<=max_w:
            cur+=ch
        else:
            if cur: out.append(cur)
            cur=ch
    if cur: out.append(cur)
    return out

def draw_wrapped(draw,text,x,y,max_w,font,fill,line_h=None):
    if line_h is None: line_h=int(font.size*1.38)
    for ln in wrap_lines(draw,text,font,max_w):
        draw.text((x,y),ln,font=font,fill=fill); y+=line_h
    return y

def panel(draw,box,fill=PANEL,outline=BORDER,width=2,radius=16):
    draw.rounded_rectangle(box,radius=radius,fill=fill,outline=outline,width=width)

def pill(draw,x,y,text,fg=CYAN,bg=(18,40,64),font_size=20,pad_x=16,h=36,outline=None):
    f=gf(FONT_ZH_BOLD,font_size); tw=text_w(draw,text,f)
    r=[x,y,x+tw+pad_x*2,y+h]
    draw.rounded_rectangle(r,radius=8,fill=bg,outline=outline or fg,width=2)
    draw.text((x+pad_x,y+(h-font_size)//2-1),text,font=f,fill=fg)
    return r

def bar(draw,x,y,w,h,color,radius=8):
    draw.rounded_rectangle([x,y,x+max(w,2),y+h],radius=radius,fill=color)

def check_icon(draw,x,y,color=EMERALD,r=16):
    draw.ellipse([x-r,y-r,x+r,y+r],fill=(12,38,28),outline=color,width=3)
    draw.line([(x-r*0.45,y+r*0.02),(x-r*0.08,y+r*0.42),(x+r*0.55,y-r*0.38)],fill=color,width=4,joint="curve")

def cross_icon(draw,x,y,color=RED,r=16):
    draw.ellipse([x-r,y-r,x+r,y+r],fill=(41,18,24),outline=color,width=3)
    draw.line([(x-r*0.42,y-r*0.42),(x+r*0.42,y+r*0.42)],fill=color,width=4)
    draw.line([(x+r*0.42,y-r*0.42),(x-r*0.42,y+r*0.42)],fill=color,width=4)

def big_metric(draw,x,y,value,label,color=CYAN,vsize=64,lsize=22,unit=""):
    draw.text((x,y),value,font=gf(FONT_ZH_BOLD,vsize),fill=color)
    if unit:
        vw=text_w(draw,value,gf(FONT_ZH_BOLD,vsize)); draw.text((x+vw+8,y+vsize-34),unit,font=gf(FONT_ZH_BOLD,lsize+4),fill=color)
    draw.text((x+4,y+vsize+8),label,font=gf(FONT_ZH_REG,lsize),fill=MUTED)

# ---------------- cards ----------------
def make_cold_open_probe(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],0,14,"先听它自己说：两句都很自信，两句都没算对","真实 API 输出 · reasoning_effort=low · temperature 0.2 / 0.4 · 2026-12-20 16:32 CST")
    # probe 1
    panel(draw,[80,196,1840,516],fill=PANEL,outline=CYAN,width=2)
    pill(draw,110,222,"PROBE 01 / 身份自述",CYAN)
    draw.text((1250,226),"模型自报：Meta AI",font=gf(FONT_ZH_BOLD,22),fill=AMBER)
    draw.text((110,286),"Q   用一句话介绍你自己，并算 84×3/2。",font=gf(FONT_ZH_REG,28),fill=(148,197,255))
    draw.text((110,350),"“我是 Meta AI，一个由 Meta 开发的智能助手，84*3/2 的结果是 126。”",font=gf(FONT_ZH_BOLD,38),fill=TEXT)
    draw.line([(110,430),(1800,430)],fill=BORDER,width=1)
    draw.text((110,450),"只记录模型实际输出；自述身份不能当作权重来源证明。它连仓库名 Muse Glimmer 都没说对。",font=gf(FONT_ZH_REG,22),fill=MUTED)
    # probe 2
    panel(draw,[80,536,1840,820],fill=PANEL,outline=AMBER,width=2)
    pill(draw,110,560,"PROBE 02 / 给 32GB 显卡玩家的忠告",AMBER,bg=(48,34,15))
    draw.text((110,620),"Q   想本地跑 30B 并开到 1M 上下文，最容易被忽略的代价是什么？",font=gf(FONT_ZH_REG,25),fill=(252,211,137))
    y=666
    y=draw_wrapped(draw,"“别只算权重，1M 上下文的 KV 缓存才是大头。32GB 显存装不下，只能靠内存换显存，速度会暴跌。”",110,y,1700,gf(FONT_ZH_BOLD,34),TEXT,46)
    draw.text((110,776),"—— 它的预判，正好被这张卡上的实测结果反驳。",font=gf(FONT_ZH_REG,22),fill=MUTED)
    # contrast footer
    panel(draw,[80,844,922,1014],fill=(34,20,26),outline=RED,width=2)
    draw.text((110,864),"模型预判",font=gf(FONT_ZH_BOLD,24),fill=RED)
    draw.text((230,862),"32GB 装不下 1M，要靠内存换显存",font=gf(FONT_ZH_BOLD,29),fill=TEXT)
    draw.text((110,918),"它只看到了 KV 是大头；没算混合注意力 + q8 量化的账。",font=gf(FONT_ZH_REG,23),fill=(235,184,190))
    panel(draw,[958,844,1840,1014],fill=(13,37,28),outline=EMERALD,width=2)
    draw.text((988,864),"同一时刻 · 机器实测",font=gf(FONT_ZH_BOLD,24),fill=EMERALD)
    draw.text((1280,862),"已装进 32GB，1M 上下文在线",font=gf(FONT_ZH_BOLD,29),fill=TEXT)
    draw.text((988,918),"n_ctx = 1,048,576  ·  VRAM 30,281 / 32,760 MiB  ·  Q6_K + q8_0 KV",font=gf(FONT_ZH_REG,23),fill=(179,232,201))
    img.save(CARDS_DIR/"seg01.png")

def make_machine_specs(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],1,14,"先摊开机器：一张 32GB 魔改卡，迎战三百亿参数模型","实测节点 westd · vGPU-32GB · 2026-12-20")
    # left hardware
    panel(draw,[80,200,950,760],fill=PANEL,outline=CYAN,width=2)
    pill(draw,110,224,"HARDWARE / 算力卡",CYAN)
    draw.text((110,286),"NVIDIA GeForce RTX 4080 SUPER",font=gf(FONT_ZH_BOLD,43),fill=TEXT)
    draw.text((110,352),"32,760 MiB",font=gf(FONT_ZH_BOLD,76),fill=CYAN)
    draw.text((610,400),"vGPU-32GB 魔改版",font=gf(FONT_ZH_BOLD,28),fill=TEXT)
    draw.line([(110,462),(920,462)],fill=BORDER,width=1)
    specs=[("GPU 驱动","580.95.05"),("CPU","Xeon Platinum 8470Q · 208 线程"),("宿主内存 / 数据盘","1 TiB / 50 GB（模型实占 26 GB）")]
    yy=486
    for k,v in specs:
        draw.text((110,yy),k,font=gf(FONT_ZH_REG,22),fill=MUTED)
        draw.text((420,yy-2),v,font=gf(FONT_ZH_BOLD,25),fill=TEXT)
        yy+=62
    # right model
    panel(draw,[980,200,1840,760],fill=PANEL,outline=AMBER,width=2)
    pill(draw,1010,224,"MODEL / 本次主角",AMBER,bg=(48,34,15))
    draw.text((1010,286),"Muse Glimmer 1.5",font=gf(FONT_ZH_BOLD,54),fill=TEXT)
    draw.text((1010,356),"30B Uncensored",font=gf(FONT_ZH_BOLD,62),fill=AMBER)
    draw.text((1010,438),"AtomicChat · GGUF 社区量化 · 拒绝方向消融版",font=gf(FONT_ZH_REG,24),fill=MUTED)
    panel(draw,[1010,492,1355,598],fill=(13,33,46),outline=CYAN,width=2,radius=12)
    draw.text((1032,504),"Q6_K 权重（主模型）",font=gf(FONT_ZH_REG,22),fill=MUTED)
    draw.text((1032,536),"22.87 GB",font=gf(FONT_ZH_BOLD,38),fill=CYAN)
    panel(draw,[1375,492,1800,598],fill=(44,32,15),outline=AMBER,width=2,radius=12)
    draw.text((1397,504),"mmproj-BF16（视觉投影）",font=gf(FONT_ZH_REG,22),fill=MUTED)
    draw.text((1397,536),"3.85 GB",font=gf(FONT_ZH_BOLD,38),fill=AMBER)
    draw.text((1010,630),"视觉投影文件已下完，但本次 1M 服务没有加载视觉：",font=gf(FONT_ZH_REG,23),fill=TEXT)
    draw.text((1010,672),"接口 /props 显示 modalities.vision = false。",font=gf(FONT_ZH_BOLD,24),fill=(252,183,112))
    draw.text((1010,720),"模型总量（十进制）≈ 26.7 GB",font=gf(FONT_ZH_BOLD,24),fill=EMERALD)
    # bottom 3 questions
    qs=[("01","怎么塞进 32GB？","Q6_K 权重 + 混合注意力 + q8_0 KV",CYAN),
        ("02","1M 真的能找到针？","128K → 512K → 1,029,453 tokens 三档",AMBER),
        ("03","付出的代价是什么？","prefill 26 分 32 秒 · decode 9.4 tok/s",EMERALD)]
    for i,(n,q,a,c) in enumerate(qs):
        x=80+i*594
        panel(draw,[x,796,x+568,1010],fill=PANEL_ALT,outline=c,width=2,radius=14)
        draw.text((x+24,812),n,font=gf(FONT_ZH_BOLD,24),fill=c)
        draw.text((x+80,810),q,font=gf(FONT_ZH_BOLD,31),fill=TEXT)
        draw.text((x+24,892),a,font=gf(FONT_ZH_REG,25),fill=(200,212,227))
    img.save(CARDS_DIR/"seg02.png")

def make_q6_budget(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],2,14,"为什么不是 Q8？显存账本只允许一种解法","容量口径按 GiB（1 GiB = 1024 MiB）· 整卡可见 32,760 MiB ≈ 32.0 GiB")
    # left budget
    panel(draw,[80,200,1110,822],fill=PANEL,outline=CYAN,width=2)
    pill(draw,110,222,"显存预算 / 32GB 卡上怎么同时住下权重和 KV",CYAN)
    unit=23.0; x0=140; capx=x0+32.0*unit
    draw.line([(capx,288),(capx,612)],fill=RED,width=3)
    draw.rounded_rectangle([capx-94,252,capx+92,286],radius=7,fill=(46,22,26),outline=RED,width=1)
    draw.text((capx-79,256),"整卡 32.0 GiB 上限",font=gf(FONT_ZH_BOLD,20),fill=(255,160,168))
    # row 1
    draw.text((114,320),"本次解法  Q6_K + q8_0 KV + 运行时缓冲",font=gf(FONT_ZH_BOLD,27),fill=TEXT)
    lab="实测 30,281 MiB = 29.57 GiB"
    draw.text((1080-text_w(draw,lab,gf(FONT_ZH_BOLD,24)),320),lab,font=gf(FONT_ZH_BOLD,24),fill=EMERALD)
    y=360
    w_q6=21.30*unit; w_kv=6.50*unit; usedGiB=30281/1024; w_buf=max(0,(usedGiB-21.30-6.50)*unit)
    bar(draw,x0,y,w_q6,48,CYAN,8)
    bar(draw,x0+w_q6+3,y,w_kv-3,48,BLUE,4)
    bar(draw,x0+w_q6+w_kv+6,y,w_buf-6,48,VIOLET,4)
    draw.text((x0+22,y+8),"Q6_K 权重 21.3 GiB",font=gf(FONT_ZH_BOLD,25),fill=(7,24,35))
    draw.text((x0+w_q6+20,y+8),"KV 6.5",font=gf(FONT_ZH_BOLD,23),fill=(7,24,35))
    yy=y+60
    for j,(col,txt) in enumerate([(CYAN,"权重 21.3"),(BLUE,"q8_0 KV ≈ 6.5"),(VIOLET,"缓冲 ≈ 1.8"),(EMERALD,"合计 ≈ 29.6 GiB ≤ 32.0")]):
        xx=x0+j*210
        draw.rounded_rectangle([xx,yy,xx+18,yy+18],radius=4,fill=col)
        draw.text((xx+27,yy-3),txt,font=gf(FONT_ZH_REG,21),fill=TEXT)
    # row 2
    draw.text((114,508),"对照路线  Q8_0 权重 + 1M 的 q8 KV（还没算视觉）",font=gf(FONT_ZH_BOLD,27),fill=TEXT)
    lab2="≥ 34.1 GiB > 32.0 GiB"
    draw.text((1080-text_w(draw,lab2,gf(FONT_ZH_BOLD,24)),508),lab2,font=gf(FONT_ZH_BOLD,24),fill=(255,132,141))
    y2=548; w8=27.6*unit; wkv8=6.5*unit
    bar(draw,x0,y2,w8,48,(251,146,60),8)
    bar(draw,x0+w8+3,y2,wkv8,48,RED,4)
    draw.text((x0+22,y2+8),"Q8_0 权重 27.6 GiB",font=gf(FONT_ZH_BOLD,25),fill=(38,19,6))
    draw.text((x0+w8+20,y2+8),"KV 6.5",font=gf(FONT_ZH_BOLD,23),fill=(38,19,6))
    draw.text((capx+12,y2+52),"超线 ≈ 2.1 GiB",font=gf(FONT_ZH_BOLD,21),fill=(255,132,141))
    draw.line([(110,650),(1080,650)],fill=BORDER,width=1)
    draw.text((110,670),"为什么差这么多？",font=gf(FONT_ZH_BOLD,25),fill=AMBER)
    draw.text((340,666),"权重一项就差 6.3 GiB。Q8_0 再配 1M 的 q8 KV，",font=gf(FONT_ZH_REG,22),fill=TEXT)
    draw.text((340,698),"两项合计已超 32 GiB；再加 3.6 GiB 视觉更不可能。",font=gf(FONT_ZH_REG,22),fill=TEXT)
    draw.text((340,730),"Q6_K 压到 21.3 GiB，才给 KV 和运行时缓冲留出空间。",font=gf(FONT_ZH_REG,22),fill=TEXT)
    draw.text((110,788),"注：视觉档另有一套预算；本页对照仅算文本 1M 的权重与 KV。",font=gf(FONT_ZH_REG,20),fill=MUTED)
    # right accuracy
    panel(draw,[1140,200,1840,822],fill=PANEL,outline=EMERALD,width=2)
    pill(draw,1170,222,"选型依据 / top-1 一致率只差 0.05 个百分点",EMERALD,bg=(13,40,29))
    draw.text((1170,284),"统一评测口径下的 top-1 一致率",font=gf(FONT_ZH_REG,23),fill=MUTED)
    draw.text((1170,326),"Q6_K",font=gf(FONT_ZH_BOLD,34),fill=CYAN)
    draw.text((1580,314),"96.85%",font=gf(FONT_ZH_BOLD,56),fill=CYAN)
    bar(draw,1170,390,600*0.9685,26,CYAN,8)
    draw.text((1170,448),"Q8_0",font=gf(FONT_ZH_BOLD,34),fill=EMERALD)
    draw.text((1580,436),"96.90%",font=gf(FONT_ZH_BOLD,56),fill=EMERALD)
    bar(draw,1170,512,600*0.9690,26,EMERALD,8)
    draw.rounded_rectangle([1170,570,1810,660],radius=12,fill=(21,42,34),outline=EMERALD,width=2)
    draw.text((1194,580),"Δ = 0.05 个百分点",font=gf(FONT_ZH_BOLD,32),fill=EMERALD)
    draw.text((1194,624),"几乎感知不到的质量差",font=gf(FONT_ZH_REG,22),fill=(184,224,199))
    draw.text((1170,686),"用这点差距，换长上下文的显存空间；",font=gf(FONT_ZH_REG,24),fill=TEXT)
    draw.text((1170,728),"对 32GB 单卡，这是唯一算得平的账。",font=gf(FONT_ZH_BOLD,24),fill=EMERALD)
    draw.text((1170,782),"口径：部署记录 / 素材给出的 top-1 一致率，非本期独立复测",font=gf(FONT_ZH_REG,18),fill=MUTED)
    # bottom conclusion
    panel(draw,[80,846,1840,1014],fill=(13,32,46),outline=CYAN,width=2,radius=14)
    draw.text((112,864),"结论",font=gf(FONT_ZH_BOLD,25),fill=CYAN)
    draw.text((216,860),"不是 Q6_K 更高级，而是 32GB 卡的预算表里，只有它同时装得下 30B 权重和 1M 的 KV 缓存。",font=gf(FONT_ZH_BOLD,31),fill=TEXT)
    draw.text((112,924),"选择逻辑：先看总显存上限 → 扣掉权重与视觉 → 剩下多少给 KV → 再决定量化精度。",font=gf(FONT_ZH_REG,24),fill=(184,209,234))
    draw.text((112,968),"如果显卡是 24GB 或 48GB，答案会变；本页结论只适用于这张 32GB 卡。",font=gf(FONT_ZH_REG,22),fill=MUTED)
    img.save(CARDS_DIR/"seg03.png")

def make_hybrid_attention(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],3,14,"百万 KV 的谜底：52 层里，只有 13 层做全局注意力","架构口径来自素材部署记录：13 层全局 + 39 层 SWA(2048) · KV 头 2 个；本机以 /props 与显存读数校验")
    # left diagram
    panel(draw,[80,200,1085,1010],fill=PANEL,outline=CYAN,width=2)
    pill(draw,110,222,"结构示意 / 不是每一层都背 100 万份历史",CYAN)
    draw.text((110,290),"52 层 = 13 层全局 + 39 层滑动窗口",font=gf(FONT_ZH_BOLD,36),fill=TEXT)
    # 4 rows x 13 cells, evenly spaced global highlight every 4th layer
    x0=148; y0=372; cw=58; ch=50; gx=10; gy=12
    for i in range(52):
        r,c=divmod(i,13)
        x=x0+c*(cw+gx); y=y0+r*(ch+gy)
        is_global=((i+1)%4==0) or (i==0 and False)
        if is_global:
            fill=(83,50,12); outline=AMBER; txt="G"
        else:
            fill=(15,42,64); outline=(56,130,190); txt="S"
        draw.rounded_rectangle([x,y,x+cw,y+ch],radius=8,fill=fill,outline=outline,width=2)
        tc=AMBER if is_global else (137,211,255)
        tw=text_w(draw,txt,gf(FONT_ZH_BOLD,22))
        draw.text((x+(cw-tw)//2,y+10),txt,font=gf(FONT_ZH_BOLD,22),fill=tc)
    # row labels
    for r in range(4):
        y=y0+r*(ch+gy)+13
        draw.text((104,y),"→" if r==0 else " ",font=gf(FONT_ZH_REG,22),fill=MUTED)
    draw.text((110,640),"G 全局注意力 ×13",font=gf(FONT_ZH_BOLD,28),fill=AMBER)
    draw.text((500,640),"S 滑动窗口 ×39 · 窗口 2048 token",font=gf(FONT_ZH_BOLD,28),fill=(96,181,245))
    draw.text((110,690),"全局层负责把长程线索拉通；局部层只在 2048 窗口内算。",font=gf(FONT_ZH_REG,25),fill=TEXT)
    draw.text((110,735),"100 万个 token 到来时，不是 52 层都维护 100 万份 KV。",font=gf(FONT_ZH_BOLD,26),fill=TEXT)
    # formula chips
    for i,(lab,col) in enumerate([("KV 头 2 个",CYAN),("窗口 2048",BLUE),("全局层 13 / 52",AMBER)]):
        pill(draw,110+i*250,792,lab,col,bg=PANEL_ALT,font_size=22,h=42)
    draw.text((110,866),"每层都按完整序列存 KV → 1M KV 会大得离谱。",font=gf(FONT_ZH_REG,24),fill=MUTED)
    draw.text((110,906),"39 层只存局部窗口，只有 13 层吃满长上下文；再叠 q8_0 缓存减半。",font=gf(FONT_ZH_REG,24),fill=TEXT)
    draw.text((110,956),"注：色块仅示意 13/39 的数量构成，不代表真实层序或具体交错位置。",font=gf(FONT_ZH_REG,19),fill=(116,131,152))
    # right top KV scale
    panel(draw,[1115,200,1840,590],fill=PANEL,outline=AMBER,width=2)
    pill(draw,1145,222,"KV 账 / 1M token 的缓存有多大",AMBER,bg=(48,34,15))
    draw.text((1145,288),"全量 FP16 KV",font=gf(FONT_ZH_REG,26),fill=MUTED)
    draw.text((1500,274),"≈ 13.3 GB",font=gf(FONT_ZH_BOLD,47),fill=(203,213,225))
    bar(draw,1145,335,620,24,(100,116,139),8)
    draw.text((1145,386),"q8_0 量化 KV",font=gf(FONT_ZH_REG,26),fill=MUTED)
    draw.text((1500,372),"≈ 6.7 GB",font=gf(FONT_ZH_BOLD,47),fill=CYAN)
    bar(draw,1145,434,620*0.5,24,CYAN,8)
    draw.text((1145,478),"每个缓存数值从 16 位压到 8 位 → 容量约减半",font=gf(FONT_ZH_REG,24),fill=TEXT)
    draw.text((1145,526),"口径为素材部署记录估算/实测约数；实际占用以整机显存读数为准。",font=gf(FONT_ZH_REG,18),fill=MUTED)
    # right bottom fit
    panel(draw,[1115,610,1840,1010],fill=PANEL,outline=EMERALD,width=2)
    pill(draw,1145,632,"整卡账单 / 29.57 GiB 住进 32.0 GiB",EMERALD,bg=(13,40,29))
    rows=[("Q6_K 权重", "21.3 GiB",TEXT),("q8_0 KV（1M）","约 6.5 GiB",TEXT),("运行时缓冲等","约 1.8 GiB",MUTED)]
    yy=700
    for k,v,col in rows:
        draw.text((1150,yy),k,font=gf(FONT_ZH_REG,26),fill=col)
        vw=text_w(draw,v,gf(FONT_ZH_BOLD,27)); draw.text((1810-vw,yy-1),v,font=gf(FONT_ZH_BOLD,27),fill=col); yy+=45
    draw.line([(1145,842),(1810,842)],fill=BORDER,width=1)
    draw.text((1150,858),"实测占用",font=gf(FONT_ZH_BOLD,27),fill=EMERALD)
    draw.text((1340,854),"30,281 MiB",font=gf(FONT_ZH_BOLD,46),fill=EMERALD)
    draw.text((1690,866),"/ 32,760",font=gf(FONT_ZH_BOLD,28),fill=TEXT)
    draw.text((1150,922),"整卡余量约 2,479 MiB ≈ 2.4 GiB（约 7.6%）",font=gf(FONT_ZH_REG,24),fill=TEXT)
    draw.text((1150,964),"实际占用来自 nvidia-smi；布局是总账，不是每层缓存细分。",font=gf(FONT_ZH_REG,18),fill=MUTED)
    img.save(CARDS_DIR/"seg04.png")

def make_download_build(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],4,14,"从零部署：主模型下载 52 分钟，视觉投影再等 8 分 44 秒","本机下载与编译日志 · /root/autodl-tmp/glimmer/logs · 字节数与上游声明一致")
    # download
    panel(draw,[80,200,1085,790],fill=PANEL,outline=CYAN,width=2)
    pill(draw,110,222,"DOWNLOAD / hf-mirror · 自写 16 连接分片",CYAN)
    draw.text((110,286),"Hugging Face 直连不通，自写分片下载器",font=gf(FONT_ZH_BOLD,34),fill=TEXT)
    draw.text((110,336),"每片独立 Range、断点续传，最后按顺序拼回并核对字节数。",font=gf(FONT_ZH_REG,23),fill=MUTED)
    # row Q6
    draw.text((110,396),"Q6_K 主模型",font=gf(FONT_ZH_BOLD,30),fill=CYAN)
    draw.text((375,398),"22.87 GB",font=gf(FONT_ZH_BOLD,28),fill=TEXT)
    rs="3,120 s = 52 分 00 秒"
    draw.text((1040-text_w(draw,rs,gf(FONT_ZH_BOLD,28)),396),rs,font=gf(FONT_ZH_BOLD,28),fill=EMERALD)
    bar(draw,110,448,940,26,CYAN,8)
    draw.text((110,490),"22,867,239,904 bytes · 16 连接平均 7.4 MB/s · done size match=True",font=gf(FONT_ZH_REG,20),fill=(171,195,220))
    # row mmproj
    draw.text((110,558),"mmproj-BF16 视觉投影",font=gf(FONT_ZH_BOLD,30),fill=AMBER)
    draw.text((490,560),"3.85 GB",font=gf(FONT_ZH_BOLD,28),fill=TEXT)
    rs2="524 s = 8 分 44 秒"
    draw.text((1040-text_w(draw,rs2,gf(FONT_ZH_BOLD,28)),558),rs2,font=gf(FONT_ZH_BOLD,28),fill=EMERALD)
    bar(draw,110,610,940,26,AMBER,8)
    draw.text((110,652),"3,852,786,720 bytes · 平均 7.4 MB/s · done size match=True",font=gf(FONT_ZH_REG,20),fill=(213,196,166))
    draw.line([(110,710),(1040,710)],fill=BORDER,width=1)
    draw.text((110,730),"下载总耗时 3,644 s = 1 小时 00 分 44 秒；两步最终大小都与远端声明一致。",font=gf(FONT_ZH_REG,23),fill=TEXT)
    # build
    panel(draw,[1115,200,1840,790],fill=PANEL,outline=EMERALD,width=2)
    pill(draw,1145,222,"BUILD / llama.cpp 源码编译",EMERALD,bg=(13,40,29))
    draw.text((1145,286),"锁定提交，不追最新版",font=gf(FONT_ZH_BOLD,34),fill=TEXT)
    panel(draw,[1145,346,1808,414],fill=PANEL_DEEP,outline=BORDER,width=1,radius=10)
    draw.text((1160,360),"af0cdb0a1e502a5610e4d44cb2047d27208f8c60",font=gf(FONT_MONO,23),fill=CYAN)
    draw.text((1145,434),"CMake 关键开关",font=gf(FONT_ZH_BOLD,24),fill=MUTED)
    for i,t in enumerate(["-DGGML_CUDA=ON","-DCMAKE_CUDA_ARCHITECTURES=89","-DLLAMA_CURL=OFF","-DCMAKE_BUILD_TYPE=Release"]):
        yy=478+i*43
        pill(draw,1145,yy,t,CYAN if i!=1 else AMBER,bg=PANEL_DEEP,font_size=21,h=34,pad_x=12)
    panel(draw,[1145,674,1808,770],fill=(8,13,20),outline=BORDER,width=1,radius=10)
    draw.text((1160,684),"$ cmake --build build -j 32",font=gf(FONT_MONO,19),fill=(129,140,160))
    draw.text((1160,714),"[ 64%] Built target ggml-cuda   [100%] llama-server",font=gf(FONT_MONO,19),fill=(164,224,190))
    draw.text((1160,742),"BUILD_OK",font=gf(FONT_ZH_BOLD,19),fill=EMERALD)
    # bottom metrics
    cards=[("权重合计（十进制）","26.7 GB","Q6_K 22.87 + mmproj 3.85",CYAN),("数据盘占用","26 GB / 50 GB","剩余 25 GB 可用",AMBER),("下载总耗时","60 分 44 秒","3,120 s + 524 s",EMERALD)]
    for i,(lab,val,sub,col) in enumerate(cards):
        x=80+i*594
        panel(draw,[x,824,x+568,1014],fill=PANEL_ALT,outline=col,width=2,radius=14)
        draw.text((x+26,842),lab,font=gf(FONT_ZH_REG,24),fill=MUTED)
        draw.text((x+26,884),val,font=gf(FONT_ZH_BOLD,48),fill=col)
        draw.text((x+26,956),sub,font=gf(FONT_ZH_REG,22),fill=TEXT)
    img.save(CARDS_DIR/"seg05.png")

def make_seg06_hud(seg):
    img,draw=new_canvas(rgba=True)
    draw_header(draw,seg["chapter"],5,14,"启动现场：1M 不是口号，n_ctx 与显存读数都对得上","素材：终端演示重录 demo.mp4（原部署未录屏）· 指标与当日实时 API / GPU 回读交叉核对",translucent=True)
    # left callouts
    panel(draw,[52,190,390,1004],fill=(10,15,24,236),outline=CYAN,width=2)
    draw.text((76,214),"现场回读",font=gf(FONT_ZH_BOLD,27),fill=CYAN)
    draw.line([(76,262),(366,262)],fill=BORDER,width=1)
    facts=[("启动脚本","./run-1m.sh",TEXT),("健康检查",'{\"status\":\"ok\"}',EMERALD),("n_ctx_slot","1,048,576",CYAN),("显存占用","30,281 MiB",CYAN),("显存总量","32,760 MiB",TEXT),("KV 缓存","q8_0 / q8_0",TEXT),("单槽位","-np 1",TEXT)]
    yy=286
    for k,v,c in facts:
        draw.text((76,yy),k,font=gf(FONT_ZH_REG,20),fill=MUTED)
        draw.text((76,yy+28),v,font=gf(FONT_ZH_BOLD,25),fill=c)
        yy+=94
    # right callouts
    panel(draw,[1530,190,1868,1004],fill=(10,15,24,236),outline=EMERALD,width=2)
    draw.text((1554,214),"显存仪表",font=gf(FONT_ZH_BOLD,27),fill=EMERALD)
    draw.line([(1554,262),(1844,262)],fill=BORDER,width=1)
    draw.text((1554,292),"实测占用",font=gf(FONT_ZH_REG,21),fill=MUTED)
    draw.text((1554,326),"30,281",font=gf(FONT_ZH_BOLD,62),fill=CYAN)
    draw.text((1554,414),"MiB / 32,760",font=gf(FONT_ZH_BOLD,28),fill=TEXT)
    # vertical-ish memory bar
    draw.rounded_rectangle([1554,478,1840,512],radius=8,fill=(28,38,55))
    draw.rounded_rectangle([1554,478,1554+int(286*0.9243),512],radius=8,fill=CYAN)
    draw.text((1554,538),"占用 ≈ 92.4%",font=gf(FONT_ZH_BOLD,34),fill=CYAN)
    draw.text((1554,598),"余量 2,479 MiB",font=gf(FONT_ZH_BOLD,31),fill=EMERALD)
    draw.text((1554,638),"≈ 2.42 GiB",font=gf(FONT_ZH_REG,24),fill=TEXT)
    draw.line([(1554,696),(1844,696)],fill=BORDER,width=1)
    draw.text((1554,720),"一个槽位",font=gf(FONT_ZH_BOLD,27),fill=TEXT)
    draw.text((1554,766),"上下文 1,048,576",font=gf(FONT_ZH_REG,23),fill=TEXT)
    draw.text((1554,808),"K / V 缓存 q8_0",font=gf(FONT_ZH_REG,23),fill=TEXT)
    draw.text((1554,850),"Flash Attention on",font=gf(FONT_ZH_REG,23),fill=TEXT)
    draw.text((1554,892),"全部层卸入 GPU",font=gf(FONT_ZH_REG,23),fill=TEXT)
    draw.text((1554,946),"占用读数来自 nvidia-smi",font=gf(FONT_ZH_REG,18),fill=MUTED)
    # frame border around terminal
    draw.rounded_rectangle([396,190,1524,990],radius=14,fill=(10,14,22,0),outline=BORDER,width=2)
    # bottom caption
    draw.rounded_rectangle([396,1002,1524,1050],radius=10,fill=(10,15,24,232),outline=BORDER,width=1)
    draw.text((420,1014),"终端镜头为演示重录；n_ctx / 显存数字已与实时快照、日志核对。",font=gf(FONT_ZH_REG,22),fill=TEXT)
    img.save(CARDS_DIR/"seg06_hud.png")

def make_effort_card(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],6,14,"推理档暗坑：默认 xhigh，会把预算烧进“内心戏”","同题 live probe · temperature 0.2 · max_tokens 512 · completion_tokens 包含思考与正文")
    # left warning
    panel(draw,[80,200,805,580],fill=(30,21,26),outline=RED,width=2)
    pill(draw,110,222,"部署记录 / 默认档 xhigh 的首次冒烟",RED,bg=(50,23,28))
    draw.text((110,292),"512 token",font=gf(FONT_ZH_BOLD,84),fill=RED)
    draw.text((560,326),"全烧满",font=gf(FONT_ZH_BOLD,44),fill=TEXT)
    draw.text((110,412),"正文 0 字",font=gf(FONT_ZH_BOLD,58),fill=(255,171,178))
    draw_wrapped(draw,"模板默认 reasoning_effort=xhigh；不显式压档，短问题也可能先把预算耗在思考上。",110,500,660,gf(FONT_ZH_REG,22),(238,203,207),31)
    # right smoke recommendation
    panel(draw,[830,200,1840,580],fill=PANEL,outline=EMERALD,width=2)
    pill(draw,860,222,"可复现冒烟 / 显式 low",EMERALD,bg=(13,40,29))
    draw.text((860,286),"短输入生成",font=gf(FONT_ZH_REG,26),fill=MUTED)
    draw.text((860,324),"≈ 29 token/s",font=gf(FONT_ZH_BOLD,58),fill=EMERALD)
    draw.text((1310,366),"实测口径：旧日志 29.07 · 重录 29.26 · live 29.05–29.15 tok/s",font=gf(FONT_ZH_REG,18),fill=MUTED)
    panel(draw,[860,434,1810,552],fill=(8,13,20),outline=BORDER,width=1,radius=10)
    draw.text((880,448),'"chat_template_kwargs": {"reasoning_effort": "low"},',font=gf(FONT_MONO,22),fill=(137,221,255))
    draw.text((880,490),'"max_tokens": 512, "temperature": 0.2',font=gf(FONT_MONO,22),fill=(175,236,199))
    # bottom comparison table
    panel(draw,[80,610,1840,1030],fill=PANEL,outline=CYAN,width=2)
    draw.text((110,634),"同一道题，两种推理档：xhigh 不是不能用，是明显更贵",font=gf(FONT_ZH_BOLD,34),fill=TEXT)
    draw.text((110,684),"问题：用一句话介绍你自己，并算 84*3/2。  两边都答对 126；差异在思考成本。",font=gf(FONT_ZH_REG,24),fill=MUTED)
    # table header
    draw.text((120,744),"档位",font=gf(FONT_ZH_BOLD,22),fill=MUTED)
    draw.text((340,744),"completion tokens（含思考 + 正文）",font=gf(FONT_ZH_BOLD,22),fill=MUTED)
    draw.text((1350,744),"耗时",font=gf(FONT_ZH_BOLD,22),fill=MUTED)
    draw.text((1550,744),"正文",font=gf(FONT_ZH_BOLD,22),fill=MUTED)
    # xhigh row
    y=796
    draw.text((120,y+6),"xhigh",font=gf(FONT_ZH_BOLD,36),fill=AMBER)
    draw.text((120,y+50),"模板默认",font=gf(FONT_ZH_REG,20),fill=MUTED)
    bar(draw,340,y+8,int(700*410/512),44,AMBER,8)
    draw.text((340+int(700*410/512)+16,y+12),"410 tokens",font=gf(FONT_ZH_BOLD,27),fill=AMBER)
    draw.text((1350,y+10),"14.3 s",font=gf(FONT_ZH_BOLD,32),fill=TEXT)
    draw.text((1550,y+14),"44 字",font=gf(FONT_ZH_REG,24),fill=TEXT)
    # low row
    y=896
    draw.text((120,y+6),"low",font=gf(FONT_ZH_BOLD,36),fill=EMERALD)
    draw.text((120,y+50),"显式设置",font=gf(FONT_ZH_REG,20),fill=EMERALD)
    bar(draw,340,y+8,int(700*151/512),44,EMERALD,8)
    draw.text((340+int(700*151/512)+16,y+12),"151 tokens",font=gf(FONT_ZH_BOLD,27),fill=EMERALD)
    draw.text((1350,y+10),"5.27 s",font=gf(FONT_ZH_BOLD,32),fill=TEXT)
    draw.text((1550,y+14),"44 字",font=gf(FONT_ZH_REG,24),fill=TEXT)
    # right ratio callout at x? space from 1000 to1310
    draw.text((1120,812),"xhigh / low",font=gf(FONT_ZH_BOLD,24),fill=(255,183,130))
    draw.text((1120,850),"≈ 2.7× tokens",font=gf(FONT_ZH_BOLD,27),fill=(255,183,130))
    draw.text((1120,890),"≈ 2.7× 等待时间",font=gf(FONT_ZH_BOLD,27),fill=(255,183,130))
    draw.text((110,986),"注：默认档首次冒烟曾烧满 512 tokens 无正文；本次低温复测能答完——更准确的说法是“默认档代价高且不稳定”。",font=gf(FONT_ZH_REG,19),fill=MUTED)
    img.save(CARDS_DIR/"seg07.png")

NEEDLE_CFG={
 "seg08":{"key":"128K","target":"131K","prompt_tokens":148941,"prompt_n":148796,"prefill_s":91.3,"prefill_hms":"91.3 s","prefill_tps":1629.5,"decode_tps":21.8,"out_tokens":63,"decode_s":2.84,"wall_s":94.3,"wall_hms":"1 分 34.3 秒","accent":CYAN,"headline":"第一针 · 名义 128K 档","title":"第一针 128K 档：实际 148,941 tokens，91.3 秒预填充后找回","sub":"名义目标约 131K → 实际提示词 148,941 tokens · 同一针埋在 10% 深度 · 单问题、只答校验码"},
 "seg09":{"key":"512K","target":"461K","prompt_tokens":523341,"prompt_n":523196,"prefill_s":529.1,"prefill_hms":"8 分 49.1 秒","prefill_tps":988.8,"decode_tps":14.1,"out_tokens":63,"decode_s":4.39,"wall_s":534.4,"wall_hms":"8 分 54.4 秒","accent":VIOLET,"headline":"第二针 · 名义 512K 档","title":"第二针 512K 档：实际 523,341 tokens，8 分 49 秒读完","sub":"名义目标约 461K → 实际提示词 523,341 tokens · 同一枚针、同一深度 · 找回结果如下"},
 "seg10":{"key":"1M","target":"907K","prompt_tokens":1029453,"prompt_n":1029308,"prefill_s":1591.6,"prefill_hms":"26 分 31.6 秒","prefill_tps":646.7,"decode_tps":9.4,"out_tokens":53,"decode_s":5.52,"wall_s":1598.6,"wall_hms":"26 分 38.6 秒","accent":AMBER,"headline":"第三针 · 真 1M 档","title":"第三针真 1M：实际 1,029,453 tokens，26 分 32 秒后仍找回","sub":"名义目标约 907K → 实际提示词 1,029,453 tokens，跨过一百万 · 同一枚针埋在 10% 深度"}
}

def make_needle_card(seg,cfg):
    img,draw=new_canvas(); ac=cfg["accent"]
    draw_header(draw,seg["chapter"],{"128K":7,"512K":8,"1M":9}[cfg["key"]],14,cfg["title"],cfg["sub"])
    # left: method + answer
    panel(draw,[80,200,1040,1010],fill=PANEL,outline=ac,width=2)
    pill(draw,110,222,cfg["headline"]+" / 测试方法",ac,bg=PANEL_ALT)
    draw.text((110,288),"把一枚校验码埋进长文，结尾只问它",font=gf(FONT_ZH_BOLD,35),fill=TEXT)
    draw.text((110,342),"长文 = 重复码头晨雾 filler（约 0.9 token/汉字），针在约 10% 深度",font=gf(FONT_ZH_REG,23),fill=MUTED)
    # long-text schematic
    panel(draw,[118,392,1002,598],fill=(8,13,20),outline=BORDER,width=1,radius=12)
    import random
    rnd=random.Random(73)
    for i in range(7):
        yy=412+i*25
        ww=rnd.randint(460,820)
        # show filler bars, leave a gap for the needle marker on row 2
        if i==2:
            draw.rounded_rectangle([140,yy,258,yy+10],radius=5,fill=(52,65,83))
            draw.rounded_rectangle([584,yy,584+330,yy+10],radius=5,fill=(52,65,83))
        else:
            draw.rounded_rectangle([140,yy,140+ww,yy+10],radius=5,fill=(52,65,83))
    # needle marker
    draw.line([(276,398),(276,590)],fill=ac,width=2)
    draw.rounded_rectangle([286,438,974,498],radius=9,fill=(46,34,14),outline=AMBER,width=2)
    draw.text((302,452),"针：紫色灯塔的校验码是 GLIMMER-7741-DELTA。",font=gf(FONT_ZH_BOLD,23),fill=(255,203,112))
    draw.text((140,568),"↑ 10% 深度",font=gf(FONT_ZH_BOLD,19),fill=ac)
    draw.text((840,568),"…… filler 继续",font=gf(FONT_ZH_REG,19),fill=MUTED)
    panel(draw,[118,618,1002,700],fill=(17,34,52),outline=CYAN,width=1,radius=12)
    draw.text((138,630),"结尾只问：上文中紫色灯塔的校验码是什么？只回答校验码本身。",font=gf(FONT_ZH_BOLD,24),fill=(177,223,255))
    draw.text((138,666),"请求：reasoning low · temperature 0 · max_tokens 256 · 无多轮提示",font=gf(FONT_ZH_REG,20),fill=MUTED)
    # answer
    panel(draw,[118,724,1002,902],fill=(13,37,28),outline=EMERALD,width=2,radius=12)
    check_icon(draw,166,774,EMERALD,22)
    draw.text((206,744),"模型回答",font=gf(FONT_ZH_REG,23),fill=(170,218,187))
    draw.text((156,794),"GLIMMER-7741-DELTA",font=gf(FONT_ZH_BOLD,55),fill=TEXT)
    draw.text((158,862),"needle_found = True",font=gf(FONT_MONO,23),fill=EMERALD)
    draw.text((110,934),"结果核对：长段填充之后的末尾提问，仍返回了埋在第 10% 深度的那句校验码。",font=gf(FONT_ZH_REG,23),fill=TEXT)
    draw.text((110,974),"注意：token 数是服务端 usage.prompt_tokens 实际计数，不是目标约数。",font=gf(FONT_ZH_REG,20),fill=MUTED)
    # right metrics
    panel(draw,[1070,200,1840,1010],fill=PANEL,outline=ac,width=2)
    pill(draw,1100,222,"TIMINGS / llama-server 实际计数",ac,bg=PANEL_ALT)
    lab="有效提示词 tokens（prompt_tokens）"
    draw.text((1100,288),lab,font=gf(FONT_ZH_REG,24),fill=MUTED)
    draw.text((1096,326),f"{cfg['prompt_tokens']:,}",font=gf(FONT_ZH_BOLD,84),fill=ac)
    draw.text((1100,430),f"prompt_n {cfg['prompt_n']:,}（另含缓存/模板计数口径见日志）",font=gf(FONT_ZH_REG,19),fill=MUTED)
    # four tiles 2x2
    tiles=[("prefill 预填充",cfg["prefill_hms"],f"{cfg['prefill_tps']:,.1f} tok/s",AMBER),
           ("逐 token 生成",f"{cfg['decode_tps']:.1f} tok/s",f"{cfg['out_tokens']} tokens / {cfg['decode_s']:.2f} s",CYAN),
           ("预填充耗时",f"{cfg['prefill_s']:,.1f} s",f"约 {cfg['prefill_s']/60:.1f} 分钟",AMBER),
           ("端到端 wall",cfg["wall_hms"],f"wall_seconds {cfg['wall_s']:.1f}",EMERALD)]
    for i,(k,v,s2,col) in enumerate(tiles):
        cx=1100+(i%2)*355; cy=500+(i//2)*200
        panel(draw,[cx,cy,cx+330,cy+174],fill=PANEL_ALT,outline=BORDER,width=1,radius=12)
        draw.text((cx+22,cy+14),k,font=gf(FONT_ZH_REG,22),fill=MUTED)
        vs=44 if len(v)<11 else 34
        draw.text((cx+22,cy+52),v,font=gf(FONT_ZH_BOLD,vs),fill=col)
        draw.text((cx+22,cy+128),s2,font=gf(FONT_ZH_REG,20),fill=TEXT)
    # bottom summary mini
    draw.text((1100,920),"目标约数 ≠ 实际 token",font=gf(FONT_ZH_BOLD,24),fill=ac)
    draw.text((1100,958),"filler 估算只用来控制长度；速度与耗时按真实请求回执。",font=gf(FONT_ZH_REG,20),fill=MUTED)
    img.save(CARDS_DIR/(seg["id"]+".png"))

def make_needle_128k(seg): make_needle_card(seg,NEEDLE_CFG["seg08"])
def make_needle_512k(seg): make_needle_card(seg,NEEDLE_CFG["seg09"])
def make_needle_1m(seg): make_needle_card(seg,NEEDLE_CFG["seg10"])

def make_scaling_card(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],10,14,"代价曲线：token 约翻倍，prefill 时间却涨到约三倍","同一台 vGPU-32GB · 同一枚针模板 · 三档真实 prompt_tokens / prefill / decode 对照")
    # left chart
    panel(draw,[80,205,1260,1010],fill=PANEL,outline=AMBER,width=2)
    pill(draw,110,225,"PREFILL TIME / 单位：秒（越低越好）",AMBER,bg=(48,34,15))
    x0=180; base_y=850; top_y=340; maxv=1700.0
    for v in [0,400,800,1200,1600]:
        yy=int(base_y-v/maxv*(base_y-top_y))
        draw.line([(x0,yy),(1210,yy)],fill=(39,52,72) if v else (78,92,115),width=2 if v==0 else 1)
        draw.text((112,yy-13),f"{v:,}",font=gf(FONT_ZH_REG,20),fill=MUTED)
    draw.text((112,292),"秒",font=gf(FONT_ZH_REG,21),fill=MUTED)
    bars=[("名义 128K","实际 148,941 tokens",91.3,"91.3 s","≈ 1 分 31 秒",CYAN),
          ("名义 512K","实际 523,341 tokens",529.1,"529.1 s","8 分 49 秒",VIOLET),
          ("真 1M","实际 1,029,453 tokens",1591.6,"1,591.6 s","26 分 32 秒",AMBER)]
    xs=[240,615,990]; bw=180
    for i,(n1,n2,val,l1,l2,col) in enumerate(bars):
        h=max(8,int(val/maxv*(base_y-top_y)))
        x=xs[i]; top=base_y-h
        draw.rounded_rectangle([x,top,x+bw,base_y],radius=12,fill=col)
        cx=x+bw//2
        tw=text_w(draw,l1,gf(FONT_ZH_BOLD,36)); draw.text((cx-tw//2,top-94),l1,font=gf(FONT_ZH_BOLD,36),fill=col)
        tw=text_w(draw,l2,gf(FONT_ZH_REG,24)); draw.text((cx-tw//2,top-50),l2,font=gf(FONT_ZH_REG,24),fill=TEXT)
        tw=text_w(draw,n1,gf(FONT_ZH_BOLD,31)); draw.text((cx-tw//2,base_y+18),n1,font=gf(FONT_ZH_BOLD,31),fill=TEXT)
        tw=text_w(draw,n2,gf(FONT_ZH_REG,21)); draw.text((cx-tw//2,base_y+60),n2,font=gf(FONT_ZH_REG,21),fill=MUTED)
    draw.line([(x0,base_y),(1210,base_y)],fill=(120,136,160),width=2)
    draw.text((250,948),"每档从约零开始做整段预填充；三次实际提示词：148,941 → 523,341 → 1,029,453 tokens",font=gf(FONT_ZH_REG,21),fill=(190,203,221))
    draw.text((250,980),"口径：prefill = llama-server prompt eval time；总等待另含首轮生成与接口开销。",font=gf(FONT_ZH_REG,19),fill=MUTED)
    # right panel table
    panel(draw,[1290,205,1840,1010],fill=PANEL,outline=CYAN,width=2)
    pill(draw,1318,225,"SAME REQUESTS / 另外三面",CYAN)
    draw.text((1318,280),"吞吐在掉，等待在涨",font=gf(FONT_ZH_BOLD,34),fill=TEXT)
    colx=[1480,1590,1704]
    for x,h,col in zip(colx,["128K","512K","真 1M"],[CYAN,VIOLET,AMBER]):
        draw.text((x,354),h,font=gf(FONT_ZH_BOLD,22),fill=col)
    draw.text((1318,354),"指标",font=gf(FONT_ZH_BOLD,22),fill=MUTED)
    draw.line([(1318,396),(1808,396)],fill=BORDER,width=1)
    rows=[("prefill tok/s","1,629","989","647",EMERALD),("decode tok/s","21.8","14.1","9.4",CYAN),("总耗时 wall","94.3 s","534.4 s","1,598.6 s",TEXT)]
    yy=420
    for lab,aa,bb,cc,col in rows:
        draw.text((1318,yy+8),lab,font=gf(FONT_ZH_REG,22),fill=MUTED)
        draw.text((1480,yy),aa,font=gf(FONT_ZH_BOLD,26),fill=col)
        draw.text((1590,yy),bb,font=gf(FONT_ZH_BOLD,26),fill=col)
        draw.text((1704,yy-1),cc,font=gf(FONT_ZH_BOLD,22),fill=col)
        yy+=91
    draw.line([(1318,700),(1808,700)],fill=BORDER,width=1)
    draw.rounded_rectangle([1318,718,1808,924],radius=12,fill=(37,29,14),outline=AMBER,width=2)
    draw.text((1340,734),"从 512K 到 1M：",font=gf(FONT_ZH_BOLD,26),fill=TEXT)
    draw.text((1340,778),"tokens ×1.97",font=gf(FONT_ZH_BOLD,32),fill=AMBER)
    draw.text((1340,826),"prefill 时间 ×3.01",font=gf(FONT_ZH_BOLD,32),fill=(255,172,94))
    draw.text((1340,872),"≈ 3 倍等待，换约 2 倍输入",font=gf(FONT_ZH_REG,23),fill=(237,210,173))
    draw.text((1318,940),"decode 首轮：21.8 → 14.1 → 9.4 tok/s",font=gf(FONT_ZH_BOLD,21),fill=CYAN)
    draw.text((1318,976),"读得越久，写得也越慢；1M 的税两头收。",font=gf(FONT_ZH_REG,21),fill=MUTED)
    img.save(CARDS_DIR/"seg11.png")

def make_use_cases_card(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],11,14,"它到底适合干什么？别把 1M 当实时对话框","从三档延迟倒推工作流：一次性离线批处理可以，低延迟实时交互不行")
    # suitable
    panel(draw,[80,205,930,710],fill=(12,32,25),outline=EMERALD,width=2)
    pill(draw,110,226,"适合 / 离线、一次性、长材料任务",EMERALD,bg=(13,40,29))
    draw.text((110,288),"把等待放在后台，换一次完整阅读",font=gf(FONT_ZH_BOLD,32),fill=TEXT)
    suit=[("超长日志、事故时间线：一次读完再定位","问题明确，只要一个结论或一段摘要"),
          ("整本手册 / 规范：核对唯一事实","一次预填，换一个确定回答"),
          ("几十万字访谈 / 书稿：离线检索","发完请求先去做别的，26 分钟后再取")]
    yy=352
    for i,(a,b) in enumerate(suit):
        check_icon(draw,136,yy+20,EMERALD,17)
        draw.text((172,yy),a,font=gf(FONT_ZH_BOLD,26),fill=TEXT)
        draw.text((172,yy+40),b,font=gf(FONT_ZH_REG,22),fill=(177,211,188))
        yy+=108
    # unsuitable
    panel(draw,[960,205,1840,710],fill=(32,18,23),outline=RED,width=2)
    pill(draw,990,226,"不适合 / 低延迟、高频交互",RED,bg=(50,23,28))
    draw.text((990,288),"等 26 分钟才出第一个字，体验会崩",font=gf(FONT_ZH_BOLD,32),fill=TEXT)
    bad=[("实时语音、客服式即时回复","首 token 延迟是生命线"),
         ("把 1M 当多轮高频聊天窗口","一换材料就要重新付预填时间"),
         ("需要立刻迭代十稿的创作会话","低延迟比长记忆更重要")]
    yy=352
    for i,(a,b) in enumerate(bad):
        cross_icon(draw,1016,yy+20,RED,17)
        draw.text((1052,yy),a,font=gf(FONT_ZH_BOLD,26),fill=TEXT)
        draw.text((1052,yy+40),b,font=gf(FONT_ZH_REG,22),fill=(234,176,182))
        yy+=108
    # bottom timeline
    panel(draw,[80,740,1840,1010],fill=PANEL,outline=CYAN,width=2)
    draw.text((110,758),"一次 1M 调用的真实时间轴（从冷启动、整段预填算起）",font=gf(FONT_ZH_BOLD,29),fill=TEXT)
    # timeline line
    ly=864; x1=180; x2=1740
    draw.line([(x1,ly),(x2,ly)],fill=(63,82,110),width=5)
    # segments
    draw.line([(x1,ly),(1260,ly)],fill=AMBER,width=7)
    draw.line([(1260,ly),(1490,ly)],fill=CYAN,width=7)
    draw.line([(1490,ly),(x2,ly)],fill=EMERALD,width=7)
    pts=[(x1,"发请求","00:00",TEXT,CYAN),(460,"读长文 / 预填充","进行约 26:32",AMBER,AMBER),(1260,"首 token","约 26:32",TEXT,CYAN),(1490,"生成 53 tokens","5.52 s @ 9.4 tok/s",TEXT,EMERALD),(x2,"结束","26:39",TEXT,EMERALD)]
    for i,(x,lab,val,col,dotc) in enumerate(pts):
        draw.ellipse([x-13,ly-13,x+13,ly+13],fill=dotc,outline=TEXT,width=2)
        tw=text_w(draw,lab,gf(FONT_ZH_BOLD,23))
        tx=max(105,min(x-tw//2,1800-tw))
        draw.text((tx,ly-60),lab,font=gf(FONT_ZH_BOLD,23),fill=col)
        vw=text_w(draw,val,gf(FONT_ZH_BOLD,25))
        vx=max(105,min(x-vw//2,1800-vw))
        draw.text((vx,ly+28),val,font=gf(FONT_ZH_BOLD,25),fill=dotc)
    draw.text((110,950),"一次冷启动请求：26 分 32 秒用于预填充，生成 53 tokens 只用 5.52 秒——等待几乎都在“读”。",font=gf(FONT_ZH_REG,24),fill=TEXT)
    draw.text((110,982),"注：以上只代表本次单槽位 1M 服务、冷启动整段预填充；未测跨轮前缀缓存复用，不拿热缓存当承诺。",font=gf(FONT_ZH_REG,19),fill=MUTED)
    img.save(CARDS_DIR/"seg12.png")

def make_limits_card(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],12,14,"诚实边界：这次证明了什么，没证明什么","“装得下 + 10% 深度单针找回” 不等于 “任意百万字都读懂”；未验证项不下结论")
    cards=[
      (80,205,940,585,"01","只测了一枚针、一个深度",AMBER,
       "三档都只用同一句校验码，埋在填充长文约 10% 深度。",
       "能说：这个模板、这个位置，三档都找回了。",
       "未测：任意深度、多点针、多跳、跨文档综合推理。"),
      (980,205,1840,585,"02","找回校验码 ≠ 读懂百万字",RED,
       "单针检索证明的是：长程局部信息能被保留并召回。",
       "能说：至少这条局部线索没有在 1M 里丢。",
       "不能推：长文总结、复杂推理、代码改造也一样稳。"),
      (80,625,940,1010,"03","视觉分支本次没有加载",CYAN,
       "mmproj 3.85GB 文件已在卡上，但本次 1M 服务未加载。",
       "能说：/props 的 modalities.vision=false。",
       "未测：带图能跑多长、画质与速度、Q6+视觉 64K 档表现。"),
      (980,625,1840,1010,"04","模型自述 ≠ 模型来源",VIOLET,
       "它自称 Meta AI，追问又说是 Muse Spark、由 Meta 发布。",
       "能说：这些是它的实际输出，可当花絮。",
       "不能当：权重出处、训练者或可靠性的证明。")
    ]
    for x1,y1,x2,y2,num,title,col,l1,l2,l3 in cards:
        panel(draw,[x1,y1,x2,y2],fill=PANEL,outline=col,width=2)
        pill(draw,x1+28,y1+22,num,col,bg=PANEL_ALT,font_size=22,h=38)
        ts=36
        while text_w(draw,title,gf(FONT_ZH_BOLD,ts))>x2-x1-64 and ts>26: ts-=1
        draw.text((x1+30,y1+82),title,font=gf(FONT_ZH_BOLD,ts),fill=TEXT)
        draw_wrapped(draw,l1,x1+30,y1+146,x2-x1-60,gf(FONT_ZH_REG,26),TEXT,38)
        draw.line([(x1+30,y1+244),(x2-30,y1+244)],fill=BORDER,width=1)
        draw.text((x1+30,y1+262),l2,font=gf(FONT_ZH_BOLD,23),fill=col)
        draw.text((x1+30,y1+302),l3,font=gf(FONT_ZH_REG,23),fill=(204,215,231))
    # small footer is omitted: cards fill the panel to y=1010
    img.save(CARDS_DIR/"seg13.png")

def make_outro_card(seg):
    img,draw=new_canvas()
    draw_header(draw,seg["chapter"],13,14,"省下来的显存，最后用 26 分半的等待还了回去","回到开头的两句回答：它说错了身份，也判断错了 32GB；但 KV 缓存确实是大头。")
    # left callback
    panel(draw,[80,205,1070,760],fill=PANEL,outline=AMBER,width=2)
    pill(draw,110,226,"CALLBACK / 开头两句话的最终对账",AMBER,bg=(48,34,15))
    draw.text((110,292),"模型当时说",font=gf(FONT_ZH_REG,24),fill=MUTED)
    draw.text((110,332),"“32GB 装不下，会靠内存换显存，速度暴跌。”",font=gf(FONT_ZH_BOLD,34),fill=(255,191,122))
    draw.text((110,402),"实测结果",font=gf(FONT_ZH_REG,24),fill=MUTED)
    check_icon(draw,134,474,EMERALD,16)
    draw.text((166,450),"1,048,576 上下文已启动，显存只占 30,281 / 32,760 MiB。",font=gf(FONT_ZH_BOLD,29),fill=TEXT)
    check_icon(draw,134,532,EMERALD,16)
    draw.text((166,508),"真 1M 请求：实际 1,029,453 tokens，单针找回校验码。",font=gf(FONT_ZH_BOLD,29),fill=TEXT)
    draw.line([(110,578),(1038,578)],fill=BORDER,width=1)
    draw.text((110,598),"但它的直觉对了一半：",font=gf(FONT_ZH_REG,25),fill=MUTED)
    draw.text((110,646),"KV 缓存确实是大头；省下来的显存，用 26 分 32 秒 prefill 还了回去。",font=gf(FONT_ZH_BOLD,30),fill=AMBER)
    draw.text((110,706),"decode 也从 21.8 掉到 9.4 tok/s：读得越久，写得越慢。",font=gf(FONT_ZH_REG,24),fill=(233,213,174))
    # right big statement
    panel(draw,[1100,205,1840,760],fill=(13,32,46),outline=CYAN,width=2)
    draw.text((1134,236),"冷启动实验室 · 真机实测",font=gf(FONT_ZH_BOLD,25),fill=CYAN)
    draw.text((1130,322),"小卡跑大模型",font=gf(FONT_ZH_BOLD,66),fill=TEXT)
    draw.text((1130,418),"装得下，只是入场券。",font=gf(FONT_ZH_BOLD,58),fill=TEXT)
    draw.text((1130,530),"跑得完，才算数。",font=gf(FONT_ZH_BOLD,72),fill=AMBER)
    draw.text((1134,660),"这里不看发布会口径，只看同一张卡上的请求回执。",font=gf(FONT_ZH_REG,25),fill=(173,208,230))
    # bottom recap strip
    panel(draw,[80,790,1840,1014],fill=PANEL,outline=EMERALD,width=2)
    chips=[("Q6_K + q8_0 KV","21.3 GiB 权重 + 约 6.5 GiB KV",CYAN),
           ("30,281 / 32,760 MiB","实测占用 ≈ 92.4%",EMERALD),
           ("1,029,453 tokens","prefill 1,591.6 s",AMBER),
           ("GLIMMER-7741-DELTA","三档单针均找回",EMERALD)]
    for i,(a,b,c) in enumerate(chips):
        x=112+i*430
        draw.text((x,816),a,font=gf(FONT_ZH_BOLD,31),fill=c)
        draw.text((x,862),b,font=gf(FONT_ZH_REG,21),fill=(197,210,227))
        if i<3: draw.line([(x+396,820),(x+396,892)],fill=BORDER,width=1)
    draw.line([(112,910),(1808,910)],fill=BORDER,width=1)
    draw.text((112,928),"这里是冷启动实验室。下期继续把真机器的边界测出来；别只信模型自述，也别只信宣传页。",font=gf(FONT_ZH_BOLD,30),fill=TEXT)
    draw.text((112,976),"归档：提示词、测试脚本、原始 timings、显存读数、视频素材与完整核验边界。",font=gf(FONT_ZH_REG,22),fill=MUTED)
    img.save(CARDS_DIR/"seg14.png")

def make_cover(out_jpg):
    # dark, high-contrast designed cover; no episode-number prefix per user's title preference
    img=Image.new("RGB",(W,H),BG); draw=ImageDraw.Draw(img)
    # subtle grid
    for x in range(0,W,64): draw.line([(x,0),(x,H)],fill=(17,26,39),width=1)
    for y in range(0,H,64): draw.line([(0,y),(W,y)],fill=(17,26,39),width=1)
    # accent glow bars / GPU motif on right
    draw.ellipse([1280,-280,2240,680],fill=(15,34,54))
    draw.ellipse([1480,-90,2160,590],fill=(18,52,76))
    # chip illustration
    cx,cy=1650,330
    draw.rounded_rectangle([cx-170,cy-170,cx+170,cy+170],radius=28,fill=(12,22,35),outline=CYAN,width=5)
    draw.rounded_rectangle([cx-112,cy-112,cx+112,cy+112],radius=18,fill=(16,38,58),outline=(104,216,255),width=3)
    draw.text((cx-92,cy-61),"RTX",font=gf(FONT_ZH_BOLD,64),fill=TEXT)
    draw.text((cx-92,cy+8),"4080",font=gf(FONT_ZH_BOLD,64),fill=CYAN)
    draw.text((cx-64,cy+86),"32GB 魔改",font=gf(FONT_ZH_BOLD,28),fill=AMBER)
    for i in range(9):
        yy=cy-136+i*34
        draw.line([(cx-212,yy),(cx-170,yy)],fill=(80,170,200),width=5)
        draw.line([(cx+170,yy),(cx+212,yy)],fill=(80,170,200),width=5)
    for i in range(8):
        xx=cx-150+i*42
        draw.line([(xx,cy-212),(xx,cy-170)],fill=(80,170,200),width=5)
        draw.line([(xx,cy+170),(xx,cy+212)],fill=(80,170,200),width=5)
    # main title
    draw.text((88,78),"冷启动实验室 / 真机实测",font=gf(FONT_ZH_BOLD,35),fill=CYAN)
    draw.text((84,158),"32GB 显卡",font=gf(FONT_ZH_BOLD,154),fill=TEXT)
    draw.text((88,336),"硬塞 30B + 1M 上下文",font=gf(FONT_ZH_BOLD,118),fill=AMBER)
    draw.text((92,510),"Muse Glimmer 1.5 实测｜Q6_K + q8_0 KV 的极限账本",font=gf(FONT_ZH_BOLD,43),fill=CYAN)
    draw.text((92,582),"装得下只是入场券，跑得完才算数。",font=gf(FONT_ZH_BOLD,39),fill=(222,231,242))
    # bottom stat cards
    items=[("30,281 / 32,760 MiB","显存实测占用",CYAN),("1,029,453 tokens","真 1M 实际 prompt",AMBER),("26:32","prefill 读一遍",EMERALD),("9.4 tok/s","1M 生成速度",VIOLET)]
    for i,(v,l,col) in enumerate(items):
        x=80+i*445
        panel(draw,[x,688,x+422,884],fill=PANEL,outline=col,width=2)
        vs=48
        while text_w(draw,v,gf(FONT_ZH_BOLD,vs))>365 and vs>30: vs-=1
        draw.text((x+23,716),v,font=gf(FONT_ZH_BOLD,vs),fill=col)
        draw.text((x+25,798),l,font=gf(FONT_ZH_REG,25),fill=(203,214,229))
    draw.text((88,930),"真 1M 针测试：在约 10% 深度找回校验码",font=gf(FONT_ZH_BOLD,38),fill=EMERALD)
    draw.text((90,996),"冷启动实验室 · 2026-12-20 · 一次 32GB vGPU 的硬核实测（数据、日志与边界全部公开）",font=gf(FONT_ZH_REG,25),fill=MUTED)
    img.save(out_jpg,quality=94)
    # social/YouTube 1280x720 derivative (not required for local master)
    img.resize((1280,720),Image.Resampling.LANCZOS).save(out_jpg.with_name(out_jpg.stem.replace("_Cover","_Thumbnail_1280x720")+".jpg"),quality=92)

def build_all_cards():
    make_cold_open_probe(SEGS["seg01"]); make_machine_specs(SEGS["seg02"]); make_q6_budget(SEGS["seg03"]); make_hybrid_attention(SEGS["seg04"])
    make_download_build(SEGS["seg05"]); make_seg06_hud(SEGS["seg06"]); make_effort_card(SEGS["seg07"])
    make_needle_128k(SEGS["seg08"]); make_needle_512k(SEGS["seg09"]); make_needle_1m(SEGS["seg10"])
    make_scaling_card(SEGS["seg11"]); make_use_cases_card(SEGS["seg12"]); make_limits_card(SEGS["seg13"]); make_outro_card(SEGS["seg14"])
    (ROOT/"05_export").mkdir(exist_ok=True)
    make_cover(ROOT/"05_export"/"EP05_MuseGlimmer_1M_Cover.jpg")
    print("CARDS_DONE")

if __name__=="__main__":
    build_all_cards()
