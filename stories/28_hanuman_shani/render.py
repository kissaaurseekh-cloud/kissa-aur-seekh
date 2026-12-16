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
    if kneel:
        lg = skia.Path(); lg.addRRect(skia.RRect.MakeRectXY(skia.Rect(-170, -280, 170, -190), 45, 45)); c.drawPath(lg, P(C(dhoti)))
        c.drawRect(skia.Rect(-170, -210, 170, -192), P(C(border)))
    else:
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
def hanuman(c, x, gy, s=1.0, t=0.0, aura=0.0, talk=False, look=(0, 0), arms='bless', blink_off=2.0, walk=0.0, facing=1, swing=0.0):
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
    if arms not in ('bless', 'lift', 'strike'):   # gada carried on his back, head above his left shoulder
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
    elif arms == 'strike':   # both hands on the gada, swinging it (swing: degrees from straight up, + = towards his front/right)
        gx_, gy_ = 0, -870
        ang = math.radians(swing)
        hx_, hy_ = gx_ + math.sin(ang) * 300, gy_ - math.cos(ang) * 300
        for sx in (-1, 1):
            c.drawLine(sx * 165, -870, sx * 120 + hx_ * .5, -760 + (hy_ + 870) * .5, ap)
            c.drawLine(sx * 120 + hx_ * .5, -760 + (hy_ + 870) * .5, hx_ + sx * 18, hy_ + 20, ap)
        c.save(); c.translate(hx_, hy_); c.rotate(swing); gada(c, 0, -330, 60, 1.45); c.restore()
        c.drawCircle(hx_, hy_ + 10, 34, P(C(HFACE))); c.drawCircle(hx_, hy_ + 40, 30, P(C(HFACE)))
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

# ---------- Shani Dev (from story 16) ----------
def crown_at(c, cx, cy, r, col=GOLD, gem='#E53935', tall=1.0):
    """crown sized for a head of radius r centred at (cx, cy)."""
    c.save(); c.translate(cx, cy); c.scale(r / 78, r / 78); crown(c, -22, 62, 100 * tall, col, gem); c.restore()
# ---------- Shani Dev: deep indigo-dark skin, dark blue dhoti, gold crown with a blue sapphire (neelam), sword, crow vahan ----------
SSK = '#3A4A86'; SLINE = '#090B1C'
def shani_face(c, cx, cy, r, t, eyes='down', talk=False, mood='calm'):
    c.drawCircle(cx, cy, r, P(C(SSK)))
    c.drawCircle(cx - r * .95, cy + 5, r * .2, P(C(SSK))); c.drawCircle(cx + r * .95, cy + 5, r * .2, P(C(SSK)))
    ey = cy - r * .1; lw = 4 * max(1, r / 80)
    for ex in (cx - r * .36, cx + r * .36):
        if eyes == 'closed':
            c.drawArc(skia.Rect(ex - r * .19, ey - r * .1, ex + r * .19, ey + r * .1), 15, 150, False, P(C(SLINE), lw * 1.2)); continue
        e = skia.Path(); e.moveTo(ex - r * .2, ey); e.quadTo(ex, ey - r * .17, ex + r * .2, ey); e.quadTo(ex, ey + r * .11, ex - r * .2, ey)
        c.drawPath(e, P(C('#FFFFFF')))
        c.save(); c.clipPath(e, skia.ClipOp.kIntersect, True)
        if eyes == 'down':   # half-lowered lids, eyes turned down and to the side (the "tedhi nazar")
            c.drawCircle(ex + r * .05, ey + r * .045, r * .09, P(C('#0A0816')))
            c.drawRect(skia.Rect(ex - r * .3, ey - r * .3, ex + r * .3, ey - r * .015), P(C(SSK)))
        else:
            c.drawCircle(ex, ey - r * .015, r * .09, P(C('#0A0816')))
        c.restore()
        if eyes == 'down':
            lid = skia.Path(); lid.moveTo(ex - r * .22, ey - r * .005); lid.quadTo(ex, ey - r * .05, ex + r * .22, ey - r * .005)
        else:
            lid = skia.Path(); lid.moveTo(ex - r * .23, ey + 1); lid.quadTo(ex, ey - r * .19, ex + r * .23, ey + 1)
        c.drawPath(lid, P(C(SLINE), lw))
    by = ey - r * .3; bp = P(C(SLINE), 5 * max(1, r / 80))
    for sx in (-1, 1):
        o, i_ = cx + sx * r * .56, cx + sx * r * .16
        if mood == 'stern': c.drawLine(o, by - r * .08, i_, by + r * .05, bp)
        else:
            bp2 = skia.Path(); bp2.moveTo(o, by + 2); bp2.quadTo((o + i_) / 2, by - r * .1, i_, by); c.drawPath(bp2, bp)
    c.drawPath(nose(cx, cy, r), P(C('#000000', 70), lw))
    my = cy + r * .44
    if talk and math.sin(t * 12) > 0: c.drawOval(skia.Rect(cx - r * .14, my, cx + r * .14, my + r * .16), P(C('#2A0A10')))
    elif eyes == 'down': c.drawLine(cx - r * .14, my + r * .04, cx + r * .14, my + r * .04, P(C('#1A0810'), lw))   # serene, not smiling
    else: c.drawArc(skia.Rect(cx - r * .2, my - r * .12, cx + r * .2, my + r * .08), 35, 110, False, P(C('#1A0810'), lw))
    tp = skia.Path(); tp.moveTo(cx - r * .09, cy - r * .64); tp.lineTo(cx, cy - r * .32); tp.lineTo(cx + r * .09, cy - r * .64)
    c.drawPath(tp, P(C('#E53935')))
    for sx in (-1, 1):
        c.drawCircle(cx + sx * r * 1.0, cy + r * .32, r * .17, P(C('#FFC107'))); c.drawCircle(cx + sx * r * 1.0, cy + r * .32, r * .07, P(C('#1565C0')))

