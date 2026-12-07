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
        tail = {'lesson': 0.4, 'reveal': 0.3, 'katha': 0.35, 'hook': 0.35}.get(sid, 0.12)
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


# ================= story 19: Hanuman ji is still on earth (Valmiki Ramayan, Uttar Kand 40 + 108) =================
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

# ---------- scenes ----------
HK = dict(x=540, gy=2170, s=1.3)
def hook_scene(c, t):
    """HOOK RULE: Shri Hanuman ji, a big close-up (head + shoulders fill the upper half), in a misty, moonlit Himalaya,
    golden 'राम' rising around him: where is he today?"""
    hum_bg(c, t, 'night')
    far_peaks(c, 1350)
    light_rays(c, 540, 820, t, 0.5, col='#FFE7A8')
    mist(c, t, 1180, 0.4)
    ram_letters(c, t, 90, 200, 1100, 1650, n=2, a=1.0, seed=4)   # behind him, on both sides (never over the face)
    ram_letters(c, t, 880, 980, 1100, 1650, n=2, a=1.0, seed=9)
    hanuman(c, HK['x'], HK['gy'] + 8 * math.sin(t * 2), HK['s'], t, aura=1.0, look=(0.0, -0.1), arms='bless', blink_off=1.0)
    mist(c, t + 3, 1600, 0.35, 60)

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'हनुमान जी आज', 124, fill=(255, 255, 255, 255), stroke=(20, 10, 50, 255), sw=12), W / 2, 215, a)
    draw_img(c, T('h2', 'भी कहाँ हैं?', 150, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 390, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -230)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((975, 520), (105, 440)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((990, 760), (90, 680)))

CROWD = [(-0.0, '#1565C0'), (0.7, '#AD1457'), (1.3, '#2E7D32'), (2.1, '#EF6C00'), (2.9, '#6A1B9A'), (3.4, '#00838F'), (4.2, '#C62828')]
def s_saryu(c, t, Tt, L):
    hum_bg(c, t, 'dusk'); ayodhya_skyline(c, 1010)
    saryu(c, t, 1010, 1200, light_x=250)
    light_pillar(c, 250, t, 1.0, 0, 1080)
    k = t / max(Tt, .1)
    for i, (ph, col) in enumerate(CROWD):   # Ayodhya follows Ram ji, walking left towards the light
        x = 760 + i * 70 - 160 * k - (i % 2) * 40
        gy = 1300 + (i % 3) * 25
        walker(c, x, gy, 0.36 + (i % 3) * 0.02, t, col, ph=ph * 1.7)
    prince(c, 560 - 60 * k, 1310, 0.62, t, skin=RAMSKIN, dhoti='#FFC107', sash='#E65100', mood='calm', look=-1, aura=0.8)
    label(c, 'l_s', 'सरयू तट', t, 130, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=190)

def s_ruke(c, t, Tt, L):
    hum_bg(c, t, 'dusk'); ayodhya_skyline(c, 1010)
    saryu(c, t, 1010, 1200, light_x=250)
    k = ease(clamp(t / max(Tt, .1)))
    light_pillar(c, 250, t, 1.0, 0, 1080)
    prince(c, 250, lerp(1000, 760, k), 0.3, t, skin=RAMSKIN, dhoti='#FFC107', sash='#E65100', mood='calm', aura=1.0)   # rising into the light
    for i, (ph, col) in enumerate(CROWD[:5]):   # the crowd fades into the light
        walker(c, 330 + i * 60, 1150 + (i % 2) * 20, 0.26, t, col, ph=ph, a=0.85 * (1 - k))
    hanuman(c, 700, 1340, 0.62, t, aura=0.3, look=(-0.7, -0.5), arms='namaste', blink_off=0.5)
    label(c, 'l_r', 'हनुमान जी?', t, 140, fill=(255, 220, 160, 255), stroke=(120, 30, 0, 255), y=190)

def boon_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.33

def s_reveal(c, t, Tt, L):
    bt = boon_time(L)
    hum_bg(c, t, 'divine')
    light_rays(c, 690, 560, t, 0.6, col='#FFF3B0')
    fl = skia.Path(); fl.moveTo(-20, 1260); fl.quadTo(540, 1220, W + 20, 1260); fl.lineTo(W + 20, H); fl.lineTo(-20, H); fl.close()
    c.drawPath(fl, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1240), skia.Point(0, H)], [C('#C9A060'), C('#4A2A18')])))
    for x in (90, 990):   # palace pillars
        c.drawRect(skia.Rect(x - 40, 300, x + 40, 1250), P(C('#8A3A2A'))); c.drawRect(skia.Rect(x - 52, 280, x + 52, 320), P(C(GOLD)))
        c.drawRect(skia.Rect(x - 52, 1225, x + 52, 1260), P(C(GOLD)))
    u = max(0.0, t - bt); k = ease(clamp(u / 0.35))
    prince(c, 720, 1330, 0.92, t, skin=RAMSKIN, dhoti='#FFC107', sash='#E65100', mood='calm', look=-1, aura=1.0, bless=True)
    hanuman(c, 330, 1345, 0.56, t, aura=0.5 + 0.5 * k, look=(0.6, -0.4), arms='namaste', blink_off=0.3)
    if t >= bt:   # the boon: a stream of light from Ram ji's blessing hand to Hanuman ji
        hx, hy = 720 + 165 * .92, 1330 - 700 * .92
        for j in range(6):
            q = ((u * 0.9 + j / 6) % 1.0)
            glow(c, lerp(hx, 340, q), lerp(hy, 700, q) - 60 * math.sin(math.pi * q), 34, '#FFF3B0', 0.9 * k)
        vr = T('vr', 'जब तक राम कथा…', 84, fill=(255, 240, 190, 255), stroke=(110, 40, 0, 255), sw=8)
        draw_img(c, vr, W / 2, 360, k, 0.8 + 0.2 * k)
    label(c, 'l_v', 'वरदान!', t, 160, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)
    if t >= bt and u < 0.25: c.drawRect(skia.Rect(0, 0, W, H), P(C('#FFFFFF', int(150 * (1 - u / 0.25)))))

