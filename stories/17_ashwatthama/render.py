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
        tail = {'lesson': 0.4, 'reveal': 0.2, 'wander': 0.35, 'hook': 0.1}.get(sid, 0.12)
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





# ================= story 17: Ashwatthama (Mahabharat, Sauptik Parva) =================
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
    """Kurukshetra plain: dusk / night / divine / fire (red sky of the Brahmastra)."""
    if mood == 'dusk':
        grad_bg(c, '#3A1240', '#B4432E', '#FFB35A', 1250)
        glow(c, 540, 1150, 520, '#FFD27A', 0.55); c.drawCircle(540, 1170, 120, P(C('#FFC857')))
    elif mood == 'night':
        grad_bg(c, '#0E0A2E', '#2E1650', '#6A2A4A', 1250); twinkle(c, t, 0.9, 900)
        c.drawCircle(860, 300, 55, P(C('#FFF3D6', 230)))
    elif mood == 'fire':
        grad_bg(c, '#2A0A1A', '#8A1E1E', '#FF7A2A', 1250)
        glow(c, 760, 900, 700, '#FF9A3A', 0.35 + 0.1 * math.sin(t * 7))
    else:   # divine
        grad_bg(c, '#1A1458', '#4A3AA0', '#FFD08A', 1250)
        glow(c, 540, 700, 900, '#FFF3B0', 0.45)
    hp = skia.Path(); hp.moveTo(0, 1180)
    for i in range(13): hp.lineTo(i * 90, 1180 - 40 * math.sin(i * 0.9) - 20 * (i % 2))
    hp.lineTo(W, 1260); hp.lineTo(0, 1260); hp.close(); c.drawPath(hp, P(C('#4A1E2A' if mood != 'night' else '#1E1030', 200)))
    c.drawRect(skia.Rect(0, 1240, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1240), skia.Point(0, H)], [C('#7A3A22' if mood != 'night' else '#2A1A2A'), C('#1A0A08')])))

TREES = [(random.Random(i * 31 + 3).uniform(-40, W + 40), random.Random(i * 17 + 9).uniform(0.5, 1.0)) for i in range(14)]
def forest_bg(c, t, mood='dusk'):
    """old dark forest, indigo-maroon sky with a low amber glow, mist between the trees."""
    if mood == 'dusk':
        grad_bg(c, '#140C34', '#4A1E4A', '#C2562E', 1300)
        glow(c, 540, 1200, 650, '#FFB060', 0.5)
    else:   # night
        grad_bg(c, '#070A22', '#1A1A48', '#3A2050', 1300); twinkle(c, t, 0.7, 700)
        c.drawCircle(820, 280, 62, P(C('#FFF3D6', 235))); glow(c, 820, 280, 220, '#FFF3D6', 0.25)
    for (x, d) in sorted(TREES, key=lambda q: q[1]):
        col = C('#1A0E1E', int(120 + 135 * d))
        w = 22 + 40 * d
        c.drawRect(skia.Rect(x - w / 2, 300 - 200 * d, x + w / 2, 1320), P(col))
        for k in range(3):
            c.drawCircle(x + (k - 1) * 70 * d, 330 - 200 * d - k % 2 * 50, 110 * d, P(col))
    c.drawRect(skia.Rect(0, 1250, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1250), skia.Point(0, H)], [C('#2A1820'), C('#0A0608')])))

def mist(c, t, y, a=0.35, sp_=40):
    for i in range(5):
        x = ((i * 420 + t * sp_ * (1 + i * .25)) % 1700) - 300
        yy = y + (i % 3) * 70
        c.save(); c.translate(x, yy); c.scale(1, 0.22)
        glow(c, 0, 0, 420, '#E8E0F0', a * (0.6 + 0.4 * (i % 2)))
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

