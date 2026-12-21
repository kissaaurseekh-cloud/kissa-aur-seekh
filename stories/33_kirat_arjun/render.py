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
        tail = {'lesson': 0.4, 'shrap': 0.25, 'mala': 0.3, 'astra': 0.35, 'hook': 0.3}.get(sid, 0.12)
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
def hanuman(c, x, gy, s=1.0, t=0.0, aura=0.0, talk=False, look=(0, 0), arms='bless', blink_off=2.0, walk=0.0, facing=1, dhoti='#D32F2F', ang='#FFB300'):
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
    c.drawPath(dh, P(C(dhoti)))
    c.drawLine(-188, -222, 188, -222, P(C('#FFC107'), 14)); c.drawLine(0, -575, 0, -210, P(C('#FFC107'), 10))
    c.drawRect(skia.Rect(-158, -600, 158, -560), P(C('#FFC107')))
    tp = skia.Path(); tp.moveTo(-170, -890); tp.quadTo(0, -930, 170, -890); tp.lineTo(140, -585); tp.lineTo(-140, -585); tp.close()
    c.drawPath(tp, P(C(HFUR)))
    mp = P(C(blend(HFUR, '#6A2008', .4)), 5)
    c.drawArc(skia.Rect(-120, -870, 0, -760), 20, 140, False, mp); c.drawArc(skia.Rect(0, -870, 120, -760), 20, 140, False, mp)
    for yy in (-720, -680, -640): c.drawLine(-28, yy, -10, yy, mp); c.drawLine(10, yy, 28, yy, mp)
    c.drawLine(-120, -880, 110, -600, P(C('#FFFFFF'), 7))
    an = skia.Path(); an.moveTo(-175, -880); an.quadTo(0, -800, 175, -880); an.lineTo(175, -850); an.quadTo(0, -770, -175, -850); an.close()
    c.drawPath(an, P(C(ang)))
    c.drawLine(172, -860, 205, -640, P(C(ang), 26)); c.drawLine(-172, -860, -205, -640, P(C(ang), 26))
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
           bow=True, talk=False, look=0.0, rot=0.0, aura=0.0, bless=False, namaste=False):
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
        lg = skia.Path(); lg.addRRect(skia.RRect.MakeRectXY(skia.Rect(-130, -450, 170, -200), 60, 60)); c.drawPath(lg, P(C(dhoti)))
        c.drawRect(skia.Rect(-120, -222, 160, -204), P(C('#C8A24A')))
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
    if namaste:   # palms joined at the chest (Arjun listening to the Gita)
        for sx in (-1, 1): c.drawLine(sx * 95, -605, sx * 120, -470, ap); c.drawLine(sx * 120, -470, sx * 22, -520, ap)
        pm = skia.Path(); pm.moveTo(0, -640); pm.quadTo(36, -580, 26, -515); pm.lineTo(-26, -515); pm.quadTo(-36, -580, 0, -640); pm.close()
        c.drawPath(pm, P(C(skin))); c.drawLine(0, -630, 0, -518, P(C('#000000', 60), 3))
    else:
        c.drawLine(-95, -605, -140, -470, ap); c.drawCircle(-148, -460, 22, P(C(skin)))   # left hand on the bow
    if namaste: pass
    elif bless:   # right hand raised in blessing (abhaya mudra)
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


def arrow(c, x, y, ang, s=1.0, a=1.0, glowa=0.6):
    """an arrow pointing along ang (degrees, 0 = right) with its tip at (x, y)."""
    if a <= 0: return
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    if glowa > 0: glow(c, -90, 0, 120, '#FFE7A8', glowa * a)
    c.drawLine(-260, 0, -20, 0, P(C('#6D4C2A', int(255 * a)), 9))
    hd = skia.Path(); hd.moveTo(0, 0); hd.lineTo(-38, -16); hd.lineTo(-30, 0); hd.lineTo(-38, 16); hd.close()
    c.drawPath(hd, P(C('#B0BEC5', int(255 * a))))
    for k in (-1, 1):
        f = skia.Path(); f.moveTo(-230, 0); f.lineTo(-275, k * 24); f.lineTo(-250, k * 24); f.lineTo(-205, 0); f.close()
        c.drawPath(f, P(C('#C62828', int(255 * a))))
    c.restore()

def dust(c, t, y0=700, y1=1350, a=0.6):
    for i in range(14):
        rr = random.Random(i * 7 + 5)
        x = (rr.uniform(-200, W + 200) + t * rr.uniform(60, 160)) % (W + 400) - 200
        y = rr.uniform(y0, y1)
        glow(c, x, y, rr.uniform(160, 300), '#C89A6A', a * rr.uniform(0.3, 0.6))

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



