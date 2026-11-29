import skia, numpy as np, json, math, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, '..', '..', 'engine'))
from gnart import *
from vart import water_front
from lart import *
from lscript import SCENES

FPS = 30
W, H = LW, LH
DUR = json.load(open('vo/durs.json'))
FB = os.path.join(_HERE, '..', '..', 'assets', 'fonts', 'Hind-Bold.ttf')
LEAD = dict(cold=0.15, answer=2.0, lesson=0.6, outro=0.3)
TAIL = dict(outro=1.2, jyoti=1.2, krauncha=1.0, lesson=1.0)

def build_timeline():
    tl = []
    for sid, lines in SCENES:
        t = LEAD.get(sid, 0.6); L = []
        for i, item in enumerate(lines):
            txt = item[2] if len(item) > 2 else item[1]
            d = DUR[f'vo/{sid}_{i}.wav']; L.append((t, t + d, txt, f'vo/{sid}_{i}.wav', item[0])); t += d + 0.75
        tl.append((sid, t - 0.75 + TAIL.get(sid, 0.8), L))
    return tl

def text_img(txt, size, maxw=1500, fill=(255, 255, 255, 255), stroke=(20, 12, 6, 255), sw=6, box=False):
    f = ImageFont.truetype(FB, size, layout_engine=ImageFont.Layout.RAQM)
    words = txt.split(' '); lines = []; cur = ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if f.getlength(test) > maxw and cur: lines.append(cur); cur = w
        else: cur = test
    lines.append(cur)
    lh = int(size * 1.4); wmax = int(max(f.getlength(l) for l in lines)) + sw * 2 + 10
    pad = 30 if box else 12
    img = Image.new('RGBA', (wmax + pad * 2, lh * len(lines) + pad * 2 - int(size * .15)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if box: d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=26, fill=(15, 10, 6, 175))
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
    a, b, txt = L[idx][:3]
    end = min(b + 0.5, L[idx + 1][0] - 0.05) if idx + 1 < len(L) else b + 0.5
    if t > end: return
    img = T(('sub', txt), txt, 46, box=True, sw=0)
    k = clamp((t - a + 0.05) / 0.12)
    draw_img(c, img, W / 2, 1000 - img.height() / 2 + 40, min(k, clamp((end - t) / 0.12)))

def lt(L, i, t): return clamp((t - L[i][0]) / (L[i][1] - L[i][0]))
def sp(L, i, t): return L[i][0] <= t <= L[i][1]
def after(L, i, t, d=0): return t >= L[i][0] + d
def talk(L, t, i): return sp(L, i, t)

HX = 0
GND = 880          # feet line for characters
SUBY = 1000

def label(c, key, txt, a, y=105, size=92, fill=(255, 244, 220, 255), stroke=(110, 40, 0, 255), x=None):
    if a <= 0: return
    img = T(('lab', key), txt, size, maxw=1700, fill=fill, stroke=stroke, sw=9)
    draw_img(c, img, W / 2 if x is None else x, y, a, 0.9 + 0.1 * a)

def la(L, i, t, d=0.0):
    """fade-in for something tied to the start of line i."""
    return ease((t - L[i][0] - d + 0.15) / 0.3)

def cur(L, t):
    k = 0
    for i, it in enumerate(L):
        if t >= it[0] - 0.15: k = i
    return k

def grad(c, a, b, y0=0, y1=None):
    y1 = H if y1 is None else y1
    p = skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [C(a), C(b)]))
    c.drawRect(skia.Rect(0, y0, W, y1), p)

LSTARS = [(random.Random(i).uniform(0, 1920), random.Random(i + 99).uniform(0, 1000), random.Random(i + 7).uniform(1.5, 4)) for i in range(170)]
def space(c, t, a=1.0):
    grad(c, '#140B33', '#4A2A86')
    for i, (x, y, r) in enumerate(LSTARS):
        tw = 0.5 + 0.5 * math.sin(t * 2.3 + i)
        c.drawCircle(x, y, r, P(C('#FFFFFF', int(200 * a * (0.4 + 0.6 * tw)))))

def peaks(c, y0, cols=('#9DB4D3', '#B7CAE3', '#8FA7C8'), shift=0.0):
    for j, (x0, hgt, w) in enumerate([(-150, 430, 640), (380, 560, 760), (980, 470, 640), (1450, 600, 720)]):
        x0 = x0 + shift
        col = cols[j % len(cols)]
        m = skia.Path(); m.moveTo(x0, y0); m.lineTo(x0 + w / 2, y0 - hgt); m.lineTo(x0 + w, y0); m.close()
        c.drawPath(m, P(C(col)))
        cap = skia.Path(); cx = x0 + w / 2; cy = y0 - hgt
        cap.moveTo(cx - w * .14, cy + hgt * .22); cap.lineTo(cx, cy); cap.lineTo(cx + w * .14, cy + hgt * .22)
        cap.quadTo(cx + w * .05, cy + hgt * .16, cx, cy + hgt * .2); cap.quadTo(cx - w * .05, cy + hgt * .16, cx - w * .14, cy + hgt * .22); cap.close()
        c.drawPath(cap, P(C('#FFFFFF')))

def lkailash(c, t, mood='day'):
    if mood == 'day': grad(c, '#7FB8EA', '#FCE8C8', 0, 900)
    elif mood == 'warm': grad(c, '#F4A261', '#FFE3B3', 0, 900)
    elif mood == 'sad': grad(c, '#6A7BA0', '#C9D2E2', 0, 900)
    elif mood == 'gold': grad(c, '#F6B26B', '#FFF1C9', 0, 900)
    if mood != 'sad':
        c.drawCircle(1600, 230, 80, P(C('#FFF6D5', 230))); c.drawCircle(1600, 230, 120, P(C('#FFF6D5', 60)))
    for i, (x0, y0, s) in enumerate([(200, 170, .8), (900, 120, .65), (1300, 300, .5)]):
        cloud(c, (x0 + t * 12) % (W + 300) - 150, y0, s)
    peaks(c, 860)
    grad(c, '#EEF4FB', '#BCD0E4', 850, H)
    c.drawRect(skia.Rect(0, 846, W, 858), P(C('#FFFFFF', 200)))

def parents(c, cx, gy, s, t, talk=False, smile=True, pmood='happy', seat=False):
    if seat:
        for dx in (-210, 180):
            asana(c, cx + dx * s, gy, s)
        gy = gy - 70 * s
    parvati(c, cx - 210 * s, gy, s, t, pmood if not smile else 'happy', facing=1)
    shiv(c, cx + 180 * s, gy, s, t, smile=smile and not talk, talk=talk)