KSKIN = '#3E6FCB'
def krishna(c, x, gy, s=1.0, t=0.0, arms='flute', aura=0.0, talk=False, look=0.0, mood='calm', facing=1):
    """Shri Krishna: blue skin, peetambar, mor-pankh crown, vaijayanti mala, flute. arms: flute / bless / shield."""
    c.save(); c.translate(x, gy); c.scale(s * facing, s)
    cy = -760
    if aura > 0:
        glow(c, 0, cy, 330, '#FFE7A8', 0.7 * aura)
        c.drawCircle(0, cy, 190, P(C('#FFD54F', int(170 * aura)), 8))
    body(c, KSKIN, '#FFC107', '#FF8F00', border='#E65100')
    for i in range(13):   # vaijayanti mala
        a = math.pi * (0.08 + 0.84 * i / 12)
        c.drawCircle(math.cos(a) * 78, -650 + math.sin(a) * 210, 10, P(C(['#E53935', '#FFFFFF', '#FFB300'][i % 3])))
    if arms == 'flute':
        arm(c, KSKIN, -96, -600, -40, -700); arm(c, KSKIN, 96, -600, 150, -690)
        flute(c, -10, cy + 46, 260, cy + 120)
    else:   # bless / shield: right palm raised (abhay mudra), left holds the flute
        arm(c, KSKIN, -96, -600, -130, -440); flute(c, -150, -470, -110, -230)
        arm(c, KSKIN, 96, -600, 170, -760)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(145, -850, 195, -770), 20, 20), P(C(KSKIN)))
        c.drawCircle(170, -800, 7, P(C('#D50000')))
    for sx in (-1, 1):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(min(sx * 62, sx * 100), cy - 40, max(sx * 62, sx * 100), cy + 120), 20, 20), P(C('#120A20')))
    calm_face(c, 0, cy, 78, KSKIN, mood, talk, t, look, tilak='#FFC107', line='#0E0A28')
    hp = skia.Path(); hp.moveTo(-80, cy - 5); hp.quadTo(-82, cy - 92, 0, cy - 86); hp.quadTo(82, cy - 92, 80, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 60); hp.quadTo(-40, cy - 66, -80, cy - 5)
    c.drawPath(hp, P(C('#120A20')))
    for sx in (-1, 1):
        c.drawCircle(sx * 80, cy + 26, 15, P(C('#FFC107'))); c.drawCircle(sx * 80, cy + 26, 6, P(C('#E53935')))
    crown(c, cy - 22, 62, 100)
    feather(c, 28, cy - 140, 0.95, 18 + 3 * math.sin(t * 2))
    c.restore()

def astra(c, x, y, ang, s=1.0, a=1.0, t=0.0, trail=True):
    """the Brahmastra: a blazing fiery arrow (no impact shown)."""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    if trail:
        c.drawRect(skia.Rect(-380, -16, 0, 16), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(-380, 0), skia.Point(0, 0)], [C('#FF5A1A', 0), C('#FFB040', int(230 * a))])))
    glow(c, 40, 0, 150, '#FF7A2A', 0.8 * a)
    glow(c, 50, 0, 70, '#FFF3B0', 0.9 * a)
    c.drawLine(-140, 0, 50, 0, P(C('#FFE0A0', int(255 * a)), 9))
    hd = skia.Path(); hd.moveTo(100, 0); hd.lineTo(44, -24); hd.lineTo(44, 24); hd.close(); c.drawPath(hd, P(C('#FFF3B0', int(255 * a))))
    for k in range(5):
        fx_ = -40 - k * 50; fy = math.sin(t * 20 + k) * 10
        c.drawCircle(fx_, fy, 16 - k * 2, P(C('#FFB040', int(200 * a))))
    c.restore()

