import os as _os, sys as _sys
_ENGINE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'engine')
_sys.path.insert(0, _ENGINE)
import skia, numpy as np, json, math, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
from mart import sparkle as _sp
from gnart import petals
from vart import *
from gart import mouth, nose, blend
from sart import light_rays, ocean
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
        tail = {'lesson': 0.4, 'raja': 0.3, 'hook': 0.15}.get(sid, 0.12)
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


# ---- Ravan from story 18 ----
RSKIN = '#C8946A'; RSKIN2 = '#A8785A'; RLINE = '#1E120A'

def himalaya_bg(c, t, mood='night'):
    """Himalaya at night (indigo sky, stars, moon, pale far peaks) or divine (indigo -> gold with Shiv's light)."""
    if mood == 'night':
        grad_bg(c, '#070A26', '#1E2260', '#5A3A7A', 1350); twinkle(c, t, 0.9, 1000)
        c.drawCircle(880, 300, 58, P(C('#FFF3D6', 235))); glow(c, 880, 300, 230, '#FFF3D6', 0.22)
    else:
        grad_bg(c, '#140F4A', '#4A3AA0', '#FFCF8A', 1350)
        glow(c, 540, 700, 900, '#FFF3B0', 0.4)
    for x0, hgt, col in ((-150, 380, '#3A4270'), (250, 300, '#2E3462'), (620, 420, '#3A4270')):
        m = skia.Path(); m.moveTo(x0, 1300); m.lineTo(x0 + 280, 1300 - hgt); m.lineTo(x0 + 560, 1300); m.close()
        c.drawPath(m, P(C(col)))
        cap = skia.Path(); cap.moveTo(x0 + 200, 1300 - hgt * .72); cap.lineTo(x0 + 280, 1300 - hgt); cap.lineTo(x0 + 360, 1300 - hgt * .72)
        cap.quadTo(x0 + 280, 1300 - hgt * .8, x0 + 200, 1300 - hgt * .72); c.drawPath(cap, P(C('#C8D2F0', 200)))
    c.drawRect(skia.Rect(0, 1290, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1290), skia.Point(0, H)], [C('#8A9AC8'), C('#2A2E52')])))

def kmount(c, cx, by, w, h, t, glw=0.0, a=1.0):
    """Kailash lifted off the ground: dark rock body, snow cap, small flat summit (where Shiv stands), jagged underside.
    by = base line (where Ravan's hands are)."""
    c.save(); c.translate(cx, by)
    hw = w / 2
    if glw > 0: glow(c, 0, -h, 260, '#FFE7A8', 0.7 * glw)
    und = skia.Path(); und.moveTo(-hw, 0)
    for i in range(13):
        u = i / 12; und.lineTo(lerp(-hw, hw, u), 20 + 46 * abs(math.sin(i * 1.7)) * (1 - abs(u - .5)))
    und.lineTo(hw, 0); und.close(); c.drawPath(und, P(C('#2A2234')))
    m = skia.Path(); m.moveTo(-hw, 0); m.lineTo(-hw * .62, -h * .38); m.lineTo(-hw * .5, -h * .33); m.lineTo(-hw * .28, -h * .7)
    m.lineTo(-80, -h); m.lineTo(80, -h); m.lineTo(hw * .3, -h * .66); m.lineTo(hw * .46, -h * .72); m.lineTo(hw * .7, -h * .32); m.lineTo(hw, 0); m.close()
    c.drawPath(m, P(C('#4A5478')))
    lit = skia.Path(); lit.moveTo(-hw, 0); lit.lineTo(-hw * .62, -h * .38); lit.lineTo(-hw * .5, -h * .33); lit.lineTo(-hw * .28, -h * .7); lit.lineTo(-80, -h)
    lit.lineTo(-10, -h); lit.lineTo(-60, -h * .4); lit.lineTo(-hw * .3, 0); lit.close(); c.drawPath(lit, P(C('#6C7AA6')))
    for k in range(5):   # rock ridges
        x0 = lerp(-hw * .7, hw * .7, k / 4); c.drawLine(x0, -h * .08, x0 * .6, -h * .42, P(C('#323A5A'), 5))
    sn = skia.Path(); sn.moveTo(-hw * .33, -h * .62); sn.lineTo(-hw * .28, -h * .7); sn.lineTo(-80, -h); sn.lineTo(80, -h); sn.lineTo(hw * .3, -h * .66)
    for k in range(7):
        x = lerp(hw * .3, -hw * .33, (k + 1) / 7); sn.quadTo(x + 18, -h * (.52 if k % 2 else .6), x, -h * (.6 if k % 2 else .55))
    sn.close(); c.drawPath(sn, P(C('#F2F6FF', int(255 * a))))
    c.drawLine(-80, -h, 80, -h, P(C('#FFFFFF'), 8))
    c.restore()

def side_head(c, hx, hy, r, mood, t, look=0.0):
    c.save(); c.translate(hx, 0)
    hb = skia.Path(); hb.moveTo(-r * 1.05, hy + r * .1); hb.quadTo(-r * 1.2, hy - r * 1.2, 0, hy - r * 1.15); hb.quadTo(r * 1.2, hy - r * 1.2, r * 1.05, hy + r * .1)
    hb.quadTo(r * .9, hy + r * .9, 0, hy + r * .5); hb.quadTo(-r * .9, hy + r * .9, -r * 1.05, hy + r * .1); c.drawPath(hb, P(C('#140C10')))
    closed = mood in ('pain', 'pray')
    calm_face(c, 0, hy, r, RSKIN2, 'sad' if closed else 'stern', False, t, look, tilak=None, closed=closed, line=RLINE, mouth_on=False)
    for sx in (-1, 1):
        mp = skia.Path(); mp.moveTo(0, hy + r * .36); mp.quadTo(sx * r * .4, hy + r * .26, sx * r * .55, hy + r * .5); c.drawPath(mp, P(C('#140C10'), r * .14))
    crown(c, hy + r * .1, r * .72, r * 1.15)
    c.restore()