# ================= story 30: who else heard the Gita? (Mahabharat, Bhishma Parva; Gita 1.1, 18.74-75; tradition) =================
def flag(c, px, py, w, h, t, emblem='hanuman', s=1.0, a=1.0):
    """chariot flag (Kapidhwaj): pole top at (px, py), saffron cloth flying to the right, waving; emblem = hanuman / shadow / None."""
    c.save(); c.translate(px, py); c.scale(s, s)
    c.drawLine(0, -30, 0, h + 400, P(C('#6D4C2A'), 16)); c.drawCircle(0, -36, 16, P(C(GOLD)))
    def wy(u): return 22 * math.sin(t * 6 - u * 5) * u
    cl = skia.Path(); cl.moveTo(0, 0)
    for i in range(1, 11): u = i / 10; cl.lineTo(w * u, wy(u))
    cl.lineTo(w, h * 0.5 + wy(1.0)); 
    for i in range(10, -1, -1): u = i / 10; cl.lineTo(w * u, h + wy(u))
    cl.close()
    c.drawPath(cl, P(C('#FF8F00'))); c.drawPath(cl, P(C('#FFD54F'), 7))
    if emblem:
        c.save(); c.clipPath(cl, skia.ClipOp.kIntersect, True)
        if emblem == 'hanuman':
            hanuman(c, w * 0.5, h * 0.97 + wy(0.5), 0.85 * h / 1260, t, arms='namaste', blink_off=1.3)
        else:   # dark silhouette + glowing '?'
            c.saveLayerAlpha(None, 255)
            hanuman(c, w * 0.5, h * 0.97 + wy(0.5), 0.85 * h / 1260, t, arms='namaste', blink_off=1.3)
            c.drawPaint(skia.Paint(Color=C('#2A1206'), BlendMode=skia.BlendMode.kSrcIn))
            c.restore()
        c.restore()
    c.restore()

def wheel(c, x, y, r, t=0.0, rot=0.0):
    c.drawCircle(x, y, r, P(C('#5A3418'), r * 0.14)); c.drawCircle(x, y, r * 0.93, P(C(GOLD), 6))
    for k in range(12):
        a = math.radians(rot + k * 30); c.drawLine(x, y, x + math.cos(a) * r * 0.9, y + math.sin(a) * r * 0.9, P(C('#7A4A22'), r * 0.06))
    c.drawCircle(x, y, r * 0.16, P(C(GOLD))); c.drawCircle(x, y, r * 0.07, P(C('#7A1E1E')))

def horse(c, x, gy, s=1.0, t=0.0, ph=0.0):
    """white horse, side view facing left."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    wh = C('#F4F0E8'); sh = C('#D8D0C0')
    for i, lx in enumerate((-110, -70, 90, 130)):
        sw = 8 * math.sin(t * 4 + ph + i)
        c.drawLine(lx, -200, lx + sw, -10, P(sh if i % 2 else wh, 26)); c.drawRect(skia.Rect(lx + sw - 16, -18, lx + sw + 16, 0), P(C('#3A2A1A')))
    c.drawOval(skia.Rect(-170, -340, 170, -180), P(wh))
    nk = skia.Path(); nk.moveTo(-150, -300); nk.lineTo(-230, -470); nk.lineTo(-170, -500); nk.lineTo(-90, -320); nk.close(); c.drawPath(nk, P(wh))
    c.save(); c.translate(-240, -480 + 4 * math.sin(t * 3 + ph)); c.rotate(-35)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-95, -38, 35, 38), 34, 34), P(wh))
    c.drawCircle(-30, -14, 7, P(C('#1A0E08'))); c.drawLine(10, -38, 22, -70, P(wh, 16))
    c.drawLine(-95, 0, 20, -10, P(C('#C62828'), 7))
    c.restore()
    mn = skia.Path(); mn.moveTo(-200, -505); mn.quadTo(-140, -430, -95, -330); c.drawPath(mn, P(C('#B71C1C'), 18))
    tl = skia.Path(); tl.moveTo(165, -300); tl.quadTo(230 + 10 * math.sin(t * 5 + ph), -220, 205, -140); c.drawPath(tl, P(C('#D8D0C0'), 18))
    c.drawLine(-120, -300, 60, -330, P(C(GOLD), 12)); c.drawLine(-60, -340, -60, -190, P(C('#C62828'), 14))
    c.restore()

def chariot(c, x, gy, s=1.0, t=0.0, figures=True, emblem='hanuman', glowa=0.0, fs=1.0):
    """Arjun's chariot, side view facing left: 2 white horses, Krishna as charioteer in front, Arjun behind, Kapidhwaj flag."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    if glowa > 0: glow(c, 0, -500, 700, '#FFF3B0', glowa)
    flag(c, 230, -1240, 300 * fs, 230 * fs, t, emblem, 1.0)
    horse(c, -620, 0, 0.95, t, 0.0); horse(c, -520, 0, 0.95, t, 1.7)
    c.drawLine(-200, -250, -560, -330, P(C('#6D4C2A'), 14))
    if figures:
        prince(c, 120, -170, 0.5, t, skin='#F2C9A0', dhoti='#B71C1C', sash='#FFB300', kneel=True, namaste=True, look=-1)
        krishna(c, -130, -150, 0.5, t, arms='bless', aura=0.6, look=1, facing=-1)
    bd = skia.Path(); bd.moveTo(-230, -420); bd.lineTo(270, -420); bd.lineTo(270, -170); bd.lineTo(-170, -170); bd.quadTo(-260, -260, -230, -420); bd.close()
    c.drawPath(bd, P(C('#8A1E1E'))); c.drawPath(bd, P(C(GOLD), 10))
    for k in range(5): c.drawCircle(-140 + k * 95, -295, 18, P(C(GOLD)))
    wheel(c, 80, -170, 170, t)
    c.restore()

