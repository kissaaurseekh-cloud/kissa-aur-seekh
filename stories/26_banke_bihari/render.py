import os as _os, sys as _sys
_ENGINE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'engine')
_sys.path.insert(0, _ENGINE)
import skia, numpy as np, json, math, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
from mart import sparkle as _sp
from gnart import petals
from vart import *
from gart import mouth, nose, blend
from sart import light_rays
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
        tail = {'lesson': 0.4, 'reveal': 0.3, 'jai': 0.5, 'hook': 0.25, 'santo': 0.2, 'pukar': 0.2}.get(sid, 0.12)
        if not lines:   # v3 (2 Dec 2026): silent outro = ~1.2 s Subscribe button over the hook picture, then loop
            tl.append((sid, 1.2, [])); continue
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


GOLD = '#E0B44A'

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

def glow(c, x, y, r, col, a):
    if a <= 0: return
    c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(x, y), r, [C(col, int(255 * clamp(a))), C(col, 0)])))

def label(c, key, txt, t, size=120, fill=(255, 240, 200, 255), stroke=(120, 50, 0, 255), y=200, a=None):
    a = ease((t + .1) / .2) if a is None else a
    draw_img(c, T(key, txt, size, fill=fill, stroke=stroke, sw=11), W / 2, y, a, 0.85 + .15 * a)

def qmarks(c, t, d=0.0, pos=((960, 820), (110, 700))):
    q = T('q', '?', 200, fill=(255, 214, 64, 255), stroke=(80, 40, 0, 255), sw=10)
    a = ease((t - d) / .25)
    draw_img(c, q, pos[0][0], pos[0][1] + math.sin(t * 5) * 12, a, 0.75 + 0.25 * a)
    draw_img(c, q, pos[1][0], pos[1][1] + math.sin(t * 5 + 1) * 12, a, 0.6 + 0.2 * a)
def mist(c, t, y, a=0.35, sp_=40):
    for i in range(5):
        x = ((i * 420 + t * sp_ * (1 + i * .25)) % 1700) - 300
        yy = y + (i % 3) * 70
        c.save(); c.translate(x, yy); c.scale(1, 0.22)
        glow(c, 0, 0, 420, '#E8E0F0', a * (0.6 + 0.4 * (i % 2)))
        c.restore()

def calm_face(c, cx, cy, r, skin, mood='calm', talk=False, t=0.0, look=0.0, tilak='#C62828', closed=False, line='#2B1A0E', mouth_on=True):
    c.drawCircle(cx, cy, r, P(C(skin)))
    c.drawCircle(cx - r * .95, cy + 5, r * .2, P(C(skin))); c.drawCircle(cx + r * .95, cy + 5, r * .2, P(C(skin)))
    ey = cy - r * .1
    for ex in (cx - r * .36, cx + r * .36):
        if closed:
            c.drawArc(skia.Rect(ex - r * .19, ey - r * .1, ex + r * .19, ey + r * .1), 15, 150, False, P(C(line), 5)); continue
        e = skia.Path(); e.moveTo(ex - r * .2, ey); e.quadTo(ex, ey - r * .17, ex + r * .2, ey); e.quadTo(ex, ey + r * .11, ex - r * .2, ey)
        c.drawPath(e, P(C('#FFFFFF')))
        c.save(); c.clipPath(e, skia.ClipOp.kIntersect, True)
        c.drawCircle(ex + look * r * .07, ey - r * .015, r * .09, P(C('#1A0E08')))
        c.restore()
        lid = skia.Path(); lid.moveTo(ex - r * .23, ey + 1); lid.quadTo(ex, ey - r * .19, ex + r * .23, ey + 1)
        c.drawPath(lid, P(C(line), 4 * max(1, r / 80)))
    by = ey - r * .28; bp = P(C(line), 5 * max(1, r / 80))
    for sx in (-1, 1):
        o, i_ = cx + sx * r * .56, cx + sx * r * .16
        if mood in ('stern', 'sad'):
            if mood == 'stern': c.drawLine(o, by - 8, i_, by + 6, bp)
            else: c.drawLine(o, by + 6, i_, by - 8, bp)
        else:
            bp2 = skia.Path(); bp2.moveTo(o, by + 2); bp2.quadTo((o + i_) / 2, by - 8, i_, by); c.drawPath(bp2, bp)
    c.drawPath(nose(cx, cy, r), P(C('#000000', 45), 4))
    if mouth_on: mouth(c, cx, cy + r * .42, r, {'calm': 'happy', 'stern': 'neutral', 'sad': 'neutral'}[mood], talk, t)
    if tilak:
        tp = skia.Path(); tp.moveTo(cx - r * .1, cy - r * .62); tp.lineTo(cx, cy - r * .3); tp.lineTo(cx + r * .1, cy - r * .62)
        c.drawPath(tp, P(C(tilak)))

def crown(c, cy, w=60, h=95, col=GOLD, gem='#E53935'):
    cr = skia.Path(); cr.moveTo(-w, cy - 50); cr.lineTo(-w * .7, cy - 50 - h * .6); cr.lineTo(-w * .3, cy - 50 - h * .35)
    cr.lineTo(0, cy - 50 - h); cr.lineTo(w * .3, cy - 50 - h * .35); cr.lineTo(w * .7, cy - 50 - h * .6); cr.lineTo(w, cy - 50); cr.close()
    c.drawPath(cr, P(C(col))); c.drawPath(cr, P(C('#8A5A10'), 3))
    c.drawRect(skia.Rect(-w - 4, cy - 62, w + 4, cy - 44), P(C(col)))
    c.drawCircle(0, cy - 50 - h * .45, 10, P(C(gem)))
    for k in (-2, -1, 1, 2): c.drawCircle(k * w * .38, cy - 53, 5, P(C('#FFFFFF', 200)))

def body(c, skin, dhoti, sash, border=GOLD, kneel=False):
    dh = skia.Path(); dh.moveTo(-85, -430); dh.lineTo(85, -430); dh.lineTo(112, -30); dh.lineTo(-112, -30); dh.close()
    c.drawPath(dh, P(C(dhoti))); c.drawRect(skia.Rect(-112, -52, 112, -30), P(C(border)))
    c.drawLine(0, -425, 0, -40, P(C(border), 8))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 45 - 32, -34, sx * 45 + 32, 0), P(C(skin)))
    tor = skia.Path(); tor.moveTo(-102, -620); tor.quadTo(0, -645, 102, -620); tor.lineTo(86, -420); tor.lineTo(-86, -420); tor.close()
    c.drawPath(tor, P(C(skin)))
    c.drawRect(skia.Rect(-90, -442, 90, -410), P(C(border)))
    sh = skia.Path(); sh.moveTo(-102, -620); sh.lineTo(-55, -625); sh.lineTo(86, -440); sh.lineTo(40, -430); sh.close()
    c.drawPath(sh, P(C(sash)))
    c.drawRect(skia.Rect(-24, -665, 24, -620), P(C(skin)))

def arm(c, skin, x0, y0, x1, y1, w=30, band=GOLD):
    c.drawLine(x0, y0, x1, y1, P(C(skin), w)); c.drawCircle(x1, y1, w * .72, P(C(skin)))
    if band: c.drawLine(lerp(x0, x1, .72) - 2, lerp(y0, y1, .72) - 8, lerp(x0, x1, .72) + 2, lerp(y0, y1, .72) + 8, P(C(band), 12))



# ---------- characters from story 13 (Sanjeevani) ----------
import random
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


HFUR = '#E2632B'
HFACE = '#F6B27A'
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

def prince(c, x, gy, s=1.0, t=0.0, skin='#F2C9A0', dhoti='#FFC107', sash='#D84315', mood='calm', closed=False, kneel=False,
           bow=True, talk=False, look=0.0, rot=0.0, aura=0.0, bless=False):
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
    if bless:   # right hand raised in blessing (abhaya mudra)
        c.drawLine(95, -605, 175, -470, ap); c.drawLine(175, -470, 165, -640, ap)
        pm = skia.RRect.MakeRectXY(skia.Rect(135, -730, 197, -640), 26, 26); c.drawRRect(pm, P(C(skin)))
        c.drawCircle(166, -690, 8, P(C('#E53935')))
    else:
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

# ---- helpers from story 19 ----
RAMSKIN = '#4F7FC0'

def hum_bg(c, t, mood='dusk'):
    """dusk: saffron-to-indigo sky over the Saryu with Ayodhya's temple shikhars; night: deep indigo with stars;
    divine: indigo -> gold with a soft sun-like glow."""
    if mood == 'dusk':
        grad_bg(c, '#1A1450', '#B8452A', '#FFB35C', 1050)
    elif mood == 'night':
        grad_bg(c, '#060824', '#1A1D55', '#4A2A5A', 1300); twinkle(c, t, 0.9, 900)
    else:
        grad_bg(c, '#140F4A', '#7A3A8A', '#FFCF8A', 1300); glow(c, 540, 760, 900, '#FFF3B0', 0.35)

