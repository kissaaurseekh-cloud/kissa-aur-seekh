import os as _os, sys as _sys
_ENGINE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'engine')
_sys.path.insert(0, _ENGINE)
import skia, numpy as np, json, math, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
from mart import sparkle as _sp
from gnart import petals
from vart import *
from gart import mouth, nose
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
        tail = {'lesson': 0.4, 'reveal': 0.3, 'daan': 0.45, 'hook': 0.1}.get(sid, 0.12)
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





# ================= story 14: Barbarik / Khatu Shyam (Skanda Puran) =================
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

def kuru_bg(c, t, mood='dusk'):
    """Kurukshetra: saffron-maroon dusk sky, sun low, wide plain."""
    if mood == 'dusk':
        grad_bg(c, '#3A1240', '#B4432E', '#FFB35A', 1250)
        glow(c, 540, 1150, 520, '#FFD27A', 0.55); c.drawCircle(540, 1170, 120, P(C('#FFC857')))
    elif mood == 'night':
        grad_bg(c, '#0E0A2E', '#2E1650', '#6A2A4A', 1250); twinkle(c, t, 0.9, 900)
        c.drawCircle(860, 300, 55, P(C('#FFF3D6', 230)))
    else:   # divine
        grad_bg(c, '#2A1458', '#C2547A', '#FFD08A', 1250)
        glow(c, 540, 700, 900, '#FFF3B0', 0.45)
    hp = skia.Path(); hp.moveTo(0, 1180)
    for i in range(13): hp.lineTo(i * 90, 1180 - 40 * math.sin(i * 0.9) - 20 * (i % 2))
    hp.lineTo(W, 1260); hp.lineTo(0, 1260); hp.close(); c.drawPath(hp, P(C('#4A1E2A' if mood != 'night' else '#1E1030', 200)))
    c.drawRect(skia.Rect(0, 1240, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1240), skia.Point(0, H)], [C('#7A3A22'), C('#2A120A')])))

def army(c, x0, x1, y, n_rows=3, col='#2A1410', flag='#FFB300', a=1.0, t=0.0, s=1.0):
    """distant army: rows of soldier silhouettes with spears and a few flags."""
    if a <= 0.01: return
    c.saveLayerAlpha(None, int(255 * clamp(a)))
    for r in range(n_rows):
        yy = y + r * 34 * s; step = 30 * s
        k = 0; x = x0 + (r % 2) * step / 2
        while x < x1:
            bob = math.sin(t * 3 + k * 1.7 + r) * 2
            c.drawCircle(x, yy - 44 * s + bob, 9 * s, P(C(col)))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 10 * s, yy - 36 * s + bob, x + 10 * s, yy), 5, 5), P(C(col)))
            c.drawLine(x + 12 * s, yy - 70 * s + bob, x + 12 * s, yy, P(C(col), 3 * s))
            if k % 7 == 3 and r == 0:
                c.drawLine(x, yy - 110 * s, x, yy - 40 * s, P(C('#3A2010'), 4 * s))
                fp = skia.Path(); fp.moveTo(x, yy - 110 * s); fp.lineTo(x + 42 * s, yy - 98 * s + 5 * math.sin(t * 6 + k)); fp.lineTo(x, yy - 84 * s); fp.close()
                c.drawPath(fp, P(C(flag)))
            x += step; k += 1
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

def flute(c, x0, y0, x1, y1):
    c.drawLine(x0, y0, x1, y1, P(C('#8D5A1C'), 14))
    for k in range(5):
        u = 0.3 + k * 0.1; c.drawCircle(lerp(x0, x1, u), lerp(y0, y1, u), 3, P(C('#3E2208')))
    c.drawLine(lerp(x0, x1, .08), lerp(y0, y1, .08), lerp(x0, x1, .14), lerp(y0, y1, .14), P(C('#D50000'), 16))

def calm_face(c, cx, cy, r, skin, mood='calm', talk=False, t=0.0, look=0.0, tilak='#C62828', closed=False, line='#2B1A0E'):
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
        if mood == 'stern': c.drawLine(o, by - 8, i_, by + 6, bp)
        else:
            bp2 = skia.Path(); bp2.moveTo(o, by + 2); bp2.quadTo((o + i_) / 2, by - 8, i_, by); c.drawPath(bp2, bp)
    c.drawPath(nose(cx, cy, r), P(C('#000000', 45), 4))
    mouth(c, cx, cy + r * .42, r, {'calm': 'happy', 'stern': 'neutral'}[mood], talk, t)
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
        lg = skia.Path(); lg.addRRect(skia.RRect.MakeRectXY(skia.Rect(-130, -280, 160, -190), 40, 40)); c.drawPath(lg, P(C(dhoti)))
        c.drawRect(skia.Rect(-130, -210, 160, -192), P(C(border)))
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

