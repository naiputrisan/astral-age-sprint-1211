#!/usr/bin/env python3
"""ASTRAL AGE — One Minute of Star Magic (pilot, 40s vertical).

Everything is generated here: nebula skies, chrome geometry, glowing sigils,
the hooded traveller Vesper (original character), her chrome orb companion,
and an original synth-pad score. No borrowed art, music, footage or logos.

Run:  python3 make_video.py   ->  writes video.mp4 (720x1280, H.264+AAC)
Needs Pillow, numpy, ffmpeg on PATH.
"""
import math, os, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 720, 1280, 15, 40
HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(1984); np.random.seed(1984)

def font(size, bold=True):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold
              else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

# ---------- background: airbrushed nebula ----------
def nebula(top, mid, bot, blobs, seed):
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 1, H)[:, None, None]
    img = (np.array(top)*(1-y)**2 + np.array(mid)*2*y*(1-y) + np.array(bot)*y**2)
    img = np.repeat(img, W, axis=1).astype(np.float64)
    yy, xx = np.mgrid[0:H, 0:W]
    for (cx, cy, r, col, amp) in blobs:
        d2 = ((xx-cx)/r)**2 + ((yy-cy)/(r*0.62))**2
        img += np.exp(-d2*2.2)[..., None] * np.array(col) * amp
    # wispy diagonal band
    band = np.exp(-((yy - (0.25*H + 0.55*xx))**2) / (2*(0.16*H)**2))
    img += band[..., None] * np.array([38, 30, 70])
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(out, "RGBA")
    for _ in range(420):  # stars
        x, yy2 = rng.uniform(0, W), rng.uniform(0, H)
        s = rng.choice([1, 1, 1, 2, 2, 3]); a = int(rng.uniform(90, 255))
        d.ellipse([x-s, yy2-s, x+s, yy2+s], fill=(255, 250, 235, a))
        if s == 3:
            d.line([x-9, yy2, x+9, yy2], fill=(255, 240, 200, 110), width=1)
            d.line([x, yy2-9, x, yy2+9], fill=(255, 240, 200, 110), width=1)
    return out

def glow_layer(draw_fn):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(lay))
    return lay

def paste_glow(base, lay, blur=14):
    base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))
    base.alpha_composite(lay)

def ringed_planet(d, cx, cy, r, c1, c2):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=c1+(255,))
    for i, f in enumerate((0.72, 0.45, 0.2)):
        d.arc([cx-r, cy-r*f- r*0.28, cx+r, cy+r*f-r*0.28], 0, 180, fill=c2+(170,), width=7)
    d.ellipse([cx-r*0.55, cy-r*0.8, cx+r*0.1, cy-r*0.25], fill=(255,255,255,70))
    for rr, wd, al in ((1.75, 10, 230), (1.95, 5, 150), (1.55, 4, 180)):
        d.arc([cx-r*rr, cy-r*rr*0.30, cx+r*rr, cy+r*rr*0.30], 195, 345, fill=(255,214,150,al), width=wd)
        d.arc([cx-r*rr, cy-r*rr*0.30, cx+r*rr, cy+r*rr*0.30], 15, 165, fill=(255,214,150,al), width=wd)

def chrome_pyramid(d, cx, base_y, w, h, glow=(120, 230, 255)):
    apex = (cx, base_y-h); bl, br = (cx-w/2, base_y), (cx+w/2, base_y)
    d.polygon([apex, bl, (cx, base_y)], fill=(38, 52, 96, 255))
    d.polygon([apex, (cx, base_y), br], fill=(96, 140, 205, 255))
    d.polygon([apex, (cx-w*0.14, base_y-h*0.42), (cx+w*0.14, base_y-h*0.42)], fill=(210,235,255,235))
    for f in (0.25, 0.5, 0.75):
        y = base_y-h*f; half = w/2*(1-f)
        d.line([cx-half, y, cx+half, y], fill=glow+(200,), width=3)
    d.line([apex, bl], fill=(255,255,255,255), width=4)
    d.line([apex, br], fill=(255,255,255,255), width=4)