def sword(c, x, y0, y1, s=1.0):
    """upright sword, hilt at y0 (in hand), tip at y1 (above)."""
    bl = skia.Path(); bl.moveTo(x - 14 * s, y0 - 30 * s); bl.lineTo(x - 12 * s, y1 + 40 * s); bl.lineTo(x, y1); bl.lineTo(x + 12 * s, y1 + 40 * s); bl.lineTo(x + 14 * s, y0 - 30 * s); bl.close()
    c.drawPath(bl, P(C('#CFD8E6'))); c.drawLine(x, y0 - 35 * s, x, y1 + 30 * s, P(C('#8A9AB5'), 3 * s))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 42 * s, y0 - 38 * s, x + 42 * s, y0 - 22 * s), 8, 8), P(C('#E0B44A')))
    c.drawRect(skia.Rect(x - 9 * s, y0 - 24 * s, x + 9 * s, y0 + 40 * s), P(C('#5A2A10')))
    c.drawCircle(x, y0 + 46 * s, 11 * s, P(C('#E0B44A')))

def shani(c, x, gy, s=1.0, t=0.0, pose='stand', eyes='down', aura=0.0, talk=False, mood='calm', sword_on=True):
    """Shani Dev. pose: stand (abhay mudra + sword) / sit (dhyan, hands joined)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    if pose in ('sit', 'bound'): c.translate(0, 200)
    cy = -760
    if aura > 0:
        glow(c, 0, cy + 60, 430, '#6F8BFF', 0.55 * aura)
        c.drawCircle(0, cy - 10, 200 + 6 * math.sin(t * 3), P(C('#9FB4FF', int(170 * aura)), 7))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-96, cy - 40, 96, cy + 150), 40, 40), P(C('#0A0814')))   # long hair behind
    if pose in ('sit', 'bound'):
        c.save(); c.scale(1.25, 1.0); body(c, SSK, '#1E3A8A', '#0B0F2E', border='#F2C14E', kneel=True); c.restore()
    else:
        body(c, SSK, '#1E3A8A', '#0B0F2E', border='#F2C14E')
    for i in range(3): c.drawArc(skia.Rect(-80 - i * 14, -640, 80 + i * 14, -520 + i * 20), 15, 150, False, P(C('#FFC107' if i % 2 else '#F2C14E'), 7))
    if pose == 'bound':   # kneeling, arms hanging down, iron cuffs on the wrists (chains drawn by the scene)
        arm(c, SSK, -100, -600, -170, -430, 32); arm(c, SSK, 100, -600, 170, -430, 32)
        for sx in (-1, 1):
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(sx * 170 - 34, -470, sx * 170 + 34, -430), 8, 8), P(C('#4A4A52')))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(sx * 170 - 34, -470, sx * 170 + 34, -430), 8, 8), P(C('#9A9AA8'), 4))
    elif pose == 'sit':
        arm(c, SSK, -100, -600, -14, -520, 32); arm(c, SSK, 100, -600, 14, -520, 32)
        hp_ = skia.Path(); hp_.moveTo(-20, -505); hp_.lineTo(0, -610); hp_.lineTo(20, -505); hp_.close(); c.drawPath(hp_, P(C(SSK)))
    else:
        if sword_on:
            arm(c, SSK, -96, -600, -160, -450); sword(c, -160, -450, -930)
            c.drawOval(skia.Rect(-190, -480, -130, -420), P(C(SSK)))
        else:
            arm(c, SSK, -96, -600, -120, -440)
        arm(c, SSK, 96, -600, 170, -760)   # abhay mudra
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(145, -850, 195, -770), 20, 20), P(C(SSK)))
        c.drawCircle(170, -800, 7, P(C('#FFC107')))
    shani_face(c, 0, cy, 78, t, eyes, talk, mood)
    hp = skia.Path(); hp.moveTo(-80, cy - 5); hp.quadTo(-82, cy - 92, 0, cy - 86); hp.quadTo(82, cy - 92, 80, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 60); hp.quadTo(-40, cy - 66, -80, cy - 5)
    c.drawPath(hp, P(C('#0A0814')))
    crown_at(c, 0, cy, 78, col='#F2C14E', gem='#1565C0', tall=1.15)
    glow(c, 0, cy - 120, 30, '#90CAF9', 0.6 + 0.3 * math.sin(t * 4))   # neelam sparkle
    c.restore()

def crow(c, x, y, s=1.0, t=0.0, facing=1, fly=True):
    """Shani Dev's vahan: a big black crow with a soft blue rim light."""
    c.save(); c.translate(x, y); c.scale(s * facing, s)
    glow(c, 0, 0, 170, '#7F9CFF', 0.25)
    rim = P(C('#8FA4E0'), 3)
    tail = skia.Path(); tail.moveTo(-60, -5); tail.lineTo(-150, -30); tail.lineTo(-140, 0); tail.lineTo(-150, 28); tail.close()
    c.drawPath(tail, P(C('#12121A'))); c.drawPath(tail, rim)
    if fly:
        f = math.sin(t * 6 + 1.2)
        for k, col in ((0, '#1C1C26'), (1, '#12121A')):
            w = skia.Path(); w.moveTo(-30 + 20 * k, -10)
            tipy = -150 * f if k == 0 else -120 * f - 10
            w.quadTo(-30 + 20 * k, tipy * .6 - 20, -110 + 30 * k, tipy - 10); w.quadTo(-10 + 20 * k, tipy * .3, 40, -5); w.close()
            c.drawPath(w, P(C(col))); c.drawPath(w, rim)
    bd = skia.Path(); bd.addOval(skia.Rect(-75, -38, 70, 38)); c.drawPath(bd, P(C('#15151E'))); c.drawPath(bd, rim)
    if not fly:
        wg = skia.Path(); wg.moveTo(-50, -20); wg.quadTo(10, -40, 45, -5); wg.quadTo(0, 20, -60, 10); wg.close(); c.drawPath(wg, P(C('#0E0E16'))); c.drawPath(wg, rim)
        for lx in (-10, 15): c.drawLine(lx, 35, lx, 80, P(C('#3A3A44'), 6))
    c.drawCircle(72, -30, 34, P(C('#15151E'))); c.drawCircle(72, -30, 34, rim)
    bk = skia.Path(); bk.moveTo(98, -40); bk.lineTo(148, -24); bk.lineTo(98, -14); bk.close(); c.drawPath(bk, P(C('#4A4A58')))
    c.drawCircle(84, -38, 8, P(C('#FFFFFF'))); c.drawCircle(86, -38, 4, P(C('#000000')))
    c.restore()

