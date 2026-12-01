import os as _os, sys as _sys
_ENGINE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'engine')
_sys.path.insert(0, _ENGINE)
import skia, numpy as np, json, math, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
from mart import sparkle as _sp
from gnart import petals
from vart import *
from gart import face, mouth, blend
from gnart import globe
from art import stars
from script import SCENES

FPS = 30
DUR = json.load(open('vo/durs.json'))
FB = _os.path.join(_ENGINE, '..', 'assets', 'fonts', 'Hind-Bold.ttf')

def build_timeline():
    tl = []
    for sid, lines in SCENES:
        # v2 pacing: voice starts on frame 1, tiny gaps; only the big moments get a breath
        lead = {'hook': 0.0}.get(sid, 0.05)
        gap = {'lesson': 0.15}.get(sid, 0.06)
        tail = {'outro': 0.5, 'lesson': 0.35, 'reveal': 0.7, 'saved': 0.3, 'hook': 0.1}.get(sid, 0.12)
        t = lead; L = []
        for i, item in enumerate(lines):
            txt = item[2] if len(item) > 2 else item[1]
            d = DUR[f'vo/{sid}_{i}.wav']; L.append((t, t + d, txt, f'vo/{sid}_{i}.wav')); t += d + gap
        tl.append((sid, t - gap + tail, L))
    return tl

def text_img(txt, size, font=FB, maxw=920, fill=(255, 255, 255, 255), stroke=(20, 12, 6, 255), sw=6, box=False):
    f = ImageFont.truetype(font, size, layout_engine=ImageFont.Layout.RAQM)
    words = txt.split(' '); lines = []; cur = ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if f.getlength(test) > maxw and cur: lines.append(cur); cur = w
        else: cur = test
    lines.append(cur)
    lh = int(size * 1.4); wmax = int(max(f.getlength(l) for l in lines)) + sw * 2 + 10
    pad = 34 if box else 12
    img = Image.new('RGBA', (wmax + pad * 2, lh * len(lines) + pad * 2 - int(size * .15)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if box: d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=30, fill=(15, 10, 6, 175))
    for i, l in enumerate(lines):
        d.text((pad + (wmax - f.getlength(l)) / 2, pad + i * lh - int(size * .1)), l, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return skia.Image.fromarray(np.ascontiguousarray(np.array(img)), colorType=skia.kRGBA_8888_ColorType)

_cache = {}
def T(key, *a, **k):
    if key not in _cache: _cache[key] = text_img(*a, **k)
    return _cache[key]

def draw_img(c, img, cx, cy, alpha=1.0, scale=1.0):
    p = skia.Paint(AntiAlias=True); p.setAlphaf(clamp(alpha))
    w, h = img.width() * scale, img.height() * scale
    c.drawImageRect(img, skia.Rect.MakeXYWH(cx - w / 2, cy - h / 2, w, h), skia.SamplingOptions(skia.FilterMode.kLinear), p)

def subtitle(c, L, t):
    idx = None
    for i, it in enumerate(L):
        if t >= it[0] - 0.05: idx = i
    if idx is None: return
    a, b, txt, _ = L[idx]
    end = L[idx + 1][0] - 0.05 if idx + 1 < len(L) else b + 0.3
    if t > end: return
    img = T(('sub', txt), txt, 58, box=True, sw=0)
    k = clamp((t - a + 0.05) / 0.1)
    draw_img(c, img, W / 2, 1440, min(k, clamp((end - t) / 0.06) if idx + 1 == len(L) else 1), 0.94 + 0.06 * ease(k))

def lt(L, i, t): return clamp((t - L[i][0]) / (L[i][1] - L[i][0]))
def sp(L, i, t): return L[i][0] <= t <= L[i][1]
def after(L, i, t, d=0): return t >= L[i][0] + d

def zoom(c, cx, cy, z):
    c.translate(W / 2, 760); c.scale(z, z); c.translate(-cx, -cy)

from gart import nose
from art import moon
def monkey_face(c, cx, cy, r, fur, fc, eyes='open', look=(0, 0), talk=False, t=0.0, old=False, smile=True, blink_off=0.0):
    for sx in (-1, 1):
        c.drawCircle(cx + sx * r * .98, cy - r * .02, r * .3, P(C(fur))); c.drawCircle(cx + sx * r * .98, cy - r * .02, r * .17, P(C(fc)))
    c.drawCircle(cx, cy, r, P(C(fur)))
    c.drawOval(skia.Rect(cx - r * .78, cy - r * .62, cx + r * .78, cy + r * .9), P(C(fc)))
    # brow ridge
    br = skia.Path(); br.moveTo(cx - r * .7, cy - r * .3); br.quadTo(cx - r * .35, cy - r * .62, cx, cy - r * .36)
    br.quadTo(cx + r * .35, cy - r * .62, cx + r * .7, cy - r * .3); br.quadTo(cx, cy - r * .5, cx - r * .7, cy - r * .3)
    c.drawPath(br, P(C('#EEEEEE' if old else blend(fur, '#3A1A08', .35))))
    ey = cy - r * .16; lx, ly = look
    bl = ((t + blink_off) % 3.7) < 0.12
    for sx in (-1, 1):
        ex = cx + sx * r * .33
        if eyes == 'closed' or bl:
            c.drawArc(skia.Rect(ex - r * .15, ey - r * .1, ex + r * .15, ey + r * .1), 10, 160, False, P(C('#3A1A08'), max(3, r * .05)))
        else:
            er = r * .15; hh = .55 if eyes == 'half' else 1.0
            c.drawOval(skia.Rect(ex - er, ey - er * 1.1 * hh, ex + er, ey + er * 1.1), P(C('#FFFFFF')))
            c.drawCircle(ex + lx * er * .35, ey + ly * er * .3 + (er * .3 if eyes == 'half' else 0), er * .6, P(C('#2B1A0E')))
            c.drawCircle(ex + lx * er * .35 + er * .2, ey + ly * er * .3 - er * .2, er * .18, P(C('#FFFFFF')))
            if eyes == 'half':
                c.drawLine(ex - er * 1.05, ey - er * .55, ex + er * 1.05, ey - er * .55, P(C(fc), er * .9))
    # muzzle (strong jaw = "hanu")
    mz = skia.Rect(cx - r * .58, cy + r * .08, cx + r * .58, cy + r * .95)
    c.drawOval(mz, P(C(blend(fc, '#FFFFFF', .25))))
    c.drawCircle(cx - r * .1, cy + r * .3, r * .05, P(C('#5A2A10'))); c.drawCircle(cx + r * .1, cy + r * .3, r * .05, P(C('#5A2A10')))
    my = cy + r * .58
    if talk:
        o = abs(math.sin(t * 12)) * .8 + .2
        c.drawOval(skia.Rect(cx - r * .2, my - r * .04, cx + r * .2, my + r * .06 + r * .2 * o), P(C('#6A2414')))
    elif smile:
        c.drawArc(skia.Rect(cx - r * .32, my - r * .2, cx + r * .32, my + r * .14), 20, 140, False, P(C('#6A2414'), max(3, r * .05)))
    else:
        c.drawLine(cx - r * .2, my, cx + r * .2, my, P(C('#6A2414'), max(3, r * .05)))
    if old:
        bd = skia.Path(); bd.moveTo(cx - r * .5, cy + r * .75); bd.quadTo(cx, cy + r * 1.35, cx + r * .5, cy + r * .75); bd.quadTo(cx, cy + r * .98, cx - r * .5, cy + r * .75)
        c.drawPath(bd, P(C('#F2F2F2')))

def tail_path(x0, y0, pts):
    p = skia.Path(); p.moveTo(x0, y0)
    for a in pts: p.cubicTo(*a)
    return p

GROUND = 1335
HFUR = '#E2632B'       # Hanuman ji (sindoor-orange)
HFACE = '#F6B27A'
SSKIN = '#F5B04E'      # Surya Dev (golden)
import random

def sky_bg(c, t, mood='day', scroll=0.0, clouds=True):
    """open sky above a cloud floor. mood: dawn / day / dusk / divine. scroll = px/s the clouds move left (= we travel right)."""
    cols = {'dawn': ('#F7A35C', '#FFE0B2'), 'day': ('#4FA8EE', '#FFF1C9'), 'dusk': ('#B5487A', '#FFB36B'), 'divine': ('#FFB74D', '#FFF8E1')}
    if isinstance(mood, tuple):   # (mood1, mood2, k) blend
        m1, m2, k = mood
        top = mixc(cols[m1][0], cols[m2][0], k); bot = mixc(cols[m1][1], cols[m2][1], k)
    else:
        top, bot = C(cols[mood][0]), C(cols[mood][1])
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, 1400)], [top, bot])))
    if not clouds: return
    for i, (cx, cy, s) in enumerate([(150, 330, 1.0), (760, 470, .8), (430, 640, .7), (980, 260, .6), (260, 900, .9), (840, 1000, .75)]):
        x = (cx - t * scroll * (0.4 + 0.12 * i)) % 1400 - 160
        cloud(c, x, cy, s, '#FFFFFF', 190)