def ravan(c, x, gy, s=1.0, t=0.0, mood='strain', lift=1.0, tear=0.0):
    """Dashanan Ravan lifting Kailash: ten crowned heads (main + 4 left + 5 right), many arms raised, maroon-black dhoti,
    gold ornaments, Shiv-bhakt tripundra. mood: proud / strain / pain / pray. lift: 1 arms high, 0 pressed down (bent)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    hy = lerp(-960, -1060, lift)   # hand height (mountain base)
    # extra arms (behind, darker), fanned out to the mountain base
    for (ex, ey, hx) in ((300, -800, 330), (390, -760, 470), (450, -700, 600)):
        for sx in (-1, 1):
            arm(c, RSKIN2, sx * 90, -610, sx * ex, lerp(ey + 60, ey, lift), w=26, band=None)
            arm(c, RSKIN2, sx * ex, lerp(ey + 60, ey, lift), sx * hx, hy + 30, w=24, band=GOLD)
    for sx in (-1, 1):   # main arms
        arm(c, RSKIN, sx * 96, -600, sx * 250, lerp(-740, -800, lift), w=32, band=None)
        arm(c, RSKIN, sx * 250, lerp(-740, -800, lift), sx * 170, hy + 20, w=30, band=GOLD)
    body(c, RSKIN, '#3A0E22', '#B71C1C', border=GOLD)
    ar = skia.Path(); ar.moveTo(-92, -612); ar.quadTo(0, -632, 92, -612); ar.lineTo(80, -480); ar.quadTo(0, -462, -80, -480); ar.close()
    c.drawPath(ar, P(C('#8A6A1A'))); c.drawPath(ar, P(C('#5A3A08'), 4))
    for i in range(9): c.drawCircle(-64 + i * 16, -560 + 14 * math.sin(i / 8 * math.pi), 7, P(C(GOLD)))
    # side heads: outermost first
    order = [(-4, 4), (5, 5), (-3, 3), (4, 4), (-2, 2), (3, 3), (-1, 1), (2, 2), (1, 1)]
    for k, d in order:
        side_head(c, k * 88, cy - 6 - d * 5, 54, mood, t, look=0)
    # main head
    r = 84
    hb = skia.Path(); hb.moveTo(-r * 1.08, cy + 10); hb.quadTo(-r * 1.25, cy - r * 1.2, 0, cy - r * 1.15); hb.quadTo(r * 1.25, cy - r * 1.2, r * 1.08, cy + 10)
    hb.quadTo(r * 1.0, cy + r * 1.1, 0, cy + r * .6); hb.quadTo(-r * 1.0, cy + r * 1.1, -r * 1.08, cy + 10); c.drawPath(hb, P(C('#140C10')))
    closed = mood in ('pain', 'pray')
    calm_face(c, 0, cy, r, RSKIN, 'sad' if closed else 'stern', False, t, 0.0, tilak=None, closed=closed, line=RLINE, mouth_on=False)
    for i in range(3): c.drawLine(-40, cy - 66 + i * 10, 40, cy - 66 + i * 10, P(C('#F5F0E8'), 5))   # tripundra
    c.drawCircle(0, cy - 56, 6, P(C('#D50000')))
    my = cy + r * .5
    if mood == 'proud':
        sm = skia.Path(); sm.moveTo(-r * .2, my + 4); sm.quadTo(0, my + 14, r * .24, my - 4); c.drawPath(sm, P(C('#5A1E10'), 5))
    elif mood == 'strain':
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-r * .24, my - 4, r * .24, my + 16), 6, 6), P(C('#FFFFFF')))
        c.drawLine(-r * .24, my + 6, r * .24, my + 6, P(C('#7A3A2A'), 3))
    elif mood == 'pain':
        c.drawOval(skia.Rect(-r * .17, my - 6, r * .17, my + r * .3), P(C('#5A1E10')))
    else:   # pray: singing, mouth gently open
        o = 0.5 + 0.5 * abs(math.sin(t * 6))
        c.drawOval(skia.Rect(-r * .1, my, r * .1, my + r * .1 + r * .1 * o), P(C('#5A1E10')))
    for sx in (-1, 1):   # big curled moustache
        mp = skia.Path(); mp.moveTo(0, cy + r * .36); mp.quadTo(sx * r * .45, cy + r * .22, sx * r * .62, cy + r * .5); mp.quadTo(sx * r * .7, cy + r * .62, sx * r * .58, cy + r * .6)
        c.drawPath(mp, P(C('#140C10'), 13))
        c.drawCircle(sx * r * 1.0, cy + r * .4, 15, P(C(GOLD))); c.drawCircle(sx * r * 1.0, cy + r * .4, 6, P(C('#E53935')))
    crown(c, cy - 20, 78, 150, gem='#E53935')
    c.drawCircle(-40, cy - 160, 7, P(C('#4FC3F7'))); c.drawCircle(40, cy - 160, 7, P(C('#4FC3F7')))
    if tear > 0:
        for j, sx in enumerate((-1, 1)):
            ph = ((t * 0.7 + j * 0.5) % 1.0)
            tx = sx * r * .36; ty = cy - r * .02 + r * .15 + ph * r * .55
            tp = skia.Path(); tp.moveTo(tx, ty - 14); tp.quadTo(tx + 9, ty + 2, tx, ty + 8); tp.quadTo(tx - 9, ty + 2, tx, ty - 14)
            c.drawPath(tp, P(C('#BFE9FF', int(235 * tear)))); c.drawCircle(tx - 2, ty, 2.5, P(C('#FFFFFF', int(255 * tear))))
            glow(c, tx, ty, 26, '#E0F6FF', 0.5 * tear)
    c.restore()


# ================= story 22: Narad's curse -> Sita haran (Ramcharitmanas, Bal Kand) =================
SSKIN = '#EDC09A'

def dusk_sky(c, t):
    grad_bg(c, '#3A1450', '#B8452A', '#FFB35C', 1500)
    glow(c, 820, 520, 520, '#FFE0A0', 0.35)
    for i in range(5):   # drifting clouds
        x = ((i * 260 - t * 60) % (W + 400)) - 200; y = 520 + (i % 3) * 170
        c.save(); c.translate(x, y); c.scale(1, 0.3); glow(c, 0, 0, 240, '#FFD8B0', 0.5); c.restore()

def forest(c, y=1500, col='#2A1420'):
    for i in range(12):
        x = i * 100 - 20; h = 180 + (i * 53) % 120
        p = skia.Path(); p.moveTo(x - 70, y); p.lineTo(x, y - h); p.lineTo(x + 70, y); p.close(); c.drawPath(p, P(C(col)))
    c.drawRect(skia.Rect(0, y - 2, W, H), P(C(col)))

def pushpak(c, x, y, s, t):
    """Pushpak vimaan: golden boat-shaped flying chariot with a swan prow, small canopy and pennant."""
    c.save(); c.translate(x, y); c.scale(s, s)
    for k in range(4): glow(c, -200 + k * 140, 120, 120, '#FFE0A0', 0.25)
    bd = skia.Path(); bd.moveTo(-420, -40); bd.lineTo(360, -40); bd.quadTo(400, 90, 250, 130); bd.lineTo(-300, 130); bd.quadTo(-440, 90, -420, -40); bd.close()
    c.drawPath(bd, P(C('#E0A82A'))); c.drawPath(bd, P(C('#7A4A08'), 6))
    c.drawRect(skia.Rect(-420, -52, 370, -30), P(C('#B71C1C')))
    for k in range(7): c.drawCircle(-330 + k * 105, 45, 20, P(C('#B71C1C'))); c.drawCircle(-330 + k * 105, 45, 9, P(C('#FFE082')))
    sw = skia.Path(); sw.moveTo(-410, -20); sw.quadTo(-560, -60, -520, -200); sw.quadTo(-500, -260, -450, -240)   # swan neck
    c.drawPath(sw, P(C('#F5E6C8'), 34)); c.drawCircle(-455, -245, 28, P(C('#F5E6C8')))
    bk = skia.Path(); bk.moveTo(-480, -250); bk.lineTo(-525, -236); bk.lineTo(-478, -228); bk.close(); c.drawPath(bk, P(C('#FF8F00')))
    c.drawCircle(-450, -252, 5, P(C('#1A0E08')))
    c.drawLine(330, -40, 330, -420, P(C('#7A4A08'), 10))
    fl = skia.Path(); fl.moveTo(330, -420); fl.lineTo(450 + 20 * math.sin(t * 8), -390); fl.lineTo(330, -360); fl.close(); c.drawPath(fl, P(C('#B71C1C')))
    c.restore()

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

def ornaments(c, t, x0, y0, a=1.0):
    """Sita's ornaments falling to the earth (the vanaras later find them): gold rings and a necklace, glinting."""
    for j in range(5):
        q = (t * 0.55 + j * 0.2) % 1.0
        x = x0 - 40 * j * q - 30 * math.sin(t * 3 + j); y = lerp(y0, y0 + 720, q)
        al = a * min(1.0, (1 - q) * 3)
        c.drawCircle(x, y, 18, P(C('#FFC107', int(255 * al)), 7))
        c.drawCircle(x + 10, y - 10, 5, P(C('#FFFFFF', int(230 * al))))
        glow(c, x, y, 50, '#FFE082', 0.5 * al)

