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
        tail = {'lesson': 0.4, 'reveal': 0.3, 'ram': 0.2, 'hook': 0.25}.get(sid, 0.12)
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



# ================= story 25: Parshuram ji and the broken Shiv dhanush (Ramcharitmanas, Bal Kand) =================
SSKIN = '#EDC09A'
PSK = '#E2A57A'      # Parshuram ji: ruddy, sun-tanned rishi
JATA = '#3A2414'
LSKIN = '#F2C9A0'    # Lakshman ji (fair)

def axe(c, hx, hy, ang, s=1.0, glint=0.0, flip=1):
    """Parshu (Shiv ji's gift): long wooden handle held at (hx, hy), crescent steel blade at the top end."""
    c.save(); c.translate(hx, hy); c.rotate(ang); c.scale(s * flip, s)
    c.drawLine(0, 170, 0, -330, P(C('#5A3418'), 22)); c.drawLine(0, 170, 0, -330, P(C('#8A5A2A'), 10))
    for yy in (-250, -120, 60): c.drawLine(-12, yy, 12, yy, P(C(GOLD), 9))
    bl = skia.Path(); bl.moveTo(4, -330); bl.lineTo(4, -230); bl.lineTo(60, -205); bl.quadTo(150, -280, 125, -390); bl.lineTo(60, -350); bl.close()
    c.drawPath(bl, P(C('#B0BEC5'))); c.drawPath(bl, P(C('#455A64'), 5))
    ed = skia.Path(); ed.moveTo(60, -205); ed.quadTo(150, -280, 125, -390); c.drawPath(ed, P(C('#ECEFF1'), 8))
    c.drawCircle(0, -290, 12, P(C(GOLD)))
    if glint > 0:
        glow(c, 120, -300, 110, '#FFF3E0', 0.7 * glint); sparkle(c, 128, -330, 34 * glint, glint, '#FFFFFF')
    c.restore()

def shiv_bow(c, x, y, ang, s=1.0, part='full', bend=0.0, glw=0.0):
    """Pinaka, Shiv ji's huge bow: dark-bronze arc with gold bands. part: full / left / right (snapped, jagged end)."""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    sag = 150 + 90 * bend
    def pt(u): return lerp(-520, 520, u), -sag * 4 * u * (1 - u)
    u0, u1 = {'full': (0, 1), 'left': (0, 0.5), 'right': (0.5, 1)}[part]
    if glw > 0: glow(c, 0, -sag * .5, 520, '#FFE0A0', 0.45 * glw)
    pth = skia.Path(); x0, y0 = pt(u0); pth.moveTo(x0, y0)
    for k in range(1, 25): xx, yy = pt(lerp(u0, u1, k / 24)); pth.lineTo(xx, yy)
    c.drawPath(pth, P(C('#2E1A10'), 44)); c.drawPath(pth, P(C('#7A4A20'), 30))
    for k in range(1, 8):
        u = lerp(u0, u1, k / 8); xx, yy = pt(u); c.drawCircle(xx, yy, 20, P(C(GOLD)))
    for u in (u0, u1):
        if (u == 0.5):   # snapped end: jagged splinters
            xx, yy = pt(u)
            for j in range(4): c.drawLine(xx, yy, xx + (-1 if u0 == 0.5 else 1) * (16 + 10 * j), yy - 28 + 18 * j, P(C('#C89A5A'), 9))
        else:   # bow tips curl
            xx, yy = pt(u); sx = -1 if u == 0 else 1
            tp = skia.Path(); tp.moveTo(xx, yy); tp.quadTo(xx + sx * 50, yy - 30, xx + sx * 40, yy - 80); c.drawPath(tp, P(C('#7A4A20'), 22))
    if part == 'full':
        xa, ya = pt(0); xb, yb = pt(1); c.drawLine(xa, ya, xb, yb, P(C('#F5E6C8'), 4))
    c.restore()