def cloud_floor(c, t, scroll=0.0, tint='#FFFFFF', y0=1340):
    rnd = random.Random(3)
    for row, (yy, rr, a) in enumerate([(y0, 95, 235), (y0 + 120, 120, 245), (y0 + 290, 150, 255)]):
        off = (t * scroll * (0.8 + 0.35 * row)) % 260
        for k in range(-1, 7):
            x = k * 260 - off + (row * 90)
            c.drawCircle(x, yy + 20 * math.sin(k * 1.7 + row), rr, P(mixc('#FFFFFF', tint, 0.25 + 0.1 * row, a)))
            c.drawCircle(x + 130, yy + 40, rr * .8, P(mixc('#FFFFFF', tint, 0.3 + 0.1 * row, a)))
    c.drawRect(skia.Rect(0, y0 + 300, W, H), P(mixc('#FFFFFF', tint, 0.5)))

def speed_lines(c, t, a=1.0, n=14, y0=250, y1=1300, dirx=-1, speed=1800, seed=2):
    if a <= 0: return
    rnd = random.Random(seed)
    for i in range(n):
        y = rnd.uniform(y0, y1); L = rnd.uniform(120, 300); ph = rnd.uniform(0, 2000)
        x = (ph + t * speed) % (W + 600) - 300
        if dirx < 0: x = W - x
        c.drawLine(x, y, x - dirx * L, y, P(C('#FFFFFF', int(150 * a)), 6))