def asana(c, x, gy, s=1.0, a=1.0):
    c.save(); c.translate(x, gy); c.scale(s, s)
    p = P(C('#C62828', int(255 * a))); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-170, -72, 170, 0), 26, 26), p)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-170, -72, 170, -50), 20, 20), P(C('#FFC107', int(255 * a))))
    for i in range(5): c.drawCircle(-120 + i * 60, -20, 9, P(C('#FFD54F', int(255 * a))))
    c.restore()

def ganesh_orbit(c, cx, gy, gs, rx, ry, th, t, draw_parents, hands='namaste', eyes='closed'):
    x = cx + rx * math.sin(th); y = gy + ry * math.cos(th)
    front = math.cos(th) >= 0
    k = gs * (0.85 + 0.15 * math.cos(th)); bob = abs(math.sin(t * 7)) * 8
    if not front: ganesh(c, x, y - bob, k, t, eyes=eyes, hands=hands, aura=0.3)
    draw_parents()
    if front: ganesh(c, x, y - bob, k, t, eyes=eyes, hands=hands, aura=0.3)

def lpetals(c, t, a=1.0, seed=5, n=60):
    if a <= 0: return
    rnd = random.Random(seed)
    for i in range(n):
        x0 = rnd.uniform(0, W); sp_ = rnd.uniform(120, 260); ph = rnd.uniform(0, 3000)
        y = (ph + t * sp_) % (H * .85) - 60; x = x0 + math.sin(t * 2 + i) * 30
        col = rnd.choice(['#FF7043', '#FFB300', '#F06292', '#FFEB3B'])
        c.save(); c.translate(x, y); c.rotate(t * 90 + i * 30)
        c.drawOval(skia.Rect(-14, -8, 14, 8), P(C(col, int(230 * a)))); c.restore()

def qmarks(c, t, a, xs=((260, 500), (1660, 500))):
    if a <= 0: return
    q = T('q', '?', 220, fill=(255, 214, 64, 255), stroke=(80, 40, 0, 255), sw=10)
    for i, (x, y) in enumerate(xs): draw_img(c, q, x, y + math.sin(t * 4 + i) * 12, a, 0.7 + 0.3 * a)

def speech(c, x, y, txt, a, key):
    if a <= 0: return
    img = T(('sp', key), txt, 64, fill=(60, 30, 10, 255), stroke=(0, 0, 0, 0), sw=0)
    rw = img.width() / 2 + 40; rh = img.height() / 2 + 16
    bubble(c, x, y, rw, rh, a, tail=(-1 if x > W / 2 else 1, 1))
    draw_img(c, img, x, y, a)

def zoomc(c, cx, cy, z):
    c.translate(cx, cy); c.scale(z, z); c.translate(-cx, -cy)

def flight_bg(c, t, terrain=0.0, speed=1.0, mood='day'):
    if mood == 'dusk': grad(c, '#E9875A', '#FFE0B5', 0, H)
    else: grad(c, '#6FB3EC', '#E3F3FF', 0, H)
    for i in range(6):
        cx = (W + 300 - (t * 380 * speed + i * 380)) % (W + 600) - 300
        cloud(c, cx, 140 + (i % 3) * 120, 0.9 + (i % 2) * .4)
    # far ground band scrolling: mountains (0) -> river/forest (1) -> sea (2)
    off = t * 260 * speed
    y0 = 760
    if terrain < 1.5:
        for k in range(-1, 8):
            x0 = k * 360 - off % 360
            m = skia.Path(); m.moveTo(x0, H); m.lineTo(x0 + 180, y0 - 140 - 60 * (k % 2)); m.lineTo(x0 + 360, H); m.close()
            c.drawPath(m, P(C('#7E9CC0' if terrain < .5 else '#5E9E58')))
        c.drawRect(skia.Rect(0, 900, W, H), P(C('#6E9E5A' if terrain < .5 else '#4F8A45')))
        if terrain >= .5:
            rv = skia.Path(); rv.moveTo(0, 990)
            for x in range(0, W + 40, 40): rv.lineTo(x, 975 + 25 * math.sin((x + off) / 120))
            rv.lineTo(W, 1040); rv.lineTo(0, 1040); rv.close(); c.drawPath(rv, P(C('#4FC3F7')))
            for k in range(14):
                tx = (k * 150 - off * 1.3) % (W + 150) - 75
                c.drawCircle(tx, 905, 34, P(C('#2E7D32'))); c.drawRect(skia.Rect(tx - 6, 905, tx + 6, 945), P(C('#6D4C41')))
    else:
        grad(c, '#1E88E5', '#0D47A1', 780, H)
        for k in range(22):
            wx = (k * 110 - off * 1.4) % (W + 110) - 55
            c.drawArc(skia.Rect(wx - 40, 820 + (k % 4) * 60, wx + 40, 850 + (k % 4) * 60), 200, 140, False, P(C('#E3F2FD', 160), 5))
    for i in range(10):
        y = 300 + i * 60; x0 = (W - (t * 1400 * speed + i * 211)) % (W + 400) - 200
        c.drawLine(x0, y, x0 + 160, y, P(C('#FFFFFF', 110), 5))

def narad(c, x, gy, s, t, talk=False, look=(-1, 0)):
    # veena held upright at his side
    k0 = s * 0.62 * 1.15
    c.save(); c.translate(x, gy); c.scale(k0, k0)
    c.drawLine(95, -230, 150, -760, P(C('#8D5A3B'), 16))
    for i in range(3): c.drawLine(88 + i * 6, -250, 143 + i * 6, -760, P(C('#FFE082'), 2))
    c.drawCircle(92, -210, 62, P(C('#A1673F'))); c.drawCircle(92, -210, 62, P(C('#6D3F22'), 5))
    c.drawCircle(152, -770, 40, P(C('#A1673F'))); c.drawCircle(152, -770, 40, P(C('#6D3F22'), 5))
    c.restore()
    man(c, x, gy, s * 0.62, 'happy', talk, t, look, kurta='#FFF3E0', pants='#FFB74D', turban=None, skin='#EBC39B')
    # tuft (shikha) + beard
    k = s * 0.62 * 1.15; hy = gy - 625 * k
    c.drawLine(x, hy - 40 * k, x + 10 * k, hy - 95 * k, P(C('#ECEFF1'), 14 * k))