def vanara(c, x, gy, s, t, ph=0.0):
    """simple vanara (monkey warrior) seen from the front, small and dignified."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    c.drawOval(skia.Rect(-70, -300, 70, -40), P(C('#8A5A3A')))
    for sx in (-1, 1): c.drawLine(sx * 30, -60, sx * 40, 0, P(C('#8A5A3A'), 30))
    tl = skia.Path(); tl.moveTo(60, -90); tl.quadTo(170, -120 + 20 * math.sin(t * 3 + ph), 150, -260); c.drawPath(tl, P(C('#8A5A3A'), 16))
    monkey_face(c, 0, -360, 75, '#8A5A3A', '#D9AE86', 'open', (-0.5, -0.3), False, t, blink_off=ph)
    c.restore()

def garlanded_vishnu(c, x, gy, s, t, aura=0.6):
    vishnu(c, x, gy, s, t, mood='calm', aura=aura, bless=True, look=(-0.6, 0))
    vg = gy - s * 760
    c.drawArc(skia.Rect(x - 70, vg - 30, x + 70, vg + 130), 0, 180, False, P(C('#FF8F00'), 13))
    for i in range(7):
        a_ = math.radians(i * 30); c.drawCircle(x + 70 * math.cos(a_), vg + 50 + 80 * math.sin(a_), 10, P(C('#E53935' if i % 2 else '#FFEB3B')))

# ---------- scenes ----------


# ================= story 24: Panchmukhi Hanuman ji (Ahiravan katha, folk Ramayan tradition) =================
ASKIN = '#7E5E70'; LAKSKIN = '#F2C9A0'

def patal_bg(c, t, bright=1.0):
    """Patal lok: crimson-amber cavern (not a black opening), rock arches, rising embers."""
    grad_bg(c, '#3A0A30', '#9A2430', '#F08A3A', 1900)
    glow(c, 540, 1500, 900, '#FFB050', 0.35 * bright)
    for i, (x, w_, h_) in enumerate(((0, 260, 1500), (1080, 260, 1500), (540, 1400, 260))):
        pass
    # rock walls left/right
    for sx in (-1, 1):
        p = skia.Path(); x0 = 0 if sx < 0 else W
        p.moveTo(x0, 0); p.lineTo(x0 - sx * 150, 0); p.quadTo(x0 - sx * 60, 500, x0 - sx * 130, 900)
        p.quadTo(x0 - sx * 40, 1300, x0 - sx * 110, 1920); p.lineTo(x0, 1920); p.close(); c.drawPath(p, P(C('#2A0818', 220)))
    # temple pillars of Ahiravan's Devi mandir (silhouettes)
    for px in (230, 850):
        c.drawRect(skia.Rect(px - 34, 380, px + 34, 1500), P(C('#5A1428', 150)))
        c.drawRect(skia.Rect(px - 50, 360, px + 50, 400), P(C('#5A1428', 170)))
    arch = skia.Path(); arch.moveTo(180, 380); arch.quadTo(540, 120, 900, 380); c.drawPath(arch, P(C('#5A1428', 150), 30))
    c.drawRect(skia.Rect(0, 1500, W, H), P(C('#4A1020')))
    c.drawRect(skia.Rect(0, 1500, W, 1512), P(C('#C8602A', 120)))
    for i in range(16):   # embers drifting up
        rr = random.Random(i * 31 + 7); q = (t * rr.uniform(0.12, 0.25) + rr.uniform(0, 1)) % 1
        x = rr.uniform(40, W - 40) + 25 * math.sin(t * 2 + i); y = 1700 - q * 1600
        c.drawCircle(x, y, rr.uniform(3, 6), P(C('#FFC060', int(200 * (1 - q) * bright))))

def lamp(c, x, y, t, s=1.0, ph=0.0, lit=1.0, bend=0.0, smoke=0.0):
    """big ghee diya on a small stand; bend = flame pushed sideways by wind (-1..1); lit 0 = out (smoke rises)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawRect(skia.Rect(-10, 0, 10, 90), P(C('#8D5A1C'))); c.drawOval(skia.Rect(-46, 80, 46, 104), P(C('#8D5A1C')))
    if lit > 0: glow(c, bend * 30, -40, 170, '#FFB300', 0.85 * lit)
    dp = skia.Path(); dp.moveTo(-58, 0); dp.quadTo(0, 48, 58, 0); dp.close(); c.drawPath(dp, P(C('#C07A2A')))
    c.drawLine(-58, 0, 58, 0, P(C('#FFD27A'), 6))
    if lit > 0:
        fl = (1 + 0.14 * math.sin(t * 13 + ph)) * lit; bx = bend * 46 * fl
        f = skia.Path(); f.moveTo(-14, -4); f.quadTo(-20 + bx * .5, -40 * fl, bx, -78 * fl); f.quadTo(20 + bx * .5, -40 * fl, 14, -4); f.close()
        c.drawPath(f, P(C('#FFC14A'))); 
        f2 = skia.Path(); f2.moveTo(-7, -6); f2.quadTo(-9 + bx * .4, -28 * fl, bx * .7, -48 * fl); f2.quadTo(9 + bx * .4, -28 * fl, 7, -6); f2.close()
        c.drawPath(f2, P(C('#FFF6D0')))
    if smoke > 0:
        for k in range(4):
            q = (t * 0.6 + k / 4) % 1
            c.drawCircle(math.sin(q * 6 + k) * 16, -20 - q * 170, 10 + 22 * q, P(C('#C8C0C8', int(120 * smoke * (1 - q)))))
    c.restore()

def wind(c, x0, y0, x1, y1, t, a=1.0, n=4, seed=1):
    """divine breath: curved golden streaks travelling from a mouth towards a lamp."""
    if a <= 0: return
    dx, dy = x1 - x0, y1 - y0; L_ = math.hypot(dx, dy) or 1; nx, ny = -dy / L_, dx / L_
    for k in range(n):
        q = (t * 1.6 + k / n + seed * 0.13) % 1
        off = (k - (n - 1) / 2) * 22
        sx, sy = x0 + dx * q + nx * off, y0 + dy * q + ny * off
        ex, ey = x0 + dx * min(1, q + 0.18) + nx * off, y0 + dy * min(1, q + 0.18) + ny * off
        c.drawLine(sx, sy, ex, ey, P(C('#FFF1C0', int(200 * a * math.sin(math.pi * q))), 9))

