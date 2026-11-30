import os as _os, sys as _sys
_ENGINE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'engine')
_sys.path.insert(0, _ENGINE)
import skia, numpy as np, json, math, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
from mart import sparkle as _sp
from gnart import petals
from vart import *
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
        tail = {'outro': 0.5, 'lesson': 0.35, 'reveal': 0.6, 'call': 0.2, 'boon': 0.25, 'hook': 0.1}.get(sid, 0.12)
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





from sart import shiv, shiv_sil, kailash, cosmos, ocean, light_rays, STARS2
from gart import mouth, nose

GROUND = 1335

# ---------- backgrounds ----------
def night_bg(c, t, glow=0.0, top='#0E0A30', bot='#3A1A5E', horizon=1260):
    p = skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, horizon)], [C(top), C(bot)]))
    c.drawRect(skia.Rect(0, 0, W, horizon + 10), p)
    for i, (x, y, r) in enumerate(STARS2):
        tw = 0.5 + 0.5 * math.sin(t * 2.3 + i)
        c.drawCircle(x, y, r, P(C('#FFFFFF', int(170 * (0.4 + 0.6 * tw)))))
    if glow > 0:
        g = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(W / 2, 800), 900,
                       [C('#FFB347', int(200 * glow)), C('#FF7A1A', int(90 * glow)), C('#FF7A1A', 0)], [0.0, 0.45, 1.0]))
        c.drawRect(skia.Rect(0, 0, W, H), g)

def palace(c, t):
    night_bg(c, t, top='#120A2A', bot='#4A1838', horizon=1250)
    p = skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1250), skia.Point(0, H)], [C('#5A1E2C'), C('#24080E')]))
    c.drawRect(skia.Rect(0, 1250, W, H), p)
    for i in range(6): c.drawLine(0, 1300 + i * 70 + i * i * 8, W, 1300 + i * 70 + i * i * 8, P(C('#000000', 40), 3))
    for px in (60, 1020):
        c.drawRect(skia.Rect(px - 45, 0, px + 45, 1260), P(C('#7A2A36')))
        c.drawRect(skia.Rect(px - 45, 0, px - 30, 1260), P(C('#C8A24A', 160)))
        c.drawRect(skia.Rect(px - 65, 1230, px + 65, 1270), P(C('#C8A24A')))
    # oil lamps
    for lx in (200, 880):
        fl = 1 + 0.12 * math.sin(t * 13 + lx)
        c.drawCircle(lx, 1235, 60 * fl, P(C('#FFB300', 50)))
        c.drawOval(skia.Rect(lx - 26, 1238, lx + 26, 1258), P(C('#C8A24A')))
        f = skia.Path(); f.moveTo(lx - 9, 1240); f.quadTo(lx, 1205 - 6 * fl, lx + 9, 1240); f.close()
        c.drawPath(f, P(C('#FFD54F')))

def divine_bg(c, t, k=1.0):
    night_bg(c, t, glow=k, top='#1A0F45', bot='#6A2A5A', horizon=1920)
    light_rays(c, 540, 820, t, 0.7 * k, col='#FFE7A8')

# ---------- moon ----------
def crescent(c, x, y, r, phase=0.3, glow=1.0, t=0.0, ang=-50, col='#FFF8E1'):
    """phase 1 = full moon, ->0 = thin sliver. the bright side faces down-left (cut toward ang)."""
    if glow > 0:
        for k in range(4): c.drawCircle(x, y, r * (1.3 + k * 0.45), P(C('#FFF3C4', int(55 * glow / (k + 1)))))
    m = skia.Path(); m.addCircle(x, y, r)
    if phase < 0.999:
        d = r * (0.22 + 1.9 * phase); a = math.radians(ang)
        cut = skia.Path(); cut.addCircle(x + math.cos(a) * d, y + math.sin(a) * d, r * 1.02)
        m = skia.Op(m, cut, skia.PathOp.kDifference_PathOp)
    c.drawPath(m, P(C(col)))
    c.save(); c.clipPath(m, skia.ClipOp.kIntersect, True)
    c.drawCircle(x - r * .3, y + r * .25, r * .18, P(C('#E8DCC0', 120))); c.drawCircle(x + r * .2, y - r * .3, r * .12, P(C('#E8DCC0', 110)))
    c.restore()

def shiv_moon_pt(x, gy, s): return x - 62 * s, gy - 1112 * s