def old_king(c, x, gy, s=1.0, t=0.0, talk=False):
    """Dhritarashtra: old blind king on a golden throne, white hair + beard, eyes closed, maroon robes, crown."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-210, -1080, 210, -40), 60, 60), P(C(GOLD)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-175, -1040, 175, -60), 50, 50), P(C('#7A1E2A')))
    c.drawRect(skia.Rect(-240, -360, 240, -300), P(C(GOLD))); c.drawRect(skia.Rect(-240, -300, 240, 0), P(C('#5A1420')))
    lg = skia.Path(); lg.moveTo(-180, -440); lg.quadTo(0, -470, 180, -440); lg.lineTo(190, -300); lg.lineTo(-190, -300); lg.close(); c.drawPath(lg, P(C('#4A1A5A')))
    tor = skia.Path(); tor.moveTo(-110, -650); tor.quadTo(0, -675, 110, -650); tor.lineTo(100, -430); tor.lineTo(-100, -430); tor.close(); c.drawPath(tor, P(C('#4A1A5A')))
    c.drawLine(-100, -640, 90, -450, P(C(GOLD), 14))
    for sx in (-1, 1): arm(c, '#E2B48A', sx * 100, -620, sx * 170, -440, w=30, band=GOLD)
    c.drawRect(skia.Rect(-24, -700, 24, -650), P(C('#E2B48A')))
    cy = -760
    for sx in (-1, 1): c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(min(sx * 60, sx * 100), cy - 40, max(sx * 60, sx * 100), cy + 120), 18, 18), P(C('#EDEDED')))
    calm_face(c, 0, cy, 74, '#E2B48A', 'sad', False, t, 0, tilak='#D50000', closed=True, mouth_on=False)
    bd = skia.Path(); bd.moveTo(-62, cy + 20); bd.quadTo(0, cy + 170, 62, cy + 20); bd.quadTo(0, cy + 60, -62, cy + 20); c.drawPath(bd, P(C('#F2F2F2')))
    hp = skia.Path(); hp.moveTo(-76, cy - 5); hp.quadTo(-78, cy - 90, 0, cy - 84); hp.quadTo(78, cy - 90, 76, cy - 5); hp.quadTo(40, cy - 62, 0, cy - 56); hp.quadTo(-40, cy - 62, -76, cy - 5); c.drawPath(hp, P(C('#EDEDED')))
    crown(c, cy - 20, 66, 110)
    c.restore()

def sanjay(c, x, gy, s=1.0, t=0.0, talk=False, eyeglow=1.0):
    """Sanjay: charioteer-minister, white dhoti, blue angavastra, turban; eyes glow with Vyas ji's divine sight."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -700
    if eyeglow > 0: glow(c, 0, cy - 10, 220, '#FFF3B0', 0.6 * eyeglow)
    dh = skia.Path(); dh.moveTo(-85, -430); dh.lineTo(85, -430); dh.lineTo(105, -30); dh.lineTo(-105, -30); dh.close(); c.drawPath(dh, P(C('#F4F1EA')))
    c.drawRect(skia.Rect(-105, -50, 105, -30), P(C('#1E5BD8')))
    for sx in (-1, 1): c.drawOval(skia.Rect(sx * 45 - 30, -34, sx * 45 + 30, 0), P(C('#D9A57A')))
    tor = skia.Path(); tor.moveTo(-95, -620); tor.quadTo(0, -640, 95, -620); tor.lineTo(82, -420); tor.lineTo(-82, -420); tor.close(); c.drawPath(tor, P(C('#D9A57A')))
    sh = skia.Path(); sh.moveTo(-95, -620); sh.lineTo(-50, -625); sh.lineTo(82, -440); sh.lineTo(40, -430); sh.close(); c.drawPath(sh, P(C('#1E5BD8')))
    c.drawRect(skia.Rect(-88, -440, 88, -410), P(C(GOLD)))
    arm(c, '#D9A57A', -90, -600, -120, -430, w=28)
    arm(c, '#D9A57A', 90, -600, 190, -640, w=28)   # hand gestures as he narrates
    c.drawRect(skia.Rect(-22, -660, 22, -615), P(C('#D9A57A')))
    calm_face(c, 0, cy, 70, '#D9A57A', 'calm', talk, t, -0.8, tilak='#D50000')
    for ex in (-25, 25): glow(c, ex, cy - 7, 30, '#FFF59D', 0.9 * eyeglow)
    tb = skia.Path(); tb.moveTo(-78, cy - 20); tb.quadTo(-80, cy - 110, 0, cy - 112); tb.quadTo(80, cy - 110, 78, cy - 20); tb.close(); c.drawPath(tb, P(C('#F2F2F2')))
    c.drawLine(-76, cy - 40, 76, cy - 70, P(C(GOLD), 8)); c.drawCircle(0, cy - 90, 12, P(C('#1E88E5')))
    c.restore()