def bride(c, x, gy, s, t, saree='#AD1457', blouse='#EC407A', facing=1, mood='happy'):
    skin = '#E7B488'
    c.save(); c.translate(x, gy); c.scale(s * facing, s)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-95, -880, 95, -560), 70, 70), P(C('#1E140E')))
    sk = skia.Path(); sk.moveTo(-90, -430); sk.lineTo(90, -430); sk.lineTo(140, 0); sk.lineTo(-140, 0); sk.close()
    c.drawPath(sk, P(C(saree))); c.drawRect(skia.Rect(-140, -30, 140, 0), P(C('#FFC107')))
    tor = skia.Path(); tor.moveTo(-95, -680); tor.quadTo(0, -705, 95, -680); tor.lineTo(85, -430); tor.lineTo(-85, -430); tor.close()
    c.drawPath(tor, P(C(blouse)))
    c.drawArc(skia.Rect(-55, -725, 55, -640), 20, 140, False, P(C('#FFC107'), 8))
    c.drawRect(skia.Rect(-26, -740, 26, -680), P(C(skin)))
    ap = P(C(skin), 32)
    c.drawLine(-90, -665, -60, -500, ap); c.drawLine(90, -665, 60, -500, ap)
    # varmala (garland) held in front
    c.drawArc(skia.Rect(-80, -560, 80, -420), 0, 180, False, P(C('#FF8F00'), 16))
    for i in range(7):
        a_ = math.radians(i * 30); c.drawCircle(80 * math.cos(a_), -490 + 70 * math.sin(a_), 10, P(C('#E53935')))
    cy = -830
    face(c, 0, cy, 80, skin, mood, False, t, (0, 0))
    mouth(c, 0, cy + 30, 80, mood, False, t)
    c.drawCircle(0, cy - 50, 9, P(C('#D50000')))
    hp = skia.Path(); hp.moveTo(-84, cy - 5); hp.quadTo(-90, cy - 100, 0, cy - 92); hp.quadTo(90, cy - 100, 84, cy - 5); hp.quadTo(40, cy - 70, 0, cy - 62); hp.quadTo(-40, cy - 70, -84, cy - 5)
    c.drawPath(hp, P(C('#1E140E')))
    # veil (chunri)
    vl = skia.Path(); vl.moveTo(-100, cy - 20); vl.quadTo(0, cy - 150, 100, cy - 20); vl.lineTo(110, cy + 60); vl.quadTo(0, cy - 110, -110, cy + 60); vl.close()
    c.drawPath(vl, P(C(saree, 230)))
    for sx in (-1, 1): c.drawCircle(sx * 82, cy + 28, 10, P(C('#FFC107')))
    c.restore()

def mandap(c, t):
    grad(c, '#FFB74D', '#FFF3E0', 0, H)
    c.drawRect(skia.Rect(0, 860, W, H), P(C('#D7A86E')))
    for x in (260, 1660):
        c.drawRect(skia.Rect(x - 28, 180, x + 28, 870), P(C('#C62828')))
        c.drawRect(skia.Rect(x - 40, 840, x + 40, 880), P(C('#FFC107')))
        for k in range(6): c.drawCircle(x, 260 + k * 110, 16, P(C('#FFD54F')))
    tp = skia.Path(); tp.moveTo(180, 200); tp.lineTo(960, 40); tp.lineTo(1740, 200); tp.close(); c.drawPath(tp, P(C('#E65100')))
    c.drawRect(skia.Rect(180, 190, 1740, 225), P(C('#FFC107')))
    for i in range(14):
        x = 230 + i * 112; sw = math.sin(t * 2 + i) * 4
        c.drawArc(skia.Rect(x - 56, 200, x + 56, 290 + sw), 0, 180, False, P(C('#FF8F00'), 12))
        c.drawCircle(x, 290 + sw, 12, P(C('#E53935')))
    # sacred fire (havan) in front
    c.drawRect(skia.Rect(900, 830, 1020, 880), P(C('#8D6E63')))
    for k in range(3):
        fl = skia.Path(); fx = 930 + k * 30; fh = 70 + 20 * math.sin(t * 9 + k)
        fl.moveTo(fx - 22, 832); fl.quadTo(fx, 832 - fh * 1.3, fx + 22, 832); fl.close(); c.drawPath(fl, P(C('#FF9800')))
        fl2 = skia.Path(); fl2.moveTo(fx - 10, 832); fl2.quadTo(fx, 832 - fh * .7, fx + 10, 832); fl2.close(); c.drawPath(fl2, P(C('#FFEB3B')))

def mountain_k(c, x, gy, w, h, col='#6D8B4E'):
    m = skia.Path(); m.moveTo(x - w / 2, gy); m.quadTo(x - w * .2, gy - h * 1.05, x, gy - h); m.quadTo(x + w * .2, gy - h * 1.05, x + w / 2, gy); m.close()
    c.drawPath(m, P(C(col)))
    for k in range(9):
        tx = x - w * .35 + k * w * .09; ty = gy - h * (0.25 + 0.3 * math.sin(k * 1.7) ** 2)
        c.drawCircle(tx, ty, 26, P(C('#3E6B32')))

def linga(c, x, gy, s=1.0, t=0.0, glow=1.0):
    c.save(); c.translate(x, gy); c.scale(s, s)
    if glow > 0:
        for k in range(6): c.drawCircle(0, -260, 160 + k * 55, P(C('#FFE082', int(40 * glow))))
    # yoni base
    c.drawOval(skia.Rect(-260, -120, 260, 0), P(C('#5D6670')))
    c.drawRect(skia.Rect(-230, -150, 230, -60), P(C('#6F7A85')))
    c.drawOval(skia.Rect(-230, -195, 230, -105), P(C('#808C98')))
    sp_ = skia.Path(); sp_.moveTo(200, -160); sp_.lineTo(360, -150); sp_.lineTo(360, -120); sp_.lineTo(200, -120); sp_.close(); c.drawPath(sp_, P(C('#6F7A85')))
    # linga
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-100, -440, 100, -140), 100, 100), P(C('#3F4852')))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-70, -420, -20, -180), 25, 25), P(C('#FFFFFF', 40)))
    for k in range(3): c.drawLine(-70, -360 + k * 22, 70, -360 + k * 22, P(C('#F5F5F5'), 9))
    c.drawCircle(0, -330, 14, P(C('#D32F2F')))
    # flowers
    for i in range(7):
        a_ = math.radians(200 + i * 20); c.drawCircle(150 * math.cos(a_) + 0, -150 + 40 * math.sin(a_) + 40, 18, P(C(['#FFB300', '#FF7043', '#FFFFFF'][i % 3])))
    c.restore()