# ---------- Ravan (from story 18/24) ----------
RSKIN = '#C8946A'; RSKIN2 = '#A8785A'; RLINE = '#1E120A'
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
def palace_bg(c, t, mood='night'):
    """Lanka palace chamber: indigo night through arches, maroon walls, warm temple-lamp light."""
    grad_bg(c, '#120A2E', '#3A1440', '#5A1E22', 1500)
    for x in (180, 540, 900):   # arched windows with stars
        p = skia.Path(); p.moveTo(x - 120, 760); p.lineTo(x - 120, 360); p.quadTo(x, 220, x + 120, 360); p.lineTo(x + 120, 760); p.close()
        c.save(); c.clipPath(p, skia.ClipOp.kIntersect, True)
        c.drawRect(skia.Rect(x - 130, 200, x + 130, 770), P(C('#0C0A30')))
        for i in range(6): c.drawCircle(x - 90 + (i * 47) % 180, 300 + (i * 83) % 420, 3, P(C('#FFFFFF', int(150 + 100 * math.sin(t * 2 + i)))))
        c.restore(); c.drawPath(p, P(C(GOLD, 160), 8))
    for x in (0, 360, 720, 1080):   # pillars
        c.drawRect(skia.Rect(x - 45, 200, x + 45, 1300), P(C('#4A1820')))
        c.drawRect(skia.Rect(x - 55, 200, x + 55, 240), P(C(GOLD, 200))); c.drawRect(skia.Rect(x - 55, 1260, x + 55, 1300), P(C(GOLD, 200)))
    for x in (180, 900):   # diyas
        fl = 0.85 + 0.15 * math.sin(t * 13 + x)
        glow(c, x, 1020, 230 * fl, '#FFB74D', 0.45)
        c.drawOval(skia.Rect(x - 40, 1030, x + 40, 1060), P(C('#C07020')))
        fp = skia.Path(); fp.moveTo(x - 12, 1032); fp.quadTo(x, 985 - 10 * fl, x + 12, 1032); fp.close(); c.drawPath(fp, P(C('#FFE082')))
    c.drawRect(skia.Rect(0, 1300, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1300), skia.Point(0, H)], [C('#5A2A1A'), C('#1E0C08')])))