def soundwaves(c, x0, y0, x1, y1, t, n=4, col='#FFE7A8', a=0.8):
    """glowing ripples travelling from (x0,y0) to (x1,y1) = the words of the Gita reaching a listener."""
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for k in range(n):
        q = (t * 0.7 + k / n) % 1.0
        x = lerp(x0, x1, q); y = lerp(y0, y1, q)
        c.save(); c.translate(x, y); c.rotate(ang)
        c.drawArc(skia.Rect(-40, -70, 40, 70), -60, 120, False, P(C(col, int(255 * a * math.sin(math.pi * q))), 8))
        c.restore()
        _sp(c, x, y - 30, 10, a * math.sin(math.pi * q))

def shlok_glow(c, t, x0, y0, x1, y1, n=10):
    for k in range(n):
        q = (t * 0.6 + k / n) % 1.0
        x = lerp(x0, x1, q) + 25 * math.sin(k * 2 + t * 3); y = lerp(y0, y1, q) - 80 * math.sin(math.pi * q)
        glow(c, x, y, 28, '#FFF3B0', 0.9 * math.sin(math.pi * q)); c.drawCircle(x, y, 5, P(C('#FFFFFF', int(230 * math.sin(math.pi * q)))))

# ---------- scenes ----------
# ================= story 33: Kirat-Arjun (Mahabharat, Van Parva, Kairata Parva) =================
from sart import shiv, SKIN as SHIV_SKIN

PEAKS = [(-80, 1060, 260, 700, 520), (260, 1060, 600, 560, 900), (640, 1060, 980, 640, 1180)]
def himalaya_bg(c, t, mood='dusk'):
    """Indrakeel parvat: indigo sky melting into saffron, snowy peaks with gold rims, pine forest, mist."""
    if mood == 'divine':
        grad_bg(c, '#1A1458', '#5A3AA0', '#FFD08A', 1250); glow(c, 540, 700, 900, '#FFF3B0', 0.4)
    else:
        grad_bg(c, '#140C3A', '#5A2450', '#E07A32', 1250); glow(c, 540, 1100, 650, '#FFC070', 0.45)
    twinkle(c, t, 0.6, 500)
    for (x0, by, x1, px, py) in PEAKS:
        pk = skia.Path(); pk.moveTo(x0, by); pk.lineTo((x0 + x1) / 2, py - 0); pk.lineTo(x1, by); pk.close()
        c.drawPath(pk, P(C('#8E9AC8'))); c.drawPath(pk, P(C('#FFD98A', 140), 5))
        mx = (x0 + x1) / 2; sn = skia.Path(); sn.moveTo(mx - 70, py + 110); sn.lineTo(mx, py); sn.lineTo(mx + 70, py + 110)
        sn.lineTo(mx + 30, py + 85); sn.lineTo(mx, py + 120); sn.lineTo(mx - 30, py + 85); sn.close(); c.drawPath(sn, P(C('#FFFFFF')))
    for i in range(16):   # pines
        rr = random.Random(i * 11 + 2); x = rr.uniform(-40, W + 40); d = rr.uniform(0.5, 1.0); h = 260 * d + 120
        col = C('#12241E', int(150 + 105 * d)); base = 1250 - 40 * d
        tr = skia.Path(); tr.moveTo(x, base - h); tr.lineTo(x - 70 * d, base); tr.lineTo(x + 70 * d, base); tr.close(); c.drawPath(tr, P(col))
    c.drawRect(skia.Rect(0, 1230, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1230), skia.Point(0, H)], [C('#4A3A2A'), C('#120A06')])))
    mist(c, t, 1150, 0.22)