def s_katha(c, t, Tt, L):
    """night Ram katha: vyas-peeth with the pothi, diyas, devotees from behind; the empty saffron seat kept for
    Hanuman ji glows and his gentle form appears on it ('maana jaata hai')."""
    hum_bg(c, t, 'night')
    mp = skia.Path(); mp.moveTo(60, 1260); mp.lineTo(60, 520); mp.quadTo(540, 300, 1020, 520); mp.lineTo(1020, 1260)   # mandap arch
    c.drawPath(mp, P(C('#5A1E14'), 26))
    for i in range(9):   # marigold toran
        x = lerp(120, 960, i / 8); y = 560 - 120 * math.sin(math.pi * i / 8)
        c.drawCircle(x, y + 30, 20, P(C('#FFA000'))); c.drawCircle(x, y + 60, 16, P(C('#FF6F00')))
    c.drawRect(skia.Rect(0, 1150, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1150), skia.Point(0, H)], [C('#7A2A1A'), C('#2A0E08')])))
    # vyas-peeth with the open Ramayan pothi
    c.drawRect(skia.Rect(150, 1000, 470, 1160), P(C('#8A1C1C'))); c.drawRect(skia.Rect(150, 1000, 470, 1025), P(C(GOLD)))
    bk = skia.RRect.MakeRectXY(skia.Rect(200, 920, 420, 1000), 12, 12); c.drawRRect(bk, P(C('#F0D08A'))); c.drawRRect(bk, P(C('#8D5A1C'), 5))
    for yy in (945, 965, 985): c.drawLine(220, yy, 400, yy, P(C('#8D5A1C', 160), 3))
    draw_img(c, T('ramayan', 'रामायण', 54, fill=(140, 30, 20, 255), stroke=(0, 0, 0, 0), sw=0), 310, 1100, 1)
    # empty asan for Hanuman ji
    a = ease(clamp((t - 0.6) / 1.6))
    glow(c, 770, 900, 420, '#FFD54F', 0.25 + 0.45 * a)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(620, 1080, 920, 1160), 20, 20), P(C('#E65100')))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(620, 1080, 920, 1160), 20, 20), P(C(GOLD), 6))
    c.saveLayerAlpha(None, int(255 * 0.75 * a))
    hanuman(c, 770, 1118, 0.42, t, aura=1.0, look=(-0.4, 0.2), arms='namaste', blink_off=1.2)
    c.restore()
    for i, x in enumerate((140, 330, 540, 720, 920)): diya(c, x, 1190, t, 0.8, i)
    ram_letters(c, t, 150, 560, 520, 900, n=3, a=0.9, size=64, seed=7)
    for i, (x, col, hair) in enumerate(((150, '#6A1B9A', '#1A1020'), (400, '#C62828', '#2A1A10'), (660, '#1565C0', '#1A1020'), (920, '#2E7D32', '#3A2A20'))):
        listener(c, x, 1345, 0.62, col, hair)
    label(c, 'l_k', 'राम कथा', t, 140, fill=(255, 220, 140, 255), stroke=(120, 30, 0, 255), y=190)

def s_lesson(c, t, Tt, L):
    """one-line seekh over Hanuman ji reading the Ramayan pothi (no long text card)."""
    hum_bg(c, t, 'divine')
    light_rays(c, 540, 1100, t, 0.5, col='#FFFFFF')
    hanuman(c, 540, 1960, 0.82, t, aura=0.8, look=(0, 0.3), arms='book', blink_off=0.8)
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

FN = dict(hook=s_hook, saryu=s_saryu, ruke=s_ruke, reveal=s_reveal, katha=s_katha, lesson=s_lesson, outro=s_outro)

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