def garbh(c, x, y, s=1.0, t=0.0, a=1.0, shield=0.0):
    """the unborn child (Parikshit) as a small golden light in a lotus; shield = Krishna's protecting light."""
    if a <= 0: return
    c.save(); c.translate(x, y); c.scale(s, s)
    glow(c, 0, -40, 170, '#FFE7A8', 0.6 * a)
    lotus(c, 0, 40, 0.9, glow=0.5, t=t)
    c.drawCircle(0, -40, 46, P(C('#FFF3C4', int(255 * a))))
    c.drawCircle(0, -40, 46, P(C('#FFC107', int(255 * a)), 5))
    # tiny curled baby silhouette inside the light
    c.drawCircle(-10, -54, 14, P(C('#F2B98A', int(255 * a))))
    c.drawOval(skia.Rect(-20, -46, 22, -16), P(C('#F2B98A', int(255 * a))))
    if shield > 0:
        rr = 120 + 6 * math.sin(t * 6)
        c.drawCircle(0, -30, rr, P(C('#7FD8FF', int(70 * shield))))
        c.drawCircle(0, -30, rr, P(C('#BDEBFF', int(230 * shield)), 8))
        for k in range(8):
            ang = k * math.pi / 4 + t * 2
            sparkle(c, math.cos(ang) * rr, -30 + math.sin(ang) * rr, 12, shield * (0.5 + 0.5 * math.sin(t * 7 + k)))
    c.restore()

def mani(c, x, y, s=1.0, t=0.0, a=1.0):
    """Ashwatthama's forehead gem: a small glowing blue-white jewel."""
    if a <= 0: return
    glow(c, x, y, 60 * s, '#BDEBFF', 0.8 * a * (0.8 + 0.2 * math.sin(t * 6)))
    d = skia.Path(); d.moveTo(x, y - 18 * s); d.lineTo(x + 12 * s, y); d.lineTo(x, y + 18 * s); d.lineTo(x - 12 * s, y); d.close()
    c.drawPath(d, P(C('#E8F8FF', int(255 * a)))); c.drawPath(d, P(C('#4FC3F7', int(255 * a)), 3))