def ayodhya_skyline(c, y=1010, col='#3A1530'):
    for x0, h, w in ((-40, 150, 150), (120, 230, 170), (300, 170, 140), (700, 260, 180), (880, 180, 150), (1010, 140, 120)):
        p = skia.Path(); p.moveTo(x0, y); p.lineTo(x0, y - h * .45); p.quadTo(x0 + w * .1, y - h * .9, x0 + w / 2, y - h)
        p.quadTo(x0 + w * .9, y - h * .9, x0 + w, y - h * .45); p.lineTo(x0 + w, y); p.close(); c.drawPath(p, P(C(col)))
        c.drawLine(x0 + w / 2, y - h, x0 + w / 2, y - h - 40, P(C(col), 5))
        fl = skia.Path(); fl.moveTo(x0 + w / 2, y - h - 40); fl.lineTo(x0 + w / 2 + 34, y - h - 30); fl.lineTo(x0 + w / 2, y - h - 20); fl.close()
        c.drawPath(fl, P(C('#FF8F00')))
    c.drawRect(skia.Rect(-10, y - 6, W + 10, y + 4), P(C(col)))

def saryu(c, t, y0=1010, y1=1200, light_x=None):
    c.drawRect(skia.Rect(0, y0, W, y1), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [C('#E07A3A'), C('#3A3A80')])))
    for i in range(16):
        rr = random.Random(i * 5 + 3); y = rr.uniform(y0 + 15, y1 - 10); x = (rr.uniform(0, W) + t * rr.uniform(20, 60)) % (W + 200) - 100
        c.drawLine(x, y, x + rr.uniform(60, 160), y, P(C('#FFE0B0', 120), 4))
    if light_x is not None: glow(c, light_x, y0 + 60, 260, '#FFF3B0', 0.6)
    bank = skia.Path(); bank.moveTo(-20, y1); bank.quadTo(540, y1 - 40, W + 20, y1); bank.lineTo(W + 20, H); bank.lineTo(-20, H); bank.close()
    c.drawPath(bank, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, y1), skia.Point(0, H)], [C('#8A5A3A'), C('#2A1A14')])))

def light_pillar(c, x, t, a=1.0, top=0, bot=1100, w=150):
    if a <= 0: return
    p = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(x - w, 0), skia.Point(x + w, 0)],
                   [C('#FFF3B0', 0), C('#FFF8D8', int(220 * a)), C('#FFF3B0', 0)]))
    c.drawRect(skia.Rect(x - w, top, x + w, bot), p)
    glow(c, x, bot - 60, 320, '#FFF3B0', 0.7 * a)
    for i in range(10):   # rising sparks
        rr = random.Random(i * 17 + 1); q = (t * rr.uniform(0.3, 0.6) + rr.uniform(0, 1)) % 1
        c.drawCircle(x + rr.uniform(-w * .7, w * .7), lerp(bot, top + 100, q), rr.uniform(3, 7), P(C('#FFFFFF', int(220 * a * math.sin(math.pi * q)))))

def walker(c, x, gy, s, t, col, skin='#C98E64', hair='#1A1020', ph=0.0, diya=True, walk=1.0, a=1.0):
    """ayodhya-vasi seen from behind walking to the light (no faces): head, shawl, dhoti/saree, small diya held up."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    if a < 1: c.saveLayerAlpha(None, int(255 * a))
    st = math.sin(t * 6 + ph) * walk
    for i, lx in enumerate((-30, 30)):
        sw = st * (1 if i else -1)
        c.drawLine(lx, -260, lx + sw * 25, -10, P(C(skin), 34))
    dr = skia.Path(); dr.moveTo(-80, -560); dr.lineTo(80, -560); dr.lineTo(105, -160); dr.lineTo(-105, -160); dr.close(); c.drawPath(dr, P(C(col)))
    c.drawLine(-100, -180, 100, -180, P(C('#E0B44A'), 12))
    sh = skia.Path(); sh.moveTo(-95, -560); sh.quadTo(0, -600, 95, -560); sh.lineTo(80, -420); sh.quadTo(0, -400, -80, -420); sh.close()
    c.drawPath(sh, P(C(blend(col, '#FFFFFF', .25))))
    c.drawRect(skia.Rect(-20, -610, 20, -560), P(C(skin)))
    c.drawCircle(0, -660, 62, P(C(hair)))
    if diya:
        c.drawLine(80, -540, 130, -640, P(C(skin), 26))
        dx, dy = 135, -660
        dp = skia.Path(); dp.moveTo(dx - 30, dy); dp.quadTo(dx, dy + 30, dx + 30, dy); dp.close(); c.drawPath(dp, P(C('#B5651D')))
        fl = 1 + 0.15 * math.sin(t * 14 + ph)
        glow(c, dx, dy - 22, 70, '#FFB300', 0.8)
        f = skia.Path(); f.moveTo(dx, dy - 4); f.quadTo(dx + 12, dy - 20, dx, dy - 4 - 40 * fl); f.quadTo(dx - 12, dy - 20, dx, dy - 4); c.drawPath(f, P(C('#FFE082')))
    if a < 1: c.restore()
    c.restore()

def listener(c, x, gy, s, col, hair='#1A1020', shawl=None):
    """devotee sitting cross-legged, seen from behind (no face)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    c.drawOval(skia.Rect(-150, -90, 150, 10), P(C(col)))
    bd = skia.Path(); bd.moveTo(-110, -60); bd.quadTo(-120, -300, -60, -330); bd.lineTo(60, -330); bd.quadTo(120, -300, 110, -60); bd.close()
    c.drawPath(bd, P(C(shawl or blend(col, '#FFFFFF', .2))))
    c.drawCircle(0, -390, 70, P(C(hair)))
    c.restore()