def crystal(d, cx, base_y, w, h, col, lean=0):
    tip = (cx+lean, base_y-h)
    d.polygon([(cx-w/2, base_y), tip, (cx, base_y)], fill=tuple(max(0,c-45) for c in col)+(255,))
    d.polygon([tip, (cx+w/2, base_y), (cx, base_y)], fill=col+(255,))
    d.line([tip, (cx, base_y)], fill=(255,255,255,230), width=3)
    d.line([(cx-w/2, base_y), tip, (cx+w/2, base_y)], fill=(255,255,255,200), width=2)

def sigil(d, cx, cy, r, rot, col=(255, 205, 110)):
    for rr, wd in ((r, 5), (r*0.78, 3), (r*0.45, 3)):
        d.ellipse([cx-rr, cy-rr, cx+rr, cy+rr], outline=col+(235,), width=wd)
    pts = [(cx+r*math.cos(rot+i*2*math.pi/3), cy+r*math.sin(rot+i*2*math.pi/3)) for i in range(3)]
    d.polygon(pts, outline=col+(235,), width=4)
    pts2 = [(cx+r*0.78*math.cos(-rot+i*2*math.pi/3+1), cy+r*0.78*math.sin(-rot+i*2*math.pi/3+1)) for i in range(3)]
    d.polygon(pts2, outline=(140,240,255,220), width=3)
    for i in range(12):
        a = rot + i*math.pi/6
        d.line([cx+r*0.86*math.cos(a), cy+r*0.86*math.sin(a),
                cx+r*math.cos(a), cy+r*math.sin(a)], fill=col+(255,), width=4)
        x, y = cx+r*1.12*math.cos(a*1.0), cy+r*1.12*math.sin(a)
        d.ellipse([x-5, y-5, x+5, y+5], fill=(255,240,200,255))