def vishnu_bow(c, x, y, ang, s=1.0, glw=1.0, t=0.0):
    """Sharang-like divine Vaishnav bow: deep blue with gold, glowing."""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    if glw > 0:
        glow(c, 0, 0, 330, '#9FD8FF', 0.5 * glw); glow(c, 0, 0, 200, '#FFF3B0', 0.45 * glw)
    bp = skia.Path(); bp.moveTo(-30, -300); bp.quadTo(-170, 0, -30, 300)
    c.drawPath(bp, P(C('#0D2A6A'), 30)); c.drawPath(bp, P(C('#1E5AC8'), 18)); c.drawPath(bp, P(C(GOLD), 4))
    c.drawLine(-30, -300, -30, 300, P(C('#FFF8E1'), 4))
    for v in (-0.6, 0.0, 0.6):
        yy = v * 300; xx = -30 - 140 * (1 - v * v) * 0.5 * 2 * 0.5
        c.drawCircle(xx, yy, 13, P(C(GOLD)))
    if glw > 0:
        for j in range(4):
            a_ = t * 3 + j * 1.6; sparkle(c, -80 + 140 * math.cos(a_), 230 * math.sin(a_), 16, 0.8 * glw, '#FFFFFF')
    c.restore()

def parshuram(c, x, gy, s=1.0, t=0.0, mood='stern', arms='axe', swing=0.0, talk=False, look=0.0, aura=0.0, aura_col='#FF7043',
              bow_on=False, glint=0.0):
    """Bhagwan Parshuram: tall rishi, jata bun with loose locks, dark beard, Shaiva tripundra, saffron dhoti,
    rudraksha mala, janeu; parshu (axe). arms: axe (raised high on the viewer's right, left hand pointing towards the
    viewer's left) / give (axe on the shoulder, left hand holding out the Vishnu bow) / namaste (axe resting on the shoulder)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -700
    if aura > 0:
        for k in range(4): c.drawCircle(0, cy, 150 + k * 55, P(C(aura_col, int(50 * aura))))
    if arms in ('give', 'namaste'):   # axe resting on the right shoulder, blade above
        axe(c, 120, -560, 14, 1.15)
    dh = skia.Path(); dh.moveTo(-90, -430); dh.lineTo(90, -430); dh.lineTo(118, -30); dh.lineTo(-118, -30); dh.close()
    c.drawPath(dh, P(C('#E65100'))); c.drawRect(skia.Rect(-118, -52, 118, -30), P(C(GOLD)))
    c.drawLine(0, -425, 0, -40, P(C(GOLD), 8))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 46 - 33, -34, sx * 46 + 33, 0), P(C(PSK)))
    tor = skia.Path(); tor.moveTo(-112, -625); tor.quadTo(0, -650, 112, -625); tor.lineTo(90, -420); tor.lineTo(-90, -420); tor.close()
    c.drawPath(tor, P(C(PSK)))
    mp = P(C(blend(PSK, '#6A2A10', .35)), 4)
    c.drawArc(skia.Rect(-90, -610, 0, -530), 20, 140, False, mp); c.drawArc(skia.Rect(0, -610, 90, -530), 20, 140, False, mp)
    c.drawRect(skia.Rect(-94, -444, 94, -410), P(C(GOLD)))
    c.drawLine(-80, -620, 70, -440, P(C('#FFFFFF'), 5))   # janeu
    for i in range(15):   # rudraksha mala
        a = math.pi * (0.1 + 0.8 * i / 14); c.drawCircle(math.cos(a) * 70, -640 + math.sin(a) * 105, 9, P(C('#6A2A14')))
    ap = P(C(PSK), 34)
    if arms == 'axe':
        sw = swing
        hx, hy = 200 + 12 * sw, -920 - 25 * sw
        c.drawLine(105, -610, 190, -760, ap); c.drawLine(210, -760, hx, hy, ap)
        axe(c, hx, hy, -4 + 6 * sw, 1.0, glint)
        c.drawCircle(hx, hy, 28, P(C(PSK)))
        px, py = -270, -640   # accusing hand pointing at the bow-breaker (viewer's left)
        c.drawLine(-105, -610, -200, -640, ap); c.drawLine(-200, -640, px, py, ap)
        c.drawCircle(px, py, 24, P(C(PSK))); c.drawLine(px, py, px - 50, py - 6, P(C(PSK), 14))
    elif arms == 'give':
        c.drawLine(105, -610, 150, -470, ap); c.drawLine(150, -470, 120, -560, ap); c.drawCircle(120, -566, 24, P(C(PSK)))
        c.drawLine(-105, -610, -200, -560, ap); c.drawLine(-200, -560, -290, -600, ap); c.drawCircle(-292, -600, 25, P(C(PSK)))
    else:   # namaste
        for sx in (-1, 1): c.drawLine(sx * 105, -610, sx * 125, -470, ap); c.drawLine(sx * 125, -470, sx * 24, -520, ap)
        pm = skia.Path(); pm.moveTo(0, -615); pm.quadTo(38, -552, 28, -500); pm.lineTo(-28, -500); pm.quadTo(-38, -552, 0, -615); pm.close()
        c.drawPath(pm, P(C(PSK))); c.drawLine(0, -605, 0, -505, P(C(blend(PSK, '#7A3A10', .4)), 3))
    if bow_on and arms != 'give':   # the Vaishnav bow on his back
        bb = skia.Path(); bb.moveTo(-150, -880); bb.quadTo(-230, -640, -140, -380); c.drawPath(bb, P(C('#1E5AC8'), 14)); c.drawPath(bb, P(C(GOLD), 3))
    for sx in (-1, 1): c.drawLine(sx * 110, -500, sx * 116, -482, P(C(GOLD), 10))
    c.drawRect(skia.Rect(-26, -665, 26, -620), P(C(PSK)))
    # jata: loose locks behind, big bun on top
    for sx in (-1, 1):
        lk = skia.Path(); lk.moveTo(sx * 70, cy - 60); lk.quadTo(sx * 125, cy + 40, sx * 100, cy + 150); lk.lineTo(sx * 70, cy + 140); lk.quadTo(sx * 85, cy + 40, sx * 50, cy - 40); lk.close()
        c.drawPath(lk, P(C(JATA)))
    c.drawCircle(0, cy - 8, 84, P(C(JATA)))
    calm_face(c, 0, cy, 76, PSK, mood, False, t, look, tilak=None, mouth_on=False)
    # beard + moustache
    bd = skia.Path(); bd.moveTo(-74, cy + 10); bd.quadTo(-70, cy + 120, 0, cy + 150); bd.quadTo(70, cy + 120, 74, cy + 10)
    bd.quadTo(60, cy + 60, 30, cy + 50); bd.quadTo(0, cy + 70, -30, cy + 50); bd.quadTo(-60, cy + 60, -74, cy + 10); bd.close()
    c.drawPath(bd, P(C(JATA)))
    for sx in (-1, 1):
        ms = skia.Path(); ms.moveTo(0, cy + 30); ms.quadTo(sx * 30, cy + 22, sx * 46, cy + 44); c.drawPath(ms, P(C(JATA), 10))
    my = cy + 44
    if talk:
        o = abs(math.sin(t * 12)) * .8 + .2
        c.drawOval(skia.Rect(-18, my, 18, my + 6 + 20 * o), P(C('#5A1E10')))
    elif mood == 'calm':
        c.drawArc(skia.Rect(-22, my - 10, 22, my + 10), 20, 140, False, P(C('#5A1E10'), 5))
    else:
        c.drawLine(-18, my + 6, 18, my + 6, P(C('#5A1E10'), 5))
    for i in range(3): c.drawLine(-38, cy - 66 + i * 10, 38, cy - 66 + i * 10, P(C('#F5F0E8'), 5))   # tripundra
    c.drawCircle(0, cy - 56, 6, P(C('#D50000')))
    hp = skia.Path(); hp.moveTo(-80, cy - 5); hp.quadTo(-82, cy - 92, 0, cy - 86); hp.quadTo(82, cy - 92, 80, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 60); hp.quadTo(-40, cy - 66, -80, cy - 5)
    c.drawPath(hp, P(C(JATA)))
    c.drawCircle(0, cy - 112, 48, P(C(JATA))); c.drawOval(skia.Rect(-30, cy - 175, 30, cy - 120), P(C(JATA)))
    for k in range(3): c.drawArc(skia.Rect(-40 + k * 8, cy - 150 + k * 12, 40 - k * 8, cy - 90 - k * 4), 200, 140, False, P(C('#5A3A20'), 4))
    for k in range(7):   # rudraksha band around the bun
        a = math.pi * (1.1 + 0.8 * k / 6); c.drawCircle(math.cos(a) * 46, cy - 100 + math.sin(a) * 14, 6, P(C('#6A2A14')))
    c.restore()

def lakshman(c, x, gy, s, t, mood='stern', look=0.6):
    prince(c, x, gy, s, t, skin=LSKIN, dhoti='#F9A825', sash='#2E7D32', mood=mood, look=look, bow=True)

def ram(c, x, gy, s, t, mood='calm', look=1.0, aura=0.6, bless=False, bow=False, closed=False):
    prince(c, x, gy, s, t, skin=RAMSKIN, dhoti='#FFC107', sash='#E65100', mood=mood, look=look, aura=aura, bless=bless, bow=bow, closed=closed)

def flash(c, t, x, y, a=1.0):
    """storm light behind Parshuram ji: soft red-gold flare + a thin lightning fork (periodic, so the loop is seamless)."""
    k = 0.5 + 0.5 * math.sin(t * 7.0)
    glow(c, x, y, 560, '#FF7A3A', a * (0.28 + 0.22 * k))
    ph = (t * 1.3) % 1.0
    if ph < 0.22:
        q = 1 - ph / 0.22
        lp = skia.Path(); lp.moveTo(x + 230, 280); lp.lineTo(x + 170, 420); lp.lineTo(x + 230, 440); lp.lineTo(x + 150, 620)
        c.drawPath(lp, P(C('#FFF8E1', int(235 * q * a)), 9)); glow(c, x + 190, 450, 200, '#FFF3E0', 0.5 * q * a)

def sabha_bg(c, t, storm=0.0):
    palace_bg(c, t)
    if storm > 0: c.drawRect(skia.Rect(0, 0, W, 1280), P(C('#2A0A20', int(90 * storm))))

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK (v4): the moment Parshuram ji storms into the swayamvar: broken Pinaka on the floor (halves still rocking),
    axe raised high with lightning behind, accusing hand at Ram ji, who stands calm with Lakshman ji behind."""
    sabha_bg(c, t, 1.0)
    flash(c, t, 780, 620)
    shiv_bow(c, 400, 1440, -6 + 4 * math.sin(t * 5), 0.72, 'left')
    shiv_bow(c, 690, 1450, 8 - 4 * math.sin(t * 5 + 1), 0.72, 'right')
    lakshman(c, 385, 1300, 0.64, t, mood='stern', look=1)
    ram(c, 220, 1335, 0.84, t, mood='calm', look=1, aura=0.7)
    stomp = abs(math.sin(t * 4.5))
    parshuram(c, 720, 1335 - 10 * stomp, 0.9, t, mood='stern', arms='axe', swing=math.sin(t * 4.5), talk=False, look=-1,
              aura=0.7, glint=0.5 + 0.5 * math.sin(t * 7))