def mini_crown(c, cx, top, w):
    cr = skia.Path(); cr.moveTo(cx - w, top + w * .55); cr.lineTo(cx - w * .8, top - w * .2); cr.lineTo(cx - w * .35, top + w * .15)
    cr.lineTo(cx, top - w * .55); cr.lineTo(cx + w * .35, top + w * .15); cr.lineTo(cx + w * .8, top - w * .2); cr.lineTo(cx + w, top + w * .55); cr.close()
    c.drawPath(cr, P(C('#FFC107'))); c.drawPath(cr, P(C('#B8860B'), 3)); c.drawCircle(cx, top + w * .1, w * .14, P(C('#E53935')))

def eye(c, x, y, r, look=0.0, ring=None):
    if ring: c.drawCircle(x, y, r * 1.35, P(C(ring)))
    c.drawOval(skia.Rect(x - r, y - r * .75, x + r, y + r * .75), P(C('#FFFFFF')))
    c.drawCircle(x + look * r * .3, y, r * .5, P(C('#2B1A0E'))); c.drawCircle(x + look * r * .3 + r * .18, y - r * .18, r * .15, P(C('#FFFFFF')))

def lion_head(c, cx, cy, r, t):
    """Narasimha: golden lion face with a full mane, calm and fierce."""
    for i in range(16):
        a = i / 16 * math.tau; c.drawCircle(cx + math.cos(a) * r * .95, cy + math.sin(a) * r * .95, r * .42, P(C('#B8641A')))
    for i in range(12):
        a = i / 12 * math.tau + .2; c.drawCircle(cx + math.cos(a) * r * .72, cy + math.sin(a) * r * .72, r * .34, P(C('#D9862A')))
    c.drawOval(skia.Rect(cx - r * .72, cy - r * .72, cx + r * .72, cy + r * .8), P(C('#F2BE4E')))
    for sx in (-1, 1): eye(c, cx + sx * r * .3, cy - r * .18, r * .15)
    bp = P(C('#6A3208'), max(3, r * .06))
    for sx in (-1, 1): c.drawLine(cx + sx * r * .5, cy - r * .42, cx + sx * r * .12, cy - r * .32, bp)
    c.drawOval(skia.Rect(cx - r * .42, cy + r * .1, cx + r * .42, cy + r * .66), P(C('#FBE3A8')))
    ns = skia.Path(); ns.moveTo(cx - r * .17, cy + r * .08); ns.lineTo(cx + r * .17, cy + r * .08); ns.lineTo(cx, cy + r * .26); ns.close()
    c.drawPath(ns, P(C('#5A2A10')))
    c.drawLine(cx, cy + r * .26, cx, cy + r * .4, P(C('#5A2A10'), max(2, r * .04)))
    m = skia.Path(); m.moveTo(cx - r * .22, cy + r * .44); m.quadTo(cx, cy + r * .62, cx + r * .22, cy + r * .44); c.drawPath(m, P(C('#7A2A10')))
    for sx in (-1, 1): c.drawLine(cx + sx * r * .12, cy + r * .45, cx + sx * r * .1, cy + r * .53, P(C('#FFFFFF'), max(2, r * .05)))
    mini_crown(c, cx, cy - r * 1.05, r * .45)

def eagle_head(c, cx, cy, r, t, facing=1):
    """Garuda: noble eagle face, gold-brown feathers, white face, hooked golden beak."""
    for i in range(9):
        a = math.radians(200 + i * 17.5); c.drawCircle(cx + math.cos(a) * r * .85, cy + math.sin(a) * r * .85, r * .3, P(C('#8A4A12')))
    c.drawCircle(cx, cy, r * .85, P(C('#C9852E')))
    c.drawOval(skia.Rect(cx - r * .6, cy - r * .35, cx + r * .6, cy + r * .75), P(C('#F7F2E6')))
    for sx in (-1, 1): eye(c, cx + sx * r * .3, cy - r * .12, r * .13, ring='#FFC107')
    bk = skia.Path(); bk.moveTo(cx - r * .22, cy + r * .02); bk.lineTo(cx + r * .22, cy + r * .02)
    bk.quadTo(cx + r * .26, cy + r * .45, cx + facing * r * .04, cy + r * .72); bk.quadTo(cx - r * .02, cy + r * .5, cx - r * .22, cy + r * .02); bk.close()
    c.drawPath(bk, P(C('#F2A81E'))); c.drawPath(bk, P(C('#8A5A0A'), max(2, r * .03)))
    mini_crown(c, cx, cy - r * 1.05, r * .45)

def boar_head(c, cx, cy, r, t):
    """Varaha: dark slate boar face, long snout, small white tusks."""
    for sx in (-1, 1):
        ear = skia.Path(); ear.moveTo(cx + sx * r * .45, cy - r * .55); ear.lineTo(cx + sx * r * .85, cy - r * .95); ear.lineTo(cx + sx * r * .75, cy - r * .35); ear.close()
        c.drawPath(ear, P(C('#4E3E52')))
    c.drawOval(skia.Rect(cx - r * .78, cy - r * .75, cx + r * .78, cy + r * .55), P(C('#6D5A72')))
    sn = skia.RRect.MakeRectXY(skia.Rect(cx - r * .34, cy - r * .05, cx + r * .34, cy + r * .85), r * .25, r * .25); c.drawRRect(sn, P(C('#7E6A84')))
    c.drawOval(skia.Rect(cx - r * .32, cy + r * .62, cx + r * .32, cy + r * .9), P(C('#D9A0A8')))
    for sx in (-1, 1):
        c.drawCircle(cx + sx * r * .12, cy + r * .76, r * .05, P(C('#5A2A30')))
        tk = skia.Path(); tk.moveTo(cx + sx * r * .3, cy + r * .6); tk.quadTo(cx + sx * r * .55, cy + r * .55, cx + sx * r * .5, cy + r * .3)
        c.drawPath(tk, P(C('#FFFFF0'), max(3, r * .08)))
        eye(c, cx + sx * r * .33, cy - r * .2, r * .12)
    mini_crown(c, cx, cy - r * .95, r * .45)