def vesper(d, cx, base_y, s, pose="stand", t=0.0):
    """Original hooded traveller: teal hood, gold crescent clasp, violet cloak,
    crescent staff. s = height in px. Drawn facing viewer, slight sway."""
    sway = math.sin(t*1.4)*0.012*s
    cx += sway
    head_r = 0.115*s; head_y = base_y - 0.86*s
    # cloak (flowing bell shape)
    cloak = [(cx-0.30*s, base_y), (cx-0.26*s, base_y-0.42*s), (cx-0.17*s, base_y-0.74*s),
             (cx, base_y-0.82*s), (cx+0.17*s, base_y-0.74*s), (cx+0.27*s, base_y-0.40*s),
             (cx+0.33*s, base_y), (cx+0.16*s, base_y-0.045*s), (cx, base_y),
             (cx-0.16*s, base_y-0.045*s)]
    d.polygon(cloak, fill=(52, 30, 96, 255))
    d.polygon([(cx, base_y-0.82*s), (cx+0.17*s, base_y-0.74*s), (cx+0.27*s, base_y-0.40*s),
               (cx+0.33*s, base_y), (cx+0.10*s, base_y)], fill=(84, 48, 140, 255))
    # cloak star-speckle + gold hem
    rng = random.Random(7)
    for _ in range(46):
        f = rng.uniform(0.05, 0.72); x = cx + rng.uniform(-0.24, 0.24)*s*(1-f*0.5)
        y = base_y - f*s
        d.ellipse([x-2.2, y-2.2, x+2.2, y+2.2], fill=(255, 226, 160, 210))
    d.line([(cx-0.30*s, base_y-2), (cx-0.16*s, base_y-0.045*s), (cx, base_y-2),
            (cx+0.16*s, base_y-0.045*s), (cx+0.33*s, base_y-2)], fill=(255, 196, 92, 255), width=max(2,int(0.012*s)))
    # sash
    d.polygon([(cx-0.15*s, base_y-0.62*s), (cx+0.15*s, base_y-0.70*s),
               (cx+0.16*s, base_y-0.60*s), (cx-0.14*s, base_y-0.52*s)], fill=(18, 150, 160, 255))
    # hood
    d.pieslice([cx-head_r*1.55, head_y-head_r*1.75, cx+head_r*1.55, head_y+head_r*1.9],
               180, 360, fill=(16, 116, 128, 255))
    d.polygon([(cx-head_r*1.55, head_y), (cx-head_r*1.05, base_y-0.66*s),
               (cx+head_r*1.05, base_y-0.66*s), (cx+head_r*1.55, head_y)], fill=(16, 116, 128, 255))
    d.arc([cx-head_r*1.55, head_y-head_r*1.75, cx+head_r*1.55, head_y+head_r*1.9],
          180, 360, fill=(255, 196, 92, 255), width=max(2, int(0.016*s)))
    # face in shadow, two calm glowing eyes, small smile of light
    d.ellipse([cx-head_r, head_y-head_r*1.15, cx+head_r, head_y+head_r*1.25], fill=(24, 16, 44, 255))
    ey = head_y - head_r*0.08
    for sgn in (-1, 1):
        ex = cx + sgn*head_r*0.42
        d.ellipse([ex-head_r*0.17, ey-head_r*0.10, ex+head_r*0.17, ey+head_r*0.12], fill=(150, 245, 255, 255))
    d.arc([cx-head_r*0.34, head_y+head_r*0.28, cx+head_r*0.34, head_y+head_r*0.78],
          15, 165, fill=(255, 214, 150, 255), width=max(2, int(0.012*s)))
    # crescent clasp
    clx, cly, cr = cx, base_y-0.70*s, 0.045*s
    d.ellipse([clx-cr, cly-cr, clx+cr, cly+cr], fill=(255, 205, 110, 255))
    d.ellipse([clx-cr*0.25, cly-cr*1.05, clx+cr*1.35, cly+cr*0.95], fill=(52, 30, 96, 255))
    # arms + staff
    hand_y = base_y - (0.78*s if pose == "raise" else 0.58*s)
    sx = cx + 0.34*s
    d.line([cx+0.13*s, base_y-0.66*s, sx, hand_y], fill=(52, 30, 96, 255), width=max(3, int(0.055*s)))
    d.line([cx-0.13*s, base_y-0.66*s, cx-0.30*s, base_y-(0.72*s if pose=="cast" else 0.44*s)],
           fill=(52, 30, 96, 255), width=max(3, int(0.055*s)))
    d.line([sx, base_y-0.02*s, sx, base_y-1.02*s], fill=(226, 232, 245, 255), width=max(3, int(0.02*s)))
    # staff crescent + star
    top_y = base_y - 1.06*s; sr = 0.085*s
    d.pieslice([sx-sr, top_y-sr, sx+sr, top_y+sr], 55, 305, fill=(255, 205, 110, 255))
    d.ellipse([sx-sr*0.62, top_y-sr*0.82, sx+sr*1.05, top_y+sr*0.82], fill=(0, 0, 0, 0))
    star = [(sx+ (0.055*s if i % 2 == 0 else 0.022*s)*math.cos(-math.pi/2 + i*math.pi/4),
             top_y + (0.055*s if i % 2 == 0 else 0.022*s)*math.sin(-math.pi/2 + i*math.pi/4)) for i in range(8)]
    d.polygon(star, fill=(170, 250, 255, 255))

def orb(d, cx, cy, r, t=0.0):
    """Chrome orb companion with one eye and tiny wings of light."""
    cy += math.sin(t*2.2)*6
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(196, 216, 238, 255))
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(255,255,255,255), width=3)
    d.pieslice([cx-r, cy-r, cx+r, cy+r], 90, 270, fill=(110, 140, 190, 160))
    d.ellipse([cx-r*0.55, cy-r*0.8, cx-r*0.05, cy-r*0.3], fill=(255,255,255,220))
    d.ellipse([cx-r*0.34, cy-r*0.34, cx+r*0.34, cy+r*0.34], fill=(20, 24, 60, 255))
    d.ellipse([cx-r*0.17, cy-r*0.17, cx+r*0.17, cy+r*0.17], fill=(140, 240, 255, 255))
    for sgn in (-1, 1):
        d.polygon([(cx+sgn*r*0.9, cy), (cx+sgn*r*1.9, cy-r*0.75), (cx+sgn*r*1.75, cy+r*0.25)],
                  fill=(255, 205, 110, 200))

def caption(d, text, y, size=44, col=(255, 240, 205)):
    f = font(size)
    while d.textlength(text, font=f) > W-28 and size > 18:
        size -= 2; f = font(size)
    tw = d.textlength(text, font=f)
    for dx, dy in ((3,3),(-3,3),(3,-3),(-3,-3)):
        d.text(((W-tw)/2+dx, y+dy), text, font=f, fill=(20, 10, 50, 220))
    d.text(((W-tw)/2, y), text, font=f, fill=col+(255,))