def diya(c, x, y, t, s=1.0, ph=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    glow(c, 0, -26, 90, '#FFB300', 0.8)
    dp = skia.Path(); dp.moveTo(-36, 0); dp.quadTo(0, 34, 36, 0); dp.close(); c.drawPath(dp, P(C('#B5651D')))
    fl = 1 + 0.15 * math.sin(t * 13 + ph)
    f = skia.Path(); f.moveTo(0, -4); f.quadTo(14, -22, 0, -4 - 46 * fl); f.quadTo(-14, -22, 0, -4); c.drawPath(f, P(C('#FFE082')))
    c.restore()

def ram_letters(c, t, x0, x1, y0, y1, n=7, a=1.0, size=78, seed=4):
    img = T(('ramtxt', size), 'राम', size, fill=(255, 220, 120, 255), stroke=(120, 50, 0, 255), sw=6)
    for i in range(n):
        rr = random.Random(seed * 31 + i); q = (t * rr.uniform(0.18, 0.3) + rr.uniform(0, 1)) % 1
        draw_img(c, img, rr.uniform(x0, x1) + math.sin(t * 1.5 + i) * 20, lerp(y1, y0, q), a * math.sin(math.pi * q) * 0.9, rr.uniform(0.6, 1.0))

def mist(c, t, y, a=0.35, sp_=40):
    for i in range(5):
        x = ((i * 420 + t * sp_ * (1 + i * .25)) % 1700) - 300
        c.save(); c.translate(x, y + (i % 3) * 70); c.scale(1, 0.22)
        glow(c, 0, 0, 420, '#E8E0F0', a * (0.6 + 0.4 * (i % 2)))
        c.restore()

def far_peaks(c, y=1250):
    for x0, hgt, col in ((-150, 420, '#2E3462'), (250, 330, '#262B56'), (620, 470, '#2E3462')):
        m = skia.Path(); m.moveTo(x0, y); m.lineTo(x0 + 280, y - hgt); m.lineTo(x0 + 560, y); m.close(); c.drawPath(m, P(C(col)))
        cap = skia.Path(); cap.moveTo(x0 + 200, y - hgt * .72); cap.lineTo(x0 + 280, y - hgt); cap.lineTo(x0 + 360, y - hgt * .72)
        cap.quadTo(x0 + 280, y - hgt * .8, x0 + 200, y - hgt * .72); c.drawPath(cap, P(C('#C8D2F0', 190)))


# ================= story 21: Narad moh (Ramcharitmanas, Bal Kand) =================
NSKIN = '#EFC39B'
NFUR, NFC = '#9C6B4A', '#E6BC92'   # the monkey face Prabhu gave him
from vart import vishnu

def veena(c, t, strum=0.0):
    """Narad ji's veena (mahati): long neck resting on his left shoulder, two gourds."""
    x0, y0, x1, y1 = -40, -360, 260, -930
    c.drawLine(x0, y0, x1, y1, P(C('#7A4A24'), 22))
    for k in range(1, 9):   # frets
        q = k / 9; fx, fy = lerp(x0, x1, q), lerp(y0, y1, q)
        c.drawLine(fx - 14, fy - 7, fx + 14, fy + 7, P(C('#E0B44A'), 4))
    for j in (-6, 0, 6):    # strings (vibrate when strummed)
        w = math.sin(t * 40 + j) * 3 * strum
        c.drawLine(x0 + j + w, y0, x1 + j + w, y1, P(C('#FFF3C0'), 2))
    c.drawCircle(x0, y0 + 30, 82, P(C('#A0602C'))); c.drawCircle(x0, y0 + 30, 82, P(C('#5A3014'), 6))
    c.drawCircle(x0, y0 + 30, 48, P(C('#C98A4A'))); c.drawCircle(x0, y0 + 30, 20, P(C('#E0B44A')))
    c.drawCircle(x1 - 30, y1 + 70, 50, P(C('#A0602C'))); c.drawCircle(x1 - 30, y1 + 70, 50, P(C('#5A3014'), 5))
    pk = skia.Path(); pk.moveTo(x1 - 12, y1 + 10); pk.quadTo(x1 + 30, y1 - 50, x1 + 5, y1 - 80); c.drawPath(pk, P(C('#7A4A24'), 14))   # peacock-curl head

def narad(c, x, gy, s=1.0, t=0.0, face='human', mood='calm', talk=False, look=0.0, arms='veena', aura=0.0, closed=False,
          blink_off=0.0, point=1.0):
    """Narad muni: saffron dhoti, yellow angavastra, tulsi mala, white Vaishnav tilak, black hair in a top knot,
    veena on his left shoulder. face: human / monkey (the 'Hari' face). arms: veena / namaste / point (raised hand)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -700
    if aura > 0:
        for k in range(4): c.drawCircle(0, cy, 150 + k * 50, P(C('#FFE082', int(55 * aura))))
        c.drawCircle(0, cy - 10, 150, P(C('#FFD54F', int(150 * aura)), 8))
    dh = skia.Path(); dh.moveTo(-88, -430); dh.lineTo(88, -430); dh.lineTo(112, -30); dh.lineTo(-112, -30); dh.close()
    c.drawPath(dh, P(C('#EF6C00'))); c.drawRect(skia.Rect(-112, -52, 112, -30), P(C(GOLD)))
    c.drawLine(0, -425, 0, -40, P(C(GOLD), 8))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 45 - 32, -34, sx * 45 + 32, 0), P(C(NSKIN)))
    tor = skia.Path(); tor.moveTo(-100, -620); tor.quadTo(0, -645, 100, -620); tor.lineTo(86, -420); tor.lineTo(-86, -420); tor.close()
    c.drawPath(tor, P(C(NSKIN)))
    c.drawRect(skia.Rect(-90, -442, 90, -410), P(C(GOLD)))
    sh = skia.Path(); sh.moveTo(-100, -620); sh.lineTo(-55, -625); sh.lineTo(86, -440); sh.lineTo(40, -430); sh.close()
    c.drawPath(sh, P(C('#FFD54F')))
    c.drawLine(-70, -615, 60, -440, P(C('#FFFFFF'), 4))   # janeu
    for i in range(13):   # tulsi mala
        a = math.pi * (0.12 + 0.76 * i / 12); c.drawCircle(math.cos(a) * 64, -640 + math.sin(a) * 92, 8, P(C('#5D3A1A')))
    ap = P(C(NSKIN), 30)
    if arms == 'namaste':
        veena(c, t, 0.0)
        for sx in (-1, 1): c.drawLine(sx * 95, -605, sx * 120, -470, ap); c.drawLine(sx * 120, -470, sx * 22, -520, ap)
        pm = skia.Path(); pm.moveTo(0, -610); pm.quadTo(36, -550, 26, -500); pm.lineTo(-26, -500); pm.quadTo(-36, -550, 0, -610); pm.close()
        c.drawPath(pm, P(C(NSKIN))); c.drawLine(0, -600, 0, -505, P(C(blend(NSKIN, '#7A3A10', .4)), 3))
    else:
        veena(c, t, 1.0 if arms == 'veena' else 0.0)
        c.drawLine(95, -605, 150, -720, ap); c.drawCircle(152, -728, 22, P(C(NSKIN)))   # his left hand holds the neck
        if arms == 'point':   # right hand raised, palm out (the curse), towards the viewer's left
            px, py = lerp(-110, -250, point), lerp(-470, -900, point)
            c.drawLine(-95, -605, px, py, ap)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(px - 30, py - 70, px + 30, py + 10), 24, 24), P(C(NSKIN)))
            c.drawLine(px - 10, py - 60, px - 10, py - 100, P(C(NSKIN), 14))
        else:   # plucking the strings near the lower gourd
            pl = math.sin(t * 9) * 8
            c.drawLine(-95, -605, -110, -470, ap); c.drawLine(-110, -470, -20 + pl, -420, ap); c.drawCircle(-15 + pl, -420, 20, P(C(NSKIN)))
    for sx in (-1, 1): c.drawLine(sx * 108, -500, sx * 114, -482, P(C(GOLD), 10))
    c.drawRect(skia.Rect(-24, -665, 24, -620), P(C(NSKIN)))
    if face == 'monkey':
        c.drawCircle(0, cy - 40, 84, P(C('#1A1020')))
        monkey_face(c, 0, cy, 80, NFUR, NFC, 'open', (look, 0), talk, t, smile=(mood == 'calm'), blink_off=blink_off)
        if mood == 'stern':
            for sx in (-1, 1): c.drawLine(sx * 48, cy - 44, sx * 12, cy - 28, P(C('#3A1A08'), 8))
    else:
        hp0 = skia.Path(); hp0.addCircle(0, cy - 8, 82); c.drawPath(hp0, P(C('#1A1020')))
        calm_face(c, 0, cy, 76, NSKIN, mood, talk, t, look, tilak=None, closed=closed)
        hp = skia.Path(); hp.moveTo(-80, cy - 5); hp.quadTo(-82, cy - 92, 0, cy - 86); hp.quadTo(82, cy - 92, 80, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 60); hp.quadTo(-40, cy - 66, -80, cy - 5)
        c.drawPath(hp, P(C('#1A1020')))
        # Vaishnav urdhva-pundra tilak: white U with a red line
        tp = skia.Path(); tp.moveTo(-14, cy - 62); tp.lineTo(-10, cy - 30); tp.quadTo(0, cy - 22, 10, cy - 30); tp.lineTo(14, cy - 62)
        c.drawPath(tp, P(C('#FFFFFF'), 6)); c.drawLine(0, cy - 58, 0, cy - 34, P(C('#D50000'), 5))
    # top knot (shikha bun) with a small tulsi-bead band
    c.drawCircle(0, cy - 104, 40, P(C('#1A1020'))); c.drawOval(skia.Rect(-26, cy - 158, 26, cy - 112), P(C('#1A1020')))
    c.drawLine(-36, cy - 92, 36, cy - 92, P(C('#5D3A1A'), 9))
    for sx in (-1, 1): c.drawCircle(sx * 80, cy + 24, 10, P(C('#FFC107')))
    c.restore()

def kamdev(c, x, gy, s, t, draw=0.0):
    """Kamdev: fair, pink dhoti, green angavastra, sugarcane bow with flower arrows (drawn simply, facing left)."""
    c.save(); c.translate(x, gy); c.scale(-s, s)   # mirrored so the bow points left (towards Narad ji)
    prince(c, 0, 0, 1.0, t, skin='#F5D2B0', dhoti='#EC407A', sash='#43A047', mood='calm', look=-1, bow=True)
    c.restore()

def flower_arrow(c, x, y, ang, s=1.0, a=1.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    if a < 1: c.saveLayerAlpha(None, int(255 * clamp(a)))
    c.drawLine(-90, 0, 40, 0, P(C('#8BC34A'), 6))
    for k in range(5):
        aa = k / 5 * math.tau; c.drawCircle(52 + math.cos(aa) * 14, math.sin(aa) * 14, 11, P(C('#F06292')))
    c.drawCircle(52, 0, 9, P(C('#FFEB3B')))
    if a < 1: c.restore()
    c.restore()

PSKIN = '#EDC09A'
def princess(c, x, gy, s=1.0, t=0.0, garland=True, look=0.0):
    """Vishwamohini: red saree with gold border, gold tiara + maang tikka, long braid, varmala held in front."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-62, cy - 20, 62, cy + 260), 40, 40), P(C('#1A1020')))   # braid behind
    sr = skia.Path(); sr.moveTo(-90, -440); sr.lineTo(90, -440); sr.lineTo(150, 0); sr.lineTo(-150, 0); sr.close()
    c.drawPath(sr, P(C('#C2185B'))); c.drawRect(skia.Rect(-150, -34, 150, 0), P(C(GOLD)))
    for k in range(5): c.drawLine(-60 + k * 30, -430, -90 + k * 45, -40, P(C('#E0B44A', 120), 4))
    tor = skia.Path(); tor.moveTo(-92, -640); tor.quadTo(0, -665, 92, -640); tor.lineTo(84, -430); tor.lineTo(-84, -430); tor.close()
    c.drawPath(tor, P(C('#880E4F')))
    pl = skia.Path(); pl.moveTo(-92, -640); pl.lineTo(-40, -650); pl.lineTo(90, -440); pl.lineTo(50, -430); pl.close(); c.drawPath(pl, P(C('#E91E63')))
    c.drawLine(-40, -650, 90, -440, P(C(GOLD), 8))
    c.drawArc(skia.Rect(-55, -700, 55, -600), 20, 140, False, P(C('#FFC107'), 9))
    c.drawRect(skia.Rect(-22, -690, 22, -640), P(C(PSKIN)))
    ap = P(C(PSKIN), 26)
    if garland:
        for sx in (-1, 1): c.drawLine(sx * 88, -625, sx * 70, -470, ap); c.drawCircle(sx * 66, -462, 18, P(C(PSKIN)))
        c.drawArc(skia.Rect(-70, -540, 70, -380), 0, 180, False, P(C('#FF8F00'), 16))
        for i in range(7):
            a_ = math.radians(i * 30); c.drawCircle(70 * math.cos(a_), -460 + 80 * math.sin(a_), 11, P(C('#E53935' if i % 2 else '#FFEB3B')))
    else:
        for sx in (-1, 1): c.drawLine(sx * 88, -625, sx * 100, -450, ap); c.drawCircle(sx * 100, -440, 18, P(C(PSKIN)))
    hd = skia.Path(); hd.addCircle(0, cy - 8, 76); c.drawPath(hd, P(C('#1A1020')))
    calm_face(c, 0, cy, 66, PSKIN, 'calm', False, t, look, tilak=None)
    hp = skia.Path(); hp.moveTo(-70, cy - 5); hp.quadTo(-72, cy - 82, 0, cy - 76); hp.quadTo(72, cy - 82, 70, cy - 5); hp.quadTo(36, cy - 58, 0, cy - 50); hp.quadTo(-36, cy - 58, -70, cy - 5)
    c.drawPath(hp, P(C('#1A1020')))
    c.drawCircle(0, cy - 34, 7, P(C('#D50000')))   # bindi
    c.drawLine(0, cy - 76, 0, cy - 50, P(C('#FFC107'), 4)); c.drawCircle(0, cy - 48, 9, P(C('#FFC107')))   # maang tikka
    tr = skia.Path(); tr.moveTo(-60, cy - 70); tr.lineTo(-30, cy - 110); tr.lineTo(0, cy - 90); tr.lineTo(30, cy - 110); tr.lineTo(60, cy - 70); tr.close()
    c.drawPath(tr, P(C('#FFC107')))
    for sx in (-1, 1): c.drawCircle(sx * 68, cy + 24, 11, P(C('#FFC107')))
    c.restore()

def vaikunth_bg(c, t):
    grad_bg(c, '#140F4A', '#3A2A8A', '#FFCF8A', 1400); glow(c, 760, 700, 800, '#FFF3B0', 0.35)
    light_rays(c, 760, 600, t, 0.45, col='#FFF3B0')
    for i in range(6):   # soft clouds of Vaikunth
        x = ((i * 230 + t * 18) % (W + 300)) - 150; y = 1250 + (i % 3) * 40
        c.save(); c.translate(x, y); c.scale(1, 0.35); glow(c, 0, 0, 260, '#FFFFFF', 0.45); c.restore()
    fl = skia.Path(); fl.moveTo(-20, 1300); fl.quadTo(540, 1260, W + 20, 1300); fl.lineTo(W + 20, H); fl.lineTo(-20, H); fl.close()
    c.drawPath(fl, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1280), skia.Point(0, H)], [C('#E8C88A'), C('#4A2A48')])))

