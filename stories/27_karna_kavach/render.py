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


SSKIN = '#EDC09A'
from gart import face
from sart import light_rays
def vaikunth_bg(c, t):
    grad_bg(c, '#140F4A', '#3A2A8A', '#FFCF8A', 1400); glow(c, 760, 700, 800, '#FFF3B0', 0.35)
    light_rays(c, 760, 600, t, 0.45, col='#FFF3B0')
    for i in range(6):   # soft clouds of Vaikunth
        x = ((i * 230 + t * 18) % (W + 300)) - 150; y = 1250 + (i % 3) * 40
        c.save(); c.translate(x, y); c.scale(1, 0.35); glow(c, 0, 0, 260, '#FFFFFF', 0.45); c.restore()
    fl = skia.Path(); fl.moveTo(-20, 1300); fl.quadTo(540, 1260, W + 20, 1300); fl.lineTo(W + 20, H); fl.lineTo(-20, H); fl.close()
    c.drawPath(fl, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1280), skia.Point(0, H)], [C('#E8C88A'), C('#4A2A48')])))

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



# ================= story 27: Karna gives away his kavach-kundal (Mahabharat, Van Parva, Kundalaharan) =================
KSKIN = '#E7B27E'    # Karna ji: warm golden-brown (Surya putra)
BSKIN = '#D9A27A'    # the old brahmin
ISKIN = '#EBC08F'    # Indra dev

def sun(c, x, y, r, t, a=1.0):
    """the noon sun Karna ji worships: big glow, slowly turning flame rays, bright disc."""
    glow(c, x, y, r * 5.5, '#FFF3B0', 0.55 * a)
    for k in range(16):
        ang = k / 16 * math.tau + t * 0.3
        L = r * (1.9 if k % 2 else 2.3 + 0.12 * math.sin(t * 5 + k))
        p = skia.Path(); p.moveTo(x + math.cos(ang - .1) * r, y + math.sin(ang - .1) * r)
        p.lineTo(x + math.cos(ang) * L, y + math.sin(ang) * L); p.lineTo(x + math.cos(ang + .1) * r, y + math.sin(ang + .1) * r); p.close()
        c.drawPath(p, P(C('#FFB300' if k % 2 else '#FFD54F', int(220 * a))))
    c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(x, y - r * .2), r * 1.1, [C('#FFFDE7', int(255 * a)), C('#FFCA28', int(255 * a))])))

def ghat_bg(c, t, sun_xy=(540, 520), sun_r=105, sun_a=1.0):
    """Ganga ghat at noon: saffron-gold sky, blazing sun, river, sandstone steps."""
    grad_bg(c, '#6A1E14', '#D9622A', '#FFD08A', 1060)
    light_rays(c, sun_xy[0], sun_xy[1], t, 0.55, col='#FFF3B0')
    sun(c, sun_xy[0], sun_xy[1], sun_r, t, sun_a)
    for x0, h, w in ((-60, 120, 170), (880, 150, 200)):   # far temple shikhars on the other bank
        p = skia.Path(); p.moveTo(x0, 1060); p.lineTo(x0, 1060 - h * .45); p.quadTo(x0 + w * .1, 1060 - h * .9, x0 + w / 2, 1060 - h)
        p.quadTo(x0 + w * .9, 1060 - h * .9, x0 + w, 1060 - h * .45); p.lineTo(x0 + w, 1060); p.close(); c.drawPath(p, P(C('#7A3A22')))
    c.drawRect(skia.Rect(0, 1055, W, 1200), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1055), skia.Point(0, 1200)], [C('#F3A04A'), C('#5A3A6A')])))
    for i in range(14):
        rr = random.Random(i * 5 + 3); y = rr.uniform(1070, 1190); x = (rr.uniform(0, W) + t * rr.uniform(20, 60)) % (W + 200) - 100
        c.drawLine(x, y, x + rr.uniform(60, 160), y, P(C('#FFE8B0', 140), 4))
    glow(c, sun_xy[0], 1110, 260, '#FFF3B0', 0.45)   # the sun's reflection
    for k, y in enumerate(range(1200, 1700, 70)):     # ghat steps
        c.drawRect(skia.Rect(0, y, W, y + 70), P(C(blend('#C9925A', '#5A3420', k / 7))))
        c.drawLine(0, y, W, y, P(C('#E8B27A', 200), 5))
    c.drawRect(skia.Rect(0, 1690, W, H), P(C('#3A2014')))