def boar(c, x, y, s=1.0, t=0.0, leap=0.0, facing=-1, a=1.0):
    """the asura Muka as a big dark wild boar (glowing red eye), facing left by default; leap = 0..1 legs stretched."""
    if a <= 0.01: return
    c.saveLayerAlpha(None, int(255 * clamp(a)))
    c.save(); c.translate(x, y); c.scale(s * -facing, s); c.rotate(-8 * leap)
    glow(c, 0, 0, 360, '#FF5A2A', 0.32)
    fur = C('#6A4A3E'); dark = C('#1E1412')
    lg = P(dark, 34)
    sw = math.sin(t * 14) * 18 * (1 - leap)
    for (lx, dx) in ((-120, -1), (-60, 1), (110, -1), (160, 1)):
        ang = (dx * sw) + (40 * leap if lx < 0 else -40 * leap)
        c.save(); c.translate(lx, 60); c.rotate(ang); c.drawLine(0, 0, 0, 120, lg); c.drawOval(skia.Rect(-20, 110, 20, 135), P(C('#120A08'))); c.restore()
    c.drawOval(skia.Rect(-220, -100, 190, 110), P(fur))
    for k in range(12):   # bristle ridge
        bx = -170 + k * 30; c.drawLine(bx, -90 + abs(k - 5) * 3, bx - 12, -135 + abs(k - 5) * 4, P(dark, 9))
    hd = skia.Path(); hd.moveTo(-150, -70); hd.quadTo(-280, -60, -330, 20); hd.lineTo(-320, 60); hd.quadTo(-240, 80, -150, 70); hd.close()
    c.drawPath(hd, P(fur))
    c.drawOval(skia.Rect(-352, 10, -312, 66), P(C('#5A3A36')))           # snout
    for k in (-1, 1): c.drawCircle(-332, 30 + k * 10, 4, P(dark))
    tk = skia.Path(); tk.moveTo(-300, 52); tk.quadTo(-330, 10, -310, -12); tk.quadTo(-312, 18, -288, 50); tk.close()
    c.drawPath(tk, P(C('#F5F0E0')))
    c.drawCircle(-235, -15, 11, P(C('#FF3D00'))); glow(c, -235, -15, 34, '#FF5A2A', 0.8)
    ear = skia.Path(); ear.moveTo(-180, -70); ear.lineTo(-160, -140); ear.lineTo(-130, -70); ear.close(); c.drawPath(ear, P(dark))
    tl_ = skia.Path(); tl_.moveTo(185, -10); tl_.quadTo(230, -40 + math.sin(t * 9) * 12, 215, -70); c.drawPath(tl_, P(dark, 8))
    c.restore(); c.restore()