def horse_head(c, cx, cy, r, t):
    """Hayagriva: white horse face, long muzzle, dark mane."""
    mn = skia.Path(); mn.moveTo(cx - r * .3, cy - r * .9); mn.quadTo(cx - r * .9, cy - r * .2, cx - r * .55, cy + r * .6); mn.lineTo(cx - r * .3, cy); mn.close()
    c.drawPath(mn, P(C('#2A2440')))
    for sx in (-1, 1):
        ear = skia.Path(); ear.moveTo(cx + sx * r * .18, cy - r * .7); ear.lineTo(cx + sx * r * .38, cy - r * 1.15); ear.lineTo(cx + sx * r * .45, cy - r * .6); ear.close()
        c.drawPath(ear, P(C('#EDE6D8')))
    hd = skia.Path(); hd.moveTo(cx - r * .48, cy - r * .55); hd.quadTo(cx, cy - r * .95, cx + r * .48, cy - r * .55)
    hd.quadTo(cx + r * .45, cy + r * .3, cx + r * .32, cy + r * .95); hd.quadTo(cx, cy + r * 1.1, cx - r * .32, cy + r * .95)
    hd.quadTo(cx - r * .45, cy + r * .3, cx - r * .48, cy - r * .55); hd.close(); c.drawPath(hd, P(C('#F7F3EA')))
    c.drawOval(skia.Rect(cx - r * .32, cy + r * .55, cx + r * .32, cy + r * 1.02), P(C('#D8D0C4')))
    for sx in (-1, 1):
        c.drawOval(skia.Rect(cx + sx * r * .16 - r * .05, cy + r * .78, cx + sx * r * .16 + r * .05, cy + r * .88), P(C('#5A4A4A')))
        eye(c, cx + sx * r * .3, cy - r * .2, r * .11)
    c.drawLine(cx - r * .1, cy - r * .62, cx + r * .1, cy - r * .62, P(C('#D50000'), max(3, r * .06)))
    mini_crown(c, cx, cy - r * 1.0, r * .4)