def arm(c, skin, x0, y0, x1, y1, w=30):
    c.drawLine(x0, y0, x1, y1, P(C(skin), w)); c.drawCircle(x1, y1, w * .72, P(C(skin)))
    c.drawLine(lerp(x0, x1, .72) - 2, lerp(y0, y1, .72) - 8, lerp(x0, x1, .72) + 2, lerp(y0, y1, .72) + 8, P(C(GOLD), 12))

KSKIN = '#3E6FCB'
def krishna(c, x, gy, s=1.0, t=0.0, arms='flute', aura=0.0, talk=False, look=0.0, mood='calm', facing=1):
    """Shri Krishna: blue skin, peetambar, mor-pankh crown, vaijayanti mala, flute. arms: flute / ask / bless."""
    c.save(); c.translate(x, gy); c.scale(s * facing, s)
    cy = -760
    if aura > 0:
        glow(c, 0, cy, 330, '#FFE7A8', 0.7 * aura)
        c.drawCircle(0, cy, 190, P(C('#FFD54F', int(170 * aura)), 8))
    body(c, KSKIN, '#FFC107', '#FF8F00', border='#E65100')
    for i in range(13):   # vaijayanti mala (long flower garland)
        a = math.pi * (0.08 + 0.84 * i / 12)
        c.drawCircle(math.cos(a) * 78, -650 + math.sin(a) * 210, 10, P(C(['#E53935', '#FFFFFF', '#FFB300'][i % 3])))
    if arms == 'flute':
        arm(c, KSKIN, -96, -600, -40, -700); arm(c, KSKIN, 96, -600, 150, -690)
        flute(c, -10, cy + 46, 260, cy + 120)
    elif arms == 'ask':   # right hand stretched out, palm up (asking for daan)
        arm(c, KSKIN, -96, -600, -120, -430)
        arm(c, KSKIN, 96, -600, 260, -540)
        c.drawOval(skia.Rect(250, -560, 320, -530), P(C(KSKIN)))
    else:   # bless: right palm raised (abhay mudra), left holds the flute
        arm(c, KSKIN, -96, -600, -130, -440); flute(c, -150, -470, -110, -230)
        arm(c, KSKIN, 96, -600, 170, -760)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(145, -850, 195, -770), 20, 20), P(C(KSKIN)))
        c.drawCircle(170, -800, 7, P(C('#D50000')))
    for sx in (-1, 1):   # dark curly hair on the shoulders
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(min(sx * 62, sx * 100), cy - 40, max(sx * 62, sx * 100), cy + 120), 20, 20), P(C('#120A20')))
    calm_face(c, 0, cy, 78, KSKIN, mood, talk, t, look, tilak='#FFC107', line='#0E0A28')
    hp = skia.Path(); hp.moveTo(-80, cy - 5); hp.quadTo(-82, cy - 92, 0, cy - 86); hp.quadTo(82, cy - 92, 80, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 60); hp.quadTo(-40, cy - 66, -80, cy - 5)
    c.drawPath(hp, P(C('#120A20')))
    for sx in (-1, 1):   # makar kundal
        c.drawCircle(sx * 80, cy + 26, 15, P(C('#FFC107'))); c.drawCircle(sx * 80, cy + 26, 6, P(C('#E53935')))
    crown(c, cy - 22, 62, 100)
    feather(c, 28, cy - 140, 0.95, 18 + 3 * math.sin(t * 2))
    c.restore()

BSKIN = '#C98A5E'
def quiver(c, x, y, s=1.0, t=0.0, n=3, glw=1.0):
    c.save(); c.translate(x, y); c.rotate(-20); c.scale(s, s)
    for k in range(n):
        ax = -22 + k * 22
        glow(c, ax, -150, 46, '#FFE082', 0.6 * glw * (0.7 + 0.3 * math.sin(t * 6 + k)))
        c.drawLine(ax, -40, ax, -150, P(C('#F5E6C8'), 6))
        hd = skia.Path(); hd.moveTo(ax, -185); hd.lineTo(ax - 13, -148); hd.lineTo(ax + 13, -148); hd.close(); c.drawPath(hd, P(C('#FFD54F')))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-45, -50, 45, 150), 20, 20), P(C('#7A2E10')))
    c.drawRect(skia.Rect(-45, -50, 45, -30), P(C(GOLD))); c.drawRect(skia.Rect(-45, 110, 45, 128), P(C(GOLD)))
    c.restore()