def hunter_bow(c, x, gy, s, t, pull=0.0, glowa=0.0):
    """Kirat's bow in Shiv ji's left hand (viewer's left of him), facing left toward Arjun."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    if glowa > 0: glow(c, -200, -560, 260, '#9FD3FF', glowa)
    bp = skia.Path(); bp.moveTo(-170, -930); bp.quadTo(-300, -560, -170, -190)
    c.drawPath(bp, P(C('#5D3A1A'), 18))
    hx = -170 + 150 * pull
    c.drawLine(-170, -930, hx, -560, P(C('#F5E6C8'), 3)); c.drawLine(hx, -560, -170, -190, P(C('#F5E6C8'), 3))
    c.restore()

def kirat(c, x, gy, s=1.0, t=0.0, disguise=1.0, bow=True, pull=0.0, aura=0.0, hands='down', bowglow=0.0, garland=0.0):
    """Shiv ji as the Kirat (hunter): jata, ash skin, tiger skin, a leaf-and-feather band and a bow while disguised;
    disguise -> 0 shows his moon and trishul (true form)."""
    if bow: hunter_bow(c, x, gy, s, t, pull, bowglow)
    shiv(c, x, gy, s, t + 1.5, hands=hands, aura=aura, moon_a=1 - disguise)
    if disguise > 0.01:   # hunter's band of leaves + a feather on the jata
        c.save(); c.translate(x, gy); c.scale(s, s)
        al = int(255 * disguise); cy = -900
        for k in range(7):
            lx = -60 + k * 20
            lf = skia.Path(); lf.addOval(skia.Rect(lx - 12, cy - 128, lx + 12, cy - 88)); c.drawPath(lf, P(C('#2E7D32', al)))
        c.save(); c.translate(52, cy - 120); c.rotate(25)
        c.drawOval(skia.Rect(-14, -110, 14, 0), P(C('#C62828', al))); c.drawLine(0, 0, 0, -110, P(C('#3E2723', al), 3))
        c.restore(); c.restore()
    if garland > 0: mala_ring(c, x, gy - 1000 * s, 120 * s, s, garland)

def mala_ring(c, x, y, rx, s=1.0, a=1.0, ry=None):
    """a marigold garland seen as a ring (orange and yellow flowers) with a soft glow."""
    if a <= 0.01: return
    ry = ry or rx * 0.32
    glow(c, x, y, rx * 1.6, '#FFD54F', 0.5 * a)
    for k in range(22):
        ang = 2 * math.pi * k / 22
        col = '#FF8F00' if k % 2 else '#FFC400'
        c.drawCircle(x + math.cos(ang) * rx, y + math.sin(ang) * ry, 17 * s + 5, P(C(col, int(255 * clamp(a)))))

def shivling(c, x, y, s=1.0, t=0.0, a=1.0):
    """small clay shivling Arjun made (on a stone), tripund on it, a diya beside it."""
    c.save(); c.translate(x, y); c.scale(s, s)
    glow(c, 0, -80, 220, '#FFE7A8', 0.35)
    c.drawOval(skia.Rect(-150, -40, 150, 30), P(C('#6D4C3A')))
    yo = skia.Path(); yo.moveTo(-120, -40); yo.lineTo(170, -40); yo.lineTo(190, -15); yo.lineTo(120, 0); yo.lineTo(-120, 0); yo.close()
    c.drawPath(yo, P(C('#8D6E52')))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-60, -200, 60, -30), 60, 60), P(C('#8D6E52')))
    for i in range(3): c.drawLine(-42, -150 + i * 14, 42, -150 + i * 14, P(C('#F5F5F5'), 6))
    c.drawCircle(0, -112, 7, P(C('#C62828')))
    c.drawOval(skia.Rect(200, -20, 260, 10), P(C('#A0522D')))
    fl = 1 + 0.15 * math.sin(t * 13); glow(c, 230, -40, 60, '#FFB300', 0.7)
    c.drawOval(skia.Rect(222, -20 - 36 * fl, 238, -18), P(C('#FFD54F')))
    c.restore()

def arjun(c, x, gy, s=1.0, t=0.0, facing=1, draw_=0.0, kneel=False, namaste=False, bow=True, mood='calm', look=0.0, bless=False):
    """Arjun = prince (crown, yellow dhoti, red angavastra). facing=1 looks right (mirrored). draw_ = bow drawn with an arrow."""
    c.save(); c.translate(x, 0); c.scale(-facing, 1)
    prince(c, 0, gy, s, t, skin='#E8B98A', dhoti='#FFB300', sash='#B71C1C', kneel=kneel, namaste=namaste, bow=bow, mood=mood, look=look, bless=bless)
    if draw_ > 0 and bow:
        c.save(); c.translate(0, gy); c.scale(s, s)
        hx = -150 + 170 * draw_
        c.drawLine(-150, -900, hx, -560, P(C('#F5E6C8'), 4)); c.drawLine(hx, -560, -150, -150, P(C('#F5E6C8'), 4))
        c.drawLine(95, -605, hx + 10, -560, P(C('#E8B98A'), 30)); c.drawCircle(hx + 6, -560, 22, P(C('#E8B98A')))
        c.restore()
    c.restore()

def quiver(c, x, y, s=1.0, n=6, rot=-20):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    for k in range(n):
        fx = -24 + k * 10; c.drawLine(fx, -40, fx, -140, P(C('#6D4C2A'), 5))
        fp = skia.Path(); fp.moveTo(fx, -140); fp.lineTo(fx - 9, -170); fp.lineTo(fx + 9, -170); fp.close(); c.drawPath(fp, P(C('#C62828')))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-40, -60, 40, 140), 18, 18), P(C('#5D3A1A')))
    c.drawRect(skia.Rect(-40, -30, 40, -14), P(C(GOLD))); c.drawRect(skia.Rect(-40, 100, 40, 116), P(C(GOLD)))
    c.restore()

def poof(c, x, y, q, r=260):
    """the asura's boar body vanishing in a puff of dark-violet smoke with sparks (non-graphic)."""
    if q <= 0 or q >= 1: return
    for k in range(9):
        ang = k * 2 * math.pi / 9 + 0.4; d = r * ease(q)
        glow(c, x + math.cos(ang) * d * 0.7, y + math.sin(ang) * d * 0.5, 160 * (0.6 + q), '#5A3A7A', 0.7 * (1 - q))
    for k in range(10):
        ang = k * 2 * math.pi / 10; d = r * 1.3 * q
        sparkle(c, x + math.cos(ang) * d, y + math.sin(ang) * d * 0.7, 18, 1 - q)