def ground(d, y, col=(24, 16, 58)):
    d.polygon([(0, y), (W*0.3, y-26), (W*0.62, y-8), (W, y-34), (W, H), (0, H)], fill=col+(255,))
    d.line([(0, y), (W*0.3, y-26), (W*0.62, y-8), (W, y-34)], fill=(140, 240, 255, 190), width=3)

# ---------- scenes: (background, painter(t_local, t_global)) ----------
def scene_bg(i):
    cfgs = [
        ((10,8,48),(64,20,96),(16,60,90), [(180,300,300,(150,60,190),0.55),(560,520,260,(40,180,200),0.45),(360,980,340,(230,90,150),0.35)]),
        ((8,10,54),(30,40,110),(90,30,90),  [(540,260,280,(240,120,170),0.5),(150,640,300,(60,160,230),0.45)]),
        ((16,6,44),(80,24,110),(20,80,90),  [(360,420,360,(190,80,230),0.5),(120,1000,280,(40,210,200),0.4)]),
        ((6,16,52),(24,70,120),(110,40,80), [(200,320,300,(80,200,255),0.5),(580,760,300,(255,140,90),0.42)]),
        ((12,8,60),(90,30,120),(24,90,110), [(360,560,420,(230,90,200),0.5),(620,220,220,(90,220,255),0.5)]),
        ((8,26,48),(20,90,90),(70,30,110),  [(180,420,320,(60,230,190),0.48),(560,900,320,(200,90,240),0.45)]),
        ((20,8,40),(120,40,90),(30,40,110), [(360,480,380,(255,150,80),0.55),(140,1020,280,(90,180,255),0.4)]),
        ((14,10,56),(100,36,120),(240,110,90),[(360,820,420,(255,170,90),0.55),(180,280,300,(160,80,230),0.5),(580,420,240,(60,210,220),0.45)]),
    ]
    top, mid, bot, blobs = cfgs[i]
    return nebula(top, mid, bot, blobs, 100+i).convert("RGBA")

BGS = [scene_bg(i) for i in range(8)]

