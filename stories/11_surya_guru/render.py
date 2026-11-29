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
        tail = {'outro': 0.5, 'lesson': 0.35, 'reveal': 0.6, 'learn': 0.25, 'hook': 0.1}.get(sid, 0.12)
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

def wheel(c, x, y, r, t, spin=3.0):
    c.drawCircle(x, y, r, P(C('#B8860B'), r * .16)); c.drawCircle(x, y, r * .92, P(C('#FFD54F'), r * .06))
    for k in range(12):
        a = k / 12 * math.tau + t * spin
        c.drawLine(x + math.cos(a) * r * .2, y + math.sin(a) * r * .2, x + math.cos(a) * r * .88, y + math.sin(a) * r * .88, P(C('#C8962A'), r * .07))
    c.drawCircle(x, y, r * .24, P(C('#FFC107'))); c.drawCircle(x, y, r * .24, P(C('#8D6E1E'), 4))

def surya(c, x, y, s=1.0, t=0.0, talk=False, look=(0, 0), blink_off=2.0, spin=3.0, glow=1.0, chariot=True):
    """Surya Dev: golden deity in his blazing sun-disc, kirit mukut, kundal, a lotus in each raised hand,
    riding his golden chariot (spinning wheels). (x, y) = disc centre; disc radius 330*s, chariot to y+500*s."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawCircle(0, 0, 640, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, 0), 640, [C('#FFF3B0', int(200 * glow)), C('#FFF3B0', 0)])))
    for k in range(18):   # flame rays
        a = k / 18 * math.tau + t * 0.35
        L = 470 if k % 2 else 540 + 25 * math.sin(t * 5 + k)
        p = skia.Path(); p.moveTo(math.cos(a - .12) * 320, math.sin(a - .12) * 320)
        p.lineTo(math.cos(a) * L, math.sin(a) * L); p.lineTo(math.cos(a + .12) * 320, math.sin(a + .12) * 320); p.close()
        c.drawPath(p, P(C('#FFB300' if k % 2 else '#FF8F00', 235)))
    c.drawCircle(0, 0, 340, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(0, -60), 360, [C('#FFF8D6'), C('#FFCA28')])))
    c.drawCircle(0, 0, 340, P(C('#FF8F00'), 12))
    cy = -60
    c.save(); pth = skia.Path(); pth.addCircle(0, 0, 334); c.clipPath(pth, skia.ClipOp.kIntersect, True)
    # hair on the shoulders
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-112, cy - 40, 112, cy + 170), 60, 60), P(C('#3A1A0A')))
    # torso + red-gold clothing
    tor = skia.Path(); tor.moveTo(-200, 120); tor.quadTo(0, 70, 200, 120); tor.lineTo(230, 360); tor.lineTo(-230, 360); tor.close()
    c.drawPath(tor, P(C(SSKIN)))
    c.drawRect(skia.Rect(-34, cy + 70, 34, 110), P(C(SSKIN)))
    sa = skia.Path(); sa.moveTo(-200, 130); sa.lineTo(-150, 110); sa.lineTo(200, 330); sa.lineTo(140, 360); sa.close()
    c.drawPath(sa, P(C('#D32F2F')))
    c.drawArc(skia.Rect(-90, 40, 90, 190), 15, 150, False, P(C('#FFC107'), 14))
    c.drawArc(skia.Rect(-120, 30, 120, 260), 15, 150, False, P(C('#FFC107'), 9))
    c.drawCircle(0, 258, 15, P(C('#E53935')))
    # arms raised, a lotus in each hand
    ap = P(C(SSKIN), 46)
    for sx in (-1, 1):
        c.drawLine(sx * 190, 135, sx * 255, 210, ap); c.drawLine(sx * 255, 210, sx * 250, 70, ap)
        c.drawLine(sx * 230, 165, sx * 262, 170, P(C('#FFC107'), 12))
        c.drawCircle(sx * 250, 60, 30, P(C(SSKIN)))
        c.drawLine(sx * 250, 60, sx * 250, -5, P(C('#2E7D32'), 8))
        lotus(c, sx * 250, -5, 1.25, glow=0.3, t=t)
    # face
    face(c, 0, cy, 92, SSKIN, 'happy', False, t, look, blink_off)
    if talk: mouth(c, 0, cy + 36, 92, 'neutral', True, t)
    else: c.drawArc(skia.Rect(-28, cy + 26, 28, cy + 60), 20, 140, False, P(C('#7A2E10'), 5))
    c.drawLine(0, cy - 28, 0, cy - 72, P(C('#D50000'), 9))            # red tilak
    for sx in (-1, 1):
        c.drawCircle(sx * 92, cy + 32, 20, P(C('#FFC107'))); c.drawCircle(sx * 92, cy + 60, 11, P(C('#FFC107')))
    hp = skia.Path(); hp.moveTo(-94, cy - 8); hp.quadTo(-96, cy - 96, 0, cy - 90); hp.quadTo(96, cy - 96, 94, cy - 8); hp.quadTo(50, cy - 64, 0, cy - 62); hp.quadTo(-50, cy - 64, -94, cy - 8)
    c.drawPath(hp, P(C('#3A1A0A')))
    cr = skia.Path(); cr.moveTo(-86, cy - 68); cr.lineTo(-66, cy - 230); cr.quadTo(0, cy - 275, 66, cy - 230); cr.lineTo(86, cy - 68); cr.quadTo(0, cy - 92, -86, cy - 68); cr.close()
    c.drawPath(cr, P(C('#FFC107'))); c.drawPath(cr, P(C('#B8860B'), 5))
    for yy in (cy - 110, cy - 165): c.drawLine(-76 + (cy - 68 - yy) * .1, yy, 76 - (cy - 68 - yy) * .1, yy, P(C('#E0A800'), 6))
    c.drawCircle(0, cy - 140, 20, P(C('#E53935'))); c.drawCircle(0, cy - 205, 12, P(C('#1E88E5')))
    c.restore()
    if chariot:
        ch = skia.Path(); ch.moveTo(-420, 250); ch.quadTo(0, 330, 420, 250); ch.lineTo(360, 400); ch.quadTo(0, 450, -360, 400); ch.close()
        c.drawPath(ch, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 250), skia.Point(0, 440)], [C('#FFD54F'), C('#E09A00')])))
        c.drawPath(ch, P(C('#8D6E1E'), 7))
        for k in range(7): c.drawCircle(-300 + k * 100, 345 + 18 * math.sin(k / 6 * math.pi), 13, P(C('#E53935' if k % 2 else '#1E88E5')))
        wheel(c, -260, 430, 120, t, spin); wheel(c, 260, 430, 120, t, spin)
    c.restore()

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
    if arms != 'bless':   # gada carried on his back, head above his left shoulder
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

def hook_scene(c, t):
    """HOOK RULE: blazing Surya Dev racing across the sky fills the screen; Hanuman ji with his pothi keeps up, facing him."""
    sky_bg(c, t, 'day', scroll=260)
    speed_lines(c, t, 0.9, n=16)
    surya(c, 470 + 10 * math.sin(t * 2), 870 + 8 * math.sin(t * 3), 1.15, t, look=(0.3, 0.2), spin=4.0)
    cloud_floor(c, t, scroll=420, y0=1480)
    hanuman(c, 850, 1730 + 8 * math.sin(t * 7), 0.6, t, look=(-1, -1), arms='book', walk=1.0)

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'चलते सूर्य से', 130, fill=(255, 255, 255, 255), stroke=(20, 10, 40, 255), sw=12), W / 2, 220, a)
    draw_img(c, T('h2', 'कैसे पढ़े?', 150, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 390, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'
    if cover:   # thumbnail: lift the picture so Surya + Hanuman sit above the cover text
        c.save(); c.translate(0, -360)
    hook_scene(c, t)
    if cover: c.restore()
    else: hook_title(c, t)
    qmarks(c, t, 0.3, ((1000, 1000), (90, 1250)))

def s_ask(c, t, Tt, L):
    sky_bg(c, t, 'dawn', scroll=40)
    surya(c, 540, 520, 0.66, t, look=(0, 0.6), spin=1.0)
    cloud_floor(c, t, scroll=40, tint='#FFCC80')
    k = ease(t / 1.1)
    hanuman(c, lerp(760, 540, k), lerp(2100, 1345, k), 0.42, t, look=(0, -1), arms='namaste')
    if t > 1.0:
        for i in range(6):
            ang = i * math.pi / 3 + t
            sparkle(c, 540 + math.cos(ang) * 190, 1040 + math.sin(ang) * 170, 16, 0.5 + 0.5 * math.sin(t * 6 + i))
    label(c, 'gj', 'गुरु जी!', t, 130, fill=(255, 245, 220, 255), stroke=(150, 50, 0, 255), y=170)

def s_refuse(c, t, Tt, L):
    sky_bg(c, t, 'day', scroll=520)
    speed_lines(c, t, 1.0, n=20, seed=5)
    u = t / Tt
    surya(c, lerp(380, 700, u), 660 + 6 * math.sin(t * 9), 0.8, t, talk=sp(L, 0, t), look=(-0.6, 0.4), spin=6.0)
    cloud_floor(c, t, scroll=700)
    hanuman(c, 220, 1345, 0.4, t, look=(1, -1), arms='namaste')
    label(c, 'rn', 'रुक नहीं सकता!', t, 115, fill=(255, 240, 200, 255), stroke=(170, 40, 0, 255), y=170)

def s_dark(c, t, Tt, L):
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [C('#2A1660'), C('#070818')])))
    stars(c, 1.0)
    k = ease((t - 0.5) / 1.4)   # darkness spreads over the earth
    surya(c, 880, 360, 0.36, t, spin=1.0, glow=1 - 0.8 * k, chariot=False)
    globe(c, 520, 900, 330, t)
    c.save(); pth = skia.Path(); pth.addCircle(520, 900, 336); c.clipPath(pth, skia.ClipOp.kIntersect, True)
    c.drawCircle(520 - 700 + 900 * k, 900 + 200 - 260 * k, 700, P(C('#05060F', int(225 * k))))
    for i in range(7):   # little lights in the dark (houses)
        c.drawCircle(400 + (i * 73) % 260, 820 + (i * 57) % 220, 5, P(C('#FFE082', int(200 * k))))
    c.restore()
    c.drawRect(skia.Rect(0, 0, W, H), P(C('#000010', int(90 * k))))
    label(c, 'ak', 'अँधेरा!', t, 140, fill=(220, 230, 255, 255), stroke=(20, 20, 80, 255), y=190)

def s_think(c, t, Tt, L):
    u = t / Tt
    sky_bg(c, t, 'day', scroll=60)
    surya(c, lerp(760, 960, u), lerp(470, 380, u), lerp(0.42, 0.3, u), t, spin=5.0)
    speed_lines(c, t, 0.5, n=8, y0=250, y1=600, seed=9)
    cloud_floor(c, t, scroll=60)
    hanuman(c, 470, 1345, 0.78, t, look=(1, -1), arms='namaste')
    qmarks(c, t, 0.4, ((900, 900), (120, 760)))
    label(c, 'ab', 'अब क्या?', t, 130, fill=(255, 255, 255, 255), stroke=(30, 30, 90, 255), y=170)

def s_reveal(c, t, Tt, L):
    """the twist: Hanuman ji goes ahead of Surya Dev, facing him, and walks backwards with him across the sky."""
    sky_bg(c, t, 'day', scroll=300)
    aha = L[0][0] + (L[0][1] - L[0][0]) * 0.35
    g = ease((t - aha) / .4) if t > aha else 0
    surya(c, 300 + 10 * math.sin(t * 2), 640, 0.62, t, look=(1, 0.3), spin=4.0)
    speed_lines(c, t, 0.6 * g, n=12, seed=3)
    cloud_floor(c, t, scroll=60 + 400 * g)
    hx = 780 + 40 * g
    hanuman(c, hx, 1345 + 8 * math.sin(t * 7) * g, 0.56, t, look=(-1, -0.8), arms='book', walk=g, facing=-1)
    arrow(c, hx - 160, hx + 200, 545, g)
    if t < aha + 0.4:
        for i in range(8):   # "idea" sparkle round his head
            ang = i * math.pi / 4 + t * 2
            sparkle(c, hx + math.cos(ang) * 120, 770 + math.sin(ang) * 120, 18, clamp((t - aha + .4) / .3) * (1 - g))
    if g > 0:
        label(c, 'uc', 'उल्टे चले!', t - aha, 150, fill=(255, 224, 100, 255), stroke=(140, 40, 0, 255), y=200)
    else:
        label(c, 'ty', 'तब…', t, 130, fill=(255, 255, 255, 255), stroke=(30, 30, 90, 255), y=200)

LETTERS = ['अ', 'क', 'ॐ', 'ग', 'म', 'स', 'व', 'ज्ञ']
def s_learn(c, t, Tt, L):
    u = t / Tt
    mood = ('dawn', 'day', u * 2) if u < .5 else ('day', 'dusk', (u - .5) * 2)
    sky_bg(c, t, mood, scroll=200)
    sx_, sy_ = lerp(120, 960, u), 700 - 380 * math.sin(math.pi * u)
    surya(c, sx_, sy_, 0.42, t, look=(0.3, 0.8), spin=4.0)
    cloud_floor(c, t, scroll=320, tint=blend('#FFCC80', '#F48FB1', u))
    hx = lerp(380, 700, u)
    hanuman(c, hx, 1345, 0.56, t, look=((sx_ - hx) / 400, -1), arms='book', walk=1.0, facing=-1 if sx_ < hx else 1)
    for i in range(8):   # letters of vidya flow from Surya Dev to the pothi
        k = ((t * 0.9 + i / 8) % 1)
        lx, ly = lerp(sx_, hx, k), lerp(sy_ + 120, 960, k)
        f = T(('lt', i), LETTERS[i], 70, fill=(255, 250, 220, 255), stroke=(150, 70, 0, 255), sw=6)
        draw_img(c, f, lx, ly, math.sin(math.pi * k))
    label(c, 'vd', 'विद्या!', t, 140, fill=(255, 248, 220, 255), stroke=(150, 60, 0, 255), y=170)

def s_lesson(c, t, Tt, L):
    """one-line seekh over a calm deity frame (no long text card)."""
    sky_bg(c, t, 'divine', scroll=30)
    surya(c, 540, 790, 0.7, t, look=(0, 0.6), spin=1.0, chariot=False)
    cloud_floor(c, t, scroll=30, tint='#FFE0B2')
    hanuman(c, 540, 1560, 0.5, t, aura=0.5, look=(0, -0.6), arms='namaste')
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 470), 40, 40), P(C('#FFF8EC', 240)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 470), 40, 40), P(C('#E65100'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(200, 70, 0, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
    if len(L) > 1:
        a = ease((t - L[1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[1][2], 64, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 335, a)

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

FN = dict(hook=s_hook, ask=s_ask, refuse=s_refuse, dark=s_dark, think=s_think, reveal=s_reveal, learn=s_learn, lesson=s_lesson, outro=s_outro)

def frame(sid, t, Tt, L):
    surf = skia.Surface(W, H); c = surf.getCanvas()
    # v2: something always moves - punch-in on the hook, slow push-in on every other scene, hard cuts (no black fades)
    z = 1 + 0.10 * (1 - ease(t / 0.35)) if sid == 'hook' else 1 + 0.05 * t / max(Tt, .1)
    if sid == 'outro': z = 1.0
    c.save(); c.translate(W / 2, 800); c.scale(z, z); c.translate(-W / 2, -800)
    FN[sid](c, t, Tt, L)
    c.restore()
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