def hanuman(c, x, gy, s=1.0, t=0.0, aura=0.0, talk=False, look=(0, 0), arms='bless', blink_off=2.0, walk=0.0, facing=1):
    """Shri Hanuman ji, front view, ~1260 tall at s=1 (mukut top ~gy-1260). Sindoor-orange body, red dhoti with gold
    border, yellow angavastra, janeu, gold mukut + kundal, gada. arms: bless (abhaya + gada) / namaste / book (pothi)."""
    c.save(); c.translate(x, gy); c.scale(s * facing, s)
    if aura > 0:
        for kk in range(5): c.drawCircle(0, -1020, 150 + kk * 55, P(C('#FFE082', int(55 * aura))))
        c.drawCircle(0, -1020, 160, P(C('#FFD54F', int(170 * aura)), 10))
    sw = math.sin(t * 2) * 15
    tl = skia.Path(); tl.moveTo(60, -520); tl.cubicTo(260, -500, 330 + sw, -760, 260 + sw, -950)
    tl.cubicTo(230 + sw, -1040, 320 + sw, -1080, 340 + sw, -1010)
    c.drawPath(tl, P(C(blend(HFUR, '#7A2A08', .3)), 44)); c.drawPath(tl, P(C(HFUR), 34))
    if arms not in ('bless', 'lift'):   # gada carried on his back, head above his left shoulder
        c.save(); c.translate(0, -700); c.rotate(28); gada(c, 0, -420, 330, 1.35); c.restore()
    for i, lx in enumerate((-55, 55)):
        st = math.sin(t * 7 + i * math.pi) * walk
        c.drawLine(lx, -220, lx * 1.2 + st * 40, -20 - max(0, st) * 40, P(C(HFUR), 50))
        fx_, fy_ = lx * 1.2 + st * 40, -20 - max(0, st) * 40
        c.drawOval(skia.Rect(fx_ - 42, fy_ - 10, fx_ + 42, fy_ + 26), P(C(HFACE)))
        c.drawLine(fx_ - 22, fy_ - 40, fx_ + 22, fy_ - 40, P(C('#FFC107'), 8))
    dh = skia.Path(); dh.moveTo(-150, -580); dh.lineTo(150, -580); dh.lineTo(190, -220); dh.quadTo(0, -190, -190, -220); dh.close()
    c.drawPath(dh, P(C('#D32F2F')))
    c.drawLine(-188, -222, 188, -222, P(C('#FFC107'), 14)); c.drawLine(0, -575, 0, -210, P(C('#FFC107'), 10))
    c.drawRect(skia.Rect(-158, -600, 158, -560), P(C('#FFC107')))
    tp = skia.Path(); tp.moveTo(-170, -890); tp.quadTo(0, -930, 170, -890); tp.lineTo(140, -585); tp.lineTo(-140, -585); tp.close()
    c.drawPath(tp, P(C(HFUR)))
    mp = P(C(blend(HFUR, '#6A2008', .4)), 5)
    c.drawArc(skia.Rect(-120, -870, 0, -760), 20, 140, False, mp); c.drawArc(skia.Rect(0, -870, 120, -760), 20, 140, False, mp)
    for yy in (-720, -680, -640): c.drawLine(-28, yy, -10, yy, mp); c.drawLine(10, yy, 28, yy, mp)
    c.drawLine(-120, -880, 110, -600, P(C('#FFFFFF'), 7))
    an = skia.Path(); an.moveTo(-175, -880); an.quadTo(0, -800, 175, -880); an.lineTo(175, -850); an.quadTo(0, -770, -175, -850); an.close()
    c.drawPath(an, P(C('#FFB300')))
    c.drawLine(172, -860, 205, -640, P(C('#FFB300'), 26)); c.drawLine(-172, -860, -205, -640, P(C('#FFB300'), 26))
    c.drawArc(skia.Rect(-80, -960, 80, -840), 20, 140, False, P(C('#FFC107'), 9))
    for i in range(7):
        a = math.radians(30 + i * 20); c.drawCircle(math.cos(a) * 80, -900 + math.sin(a) * 60, 7, P(C('#E53935')))
    ap = P(C(HFUR), 52)
    if arms == 'namaste':
        for sx in (-1, 1):
            c.drawLine(sx * 165, -870, sx * 195, -700, ap); c.drawLine(sx * 195, -700, sx * 35, -745, ap)
            c.drawLine(sx * 170, -800, sx * 205, -795, P(C('#FFC107'), 14))
        pm = skia.Path(); pm.moveTo(0, -880); pm.quadTo(48, -800, 34, -725); pm.lineTo(-34, -725); pm.quadTo(-48, -800, 0, -880); pm.close()
        c.drawPath(pm, P(C(HFACE))); c.drawLine(0, -868, 0, -728, P(C(blend(HFACE, '#7A3A10', .4)), 4))
    elif arms == 'book':
        for sx in (-1, 1):
            c.drawLine(sx * 165, -870, sx * 205, -700, ap); c.drawLine(sx * 205, -700, sx * 120, -655, ap)
            c.drawLine(sx * 178, -800, sx * 212, -795, P(C('#FFC107'), 14))
        bk = skia.RRect.MakeRectXY(skia.Rect(-175, -700, 175, -600), 14, 14)
        c.drawRRect(bk, P(C('#F0D08A'))); c.drawRRect(bk, P(C('#8D5A1C'), 6))
        for yy in (-675, -650, -625): c.drawLine(-140, yy, 140, yy, P(C('#8D5A1C', 160), 4))
        for xx in (-90, 90): c.drawCircle(xx, -650, 7, P(C('#B71C1C')))
        for sx in (-1, 1): c.drawCircle(sx * 125, -650, 30, P(C(HFACE)))
    elif arms == 'lift':   # gada in the left hand, right hand raised high (carries the mountain)
        c.drawLine(-165, -870, -245, -730, ap); c.drawLine(-245, -730, -250, -610, ap)
        c.drawLine(-195, -795, -222, -790, P(C('#FFC107'), 14))
        gada(c, -255, -930, -480, 1.45)
        c.drawCircle(-250, -605, 32, P(C(HFACE)))
        c.drawLine(165, -870, 295, -1090, ap); c.drawLine(295, -1090, 258, -1370, ap)
        c.drawLine(268, -1040, 305, -1022, P(C('#FFC107'), 14))
        c.drawCircle(256, -1392, 38, P(C(HFACE)))
    else:
        c.drawLine(-165, -870, -250, -730, ap); c.drawLine(-250, -730, -230, -860, ap)
        c.drawLine(-225, -805, -205, -805, P(C('#FFC107'), 14))
        palm = skia.RRect.MakeRectXY(skia.Rect(-268, -945, -196, -855), 30, 30); c.drawRRect(palm, P(C(HFACE)))
        for i in range(4): c.drawLine(-258 + i * 18, -940, -258 + i * 18, -965 + abs(i - 1.5) * 6, P(C(HFACE), 15))
        c.drawCircle(-232, -895, 9, P(C('#E53935')))
        c.drawLine(165, -870, 245, -730, ap); c.drawLine(245, -730, 250, -610, ap)
        c.drawLine(195, -795, 222, -790, P(C('#FFC107'), 14))
        gada(c, 255, -930, -480, 1.45)
        c.drawCircle(250, -605, 32, P(C(HFACE)))
    c.drawRect(skia.Rect(-45, -960, 45, -900), P(C(HFUR)))
    monkey_face(c, 0, -1030, 115, HFUR, HFACE, 'open', (look[0] * facing, look[1]), talk, t, blink_off=blink_off)
    tk = skia.Path(); tk.moveTo(-14, -1085); tk.lineTo(0, -1140); tk.lineTo(14, -1085); tk.close()
    c.drawPath(tk, P(C('#D50000')))
    for sx in (-1, 1): c.drawCircle(sx * 115, -985, 14, P(C('#FFC107')))
    cy = -1030
    cr = skia.Path(); cr.moveTo(-95, cy - 80); cr.lineTo(-80, cy - 190); cr.lineTo(-40, cy - 160); cr.lineTo(0, cy - 250); cr.lineTo(40, cy - 160)
    cr.lineTo(80, cy - 190); cr.lineTo(95, cy - 80); cr.close()
    c.drawPath(cr, P(C('#FFC107'))); c.drawPath(cr, P(C('#B8860B'), 4))
    c.drawRect(skia.Rect(-100, cy - 112, 100, cy - 80), P(C('#E0A800')))
    c.drawCircle(0, cy - 150, 16, P(C('#E53935'))); c.drawCircle(-55, cy - 96, 9, P(C('#1E88E5'))); c.drawCircle(55, cy - 96, 9, P(C('#1E88E5')))
    c.restore()

def qmarks(c, t, d=0.0, pos=((930, 760), (150, 640))):
    q = T('q', '?', 220, fill=(255, 214, 64, 255), stroke=(80, 40, 0, 255), sw=10)
    a = ease((t - d) / .25)
    draw_img(c, q, pos[0][0], pos[0][1] + math.sin(t * 5) * 12, a, 0.75 + 0.25 * a)
    draw_img(c, q, pos[1][0], pos[1][1] + math.sin(t * 5 + 1) * 12, a, 0.6 + 0.2 * a)

def label(c, key, txt, t, size=120, fill=(255, 240, 200, 255), stroke=(120, 50, 0, 255), y=200):
    a = ease((t + .1) / .2)
    draw_img(c, T(key, txt, size, fill=fill, stroke=stroke, sw=11), W / 2, y, a, 0.85 + .15 * a)

def arrow(c, x0, x1, y, a=1.0, col='#FFFFFF'):
    if a <= 0: return
    p = P(C(col, int(255 * a)), 18); p.setPathEffect(skia.DashPathEffect.Make([40, 26], 0))
    c.drawLine(x0, y, x1 - 40, y, p)
    hd = skia.Path(); hd.moveTo(x1 + 20, y); hd.lineTo(x1 - 50, y - 45); hd.lineTo(x1 - 50, y + 45); hd.close()
    c.drawPath(hd, P(C(col, int(255 * a))))