def paint(i, t, gt):
    img = BGS[i].copy(); d = ImageDraw.Draw(img, "RGBA")
    zoom = 1.0 + 0.03*t
    if i == 0:  # opening: Vesper huge, ringed planet, sigil halo
        ringed_planet(d, 545, 300, 118, (238,150,190), (255,210,170))
        paste_glow(img, glow_layer(lambda g: sigil(g, 330, 560, 265, gt*0.25)), 18)
        d = ImageDraw.Draw(img, "RGBA"); ground(d, 1130)
        vesper(d, 330, 1210, 760, "raise", gt); orb(d, 575, 760, 46, gt)
        caption(d, "ASTRAL AGE", 92, 74); caption(d, "one minute of star magic", 178, 34, (170,240,255))
    elif i == 1:  # chrome causeway to crystal gate, twin moons
        d.ellipse([92,150,212,270], fill=(240,235,255,255)); d.ellipse([130,140,240,262], fill=(30,40,110,90))
        d.ellipse([540,120,630,210], fill=(255,214,170,255))
        crystal(d, 250, 900, 90, 430, (90,220,255), -18); crystal(d, 470, 900, 90, 430, (240,130,220), 18)
        paste_glow(img, glow_layer(lambda g: sigil(g, 360, 560, 150, -gt*0.4)), 14)
        d = ImageDraw.Draw(img, "RGBA")
        d.polygon([(300,1280),(420,1280),(392,900),(328,900)], fill=(150,180,220,255))
        for k in range(6):
            y = 940+k*58; wdt = 34+k*13
            d.line([360-wdt, y, 360+wdt, y], fill=(255,220,160,230), width=4)
        ground(d, 905, (18,14,50)); d.polygon([(300,1280),(420,1280),(392,900),(328,900)], fill=(140,175,225,255))
        vesper(d, 360, 1160, 430, "stand", gt); orb(d, 520, 880, 38, gt)
        caption(d, "THE GATE REMEMBERS HER", 1058, 36)
    elif i == 2:  # sigil ritual among crystals
        for (x,w,h,c,l) in [(90,110,520,(90,220,255),-24),(180,80,360,(240,130,220),-10),
                            (620,120,560,(150,140,255),22),(535,80,340,(80,240,210),10)]:
            crystal(d, x, 1120, w, h, c, l)
        paste_glow(img, glow_layer(lambda g: sigil(g, 360, 600, 285, gt*0.5)), 20)
        d = ImageDraw.Draw(img, "RGBA"); ground(d, 1090)
        d.ellipse([110,1035,610,1165], outline=(255,205,110,255), width=5)
        d.ellipse([170,1052,550,1148], outline=(140,240,255,255), width=3)
        vesper(d, 360, 1145, 560, "cast", gt); orb(d, 150, 620, 40, gt)
        caption(d, "SHE SPEAKS IN CONSTELLATIONS", 96, 34)
    elif i == 3:  # chrome pyramid temple, beam to sky
        ringed_planet(d, 150, 240, 74, (140,200,255), (220,240,255))
        chrome_pyramid(d, 360, 1080, 560, 640)
        paste_glow(img, glow_layer(lambda g: (g.polygon([(348,440),(372,440),(410,60),(310,60)], fill=(170,250,255,120)),
                                              sigil(g, 360, 300, 105, gt*0.6))), 16)
        d = ImageDraw.Draw(img, "RGBA"); ground(d, 1080)
        crystal(d, 92, 1130, 70, 300, (240,130,220), -14); crystal(d, 632, 1130, 70, 300, (90,220,255), 14)
        vesper(d, 360, 1215, 400, "raise", gt); orb(d, 545, 905, 36, gt)
        caption(d, "THE CHROME TEMPLE WAKES", 100, 38)
    elif i == 4:  # star serpent flight
        pts = [(40+ k*12.2, 700 - 260*math.sin(k/9.0 + gt*0.7) - k*4.5) for k in range(48)]
        paste_glow(img, glow_layer(lambda g: g.line(pts, fill=(140,240,255,200), width=26)), 16)
        d = ImageDraw.Draw(img, "RGBA")
        d.line(pts, fill=(220,250,255,255), width=13)
        for k in range(0, 48, 4):
            x, y = pts[k]; d.ellipse([x-13,y-13,x+13,y+13], fill=(255,205,110,255))
        hx, hy = pts[-1]
        d.polygon([(hx,hy-46),(hx+92,hy),(hx,hy+46),(hx+30,hy)], fill=(240,245,255,255))
        d.ellipse([hx+38,hy-14,hx+58,hy+6], fill=(30,20,70,255))
        d.polygon([(hx-6,hy-40),(hx-40,hy-105),(hx+38,hy-52)], fill=(255,150,200,230))
        vx, vy = pts[30]
        vesper(d, vx, vy+18, 330, "raise", gt); orb(d, 130, 330, 42, gt)
        caption(d, "RIDING THE COMET SERPENT", 96, 38)
    elif i == 5:  # crystal forest
        for (x,w,h,c,l) in [(70,120,700,(60,230,190),-20),(185,90,500,(150,140,255),-8),
                            (650,130,760,(240,130,220),20),(540,90,520,(90,220,255),8),(300,70,380,(255,205,110),0)]:
            crystal(d, x, 1150, w, h, c, l)
        paste_glow(img, glow_layer(lambda g: sigil(g, 360, 330, 120, -gt*0.45)), 14)
        d = ImageDraw.Draw(img, "RGBA"); ground(d, 1105, (12,34,44))
        for x in (130, 250, 480, 600):  # glowing mushrooms
            d.rectangle([x-7, 1085, x+7, 1135], fill=(240,240,220,255))
            d.pieslice([x-42,1045,x+42,1125], 180, 360, fill=(255,120,190,255))
            d.ellipse([x-16,1062,x-4,1074], fill=(255,255,255,230))
        vesper(d, 360, 1200, 500, "stand", gt); orb(d, 560, 700, 44, gt)
        caption(d, "THE FOREST OF FALLEN STARS", 92, 36)
    elif i == 6:  # eclipse portal
        paste_glow(img, glow_layer(lambda g: (g.ellipse([110,230,610,730], outline=(255,180,90,255), width=26),
                                              sigil(g, 360, 480, 300, gt*0.35))), 22)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([175,295,545,665], fill=(16,10,44,255))
        d.ellipse([175,295,545,665], outline=(255,230,180,255), width=6)
        for k in range(26):
            a = k/26*2*math.pi + gt*0.3; r = 205+34*math.sin(k*2.7)
            x, y = 360+r*math.cos(a), 480+r*math.sin(a)
            d.ellipse([x-6,y-6,x+6,y+6], fill=(170,250,255,255))
        ground(d, 1110); chrome_pyramid(d, 105, 1120, 190, 300); chrome_pyramid(d, 618, 1120, 190, 300)
        vesper(d, 360, 1210, 540, "raise", gt); orb(d, 565, 800, 40, gt)
        caption(d, "WHEN THE ECLIPSE OPENS", 96, 40)
    else:  # finale hero return
        ringed_planet(d, 560, 285, 105, (255,170,140), (255,225,180))
        paste_glow(img, glow_layer(lambda g: sigil(g, 320, 580, 300, -gt*0.3)), 20)
        d = ImageDraw.Draw(img, "RGBA"); ground(d, 1125, (44,20,52))
        crystal(d, 78, 1150, 84, 400, (90,220,255), -16); crystal(d, 648, 1150, 84, 400, (240,130,220), 16)
        vesper(d, 320, 1220, 790, "raise", gt); orb(d, 575, 745, 50, gt)
        caption(d, "VESPER RETURNS", 88, 62); caption(d, "the pilot begins", 162, 36, (170,240,255))
    # drifting sparkles + vignette-ish top/bottom shade
    rng = random.Random(99)
    for _ in range(70):
        x = rng.uniform(0, W); y = (rng.uniform(0, H) - gt*26) % H
        s = rng.uniform(1.5, 4)
        d.ellipse([x-s, y-s, x+s, y+s], fill=(255, 240, 200, 170))
    if zoom != 1.0:
        nw, nh = int(W*zoom), int(H*zoom)
        img = img.resize((nw, nh), Image.BILINEAR).crop(
            ((nw-W)//2, (nh-H)//2, (nw-W)//2+W, (nh-H)//2+H))
    return img.convert("RGB")

# ---------- original synth score ----------
def score(path):
    sr = 44100; n = sr*DUR; t = np.arange(n)/sr
    out = np.zeros(n)
    chords = [[110.00,164.81,261.63,329.63,493.88],   # Am9
              [87.31,174.61,220.00,329.63,392.00],    # Fmaj9-ish
              [130.81,196.00,261.63,329.63,587.33],   # Cmaj9
              [98.00,196.00,246.94,329.63,440.00]]    # G6
    for ci in range(10):
        start = ci*4.0; chord = chords[ci % 4]
        seg = (t >= start) & (t < start+4.6)
        env = np.minimum(1, (t[seg]-start)/1.2) * np.exp(-(t[seg]-start)/3.4)
        for f in chord:
            out[seg] += 0.055*env*(np.sin(2*np.pi*f*t[seg]) + 0.35*np.sin(2*np.pi*f*2.003*t[seg]))
        for k in range(8):  # bell arpeggio
            bt = start + k*0.5; f = chord[1 + (k % 4)]*2
            m = (t >= bt) & (t < bt+1.4)
            out[m] += 0.045*np.exp(-(t[m]-bt)/0.45)*np.sin(2*np.pi*f*t[m])
    out *= np.minimum(1, t/1.5) * np.minimum(1, (DUR-t)/2.5)
    out = np.clip(out, -0.9, 0.9)
    stereo = np.stack([out, out*0.92], axis=1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((stereo*32767).astype(np.int16).tobytes())

def main():
    wav = os.path.join(HERE, "_score.wav"); score(wav)
    out = os.path.join(HERE, "video.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
         "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    per = DUR//8
    for frame in range(DUR*FPS):
        gt = frame/FPS; i = min(7, int(gt//per)); lt = gt - i*per
        img = paint(i, lt/per, gt)
        # gentle 0.35s crossfade into next scene
        if lt > per-0.35 and i < 7:
            nxt = paint(i+1, 0, gt)
            img = Image.blend(img, nxt, (lt-(per-0.35))/0.35)
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print(out)

if __name__ == "__main__":
    main()