def palace_bg(c, t):
    grad_bg(c, '#2A0E2A', '#8A2A3A', '#E89A4A', 1300)
    fl = skia.Path(); fl.moveTo(-20, 1280); fl.quadTo(540, 1250, W + 20, 1280); fl.lineTo(W + 20, H); fl.lineTo(-20, H); fl.close()
    c.drawPath(fl, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1260), skia.Point(0, H)], [C('#C9A060'), C('#3A1A14')])))
    for x in (70, 1010):
        c.drawRect(skia.Rect(x - 40, 300, x + 40, 1280), P(C('#7A2A2A'))); c.drawRect(skia.Rect(x - 52, 280, x + 52, 320), P(C(GOLD)))
        c.drawRect(skia.Rect(x - 52, 1250, x + 52, 1285), P(C(GOLD)))
    for i in range(11):   # marigold toran
        x = lerp(90, 990, i / 10); sw = math.sin(t * 2 + i) * 4
        c.drawArc(skia.Rect(x - 45, 300, x + 45, 370 + sw), 0, 180, False, P(C('#FF8F00'), 12)); c.drawCircle(x, 370 + sw, 13, P(C('#E53935')))

def sita(c, x, gy, s, t, reach=0.0, sad=True):
    """Mata Sita: yellow saree with a red border, red blouse, gold ornaments; reach>0 stretches her right arm to the left."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-62, cy - 20, 62, cy + 240), 40, 40), P(C('#1A1020')))
    sr = skia.Path(); sr.moveTo(-90, -440); sr.lineTo(90, -440); sr.lineTo(150, 0); sr.lineTo(-150, 0); sr.close()
    c.drawPath(sr, P(C('#FBC02D'))); c.drawRect(skia.Rect(-150, -34, 150, 0), P(C('#C62828')))
    tor = skia.Path(); tor.moveTo(-92, -640); tor.quadTo(0, -665, 92, -640); tor.lineTo(84, -430); tor.lineTo(-84, -430); tor.close()
    c.drawPath(tor, P(C('#C62828')))
    pl = skia.Path(); pl.moveTo(-92, -640); pl.lineTo(-40, -650); pl.lineTo(90, -440); pl.lineTo(50, -430); pl.close(); c.drawPath(pl, P(C('#FFD54F')))
    c.drawLine(-40, -650, 90, -440, P(C('#C62828'), 8))
    c.drawArc(skia.Rect(-55, -700, 55, -600), 20, 140, False, P(C('#FFC107'), 9))
    c.drawRect(skia.Rect(-22, -690, 22, -640), P(C(SSKIN)))
    ap = P(C(SSKIN), 26)
    c.drawLine(88, -625, 100, -450, ap); c.drawCircle(100, -440, 18, P(C(SSKIN)))
    hx, hy = lerp(-100, -300, reach), lerp(-450, -560, reach)
    c.drawLine(-88, -625, hx, hy, ap); c.drawCircle(hx, hy, 18, P(C(SSKIN)))
    c.drawLine(lerp(-92, hx, .8) - 4, lerp(-620, hy, .8) - 6, lerp(-92, hx, .8) + 4, lerp(-620, hy, .8) + 6, P(C(GOLD), 10))
    hd = skia.Path(); hd.addCircle(0, cy - 8, 76); c.drawPath(hd, P(C('#1A1020')))
    calm_face(c, 0, cy, 66, SSKIN, 'sad' if sad else 'calm', False, t, -0.8, tilak=None)
    hp = skia.Path(); hp.moveTo(-70, cy - 5); hp.quadTo(-72, cy - 82, 0, cy - 76); hp.quadTo(72, cy - 82, 70, cy - 5); hp.quadTo(36, cy - 58, 0, cy - 50); hp.quadTo(-36, cy - 58, -70, cy - 5)
    c.drawPath(hp, P(C('#1A1020')))
    c.drawCircle(0, cy - 34, 7, P(C('#D50000')))
    c.drawLine(0, cy - 76, 0, cy - 50, P(C('#FFC107'), 4)); c.drawCircle(0, cy - 48, 9, P(C('#FFC107')))
    for sx in (-1, 1): c.drawCircle(sx * 68, cy + 24, 11, P(C('#FFC107')))
    c.restore()



def feather(c, x, y, s=1.0, rot=0.0):
    """mor-pankh (peacock feather) on Krishna's crown."""
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.drawLine(0, 0, 0, -150, P(C('#5D7A2A'), 5))
    vane = skia.Path(); vane.addOval(skia.Rect(-38, -190, 38, -40)); c.drawPath(vane, P(C('#2E7D32')))
    c.drawOval(skia.Rect(-26, -165, 26, -95), P(C('#1E88E5')))
    c.drawOval(skia.Rect(-17, -152, 17, -108), P(C('#FFC107')))
    c.drawOval(skia.Rect(-10, -142, 10, -116), P(C('#0D2C6B')))
    c.restore()

def flute_(c, x0, y0, x1, y1):
    c.drawLine(x0, y0, x1, y1, P(C('#8D5A1C'), 14))
    for k in range(5):
        u = 0.3 + k * 0.1; c.drawCircle(lerp(x0, x1, u), lerp(y0, y1, u), 3, P(C('#3E2208')))
    c.drawLine(lerp(x0, x1, .08), lerp(y0, y1, .08), lerp(x0, x1, .14), lerp(y0, y1, .14), P(C('#D50000'), 16))

KSKIN = '#3E6FCB'


# ================= story 26: how Shri Banke Bihari ji appeared (Nidhivan, Swami Haridas ji) =================
SSKIN = '#EDC09A'
KSKIN = '#3E6FCB'
BSKIN = '#3B4675'     # Bihari ji: shyam (dark) vigrah
RSKIN = '#F2C49A'     # Radha ji