ASKIN = '#C08A5E'; OSKIN = '#A98466'
def ashwatthama(c, x, gy, s=1.0, t=0.0, age='young', arms='sword', look=0.0, mood='stern', gem=1.0, draw=0.0, glw=1.0, aura=0.0):
    """Ashwatthama, Drona's son. young: warrior with the forehead gem (mani), maroon dhoti, gold armour, topknot.
    old: grey hair and beard, tattered dark shawl, a cloth band on the forehead with a faint red glow (the unhealing
    wound, non-graphic), a staff and an old bow on his back. arms: sword / aim / staff / down."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    old = age == 'old'
    skin = OSKIN if old else ASKIN
    if aura > 0: glow(c, 0, cy, 340, '#FF9A6A', 0.6 * aura)
    if old:   # old bow on his back + grey hair behind the head
        bp = skia.Path(); bp.moveTo(150, -1010); bp.quadTo(-60, -760, -170, -300); c.drawPath(bp, P(C('#5A3A2A'), 13))
        c.drawLine(150, -1010, -170, -300, P(C('#C8B89A', 160), 2))
        hb = skia.Path(); hb.moveTo(-96, cy - 30); hb.quadTo(-130, cy + 120, -110, cy + 190); hb.lineTo(110, cy + 190); hb.quadTo(130, cy + 120, 96, cy - 30); hb.close()
        c.drawPath(hb, P(C('#B8B0A8')))
        body(c, skin, '#3E2E2A', '#5A4038', border='#6D5A4E')
        sh = skia.Path(); sh.moveTo(-108, -630); sh.quadTo(0, -660, 108, -630); sh.lineTo(120, -470)
        for k in range(8): sh.lineTo(120 - k * 30, -470 + (22 if k % 2 == 0 else -6))
        sh.lineTo(-120, -470); sh.close(); c.drawPath(sh, P(C('#4A3A34')))
    else:
        body(c, skin, '#7A1E1E', '#E65100')
        ar = skia.Path(); ar.moveTo(-92, -610); ar.quadTo(0, -630, 92, -610); ar.lineTo(80, -470); ar.quadTo(0, -455, -80, -470); ar.close()
        c.drawPath(ar, P(C('#B8923A'))); c.drawPath(ar, P(C('#6A4A10'), 4))
    band = None if old else GOLD
    if arms == 'sword':   # sword raised high (no strike shown)
        arm(c, skin, -96, -600, -150, -440, band=band)
        arm(c, skin, 96, -600, 190, -860, band=band)
        c.save(); c.translate(190, -860); c.rotate(-15)
        c.drawRect(skia.Rect(-10, -330, 10, -30), P(C('#D8DEE8'))); c.drawRect(skia.Rect(-10, -330, 10, -30), P(C('#5A6070'), 3))
        c.drawRect(skia.Rect(-40, -34, 40, -18), P(C(GOLD))); glow(c, 0, -200, 90, '#FFFFFF', 0.25)
        c.restore()
    elif arms == 'aim':
        bx = 330; pull = 70 * draw
        bp = skia.Path(); bp.moveTo(bx, -1020); bp.quadTo(bx + 120, -700, bx, -380)
        c.drawPath(bp, P(C('#4A2A6A'), 16))
        sp_ = skia.Path(); sp_.moveTo(bx, -1020); sp_.lineTo(bx - 60 - pull, -700); sp_.lineTo(bx, -380); c.drawPath(sp_, P(C('#F5E6C8'), 3))
        arm(c, skin, 96, -610, bx + 20, -700, band=band)
        arm(c, skin, -96, -610, bx - 70 - pull, -700, band=band)
        if draw > 0: astra(c, bx + 30, -700, 0, 0.8, draw, t, trail=False)
    elif arms == 'staff':
        arm(c, skin, -96, -600, -130, -440, band=band)
        arm(c, skin, 96, -600, 170, -620, band=band)
        c.drawLine(180, -980, 165, 0, P(C('#6A4A2A'), 16))
    else:   # down
        arm(c, skin, -96, -600, -120, -420, band=band); arm(c, skin, 96, -600, 120, -420, band=band)
    if not old:
        for sx in (-1, 1):
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(min(sx * 62, sx * 96), cy - 40, max(sx * 62, sx * 96), cy + 90), 18, 18), P(C('#1A1020')))
    calm_face(c, 0, cy, 76, skin, mood, False, t, look, tilak=None, line='#2B1A0E', mouth_on=not old)
    if old:
        hc = skia.Path(); hc.moveTo(-82, cy - 2); hc.quadTo(-86, cy - 96, 0, cy - 90); hc.quadTo(86, cy - 96, 82, cy - 2)
        hc.quadTo(60, cy - 50, 20, cy - 62); hc.quadTo(-10, cy - 50, -40, cy - 64); hc.quadTo(-70, cy - 50, -82, cy - 2)
        c.drawPath(hc, P(C('#C9C2BA')))
        for sx in (-1, 1):   # thick grey brows
            c.drawLine(sx * 46, cy - 38 - (0 if mood != 'sad' else -6), sx * 12, cy - 30, P(C('#E6E0DA'), 9))
        bd = skia.Path(); bd.moveTo(-74, cy + 4); bd.quadTo(-80, cy + 110, -30, cy + 150); bd.quadTo(0, cy + 175 + 6 * math.sin(t * 2), 30, cy + 150)
        bd.quadTo(80, cy + 110, 74, cy + 4); bd.quadTo(50, cy + 60, 0, cy + 46); bd.quadTo(-50, cy + 60, -74, cy + 4); bd.close()
        c.drawPath(bd, P(C('#D6D0C8')))
        for sx in (-1, 1):   # moustache
            mp = skia.Path(); mp.moveTo(0, cy + 30); mp.quadTo(sx * 30, cy + 22, sx * 46, cy + 44); c.drawPath(mp, P(C('#E6E0DA'), 9))
        c.drawRect(skia.Rect(-80, cy - 58, 80, cy - 36), P(C('#7A5236')))   # cloth band
        glow(c, 0, cy - 47, 46, '#FF4A2A', 0.45 + 0.2 * math.sin(t * 4))
        c.drawCircle(0, cy - 47, 9, P(C('#B3261E', 210)))
    else:
        hp = skia.Path(); hp.moveTo(-78, cy - 5); hp.quadTo(-80, cy - 90, 0, cy - 84); hp.quadTo(80, cy - 90, 78, cy - 5); hp.quadTo(40, cy - 64, 0, cy - 58); hp.quadTo(-40, cy - 64, -78, cy - 5)
        c.drawPath(hp, P(C('#1A1020'))); c.drawCircle(0, cy - 100, 34, P(C('#1A1020')))
        c.drawRect(skia.Rect(-20, cy - 84, 20, cy - 74), P(C(GOLD)))
        mani(c, 0, cy - 44, 1.0, t, gem * glw)
    c.restore()

def tents(c, t, fire=0.0):
    """the sleeping Pandava camp: tent silhouettes, a few lamps; fire = orange glow rising (non-graphic)."""
    for i, (x, s) in enumerate(((560, 1.0), (760, 1.2), (960, 1.0), (680, 0.8), (880, 0.8))):
        y = 1260 - (40 if s < 1 else 0)
        tp = skia.Path(); tp.moveTo(x - 110 * s, y); tp.lineTo(x, y - 170 * s); tp.lineTo(x + 110 * s, y); tp.close()
        c.drawPath(tp, P(C('#3A2440' if s < 1 else '#4A2C3A')))
        c.drawLine(x, y - 170 * s, x, y - 220 * s, P(C('#2A1A20'), 4))
        fp = skia.Path(); fp.moveTo(x, y - 220 * s); fp.lineTo(x + 34 * s, y - 208 * s + 4 * math.sin(t * 5 + i)); fp.lineTo(x, y - 196 * s); fp.close()
        c.drawPath(fp, P(C('#C0A040')))
        glow(c, x, y - 30, 60 * s, '#FFC870', 0.35)
    if fire > 0:
        glow(c, 760, 1150, 520, '#FF6A1A', 0.55 * fire * (0.85 + 0.15 * math.sin(t * 9)))
        for k in range(12):
            fx_ = 480 + k * 45; h = (60 + 50 * math.sin(t * 8 + k * 1.3)) * fire
            fl = skia.Path(); fl.moveTo(fx_ - 22, 1265); fl.quadTo(fx_ - 10, 1265 - h, fx_ + 4 * math.sin(t * 9 + k), 1265 - h * 1.6); fl.quadTo(fx_ + 12, 1265 - h, fx_ + 22, 1265); fl.close()
            c.drawPath(fl, P(C('#FF8A2A', int(200 * fire))))

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK RULE: the ancient warrior (grey hair, glowing forehead wound-band) fills the screen in a misty forest - from frame 1."""
    forest_bg(c, t, 'dusk')
    light_rays(c, 540, 1150, t, 0.45, col='#FFC88A')
    mist(c, t, 1150, 0.3)
    sway = math.sin(t * 1.6) * 6
    ashwatthama(c, 540 + sway, 2330, 1.95, t, age='old', arms='staff', look=0, mood='sad')
    mist(c, t + 7, 1300, 0.25, 60)

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'ये योद्धा आज भी', 118, fill=(255, 255, 255, 255), stroke=(40, 10, 30, 255), sw=12), W / 2, 215, a)
    draw_img(c, T('h2', 'ज़िंदा क्यों?', 150, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 380, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -180)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((960, 520), (120, 420)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((965, 760), (115, 640)))

def s_badla(c, t, Tt, L):
    d0 = L[0][1] - L[0][0]; ign = L[0][0] + d0 * 0.55
    kuru_bg(c, t, 'night')
    fire = ease((t - ign) / .8) if t > ign else 0
    tents(c, t, fire)
    mist(c, t, 1220, 0.18)
    u = t / Tt
    ashwatthama(c, lerp(250, 300, u), 1390, 0.95, t, age='young', arms='sword', look=1, mood='stern', aura=0.3 + 0.3 * fire)
    label(c, 'l_b', 'बदला!', t, 150, fill=(255, 220, 190, 255), stroke=(150, 20, 20, 255), y=200)

def s_astra(c, t, Tt, L):
    d0 = L[0][1] - L[0][0]; shoot = L[0][0] + d0 * 0.42
    kuru_bg(c, t, 'fire' if t > shoot else 'night')
    u = clamp((t - shoot) / max(.3, Tt - shoot))
    ashwatthama(c, 250, 1400, 0.92, t, age='young', arms='aim', draw=0 if t > shoot else ease(t / max(.3, shoot)), look=1, mood='stern', aura=0.4)
    garbh(c, 880, 980, 1.1, t)
    draw_img(c, T('ajn', 'अजन्मा शिशु', 58, fill=(255, 240, 200, 255), stroke=(60, 20, 0, 255), sw=7), 880, 1140, ease((t - .3) / .3))
    if t > shoot:
        x = lerp(620, 700, ease(u)); y = lerp(700, 790, ease(u))
        astra(c, x, y, 55, 1.1, 1.0, t)
    label(c, 'l_a', 'ब्रह्मास्त्र!', t, 140, fill=(255, 230, 160, 255), stroke=(150, 30, 0, 255), y=200)

def s_reveal(c, t, Tt, L):
    d0 = L[0][1] - L[0][0]; save = L[0][0] + d0 * 0.15; curse = L[0][0] + d0 * 0.45
    kuru_bg(c, t, 'divine')
    light_rays(c, 540, 900, t, 0.7, col='#FFF3B0')
    sh = ease((t - save) / .4) if t > save else 0
    # the Brahmastra fades into Krishna's protecting light; the child is safe
    if sh < 1: astra(c, 840, 1010, 70, 0.8, 1 - sh, t)
    garbh(c, 910, 1180, 0.85, t, shield=sh)
    krishna(c, 420, 2420, 2.0, t, arms='bless', aura=0.7 + 0.2 * math.sin(t * 3), look=0.5, mood='stern' if t > curse else 'calm')
    if t > curse:
        k = ease((t - curse) / .3)
        label(c, 'l_s', 'श्राप!', t - curse, 160, fill=(255, 236, 200, 255), stroke=(140, 20, 20, 255), y=200, a=k)
    else:
        label(c, 'l_k', 'श्री कृष्ण', t, 120, fill=(255, 240, 210, 255), stroke=(30, 40, 120, 255), y=200)
    if curse <= t < curse + .3:
        c.drawRect(skia.Rect(0, 0, W, H), P(C('#FFFFFF', int(170 * (1 - (t - curse) / .3)))))

def s_wander(c, t, Tt, L):
    forest_bg(c, t, 'night')
    mist(c, t, 1180, 0.3)
    u = t / Tt
    bob = abs(math.sin(t * 3.2)) * 8
    x = lerp(330, 720, u)
    ashwatthama(c, x, 1390 - bob, 0.92, t, age='old', arms='staff', look=1, mood='sad')
    # the gem rises away from him and fades (मणि छिन गई)
    g = clamp(t / 1.6)
    mani(c, lerp(x, 900, ease(g)), lerp(1390 - 0.92 * 804, 380, ease(g)), 1.6, t, 1 - clamp((t - 1.2) / .6))
    mist(c, t + 5, 1290, 0.28, 55)
    label(c, 'l_w', 'आज भी…', t, 140, fill=(220, 230, 255, 255), stroke=(30, 30, 90, 255), y=200)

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

FN = dict(hook=s_hook, badla=s_badla, astra=s_astra, reveal=s_reveal, wander=s_wander, lesson=s_lesson, outro=s_outro)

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