def kavach_shape(w=110):
    p = skia.Path(); p.moveTo(-w, -640); p.quadTo(0, -668, w, -640); p.lineTo(w * .86, -430); p.quadTo(0, -400, -w * .86, -430); p.close()
    return p

def kavach_paint(top=-660, bot=-410):
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, top), skia.Point(0, bot)], [C('#FFF1A8'), C('#F5B400'), C('#C98A00')], [0.0, 0.5, 1.0]))

def kavach_detail(c, t, w=110):
    """sun emblem + scale rows on the golden breastplate (local coords, chest centre at (0, -545))."""
    for row in range(4):
        y = -615 + row * 48
        for k in range(-3, 4):
            c.drawArc(skia.Rect(k * 30 - 16, y - 12, k * 30 + 16, y + 16), 0, 180, False, P(C('#B07800', 170), 3))
    c.drawCircle(0, -545, 44, P(C('#FFF8D0'))); c.drawCircle(0, -545, 44, P(C('#C98A00'), 5))
    for k in range(12):
        ang = k / 12 * math.tau + t * 0.8
        c.drawLine(math.cos(ang) * 50, -545 + math.sin(ang) * 50, math.cos(ang) * 66, -545 + math.sin(ang) * 66, P(C('#FFB300'), 6))
    c.drawCircle(0, -545, 20, P(C('#FF8F00')))
    c.drawPath(kavach_shape(w), P(C('#8A5A00'), 5))
    sh = (t * 0.7) % 1.6   # moving shine
    if sh < 1:
        c.save(); c.clipPath(kavach_shape(w), skia.ClipOp.kIntersect, True)
        x = lerp(-180, 180, sh); c.drawLine(x - 40, -680, x + 40, -400, P(C('#FFFFFF', 150), 26)); c.restore()

def kundal(c, x, y, r, t, glw=1.0):
    if glw > 0: glow(c, x, y, r * 3, '#FFE082', 0.6 * glw)
    c.drawCircle(x, y, r, P(C('#FFC107'))); c.drawCircle(x, y, r, P(C('#A06A00'), max(2, r * .15)))
    c.drawCircle(x, y, r * .45, P(C('#E53935'))); c.drawCircle(x - r * .15, y - r * .2, r * .15, P(C('#FFFFFF', 200)))

def kavach_obj(c, x, y, s, t, glw=1.0, kundals=True):
    """the kavach (off the body) with the two kundal above it; (x, y) = breastplate centre."""
    c.save(); c.translate(x, y); c.scale(s, s); c.translate(0, 535)
    if glw > 0:
        glow(c, 0, -540, 330, '#FFF3B0', 0.75 * glw)
        for j in range(8):
            ang = j / 8 * math.tau + t * 1.5; sparkle(c, math.cos(ang) * 190, -540 + math.sin(ang) * 170, 18, 0.8 * glw, '#FFFFFF')
    c.drawPath(kavach_shape(), kavach_paint()); kavach_detail(c, t)
    if kundals:
        for sx in (-1, 1): kundal(c, sx * 70, -745 + 8 * math.sin(t * 4 + sx), 26, t, glw)
    c.restore()