def panchmukhi(c, x, gy, s=1.0, t=0.0, k=1.0, aura=0.8, look=(0, 0)):
    """Panchmukhi Hanuman ji: Hanuman (front), Narasimha + Varaha (his right = viewer left), Garuda (viewer right),
    Hayagriva (above). k = how far the four extra faces have appeared (0..1, one after another)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    if aura > 0:
        for kk in range(6): c.drawCircle(0, -1150, 260 + kk * 70, P(C('#FFE082', int(40 * aura))))
    heads = [(horse_head, 0, -1440, 104), (lion_head, -310, -1110, 118), (eagle_head, 310, -1110, 118), (boar_head, -480, -930, 98)]
    def draw_heads(sel):
        for i, (fn, hx, hy, r) in enumerate(heads):
            if i not in sel: continue
            q = ease(clamp(k * 4 - i))
            if q <= 0: continue
            c.save(); c.translate(hx * (0.6 + 0.4 * q), hy + (1 - q) * 120); c.scale(q, q)
            glow(c, 0, 0, r * 1.6, '#FFE7A8', 0.5 * q)
            fn(c, 0, 0, r, t); c.restore()
    draw_heads((0,))   # Hayagriva behind the crown
    c.restore()
    hanuman(c, x, gy, s, t, aura=0.0, look=look, arms='bless', blink_off=1.5)
    c.save(); c.translate(x, gy); c.scale(s, s)
    draw_heads((1, 2, 3))   # side faces in front of the gada head, clear of the main face
    c.restore()

def heads_pos(x, gy, s):
    """world positions of the five mouths (for the wind streaks): Hanuman, Hayagriva, Narasimha, Garuda, Varaha."""
    pts = [(0, -1030 + 70), (0, -1440 + 95), (-310, -1110 + 60), (310, -1110 + 70), (-480, -930 + 75)]
    return [(x + px * s, gy + py * s) for px, py in pts]

def ahiravan(c, x, gy, s=1.0, t=0.0, pose='cast', rot=0.0, a=1.0, maya=0.0):
    """Ahiravan, the mayavi king of Patal: one crowned head, mauve-grey skin, purple-black dhoti, gold ornaments,
    big moustache. pose: cast (hands up, purple maya) / recoil (leaning back, arms out) / stand."""
    if a <= 0: return
    if a < 1: c.saveLayerAlpha(None, int(255 * a))
    c.save(); c.translate(x, gy); c.rotate(rot); c.scale(s, s)
    if maya > 0: glow(c, 0, -600, 520, '#B040FF', 0.45 * maya)
    cy = -760
    if pose == 'cast':
        for sx in (-1, 1):
            arm(c, ASKIN, sx * 96, -600, sx * 230, -760, w=32, band=None); arm(c, ASKIN, sx * 230, -760, sx * 250, -950, w=30)
            glow(c, sx * 255, -990, 90, '#C060FF', 0.8); c.drawCircle(sx * 255, -990, 22, P(C('#F0D0FF')))
    elif pose == 'recoil':
        for sx in (-1, 1):
            arm(c, ASKIN, sx * 96, -600, sx * 260, -640, w=32, band=None); arm(c, ASKIN, sx * 260, -640, sx * 330, -760, w=30)
    else:
        for sx in (-1, 1):
            arm(c, ASKIN, sx * 96, -600, sx * 140, -430, w=32, band=None); arm(c, ASKIN, sx * 140, -430, sx * 150, -300, w=30)
    body(c, ASKIN, '#2A0A3A', '#6A1B9A', border=GOLD)
    for i in range(9): c.drawCircle(-64 + i * 16, -580 + 14 * math.sin(i / 8 * math.pi), 7, P(C(GOLD)))
    r = 84
    hb = skia.Path(); hb.moveTo(-r * 1.08, cy + 10); hb.quadTo(-r * 1.25, cy - r * 1.2, 0, cy - r * 1.15); hb.quadTo(r * 1.25, cy - r * 1.2, r * 1.08, cy + 10)
    hb.quadTo(r * 1.0, cy + r * 1.1, 0, cy + r * .6); hb.quadTo(-r * 1.0, cy + r * 1.1, -r * 1.08, cy + 10); c.drawPath(hb, P(C('#140C10')))
    calm_face(c, 0, cy, r, ASKIN, 'stern', False, t, 0.0, tilak='#B71C1C', line=RLINE, mouth_on=False)
    my = cy + r * .5
    if pose == 'recoil': c.drawOval(skia.Rect(-r * .15, my - 4, r * .15, my + r * .26), P(C('#4A1020')))
    else: c.drawLine(-r * .2, my + 4, r * .2, my + 4, P(C('#4A1020'), 5))
    for sx in (-1, 1):
        mp = skia.Path(); mp.moveTo(0, cy + r * .36); mp.quadTo(sx * r * .45, cy + r * .22, sx * r * .62, cy + r * .5); mp.quadTo(sx * r * .7, cy + r * .62, sx * r * .58, cy + r * .6)
        c.drawPath(mp, P(C('#140C10'), 13))
        c.drawCircle(sx * r * 1.0, cy + r * .4, 15, P(C(GOLD)))
    crown(c, cy - 20, 74, 135, gem='#9C27B0')
    c.restore()
    if a < 1: c.restore()

def burst(c, x, y, t, a=1.0, seed=2):
    for i in range(10):
        rr = random.Random(seed * 17 + i); q = (t * 2.2 + rr.uniform(0, 1)) % 1; ang = rr.uniform(0, math.tau); d = 30 + 150 * q
        c.drawCircle(x + math.cos(ang) * d, y + math.sin(ang) * d, rr.uniform(5, 10) * (1 - q), P(C('#FFE082', int(255 * a * (1 - q)))))
    glow(c, x, y, 130, '#FFE7A8', 0.5 * a)

# ================= story 31: Makardhwaj, Hanuman ji's son (Ahiravan katha, folk tradition) =================
MFUR = '#C98A3A'; MFACE = '#F3CFA0'; SCALE = '#1E8C8C'; SCALE2 = '#56C2B0'

def makar_tail(c, t, sw=0.0):
    """fish-tail lower body (local coords, waist at y=-580, fin on the ground near y=0)."""
    w = math.sin(t * 3) * 18 + sw
    tp = skia.Path(); tp.moveTo(-150, -590); tp.lineTo(150, -590)
    tp.cubicTo(190, -380, 120 + w, -200, 60 + w, -90); tp.lineTo(-20 + w, -90)
    tp.cubicTo(-60 + w, -220, -190, -380, -150, -590); tp.close()
    c.drawPath(tp, P(C(SCALE)))
    c.save(); c.clipPath(tp, skia.ClipOp.kIntersect, True)
    for row in range(9):
        yy = -560 + row * 56
        for k in range(-4, 5):
            xx = k * 46 + (23 if row % 2 else 0) + w * (row / 9)
            c.drawArc(skia.Rect(xx - 26, yy - 22, xx + 26, yy + 26), 0, 180, False, P(C(SCALE2), 5))
    c.restore()
    c.drawPath(tp, P(C('#0E5A5A'), 6))
    fin = skia.Path(); fx = 20 + w
    fin.moveTo(fx, -100); fin.quadTo(fx - 160, -60, fx - 210, 10); fin.quadTo(fx - 60, -10, fx, -40)
    fin.quadTo(fx + 60, -10, fx + 210, 10); fin.quadTo(fx + 160, -60, fx, -100); fin.close()
    c.drawPath(fin, P(C(SCALE2))); c.drawPath(fin, P(C('#0E5A5A'), 5))
    for k in (-120, -60, 60, 120): c.drawLine(fx, -80, fx + k * 1.3, 0, P(C('#0E5A5A', 160), 4))

def makardhwaj(c, x, gy, s=1.0, t=0.0, pose='block', facing=1, look=(0, 0), talk=False, crown_k=1.0, swing=0.0, rot=0.0):
    """Makardhwaj: young vanara upper body (golden-brown fur, teal-gold dhoti sash, small gold mukut) on a makar
    (fish) tail. ~1200 tall at s=1. pose: block (gada held across the body) / strike (gada raised, swing 0..1 forward) /
    proud (left hand on chest, gada upright) / namaste."""
    c.save(); c.translate(x, gy); c.rotate(rot); c.scale(s * facing, s)
    makar_tail(c, t)
    c.drawRect(skia.Rect(-160, -620, 160, -575), P(C('#FFC107')))
    tp = skia.Path(); tp.moveTo(-160, -890); tp.quadTo(0, -925, 160, -890); tp.lineTo(135, -600); tp.lineTo(-135, -600); tp.close()
    c.drawPath(tp, P(C(MFUR)))
    mp = P(C(blend(MFUR, '#5A3008', .4)), 5)
    c.drawArc(skia.Rect(-115, -865, 0, -760), 20, 140, False, mp); c.drawArc(skia.Rect(0, -865, 115, -760), 20, 140, False, mp)
    an = skia.Path(); an.moveTo(-165, -880); an.lineTo(-120, -880); an.lineTo(150, -620); an.lineTo(105, -610); an.close()
    c.drawPath(an, P(C('#00897B')))
    c.drawArc(skia.Rect(-80, -955, 80, -840), 20, 140, False, P(C('#FFC107'), 9))
    ap = P(C(MFUR), 48)
    if pose == 'block':
        for sx in (-1, 1): c.drawLine(sx * 155, -870, sx * 210, -720, ap); c.drawLine(sx * 210, -720, sx * 150, -680, ap)
        c.save(); c.translate(0, -690); c.rotate(-90 + 8 * math.sin(t * 4)); gada(c, 0, -300, 250, 1.3); c.restore()
        for sx in (-1, 1): c.drawCircle(sx * 150, -680, 30, P(C(MFACE)))
    elif pose == 'strike':
        a = math.radians(-120 + 105 * swing)   # gada direction (local +x = towards the opponent); -120 = raised, -15 = forward
        c.drawLine(-155, -870, -215, -730, ap); c.drawLine(-215, -730, -190, -640, ap); c.drawCircle(-190, -635, 28, P(C(MFACE)))
        hx, hy = 155 + 126 * math.cos(a), -870 + 126 * math.sin(a)
        c.drawLine(155, -870, hx, hy, ap)
        c.save(); c.translate(hx, hy); c.rotate(math.degrees(a) + 90); gada(c, 0, -200, 60, 1.1); c.restore()
        c.drawCircle(hx, hy, 30, P(C(MFACE)))
    elif pose == 'namaste':
        for sx in (-1, 1): c.drawLine(sx * 155, -870, sx * 190, -700, ap); c.drawLine(sx * 190, -700, sx * 32, -745, ap)
        pm = skia.Path(); pm.moveTo(0, -880); pm.quadTo(46, -800, 32, -725); pm.lineTo(-32, -725); pm.quadTo(-46, -800, 0, -880); pm.close()
        c.drawPath(pm, P(C(MFACE)))
    else:   # proud
        c.drawLine(-155, -870, -200, -730, ap); c.drawLine(-200, -730, -60, -800, ap); c.drawCircle(-55, -800, 30, P(C(MFACE)))
        c.drawLine(155, -870, 240, -730, ap); c.drawLine(240, -730, 245, -610, ap)
        gada(c, 250, -930, -480, 1.35); c.drawCircle(245, -605, 30, P(C(MFACE)))
    c.drawRect(skia.Rect(-42, -955, 42, -900), P(C(MFUR)))
    monkey_face(c, 0, -1025, 108, MFUR, MFACE, 'open', (look[0] * facing, look[1]), talk, t, blink_off=2.0)
    tk = skia.Path(); tk.moveTo(-12, -1078); tk.lineTo(0, -1120); tk.lineTo(12, -1078); tk.close(); c.drawPath(tk, P(C('#D50000')))
    for sx in (-1, 1): c.drawCircle(sx * 108, -985, 13, P(C('#FFC107')))
    if crown_k > 0:
        cy = -1025 - 300 * (1 - crown_k)
        c.saveLayerAlpha(None, int(255 * min(1, crown_k * 1.5)))
        cr = skia.Path(); cr.moveTo(-85, cy - 78); cr.lineTo(-70, cy - 160); cr.lineTo(-35, cy - 135); cr.lineTo(0, cy - 205)
        cr.lineTo(35, cy - 135); cr.lineTo(70, cy - 160); cr.lineTo(85, cy - 78); cr.close()
        c.drawPath(cr, P(C('#FFC107'))); c.drawPath(cr, P(C('#B8860B'), 4))
        c.drawRect(skia.Rect(-90, cy - 106, 90, cy - 78), P(C('#E0A800'))); c.drawCircle(0, cy - 140, 13, P(C('#26A69A')))
        c.restore()
    c.restore()

def gate(c, t, open_=0.0):
    """the great gate of Patal behind the fighters: carved maroon-gold arch with two flaming torches."""
    x0, x1, top, bot = 260, 820, 470, 1500
    c.drawRect(skia.Rect(x0 - 70, top + 80, x0, bot), P(C('#6A1A2A'))); c.drawRect(skia.Rect(x1, top + 80, x1 + 70, bot), P(C('#6A1A2A')))
    ar = skia.Path(); ar.moveTo(x0 - 90, top + 100); ar.quadTo(540, top - 230, x1 + 90, top + 100); ar.lineTo(x1 + 90, top + 150)
    ar.quadTo(540, top - 170, x0 - 90, top + 150); ar.close(); c.drawPath(ar, P(C('#8A2A30'))); c.drawPath(ar, P(C('#E0B44A'), 7))
    dr = skia.Path(); dr.moveTo(x0, bot); dr.lineTo(x0, top + 130); dr.quadTo(540, top - 120, x1, top + 130); dr.lineTo(x1, bot); dr.close()
    c.drawPath(dr, P(C('#2A0A1E')))
    glow(c, 540, 900, 260, '#B040FF', 0.25 + 0.08 * math.sin(t * 3))
    for k in range(6): c.drawCircle(540, top - 40 + k * 0, 0, P(C('#000000')))
    for gx in (x0 - 35, x1 + 35):
        c.drawRect(skia.Rect(gx - 10, 640, gx + 10, 760), P(C('#5A3A10')))
        fl = 1 + 0.15 * math.sin(t * 12 + gx)
        glow(c, gx, 610, 120, '#FFB040', 0.7)
        f = skia.Path(); f.moveTo(gx - 22, 640); f.quadTo(gx - 26, 600, gx, 560 - 30 * fl); f.quadTo(gx + 26, 600, gx + 22, 640); f.close()
        c.drawPath(f, P(C('#FFC14A')))

def clash(c, x, y, t, a=1.0, seed=3):
    """gada-on-gada impact: white-gold star + sparks flying out."""
    glow(c, x, y, 140, '#FFF3B0', 0.8 * a)
    st = skia.Path()
    for k in range(16):
        ang = k * math.pi / 8; r = 95 if k % 2 == 0 else 35
        (st.moveTo if k == 0 else st.lineTo)(x + math.cos(ang) * r * a, y + math.sin(ang) * r * a)
    st.close(); c.drawPath(st, P(C('#FFF8D8', int(255 * a))))
    for i in range(14):
        rr = random.Random(seed * 13 + i); ang = rr.uniform(0, math.tau); d = 60 + 240 * (1 - a) + rr.uniform(0, 80)
        c.drawLine(x + math.cos(ang) * d * .7, y + math.sin(ang) * d * .7, x + math.cos(ang) * d, y + math.sin(ang) * d,
                   P(C('#FFD54F', int(255 * a)), 7))

HIT_P = 0.7   # seconds per clash cycle in the hook

def fight(c, t):
    """Hanuman ji (left) and Makardhwaj (right) swing their gadas into each other; t=0 is the moment of impact."""
    q = (t % HIT_P) / HIT_P
    k = math.sin(q * math.pi) * 0.5   # 0 at impact, backswing in the middle of the cycle
    hrot = -12 * k
    c.save(); c.translate(270, 1450); c.rotate(hrot); c.translate(-270, -1450)
    hanuman(c, 270, 1450, 0.72, t, arms='bless', look=(1, 0))
    c.restore()
    makardhwaj(c, 820, 1480, 0.74, t, pose='strike', facing=-1, look=(1, 0), swing=1 - k * 1.6, rot=-6 + 12 * k)
    a = clamp(1 - q / 0.4)
    if a > 0: clash(c, 462, 752, t, a, seed=int(t / HIT_P))

def hook_scene(c, t):
    """HOOK (v4): the moment itself - father and son locked in combat at the gate of Patal, gadas clashing with sparks."""
    patal_bg(c, t)
    gate(c, t)
    fight(c, t)

def hook_title(c, t, a=1.0):
    """v4: ONE line, fully visible on frame 1; the voice says the same words first."""
    draw_img(c, T('h1', 'हनुमान का पुत्र?', 104, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=11), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -300)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((960, 420), (110, 380)))
    else:
        hook_title(c, t); qmarks(c, t, 0.2, pos=((980, 470), (100, 450)))

def s_dwar(c, t, Tt, L):
    """Hanuman ji walks up to the gate of Patal; a vanara with a fish tail bars the way with his gada."""
    patal_bg(c, t, 0.9)
    gate(c, t)
    wx = 260 + 80 * ease(clamp(t / 1.6))
    hanuman(c, wx, 1450, 0.66, t, arms='bless', look=(1, 0), walk=1 - ease(clamp(t / 1.6)))
    makardhwaj(c, 760, 1480, 0.72, t, pose='block', facing=-1, look=(1, 0))
    label(c, 'l_dw', 'रुको!', t, 150, fill=(255, 140, 110, 255), stroke=(90, 10, 0, 255), y=200)

def s_putra(c, t, Tt, L):
    """Makardhwaj close-up, hand on his chest, proudly naming himself; Hanuman ji (left, smaller) stunned."""
    patal_bg(c, t, 1.0)
    light_rays(c, 640, 700, t, 0.2, col='#FFE0A0')
    hanuman(c, 200, 1500, 0.55, t, arms='bless', look=(1, -0.3))
    makardhwaj(c, 680, 1880, 1.05, t, pose='proud', facing=-1, look=(1, 0), talk=sp(L, 0, t))
    draw_img(c, T('q2', '?!', 130, fill=(255, 214, 64, 255), stroke=(80, 40, 0, 255), sw=10), 210, 620 + 10 * math.sin(t * 6), ease(clamp((t - 0.5) / 0.3)))
    label(c, 'l_pu', 'मकरध्वज!', t, 140, fill=(160, 240, 220, 255), stroke=(0, 60, 60, 255), y=200)

def lanka_fire(c, t, y=860):
    """burning Lanka on the far shore: dark towers with flames."""
    for i, (x, w_, h_) in enumerate(((120, 90, 260), (260, 70, 340), (390, 110, 220), (560, 80, 380), (700, 120, 260), (860, 90, 320), (990, 80, 200))):
        p = skia.Path(); p.moveTo(x - w_ / 2, y); p.lineTo(x - w_ / 2, y - h_); p.lineTo(x, y - h_ - 60); p.lineTo(x + w_ / 2, y - h_); p.lineTo(x + w_ / 2, y); p.close()
        c.drawPath(p, P(C('#2A0A10')))
        for k in range(3):
            fl = 1 + 0.25 * math.sin(t * 9 + i * 2 + k)
            fx, fy = x - w_ / 3 + k * w_ / 3, y - h_ + 30
            f = skia.Path(); f.moveTo(fx - 22, fy); f.quadTo(fx - 26, fy - 50 * fl, fx, fy - 100 * fl); f.quadTo(fx + 26, fy - 50 * fl, fx + 22, fy); f.close()
            c.drawPath(f, P(C('#FF8A1A' if k != 1 else '#FFC14A')))
    glow(c, 540, y - 200, 600, '#FF6A00', 0.35)

def big_fish(c, x, y, s, t, open_=0.0, glow_in=0.0):
    """the great makar fish rising from the water, mouth upward-left; (x, y) = mouth."""
    c.save(); c.translate(x, y); c.scale(s, s)
    bd = skia.Path(); bd.moveTo(0, 0); bd.cubicTo(120, -60 - 50 * open_, 420, -10, 520, 140); bd.cubicTo(420, 300, 120, 260, 0, 60 + 30 * open_); bd.close()
    c.drawPath(bd, P(C('#2A9D8F')))
    c.save(); c.clipPath(bd, skia.ClipOp.kIntersect, True)
    for row in range(5):
        for k in range(8):
            xx, yy = 120 + k * 50 + (25 if row % 2 else 0), 30 + row * 45
            c.drawArc(skia.Rect(xx - 26, yy - 22, xx + 26, yy + 24), 90, 180, False, P(C('#7FD8C8'), 5))
    c.restore()
    tl = skia.Path(); tl.moveTo(500, 140); tl.lineTo(660, 20 + 20 * math.sin(t * 6)); tl.lineTo(620, 140); tl.lineTo(660, 260 + 20 * math.sin(t * 6)); tl.close()
    c.drawPath(tl, P(C('#56C2B0')))
    c.drawCircle(110, 50, 22, P(C('#FFFFFF'))); c.drawCircle(104, 50, 11, P(C('#102030')))
    if glow_in > 0: glow(c, 260, 130, 160, '#FFE082', 0.8 * glow_in)
    c.drawPath(bd, P(C('#145A50'), 6))
    c.restore()

def drop_t(L): return 0.35, 1.7   # sweat drop falls between these scene times

def s_boond(c, t, Tt, L):
    """REVEAL: after burning Lanka, Hanuman ji cools down in the ocean; one glowing drop of his sweat falls into the sea
    and a great fish swallows it (its belly glows)."""
    grad_bg(c, '#1A0A30', '#8A2A20', '#FF9A3A', 900)
    lanka_fire(c, t, 880)
    ocean(c, 880, t, 0.0, 0.3, 0.25)
    # Hanuman ji standing waist-deep in the sea, tail steaming
    hanuman(c, 260, 1700, 0.62, t, arms='namaste', look=(1, 0.4))
    c.save(); c.clipRect(skia.Rect(0, 1330, W, H)); ocean(c, 1330, t, 0.0, 0.3, 0.25); c.restore()
    for k in range(5):
        q = (t * 0.5 + k / 5) % 1
        c.drawCircle(470 + math.sin(q * 6 + k) * 30, 1250 - q * 400, 20 + 40 * q, P(C('#E0E0E8', int(110 * (1 - q)))))
    t0, t1 = drop_t(L)
    q = clamp((t - t0) / (t1 - t0))
    sx_, sy_ = 340, 1000; ex, ey = 615, 1120
    swallow = t > t1
    fish_rise = ease(clamp((t - t0 - 0.6) / 0.8))
    big_fish(c, 610, 1230 - 110 * fish_rise, 0.8, t, open_=1.0 if not swallow else 0.0, glow_in=ease(clamp((t - t1) / 0.3)))
    if 0 < q < 1:
        dx = sx_ + (ex - sx_) * q; dy = sy_ + (ey - sy_) * q * q - 160 * math.sin(q * math.pi)
        glow(c, dx, dy, 70, '#FFF3B0', 0.9)
        dp = skia.Path(); dp.moveTo(dx, dy - 34); dp.quadTo(dx + 22, dy, dx, dy + 18); dp.quadTo(dx - 22, dy, dx, dy - 34); dp.close()
        c.drawPath(dp, P(C('#E8FAFF'))); c.drawPath(dp, P(C('#4FC3F7'), 4))
    if swallow and t < t1 + 0.8: sparkle(c, 700, 1180, 40, 1 - (t - t1) / 0.8)
    label(c, 'l_bo', 'पसीने की बूँद!', t, 125, fill=(180, 235, 255, 255), stroke=(10, 50, 100, 255), y=200)

def s_raja(c, t, Tt, L):
    """PAYOFF: Hanuman ji freed Ram ji and Lakshman ji; Ram ji blesses Makardhwaj and a golden crown descends on him
    as king of Patal; Hanuman ji smiles beside him."""
    patal_bg(c, t, 1.3)
    light_rays(c, 540, 600, t, 0.3, col='#FFF3B0')
    prince(c, 250, 1520, 0.78, t, skin=RAMSKIN, dhoti='#FFC107', sash='#E65100', aura=0.8, bless=True, look=1.0)
    k = ease(clamp((t - 0.6) / 1.4))
    makardhwaj(c, 620, 1560, 0.7, t, pose='namaste', facing=-1, look=(1, -0.2), crown_k=k)
    hanuman(c, 900, 1520, 0.52, t, arms='namaste', look=(-1, 0))
    if k >= 1 and t < 3.0: sparkle(c, 620, 800, 36, clamp(3.0 - t))
    label(c, 'l_ra', 'पाताल का राजा!', t, 125, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh: Ram ji, king Makardhwaj and Hanuman ji together."""
    hum_bg(c, t, 'divine')
    prince(c, 260, 1680, 0.8, t, skin=RAMSKIN, dhoti='#FFC107', sash='#E65100', aura=0.8, bless=True, look=1.0)
    makardhwaj(c, 590, 1720, 0.6, t, pose='namaste', facing=-1, look=(1, 0), crown_k=1.0)
    hanuman(c, 880, 1700, 0.6, t, arms='namaste', look=(-1, 0))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#D84315'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(200, 60, 20, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
    if L:
        a = ease((t - L[-1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[-1][2], 66, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 380, a)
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
    """silent ~1.2 s outro (v3) drawn over the HOOK picture, so the video loops straight back into the question."""
    hook_scene(c, t - Tt)   # scene clock ends at the hook's frame-1 state (seamless loop)
    k = ease(t / .25) * clamp((Tt - 0.15 - t) / 0.3)   # button pops in, then fades out before the loop
    c.saveLayerAlpha(None, int(255 * k))
    c.save(); c.translate(W / 2, 560); c.scale(0.85 + 0.15 * k, 0.85 + 0.15 * k)
    press = L[0][0] + (L[0][1] - L[0][0]) * 0.7 if L else Tt * 0.45; done = t > press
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

FN = dict(hook=s_hook, dwar=s_dwar, putra=s_putra, boond=s_boond, raja=s_raja, lesson=s_lesson, outro=s_outro)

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
    if sid == 'outro': z = 1 + 0.10 * ease(clamp((t - (Tt - 0.35)) / 0.35))   # zoom back to the hook's punch-in so the loop is seamless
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
        sheet = Image.new('RGB', (270 * 5, 480 * 4))
        for i, im in enumerate(ims): sheet.paste(im, ((i % 5) * 270, (i // 5) * 480))
        sheet.save('sheet.jpg', quality=85); print('total', sum(x[1] for x in tl))
    else:
        which = sys.argv[2:] or [s for s, _, _ in tl]
        for i, (sid, Tt, L) in enumerate(tl):
            if sid in which: print(sid, render_scene(i, sid, Tt, L), flush=True)