def krishna(c, x, gy, s=1.0, t=0.0, aura=0.0, look=0.0, skin=KSKIN, dress='#FFC107', sash='#FF8F00', line='#0E0A28',
            tribhang=0.0, crown_col=GOLD, heavy=False):
    """Shri Krishna playing the flute (crown + mor-pankh, vaijayanti mala). tribhang tilts hips/torso/head (Banke = bent
    in three places). heavy = Bihari ji's shringar: big gold crown, extra garlands, rich poshak."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    if aura > 0:
        glow(c, 0, cy, 340, '#FFE7A8', 0.7 * aura)
        c.drawCircle(0, cy, 195, P(C('#FFD54F', int(170 * aura)), 8))
    c.save(); c.rotate(-4 * tribhang)   # legs/lower body lean one way
    if heavy:   # flared poshak (ghagra-style jama) of Bihari ji
        pk = skia.Path(); pk.moveTo(-90, -440); pk.lineTo(90, -440); pk.lineTo(190, -20); pk.quadTo(0, 10, -190, -20); pk.close()
        c.drawPath(pk, P(C(dress)))
        for k in range(3): c.drawLine(-180 + k * 4, -40 - k * 22, 180 - k * 4, -40 - k * 22, P(C(GOLD), 8))
        for k in range(6): c.drawLine(-60 + k * 24, -430, -150 + k * 60, -60, P(C(GOLD, 110), 3))
        for sx in (-1, 1): c.drawOval(skia.Rect(sx * 45 - 32, -30, sx * 45 + 32, 4), P(C(skin)))
    c.restore()
    c.save(); c.rotate(3 * tribhang)    # torso the other way
    if heavy:
        tor = skia.Path(); tor.moveTo(-102, -620); tor.quadTo(0, -645, 102, -620); tor.lineTo(86, -420); tor.lineTo(-86, -420); tor.close()
        c.drawPath(tor, P(C(dress))); c.drawRect(skia.Rect(-92, -446, 92, -416), P(C(GOLD)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-26, -680, 26, -615), 18, 18), P(C(skin)))
    else:
        body(c, skin, dress, sash, border='#E65100')
    for j, (rx, col_) in enumerate(((78, ['#E53935', '#FFFFFF', '#FFB300']), (60, ['#FF8F00', '#FFEB3B']), (96, ['#F06292', '#FFFFFF']))):
        if j and not heavy: break
        for i in range(13):   # vaijayanti mala (+ two marigold/rose garlands for Bihari ji)
            a = math.pi * (0.08 + 0.84 * i / 12)
            c.drawCircle(math.cos(a) * rx, -650 + math.sin(a) * (210 + 40 * j), 10 if j == 0 else 12, P(C(col_[i % len(col_)])))
    arm(c, skin, -96, -600, -40, -700); arm(c, skin, 96, -600, 150, -690)
    flute_(c, -10, cy + 46, 260, cy + 120)
    c.restore()
    c.save(); c.translate(0, cy); c.rotate(-3 * tribhang); c.translate(0, -cy)   # head tilts
    for sx in (-1, 1):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(min(sx * 62, sx * 100), cy - 40, max(sx * 62, sx * 100), cy + 120), 20, 20), P(C('#120A20')))
    calm_face(c, 0, cy, 78, skin, 'calm', False, t, look, tilak='#FFC107', line=line)
    if skin == BSKIN:   # gentle highlights so the dark face reads
        c.drawArc(skia.Rect(-60, cy - 60, 60, cy + 70), 200, 60, False, P(C('#5A6A9A', 120), 6))
    hp = skia.Path(); hp.moveTo(-80, cy - 5); hp.quadTo(-82, cy - 92, 0, cy - 86); hp.quadTo(82, cy - 92, 80, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 60); hp.quadTo(-40, cy - 66, -80, cy - 5)
    c.drawPath(hp, P(C('#120A20')))
    for sx in (-1, 1):
        c.drawCircle(sx * 80, cy + 26, 15, P(C('#FFC107'))); c.drawCircle(sx * 80, cy + 26, 6, P(C('#E53935')))
    if heavy:
        crown(c, cy - 22, 80, 140, col=crown_col)
        c.drawCircle(-50, cy - 120, 8, P(C('#43A047'))); c.drawCircle(50, cy - 120, 8, P(C('#43A047')))
        feather(c, 34, cy - 180, 1.1, 14 + 3 * math.sin(t * 2))
    else:
        crown(c, cy - 22, 62, 100)
        feather(c, 28, cy - 140, 0.95, 18 + 3 * math.sin(t * 2))
    c.restore()
    c.restore()

def radha(c, x, gy, s=1.0, t=0.0, aura=0.0, look=0.0):
    """Shri Radha ji: fair, red-pink lehenga with gold border, pink odhni over the head, gold ornaments; hands in a gentle pose."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    if aura > 0:
        glow(c, 0, cy, 330, '#FFE0F0', 0.6 * aura); c.drawCircle(0, cy, 185, P(C('#FFD54F', int(150 * aura)), 7))
    od = skia.Path(); od.moveTo(-100, cy - 70); od.quadTo(0, cy - 140, 100, cy - 70); od.lineTo(140, -430); od.lineTo(-140, -430); od.close()
    c.drawPath(od, P(C('#EC407A')))   # odhni behind
    sr = skia.Path(); sr.moveTo(-90, -440); sr.lineTo(90, -440); sr.lineTo(170, 0); sr.quadTo(0, 20, -170, 0); sr.close()
    c.drawPath(sr, P(C('#C2185B'))); c.drawRect(skia.Rect(-170, -30, 170, 0), P(C(GOLD)))
    for k in range(7): c.drawLine(-60 + k * 20, -430, -150 + k * 50, -40, P(C(GOLD, 110), 3))
    tor = skia.Path(); tor.moveTo(-92, -640); tor.quadTo(0, -665, 92, -640); tor.lineTo(84, -430); tor.lineTo(-84, -430); tor.close()
    c.drawPath(tor, P(C('#AD1457'))); c.drawRect(skia.Rect(-90, -446, 90, -420), P(C(GOLD)))
    c.drawRect(skia.Rect(-22, -690, 22, -640), P(C(RSKIN)))
    c.drawArc(skia.Rect(-58, -705, 58, -590), 20, 140, False, P(C('#FFC107'), 10))
    ap = P(C(RSKIN), 26)
    c.drawLine(-88, -625, -110, -470, ap); c.drawLine(-110, -470, -40, -520, ap); c.drawCircle(-36, -522, 18, P(C(RSKIN)))
    c.drawLine(88, -625, 110, -470, ap); c.drawLine(110, -470, 40, -540, ap); c.drawCircle(36, -545, 18, P(C(RSKIN)))
    c.drawCircle(0, cy - 8, 76, P(C('#1A1020')))
    calm_face(c, 0, cy, 66, RSKIN, 'calm', False, t, look, tilak=None)
    hp = skia.Path(); hp.moveTo(-70, cy - 5); hp.quadTo(-72, cy - 82, 0, cy - 76); hp.quadTo(72, cy - 82, 70, cy - 5); hp.quadTo(36, cy - 58, 0, cy - 50); hp.quadTo(-36, cy - 58, -70, cy - 5)
    c.drawPath(hp, P(C('#1A1020')))
    ov = skia.Path(); ov.moveTo(-86, cy + 40); ov.quadTo(-96, cy - 110, 0, cy - 112); ov.quadTo(96, cy - 110, 86, cy + 40); ov.quadTo(70, cy - 80, 0, cy - 84); ov.quadTo(-70, cy - 80, -86, cy + 40)
    c.drawPath(ov, P(C('#F06292'))); c.drawPath(ov, P(C(GOLD), 4))   # odhni edge over the head
    c.drawCircle(0, cy - 34, 7, P(C('#D50000')))
    c.drawLine(0, cy - 80, 0, cy - 52, P(C('#FFC107'), 4)); c.drawCircle(0, cy - 50, 9, P(C('#FFC107')))
    c.drawCircle(20, cy + 12, 4, P(C('#FFC107')))   # nath
    for sx in (-1, 1): c.drawCircle(sx * 68, cy + 24, 12, P(C('#FFC107')))
    c.restore()