# ================= story 28: Hanuman ji frees Shani Dev from Ravan's prison (folk katha) =================
def dungeon_bg(c, t, fire=1.0):
    """Ravan's kaalkothri in Lanka, lit warm: maroon-brown stone, two big torches, a barred window glowing with fire."""
    grad_bg(c, '#3A1A1E', '#6A2E22', '#4A2016', 1400)
    for row in range(14):   # stone blocks
        y = 120 + row * 90; off = 0 if row % 2 else 90
        c.drawLine(0, y, W, y, P(C('#22100C', 120), 4))
        for k in range(7):
            x = off + k * 180; c.drawLine(x, y, x, y + 90, P(C('#22100C', 110), 4))
    # barred window with Lanka's fire glow
    wx, wy = 540, 560
    glow(c, wx, wy, 380, '#FF8A1E', 0.35 * fire)
    win = skia.Rect(wx - 150, wy - 170, wx + 150, wy + 120)
    c.drawRect(win, skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, wy - 170), skia.Point(0, wy + 120)], [C('#FFB300'), C('#E64A19'), C('#8A1A08')])))
    for i in range(6):   # flames licking up inside the window
        fl = 0.7 + 0.3 * math.sin(t * 9 + i * 1.7)
        fp = skia.Path(); x = wx - 130 + i * 52
        fp.moveTo(x - 30, wy + 120); fp.quadTo(x - 10, wy + 20 - 90 * fl, x, wy - 60 * fl - 40); fp.quadTo(x + 14, wy + 20 - 70 * fl, x + 30, wy + 120); fp.close()
        c.drawPath(fp, P(C('#FFE082', 200)))
    for k in range(5): c.drawLine(wx - 120 + k * 60, wy - 170, wx - 120 + k * 60, wy + 120, P(C('#2A2A30'), 16))
    c.drawRect(win, P(C('#1A0C08'), 14))
    for tx in (110, 970):   # torches
        fl = 0.85 + 0.15 * math.sin(t * 13 + tx)
        glow(c, tx, 640, 300 * fl, '#FFB74D', 0.55)
        c.drawRect(skia.Rect(tx - 14, 680, tx + 14, 820), P(C('#5A3418')))
        c.drawRect(skia.Rect(tx - 26, 660, tx + 26, 690), P(C('#3A3A40')))
        fp = skia.Path(); fp.moveTo(tx - 30, 665); fp.quadTo(tx - 20 + 8 * math.sin(t * 11), 560 - 30 * fl, tx + 4 * math.sin(t * 7), 520 - 30 * fl)
        fp.quadTo(tx + 24, 580, tx + 30, 665); fp.close()
        c.drawPath(fp, P(C('#FF9800'))); c.drawCircle(tx, 630, 22, P(C('#FFE082')))
    c.drawRect(skia.Rect(0, 1300, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1300), skia.Point(0, H)], [C('#5A2A1A'), C('#1E0C08')])))

