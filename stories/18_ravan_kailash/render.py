import os as _os, sys as _sys
_ENGINE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'engine')
_sys.path.insert(0, _ENGINE)
import skia, numpy as np, json, math, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
from mart import sparkle as _sp
from gnart import petals
from vart import *
from gart import mouth, nose
from sart import light_rays, shiv, parvati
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
        tail = {'lesson': 0.4, 'reveal': 0.25, 'naam': 0.45, 'hook': 0.1}.get(sid, 0.12)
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


# ================= story 18: Ravan lifts Kailash (Valmiki Ramayan, Uttar Kand) =================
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

def falling(c, t, x0, x1, y0, n=10, col='#8A8AA8', a=1.0, seed=3):
    for i in range(n):
        rr = random.Random(seed * 100 + i)
        x = rr.uniform(x0, x1); sp_ = rr.uniform(200, 420); ph = rr.uniform(0, 2)
        y = y0 + ((t + ph) * sp_) % 500
        c.drawCircle(x, y, rr.uniform(5, 12), P(C(col, int(220 * a * (1 - ((t + ph) * sp_ % 500) / 500)))))

def snow(c, t, a=0.8):
    for i in range(40):
        rr = random.Random(i * 11 + 2)
        x = (rr.uniform(0, W) + math.sin(t * 1.3 + i) * 30) % W; y = (rr.uniform(0, H) + t * rr.uniform(40, 90)) % H
        c.drawCircle(x, y, rr.uniform(2, 5), P(C('#FFFFFF', int(170 * a))))

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK RULE: ten-headed Ravan fills the screen, straining to hold the whole of Kailash over his heads, a tear on his face."""
    himalaya_bg(c, t, 'night')
    light_rays(c, 540, 240, t, 0.45, col='#FFE7A8')
    sh = math.sin(t * 9) * 5
    kmount(c, 540 + sh, 905, 1040, 690, t, glw=0.9)
    falling(c, t, 120, 960, 940, 12)
    ravan(c, 540, 2040, 1.05, t, mood='strain', lift=1.0, tear=1.0)
    snow(c, t, 0.5)

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'कैलाश उठाया,', 124, fill=(255, 255, 255, 255), stroke=(20, 10, 50, 255), sw=12), W / 2, 215, a)
    draw_img(c, T('h2', 'फिर क्यों रोया?', 146, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 385, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -180)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((975, 520), (105, 440)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((975, 700), (105, 620)))

def summit_pair(c, cx, top, t, s=0.22, shiv_aura=0.5, scared=False):
    """Shiv ji and Parvati ji standing on the flat summit of Kailash (feet at top)."""
    parvati(c, cx - 150 * s / .22 * .55, top, s * .9, t, mood='sad' if scared else 'neutral')
    shiv(c, cx + 100 * s / .22 * .4, top, s, t, aura=shiv_aura)

def s_uthaya(c, t, Tt, L):
    himalaya_bg(c, t, 'night')
    k = ease(clamp(t / 1.4))
    gy = lerp(1420, 1340, k); by = gy - 530
    tilt = math.sin(t * 3) * 1.2 * k
    c.save(); c.rotate(tilt, 540, by)
    kmount(c, 540, by, 760, 300, t, glw=0.5)
    summit_pair(c, 560, by - 300, t, 0.22, 0.4)
    c.restore()
    falling(c, t, 200, 880, by + 30, 10)
    ravan(c, 540, gy, 0.5, t, mood='proud', lift=k)
    label(c, 'l_u', 'घमंड!', t, 150, fill=(255, 220, 190, 255), stroke=(150, 20, 20, 255), y=190)

def s_dola(c, t, Tt, L):
    himalaya_bg(c, t, 'night')
    glow(c, 660, 650, 520, '#FFE7A8', 0.45)
    ang = math.sin(t * 8) * 2.2
    c.save(); c.rotate(ang, 540, 1300)
    sn = skia.Path(); sn.moveTo(-100, 1420); sn.quadTo(540, 1200, 1180, 1420); sn.lineTo(1180, 1950); sn.lineTo(-100, 1950); sn.close()
    c.drawPath(sn, P(C('#EEF3FF'))); c.drawPath(sn, P(C('#B8C4E8'), 6))
    parvati(c, 360, 1315, 0.72, t, mood='sad', reach=(560, 800))
    shiv(c, 670, 1310, 0.78, t, aura=0.7, smile=True)
    c.restore()
    falling(c, t, 60, 1020, 380, 14, col='#C8D0F0')
    snow(c, t, 0.7)
    label(c, 'l_d', 'डोला कैलाश!', t, 130, fill=(230, 236, 255, 255), stroke=(30, 30, 110, 255), y=190)

def press_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.38

def s_reveal(c, t, Tt, L):
    pr = press_time(L)
    if t < pr:   # close-up: Mahadev, calm, smiling
        himalaya_bg(c, t, 'divine')
        light_rays(c, 540, 640, t, 0.7, col='#FFF3B0')
        shiv(c, 540, 1985, 1.5, t, aura=1.0)
        label(c, 'l_m', 'महादेव', t, 130, fill=(255, 245, 220, 255), stroke=(30, 50, 140, 255), y=190)
        return
    u = t - pr; k = ease(clamp(u / 0.25))
    himalaya_bg(c, t, 'night')
    by = lerp(800, 860, k); gy = 1340
    kmount(c, 540, by, 760, 300, t, glw=1.0)
    summit_pair(c, 560, by - 300, t, 0.22, 1.0)
    fx_, fy = 560 + 100 * .4 + 45 * .22, by - 300
    glow(c, fx_, fy, 120, '#FFF3B0', 0.9)
    for j in range(3):   # shockwave rings from the toe
        q = clamp((u - j * 0.18) / 0.7)
        if 0 < q < 1: c.drawCircle(fx_, fy, 30 + 520 * q, P(C('#FFE7A8', int(200 * (1 - q))), 8))
    falling(c, t, 160, 920, by + 30, 16, a=1.0)
    ravan(c, 540, gy, 0.5, t, mood='pain', lift=1 - k)
    label(c, 'l_a', 'बस एक अँगूठा!', u, 118, fill=(255, 240, 200, 255), stroke=(140, 40, 0, 255), y=190)
    if u < 0.25: c.drawRect(skia.Rect(0, 0, W, H), P(C('#FFFFFF', int(170 * (1 - u / 0.25)))))

def name_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.74

def s_naam(c, t, Tt, L):
    nt = name_time(L)
    himalaya_bg(c, t, 'night' if t < nt else 'divine')
    a = clamp(t / 1.0)
    light_rays(c, 600, 440, t, 0.3 + 0.5 * a, col='#FFE7A8')
    kmount(c, 540, 860, 760, 300, t, glw=1.0)
    summit_pair(c, 560, 560, t, 0.22, 0.6 + 0.4 * a)
    ravan(c, 540, 1340, 0.5, t, mood='pray', lift=0.0, tear=1.0)
    om = T('om', 'ॐ', 90, fill=(255, 224, 140, 255), stroke=(90, 40, 0, 255), sw=6)
    for i in range(5):   # stuti rising from Ravan to Shiv
        q = ((t * 0.45 + i * 0.2) % 1.0)
        draw_img(c, om, 540 + math.sin(i * 2.1 + t * 2) * 260, lerp(1050, 560, q), math.sin(math.pi * q) * 0.9, 0.6 + 0.3 * q)
    if t < nt:
        label(c, 'l_st', 'शिव स्तुति', t, 130, fill=(255, 236, 200, 255), stroke=(120, 40, 0, 255), y=190)
    else:
        u = t - nt; k = ease(clamp(u / 0.3))
        label(c, 'l_rv', 'रावण!', u, 180, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200, a=k)
        if u < 0.25: c.drawRect(skia.Rect(0, 0, W, H), P(C('#FFFFFF', int(150 * (1 - u / 0.25)))))

def s_lesson(c, t, Tt, L):
    """one-line seekh over a calm Mahadev on Kailash (no long text card)."""
    himalaya_bg(c, t, 'divine')
    light_rays(c, 540, 1000, t, 0.5, col='#FFFFFF')
    shiv(c, 540, 1800, 0.86, t, aura=0.8)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#1E5BD8'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(30, 80, 190, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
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

FN = dict(hook=s_hook, uthaya=s_uthaya, dola=s_dola, reveal=s_reveal, naam=s_naam, lesson=s_lesson, outro=s_outro)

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