def door_shubh(c, x, y, a=1.0):
    c.saveLayer(None, skia.Paint(Alphaf=clamp(a)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 330, y - 300, x + 330, y + 300), 30, 30), P(C('#6D3F22')))
    c.drawRect(skia.Rect(x - 280, y - 250, x - 10, y + 300), P(C('#A1673F'))); c.drawRect(skia.Rect(x + 10, y - 250, x + 280, y + 300), P(C('#A1673F')))
    for i in range(9):
        c.drawCircle(x - 300 + i * 75, y - 270, 22, P(C('#FF8F00'))); c.drawCircle(x - 300 + i * 75, y - 240, 14, P(C('#2E7D32')))
    draw_img(c, T('shubh', 'शुभ', 90, fill=(200, 30, 30, 255), stroke=(255, 230, 160, 255), sw=6), x - 145, y - 60)
    draw_img(c, T('laabh', 'लाभ', 90, fill=(200, 30, 30, 255), stroke=(255, 230, 160, 255), sw=6), x + 145, y - 60)
    c.restore()

def moon_disc(c, x, y, r, full, t):
    c.drawCircle(x, y, r + 30, P(C('#FFF8E1' if full else '#3949AB', 50)))
    if full:
        c.drawCircle(x, y, r, P(C('#FFF8E1'))); c.drawCircle(x - r * .3, y - r * .2, r * .18, P(C('#E8DFC0'))); c.drawCircle(x + r * .3, y + r * .3, r * .12, P(C('#E8DFC0')))
    else:
        c.drawCircle(x, y, r, P(C('#1A1A2E'))); c.drawCircle(x, y, r, P(C('#5C6BC0'), 4))

# ---------------- scenes ----------------
def s_cold(c, t, Tt, L):
    k = cur(L, t)
    # left half: space, Kartikeya circling the earth
    c.save(); c.clipRect(skia.Rect(0, 0, W / 2, H))
    space(c, t)
    gx, gy0 = 480, 470
    th = t * 2.0
    px, py = gx + 340 * math.cos(th), gy0 + 150 * math.sin(th)
    orbit(c, gx, gy0, 340, 150, 0, col='#B3E5FC', w=5)
    fac = -1 if math.sin(th) > 0 else 1
    if math.sin(th) < 0: peacock(c, px, py, 0.3, t, 1, rider=True, facing=fac)
    globe(c, gx, gy0, 180, t)
    if math.sin(th) >= 0: peacock(c, px, py, 0.3, t, 1, rider=True, facing=fac)
    c.restore()
    # right half: Kailash, Ganesh circling parents
    c.save(); c.clipRect(skia.Rect(W / 2, 0, W, H))
    c.translate(W / 2 - 500, 0)
    lkailash(c, t)
    c.restore()
    c.save(); c.clipRect(skia.Rect(W / 2, 0, W, H))
    orbit(c, 1440, 830, 360, 60, 0, col='#FFD54F', w=6)
    ganesh_orbit(c, 1440, 830, 0.3, 360, 60, t * 1.7 + 1.9, t, lambda: parents(c, 1440, 830, 0.52, t))
    c.restore()
    c.drawRect(skia.Rect(W / 2 - 4, 0, W / 2 + 4, H), P(C('#FFF3B0')))
    # spotlight: dim the half that is not being talked about
    if k == 0: c.drawRect(skia.Rect(W / 2 + 4, 0, W, H), P(C('#000000', int(110 * ease((t - 0.3) / .4)))))
    elif k == 1 and t < L[1][0] + 4.2: c.drawRect(skia.Rect(0, 0, W / 2 - 4, H), P(C('#000000', 110)))
    if k == 0:
        label(c, 'c0', 'पूरी पृथ्वी', 1, y=95, x=W / 4)
    elif k == 1 and t < L[1][0] + 4.2:
        label(c, 'c1', 'बस माता-पिता', 1, y=95, x=W * 3 / 4)
    elif k == 1:
        a = ease((t - L[1][0] - 4.2) / .3)
        label(c, 'c2', 'जीत गणेश जी की… कैसे?', a, y=110, size=100); qmarks(c, t, a, ((180, 520), (1740, 520)))
    else:
        label(c, 'c3', 'पूरी कथा', 1, y=110, size=110, fill=(255, 214, 64, 255))

def s_kailash(c, t, Tt, L):
    k = cur(L, t)
    lkailash(c, t)
    z = 1.0 + 0.04 * t / Tt
    c.save(); zoomc(c, W / 2, 600, z)
    parents(c, 960, GND, 0.62, t)
    if k >= 1:
        e = ease((t - L[1][0]) / 1.0)
        kartikeya(c, lerp(-200, 430, e), GND, 0.56, t, 'happy', facing=1, look=(1, 0))
    if k >= 2:
        e = ease((t - L[2][0]) / 1.0)
        ganesh(c, lerp(2150, 1500, e), GND, 0.42, t, look=(-1, 0))
    if k >= 3:
        a = la(L, 3, t, .5)
        for i in range(6): c.drawPath(heart(300 + i * 270, 240 + 30 * math.sin(t * 3 + i), 18), P(C('#F06292', int(200 * a))))
    c.restore()
    if k == 0: label(c, 'k0', 'कैलाश पर्वत', la(L, 0, t))
    elif k == 1: label(c, 'k1', 'कार्तिकेय जी', la(L, 1, t), fill=(255, 235, 220, 255), stroke=(150, 30, 30, 255))
    elif k == 2: label(c, 'k2', 'गणेश जी', la(L, 2, t))
    else: label(c, 'k3', 'विवाह का समय', la(L, 3, t))

def s_argue(c, t, Tt, L):
    k = cur(L, t)
    lkailash(c, t, 'warm')
    z = 1.0 + 0.05 * t / Tt
    c.save(); zoomc(c, W / 2, 620, z)
    worried = k >= 3
    parents(c, 960, GND - 10, 0.5, t, smile=not worried, pmood='sad')
    kartikeya(c, 420, GND, 0.6, t, 'neutral' if k != 1 else 'happy', facing=1, talk=sp(L, 1, t), look=(1, 0), wave=k == 1)
    ganesh(c, 1500, GND, 0.44, t, look=(-1, 0), talk=sp(L, 2, t))
    c.restore()
    if k == 1: speech(c, 560, 260, 'पहले मेरा!', la(L, 1, t), 'k')
    if k == 2: speech(c, 1340, 260, 'नहीं, पहले मेरा!', la(L, 2, t), 'g')
    if k == 0: label(c, 'a0', 'पहले किसका विवाह?', la(L, 0, t))
    if k == 3: label(c, 'a3', 'दोनों बराबर…', la(L, 3, t))