HSKIN = '#E8B890'
def haridas(c, x, gy, s=1.0, t=0.0, arms='veena', sing=True, closed=True, look=0.0, aura=0.0):
    """Swami Haridas ji: elderly rasik saint, white hair and long white beard, white dhoti and shawl, tulsi kanthi,
    Vaishnav tilak; plays the tanpura/veena (arms='veena') or prays with folded hands (arms='namaste')."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -700
    if aura > 0: glow(c, 0, cy, 260, '#FFE7A8', 0.5 * aura)
    dh = skia.Path(); dh.moveTo(-88, -430); dh.lineTo(88, -430); dh.lineTo(112, -30); dh.lineTo(-112, -30); dh.close()
    c.drawPath(dh, P(C('#F5F0E6'))); c.drawRect(skia.Rect(-112, -52, 112, -30), P(C('#E0B44A')))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 45 - 32, -34, sx * 45 + 32, 0), P(C(HSKIN)))
    tor = skia.Path(); tor.moveTo(-100, -620); tor.quadTo(0, -645, 100, -620); tor.lineTo(86, -420); tor.lineTo(-86, -420); tor.close()
    c.drawPath(tor, P(C(HSKIN)))
    sh = skia.Path(); sh.moveTo(-104, -625); sh.quadTo(0, -600, 104, -625); sh.lineTo(110, -440); sh.lineTo(60, -430); sh.lineTo(0, -560); sh.lineTo(-60, -430); sh.lineTo(-110, -440); sh.close()
    c.drawPath(sh, P(C('#FFF8E1'))); c.drawPath(sh, P(C('#E0B44A'), 4))
    for i in range(11):
        a = math.pi * (0.15 + 0.7 * i / 10); c.drawCircle(math.cos(a) * 40, -640 + math.sin(a) * 34, 6, P(C('#6A3A1A')))
    ap = P(C(HSKIN), 30)
    if arms == 'namaste':
        for sx in (-1, 1): c.drawLine(sx * 95, -605, sx * 120, -470, ap); c.drawLine(sx * 120, -470, sx * 22, -520, ap)
        pm = skia.Path(); pm.moveTo(0, -610); pm.quadTo(36, -550, 26, -500); pm.lineTo(-26, -500); pm.quadTo(-36, -550, 0, -610); pm.close()
        c.drawPath(pm, P(C(HSKIN)))
    else:
        veena(c, t, 1.0)
        c.drawLine(95, -605, 150, -720, ap); c.drawCircle(152, -728, 22, P(C(HSKIN)))
        pl = math.sin(t * 9) * 8
        c.drawLine(-95, -605, -110, -470, ap); c.drawLine(-110, -470, -20 + pl, -420, ap); c.drawCircle(-15 + pl, -420, 20, P(C(HSKIN)))
    c.drawRect(skia.Rect(-24, -665, 24, -620), P(C(HSKIN)))
    c.drawCircle(0, cy - 8, 82, P(C('#ECEFF1')))
    calm_face(c, 0, cy, 76, HSKIN, 'calm', False, t, look, tilak=None, closed=closed, mouth_on=False)
    bd = skia.Path(); bd.moveTo(-74, cy + 10); bd.quadTo(-80, cy + 170, 0, cy + 210); bd.quadTo(80, cy + 170, 74, cy + 10)
    bd.quadTo(60, cy + 60, 30, cy + 52); bd.quadTo(0, cy + 72, -30, cy + 52); bd.quadTo(-60, cy + 60, -74, cy + 10); bd.close()
    c.drawPath(bd, P(C('#F2F2F2'))); c.drawPath(bd, P(C('#C8C8C8'), 3))
    for sx in (-1, 1):
        ms = skia.Path(); ms.moveTo(0, cy + 32); ms.quadTo(sx * 30, cy + 24, sx * 48, cy + 46); c.drawPath(ms, P(C('#FFFFFF'), 10))
    my = cy + 46
    if sing:
        o = 0.5 + 0.5 * abs(math.sin(t * 5)); c.drawOval(skia.Rect(-14, my, 14, my + 8 + 14 * o), P(C('#5A1E10')))
    else:
        c.drawArc(skia.Rect(-20, my - 8, 20, my + 10), 20, 140, False, P(C('#5A1E10'), 5))
    hp = skia.Path(); hp.moveTo(-80, cy - 5); hp.quadTo(-82, cy - 92, 0, cy - 86); hp.quadTo(82, cy - 92, 80, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 60); hp.quadTo(-40, cy - 66, -80, cy - 5)
    c.drawPath(hp, P(C('#ECEFF1')))
    c.drawCircle(0, cy - 100, 36, P(C('#ECEFF1')))
    tp = skia.Path(); tp.moveTo(-14, cy - 62); tp.lineTo(-10, cy - 30); tp.quadTo(0, cy - 22, 10, cy - 30); tp.lineTo(14, cy - 62)
    c.drawPath(tp, P(C('#FFF3C0'), 6)); c.drawLine(0, cy - 58, 0, cy - 34, P(C('#D50000'), 5))
    c.restore()

FIREFLY = [(random.Random(i * 11 + 3).uniform(40, W - 40), random.Random(i * 5 + 9).uniform(700, 1300), random.Random(i).uniform(0, 6.28)) for i in range(18)]
def nidhivan_bg(c, t, divine=0.0):
    """Nidhivan at night: deep indigo sky, full moon, stars, low twisted tulsi/creeper trees, fireflies."""
    grad_bg(c, '#060824', '#1E1E5A', '#3A2A5A', 1350); twinkle(c, t, 0.9, 900)
    c.drawCircle(860, 330, 62, P(C('#FFF3D6', 235))); glow(c, 860, 330, 240, '#FFF3D6', 0.25)
    if divine > 0: glow(c, 540, 760, 900, '#FFE7A8', 0.35 * divine)
    for i in range(9):   # twisted, low Nidhivan trees
        x = i * 135 - 20; h = 300 + (i * 37) % 110
        tr = skia.Path(); tr.moveTo(x - 20, 1340); tr.quadTo(x + 30, 1340 - h * .5, x - 10, 1340 - h)
        c.drawPath(tr, P(C('#2A1A24'), 18))
        for k in range(3):
            c.drawCircle(x - 10 + (k - 1) * 70, 1340 - h - 10 + (k % 2) * 40, 80, P(C('#1A3A2A' if k % 2 else '#22442E')))
    c.drawRect(skia.Rect(0, 1320, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1320), skia.Point(0, H)], [C('#3A2A30'), C('#140C14')])))
    for i, (x, y, ph) in enumerate(FIREFLY):
        xx = x + 30 * math.sin(t * 0.8 + ph); yy = y + 20 * math.cos(t * 1.1 + ph)
        glow(c, xx, yy, 18, '#FFF59D', 0.5 + 0.4 * math.sin(t * 3 + ph))

def swirl(c, x, y, t, a=1.0, r=300):
    """golden ribbon of light spiralling round the Divine Couple (periodic)."""
    for k in range(26):
        ang = t * 2.2 + k * 0.38; rr = r * (0.55 + 0.45 * math.sin(k * 0.5 + t))
        glow(c, x + math.cos(ang) * rr, y + math.sin(ang) * rr * 0.55, 34, '#FFE082', 0.55 * a * (1 - k / 30))
    for j in range(5):
        ang = -t * 1.5 + j * 1.25; sparkle(c, x + math.cos(ang) * r * 0.9, y + math.sin(ang) * r * 0.5, 22, a, '#FFFFFF')

def petals_fall(c, t, a=1.0, n=14):
    for i in range(n):
        q = (t * 0.25 + i / n) % 1.0
        x = (i * 173) % W + 40 * math.sin(t * 2 + i); y = lerp(-40, 1350, q)
        c.save(); c.translate(x, y); c.rotate(t * 90 + i * 40)
        c.drawOval(skia.Rect(-12, -7, 12, 7), P(C('#FF8F00' if i % 2 else '#E91E63', int(230 * a)))); c.restore()

def shrine(c, t, curtain=0.0):
    """Bihari ji's temple sanctum: carved gold arch, marigold strings, deep red curtain (curtain 0 open .. 1 closed)."""
    c.drawRect(skia.Rect(0, 0, W, H), P(C('#2A0A14')))
    ar = skia.Path(); ar.moveTo(110, 1330); ar.lineTo(110, 600); ar.quadTo(110, 330, 540, 300); ar.quadTo(970, 330, 970, 600); ar.lineTo(970, 1330); ar.close()
    c.drawPath(ar, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 300), skia.Point(0, 1330)], [C('#5A1E3A'), C('#C2185B')])))
    glow(c, 540, 820, 600, '#FFD58A', 0.35)
    c.drawPath(ar, P(C(GOLD), 26)); c.drawPath(ar, P(C('#8A5A10'), 4))
    for i in range(12):
        x = lerp(140, 940, i / 11); c.drawLine(x, 300 + 40 * abs(math.sin((i - 5.5) / 4)), x, 560 + 30 * math.sin(t * 2 + i) * 0.1, P(C('#FF8F00'), 10))
        for k in range(6): c.drawCircle(x, 360 + k * 36, 11, P(C('#FFB300' if k % 2 else '#FF6F00')))
    c.drawRect(skia.Rect(60, 1300, 1020, 1360), P(C(GOLD)))

def curtain(c, k, t):
    if k <= 0: return
    for sx in (-1, 1):
        w = 440 * k
        x0 = 100 if sx < 0 else 980 - w
        cp = skia.Path(); cp.addRect(skia.Rect(x0, 300, x0 + w, 1320))
        c.drawPath(cp, P(C('#B71C1C')))
        for j in range(6): c.drawLine(x0 + w * (j + .5) / 6, 300, x0 + w * (j + .5) / 6 + 6 * math.sin(t * 3 + j), 1320, P(C('#7F0000'), 10))
        c.drawRect(skia.Rect(x0, 1280, x0 + w, 1320), P(C(GOLD)))

def devotees(c, t):
    for i, (x, col) in enumerate(((170, '#FF8F00'), (380, '#E91E63'), (620, '#FFC107'), (860, '#7B1FA2'))):
        listener(c, x + 4 * math.sin(t * 2 + i), 1500, 0.8, col, shawl=None)