def chain(c, x0, y0, x1, y1, sag=40, t=0.0, a=1.0, n=None):
    """iron chain from (x0,y0) to (x1,y1), alternating links along a sagging curve."""
    L_ = math.hypot(x1 - x0, y1 - y0); n = n or max(3, int(L_ / 34))
    for i in range(n + 1):
        u = i / n
        x = lerp(x0, x1, u); y = lerp(y0, y1, u) + sag * math.sin(math.pi * u) + 4 * math.sin(t * 3 + u * 6)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        c.save(); c.translate(x, y); c.rotate(ang)
        if i % 2: c.drawOval(skia.Rect(-22, -6, 22, 6), P(C('#6A6A74', int(255 * a)), 7))
        else: c.drawOval(skia.Rect(-22, -13, 22, 13), P(C('#8A8A96', int(255 * a)), 7))
        c.restore()

def ring_anchor(c, x, y):
    c.drawRect(skia.Rect(x - 30, y - 18, x + 30, y + 18), P(C('#2A2A30')))
    c.drawCircle(x, y - 26, 22, P(C('#7A7A86'), 8))

def burst(c, x, y, k, a=1.0, seed=2, R=150):
    """spark burst; k = 0..1 progress."""
    if not (0 <= k <= 1): return
    glow(c, x, y, R * 1.6, '#FFF3B0', a * (1 - k))
    rr = random.Random(seed)
    for j in range(12):
        ang = rr.uniform(0, math.tau); d = rr.uniform(0.5, 1.0) * R * 1.6 * k
        sparkle(c, x + math.cos(ang) * d, y + math.sin(ang) * d - 40 * k, 14 + 6 * rr.random(), a * (1 - k))

def graha_row(c, t, y=400, a=1.0):
    """the bound navagrahas: small glowing orbs hanging from chains."""
    cols = ['#FF7043', '#ECEFF1', '#E53935', '#66BB6A', '#FFCA28', '#F5F5F5', '#5C6BC0', '#8D6E63', '#A1887F']
    for i, col in enumerate(cols):
        x = 120 + i * 105; sw = 14 * math.sin(t * 2 + i)
        c.drawLine(x, 300, x + sw, y + (i % 2) * 40, P(C('#6A6A74', int(220 * a)), 5))
        glow(c, x + sw, y + (i % 2) * 40 + 30, 70, col, 0.5 * a)
        c.drawCircle(x + sw, y + (i % 2) * 40 + 30, 30, P(C(col, int(255 * a))))
    c.drawLine(60, 300, 1020, 300, P(C('#4A4A52', int(255 * a)), 12))

# hook timing: a gada strike every second; impact 0.15 s into the video so something moves at once
def strike_phase(t):
    ph = (t + 0.6) % 1.0
    if ph < 0.6: return lerp(150, 40, ease(ph / 0.6)), None   # lift the gada back up
    if ph < 0.75: return lerp(40, 150, ((ph - 0.6) / 0.15) ** 2), None   # fast downswing
    return 150, (ph - 0.75) / 0.25   # impact: sparks