def s_condition(c, t, Tt, L):
    k = cur(L, t)
    if k < 2:
        lkailash(c, t, 'gold')
        light_rays(c, 960, 500, t, 0.4, col='#FFE7A8')
        z = 1.0 + 0.06 * t / Tt
        c.save(); zoomc(c, 960, 560, z)
        shiv(c, 960, 960, 0.66, t, talk=sp(L, 1, t), smile=not sp(L, 1, t), aura=0.6)
        c.restore()
        if k == 0: label(c, 'cd0', 'शिव जी का उपाय', la(L, 0, t))
        else:
            a = la(L, 1, t)
            pr = clamp((t - L[1][0] - .5) / (L[1][1] - L[1][0] - .5))
            globe(c, 330, 480, 130 * a + 1, t, a); orbit(c, 330, 480, 230, 80, pr, col='#FFE082', w=7, a=a)
            globe(c, 1590, 480, 130 * a + 1, t + 3, a); orbit(c, 1590, 480, 230, 80, pr, col='#FFE082', w=7, a=a)
            label(c, 'cd1', 'पृथ्वी की परिक्रमा!', a)
    else:
        lkailash(c, t, 'day')
        e = ease((t - L[2][0]) / 3)
        c.save(); zoomc(c, 760, 520, lerp(1.25, 1.4, e))
        kartikeya(c, 760, GND, 0.62, t, 'happy', facing=1, look=(1, -0.3))
        c.restore()
        for i in range(6): sparkle(c, 760 + 330 * math.cos(t + i), 380 + 200 * math.sin(t + i), 22, 0.5 + 0.5 * math.sin(t * 6 + i))
        label(c, 'cd2', 'कार्तिकेय जी मुस्कुराए', la(L, 2, t))

def s_fly(c, t, Tt, L):
    k = cur(L, t)
    terr = 0 if k < 2 else min(2, (t - L[2][0]) / (L[2][1] - L[2][0]) * 3)
    flight_bg(c, t, terr)
    if k == 0:
        e = ease(t / 3)
        peacock(c, lerp(760, 900, e), 560 + math.sin(t * 3) * 15, 0.85, t, 0.6, rider=False)
        label(c, 'f0', 'मोर', la(L, 0, t), size=110)
    else:
        e = ease((t - L[1][0]) / 2.5)
        peacock(c, lerp(600, 1000, e), lerp(640, 520, e) + math.sin(t * 3) * 20, 0.8, t, 1.0, rider=True, rider_mood='happy')
        if k == 1: label(c, 'f1', 'उड़ चले!', la(L, 1, t), size=110)
        else:
            n = int(terr * 1.5)
            label(c, ('f2', n), ['पहाड़…', 'नदियाँ…', 'जंगल…', 'समुद्र…'][min(3, n)], 1, size=100)

def s_mouse(c, t, Tt, L):
    k = cur(L, t)
    if k == 1:
        u = t - L[1][0]
        space(c, t)
        globe(c, 960, 600, 330, t)
        orbit(c, 960, 600, 440, 440, 0, col='#FFFFFF', w=5)
        th = math.pi * 1.25 + u * 0.03
        mushak(c, 960 + 440 * math.cos(th), 600 + 440 * math.sin(th) + 40, 0.6, t, facing=1, walk=1)
        label(c, 'm1', 'बरसों लग जाते!', la(L, 1, t), fill=(255, 230, 170, 255))
        return
    lkailash(c, t)
    z = 1.0 + 0.05 * t / Tt
    c.save(); zoomc(c, 960, 640, z)
    ganesh(c, 760, GND, 0.5, t, look=(1, 1))
    mushak(c, 1250, GND, 1.1, t, facing=-1, look_up=0.6, walk=0.3 if k == 2 else 0)
    c.restore()
    if k == 0: label(c, 'm0', 'एक छोटा सा मूषक', la(L, 0, t, 1.8))
    else: label(c, 'm2', 'हार मान लें?', la(L, 2, t)); qmarks(c, t, la(L, 2, t, .3))

def s_think(c, t, Tt, L):
    k = cur(L, t)
    lkailash(c, t, 'gold')
    calm = k >= 1
    a = ease((t - L[1][0]) / 1.0) if calm else 0
    if a > 0: light_rays(c, 1350, 520, t, a * .8, col='#FFE7A8')
    z = 1.0 + 0.04 * t / Tt
    c.save(); zoomc(c, 1350, 560, z)
    ganesh(c, 1350, 1040, 0.8, t, eyes='closed' if calm else 'open', aura=0.3 + 0.7 * a)
    c.restore()
    if calm:
        for i in range(8):
            ang = i * math.pi / 4 + t * 1.2
            sparkle(c, 1350 + math.cos(ang) * 420, 520 + math.sin(ang) * 330, 18, a * (0.5 + 0.5 * math.sin(t * 7 + i)), '#FFF59D')
    if k == 2:
        b = la(L, 2, t)
        bubble(c, 520, 470, 330, 250, b, tail=(1, 1))
        if t < L[2][0] + 2.0: globe(c, 520, 470, 150, t, b)
        else:
            e = ease((t - L[2][0] - 2.0) / .4)
            c.save(); c.translate(520, 470); c.scale(e, e); c.translate(-520, -470)
            parents(c, 520, 680, 0.34, t); c.restore()
    if k == 0: label(c, 't0', 'बुद्धि के देवता', la(L, 0, t), x=700)
    elif k == 1: label(c, 't1', 'शांत मन से…', la(L, 1, t), x=700)
    else: label(c, 't2', 'सबसे बड़ा संसार?', la(L, 2, t), x=560)

def s_prepare(c, t, Tt, L):
    k = cur(L, t)
    if k == 0:
        lkailash(c, t, 'day')
        c.drawOval(skia.Rect(300, 760, 1620, 1000), P(C('#4FC3F7')))
        c.drawOval(skia.Rect(360, 780, 1560, 980), P(C('#81D4FA')))
        ganesh(c, 960, 960, 0.5, t, eyes='happy', hands='namaste')
        water_front(c, 860, t, a=0.55)
        for i in range(10):
            ph = (t * 1.2 + i / 10) % 1
            c.drawCircle(760 + i * 45, 300 + ph * 520, 9, P(C('#B3E5FC', int(230 * (1 - ph)))))
        label(c, 'p0', 'स्नान', la(L, 0, t), size=110)
        return
    lkailash(c, t, 'day')
    z = 1.0 + 0.04 * t / Tt
    c.save(); zoomc(c, 960, 620, z)
    a1 = la(L, 1, t, .6)
    for i, dx in enumerate((-260, 260)):
        e = ease((t - L[1][0] - 0.6 - i * .5) / .5)
        if e > 0: asana(c, 880 + dx * 0.5, GND, 0.7 * e)
    if k == 2:
        parents(c, 420, GND, 0.5, t)
    ganesh(c, 1400, GND, 0.46, t, hands='namaste' if k == 2 else 'bless', eyes='happy' if k == 2 else 'open', talk=sp(L, 2, t), look=(-1, 0))
    c.restore()
    if k == 1: label(c, 'p1', 'दो आसन', a1)
    else: label(c, 'p2', '“आप यहाँ बैठिए”', la(L, 2, t))