def shiv_with_moon(c, x, gy, s, t, aura=0.6, moon_r=None, phase=0.3, mg=1.0):
    shiv(c, x, gy, s, t, aura=aura, moon_a=0)
    mx, my = shiv_moon_pt(x, gy, s)
    crescent(c, mx, my, moon_r or 40 * s, phase, mg, t, ang=-40)

# ---------- characters ----------
def calm_face(c, cx, cy, r, skin, mood='calm', talk=False, t=0.0, look=0.0, tilak='#C62828'):
    c.drawCircle(cx, cy, r, P(C(skin)))
    c.drawCircle(cx - r * .95, cy + 5, r * .2, P(C(skin))); c.drawCircle(cx + r * .95, cy + 5, r * .2, P(C(skin)))
    ey = cy - r * .1
    for ex in (cx - r * .36, cx + r * .36):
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

def chandra(c, x, gy, s=1.0, t=0.0, fade=0.0, pray=False, kneel=False, mood='calm', look=0.0, halo=1.0, talk=False):
    """Chandra Dev: fair, white + silver clothes, crown, moon halo. fade 0..1 = losing his light."""
    skin = blend('#F4E6D6', '#B8B4C8', fade * .6)
    c.saveLayerAlpha(None, int(255 * (1 - 0.35 * fade)))
    c.save(); c.translate(x, gy); c.scale(s, s)
    if kneel: c.translate(0, 200)
    cy = -700
    hk = halo * (1 - 0.8 * fade)
    if hk > 0:
        c.drawCircle(0, cy, 175, P(C('#E3F2FD', int(70 * hk))))
        c.drawCircle(0, cy, 135, P(C('#FFFFFF', int(60 * hk))))
        c.drawCircle(0, cy, 140, P(C('#FFFFFF', int(150 * hk)), 6))
    # lower body
    if kneel:
        lg = skia.Path(); lg.addRRect(skia.RRect.MakeRectXY(skia.Rect(-120, -280, 170, -200), 40, 40)); c.drawPath(lg, P(C('#F5F5F5')))
        c.drawRect(skia.Rect(-120, -215, 170, -200), P(C('#C8A24A')))
    else:
        dh = skia.Path(); dh.moveTo(-85, -430); dh.lineTo(85, -430); dh.lineTo(110, -30); dh.lineTo(-110, -30); dh.close()
        c.drawPath(dh, P(C('#F5F5F5'))); c.drawRect(skia.Rect(-110, -50, 110, -30), P(C('#C8A24A')))
        for sx in (-1, 1): c.drawOval(skia.Rect(sx * 45 - 32, -34, sx * 45 + 32, 0), P(C(skin)))
    # torso
    tor = skia.Path(); tor.moveTo(-100, -620); tor.quadTo(0, -645, 100, -620); tor.lineTo(85, -420); tor.lineTo(-85, -420); tor.close()
    c.drawPath(tor, P(C(skin)))
    c.drawRect(skia.Rect(-90, -440, 90, -410), P(C('#C8A24A')))
    sash = skia.Path(); sash.moveTo(-100, -620); sash.lineTo(-55, -625); sash.lineTo(85, -440); sash.lineTo(40, -430); sash.close()
    c.drawPath(sash, P(C('#90CAF9')))
    for i in range(11):
        a = math.pi * (0.15 + 0.7 * i / 10); c.drawCircle(math.cos(a) * 62, -640 + math.sin(a) * 70, 8, P(C('#FFFFFF')))
    ap = P(C(skin), 30)
    if pray:
        c.drawLine(-95, -605, -70, -480, ap); c.drawLine(-70, -480, -8, -540, ap)
        c.drawLine(95, -605, 70, -480, ap); c.drawLine(70, -480, 8, -540, ap)
        hp = skia.Path(); hp.moveTo(-14, -520); hp.lineTo(0, -600); hp.lineTo(14, -520); hp.close(); c.drawPath(hp, P(C(skin)))
    else:
        c.drawLine(-95, -605, -120, -430, ap); c.drawCircle(-122, -418, 20, P(C(skin)))
        c.drawLine(95, -605, 120, -430, ap); c.drawCircle(122, -418, 20, P(C(skin)))
    for sx in (-1, 1): c.drawLine(sx * 108, -470, sx * 112, -450, P(C('#C8A24A'), 10))
    c.drawRect(skia.Rect(-24, -665, 24, -620), P(C(skin)))
    # hair + face + crown with crescent
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-82, cy - 40, 82, cy + 95), 40, 40), P(C('#1E1A2A')))
    calm_face(c, 0, cy, 76, skin, mood, talk, t, look, tilak='#FFFFFF')
    hp = skia.Path(); hp.moveTo(-78, cy - 5); hp.quadTo(-80, cy - 90, 0, cy - 84); hp.quadTo(80, cy - 90, 78, cy - 5); hp.quadTo(40, cy - 64, 0, cy - 58); hp.quadTo(-40, cy - 64, -78, cy - 5)
    c.drawPath(hp, P(C('#1E1A2A')))
    crown(c, cy - 20, 58, 90, col='#D7DDE8', gem='#90CAF9')
    m = skia.Path(); m.addCircle(0, cy - 175, 26); cut = skia.Path(); cut.addCircle(0, cy - 190, 24)
    c.drawPath(skia.Op(m, cut, skia.PathOp.kDifference_PathOp), P(C('#FFF8E1')))
    c.restore(); c.restore()