HOOK_FLY = 1.1   # seconds an arrow takes to cross in the hook loop
def hook_scene(c, t):
    """v4 HOOK: the boar mid-leap in the middle, Arjun (left) and the Kirat (right) both loosing arrows at it; the two
    arrows already in flight, closing in from both sides (looping every HOOK_FLY s, so motion is visible from frame 1)."""
    himalaya_bg(c, t)
    light_rays(c, 540, 820, t * 2, 0.35, col='#FFE7A0')
    q = (t % HOOK_FLY) / HOOK_FLY
    by = 640 + 25 * math.sin(t * 3)
    arjun(c, 150, 1420, 0.88, t, facing=1, draw_=0.9, mood='calm', look=1)
    kirat(c, 935, 1420, 0.8, t, pull=0.9, aura=0.25)
    boar(c, 545, by, 0.68, t, leap=0.8)
    for sx, x0 in ((1, 330), (-1, 330)):   # two arrows rising toward the boar from both bows
        ang = -38
        px = lerp(x0, x0 + 90, q); py = lerp(905, 905 - 90 * math.tan(math.radians(38)), q)
        c.save()
        if sx < 0: c.translate(W, 0); c.scale(-1, 1)
        arrow(c, px, py, ang, 0.75, 1, 0.55); c.restore()
    dust(c, t, 1150, 1300, 0.35)