def s_puja(c, t, Tt, L):
    k = cur(L, t)
    lkailash(c, t, 'gold')
    light_rays(c, 960, 600, t, 0.35, col='#FFE7A8')
    if k == 0:
        z = 1.0 + 0.05 * (t - L[0][0]) / (L[0][1] - L[0][0])
        c.save(); zoomc(c, 960, 620, z)
        parents(c, 900, GND, 0.52, t, seat=True)
        ganesh(c, 1500, GND, 0.42, t, hands='namaste', eyes='closed', aura=0.4)
        # diya plate
        c.drawOval(skia.Rect(1330, 820, 1470, 850), P(C('#FFC107')))
        fl = skia.Path(); fh = 30 + 6 * math.sin(t * 10); fl.moveTo(1388, 822); fl.quadTo(1400, 822 - fh, 1412, 822); fl.close(); c.drawPath(fl, P(C('#FF9800')))
        c.restore()
        lpetals(c, t, 0.7, n=30)
        label(c, 'pu0', 'माता-पिता की पूजा', la(L, 0, t))
    elif k == 1:
        st = L[1][0] + 2.0; en = L[1][1] + 0.5
        pr = clamp((t - st) / (en - st))
        orbit(c, 960, 820, 520, 70, (pr * 7) % 1.0 if pr < 1 else 1, col='#FFD54F', w=8)
        ganesh_orbit(c, 960, 820, 0.34, 520, 70, pr * 7 * 2 * math.pi, t, lambda: parents(c, 960, 820, 0.52, t, seat=True))
        n = min(7, 1 + int(pr * 7))
        if t < st: label(c, 'pu1', 'हाथ जोड़कर…', la(L, 1, t))
        else: label(c, ('pc', n), f'परिक्रमा  {n}', 1, size=110)
    else:
        parents(c, 800, GND, 0.52, t, seat=True)
        bw = 0.5 + 0.5 * math.sin((t - L[2][0]) * 4)
        ganesh(c, 1400, GND + 30 * bw, 0.42, t, hands='namaste', eyes='closed', aura=0.5)
        lpetals(c, t, 0.8, n=30)
        label(c, 'pu2', 'सात बार प्रणाम', la(L, 2, t))

def s_ask(c, t, Tt, L):
    k = cur(L, t)
    lkailash(c, t, 'day')
    if k == 0:
        e = ease((t - L[0][0]) / 4)
        c.save(); zoomc(c, 1150, 560, lerp(1.0, 1.15, e))
        parents(c, 640, GND, 0.5, t)
        ganesh(c, 1250, GND, 0.5, t, eyes='happy', talk=True if sp(L, 0, t) else False, look=(-1, 0))
        c.restore()
        label(c, 'as0', '“परिक्रमा पूरी!”', la(L, 0, t))
    else:
        e = ease((t - L[1][0]) / 3)
        c.save(); zoomc(c, 760, 700, lerp(1.0, 1.06, e))
        parvati(c, 560, GND, 0.62, t, 'shocked', facing=1)
        shiv(c, 940, GND, 0.56, t, smile=False, talk=sp(L, 2, t))
        c.restore()
        ganesh(c, 1600, GND, 0.4, t, eyes='happy', look=(-1, 0))
        if k == 1: label(c, 'as1', 'हैरान!', la(L, 1, t), size=110)
        else: label(c, 'as2', 'कब की?', la(L, 2, t), size=110); qmarks(c, t, la(L, 2, t, .4), ((260, 500), (1250, 330)))

def s_answer(c, t, Tt, L):
    k = cur(L, t)
    lkailash(c, t, 'gold')
    br = ease(t / 1.6)
    light_rays(c, 960, 520, t, 0.3 + 0.5 * br, col='#FFE7A8')
    if k <= 1:
        z = lerp(1.0, 1.08, ease(t / max(1, L[1][1])))
        c.save(); zoomc(c, 960, 560, z)
        ganesh(c, 960, 1060, 0.68, t, hands='namaste', eyes='open', talk=sp(L, 1, t), aura=0.4 + 0.6 * br)
        c.restore()
        if k == 1:
            a = la(L, 1, t, .2)
            # scroll (veda)
            for x0 in (330, 1590):
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0 - 150, 360, x0 + 150, 640), 18, 18), P(C('#FFF3D6', int(250 * a))))
                c.drawRect(skia.Rect(x0 - 170, 340, x0 + 170, 370), P(C('#A1673F', int(255 * a)))); c.drawRect(skia.Rect(x0 - 170, 630, x0 + 170, 660), P(C('#A1673F', int(255 * a))))
                for i in range(6): c.drawLine(x0 - 110, 410 + i * 38, x0 + 110 - (i % 2) * 40, 410 + i * 38, P(C('#C0864A', int(255 * a)), 6))
            label(c, 'an1', 'वेद और शास्त्र कहते हैं…', a)
        else:
            label(c, 'an0', 'गणेश जी का उत्तर', ease((t - 0.3) / .4))
    else:
        a = la(L, 2, t)
        globe(c, 960, 560, 330, t, a)
        c.save(); c.translate(960, 560); c.scale(a, a); c.translate(-960, -560)
        parents(c, 960, 840, 0.5, t); c.restore()
        ganesh(c, 1620, GND, 0.38, t, hands='namaste', eyes='happy', look=(-1, 0), talk=sp(L, 2, t))
        label(c, 'an2', 'माता-पिता = पूरा संसार', a)

def s_win(c, t, Tt, L):
    k = cur(L, t)
    lkailash(c, t, 'gold')
    w = la(L, 0, t)
    light_rays(c, 960, 600, t, 0.5, col='#FFE7A8')
    z = 1.0 + 0.05 * t / Tt
    c.save(); zoomc(c, 960, 620, z)
    parents(c, 720, GND, 0.56, t, talk=sp(L, 1, t))
    ganesh(c, 1450, GND, 0.46, t, eyes='happy', aura=0.4 + 0.6 * w, look=(-1, 0))
    c.restore()
    lpetals(c, t, w)
    if k == 0: label(c, 'w0', 'प्रसन्न!', w, size=120)
    elif k == 1: label(c, 'w1', 'बुद्धि की जीत', la(L, 1, t), size=110)
    else: label(c, 'w2', 'विवाह पहले गणेश जी का!', la(L, 2, t))