def daksha(c, x, gy, s=1.0, t=0.0, talk=False, point=1.0):
    """King Daksha: royal maroon/saffron, gold crown, beard, stern; points his right hand (to the right)."""
    skin = '#D9A27A'
    c.save(); c.translate(x, gy); c.scale(s, s)
    dh = skia.Path(); dh.moveTo(-90, -440); dh.lineTo(90, -440); dh.lineTo(120, -30); dh.lineTo(-120, -30); dh.close()
    c.drawPath(dh, P(C('#E8891E'))); c.drawRect(skia.Rect(-120, -52, 120, -30), P(C('#C8A24A')))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 48 - 34, -34, sx * 48 + 34, 0), P(C('#6D3B1F')))
    tor = skia.Path(); tor.moveTo(-108, -640); tor.quadTo(0, -665, 108, -640); tor.lineTo(92, -420); tor.lineTo(-92, -420); tor.close()
    c.drawPath(tor, P(C('#7B1E3A')))
    c.drawLine(-70, -640, 60, -430, P(C('#C8A24A'), 10))
    c.drawArc(skia.Rect(-60, -690, 60, -580), 20, 140, False, P(C('#E0B44A'), 9))
    ap = P(C('#7B1E3A'), 32)
    c.drawLine(-100, -620, -125, -440, ap); c.drawCircle(-127, -426, 21, P(C(skin)))
    ex, ey = lerp(125, 215, point), lerp(-440, -585, point)
    c.drawLine(100, -620, ex, ey, ap); c.drawCircle(ex + 12, ey, 21, P(C(skin)))
    c.drawLine(ex + 20, ey, ex + 50, ey - 4, P(C(skin), 10))
    c.drawRect(skia.Rect(-24, -690, 24, -640), P(C(skin)))
    cy = -730
    calm_face(c, 0, cy, 78, skin, 'stern', False, t, 1.0)
    beard = skia.Path(); beard.moveTo(-70, cy + 10); beard.quadTo(-60, cy + 120, 0, cy + 135); beard.quadTo(60, cy + 120, 70, cy + 10)
    beard.quadTo(40, cy + 50, 0, cy + 48); beard.quadTo(-40, cy + 50, -70, cy + 10); c.drawPath(beard, P(C('#3A2A20')))
    mo = (abs(math.sin(t * 12)) * .8 + .2) if talk else 0.1
    c.drawOval(skia.Rect(-14, cy + 34, 14, cy + 40 + 18 * mo), P(C('#5A1E10')))
    c.drawOval(skia.Rect(-70, cy - 80, 70, cy - 40), P(C('#3A2A20')))
    crown(c, cy - 10, 64, 120)
    c.restore()