HX, HGY, HS = 280, 1350, 0.74
SX, SGY, SS = 820, 1330, 0.8
def shani_wrists(x, gy, s): return (x - 170 * s, gy - 230 * s), (x + 170 * s, gy - 230 * s)

def hook_scene(c, t):
    """HOOK (v4): the most dramatic moment already happening: Hanuman ji brings his gada down on Shani Dev's iron
    chains in Ravan's dungeon, sparks flying; Shani Dev kneels in chains, the window glows with Lanka's fire."""
    dungeon_bg(c, t)
    lw, rw = shani_wrists(SX, SGY, SS)
    ax, ay = 545, 1300
    ring_anchor(c, ax, ay); ring_anchor(c, 1040, 1080)
    chain(c, ax, ay - 26, lw[0], lw[1], 30, t); chain(c, rw[0], rw[1], 1040, 1054, 30, t)
    shani(c, SX, SGY, SS, t, pose='bound', eyes='down', aura=0.35)
    sw, imp = strike_phase(t)
    hanuman(c, HX, HGY, HS, t, arms='strike', swing=sw, look=(1, 0.3), aura=0.3)
    if imp is not None: burst(c, 590, 1250, imp, 1.0, seed=int(t) + 3, R=130)

def hook_title(c, t, a=1.0):
    """v4: ONE line, fully visible on frame 1; the voice says the same words first."""
    draw_img(c, T('h1', 'शनि देव कैद में?', 100, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=11), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -300)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((990, 360), (90, 380)))
    else:
        hook_title(c, t); qmarks(c, t, 0.2, pos=((990, 430), (90, 430)))

def s_kaid(c, t, Tt, L):
    """Ravan's court: proud ten-headed Ravan; the navagrahas hang bound in a row above; Shani Dev kneels in chains."""
    palace_bg(c, t)
    graha_row(c, t, 380)
    ravan(c, 360, 1370, 0.74, t, mood='proud', lift=0.0)
    lw, rw = shani_wrists(860, 1330, 0.72)
    ring_anchor(c, 700, 1300); ring_anchor(c, 1040, 1300)
    chain(c, 700, 1274, lw[0], lw[1], 25, t); chain(c, rw[0], rw[1], 1040, 1274, 25, t)
    shani(c, 860, 1330, 0.72, t, pose='bound', eyes='down', aura=0.2)
    label(c, 'l_k', 'बंदी शनि!', t, 130, fill=(255, 230, 140, 255), stroke=(120, 20, 0, 255), y=200)