def s_wedding(c, t, Tt, L):
    k = cur(L, t)
    if k < 2:
        mandap(c, t)
        z = 1.0 + 0.05 * t / Tt
        c.save(); zoomc(c, 960, 620, z)
        bride(c, 560, GND, 0.56, t, '#AD1457', '#EC407A', 1)
        bride(c, 1360, GND, 0.56, t, '#6A1B9A', '#AB47BC', -1)
        ganesh(c, 960, GND, 0.5, t, eyes='happy', aura=0.5)
        if k == 1:
            for i, x in enumerate((240, 1680)):
                deva(c, x, GND + 10, 0.42, 'happy', t, arm='point' if math.sin(t * 3 + i) > 0 else 'down', facing=1 if x < 960 else -1)
        c.restore()
        lpetals(c, t, 1.0 if k == 1 else 0.4)
        if k == 0: label(c, 'wd0', 'सिद्धि और बुद्धि', la(L, 0, t))
        else: label(c, 'wd1', 'कैलाश में उत्सव!', la(L, 1, t))
    else:
        grad(c, '#FFCC80', '#FFF8E1')
        e = ease((t - L[2][0]) / 6)
        c.save(); zoomc(c, 960, 560, lerp(1.0, 1.08, e))
        door_shubh(c, 960, 600, la(L, 2, t))
        c.restore()
        for i in range(8): sparkle(c, 960 + 520 * math.cos(t * .8 + i * .8), 560 + 300 * math.sin(t * .8 + i * .8), 20, 0.6 + 0.4 * math.sin(t * 5 + i))
        label(c, 'wd2', 'क्षेम और लाभ', la(L, 2, t), y=110)

def s_return(c, t, Tt, L):
    k = cur(L, t)
    flight_bg(c, t, 0, speed=0.5 if k == 0 else 0.15, mood='dusk')
    if k == 0:
        peacock(c, 900, 560 + math.sin(t * 2) * 15, 0.78, t, 0.5, rider=True, rider_mood='neutral')
        label(c, 'r0', 'कार्तिकेय जी लौटे', la(L, 0, t))
        return
    peacock(c, 560, 600 + math.sin(t * 2) * 10, 0.6, t, 0.3, rider=True, rider_mood='sad' if k == 3 else ('shocked' if k == 2 else 'neutral'))
    e = ease((t - L[1][0]) / 1.2)
    cloud(c, lerp(2200, 1400, e), 860, 2.0)
    narad(c, lerp(2200, 1400, e), 860, 0.8, t, talk=sp(L, 2, t), look=(-1, 0))
    if k == 1: label(c, 'r1', 'नारद मुनि', la(L, 1, t))
    elif k == 2: label(c, 'r2', '“विवाह हो गया!”', la(L, 2, t))
    else:
        c.drawRect(skia.Rect(0, 0, W, H), P(C('#1A1030', int(90 * la(L, 3, t)))))
        label(c, 'r3', 'मन दुखी हो गया', la(L, 3, t), fill=(220, 230, 255, 255), stroke=(30, 30, 80, 255))

def s_krauncha(c, t, Tt, L):
    k = cur(L, t)
    if k == 0:
        lkailash(c, t, 'sad')
        u = t - L[0][0]
        parents(c, 640, GND, 0.52, t, smile=False, pmood='sad')
        walk = ease((u - 2.5) / 3.5)
        kartikeya(c, lerp(1150, 2200, walk), GND - abs(math.sin(t * 7)) * 6 * (walk > 0), 0.56, t, 'sad', facing=1 if walk > 0 else -1,
                  look=(-1, 0.3) if walk == 0 else (1, 0))
        label(c, 'kr0', 'कैलाश छोड़ दिया', la(L, 0, t, 2.4), fill=(230, 235, 255, 255), stroke=(30, 30, 80, 255))
    else:
        grad(c, '#8FA9C9', '#F3D9B8', 0, 900)
        e = ease((t - L[1][0]) / 6)
        c.save(); zoomc(c, 960, 540, lerp(1.0, 1.1, e))
        mountain_k(c, 400, 900, 900, 380, '#7D8F5A'); mountain_k(c, 1600, 900, 900, 330, '#7D8F5A')
        mountain_k(c, 960, 900, 1300, 420, '#6D8B4E')
        c.drawRect(skia.Rect(0, 890, W, H), P(C('#5C7A43')))
        kartikeya(c, 960, 500, 0.4, t, 'neutral', facing=1, look=(1, 0))
        c.restore()
        label(c, 'kr1', 'क्रौंच पर्वत  •  कुमार', la(L, 1, t), x=470, size=84)

def s_parents(c, t, Tt, L):
    k = cur(L, t)
    lkailash(c, t, 'sad')
    if k == 0:
        e = ease((t - L[0][0]) / 3)
        c.save(); zoomc(c, 900, 520, lerp(1.1, 1.25, e))
        parvati(c, 900, GND, 0.66, t, 'sad', facing=1)
        c.restore()
        label(c, 'pa0', 'माँ उदास', la(L, 0, t))
    elif k == 1:
        u = t - L[1][0]
        mountain_k(c, 1750, 900, 700, 360, '#6D8B4E')
        for i in range(3):
            x = lerp(300 - i * 160, 1300 - i * 160, ease(u / 2.2)) if u < 2.6 else lerp(1300 - i * 160, 300 - i * 160, ease((u - 2.6) / 2.0))
            deva(c, x, GND + 10, 0.4, 'sad' if u > 2.6 else 'neutral', t, facing=1 if u < 2.6 else -1)
        label(c, 'pa1', 'कार्तिकेय जी नहीं लौटे', la(L, 1, t))
    else:
        u = t - L[2][0]
        mountain_k(c, 1750, 900, 700, 360, '#6D8B4E')
        e = ease(u / 4.5)
        bob = abs(math.sin(t * 6)) * 6
        parvati(c, lerp(200, 900, e), GND - bob, 0.56, t, 'neutral', facing=1)
        shiv(c, lerp(450, 1150, e), GND - bob, 0.56, t, smile=True)
        label(c, 'pa2', 'बेटे से मिलने', la(L, 2, t))