def glow_arrow(c, x, y, ang, s=1.0, a=1.0, trail=True):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    if trail:
        c.drawRect(skia.Rect(-260, -9, 0, 9), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(-260, 0), skia.Point(0, 0)], [C('#FFE082', 0), C('#FFE082', int(200 * a))])))
    glow(c, 40, 0, 90, '#FFF3B0', 0.8 * a)
    c.drawLine(-120, 0, 40, 0, P(C('#F5E6C8', int(255 * a)), 7))
    hd = skia.Path(); hd.moveTo(78, 0); hd.lineTo(36, -18); hd.lineTo(36, 18); hd.close(); c.drawPath(hd, P(C('#FFD54F', int(255 * a))))
    c.restore()

def barbarik(c, x, gy, s=1.0, t=0.0, arms='bow', aura=0.0, talk=False, look=0.0, mood='calm', kneel=False, glw=1.0, draw=0.0):
    """Barbarik (Bheem's grandson): young warrior prince, maroon dhoti, gold armour, crown, bow + quiver of 3 shining arrows.
    arms: bow (bow upright in left hand) / aim (drawing the bow to the right) / namaste / vow (right hand raised)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    if kneel: c.translate(0, 200)
    cy = -760
    if aura > 0: glow(c, 0, cy, 340, '#FFE7A8', 0.7 * aura)
    quiver(c, 110, -640, 1.0, t, 3, glw)
    body(c, BSKIN, '#9E1B32', '#E65100', kneel=kneel)
    ar = skia.Path(); ar.moveTo(-92, -610); ar.quadTo(0, -630, 92, -610); ar.lineTo(80, -470); ar.quadTo(0, -455, -80, -470); ar.close()
    c.drawPath(ar, P(C('#C9A23A'))); c.drawPath(ar, P(C('#7A5A10'), 4))
    c.drawCircle(0, -545, 26, P(C('#E53935'))); c.drawCircle(0, -545, 26, P(C('#FFD54F'), 5))
    if arms == 'bow':
        bp = skia.Path(); bp.moveTo(-170, -960); bp.quadTo(-290, -560, -170, -160)
        c.drawPath(bp, P(C('#5A3A8A'), 16)); c.drawLine(-170, -960, -170, -160, P(C('#F5E6C8'), 3))
        arm(c, BSKIN, -96, -600, -165, -520); arm(c, BSKIN, 96, -600, 135, -440)
    elif arms == 'aim':   # bow held out to the right, string pulled back
        bx = 330; pull = 70 * draw
        bp = skia.Path(); bp.moveTo(bx, -1020); bp.quadTo(bx + 120, -700, bx, -380)
        c.drawPath(bp, P(C('#5A3A8A'), 16))
        sp_ = skia.Path(); sp_.moveTo(bx, -1020); sp_.lineTo(bx - 60 - pull, -700); sp_.lineTo(bx, -380); c.drawPath(sp_, P(C('#F5E6C8'), 3))
        arm(c, BSKIN, 96, -610, bx + 20, -700)
        arm(c, BSKIN, -96, -610, bx - 70 - pull, -700)
        if draw > 0: glow_arrow(c, bx + 30, -700, 0, 0.9, 1.0, trail=False)
    elif arms == 'namaste':
        arm(c, BSKIN, -96, -600, -14, -540); arm(c, BSKIN, 96, -600, 14, -540)
        hp_ = skia.Path(); hp_.moveTo(-18, -520); hp_.lineTo(0, -620); hp_.lineTo(18, -520); hp_.close(); c.drawPath(hp_, P(C(BSKIN)))
    else:   # vow: right hand raised with one shining arrow
        arm(c, BSKIN, -96, -600, -150, -440)
        arm(c, BSKIN, 96, -600, 200, -900)
        glow_arrow(c, 205, -900, -90, 0.9, 1.0, trail=False)
    for sx in (-1, 1):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(min(sx * 62, sx * 98), cy - 40, max(sx * 62, sx * 98), cy + 100), 18, 18), P(C('#1A1020')))
    calm_face(c, 0, cy, 76, BSKIN, mood, talk, t, look, tilak='#D50000')
    hp = skia.Path(); hp.moveTo(-78, cy - 5); hp.quadTo(-80, cy - 90, 0, cy - 84); hp.quadTo(80, cy - 90, 78, cy - 5); hp.quadTo(40, cy - 64, 0, cy - 58); hp.quadTo(-40, cy - 64, -78, cy - 5)
    c.drawPath(hp, P(C('#1A1020')))
    for sx in (-1, 1): c.drawCircle(sx * 78, cy + 22, 13, P(C('#FFC107')))
    crown(c, cy - 20, 64, 115, col='#E8B84A', gem='#1E88E5')
    c.restore()

def shyam_shrine(c, x, y, s=1.0, t=0.0, a=1.0):
    """Khatu Shyam as he is worshipped: the shining, crowned face (shringar) with a marigold garland, in a golden halo
    on the hill top (Barbarik watched the whole war from there). Non-graphic, murti style."""
    if a <= 0: return
    c.saveLayerAlpha(None, int(255 * clamp(a)))
    c.save(); c.translate(x, y); c.scale(s, s)
    glow(c, 0, -30, 420, '#FFF3B0', 0.8)
    for k in range(16):
        ang = k / 16 * math.tau + t * 0.3
        c.drawLine(math.cos(ang) * 200, math.sin(ang) * 200 - 30, math.cos(ang) * 290, math.sin(ang) * 290 - 30, P(C('#FFE082', 150), 10))
    c.drawCircle(0, -30, 205, P(C('#FFB300', 120))); c.drawCircle(0, -30, 205, P(C('#FFD54F'), 10))
    calm_face(c, 0, 0, 110, '#3A4F8A', 'calm', False, t, 0, tilak='#FFC107', line='#0A0A1E')
    for sx in (-1, 1): c.drawCircle(sx * 112, 32, 18, P(C('#FFC107')))
    crown(c, -32, 100, 150, col='#F2C14E', gem='#1E88E5')
    feather(c, 60, -200, 1.0, 20)
    for row, (rr, col) in enumerate(((150, '#FF9800'), (175, '#FFC107'), (200, '#FF7043'))):   # garland
        for i in range(15):
            ang = math.pi * (0.1 + 0.8 * i / 14)
            c.drawCircle(math.cos(ang) * rr, 10 + math.sin(ang) * rr * 0.75, 17, P(C(col)))
    c.restore(); c.restore()

def hill(c, x, by, w=520, h=260, col='#5A2A20'):
    p = skia.Path(); p.moveTo(x - w, by); p.quadTo(x - w * .4, by - h * 1.1, x, by - h); p.quadTo(x + w * .4, by - h * 1.1, x + w, by); p.close()
    c.drawPath(p, P(C(col)))

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK RULE: the mighty warrior with 3 shining arrows fills the screen, Krishna holds out his hand asking - from frame 1."""
    kuru_bg(c, t, 'dusk')
    light_rays(c, 680, 820, t, 0.7, col='#FFE7A8')
    army(c, -20, 1100, 1225, 2, col='#3A1A14', a=0.8, t=t, s=0.8)
    barbarik(c, 720, 1820, 1.32, t, arms='vow', aura=0.5 + 0.1 * math.sin(t * 4), look=-1)
    krishna(c, 215, 1780, 0.95, t, arms='ask', look=1, aura=0.35)

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'कृष्ण ने सिर', 124, fill=(255, 255, 255, 255), stroke=(40, 10, 30, 255), sw=12), W / 2, 225, a)
    draw_img(c, T('h2', 'क्यों माँगा?', 150, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 390, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -230)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((1000, 640), (430, 420)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((990, 860), (430, 640)))

def s_arrows(c, t, Tt, L):
    kuru_bg(c, t, 'dusk')
    army(c, -20, 1100, 1180, 3, col='#2E1410', a=1.0, t=t, s=0.9)
    d0 = L[0][1] - L[0][0]; shoot = L[0][0] + d0 * 0.45
    u = clamp((t - shoot) / 0.9)
    barbarik(c, 300, 1400, 0.95, t, arms='aim', draw=0 if t > shoot else ease(t / max(.3, shoot)), look=1, mood='stern', aura=0.25)
    if 0 < u < 1:
        x = lerp(640, 1180, u); y = lerp(830, 1050, u) - 120 * math.sin(math.pi * u)
        glow_arrow(c, x, y, 20 * u, 1.0, 1.0)
    if t > shoot + 0.35:   # every soldier is marked by the arrow's light
        k = ease((t - shoot - .35) / .6)
        for i in range(24):
            px = 40 + i * 44; c.drawCircle(px, 1135 + 12 * (i % 3), 12 * k, P(C('#FFE082', int(220 * k))))
    for k in range(3):   # the three arrows as icons
        glow_arrow(c, 380 + k * 160, 395, -90, 0.8, ease((t - k * .15) / .3), trail=False)
    label(c, 'l_ar', 'तीन बाण!', t, 130, fill=(255, 236, 170, 255), stroke=(120, 40, 0, 255), y=200)

def s_vow(c, t, Tt, L):
    kuru_bg(c, t, 'night')
    u = t / Tt
    # two armies: the smaller (losing) side glows - that is the side Barbarik will join
    army(c, -20, 420, 1150, 4, col='#1A0E1E', flag='#FF7043', a=1.0, t=t, s=0.9)
    army(c, 700, 1100, 1210, 1, col='#1A0E1E', flag='#4FC3F7', a=1.0, t=t, s=0.9)
    glow(c, 900, 1170, 260, '#FFE082', 0.45 + 0.15 * math.sin(t * 5))
    barbarik(c, 540, 1380, 0.86, t, arms='vow', aura=0.6, look=1, mood='stern')
    label(c, 'l_v', 'प्रण!', t, 140, fill=(255, 224, 120, 255), stroke=(120, 30, 0, 255), y=200)
    lab = T('weak', 'हारने वाला', 62, fill=(255, 240, 200, 255), stroke=(60, 20, 0, 255), sw=7)
    draw_img(c, lab, 900, 1000, ease((t - .6) / .3))

def s_reveal(c, t, Tt, L):
    kuru_bg(c, t, 'night')
    u = t / Tt
    # Krishna's vision: Barbarik's arrow swings to whichever side is losing, again and again, until both armies are gone
    sw = math.sin(t * 5.5)
    left = clamp(1 - 0.95 * ease(u * 1.15)) ; right = clamp(1 - 0.95 * ease(u * 1.05))
    army(c, -20, 330, 1180, 3, col='#1A0E1E', flag='#FF7043', a=left, t=t, s=0.8)
    army(c, 750, 1100, 1180, 3, col='#1A0E1E', flag='#4FC3F7', a=right, t=t, s=0.8)
    if u < 0.9:
        glow_arrow(c, 540 + 380 * sw, 1020, 90 + 0 * sw, 0.7, 1.0 - clamp((u - .75) / .15), trail=False)
    krishna(c, 540, 1560, 1.32, t, arms='bless', aura=0.7, look=0.0)
    label(c, 'l_k', 'कोई नहीं बचेगा!', t, 104, fill=(255, 240, 210, 255), stroke=(30, 40, 120, 255), y=150) if u > 0.5 else \
        label(c, 'l_k0', 'श्री कृष्ण', t, 110, fill=(255, 240, 210, 255), stroke=(30, 40, 120, 255), y=150)

def s_daan(c, t, Tt, L):
    d0 = L[0][1] - L[0][0]; flash = L[0][0] + d0 * 0.5
    if t < flash:
        kuru_bg(c, t, 'divine')
        light_rays(c, 540, 700, t, 0.6, col='#FFF3B0')
        krishna(c, 260, 1400, 0.9, t, arms='bless', aura=0.6, look=1)
        barbarik(c, 770, 1400, 0.9, t, arms='namaste', kneel=True, aura=0.4 + 0.5 * clamp(t / flash), look=-1, glw=0.4)
        label(c, 'l_sd', 'शीश दान', t, 130, fill=(255, 240, 200, 255), stroke=(130, 40, 0, 255), y=200)
    else:
        k = ease((t - flash) / .5)
        kuru_bg(c, t, 'divine')
        light_rays(c, 540, 760, t, 0.8, col='#FFFFFF')
        hill(c, 540, 1300, 640, 300, '#6A3020')
        shyam_shrine(c, 540, 800, 1.15 * (0.85 + 0.15 * k), t, k)
        petals(c, t, k)
        label(c, 'l_ks', 'खाटू श्याम', t - flash, 140, fill=(255, 236, 160, 255), stroke=(130, 30, 60, 255), y=200)
    if flash <= t < flash + .3:
        c.drawRect(skia.Rect(0, 0, W, H), P(C('#FFFFFF', int(220 * (1 - (t - flash) / .3)))))

def s_lesson(c, t, Tt, L):
    """one-line seekh over a calm Shyam / Krishna frame (no long text card)."""
    kuru_bg(c, t, 'divine')
    light_rays(c, 540, 1000, t, 0.5, col='#FFFFFF')
    krishna(c, 540, 1850, 0.86, t, arms='flute', aura=0.7)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#1E5BD8'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(30, 80, 190, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
    if L:
        a = ease((t - L[-1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[-1][2], 64, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 380, a)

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

FN = dict(hook=s_hook, arrows=s_arrows, vow=s_vow, reveal=s_reveal, daan=s_daan, lesson=s_lesson, outro=s_outro)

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