def icon(c, kind, x, y, col='#FFFFFF'):
    p = P(C(col))
    if kind == 'like':
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 26, y - 6, x + 14, y + 30), 8, 8), p)
        c.drawRect(skia.Rect(x - 40, y - 4, x - 30, y + 30), p)
        th = skia.Path(); th.moveTo(x - 22, y - 4); th.lineTo(x - 6, y - 34); th.quadTo(x + 6, y - 36, x + 4, y - 20); th.lineTo(x, y - 6); th.close()
        c.drawPath(th, p)
    elif kind == 'share':
        ar = skia.Path(); ar.moveTo(x - 34, y + 26); ar.quadTo(x - 30, y - 12, x + 6, y - 12); ar.lineTo(x + 6, y - 30); ar.lineTo(x + 38, y - 2)
        ar.lineTo(x + 6, y + 26); ar.lineTo(x + 6, y + 8); ar.quadTo(x - 18, y + 6, x - 34, y + 26); ar.close()
        c.drawPath(ar, p)
    else:
        bl = skia.Path(); bl.moveTo(x - 28, y + 18); bl.quadTo(x - 22, y + 8, x - 22, y - 8); bl.quadTo(x - 20, y - 32, x, y - 32)
        bl.quadTo(x + 20, y - 32, x + 22, y - 8); bl.quadTo(x + 22, y + 8, x + 28, y + 18); bl.close()
        c.drawPath(bl, p); c.drawCircle(x, y + 26, 8, p); c.drawCircle(x, y - 36, 5, p)
def calm_face(c, cx, cy, r, skin, mood='calm', talk=False, t=0.0, look=0.0, tilak='#C62828', closed=False):
    c.drawCircle(cx, cy, r, P(C(skin)))
    c.drawCircle(cx - r * .95, cy + 5, r * .2, P(C(skin))); c.drawCircle(cx + r * .95, cy + 5, r * .2, P(C(skin)))
    ey = cy - r * .1
    for ex in (cx - r * .36, cx + r * .36):
        if closed:
            c.drawArc(skia.Rect(ex - r * .19, ey - r * .1, ex + r * .19, ey + r * .1), 15, 150, False, P(C('#2B1A0E'), 5)); continue
        e = skia.Path(); e.moveTo(ex - r * .19, ey); e.quadTo(ex, ey - r * .15, ex + r * .19, ey); e.quadTo(ex, ey + r * .1, ex - r * .19, ey)
        c.drawPath(e, P(C('#FFFFFF')))
        c.save(); c.clipPath(e, skia.ClipOp.kIntersect, True)
        c.drawCircle(ex + look * r * .07, ey - r * .015, r * .085, P(C('#2B1A0E')))
        c.restore()
        lid = skia.Path(); lid.moveTo(ex - r * .21, ey + 1); lid.quadTo(ex, ey - r * .17, ex + r * .21, ey + 1)
        c.drawPath(lid, P(C('#2B1A0E'), 4))
    by = ey - r * .27; bp = P(C('#2B1A0E'), 5)
    for sx in (-1, 1):
        o, i_ = cx + sx * r * .56, cx + sx * r * .16
        if mood == 'stern': c.drawLine(o, by - 8, i_, by + 6, bp)
        elif mood == 'sad': c.drawLine(o, by + 4, i_, by - 8, bp)
        else:
            bp2 = skia.Path(); bp2.moveTo(o, by + 2); bp2.quadTo((o + i_) / 2, by - 8, i_, by); c.drawPath(bp2, bp)
    c.drawPath(nose(cx, cy, r), P(C('#000000', 45), 4))
    mouth(c, cx, cy + r * .42, r, {'calm': 'happy', 'stern': 'neutral', 'sad': 'sad'}[mood], talk, t)
    if tilak: c.drawOval(skia.Rect(cx - 5, cy - r * .62, cx + 5, cy - r * .36), P(C(tilak)))

def crown(c, cy, w=60, h=95, col='#E0B44A', gem='#E53935'):
    cr = skia.Path(); cr.moveTo(-w, cy - 50); cr.lineTo(-w * .7, cy - 50 - h * .6); cr.lineTo(-w * .3, cy - 50 - h * .35)
    cr.lineTo(0, cy - 50 - h); cr.lineTo(w * .3, cy - 50 - h * .35); cr.lineTo(w * .7, cy - 50 - h * .6); cr.lineTo(w, cy - 50); cr.close()
    c.drawPath(cr, P(C(col))); c.drawPath(cr, P(C('#8A5A10'), 3))
    c.drawRect(skia.Rect(-w - 4, cy - 62, w + 4, cy - 44), P(C(col)))
    c.drawCircle(0, cy - 50 - h * .45, 10, P(C(gem)))
def grade(c):
    """devotional look (30 Nov 2026): slight warm tint + dark-amber vignette, so scenes read as katha, not a kids' cartoon."""
    c.drawRect(skia.Rect(0, 0, W, H), P(C('#FF8A00', 16)))
    vg = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, 820), 1250,
                    [C('#120600', 0), C('#120600', 0), C('#120600', 160)], [0.0, 0.55, 1.0]))
    c.drawRect(skia.Rect(0, 0, W, H), vg)

# ================= story 13: Sanjeevani (Hanuman ji lifts the whole mountain) =================
from sart import light_rays

def lift_hand(x, gy, s, facing=1): return x + 256 * s * facing, gy - 1392 * s

def grad_bg(c, top, mid, bot, horizon=1920):
    top, mid, bot = [C(v) if isinstance(v, str) else v for v in (top, mid, bot)]
    p = skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, horizon)], [top, mid, bot], [0.0, 0.55, 1.0]))
    c.drawRect(skia.Rect(0, 0, W, H), p)

STAR_PTS = [(random.Random(i * 7 + 1).uniform(0, W), random.Random(i * 13 + 5).uniform(0, 900), random.Random(i).uniform(2, 4.5)) for i in range(60)]
def twinkle(c, t, a=1.0, ymax=900):
    for i, (x, y, r) in enumerate(STAR_PTS):
        if y > ymax: continue
        tw = 0.5 + 0.5 * math.sin(t * 2.3 + i)
        c.drawCircle(x, y, r, P(C('#FFFFFF', int(170 * a * (0.4 + 0.6 * tw)))))

def snow_peaks(c, y0=1240, col='#C9D3F0', shade='#7E86B8'):
    for (px, h, w) in [(-60, 420, 380), (250, 330, 300), (560, 470, 420), (900, 380, 360), (1180, 300, 320)]:
        p = skia.Path(); p.moveTo(px - w, y0); p.lineTo(px, y0 - h); p.lineTo(px + w, y0); p.close()
        c.drawPath(p, P(C(shade)))
        cap = skia.Path(); cap.moveTo(px - w * .32, y0 - h * .68); cap.lineTo(px, y0 - h); cap.lineTo(px + w * .32, y0 - h * .68)
        cap.lineTo(px + w * .12, y0 - h * .74); cap.lineTo(px - w * .05, y0 - h * .66); cap.lineTo(px - w * .18, y0 - h * .73); cap.close()
        c.drawPath(cap, P(C(col)))

def himalaya_bg(c, t, dawn=0.0):
    grad_bg(c, '#120E3A', mixc('#2E2466', '#7A3A7A', dawn), mixc('#4A3A80', '#FF9E57', dawn), 1300)
    twinkle(c, t, 1 - dawn)
    moon(c, 860, 260, 60, 1 - 0.6 * dawn)
    snow_peaks(c)
    c.drawRect(skia.Rect(0, 1235, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1235), skia.Point(0, H)], [C('#3A3E6A'), C('#151730')])))
    if dawn > 0:
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(140, 1250), 900,
                   [C('#FFB347', int(150 * dawn)), C('#FF7A1A', 0)])))