def hook_title(c, t, a=1.0):
    """v4: ONE line, fully visible on frame 1; the voice says the same words first."""
    draw_img(c, T('h1', 'शिव जी से युद्ध?', 104, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=12), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'
    if cover:
        c.save(); c.translate(0, -230)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((770, 210), (310, 210)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((1000, 430), (80, 520)))

def s_suar(c, t, Tt, L):
    """the boar charges from the right; both arrows strike it at the same instant; it vanishes in smoke; both archers stare."""
    himalaya_bg(c, t)
    hit = 1.5
    bx = lerp(820, 560, ease(t / hit))
    if t < hit:
        boar(c, bx, 1080, 0.8, t, leap=0.2)
        q = clamp((t - 0.9) / (hit - 0.9))
        if q > 0:
            arrow(c, lerp(260, bx - 260, q), 1060, 0, 0.75, 1, 0.5)
            c.save(); c.translate(W, 0); c.scale(-1, 1); arrow(c, lerp(260, W - bx - 230, q), 1060, 0, 0.75, 1, 0.5); c.restore()
    else:
        poof(c, 560, 1080, (t - hit) / 0.8)
        for sx in (-1, 1):
            c.save(); c.translate(560, 1080); c.scale(sx, 1); arrow(c, -40, 0, 0, 0.75, clamp(1 - (t - hit) / 0.8), 0.6); c.restore()
    arjun(c, 150, 1420, 0.78, t, facing=1, draw_=0.9 if t < 0.9 else 0.0, look=1)
    kirat(c, 935, 1420, 0.7, t, pull=0.9 if t < 0.9 else 0.0)
    if t > hit:
        qmarks(c, t, hit + 0.2, pos=((560, 640), (560, 640)))
    label(c, 'l_su', 'किसका शिकार?', t, 120, fill=(255, 236, 200, 255), stroke=(110, 30, 0, 255), y=200)

def s_yuddh(c, t, Tt, L):
    """Arjun fires arrow after arrow at the hunter; each one stops at a blue glow and falls; the quiver is empty;
    then the Gandiv flies out of Arjun's hands to the hunter."""
    himalaya_bg(c, t, 'dusk')
    tb = Tt * 0.55   # bow snatched
    kirat(c, 840, 1420, 0.8, t, pull=0.0, aura=0.35, bowglow=0.3)
    glow(c, 700, 900, 260, '#9FD3FF', 0.35 + 0.15 * math.sin(t * 8))
    if t < tb:
        arjun(c, 230, 1420, 0.86, t, facing=1, draw_=0.5 + 0.5 * abs(math.sin(t * 5)), look=1, mood='angry' if False else 'calm')
        for k in range(4):
            q = ((t * 1.6 + k / 4) % 1.0)
            if q < 0.7:
                arrow(c, lerp(380, 690, q / 0.7), 1000 - 40 * k % 80, 0, 0.7, 1, 0.4)
            else:
                ff = (q - 0.7) / 0.3
                arrow(c, 690, 1000 - 40 * k % 80 + 260 * ff * ff, 60 + 100 * ff, 0.7, 1 - ff, 0.0)
        quiver(c, 70, 1060, 0.8, n=max(0, 6 - int(t * 2.5)))
    else:
        q = ease((t - tb) / 0.6)
        arjun(c, 230, 1420, 0.86, t, facing=1, bow=False, look=1)
        c.save(); c.translate(lerp(170, 660, q), lerp(950, 860, q) - 120 * math.sin(math.pi * q)); c.rotate(-200 * q)
        bp = skia.Path(); bp.moveTo(0, -250); bp.quadTo(-80, 0, 0, 250); c.drawPath(bp, P(C('#8D5A1C'), 16)); c.drawLine(0, -250, 0, 250, P(C('#F5E6C8'), 3))
        glow(c, -20, 0, 160, '#FFE7A8', 0.4); c.restore()
        quiver(c, 70, 1060, 0.8, n=0)
    label(c, 'l_y' if t < tb else 'l_y2', 'तीर बेकार!' if t < tb else 'गांडीव छिना!', t if t < tb else t - tb, 130, fill=(255, 220, 160, 255), stroke=(120, 30, 0, 255), y=200)

def s_mala(c, t, Tt, L):
    """Arjun kneels before a clay shivling and offers a marigold garland; it fades from the linga and appears, glowing,
    on the hunter's jata on the right; the hunter's aura grows."""
    himalaya_bg(c, t, 'dusk')
    tg = L[0][0] + (L[0][1] - L[0][0]) * 0.55   # garland moves
    q = ease((t - tg) / 0.5)
    shivling(c, 420, 1230, 0.85, t)
    arjun(c, 175, 1420, 0.72, t, facing=1, kneel=True, namaste=(t > 1.0), bow=False, look=1)
    if t < 1.0:   # carrying the garland to the linga
        u = ease(t / 1.0); mala_ring(c, lerp(260, 420, u), lerp(1040, 1110, u), 75, 0.7, 1.0)
    else:
        mala_ring(c, 420, 1110, 75, 0.7, 1 - q)
    kirat(c, 850, 1420, 0.78, t, bow=True, aura=0.3 + 0.7 * q, garland=q)
    if q > 0:
        for k in range(8):   # sparks travelling from the linga to the hunter's head
            u = (q + k / 8) % 1.0
            sparkle(c, lerp(420, 850, u), lerp(1060, 640, u) - 120 * math.sin(math.pi * u), 14, (1 - u) * (1 - clamp((t - tg - 1.2) / 0.5)))
    label(c, 'l_m', 'माला!', t, 150, fill=(255, 214, 64, 255), stroke=(120, 30, 0, 255), y=200)

def s_astra(c, t, Tt, L):
    """REVEAL close-up: the hunter IS Mahadev - Shiv ji in his true form (moon, trishul, damru, aura), head and
    shoulders filling the upper half, blessing; a glowing Pashupatastra floats down to the kneeling Arjun."""
    himalaya_bg(c, t, 'divine')
    light_rays(c, 540, 700, t, 0.65, col='#FFF3B0')
    d = clamp(1 - t / 0.4)
    kirat(c, 560, 2380 + 6 * math.sin(t * 2), 1.85, t, disguise=d, bow=False, hands='rest', aura=0.9, garland=1.0)
    arjun(c, 175, 1430, 0.6, t, facing=1, kneel=True, namaste=True, bow=False, look=1)
    ta = Tt * 0.5
    if t > ta:
        u = ease((t - ta) / 0.9)
        c.save(); c.translate(lerp(360, 250, u), lerp(1000, 1060, u)); c.rotate(-90)
        glow(c, 0, 0, 220, '#9FE8FF', 0.8); arrow(c, 140, 0, 0, 1.0, 1, 0.9); c.restore()
    label(c, 'l_a', 'महादेव!', t, 150, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh over a calm, blessing Shiv ji (no long text card)."""
    himalaya_bg(c, t, 'divine')
    light_rays(c, 540, 1000, t, 0.5, col='#FFFFFF')
    shiv(c, 540, 1760, 0.95, t + 1.5, hands='rest', aura=0.7)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#1E5BD8'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(30, 80, 190, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
    if L:
        a = ease((t - L[-1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[-1][2], 68, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 380, a)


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

FN = dict(hook=s_hook, suar=s_suar, yuddh=s_yuddh, mala=s_mala, astra=s_astra, lesson=s_lesson, outro=s_outro)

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
        sheet = Image.new('RGB', (270 * 6, 480 * 4))
        for i, im in enumerate(ims): sheet.paste(im, ((i % 6) * 270, (i // 6) * 480))
        sheet.save('sheet.jpg', quality=85); print('total', sum(x[1] for x in tl))
    else:
        which = sys.argv[2:] or [s for s, _, _ in tl]
        for i, (sid, Tt, L) in enumerate(tl):
            if sid in which: print(sid, render_scene(i, sid, Tt, L), flush=True)