def karna(c, x, gy, s=1.0, t=0.0, kavach=True, arms='bow', mood='calm', look=0.0, aura=0.0, closed=False, give=1.0):
    """Daanveer Karna: Surya putra, gold crown, maroon dhoti, golden angavastra; born with the golden kavach (breastplate
    with a sun emblem) and glowing kundal. arms: bow / give (both hands held out to the viewer's right) / lift (both hands
    raised in front of the chest) / namaste."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -700
    if aura > 0:
        for k in range(4): c.drawCircle(0, cy, 150 + k * 55, P(C('#FFE082', int(60 * aura))))
        c.drawCircle(0, cy, 158, P(C('#FFD54F', int(150 * aura)), 9))
    if arms == 'bow':
        bp = skia.Path(); bp.moveTo(-150, -920); bp.quadTo(-270, -520, -150, -140)
        c.drawPath(bp, P(C('#5A3418'), 18)); c.drawPath(bp, P(C(GOLD), 5)); c.drawLine(-150, -920, -150, -140, P(C('#F5E6C8'), 3))
    dh = skia.Path(); dh.moveTo(-88, -430); dh.lineTo(88, -430); dh.lineTo(114, -30); dh.lineTo(-114, -30); dh.close()
    c.drawPath(dh, P(C('#8E1B2A'))); c.drawRect(skia.Rect(-114, -54, 114, -30), P(C(GOLD))); c.drawLine(0, -425, 0, -40, P(C(GOLD), 8))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 46 - 33, -34, sx * 46 + 33, 0), P(C(KSKIN)))
    tor = skia.Path(); tor.moveTo(-104, -622); tor.quadTo(0, -648, 104, -622); tor.lineTo(88, -420); tor.lineTo(-88, -420); tor.close()
    c.drawPath(tor, P(C(KSKIN)))
    if kavach:
        c.drawPath(kavach_shape(), kavach_paint()); kavach_detail(c, t)
    else:   # the body stays whole and unhurt; a soft golden glow where the armour was
        glow(c, 0, -540, 150, '#FFE9A0', 0.45 + 0.15 * math.sin(t * 4))
        mp = P(C(blend(KSKIN, '#6A2A10', .3)), 4)
        c.drawArc(skia.Rect(-90, -610, 0, -530), 20, 140, False, mp); c.drawArc(skia.Rect(0, -610, 90, -530), 20, 140, False, mp)
        c.drawLine(-80, -618, 70, -440, P(C('#FFFFFF'), 5))   # janeu
    c.drawRect(skia.Rect(-92, -444, 92, -412), P(C(GOLD)))
    sh = skia.Path(); sh.moveTo(-104, -622); sh.lineTo(-62, -628); sh.lineTo(-40, -560); sh.lineTo(-70, -540); sh.close()
    c.drawPath(sh, P(C('#FFB300')))
    ap = P(C(KSKIN), 32)
    if arms == 'bow':
        c.drawLine(-97, -605, -142, -470, ap); c.drawCircle(-150, -460, 23, P(C(KSKIN)))
        c.drawLine(97, -605, 124, -430, ap); c.drawCircle(126, -418, 21, P(C(KSKIN)))
    elif arms == 'give':
        hx = lerp(150, 250, give)
        c.drawLine(97, -605, hx, -650, ap); c.drawCircle(hx + 6, -652, 23, P(C(KSKIN)))
        c.drawLine(-97, -605, 20, -520, ap); c.drawLine(20, -520, hx - 20, -560, ap); c.drawCircle(hx - 14, -562, 23, P(C(KSKIN)))
    elif arms == 'lift':
        for sx in (-1, 1):
            c.drawLine(sx * 97, -605, sx * 150, -720, ap); c.drawLine(sx * 150, -720, sx * 100, -860, ap); c.drawCircle(sx * 100, -868, 23, P(C(KSKIN)))
    else:   # namaste
        for sx in (-1, 1): c.drawLine(sx * 97, -605, sx * 122, -470, ap); c.drawLine(sx * 122, -470, sx * 22, -520, ap)
        pm = skia.Path(); pm.moveTo(0, -612); pm.quadTo(36, -552, 26, -500); pm.lineTo(-26, -500); pm.quadTo(-36, -552, 0, -612); pm.close()
        c.drawPath(pm, P(C(KSKIN))); c.drawLine(0, -602, 0, -505, P(C(blend(KSKIN, '#7A3A10', .4)), 3))
    for sx in (-1, 1): c.drawLine(sx * 112, -490, sx * 118, -472, P(C(GOLD), 10))
    c.drawRect(skia.Rect(-24, -665, 24, -620), P(C(KSKIN)))
    c.drawArc(skia.Rect(-62, -680, 62, -560), 20, 140, False, P(C('#FFC107'), 9))
    for sx in (-1, 1):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(min(sx * 62, sx * 100), cy - 40, max(sx * 62, sx * 100), cy + 120), 18, 18), P(C('#1A1020')))
    calm_face(c, 0, cy, 76, KSKIN, mood, False, t, look, tilak='#D50000', closed=closed)
    hp = skia.Path(); hp.moveTo(-78, cy - 5); hp.quadTo(-80, cy - 90, 0, cy - 84); hp.quadTo(80, cy - 90, 78, cy - 5); hp.quadTo(40, cy - 64, 0, cy - 58); hp.quadTo(-40, cy - 64, -78, cy - 5)
    c.drawPath(hp, P(C('#1A1020')))
    if kavach:
        for sx in (-1, 1): kundal(c, sx * 80, cy + 30, 22, t, 0.8)
    crown(c, cy - 20, 64, 115)
    c.drawCircle(0, cy - 20 - 50 - 115 * .45, 22, P(C('#FFF3B0', 120)))   # small sun jewel glow on the crown
    c.restore()

def brahmin(c, x, gy, s=1.0, t=0.0, arms='ask', talk=False, look=-1.0, walk=0.0, a=1.0):
    """Indra in disguise: an old brahmin with white hair and beard, white dhoti, saffron angavastra, staff and kamandal.
    arms: ask (right hand held out, palm up, towards the viewer's left) / take (both hands out) / walk."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    if a < 1: c.saveLayerAlpha(None, int(255 * clamp(a)))
    cy = -690
    c.drawLine(170, -1000, 150, 0, P(C('#6A4020'), 16))   # staff in his left hand
    for i, lx in enumerate((-40, 40)):
        st = math.sin(t * 6 + i * math.pi) * walk * 20
        c.drawOval(skia.Rect(lx - 32 + st, -34, lx + 32 + st, 0), P(C(BSKIN)))
    dh = skia.Path(); dh.moveTo(-84, -430); dh.lineTo(84, -430); dh.lineTo(108, -30); dh.lineTo(-108, -30); dh.close()
    c.drawPath(dh, P(C('#F3EEE2'))); c.drawRect(skia.Rect(-108, -50, 108, -30), P(C('#E65100')))
    tor = skia.Path(); tor.moveTo(-96, -615); tor.quadTo(0, -640, 96, -615); tor.lineTo(82, -420); tor.lineTo(-82, -420); tor.close()
    c.drawPath(tor, P(C(BSKIN)))
    sh = skia.Path(); sh.moveTo(-96, -615); sh.lineTo(-50, -622); sh.lineTo(82, -440); sh.lineTo(40, -430); sh.close()
    c.drawPath(sh, P(C('#EF6C00')))
    c.drawLine(-70, -612, 60, -440, P(C('#FFFFFF'), 5))
    for i in range(13):
        ang = math.pi * (0.12 + 0.76 * i / 12); c.drawCircle(math.cos(ang) * 62, -636 + math.sin(ang) * 92, 8, P(C('#6A2A14')))
    ap = P(C(BSKIN), 28)
    c.drawLine(92, -600, 150, -560, ap); c.drawCircle(152, -560, 21, P(C(BSKIN)))   # left hand on the staff
    if arms in ('ask', 'take'):
        reach = 0.85 + 0.15 * math.sin(t * 3)
        hx, hy = -92 - 170 * reach, -600 + 10 * reach
        c.drawLine(-92, -600, hx, hy, ap)
        cup = skia.Path(); cup.moveTo(hx - 34, hy - 6); cup.quadTo(hx, hy + 30, hx + 30, hy - 6); cup.close(); c.drawPath(cup, P(C(BSKIN)))
        c.drawCircle(hx, hy, 20, P(C(BSKIN)))
    else:
        c.drawLine(-92, -600, -110, -440, ap); c.drawCircle(-112, -430, 20, P(C(BSKIN)))
        km = skia.Path(); km.moveTo(-150, -420); km.quadTo(-112, -350, -74, -420); km.close(); c.drawPath(km, P(C('#8D5A2C')))
    c.drawRect(skia.Rect(-22, -655, 22, -612), P(C(BSKIN)))
    c.drawCircle(0, cy - 8, 80, P(C('#E8E8E8')))   # white hair
    calm_face(c, 0, cy, 72, BSKIN, 'calm', False, t, look, tilak=None, mouth_on=False)
    bd = skia.Path(); bd.moveTo(-70, cy + 10); bd.quadTo(-66, cy + 140, 0, cy + 175); bd.quadTo(66, cy + 140, 70, cy + 10)
    bd.quadTo(56, cy + 60, 28, cy + 50); bd.quadTo(0, cy + 70, -28, cy + 50); bd.quadTo(-56, cy + 60, -70, cy + 10); bd.close()
    c.drawPath(bd, P(C('#F2F2F2')))
    for sx in (-1, 1):
        ms = skia.Path(); ms.moveTo(0, cy + 28); ms.quadTo(sx * 30, cy + 20, sx * 44, cy + 42); c.drawPath(ms, P(C('#FAFAFA'), 10))
    if talk:
        o = abs(math.sin(t * 12)) * .8 + .2; c.drawOval(skia.Rect(-16, cy + 42, 16, cy + 48 + 18 * o), P(C('#5A1E10')))
    else:
        c.drawArc(skia.Rect(-20, cy + 32, 20, cy + 52), 20, 140, False, P(C('#5A1E10'), 5))
    for i in range(3): c.drawLine(-36, cy - 62 + i * 10, 36, cy - 62 + i * 10, P(C('#F5F0E8'), 5))
    c.drawCircle(0, cy - 52, 6, P(C('#D50000')))
    hp = skia.Path(); hp.moveTo(-76, cy - 5); hp.quadTo(-78, cy - 88, 0, cy - 82); hp.quadTo(78, cy - 88, 76, cy - 5); hp.quadTo(38, cy - 62, 0, cy - 56); hp.quadTo(-38, cy - 62, -76, cy - 5)
    c.drawPath(hp, P(C('#E8E8E8')))
    c.drawCircle(0, cy - 100, 30, P(C('#E8E8E8')))   # shikha bun
    if a < 1: c.restore()
    c.restore()

def vajra(c, x, y, s=1.0, ang=0.0, glw=0.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    if glw > 0: glow(c, 0, 0, 160, '#9FD8FF', 0.5 * glw)
    g = P(C('#FFC107')); gd = P(C('#A06A00'), 3)
    c.drawRect(skia.Rect(-8, -70, 8, 70), g)
    for sy in (-1, 1):
        for dx in (-26, 0, 26):
            pr = skia.Path(); pr.moveTo(0, sy * 60); pr.quadTo(dx * 1.4, sy * 95, dx * .4, sy * 130); c.drawPath(pr, P(C('#FFC107'), 9))
    c.drawCircle(0, 0, 18, g); c.drawCircle(0, 0, 18, gd)
    c.restore()

def indra(c, x, gy, s=1.0, t=0.0, a=1.0, aura=1.0):
    """Indra dev revealed: golden crown, gold dhoti, red angavastra, blessing hand, vajra in the left hand."""
    c.save()
    if a < 1: c.saveLayerAlpha(None, int(255 * clamp(a)))
    prince(c, x, gy, s, t, skin=ISKIN, dhoti='#F2B233', sash='#C62828', mood='calm', look=-1, bow=False, bless=True, aura=aura)
    vajra(c, x - 150 * s, gy - 470 * s, 1.0 * s, -20, 0.8)
    if a < 1: c.restore()
    c.restore()

def arrow_shot(c, t, tx, ty, ph, period=1.0, seed=1):
    """an arrow flying in from the right and bouncing off the kavach with sparks (periodic)."""
    rr = random.Random(seed); q = ((t + ph) % period) / period
    y0 = ty + rr.uniform(-60, 60)
    hit = 0.55
    if q < hit:
        k = q / hit; x = lerp(W + 150, tx + 70, k); y = lerp(y0 - 120, ty, k)
        ang = math.degrees(math.atan2(ty - (y0 - 120), (tx + 70) - (W + 150)))
        c.save(); c.translate(x, y); c.rotate(ang)
        c.drawLine(-170, 0, 0, 0, P(C('#5A3418'), 8))
        hd = skia.Path(); hd.moveTo(18, 0); hd.lineTo(-10, -12); hd.lineTo(-10, 12); hd.close(); c.drawPath(hd, P(C('#90A4AE')))
        for j in (-1, 1): c.drawLine(-170, 0, -195, j * 14, P(C('#E0E0E0'), 5))
        c.restore()
    else:
        k = (q - hit) / (1 - hit)
        glow(c, tx + 60, ty, 140, '#FFF3B0', 0.9 * (1 - k))
        for j in range(6):
            ang = j / 6 * math.tau + seed; sparkle(c, tx + 60 + math.cos(ang) * 90 * k, ty + math.sin(ang) * 90 * k, 16, 1 - k)
        x = tx + 60 + 380 * k; y = ty - 300 * k + 500 * k * k
        c.save(); c.translate(x, y); c.rotate(-200 + 720 * k)
        c.saveLayerAlpha(None, int(255 * (1 - k)))
        c.drawLine(-80, 0, 0, 0, P(C('#5A3418'), 8)); c.restore(); c.restore()

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK (v4): the daan itself, already happening: Karna ji holds out the glowing kavach and kundal, the old
    brahmin reaches for them, the noon sun blazing above the ghat."""
    ghat_bg(c, t, (540, 560), 95)
    karna(c, 290, 1345, 0.92, t, kavach=False, arms='give', mood='calm', look=1, aura=0.6, give=0.9 + 0.1 * math.sin(t * 3))
    brahmin(c, 815, 1345, 0.9, t, arms='ask', look=-1)
    kavach_obj(c, 555, 800 + 18 * math.sin(t * 3.2), 0.8 + 0.03 * math.sin(t * 6), t, 1.0)
    for i in range(10):   # golden motes drifting up from the kavach
        rr = random.Random(i * 11 + 2); q = (t * rr.uniform(0.5, 0.9) + rr.uniform(0, 1)) % 1
        c.drawCircle(555 + rr.uniform(-160, 160), lerp(900, 560, q), rr.uniform(4, 8), P(C('#FFF3B0', int(230 * math.sin(math.pi * q)))))

def hook_title(c, t, a=1.0):
    """v4: ONE line, fully visible on frame 1; the voice says the same words first."""
    draw_img(c, T('h1', 'अमर कवच दान में?', 92, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=11), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -300)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((990, 360), (90, 380)))
    else:
        hook_title(c, t); qmarks(c, t, 0.2, pos=((990, 470), (90, 470)))

def s_kavach(c, t, Tt, L):
    """Karna ji with bow, the golden kavach on his chest: arrows fly in and bounce off with sparks."""
    ghat_bg(c, t, (540, 470), 80)
    gy, s = 1350, 1.0
    karna(c, 470, gy, s, t, kavach=True, arms='bow', mood='calm', look=1, aura=0.5)
    for j in range(3): arrow_shot(c, t, 470, gy - 545 * s, j * 0.37, 1.1, seed=j + 1)
    label(c, 'l_k', 'अभेद्य कवच!', t, 130, fill=(255, 230, 140, 255), stroke=(120, 40, 0, 255), y=200)

def s_maang(c, t, Tt, L):
    """noon puja at the ghat: Karna ji in namaste to the sun; the old brahmin walks up and holds out his hand. A faint
    golden shimmer of Indra's crown above him hints who he is."""
    ghat_bg(c, t, (540, 470), 80)
    karna(c, 300, 1345, 0.92, t, kavach=True, arms='namaste', mood='calm', look=1, aura=0.4, closed=t < 0.9)
    k = ease(clamp(t / 1.0))
    bx = lerp(1000, 800, k)
    brahmin(c, bx, 1345, 0.9, t, arms='ask' if k >= 1 else 'walk', look=-1, walk=1 - k, talk=False)
    sh = 0.25 + 0.2 * math.sin(t * 5)
    c.save(); c.translate(bx, 1345 - 0.9 * 720)
    c.saveLayerAlpha(None, int(255 * sh)); crown(c, -40, 64 * 0.9, 110 * 0.9); c.restore(); c.restore()
    glow(c, bx, 1345 - 0.9 * 860, 120, '#FFE082', sh * 0.6)
    label(c, 'l_m', 'ब्राह्मण?', t, 140, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def take_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.55

def s_reveal(c, t, Tt, L):
    """Surya Dev (in his disc, top) had warned him; Karna ji smiles and lifts the kavach off in a burst of light; it
    floats to the brahmin's hands. Non-graphic: only light."""
    ghat_bg(c, t, (540, 470), 1, 0.0)
    surya(c, 830, 420, 0.42, t, glow=0.9, chariot=False)
    tt_ = take_time(L)
    gy, s, kx = 1345, 0.95, 330
    off = t > tt_
    karna(c, kx, gy, s, t, kavach=not off, arms='lift' if not off else 'give', mood='calm', look=1, aura=0.7)
    brahmin(c, 840, gy, 0.88, t, arms='ask', look=-1)
    if off:
        q = ease(clamp((t - tt_) / 0.9))
        sx_, sy_ = kx, gy - 545 * s
        ex, ey = 840 - 250 * 0.88, gy - 680 * 0.88
        kavach_obj(c, lerp(sx_, ex, q), lerp(sy_, ey, q) - 180 * math.sin(math.pi * q), lerp(0.95, 0.7, q), t, 1.0)
        fa = clamp(1 - (t - tt_) / 0.45)
        glow(c, sx_, sy_, 520, '#FFF6D0', 0.95 * fa)
    label(c, 'l_r', 'कवच दान!', t, 140, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_daanveer(c, t, Tt, L):
    """the brahmin turns into Indra dev in a flash of light and blesses Karna ji, who stands in namaste, glowing; petals fall."""
    ghat_bg(c, t, (540, 470), 85)
    light_rays(c, 540, 700, t, 0.4, col='#FFF3B0')
    k = ease(clamp((t - 0.3) / 0.6))
    karna(c, 330, 1345, 0.98, t, kavach=False, arms='namaste', mood='calm', look=1, aura=1.0)
    brahmin(c, 800, 1345, 0.88, t, arms='take', look=-1, a=1 - k)
    indra(c, 800, 1345, 0.9, t, a=k, aura=k)
    if 0 < t - 0.3 < 0.7: glow(c, 800, 900, 450, '#FFFFFF', 0.8 * math.sin(math.pi * (t - 0.3) / 0.7))
    for i in range(16):   # flower rain
        rr = random.Random(i * 7 + 9); q = (t * rr.uniform(0.25, 0.4) + rr.uniform(0, 1)) % 1
        x = rr.uniform(40, 1040) + math.sin(t * 2 + i) * 25; y = lerp(300, 1350, q)
        c.drawOval(skia.Rect(x - 11, y - 6, x + 11, y + 6), P(C(['#FFB300', '#E53935', '#FFF59D'][i % 3], 230)))
    label(c, 'l_d', 'दानवीर कर्ण!', t, 140, fill=(255, 236, 160, 255), stroke=(130, 30, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh over Ram ji, calm, blessing."""
    ghat_bg(c, t, (540, 760), 80)
    karna(c, 540, 1650, 1.0, t, kavach=False, arms='namaste', mood='calm', look=0.0, aura=1.0)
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

FN = dict(hook=s_hook, kavach=s_kavach, maang=s_maang, reveal=s_reveal, daanveer=s_daanveer, lesson=s_lesson, outro=s_outro)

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