def shivling(c, x, y, s=1.0, t=0.0, glow=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    if glow > 0:
        for k in range(4): c.drawCircle(0, -120, 160 + k * 70, P(C('#FFE082', int(60 * glow / (k + 1)))))
    c.drawRect(skia.Rect(-170, -30, 170, 30), P(C('#6D5A4A')))
    yo = skia.Path(); yo.addOval(skia.Rect(-150, -70, 150, 10)); c.drawPath(yo, P(C('#3E4A52')))
    sp = skia.Path(); sp.moveTo(130, -45); sp.lineTo(230, -30); sp.lineTo(225, -10); sp.lineTo(120, -15); sp.close(); c.drawPath(sp, P(C('#3E4A52')))
    li = skia.RRect.MakeRectXY(skia.Rect(-70, -260, 70, -40), 70, 70); c.drawRRect(li, P(C('#2E363C')))
    c.drawRRect(li, P(C('#7FA0B5', 120), 4))
    for i in range(3): c.drawLine(-50, -200 + i * 16, 50, -200 + i * 16, P(C('#F5F5F5'), 6))
    c.drawCircle(0, -150, 9, P(C('#C62828')))
    for i, (bx, by) in enumerate([(-30, -55), (0, -60), (30, -55)]):
        lf = skia.Path(); lf.addOval(skia.Rect(bx - 10, by - 22, bx + 10, by + 6)); c.drawPath(lf, P(C('#43A047')))
    for dx in (-130, 130):
        fl = 1 + 0.15 * math.sin(t * 13 + dx)
        c.drawCircle(dx, -55, 40 * fl, P(C('#FFB300', 60)))
        c.drawOval(skia.Rect(dx - 22, -45, dx + 22, -28), P(C('#C8A24A')))
        f = skia.Path(); f.moveTo(dx - 8, -44); f.quadTo(dx, -80 * fl, dx + 8, -44); f.close(); c.drawPath(f, P(C('#FFD54F')))
    c.restore()

def label(c, key, txt, t, size=120, fill=(255, 240, 200, 255), stroke=(120, 40, 0, 255), y=200, d=0.0):
    a = ease((t - d) / .2)
    draw_img(c, T(key, txt, size, fill=fill, stroke=stroke, sw=11), W / 2, y, a, 0.8 + 0.2 * a)

def qmarks(c, t, d=0.0):
    q = T('q', '?', 220, fill=(255, 214, 64, 255), stroke=(80, 40, 0, 255), sw=10)
    a = ease((t - d) / .25)
    draw_img(c, q, 940, 760 + math.sin(t * 5) * 12, a, 0.75 + 0.25 * a)
    draw_img(c, q, 140, 640 + math.sin(t * 5 + 1) * 12, a, 0.6 + 0.2 * a)

# ---------- scenes ----------
HX, HGY, HS = 540, 2330, 1.5

def hook_scene(c, t):
    """HOOK RULE: Shiv ji close-up with a big glowing crescent on his head, bright, moving from frame 1."""
    night_bg(c, t, glow=1.0, top='#1E1050', bot='#8A3A4A', horizon=1920)
    light_rays(c, 540, 900, t, 0.9, col='#FFE7A8')
    shiv(c, HX, HGY, HS, t, aura=0.7, moon_a=0)
    mx, my = shiv_moon_pt(HX, HGY, HS)
    crescent(c, mx - 10, my - 10, 118, 0.32, 0.9 + 0.1 * math.sin(t * 5), t, ang=-40)
    for i in range(8):
        ang = i * math.pi / 4 + t * 0.8
        sparkle(c, mx + math.cos(ang) * 170, my + math.sin(ang) * 150, 16, 0.5 + 0.5 * math.sin(t * 6 + i))

def hook_title(c, t, a=1.0):
    draw_img(c, T('h1', 'चाँद शिव जी के', 118, fill=(255, 255, 255, 255), stroke=(20, 10, 40, 255), sw=12), W / 2, 200, a)
    draw_img(c, T('h2', 'सिर पर क्यों?', 150, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 360, a)

def s_hook(c, t, Tt, L):
    hook_scene(c, t)
    if globals()['__name__'] != 'cover': hook_title(c, t)   # the thumbnail (make_cover.py) writes the question itself
    qmarks(c, t, 0.3)

def s_curse(c, t, Tt, L):
    palace(c, t)
    d0 = L[0][1] - L[0][0]; hit = L[0][0] + d0 * 0.35
    k = ease((t - hit) / (Tt - hit)) if t > hit else 0
    crescent(c, 840, 470, 95, 1.0 - 0.3 * k, 0.8, t, ang=-40)
    daksha(c, 290, 1330, 0.92, t, talk=sp(L, 0, t), point=ease((t - .1) / .3))
    chandra(c, 790, 1330, 0.86, t, fade=0.3 * k, mood='sad' if t > hit else 'calm', look=-1.0)
    if t > hit:
        hx, hy = 290 + 265 * 0.92, 1330 - 590 * 0.92; tx, ty = 790, 1330 - 560 * 0.86
        u = clamp((t - hit) / .35)
        ex, ey = lerp(hx, tx, u), lerp(hy, ty, u)
        for w_, a_ in ((40, 50), (18, 140), (6, 255)):
            pth = skia.Path(); pth.moveTo(hx, hy)
            for j in range(1, 9):
                q = j / 8; pth.lineTo(lerp(hx, ex, q), lerp(hy, ey, q) + (math.sin(t * 40 + j * 2) * 14 if j < 8 else 0))
            c.drawPath(pth, P(C('#FF3B30', a_), w_))
        c.drawCircle(ex, ey, 40 + 10 * math.sin(t * 20), P(C('#FF6E40', 120)))
    label(c, 'sh', 'श्राप!', t, 140, fill=(255, 225, 210, 255), stroke=(150, 10, 10, 255))

def s_rohini(c, t, Tt, L):
    night_bg(c, t, top='#0B0A2E', bot='#30205A', horizon=1920)
    cx, cy, rx, ry = 540, 820, 450, 470
    pick = 19
    dim = ease((t - 0.9) / .5)
    for i in range(27):
        ang = math.radians(165 + 210 * i / 26)
        x, y = cx + math.cos(ang) * rx, cy + math.sin(ang) * ry
        a = ease((t - i * 0.025) / .15)
        if i == pick:
            r = 26 + 10 * dim + 3 * math.sin(t * 6)
            c.drawCircle(x, y, r * 2.6, P(C('#FF80AB', int(90 * a))))
            sparkle(c, x, y, r, a, col='#FFD1E0')
            rx_, ry_ = x, y
        else:
            sparkle(c, x, y, 22, a * (1 - 0.7 * dim), col='#FFF3B0')
    chandra(c, 520, 1340, 0.9, t, look=1.0, mood='calm')
    if dim > 0:
        draw_img(c, T('rh', 'रोहिणी', 64, fill=(255, 210, 225, 255), stroke=(110, 10, 50, 255), sw=7), rx_ - 10, ry_ + 80, dim)
    label(c, 'sr', 'सिर्फ़ रोहिणी', t, 115, fill=(255, 220, 235, 255), stroke=(130, 20, 70, 255), y=180)

def s_brahma(c, t, Tt, L):
    kailash(c, t, dawn=0.15)
    g = 0.6 + 0.4 * math.sin(t * 3)
    light_rays(c, 560, 470, t, 0.6, col='#FFE7A8')
    c.drawCircle(560, 470, 150, P(C('#FFE082', int(90 * g))))
    shiv_sil(c, 560, 560, 0.2, t, a=1.0, glow='#FFD54F')
    chandra(c, 270, 1440, 0.78, t, fade=0.6, mood='sad', look=1.0, halo=0.6)
    crescent(c, 880, 900, 70, 0.4, 0.5, t, ang=-40)
    label(c, 'bm', 'बस महादेव!', t, 120, fill=(255, 236, 180, 255), stroke=(110, 40, 0, 255), y=190)

def s_call(c, t, Tt, L):
    night_bg(c, t, top='#090822', bot='#1E1840', horizon=1100)
    ocean(c, 1080, t, dark=0.55)
    c.drawRect(skia.Rect(0, 1290, W, H), P(C('#4A3A30')))
    d0 = L[0][1] - L[0][0]; call = L[0][0] + d0 * 0.55
    g = ease((t - call) / .6) if t > call else 0
    crescent(c, 840, 360, 90, 0.06 + 0.01 * math.sin(t * 9), 0.25, t, ang=-40)
    shivling(c, 770, 1320, 0.95, t, glow=0.25 + 0.75 * g)
    chandra(c, 320, 1330, 0.82, t, fade=0.85, pray=True, kneel=True, mood='sad', look=1.0, halo=0.3)
    if g > 0:
        for i in range(3):
            u = ((t - call) * 0.6 + i / 3) % 1
            draw_img(c, T('om', 'ॐ', 90, fill=(255, 224, 130, 255), stroke=(120, 50, 0, 255), sw=6), lerp(380, 700, u), lerp(900, 700, u) - 60 * math.sin(u * math.pi), g * math.sin(u * math.pi))
    label(c, 'on', 'ॐ नमः शिवाय', t, 115, fill=(255, 230, 160, 255), stroke=(110, 40, 0, 255), y=190)

def s_reveal(c, t, Tt, L):
    d0 = L[0][1] - L[0][0]
    app = ease(t / .45)
    fly0 = L[0][0] + d0 * 0.25; land = L[0][0] + d0 * 0.7
    divine_bg(c, t, 0.4 + 0.6 * app)
    sx, sgy, ss = 620, 1380, 0.84
    c.saveLayerAlpha(None, int(255 * app))
    shiv(c, sx, sgy, ss, t, aura=1.0, moon_a=0)
    c.restore()
    mx, my = shiv_moon_pt(sx, sgy, ss)
    landed = t >= land
    if t < fly0:
        x, y, r, ph = 170, 330, 80, 0.07
    elif not landed:
        u = ease((t - fly0) / (land - fly0))
        x, y = lerp(170, mx, u), lerp(330, my, u) - 120 * math.sin(u * math.pi); r = lerp(80, 40, u); ph = lerp(0.07, 0.3, u)
        for j in range(1, 6):
            uu = max(0, u - j * .06); sparkle(c, lerp(170, mx, uu), lerp(330, my, uu) - 120 * math.sin(uu * math.pi), 14, 1 - j / 6)
    else:
        x, y, r, ph = mx, my, 40, 0.3
    crescent(c, x, y, r, ph, 1.0 if landed else 0.6, t, ang=-40)
    kk = ease((t - land) / .6) if landed else 0
    chandra(c, 190, 1360, 0.55, t, fade=0.85 * (1 - kk), pray=True, kneel=True, mood='calm' if landed else 'sad', look=1.0, halo=0.3 + 0.7 * kk)
    if landed:
        petals(c, t, kk)
        if t < land + .3: c.drawRect(skia.Rect(0, 0, W, H), P(C('#FFFFFF', int(180 * (1 - (t - land) / .3)))))
        label(c, 'cs', 'चंद्रशेखर!', t, 140, fill=(255, 244, 200, 255), stroke=(30, 50, 140, 255), y=190, d=land)
    else:
        label(c, 'md', 'महादेव!', t, 140, fill=(255, 236, 180, 255), stroke=(110, 40, 0, 255), y=190)

def s_boon(c, t, Tt, L):
    divine_bg(c, t, 0.8)
    x, gy, s = 540, 2230, 1.55
    shiv(c, x, gy, s, t, aura=0.6, moon_a=0)
    mx, my = shiv_moon_pt(x, gy, s)
    crescent(c, mx, my, 62, 0.3, 0.9, t, ang=-40)
    phases = [1.0, 0.72, 0.46, 0.22, 0.05, 0.22, 0.46, 0.72, 1.0]
    hcx, hcy = 540, gy - 900 * s
    cur = int(t * 3.2) % 9
    for i, ph in enumerate(phases):
        ang = math.radians(195 + 150 * i / 8)
        px, py = hcx + math.cos(ang) * 455, hcy + 60 + math.sin(ang) * 470
        a = ease((t - i * 0.05) / .2)
        if a <= 0: continue
        big = 1.25 if i == cur else 1.0
        c.saveLayerAlpha(None, int(255 * a))
        if ph >= 0.999:
            crescent(c, px, py, 40 * big, 1.0, 0.6 if i == cur else 0.25, t)
        else:
            c.drawCircle(px, py, 40 * big, P(C('#3A3560')))
            crescent(c, px, py, 40 * big, ph, 0.6 if i == cur else 0.25, t, ang=0)
        c.restore()
    label(c, 'gb', 'घटे… फिर बढ़े!', t, 112, fill=(255, 244, 210, 255), stroke=(40, 40, 120, 255), y=150)

def s_lesson(c, t, Tt, L):
    """one-line seekh over a calm deity frame (no long text card)."""
    divine_bg(c, t, 0.9)
    shiv_with_moon(c, 540, 1330, 0.62, t, aura=0.7, moon_r=34, mg=0.9)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#7B1E3A'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(150, 40, 20, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
    if len(L) > 1:
        a = ease((t - L[1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[1][2], 62, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 380, a)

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
    hook_scene(c, t)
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

FN = dict(hook=s_hook, curse=s_curse, rohini=s_rohini, brahma=s_brahma, call=s_call, reveal=s_reveal, boon=s_boon, lesson=s_lesson, outro=s_outro)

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