def war_bg(c, t, glow=0.0):
    grad_bg(c, '#140A2A', '#3A1238', '#6A2030', 1250)
    twinkle(c, t, 0.8, 700)
    for i, px in enumerate((90, 330, 760, 990)):   # distant camp torches
        fl = 1 + 0.15 * math.sin(t * 11 + i * 2)
        c.drawCircle(px, 1150, 40 * fl, P(C('#FF9800', 60))); c.drawCircle(px, 1150, 10 * fl, P(C('#FFD54F')))
        c.drawLine(px, 1160, px, 1250, P(C('#2A1208'), 8))
    c.drawRect(skia.Rect(0, 1245, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1245), skia.Point(0, H)], [C('#4A2218'), C('#1C0A08')])))
    if glow > 0:
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, 900), 900,
                   [C('#FFB347', int(160 * glow)), C('#FF7A1A', 0)])))

def flight_bg(c, t, scroll=0.0):
    grad_bg(c, '#4A2486', '#B5487A', '#FFB36B', 1500)
    twinkle(c, t, 0.6, 500)
    for i, (cx, cy, s) in enumerate([(150, 330, 1.0), (760, 470, .8), (430, 640, .7), (980, 260, .6), (260, 900, .9), (840, 1000, .75), (600, 1250, .9)]):
        x = (cx - t * scroll * (0.4 + 0.12 * i)) % 1400 - 160
        cloud(c, x, cy, s, '#FFD9C0', 150)

def dawn_bg(c, t, k=1.0):
    grad_bg(c, '#3A1E6E', '#C2547A', '#FFC27A', 1300)
    sy = 1250 - 120 * k
    c.drawCircle(W / 2, sy, 420, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, sy), 420, [C('#FFF3B0', 220), C('#FFF3B0', 0)])))
    c.drawCircle(W / 2, sy, 120, P(C('#FFD54F')))
    c.drawRect(skia.Rect(0, 1240, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1240), skia.Point(0, H)], [C('#6A3A28'), C('#2A140C')])))

# ---------- the mountain (Dronagiri peak with sanjeevani herbs) ----------
def _mpath():
    p = skia.Path(); p.moveTo(-450, 0)
    p.lineTo(-380, -160); p.lineTo(-300, -300); p.lineTo(-220, -240); p.lineTo(-140, -360); p.lineTo(-60, -470)
    p.lineTo(0, -560); p.lineTo(70, -470); p.lineTo(130, -400); p.lineTo(200, -460); p.lineTo(280, -330); p.lineTo(370, -170); p.lineTo(450, 0)
    p.close(); return p
MPATH = _mpath()
def _herb_pts():
    rnd = random.Random(11); pts = []
    while len(pts) < 46:
        x, y = rnd.uniform(-420, 420), rnd.uniform(-500, -20)
        if MPATH.contains(x, y - 30) and MPATH.contains(x, y + 20): pts.append((x, y, rnd.uniform(0, 6.3), rnd.choice(['#E6FF8A', '#FFE082', '#A7FFEB', '#FFF59D'])))
    return pts
HERBS = _herb_pts()
TREES = [(-330, -150), (-250, -120), (-180, -230), (-100, -300), (60, -330), (140, -250), (230, -280), (300, -150), (-40, -150), (90, -110), (-350, -50), (360, -60)]

def mountain(c, x, by, s=1.0, t=0.0, glow=1.0, roots=True, herbs=1.0):
    """Dronagiri peak. (x, by) = middle of its base; ~900*s wide, ~560*s tall (+150*s torn rock below if roots)."""
    c.save(); c.translate(x, by); c.scale(s, s)
    if glow > 0:
        c.drawCircle(0, -260, 720, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, -260), 720,
                     [C('#D8FFB0', int(150 * glow)), C('#FFE082', int(60 * glow)), C('#FFE082', 0)], [0, 0.5, 1])))
    if roots:
        u = skia.Path(); u.moveTo(-440, -10); u.lineTo(-360, 35); u.lineTo(-260, 40); u.lineTo(-180, 70); u.lineTo(-80, 60); u.lineTo(0, 90)
        u.lineTo(90, 65); u.lineTo(180, 72); u.lineTo(270, 40); u.lineTo(360, 30); u.lineTo(440, -10); u.close()
        c.drawPath(u, P(C('#5D4037')))
        for k in range(9):
            rx = -340 + k * 85
            rp = skia.Path(); rp.moveTo(rx, 40); rp.quadTo(rx + 15 * math.sin(k), 70 + 8 * (k % 3), rx - 8, 95 + 12 * (k % 2))
            c.drawPath(rp, P(C('#3E2A1E'), 7))
        for k in range(6): c.drawCircle(-300 + k * 120, 40 + 15 * (k % 2), 22, P(C('#795548')))
    c.drawPath(MPATH, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, -560), skia.Point(0, 0)], [C('#6F8F5A'), C('#2F4A2A')])))
    # rocky faces
    for (a, b, d) in [((-140, -360), (-60, -120), (-200, -100)), ((70, -470), (160, -200), (40, -160)), ((280, -330), (330, -90), (220, -120))]:
        f = skia.Path(); f.moveTo(*a); f.lineTo(*b); f.lineTo(*d); f.close(); c.drawPath(f, P(C('#000000', 45)))
    # snow cap
    sc = skia.Path(); sc.moveTo(-90, -440); sc.lineTo(0, -560); sc.lineTo(70, -470); sc.lineTo(40, -450); sc.lineTo(10, -480); sc.lineTo(-30, -445); sc.lineTo(-60, -470); sc.close()
    c.drawPath(sc, P(C('#F1F4FF')))
    for (tx, ty) in TREES:
        tp = skia.Path(); tp.moveTo(tx - 22, ty + 20); tp.lineTo(tx, ty - 40); tp.lineTo(tx + 22, ty + 20); tp.close(); c.drawPath(tp, P(C('#1E3A1E')))
    if herbs > 0:
        for (hx, hy, ph, col) in HERBS:
            tw = 0.55 + 0.45 * math.sin(t * 4 + ph)
            c.drawCircle(hx, hy, 26 * tw, P(C(col, int(70 * herbs))))
            c.drawCircle(hx, hy, 9 + 3 * tw, P(C(col, int(255 * herbs))))
            c.drawLine(hx, hy + 4, hx, hy + 22, P(C('#2E7D32', int(255 * herbs)), 4))
    c.restore()

def falling_rocks(c, x, y, t, a=1.0, s=1.0):
    if a <= 0: return
    rnd = random.Random(4)
    for i in range(12):
        ph = rnd.uniform(0, 1); dx = rnd.uniform(-380, 380) * s
        k = (t * 0.9 + ph) % 1
        c.drawCircle(x + dx, y + k * 600, rnd.uniform(8, 18) * s, P(C('#6D4C41', int(255 * a * (1 - k)))))