def bihari_darshan(c, t, petals=True):
    """Shri Banke Bihari ji as in the Vrindavan temple: shyam (black) vigrah seen close, big lotus eyes, gold tilak,
    tall jewelled mukut with the chandrika (peacock feather) tilted to one side, flute, rich poshak heaped with
    marigold/rose/mogra garlands, on a silver singhasan under the gold arch, lamps and petals."""
    shrine(c, t)
    glow(c, 540, 760, 640, '#FFE7A8', 0.45)
    light_rays(c, 540, 700, t, 0.3, col='#FFF3B0')
    # silver singhasan back
    sb = skia.Path(); sb.moveTo(230, 1290); sb.lineTo(230, 720); sb.quadTo(230, 470, 540, 450); sb.quadTo(850, 470, 850, 720); sb.lineTo(850, 1290); sb.close()
    c.drawPath(sb, P(C('#C9CED8'))); c.drawPath(sb, P(C('#8A92A6'), 8))
    for k in range(9):
        a = math.pi * (1.05 + 0.9 * k / 8); c.drawCircle(540 + 290 * math.cos(a), 740 + 270 * math.sin(a), 16, P(C('#EEF1F6')))
    cx, cy, r = 540, 720, 150
    # poshak (body) with embroidery
    ps = skia.Path(); ps.moveTo(cx - 150, cy + 120); ps.quadTo(cx - 290, cy + 380, cx - 260, 1290); ps.lineTo(cx + 260, 1290); ps.quadTo(cx + 290, cy + 380, cx + 150, cy + 120); ps.close()
    c.drawPath(ps, P(C('#F06292')))
    for k in range(5): c.drawLine(cx - 250 + k * 5, 1250 - k * 40, cx + 250 - k * 5, 1250 - k * 40, P(C(GOLD), 7))
    for k in range(18):
        x = cx - 200 + (k % 6) * 80; y = 950 + (k // 6) * 90
        c.drawCircle(x, y, 9, P(C(GOLD)))
    # garlands heaped on the chest
    for j, (rx, ry, cols, rr) in enumerate(((170, 330, ('#FF8F00', '#FFB300'), 22), (140, 260, ('#E53935', '#FFFFFF'), 18), (110, 190, ('#FFFFFF', '#FFF9C4'), 14))):
        for i in range(19):
            a = math.pi * (0.06 + 0.88 * i / 18)
            c.drawCircle(cx + rx * math.cos(a), cy + 110 + ry * math.sin(a) * 0.9, rr, P(C(cols[i % 2])))
    # hands + flute across the chest
    c.drawLine(cx - 160, cy + 330, cx + 240, cy + 250, P(C('#8D5A1C'), 20))
    for k in range(5): c.drawCircle(cx - 40 + k * 45, cy + 306 - k * 9, 4, P(C('#3E2208')))
    for hx_, hy_ in ((cx - 80, cy + 316), (cx + 130, cy + 272)):
        c.drawOval(skia.Rect(hx_ - 34, hy_ - 26, hx_ + 34, hy_ + 26), P(C('#1E1E2A')))
        c.drawLine(hx_ - 30, hy_ + 10, hx_ + 30, hy_ + 10, P(C(GOLD), 8))
    # face: black vigrah
    c.drawCircle(cx, cy, r, P(C('#1C1C26')))
    c.drawArc(skia.Rect(cx - r * .85, cy - r * .85, cx + r * .85, cy + r * .85), 200, 55, False, P(C('#4A4A60', 150), 10))
    for sx in (-1, 1):   # big lotus eyes with white and gold-lined lids
        ex, ey = cx + sx * 62, cy - 10
        e = skia.Path(); e.moveTo(ex - 48, ey + 4); e.quadTo(ex, ey - 46, ex + 48, ey - 4 * sx * 0 - 2); e.quadTo(ex, ey + 34, ex - 48, ey + 4)
        c.drawPath(e, P(C('#FFFFFF')))
        c.drawCircle(ex + sx * 2, ey - 4, 19, P(C('#0A0A10'))); c.drawCircle(ex + sx * 2 + 6, ey - 11, 6, P(C('#FFFFFF')))
        c.drawPath(e, P(C(GOLD), 4))
    # gold tilak (urdhva pundra) + red dot, small nose and red lips
    tp = skia.Path(); tp.moveTo(cx - 22, cy - 120); tp.lineTo(cx - 14, cy - 60); tp.quadTo(cx, cy - 48, cx + 14, cy - 60); tp.lineTo(cx + 22, cy - 120)
    c.drawPath(tp, P(C('#FFC107'), 9)); c.drawCircle(cx, cy - 72, 7, P(C('#D50000')))
    c.drawLine(cx, cy + 10, cx - 6, cy + 46, P(C('#3A3A50'), 5))
    lp = skia.Path(); lp.moveTo(cx - 34, cy + 76); lp.quadTo(cx, cy + 100, cx + 34, cy + 76); lp.quadTo(cx, cy + 86, cx - 34, cy + 76)
    c.drawPath(lp, P(C('#D32F2F')))
    c.drawCircle(cx + 18, cy + 58, 7, P(C('#FFFFFF')))   # heera (diamond) under the nose
    for sx in (-1, 1):   # big kundal
        c.drawCircle(cx + sx * 150, cy + 40, 28, P(C('#FFC107'))); c.drawCircle(cx + sx * 150, cy + 40, 11, P(C('#E53935')))
        for k in range(3): c.drawCircle(cx + sx * 150, cy + 80 + k * 20, 7, P(C('#FFFFFF')))
    # tall jewelled mukut + side chandrika
    mk = skia.Path(); mk.moveTo(cx - 170, cy - 95); mk.lineTo(cx - 150, cy - 230); mk.quadTo(cx, cy - 330, cx + 150, cy - 230); mk.lineTo(cx + 170, cy - 95); mk.quadTo(cx, cy - 150, cx - 170, cy - 95)
    c.drawPath(mk, P(C('#FFB300'))); c.drawPath(mk, P(C('#8A5A10'), 5))
    for k in range(7):
        x = cx - 120 + k * 40; c.drawCircle(x, cy - 150 - 30 * math.sin(math.pi * k / 6), 13, P(C(['#E53935', '#43A047', '#1E88E5'][k % 3])))
    for k in range(9): c.drawCircle(cx - 160 + k * 40, cy - 104 - 8 * math.sin(math.pi * k / 8), 7, P(C('#FFFFFF')))
    c.drawCircle(cx, cy - 250, 22, P(C('#E53935'))); c.drawCircle(cx, cy - 250, 22, P(C(GOLD), 5))
    feather(c, cx - 120, cy - 210, 1.5, -28 + 3 * math.sin(t * 1.5))
    for k in range(6):   # pearl strings hanging from the mukut
        x = cx - 175 + k * 6 if k < 3 else cx + 175 - (k - 3) * 6
        c.drawLine(x, cy - 95, x, cy - 20, P(C('#FFFFFF'), 4))
    # lamps
    for x in (170, 910):
        c.drawOval(skia.Rect(x - 45, 1250, x + 45, 1290), P(C(GOLD)))
        fl = 1 + 0.12 * math.sin(t * 9 + x)
        glow(c, x, 1215, 70, '#FFB74D', 0.7)
        f = skia.Path(); f.moveTo(x, 1250 - 50 * fl); f.quadTo(x + 18, 1235, x, 1250); f.quadTo(x - 18, 1235, x, 1250 - 50 * fl); c.drawPath(f, P(C('#FFD54F')))
    if petals: petals_fall(c, t, 0.9)

# ---------- scenes ----------
def couple(c, t, cx=540, gy=1300, s=0.78, gap=170, a=1.0):
    radha(c, cx - gap, gy, s, t, aura=0.7 * a, look=0.8)
    krishna(c, cx + gap, gy, s, t, aura=0.7 * a, look=-0.8, tribhang=0.6)

def hook_scene(c, t):
    nidhivan_bg(c, t, 0.8)
    swirl(c, 540, 760, t, 1.0, 360)
    g = 150 + 25 * math.sin(t * 2.5)
    couple(c, t, 560, 1290, 0.8, g)
    glow(c, 560, 760, 220, '#FFF6D0', 0.35 + 0.15 * math.sin(t * 5))
    haridas(c, 150, 1450, 0.45, t, arms='veena', sing=True)
    petals_fall(c, t, 0.9)

def hook_title(c, t, a=1.0):
    draw_img(c, T('h1', 'एक मूर्ति, दो भगवान?', 96, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=11), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'
    if cover:
        c.save(); c.translate(0, -300)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((975, 330), (105, 330)))
    else:
        hook_title(c, t); qmarks(c, t, 0.2, pos=((985, 520), (95, 520)))

def notes(c, t, x0=330, y0=760):
    for j in range(4):
        q = (t * 0.6 + j * 0.25) % 1.0
        nx, ny = x0 + 120 * q + 30 * math.sin(t * 3 + j), lerp(y0, y0 - 380, q); na = int(255 * (1 - q))
        c.drawOval(skia.Rect(nx - 22, ny - 14, nx + 22, ny + 14), P(C('#FFE69A', na)))
        c.drawLine(nx + 19, ny, nx + 19, ny - 70, P(C('#FFE69A', na), 7)); c.drawLine(nx + 19, ny - 70, nx + 44, ny - 50, P(C('#FFE69A', na), 7))

def s_nidhivan(c, t, Tt, L):
    nidhivan_bg(c, t)
    haridas(c, 460, 1340, 0.95, t, arms='veena', sing=True)
    notes(c, t, 560, 720)
    label(c, 'l_n', 'निधिवन', t, 150, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def s_pukar(c, t, Tt, L):
    """close on Haridas ji, eyes open, looking up and calling; a first glow starts in the sky."""
    nidhivan_bg(c, t, 0.3 + 0.3 * clamp(t / Tt))
    glow(c, 820, 420, 300, '#FFF3B0', 0.3 + 0.3 * clamp(t / Tt))
    haridas(c, 470, 1820, 1.45, t, arms='namaste', sing=sp(L, 0, t), closed=False, look=0.6)
    label(c, 'l_pu', 'हे श्यामा-श्याम!', t, 120, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def s_prakat(c, t, Tt, L):
    at = L[0][0] + (L[0][1] - L[0][0]) * 0.35
    nidhivan_bg(c, t, clamp((t - at) / 0.5))
    k = ease(clamp((t - at) / 0.6))
    glow(c, 680, 820, 520, '#FFF3B0', 0.25 + 0.6 * k * (1.3 - k))
    if k > 0:
        c.saveLayerAlpha(None, int(255 * k)); swirl(c, 690, 760, t * 0.6, 0.6, 280); couple(c, t, 700, 1260, 0.66, 130); c.restore()
    haridas(c, 210, 1350, 0.75, t, arms='namaste', sing=False, closed=False, look=1)
    label(c, 'l_pk', 'प्रकट!', t, 160, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_santo(c, t, Tt, L):
    """Haridas ji speaks humbly to the Divine Couple; gold ornaments shimmer and fade above Radha ji."""
    nidhivan_bg(c, t, 0.9)
    couple(c, t, 680, 1260, 0.66, 130)
    for j in range(5):   # ornaments he cannot afford: glinting, fading
        a_ = 0.5 + 0.5 * math.sin(t * 2 + j)
        x = 470 + j * 80; y = 470 + 30 * math.sin(t * 1.5 + j)
        c.drawCircle(x, y, 24, P(C('#FFC107', int(220 * a_)), 7)); sparkle(c, x + 14, y - 14, 14, a_, '#FFFFFF')
    haridas(c, 210, 1350, 0.75, t, arms='namaste', sing=sp(L, 0, t), closed=False, look=1)
    label(c, 'l_s', 'मैं तो संत हूँ', t, 120, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def s_prarthana(c, t, Tt, L):
    nidhivan_bg(c, t, 0.9)
    swirl(c, 660, 760, t * 0.6, 0.6, 300)
    couple(c, t, 680, 1250, 0.68, 140 - 30 * ease(clamp(t / Tt)))
    haridas(c, 230, 1360, 0.8, t, arms='namaste', sing=sp(L, 0, t), closed=False, look=1)
    label(c, 'l_p', 'प्रार्थना', t, 150, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def merge_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.32

def s_reveal(c, t, Tt, L):
    mt = merge_time(L)
    nidhivan_bg(c, t, 1.0)
    if t < mt:
        q = ease(clamp(t / mt))
        swirl(c, 540, 760, t * 1.5, 1.0, 340 - 160 * q)
        a = 1 - 0.5 * q
        c.saveLayerAlpha(None, int(255 * a)); couple(c, t, 540, 1300, 0.8, lerp(110, 10, q)); c.restore()
        glow(c, 540, 760, 200 + 300 * q, '#FFF6D0', 0.4 + 0.5 * q)
    else:
        u = t - mt; k = ease(clamp(u / 0.5))
        light_rays(c, 540, 700, t, 0.6 * k, col='#FFF3B0')
        glow(c, 540, 700, 650, '#FFE7A8', 0.45)
        krishna(c, 540, 1930, 1.45 * (0.92 + 0.08 * k), t, aura=1.0, skin=BSKIN, dress='#E91E63', line='#05040C', tribhang=1.0, heavy=True)
        glow(c, 540, 700, 700, '#FFFFFF', 0.9 * clamp(1 - u / 0.4))
        petals_fall(c, t, k)
    label(c, 'l_r', 'बांके बिहारी!', t, 140, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_parda(c, t, Tt, L):
    shrine(c, t)
    krishna(c, 540, 1300, 0.95, t, aura=0.6, skin=BSKIN, dress='#E91E63', line='#05040C', tribhang=1.0, heavy=True)
    ph = (t / 1.9) % 1.0
    k = ease(clamp((ph - 0.6) / 0.12)) * ease(clamp((0.98 - ph) / 0.12)) if ph > 0.6 else 0.0
    curtain(c, k, t)
    devotees(c, t)
    label(c, 'l_pd', 'पर्दा!', t, 160, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_darshan(c, t, Tt, L):
    """the real temple darshan form; the curtain opens at the start of the scene."""
    bihari_darshan(c, t)
    curtain(c, 1 - ease(clamp(t / 0.6)), t)
    label(c, 'l_d', 'श्री बांके बिहारी', t, 120, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    bihari_darshan(c, t)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 1370, 1020, 1800), 40, 40), P(C('#FFF8EC', 240)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 1370, 1020, 1800), 40, 40), P(C('#C2185B'), 6))
    draw_img(c, T('seekh', 'सीख', 90, fill=(194, 24, 91, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 1450, 1)
    if L:
        a = ease((t - L[-1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[-1][2], 66, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 1630, a)

def s_jai(c, t, Tt, L):
    bihari_darshan(c, t)
    k = ease(clamp((t - (L[0][1] - 0.5)) / 0.3))
    glow(c, 540, 720, 500, '#FFF6D0', 0.35 * k)
    draw_img(c, T('jai', 'जय जय श्री राधे!', 110, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), sw=11), W / 2, 200, 1)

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
    """silent ~1.2 s Subscribe button over Bihari ji's darshan (Akshita: end on the real darshan form, no loop)."""
    bihari_darshan(c, t)
    draw_img(c, T('jai', 'जय जय श्री राधे!', 110, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), sw=11), W / 2, 200, 1)
    k = ease(t / .25)
    c.saveLayerAlpha(None, int(255 * k))
    c.save(); c.translate(W / 2, 1500); c.scale(0.85 + 0.15 * k, 0.85 + 0.15 * k)
    press = Tt * 0.45; done = t > press
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-330, -80, 330, 80), 80, 80), P(C('#7A7A7A' if done else '#E53935')))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-330, -80, 330, 80), 80, 80), P(C('#FFFFFF'), 6))
    icon(c, 'sub', -230, 0)
    c.restore()
    lab = 'SUBSCRIBED' if done else 'SUBSCRIBE'
    draw_img(c, T(('btn', lab), lab, 64, stroke=(0, 0, 0, 0), sw=0), W / 2 + 40, 1504, k)
    c.restore()

FN = dict(hook=s_hook, nidhivan=s_nidhivan, pukar=s_pukar, prakat=s_prakat, santo=s_santo, prarthana=s_prarthana,
          reveal=s_reveal, parda=s_parda, darshan=s_darshan, lesson=s_lesson, jai=s_jai, outro=s_outro)

def grade(c):
    """devotional look (30 Nov 2026): slight warm tint + dark-amber vignette, so scenes read as katha, not a kids' cartoon."""
    c.drawRect(skia.Rect(0, 0, W, H), P(C('#FF8A00', 16)))
    vg = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, 820), 1250,
                    [C('#120600', 0), C('#120600', 0), C('#120600', 160)], [0.0, 0.55, 1.0]))
    c.drawRect(skia.Rect(0, 0, W, H), vg)

def frame(sid, t, Tt, L):
    surf = skia.Surface(W, H); c = surf.getCanvas()
    # v2: something always moves - punch-in on the hook, slow push-in on every other scene, hard cuts (no black fades)
    z = 1 + 0.10 * (1 - ease(t / 0.35)) if sid == 'hook' else 1 + 0.05 * t / max(Tt, .1)
    if sid == 'outro': z = 1.0   # zoom back to the hook's punch-in so the loop is seamless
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
            for tt in ((L[0][0] + 0.8, L[-1][1] - 0.2) if L else (0.4, Tt - 0.05)):
                ims.append(Image.fromarray(frame(sid, tt, Tt, L)).convert('RGB').resize((270, 480)))
        sheet = Image.new('RGB', (270 * 6, 480 * 4))
        for i, im in enumerate(ims): sheet.paste(im, ((i % 6) * 270, (i // 6) * 480))
        sheet.save('sheet.jpg', quality=85); print('total', sum(x[1] for x in tl))
    else:
        which = sys.argv[2:] or [s for s, _, _ in tl]
        for i, (sid, Tt, L) in enumerate(tl):
            if sid in which: print(sid, render_scene(i, sid, Tt, L), flush=True)