def s_jyoti(c, t, Tt, L):
    k = cur(L, t)
    if k == 0:
        u = t - L[0][0]
        grad(c, '#8FA9C9', '#F3D9B8', 0, 900)
        off = ease(u / 4) * 900
        for i in range(5): mountain_k(c, 300 + i * 600 - off, 900, 800, 300 + 80 * (i % 2), '#6D8B4E')
        c.drawRect(skia.Rect(0, 890, W, H), P(C('#5C7A43')))
        kartikeya(c, 1500, GND, 0.5, t, 'neutral', facing=1, look=(1, 0))
        parvati(c, 200, GND, 0.45, t, 'sad'); shiv(c, 420, GND, 0.45, t, smile=False)
        label(c, 'j0', 'तीन योजन और दूर', la(L, 0, t))
    elif k == 1:
        grad(c, '#2A1E50', '#C77E4E')
        g = ease((t - L[1][0]) / 1.5)
        light_rays(c, 960, 560, t, g, col='#FFE7A8')
        z = lerp(1.0, 1.08, ease((t - L[1][0]) / 7))
        c.save(); zoomc(c, 960, 600, z)
        c.drawRect(skia.Rect(0, 880, W, H), P(C('#3E2C22')))
        linga(c, 960, 900, 1.1 * (0.6 + 0.4 * g), t, g)
        c.restore()
        label(c, 'j1', 'मल्लिकार्जुन ज्योतिर्लिंग', la(L, 1, t))
    elif k == 2:
        space(c, t)
        linga(c, 960, 900, 0.8, t, 0.6)
        label(c, 'j2', 'बहुत कम लोग जानते हैं…', la(L, 2, t), y=200, size=104)
    else:
        u = t - L[3][0]
        space(c, t)
        linga(c, 960, 900, 0.75, t, 0.8)
        a1 = ease((u - 0.8) / .5); a2 = ease((u - 3.0) / .5)
        if a1 > 0:
            moon_disc(c, 330, 260, 110, False, t)
            c.save(); c.translate(330, 900); c.scale(a1, a1); c.translate(-330, -900); shiv(c, 330, 900, 0.46, t); c.restore()
            label(c, 'am', 'अमावस्या', a1, y=100, size=80, x=330, fill=(200, 220, 255, 255), stroke=(20, 20, 70, 255))
        if a2 > 0:
            moon_disc(c, 1590, 260, 110, True, t)
            c.save(); c.translate(1590, 900); c.scale(a2, a2); c.translate(-1590, -900); parvati(c, 1590, 900, 0.5, t, 'happy', facing=-1); c.restore()
            label(c, 'pu', 'पूर्णिमा', a2, y=100, size=80, x=1590)

def s_lesson(c, t, Tt, L):
    grad(c, '#F7B267', '#FFF1D6')
    ganesh(c, 1650, 1150, 0.42, t, eyes='happy', aura=0.4)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(140, 90, 1400, 900), 46, 46), P(C('#FFF8EC', 240)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(140, 90, 1400, 900), 46, 46), P(C('#C2571A'), 7))
    draw_img(c, T('seekh', 'सीख', 120, fill=(190, 80, 20, 255), stroke=(0, 0, 0, 0), sw=0), 770, 210, ease((t - L[0][0] + .2) / .4))
    for i, y in [(1, 420), (2, 680)]:
        a = ease((t - L[i][0] + .15) / .4)
        if a > 0:
            draw_img(c, T(('ls', i), L[i][2], 58, maxw=1100, fill=(70, 40, 20, 255), stroke=(0, 0, 0, 0), sw=0), 770, y + (1 - a) * 20, a)

def s_outro(c, t, Tt, L):
    lkailash(c, t, 'gold')
    parents(c, 520, GND, 0.5, t)
    ganesh(c, 1000, GND, 0.4, t, eyes='happy', aura=0.4)
    s1, e1 = L[0][0], L[0][1]; press = s1 + (e1 - s1) * 0.75; done = t > press
    ap = ease((t - 0.1) / .3); sc = ap * (1 + (0.04 * math.sin(t * 7) if not done else 0))
    if press < t < press + .15: sc *= 0.9
    cx, y = 1500, 430
    c.save(); c.translate(cx, y); c.scale(sc, sc)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-300, -70, 300, 70), 70, 70), P(C('#E53935' if not done else '#7A7A7A')))
    if done: c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-300, -70, 300, 70), 70, 70), P(C('#FFFFFF'), 6))
    c.restore()
    lab = 'SUBSCRIBED' if done else 'SUBSCRIBE'
    draw_img(c, T(('btn', lab), lab, 60, stroke=(0, 0, 0, 0), sw=0), cx, y + 4, ap, max(sc, 0.01))
    label(c, 'o1', 'ऐसी और कथाओं के लिए', ap, y=230, size=80, x=1500)

FN = dict(cold=s_cold, kailash=s_kailash, argue=s_argue, condition=s_condition, fly=s_fly, mouse=s_mouse, think=s_think,
          prepare=s_prepare, puja=s_puja, ask=s_ask, answer=s_answer, win=s_win, wedding=s_wedding, ret=None,
          krauncha=s_krauncha, parents=s_parents, jyoti=s_jyoti, lesson=s_lesson, outro=s_outro)
FN['return'] = s_return; del FN['ret']

def frame(sid, t, Tt, L):
    surf = skia.Surface(W, H); c = surf.getCanvas()
    FN[sid](c, t, Tt, L)
    if sid != 'lesson': subtitle(c, L, t)
    fade = min(clamp(t / .2), clamp((Tt - t) / .2)) if sid != 'cold' else clamp((Tt - t) / .2)
    if fade < 1: c.drawRect(skia.Rect(0, 0, W, H), P(C('#000000', int(255 * (1 - fade)))))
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
        ims = []
        for sid, Tt, L in tl:
            pts = [L[0][0] + 0.8, L[-1][1] - 0.3] if len(L) < 3 else [L[0][0] + 0.8, L[len(L) // 2][0] + 1.0, L[-1][1] - 0.3]
            for tt in pts: ims.append(Image.fromarray(frame(sid, tt, Tt, L)).convert('RGB').resize((480, 270)))
        cols = 5; rows = (len(ims) + cols - 1) // cols
        sheet = Image.new('RGB', (480 * cols, 270 * rows))
        for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
        sheet.save('sheet.jpg', quality=82); print('total', sum(x[1] for x in tl))
    else:
        which = sys.argv[2:] or [s for s, _, _ in tl]
        for i, (sid, Tt, L) in enumerate(tl):
            if sid in which: print(sid, render_scene(i, sid, Tt, L), flush=True)