# ---------- people ----------
def prince(c, x, gy, s=1.0, t=0.0, skin='#F2C9A0', dhoti='#FFC107', sash='#D84315', mood='calm', closed=False, kneel=False,
           bow=True, talk=False, look=0.0, rot=0.0, aura=0.0):
    """Ram ji / Lakshman ji: crown, kundal, dhoti + angavastra, bow in the left hand. rot = degrees about the feet (-90 = lying, head left)."""
    c.save(); c.translate(x, gy); c.rotate(rot); c.scale(s, s)
    if kneel: c.translate(0, 200)
    cy = -700
    if aura > 0:
        for k in range(4): c.drawCircle(0, cy, 150 + k * 50, P(C('#FFE082', int(60 * aura))))
    if bow:   # bow (dhanush) held upright in the left hand
        bp = skia.Path(); bp.moveTo(-150, -900); bp.quadTo(-260, -520, -150, -150)
        c.drawPath(bp, P(C('#8D5A1C'), 16)); c.drawLine(-150, -900, -150, -150, P(C('#F5E6C8'), 3))
    if kneel:
        lg = skia.Path(); lg.addRRect(skia.RRect.MakeRectXY(skia.Rect(-120, -280, 170, -200), 40, 40)); c.drawPath(lg, P(C(dhoti)))
        c.drawRect(skia.Rect(-120, -215, 170, -200), P(C('#C8A24A')))
    else:
        dh = skia.Path(); dh.moveTo(-85, -430); dh.lineTo(85, -430); dh.lineTo(110, -30); dh.lineTo(-110, -30); dh.close()
        c.drawPath(dh, P(C(dhoti))); c.drawRect(skia.Rect(-110, -50, 110, -30), P(C('#C8A24A')))
        c.drawLine(0, -425, 0, -40, P(C('#C8A24A'), 8))
        for sx in (-1, 1): c.drawOval(skia.Rect(sx * 45 - 32, -34, sx * 45 + 32, 0), P(C(skin)))
    tor = skia.Path(); tor.moveTo(-100, -620); tor.quadTo(0, -645, 100, -620); tor.lineTo(85, -420); tor.lineTo(-85, -420); tor.close()
    c.drawPath(tor, P(C(skin)))
    c.drawRect(skia.Rect(-90, -440, 90, -410), P(C('#C8A24A')))
    sh = skia.Path(); sh.moveTo(-100, -620); sh.lineTo(-55, -625); sh.lineTo(85, -440); sh.lineTo(40, -430); sh.close()
    c.drawPath(sh, P(C(sash)))
    c.drawArc(skia.Rect(-62, -680, 62, -560), 20, 140, False, P(C('#FFC107'), 9))
    for i in range(9):
        a = math.pi * (0.15 + 0.7 * i / 8); c.drawCircle(math.cos(a) * 66, -640 + math.sin(a) * 78, 7, P(C('#FFE082')))
    ap = P(C(skin), 30)
    c.drawLine(-95, -605, -140, -470, ap); c.drawCircle(-148, -460, 22, P(C(skin)))   # left hand on the bow
    c.drawLine(95, -605, 120, -430, ap); c.drawCircle(122, -418, 20, P(C(skin)))
    for sx in (-1, 1): c.drawLine(sx * 112, -480, sx * 118, -462, P(C('#C8A24A'), 10))
    c.drawRect(skia.Rect(-24, -665, 24, -620), P(C(skin)))
    for sx in (-1, 1):   # long hair falling behind the ears onto the shoulders
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(min(sx * 62, sx * 98), cy - 40, max(sx * 62, sx * 98), cy + 110), 18, 18), P(C('#1A1020')))
    calm_face(c, 0, cy, 76, skin, mood, talk, t, look, tilak='#D50000', closed=closed)
    hp = skia.Path(); hp.moveTo(-78, cy - 5); hp.quadTo(-80, cy - 90, 0, cy - 84); hp.quadTo(80, cy - 90, 78, cy - 5); hp.quadTo(40, cy - 64, 0, cy - 58); hp.quadTo(-40, cy - 64, -78, cy - 5)
    c.drawPath(hp, P(C('#1A1020')))
    for sx in (-1, 1): c.drawCircle(sx * 78, cy + 22, 13, P(C('#FFC107')))
    crown(c, cy - 20, 62, 110)
    c.restore()

def sushen(c, x, gy, s=1.0, t=0.0, talk=False, point=1.0):
    """Sushen vaidya: elderly physician, saffron clothes, white beard + jata bun, tripund; points up-right."""
    skin = '#C98E64'
    c.save(); c.translate(x, gy); c.scale(s, s)
    dh = skia.Path(); dh.moveTo(-90, -440); dh.lineTo(90, -440); dh.lineTo(120, -30); dh.lineTo(-120, -30); dh.close()
    c.drawPath(dh, P(C('#E8891E'))); c.drawRect(skia.Rect(-120, -52, 120, -30), P(C('#8D3A10')))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 48 - 34, -34, sx * 48 + 34, 0), P(C(skin)))
    tor = skia.Path(); tor.moveTo(-108, -640); tor.quadTo(0, -665, 108, -640); tor.lineTo(92, -420); tor.lineTo(-92, -420); tor.close()
    c.drawPath(tor, P(C(skin)))
    sa = skia.Path(); sa.moveTo(-108, -640); sa.lineTo(-60, -645); sa.lineTo(92, -440); sa.lineTo(45, -425); sa.close(); c.drawPath(sa, P(C('#C2410C')))
    for i in range(11):   # rudraksha mala
        a = math.pi * (0.15 + 0.7 * i / 10); c.drawCircle(math.cos(a) * 64, -650 + math.sin(a) * 90, 8, P(C('#5D2E14')))
    ap = P(C(skin), 30)
    c.drawLine(-100, -620, -125, -440, ap); c.drawCircle(-127, -426, 21, P(C(skin)))
    ex, ey = lerp(125, 200, point), lerp(-440, -720, point)
    c.drawLine(100, -620, ex, ey, ap); c.drawCircle(ex, ey - 8, 21, P(C(skin)))
    c.drawLine(ex + 4, ey - 20, ex + 14, ey - 56, P(C(skin), 10))
    c.drawRect(skia.Rect(-24, -690, 24, -640), P(C(skin)))
    cy = -730
    calm_face(c, 0, cy, 78, skin, 'calm', False, t, 1.0, tilak=None)
    for k in range(3): c.drawLine(-34, cy - 58 + k * 10, 34, cy - 58 + k * 10, P(C('#F5F5F5'), 5))   # tripund
    c.drawCircle(0, cy - 48, 5, P(C('#D50000')))
    beard = skia.Path(); beard.moveTo(-70, cy + 10); beard.quadTo(-60, cy + 140, 0, cy + 160); beard.quadTo(60, cy + 140, 70, cy + 10)
    beard.quadTo(40, cy + 50, 0, cy + 48); beard.quadTo(-40, cy + 50, -70, cy + 10); c.drawPath(beard, P(C('#EDEDED')))
    mo = (abs(math.sin(t * 12)) * .8 + .2) if talk else 0.1
    c.drawOval(skia.Rect(-14, cy + 32, 14, cy + 38 + 18 * mo), P(C('#5A1E10')))
    c.drawArc(skia.Rect(-80, cy - 100, 80, cy - 10), 180, 180, False, P(C('#EDEDED'), 18))
    c.drawCircle(0, cy - 110, 40, P(C('#EDEDED')))
    c.restore()