def s_khoj(c, t, Tt, L):
    """Hanuman ji walks into the dungeon (from the left), looking for Sita Maa; Shani Dev kneels in chains at the back."""
    dungeon_bg(c, t, 0.6)
    lw, rw = shani_wrists(780, 1210, 0.62)
    ring_anchor(c, 600, 1190); ring_anchor(c, 960, 1190)
    chain(c, 600, 1164, lw[0], lw[1], 20, t); chain(c, rw[0], rw[1], 960, 1164, 20, t)
    shani(c, 780, 1210, 0.62, t, pose='bound', eyes='closed', aura=0.3 + 0.15 * math.sin(t * 3))
    k = ease(clamp(t / 2.2))
    hanuman(c, lerp(-80, 320, k), 1370, 0.78, t, arms='bless', walk=1 - k, look=(1, 0), aura=0.2)
    label(c, 'l_j', 'कालकोठरी!', t, 130, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def strike_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.3

def s_reveal(c, t, Tt, L):
    """ONE strike: the chains shatter in a burst of light and Shani Dev rises, free, glowing blue."""
    dungeon_bg(c, t)
    st = strike_time(L)
    ax, ay = 545, 1300
    ring_anchor(c, ax, ay); ring_anchor(c, 1040, 1080)
    if t < st:
        sw = lerp(40, 150, clamp((t - (st - 0.18)) / 0.18) ** 2) if t > st - 0.18 else lerp(150, 40, ease(clamp(t / 0.5)))
        lw, rw = shani_wrists(SX, SGY, SS)
        chain(c, ax, ay - 26, lw[0], lw[1], 30, t); chain(c, rw[0], rw[1], 1040, 1054, 30, t)
        shani(c, SX, SGY, SS, t, pose='bound', eyes='down', aura=0.35)
    else:
        q = t - st
        for j in range(8):   # broken links flying away
            rr = random.Random(j * 5 + 1); ang = rr.uniform(-2.6, -0.5)
            d = 600 * q; x = 640 + math.cos(ang) * d; y = 1200 + math.sin(ang) * d + 900 * q * q
            c.save(); c.translate(x, y); c.rotate(400 * q + j * 40)
            c.drawOval(skia.Rect(-22, -13, 22, 13), P(C('#8A8A96', int(255 * clamp(1 - q / 1.2))), 7)); c.restore()
        k = ease(clamp(q / 0.6))
        if k < 1: shani(c, SX, SGY, SS, t, pose='bound', eyes='open', aura=0.6)
        c.saveLayerAlpha(None, int(255 * k)); shani(c, SX - 30, 1360, 0.86, t, pose='stand', eyes='open', aura=1.0, mood='calm'); c.restore()
        sw = 150
    hanuman(c, HX, HGY, HS, t, arms='strike', swing=sw, look=(1, 0.3), aura=0.5)
    if t >= st:
        burst(c, 640, 1200, clamp((t - st) / 0.6), 1.0, seed=7, R=260)
        glow(c, 640, 1100, 700, '#FFFFFF', 0.8 * clamp(1 - (t - st) / 0.35))
    label(c, 'l_r', 'आज़ाद!', t, 150, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def vachan_bg(c, t):
    grad_bg(c, '#1A1050', '#5A2A60', '#C4622A', 1400)
    twinkle(c, t, 0.7, 700)
    light_rays(c, 540, 700, t, 0.35, col='#FFF3B0')
    hp = skia.Path(); hp.moveTo(0, 1250)
    for i in range(13): hp.lineTo(i * 90, 1200 - 50 * math.sin(i * 0.9) - 25 * (i % 2))
    hp.lineTo(W, 1320); hp.lineTo(0, 1320); hp.close(); c.drawPath(hp, P(C('#3A1A2A')))
    c.drawRect(skia.Rect(0, 1310, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1310), skia.Point(0, H)], [C('#5A2A1A'), C('#1E0C08')])))

def s_vachan(c, t, Tt, L):
    """Shani Dev, free and glowing, raises his hand in blessing (the promise); Hanuman ji stands in namaste; Shani's
    crow circles above; petals fall."""
    vachan_bg(c, t)
    crow(c, 540 + 330 * math.sin(t * 0.9), 400 + 30 * math.sin(t * 1.8), 0.65, t, facing=1 if math.cos(t * 0.9) > 0 else -1)
    hanuman(c, 290, 1370, 0.78, t, arms='namaste', look=(1, 0), aura=0.6)
    shani(c, 790, 1360, 0.9, t, pose='stand', eyes='open', aura=1.0, talk=sp(L, 0, t) and t > L[0][0] + 1.2)
    for i in range(14):
        rr = random.Random(i * 7 + 9); q = (t * rr.uniform(0.25, 0.4) + rr.uniform(0, 1)) % 1
        x = rr.uniform(40, 1040) + math.sin(t * 2 + i) * 25; y = lerp(300, 1350, q)
        c.drawOval(skia.Rect(x - 11, y - 6, x + 11, y + 6), P(C(['#FFB300', '#E53935', '#FFF59D'][i % 3], 230)))
    label(c, 'l_v', 'शनि का वचन!', t, 130, fill=(255, 236, 160, 255), stroke=(130, 30, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh over Hanuman ji and Shani Dev, calm, blessing."""
    vachan_bg(c, t)
    hanuman(c, 300, 1720, 0.82, t, arms='namaste', look=(1, 0), aura=0.7)
    shani(c, 790, 1700, 0.95, t, pose='stand', eyes='open', aura=0.9)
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

FN = dict(hook=s_hook, kaid=s_kaid, khoj=s_khoj, reveal=s_reveal, vachan=s_vachan, lesson=s_lesson, outro=s_outro)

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