def hook_title(c, t, a=1.0):
    """v4: ONE line, fully visible on frame 1; the voice says the same words first."""
    draw_img(c, T('h1', 'राम जी पर फरसा?', 88, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=11), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -300)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((560, 300), (90, 330)))
    else:
        hook_title(c, t); qmarks(c, t, 0.2, pos=((540, 470), (80, 470)))

def snap_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.72

def s_dhanush(c, t, Tt, L):
    """Ram ji lifts and strings Pinaka; it bends... and snaps with a flash; Sita ji watches with the varmala."""
    st = snap_time(L)
    sabha_bg(c, t)
    sita(c, 900, 1330, 0.66, t, reach=0.0, sad=False)
    ram(c, 430, 1335, 0.9, t, mood='calm', look=0.4, aura=0.5)
    by = 1335 - 0.9 * 760
    if t < st:
        q = ease(clamp(t / st))
        shiv_bow(c, 470, by + 120, -4, 0.85, 'full', bend=q, glw=0.4 + 0.4 * q)
    else:
        u = t - st; k = ease(clamp(u / 0.5))
        shiv_bow(c, 470 - 170 * k, by + 120 + 260 * k, -4 - 40 * k, 0.85, 'left', glw=0.4 * (1 - k))
        shiv_bow(c, 470 + 170 * k, by + 120 + 260 * k, -4 + 40 * k, 0.85, 'right', glw=0.4 * (1 - k))
        fa = clamp(1 - u / 0.45)
        glow(c, 470, by + 60, 700, '#FFF6D0', 0.95 * fa)
        for j in range(10):
            ang = j / 10 * math.tau; sparkle(c, 470 + math.cos(ang) * 300 * k, by + 60 + math.sin(ang) * 200 * k, 26, 1 - k)
    label(c, 'l_d', 'शिव धनुष', t, 140, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def s_krodh(c, t, Tt, L):
    """Parshuram ji thunders (axe shaking, red glow) - Ram ji stays calm, a cool blue-gold glow around him."""
    sabha_bg(c, t, 0.8)
    flash(c, t, 760, 640, 0.9)
    glow(c, 270, 700, 380, '#9FD8FF', 0.35 + 0.1 * math.sin(t * 2))
    shiv_bow(c, 520, 1370, 6, 0.5, 'right')
    lakshman(c, 420, 1290, 0.6, t, mood='stern', look=1)
    ram(c, 230, 1335, 0.86, t, mood='calm', look=1, aura=0.9, bless=True)
    parshuram(c, 720, 1340, 0.95, t, mood='stern', arms='axe', swing=0.5 * math.sin(t * 9), talk=sp(L, 0, t) and t < L[0][0] + (L[0][1] - L[0][0]) * 0.45,
              look=-1, aura=0.8, glint=0.5 + 0.5 * math.sin(t * 6))
    label(c, 'l_k', 'क्रोध!', t, 160, fill=(255, 120, 80, 255), stroke=(90, 10, 0, 255), y=200)

def fly_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.5

def s_reveal(c, t, Tt, L):
    """Parshuram ji holds out the Vishnu bow; it leaves his hand by itself and flies to Ram ji, glowing."""
    ft = fly_time(L)
    sabha_bg(c, t)
    glow(c, 540, 700, 700, '#FFE7A8', 0.25)
    rx, rgy, rs = 250, 1340, 0.92
    ram(c, rx, rgy, rs, t, mood='calm', look=1, aura=1.0)
    px, pgy, ps = 800, 1340, 0.95
    parshuram(c, px, pgy, ps, t, mood='calm' if t > ft + 0.6 else 'stern', arms='give', look=-1, aura=0.3, aura_col='#FFD54F')
    hx, hy = px - 292 * ps, pgy - 600 * ps          # Parshuram's outstretched hand
    tx, ty = rx + 175 * rs, rgy - 640 * rs          # Ram ji's raised right hand
    q = ease(clamp((t - ft) / 0.9))
    bx, by_ = lerp(hx - 30, tx + 60, q), lerp(hy, ty, q) - 260 * math.sin(math.pi * q)
    vishnu_bow(c, bx, by_, -10 + 10 * q, 0.9 + 0.15 * math.sin(math.pi * q), 0.6 + 0.4 * q, t)
    if t > ft:
        for j in range(6):   # a trail of golden light behind the flying bow
            qq = max(0.0, q - j * 0.06)
            glow(c, lerp(hx - 30, tx + 60, qq), lerp(hy, ty, qq) - 260 * math.sin(math.pi * qq), 50, '#FFE082', 0.5 * (1 - j / 6) * (q < 1 or j == 0))
    if t > ft + 0.9:
        k = ease(clamp((t - ft - 0.9) / 0.4))
        glow(c, tx, ty, 300, '#FFF3B0', 0.6 * k)
        for j in range(8):
            ang = j / 8 * math.tau + t; sparkle(c, tx + 60 + math.cos(ang) * 170 * k, ty + math.sin(ang) * 120 * k, 20, k)
    label(c, 'l_r', 'विष्णु धनुष', t, 140, fill=(160, 220, 255, 255), stroke=(10, 30, 90, 255), y=200)

def s_narayan(c, t, Tt, L):
    """close-up of Ram ji with Narayan's light (chakra glowing behind); Parshuram ji bows with folded hands and turns to the forest."""
    vaikunth_bg(c, t)
    light_rays(c, 540, 760, t, 0.5, col='#FFF3B0')
    chakra(c, 540, 560, 120, t, 0.35)
    ram(c, 540, 1800, 1.45, t, mood='calm', look=0.4, aura=1.0, bless=True, bow=False)
    k = ease(clamp(t / 0.4))
    parshuram(c, 175, 1350 + 0 * k, 0.6, t, mood='calm', arms='namaste', look=1, aura=0.4, aura_col='#FFD54F')
    label(c, 'l_n', 'नारायण!', t, 150, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh over Ram ji, calm, blessing."""
    vaikunth_bg(c, t)
    ram(c, 540, 1640, 1.0, t, mood='calm', aura=1.0, bless=True, look=0.0)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#D84315'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(200, 60, 20, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
    if L:
        a = ease((t - L[-1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[-1][2], 70, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 380, a)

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

FN = dict(hook=s_hook, dhanush=s_dhanush, krodh=s_krodh, reveal=s_reveal, narayan=s_narayan, lesson=s_lesson, outro=s_outro)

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