def herb_sprig(c, x, y, s=1.0, t=0.0, glow=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawCircle(0, 0, 170, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, 0), 170, [C('#E6FF8A', int(200 * glow)), C('#E6FF8A', 0)])))
    c.drawLine(0, 90, 0, -80, P(C('#2E7D32'), 9))
    for k, (ly, sx) in enumerate([(50, -1), (20, 1), (-10, -1), (-40, 1)]):
        lf = skia.Path(); lf.addOval(skia.Rect(-30, -14, 30, 14))
        c.save(); c.translate(sx * 30, ly); c.rotate(sx * -25 + 4 * math.sin(t * 3 + k)); c.drawPath(lf, P(C('#66BB6A'))); c.restore()
    for k in range(5):
        a = k / 5 * math.tau + t
        c.drawCircle(math.cos(a) * 16, -90 + math.sin(a) * 16, 11, P(C('#FFF59D')))
    c.drawCircle(0, -90, 10, P(C('#FFB300')))
    c.restore()

# ---------- hook ----------
HK = dict(x=410, gy=1770, s=0.82)
def hook_scene(c, t):
    """HOOK RULE: Hanuman ji flying through a saffron-indigo sky, the whole glowing mountain on his raised palm, filling the screen."""
    flight_bg(c, t, scroll=260)
    speed_lines(c, t, 0.8, n=14, y0=500, y1=1500)
    bob = 10 * math.sin(t * 3)
    hx, hy = lift_hand(HK['x'], HK['gy'] + bob, HK['s'])
    hanuman(c, HK['x'], HK['gy'] + bob, HK['s'], t, look=(0.6, -0.4), arms='lift')
    mountain(c, hx, hy + 8, 0.98, t, glow=1.0)
    cloud_floor(c, t, scroll=420, tint='#FFC9A0', y0=1600)

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'पूरा पहाड़', 140, fill=(255, 255, 255, 255), stroke=(30, 10, 50, 255), sw=13), W / 2, 215, a)
    draw_img(c, T('h2', 'क्यों उठा लाए?', 140, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 395, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'
    if cover:
        c.save(); c.translate(0, -330)
    hook_scene(c, t)
    if cover: c.restore()
    else: hook_title(c, t)
    qmarks(c, t, 0.3, ((975, 1200), (110, 1050)))

def s_shakti(c, t, Tt, L):
    hit = L[0][0] + (L[0][1] - L[0][0]) * 0.3
    k = ease((t - hit) / 0.45) if t > hit else 0.0
    flash = clamp(1 - (t - hit) / 0.35) if t > hit else 0.0
    war_bg(c, t, glow=0.5 * flash)
    if k > 0.6:   # Ram ji kneels beside his brother
        c.saveLayerAlpha(None, int(255 * clamp((k - 0.6) / 0.4)))
        prince(c, 470, 1330, 0.62, t, skin='#4F7FC0', dhoti='#FFC107', sash='#E65100', mood='sad', kneel=True, bow=False, look=-1)
        c.restore()
    prince(c, 760, 1330, 0.66, t, skin='#F2C9A0', dhoti='#D84315', sash='#FFC107', mood='sad' if k > 0 else 'calm',
           closed=k > 0.3, rot=-90 * k, bow=k < 0.5)
    if t < hit + 0.05:   # the shakti weapon streaks in from the top right
        u = clamp(t / max(hit, 0.1))
        tx, ty = lerp(1250, 760, u), lerp(-100, 1330 - 560 * 0.66, u)
        c.drawLine(tx, ty, tx + 260, ty - 380, skia.Paint(AntiAlias=True, StrokeWidth=26, Shader=skia.GradientShader.MakeLinear(
            [skia.Point(tx, ty), skia.Point(tx + 260, ty - 380)], [C('#FFFFFF'), C('#FF6D00', 0)])))
        c.drawCircle(tx, ty, 34, P(C('#FFF3B0')))
    if flash > 0:
        for i in range(10):
            a = i / 10 * math.tau
            sparkle(c, 700 + math.cos(a) * 220 * (1 - flash), 900 + math.sin(a) * 220 * (1 - flash), 24, flash)
    label(c, 'ls', 'लक्ष्मण जी!', t, 125, fill=(255, 235, 220, 255), stroke=(140, 20, 20, 255), y=190)

def s_sushen(c, t, Tt, L):
    war_bg(c, t)
    lamp = 1 + 0.1 * math.sin(t * 13)
    c.drawCircle(540, 1260, 260 * lamp, P(C('#FFB300', 40)))
    sushen(c, 330, 1335, 0.95, t, talk=sp(L, 0, t), point=ease(t / 0.5))
    hanuman(c, 840, 1345, 0.48, t, look=(-1, -0.3), arms='namaste')
    herb_sprig(c, 640, 560, 1.4, t, glow=0.7 + 0.3 * math.sin(t * 5))
    # the sun is coming: a small rising sun on the horizon = deadline
    sk = ease(t / Tt)
    c.drawCircle(110, 1250 - 40 * sk, 60, P(C('#FF8F00', 200)))
    c.drawRect(skia.Rect(0, 1245, 260, 1320), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1245), skia.Point(0, 1320)], [C('#4A2218'), C('#3A1812')])))
    label(c, 'sj', 'संजीवनी!', t, 135, fill=(225, 255, 200, 255), stroke=(20, 80, 20, 255), y=190)

def s_herbs(c, t, Tt, L):
    himalaya_bg(c, t)
    mountain(c, 640, 1340, 1.08, t * 1.6, glow=0.8 + 0.2 * math.sin(t * 3), roots=False)
    k = ease(t / 0.6)
    hanuman(c, 210, lerp(300, 1345, k), 0.5, t, look=(1, -1), arms='bless')
    if k < 1:
        speed_lines(c, t, 1 - k, n=8, y0=100, y1=900, seed=7)
    label(c, 'hb', 'हज़ारों बूटियाँ!', t, 120, fill=(230, 255, 190, 255), stroke=(20, 70, 30, 255), y=190)

def s_time(c, t, Tt, L):
    """CLOSE-UP of Hanuman ji's face: which one is sanjeevani? dawn is coming (sky turns saffron)."""
    u = t / Tt
    himalaya_bg(c, t, dawn=0.15 + 0.55 * u)
    rnd = random.Random(8)
    for i in range(22):   # glowing herbs all around (bokeh)
        x, y, ph = rnd.uniform(40, 1040), rnd.uniform(300, 1500), rnd.uniform(0, 6.3)
        tw = 0.5 + 0.5 * math.sin(t * 4 + ph)
        c.drawCircle(x, y, 40 * tw + 10, P(C('#E6FF8A', int(60 + 50 * tw))))
    lk = math.sin(t * 3.2)
    hanuman(c, 540, 2700, 1.85, t, look=(lk, -0.2), arms='namaste')
    qmarks(c, t, 0.4, ((930, 900), (150, 820)))
    label(c, 'ks', 'कौन सी?', t, 135, fill=(255, 255, 255, 255), stroke=(40, 20, 90, 255), y=150)

def s_reveal(c, t, Tt, L):
    """the twist: Hanuman ji grows and lifts the whole mountain on his palm."""
    aha = L[0][0] + (L[0][1] - L[0][0]) * 0.35
    g = ease((t - aha) / 0.55) if t > aha else 0.0
    himalaya_bg(c, t, dawn=0.5)
    if g > 0: light_rays(c, 680, 500, t, 0.6 * g, col='#FFE7A8')
    shake = 6 * math.sin(t * 40) * g * (1 - g) * 4
    s = lerp(0.4, 0.58, g)
    hx0, gy0 = 540, 1345
    if g <= 0:
        mountain(c, 680, 1335, 0.9, t, glow=0.7, roots=False)
        hanuman(c, hx0, gy0, s, t, look=(1, -1), arms='bless')
    else:
        hx, hy = lift_hand(hx0, gy0, s)
        by = lerp(1335, hy + 8, g)
        mx = lerp(680, hx, g)
        hanuman(c, hx0 + shake, gy0, s, t, look=(0.5, -1), arms='lift')
        mountain(c, mx + shake, by, 0.9, t, glow=0.7 + 0.3 * g, roots=True)
        falling_rocks(c, mx, by + 60, t, g * (1 - 0.6 * g), 0.9)
    if g > 0:
        label(c, 'pp', 'पूरा पहाड़!', t - aha, 150, fill=(255, 224, 100, 255), stroke=(140, 40, 0, 255), y=190)
    else:
        label(c, 'tb', 'तब…', t, 130, fill=(255, 255, 255, 255), stroke=(30, 30, 90, 255), y=190)

def s_saved(c, t, Tt, L):
    dawn_bg(c, t, ease(t / Tt))
    mountain(c, 870, 900, 0.42, t, glow=0.8, roots=True)
    k = ease((t - 0.2) / 1.1)
    prince(c, 800, 1330, 0.66, t, skin='#4F7FC0', dhoti='#FFC107', sash='#E65100', mood='calm', look=-1, aura=0.5 * k)
    prince(c, 380, 1330, 0.66, t, skin='#F2C9A0', dhoti='#D84315', sash='#FFC107', mood='calm', closed=k < 0.5, rot=-90 * (1 - k), bow=k > 0.5)
    hanuman(c, 590, 1345, 0.36, t, look=(-1, -0.6), arms='namaste')
    for i in range(8):
        a = i / 8 * math.tau + t * 1.5
        sparkle(c, 380 + math.cos(a) * 200, 900 + math.sin(a) * 260, 18, 0.5 + 0.5 * math.sin(t * 6 + i))
    label(c, 'jsr', 'जय श्री राम!', t, 130, fill=(255, 240, 200, 255), stroke=(150, 50, 0, 255), y=180)

def s_lesson(c, t, Tt, L):
    """one-line seekh over a calm deity frame (no long text card)."""
    dawn_bg(c, t, 0.6)
    mountain(c, 540, 1160, 0.75, t, glow=0.8, roots=False)
    hanuman(c, 540, 1600, 0.55, t, aura=0.5, look=(0, -0.6), arms='namaste')
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 470), 40, 40), P(C('#FFF8EC', 240)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 470), 40, 40), P(C('#E65100'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(200, 70, 0, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
    if len(L) > 1:
        a = ease((t - L[1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[1][2], 64, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 335, a)

def s_outro(c, t, Tt, L):
    """2-3 s outro drawn over the HOOK picture, so the video loops straight back into the question."""
    hook_scene(c, t - Tt)   # scene clock ends at the hook's frame-1 state (seamless loop)
    k = ease(t / .25) * clamp((Tt - 0.15 - t) / 0.3)   # button pops in, then fades out before the loop
    c.saveLayerAlpha(None, int(255 * k))
    c.save(); c.translate(W / 2, 560); c.scale(0.85 + 0.15 * k, 0.85 + 0.15 * k)
    press = L[0][0] + (L[0][1] - L[0][0]) * 0.7; done = t > press
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-330, -80, 330, 80), 80, 80), P(C('#7A7A7A' if done else '#E53935')))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-330, -80, 330, 80), 80, 80), P(C('#FFFFFF'), 6))
    icon(c, 'sub', -230, 0)
    c.restore()
    lab = 'SUBSCRIBED' if done else 'SUBSCRIBE'
    draw_img(c, T(('btn', lab), lab, 64, stroke=(0, 0, 0, 0), sw=0), W / 2 + 40, 564, k)
    if done and t < press + .6:
        q = (t - press) / .6
        for j in range(6):
            ang = j * math.pi / 3
            sparkle(c, W / 2 + 300 + math.cos(ang) * 90 * q, 560 + math.sin(ang) * 70 * q, 16, 1 - q)
    c.restore()
    # fade the button out in the last 0.3 s so the final frame == hook picture (seamless loop)
    hook_title(c, t, clamp((t - (Tt - 0.45)) / 0.3))

FN = dict(hook=s_hook, shakti=s_shakti, sushen=s_sushen, herbs=s_herbs, time=s_time, reveal=s_reveal, saved=s_saved, lesson=s_lesson, outro=s_outro)

def frame(sid, t, Tt, L):
    surf = skia.Surface(W, H); c = surf.getCanvas()
    # v2: something always moves - punch-in on the hook, slow push-in on every other scene, hard cuts (no black fades)
    z = 1 + 0.10 * (1 - ease(t / 0.35)) if sid == 'hook' else 1 + 0.05 * t / max(Tt, .1)
    if sid == 'outro': z = 1.0
    c.save(); c.translate(W / 2, 800); c.scale(z, z); c.translate(-W / 2, -800)
    FN[sid](c, t, Tt, L)
    c.restore()
    grade(c)
    if sid not in ('hook', 'lesson', 'outro'): subtitle(c, L, t)
    return surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)

def render_scene(idx, sid, Tt, L):
    n = int(round(Tt * FPS)); tmp = f'out/tmp_{idx:02d}_{sid}.mp4'; fin = f'out/{idx:02d}_{sid}.mp4'
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for i in range(n): pr.stdin.write(frame(sid, i / FPS, Tt, L).tobytes())
    pr.stdin.close()
    if pr.wait() == 0: os.rename(tmp, fin)
    return n

if __name__ == '__main__':
    os.makedirs('out', exist_ok=True); tl = build_timeline()
    if sys.argv[1] == 'stills':
        os.makedirs('stills', exist_ok=True); ims = []
        for sid, Tt, L in tl:
            for tt in (L[0][0] + 0.8, L[-1][1] - 0.2):
                ims.append(Image.fromarray(frame(sid, tt, Tt, L)).convert('RGB').resize((270, 480)))
        sheet = Image.new('RGB', (270 * 5, 480 * 4))
        for i, im in enumerate(ims): sheet.paste(im, ((i % 5) * 270, (i // 5) * 480))
        sheet.save('sheet.jpg', quality=85); print('total', sum(x[1] for x in tl))
    else:
        which = sys.argv[2:] or [s for s, _, _ in tl]
        for i, (sid, Tt, L) in enumerate(tl):
            if sid in which: print(sid, render_scene(i, sid, Tt, L), flush=True)
