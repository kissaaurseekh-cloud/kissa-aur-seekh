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
        tail = {'lesson': 0.4, 'kachhua': 0.3, 'dhwaja': 0.3, 'hook': 0.06}.get(sid, 0.12)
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
def hanuman(c, x, gy, s=1.0, t=0.0, aura=0.0, talk=False, look=(0, 0), arms='bless', blink_off=2.0, walk=0.0, facing=1, dhoti='#D32F2F', ang='#FFB300', eyes='open'):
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
    monkey_face(c, 0, -1030, 115, HFUR, HFACE, eyes, (look[0] * facing, look[1]), talk, t, blink_off=blink_off)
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
# ================= story 35: Arjun's bridge of arrows (lok katha, Anand Ramayan / folk tradition) =================
from hart import man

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

HZ = 860   # horizon
def sea_bg(c, t, mood='dusk', hz=HZ):
    """Rameshwaram at sunset: indigo -> saffron sky, sun on the horizon, the old Ram setu stones fading towards it,
    deep blue sea with a golden sun path and moving wave lines."""
    if mood == 'divine':
        grad_bg(c, '#140F4A', '#6A3A9A', '#FFCF8A', hz); glow(c, 540, hz - 200, 800, '#FFF3B0', 0.35)
    else:
        grad_bg(c, '#1A1450', '#B8452A', '#FFB35C', hz)
    twinkle(c, t, 0.4, 380)
    c.save(); c.clipRect(skia.Rect(0, 0, W, hz))
    glow(c, 540, hz - 10, 480, '#FFB04A', 0.55); c.drawCircle(540, hz + 30, 125, P(C('#FFC861')))
    c.restore()
    c.drawRect(skia.Rect(0, hz, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, hz), skia.Point(0, H)], [C('#3A4A9A'), C('#0C1236')])))
    for i in range(16):   # sun path glitter
        rr = random.Random(i * 5 + 2); y = hz + 8 + (i ** 1.5) * 9
        w = 40 + i * 12; x = 540 + math.sin(t * 2 + i) * 18
        c.drawLine(x - w / 2, y, x + w / 2, y, P(C('#FFD08A', int(170 - i * 8)), 4 + i * 0.3))
    for k in range(9):   # Ram setu stones receding to the horizon (right)
        u = k / 8; x = lerp(1010, 640, u); y = lerp(hz + 210, hz + 6, u); s = lerp(1.0, 0.25, u)
        c.drawOval(skia.Rect(x - 50 * s, y - 14 * s, x + 50 * s, y + 10 * s), P(C('#5A4A5A')))
    for row in range(8):
        yy = hz + 40 + row * (34 + row * 14)
        amp = 5 + row * 2.5
        path = skia.Path(); path.moveTo(0, yy)
        for x in range(0, W + 40, 40): path.lineTo(x, yy + math.sin(x / 70 + t * 2 + row) * amp)
        c.drawPath(path, P(C('#FFFFFF', 45 - row * 4), 4))

def shore(c, x1, y, t=0.0):
    """rocky sand shore on the left, top at y, reaching x1."""
    p = skia.Path(); p.moveTo(-20, y - 30); p.quadTo(x1 * 0.5, y - 50, x1, y + 10); p.quadTo(x1 + 40, y + 120, x1 - 40, H); p.lineTo(-20, H); p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, y - 40), skia.Point(0, H)], [C('#B07A4A'), C('#3A2414')])))
    c.drawOval(skia.Rect(x1 - 90, y - 10, x1 + 60, y + 50), P(C('#6A4A3A')))
    for k in range(3):   # foam at the waterline
        q = (t * 0.6 + k / 3) % 1
        c.drawArc(skia.Rect(x1 - 60 - 40 * q, y + 20, x1 + 60 + 40 * q, y + 90), -40, 120, False, P(C('#FFFFFF', int(150 * (1 - q))), 5))

def barrow(c, x, y, ang, s=1.0, a=1.0):
    """a bold bridge arrow (light wood shaft with dark outline, steel head, red-gold fletching), tip at (x, y)."""
    if a <= 0: return
    al = int(255 * clamp(a))
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    c.drawLine(-270, 0, -20, 0, P(C('#3A2410', al), 17)); c.drawLine(-268, 0, -22, 0, P(C('#E0B070', al), 10))
    hd = skia.Path(); hd.moveTo(6, 0); hd.lineTo(-44, -20); hd.lineTo(-34, 0); hd.lineTo(-44, 20); hd.close()
    c.drawPath(hd, P(C('#DDE6EE', al))); c.drawPath(hd, P(C('#3A2410', al), 3))
    for k in (-1, 1):
        f = skia.Path(); f.moveTo(-235, 0); f.lineTo(-285, k * 28); f.lineTo(-258, k * 28); f.lineTo(-208, 0); f.close()
        c.drawPath(f, P(C('#D32F2F', al))); c.drawPath(f, P(C('#FFC107', al), 3))
    c.restore()

def bridge(c, x0, x1, y, t=0.0, n=None, gap=None, sag=0.0, sagx=540, s=0.8, held=0.0):
    """Arjun's bridge of arrows: two crossing layers of arrows lying on the water from x0 to x1 at height y.
    n = how many arrows are already laid (from the left); gap = (gx0, gx1) a broken stretch with no arrows;
    sag = downward bend around sagx; held = golden-blue glow under it (Krishna holding it)."""
    step = 70; i = 0; x = x0
    if held > 0:
        glow(c, (x0 + x1) / 2, y + 40, (x1 - x0) * 0.6, '#7FB2FF', 0.35 * held)
    pts = []
    while x < x1:
        pts.append(x); x += step
    for layer in (0, 1):
        for k, xx in enumerate(pts):
            if n is not None and k >= n: break
            if gap and gap[0] < xx < gap[1]: continue
            d = sag * math.exp(-((xx - sagx) / 230) ** 2)
            ang = 8 if (k + layer) % 2 else -8
            barrow(c, xx + 150 * s, y + d + (8 if layer else -8) + 3 * math.sin(t * 2 + k), ang, s, 1.0)
    if n is None or n > 0:
        last = pts[min(len(pts), n if n is not None else len(pts)) - 1]
        c.drawLine(x0, y + 30, last + 120, y + 30, P(C('#FFFFFF', 90), 4))   # a little foam line under the bridge

def flying_arrows(c, t, cx, cy, period=0.9, n=5, seed=3, a=1.0, spread=1.0):
    """arrows snapping out of the bridge near (cx, cy): each flies up and out, spinning, then falls (loops)."""
    for i in range(n):
        ph = t / period + i / n; cyc = int(math.floor(ph)); q = ph - cyc
        rr = random.Random(seed * 101 + cyc * 7 + i)
        vx = rr.uniform(-520, 520) * spread; vy = rr.uniform(-900, -600)
        x = cx + rr.uniform(-60, 60) + vx * q * 0.9; y = cy + vy * q + 1300 * q * q
        barrow(c, x, y, rr.uniform(0, 360) + q * rr.choice((-1, 1)) * 540, 0.75, a * clamp((1 - q) / 0.25))

def splash(c, t, x, y, period=0.9, a=1.0, big=1.0):
    """white water splash rising at (x, y), looping."""
    q = (t / period) % 1
    for k in range(12):
        ang = math.radians(200 + k * 140 / 11); d = (60 + 200 * q) * big
        px = x + math.cos(ang) * d; py = y + math.sin(ang) * d * 1.1 + 260 * q * q * big
        c.drawCircle(px, py, (16 - 8 * q) * big, P(C('#E8F4FF', int(230 * a * (1 - q)))))
    c.drawOval(skia.Rect(x - 160 * big * (0.5 + q), y - 18, x + 160 * big * (0.5 + q), y + 24), P(C('#FFFFFF', int(140 * a * (1 - q))), 6))

def kachhua(c, x, y, s=1.0, t=0.0, a=1.0, glowa=1.0):
    """the great tortoise under the sea holding the bridge on its shell (side view, facing left), soft blue-gold glow."""
    if a <= 0.01: return
    c.saveLayerAlpha(None, int(255 * clamp(a)))
    c.save(); c.translate(x, y); c.scale(s, s)
    if glowa > 0:
        glow(c, 0, 20, 560, '#7FB2FF', 0.55 * glowa); glow(c, 0, 0, 380, '#FFE7A8', 0.35 * glowa)
    sk = C('#7A9A6A'); dk = C('#3E5A3A')
    for (fx_, ph) in ((-200, 0), (190, 1.6)):   # flippers paddling slowly
        c.save(); c.translate(fx_, 90); c.rotate(25 * math.sin(t * 2.2 + ph))
        c.drawOval(skia.Rect(-55, -20, 55, 150), P(sk)); c.restore()
    hd = skia.Path(); hd.moveTo(-270, 40); hd.quadTo(-360, 0, -420, 30); hd.quadTo(-440, 80, -400, 100); hd.quadTo(-330, 110, -260, 100); hd.close()
    c.drawPath(hd, P(sk))
    c.drawCircle(-385, 50, 9, P(C('#1A1A0E'))); c.drawCircle(-382, 46, 3, P(C('#FFFFFF')))
    c.drawArc(skia.Rect(-425, 66, -385, 88), 10, 120, False, P(C('#2A3A1E'), 4))   # calm smile
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-300, 60, 300, 120), 40, 40), P(C('#C8B07A')))   # plastron
    sh = skia.Path(); sh.moveTo(-310, 80); sh.quadTo(-300, -170, 0, -175); sh.quadTo(300, -170, 310, 80); sh.close()
    c.drawPath(sh, P(C('#4E7A3E')))
    c.save(); c.clipPath(sh, skia.ClipOp.kIntersect, True)
    for (px, py, r) in ((0, -60, 80), (-170, -10, 70), (170, -10, 70), (-90, -130, 50), (90, -130, 50), (-260, 60, 50), (260, 60, 50)):
        hx = skia.Path()
        for k in range(6):
            ang = math.radians(30 + k * 60); fn = hx.moveTo if k == 0 else hx.lineTo
            fn(px + math.cos(ang) * r, py + math.sin(ang) * r * 0.8)
        hx.close(); c.drawPath(hx, P(C('#6E9A4E'))); c.drawPath(hx, P(C('#E0B44A'), 5))
    c.restore()
    c.drawPath(sh, P(C('#E0B44A'), 7))
    c.restore(); c.restore()

def underwater_bg(c, t, top=560):
    """cut-away below the surface: surface line at `top`, light shafts going down, bubbles."""
    grad_bg(c, '#1A1450', '#B8452A', '#FFB35C', top)
    c.drawRect(skia.Rect(0, top, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, top), skia.Point(0, H)], [C('#2A5AA8'), C('#081030')])))
    for k in range(5):   # light shafts
        x = 120 + k * 210 + 30 * math.sin(t + k)
        p = skia.Path(); p.moveTo(x - 30, top); p.lineTo(x + 30, top); p.lineTo(x + 140, H); p.lineTo(x + 20, H); p.close()
        c.drawPath(p, P(C('#BFE0FF', 26)))
    for k in range(14):   # bubbles
        rr = random.Random(k * 13 + 1); q = (t * rr.uniform(0.25, 0.5) + rr.uniform(0, 1)) % 1
        c.drawCircle(rr.uniform(40, W - 40) + 10 * math.sin(t * 3 + k), lerp(1500, top + 20, q), rr.uniform(5, 12), P(C('#DDF0FF', int(140 * math.sin(math.pi * q))), 3))
    wv = skia.Path(); wv.moveTo(0, top)
    for x in range(0, W + 40, 40): wv.lineTo(x, top + 6 * math.sin(x / 60 + t * 3))
    c.drawPath(wv, P(C('#FFFFFF', 120), 5))

# hook geometry (shared with the outro so the loop is seamless)
BY = 1200                    # bridge height in the hook
AX, AG, AS = 175, 1300, 0.78  # Arjun on the shore
# ================= story 36: Vishnu ji offers his eye, Sudarshan chakra (Shiv Puran, Kotirudra Samhita) =================
from sart import shiv, shiv_sil, asura, deva

def tail_fix(): pass

PILLARS = [90, 990]
def mandir_bg(c, t, mood='night'):
    """Kashi temple at night: indigo-maroon sky, golden glow behind the linga, two carved pillars, rows of diyas."""
    if mood == 'divine':
        grad_bg(c, '#1A1458', '#5A3AA0', '#FFD08A', 1300)
        glow(c, 700, 820, 900, '#FFF3B0', 0.5)
    else:
        grad_bg(c, '#120A30', '#4A1646', '#B4502E', 1300)
        twinkle(c, t, 0.7, 520)
        glow(c, 720, 900, 700, '#FFB060', 0.45)
    # floor
    c.drawRect(skia.Rect(0, 1280, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear(
        [skia.Point(0, 1280), skia.Point(0, H)], [C('#6A2E1E'), C('#1A0A08')])))
    c.drawLine(0, 1282, W, 1282, P(C('#E0B44A', 120), 5))
    for x in PILLARS:   # carved pillars
        c.drawRect(skia.Rect(x - 50, 380, x + 50, 1285), P(C('#3A1A22', 235)))
        for yy in range(420, 1260, 120):
            c.drawRect(skia.Rect(x - 58, yy, x + 58, yy + 18), P(C('#8A5A2A', 220)))
        c.drawRect(skia.Rect(x - 70, 360, x + 70, 395), P(C('#8A5A2A', 230)))
    for k in range(9):   # diyas along the floor line
        dx = 60 + k * 120; fl = 1 + 0.18 * math.sin(t * 11 + k * 1.7)
        glow(c, dx, 1300, 50, '#FFB300', 0.55)
        c.drawOval(skia.Rect(dx - 16, 1298, dx + 16, 1312), P(C('#C8742A')))
        f = skia.Path(); f.moveTo(dx - 6, 1300); f.quadTo(dx, 1300 - 30 * fl, dx + 6, 1300); f.close(); c.drawPath(f, P(C('#FFD54F')))

def big_linga(c, x, y, s=1.0, t=0.0, glowa=0.6, heap=0):
    """a large black-stone Shivling with tripund, bel leaves, two diyas, and `heap` lotuses stacked at its base."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if glowa > 0:
        for k in range(4): c.drawCircle(0, -140, 170 + k * 70, P(C('#FFE082', int(55 * glowa / (k + 1)))))
    c.drawRect(skia.Rect(-170, -30, 170, 30), P(C('#6D5A4A')))
    yo = skia.Path(); yo.addOval(skia.Rect(-150, -70, 150, 10)); c.drawPath(yo, P(C('#3E4A52')))
    spt = skia.Path(); spt.moveTo(130, -45); spt.lineTo(230, -30); spt.lineTo(225, -10); spt.lineTo(120, -15); spt.close(); c.drawPath(spt, P(C('#3E4A52')))
    li = skia.RRect.MakeRectXY(skia.Rect(-70, -260, 70, -40), 70, 70); c.drawRRect(li, P(C('#2E363C')))
    c.drawRRect(li, P(C('#9FC0D5', 150), 4))
    for i in range(3): c.drawLine(-50, -200 + i * 16, 50, -200 + i * 16, P(C('#F5F5F5'), 6))
    c.drawCircle(0, -150, 9, P(C('#C62828')))
    for bx, by in [(-30, -55), (0, -60), (30, -55)]:
        lf = skia.Path(); lf.addOval(skia.Rect(bx - 10, by - 22, bx + 10, by + 6)); c.drawPath(lf, P(C('#43A047')))
    c.restore()
    # lotus heap around the base (in scene coordinates)
    for k in range(heap):
        rr = random.Random(k * 17 + 3)
        lx = x + (rr.uniform(-150, 150)) * s; ly = y - (10 + rr.uniform(0, 40) + (k // 8) * 22) * s
        lotus(c, lx, ly, 0.55 * s)

def thali(c, x, y, s=1.0, n=5):
    """a gold puja plate with n lotuses (n may be 0 = empty plate)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawOval(skia.Rect(-120, -20, 120, 24), P(C('#B8860B')))
    c.drawOval(skia.Rect(-112, -26, 112, 14), P(C('#E0B44A')))
    c.drawOval(skia.Rect(-112, -26, 112, 14), P(C('#8A6410'), 4))
    c.restore()
    for k in range(n):
        lotus(c, x + (-60 + 30 * k) * s, y - 20 * s - (10 if k % 2 else 0) * s, 0.5 * s)

def light_lotus(c, x, y, s=1.0, t=0.0, a=1.0):
    """the 'kamal-nayan' eye shown only as a lotus of golden light (never graphic)."""
    if a <= 0.01: return
    glow(c, x, y, 160 * s, '#FFE082', 0.9 * a)
    glow(c, x, y, 70 * s, '#FFFFFF', 0.8 * a)
    c.saveLayerAlpha(None, int(255 * clamp(a)))
    lotus(c, x, y + 18 * s, 0.9 * s, glow=1.0, t=t)
    c.restore()
    for j in range(6):
        ang = j * math.pi / 3 + t * 2
        sparkle(c, x + math.cos(ang) * 110 * s, y + math.sin(ang) * 90 * s, 16 * s, a * (0.5 + 0.5 * math.sin(t * 7 + j)))

def flying_lotus(c, t, x0, y0, x1, y1, period=0.55, n=3, a=1.0, arc=260):
    for j in range(n):
        q = ((t / period) + j / n) % 1
        lx = lerp(x0, x1, q); ly = lerp(y0, y1, q) - arc * math.sin(math.pi * q)
        lotus(c, lx, ly, 0.5 + 0.1 * math.sin(math.pi * q), glow=0.3)

def counter(c, n, x, y, a=1.0, col=(255, 236, 200, 255)):
    draw_img(c, T(('cnt', n), f'{n}', 96, fill=col, stroke=(90, 30, 0, 255), sw=10), x, y, a)

# hook geometry (shared with the outro so the loop is seamless)
VX, VG, VS = 290, 1330, 0.78   # Vishnu ji standing left
LX, LY, LS = 770, 1300, 1.45   # the Shivling right
def hook_scene(c, t):
    """v4 HOOK: the moment itself - Vishnu ji before the great Shivling, lotuses flying from his thali onto it, and a
    golden lotus of light (his lotus-eye) rising from his face toward the linga; petals swirl."""
    mandir_bg(c, t)
    light_rays(c, LX, LY - 280, t * 2, 0.45, col='#FFE7A0')
    big_linga(c, LX, LY, LS, t, glowa=0.8 + 0.2 * math.sin(t * 5), heap=14)
    vishnu(c, VX, VG, VS, t, aura=0.5, chakra_on=False)
    thali(c, VX + 60, VG - 30, 0.9, 3)
    flying_lotus(c, t, VX + 80, VG - 60, LX - 40, LY - 120, 0.6, 3, arc=300)
    q = clamp(0.35 + t / 1.6)   # the light-lotus is already on its way on frame 1
    ex, ey = VX + 0, VG - 860 * VS
    light_lotus(c, lerp(ex + 60, LX, ease(q)), lerp(ey, LY - 430, ease(q)) - 90 * math.sin(math.pi * q), 1.25, t, 1.0)
    petals(c, t, 0.6, seed=4, n=16)

def hook_title(c, t, a=1.0):
    """v4: ONE line, fully visible on frame 1; the voice says the same words first."""
    draw_img(c, T('h1', 'अपनी आँख चढ़ाई?', 104, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=12), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'
    if cover:
        c.save(); c.translate(0, -230)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((560, 300), (560, 300)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((980, 480), (110, 480)))

def s_pran(c, t, Tt, L):
    """the vow: Vishnu ji offers lotus after lotus to the linga, a counter runs up toward 1000."""
    mandir_bg(c, t)
    u = clamp(t / (Tt * 0.95))
    big_linga(c, LX, LY, LS, t, glowa=0.5, heap=int(3 + 14 * u))
    vishnu(c, VX, VG, VS, t, aura=0.35, chakra_on=False)
    thali(c, VX + 60, VG - 30, 0.9, 5)
    flying_lotus(c, t, VX + 80, VG - 60, LX - 40, LY - 120, 0.45, 2, arc=280)
    label(c, 'l_pr', 'हज़ार कमल!', t, 130, fill=(255, 220, 235, 255), stroke=(140, 20, 80, 255), y=200)
    counter(c, int(1 + 997 * ease(u)), W / 2, 360)

def s_kami(c, t, Tt, L):
    """the test: Shiv ji's glow appears above the linga and one lotus lifts off the plate and vanishes in sparkles;
    Vishnu ji's plate is empty - 999."""
    mandir_bg(c, t)
    d0 = L[0][1] - L[0][0]
    tv = L[0][0] + d0 * 0.45
    big_linga(c, LX, LY, LS, t, glowa=0.6, heap=17)
    shiv_sil(c, LX, LY - 330, 0.55, t, a=0.55 + 0.15 * math.sin(t * 4), glow='#CFE8FF')
    vishnu(c, VX, VG, VS, t, aura=0.3, chakra_on=False, look=(1, 0))
    thali(c, VX + 60, VG - 30, 0.9, 0)
    if t < tv + 0.5:
        q = clamp((t - 0.1) / (tv + 0.4))
        lx, ly = lerp(VX + 60, LX - 60, q), lerp(VG - 60, LY - 700, q)
        c.saveLayerAlpha(None, int(255 * (1 - clamp((t - tv) / 0.5))))
        lotus(c, lx, ly, 0.8, glow=0.6)
        c.restore()
        if t > tv:
            for j in range(8):
                ang = j * math.pi / 4; k2 = clamp((t - tv) / 0.5)
                sparkle(c, lx + math.cos(ang) * 120 * k2, ly + math.sin(ang) * 100 * k2, 20, 1 - k2)
    if t < tv: label(c, 'l_pa', 'परीक्षा!', t, 140, fill=(200, 230, 255, 255), stroke=(20, 40, 110, 255), y=200)
    else:
        label(c, 'l_ek', 'एक कमल कम!', t - tv, 130, fill=(255, 214, 64, 255), stroke=(120, 30, 0, 255), y=200)
        counter(c, 999, W / 2, 360, ease((t - tv) / .2), col=(255, 160, 140, 255))

def s_netra(c, t, Tt, L):
    """REVEAL: big close-up of Vishnu ji's calm face - 'Kamalnayan' - then a lotus of golden light blooms at his eye
    and rises toward the linga (shown only as light)."""
    mandir_bg(c, t, 'night')
    d0 = L[0][1] - L[0][0]
    tl_ = L[0][0] + d0 * 0.55
    glow(c, 540, 760, 600, '#FFE082', 0.35)
    vishnu(c, 540, 2420, 1.85, t, aura=0.6, chakra_on=False)   # face (~y 830) fills the upper half
    fy = 2420 - 860 * 1.85
    if t > tl_:
        q = clamp((t - tl_) / 1.0)
        light_lotus(c, lerp(540 + 80, 840, ease(q)), lerp(fy - 20, 520, ease(q)), 1.0 + 0.2 * q, t, ease(clamp((t - tl_) / 0.25)))
        label(c, 'l_ne', 'आँख अर्पण!', t - tl_, 130, fill=(255, 236, 200, 255), stroke=(140, 40, 0, 255), y=200)
    else:
        label(c, 'l_kn', 'कमलनयन', t, 140, fill=(255, 220, 235, 255), stroke=(140, 20, 80, 255), y=200)

def s_chakra(c, t, Tt, L):
    """PAYOFF: Shiv ji rises from the linga in blue-white light, the light-lotus returns to Vishnu ji, and the blazing
    Sudarshan chakra flies from Shiv ji's hand onto Vishnu ji's raised finger."""
    mandir_bg(c, t, 'divine')
    d0 = L[0][1] - L[0][0]
    tc = L[0][0] + d0 * 0.55
    light_rays(c, 760, 700, t, 0.6, col='#FFFFFF')
    big_linga(c, LX, LY, LS, t, glowa=1.0, heap=17)
    rise = ease(clamp(t / 0.6))
    shiv(c, 760, 1250 + 80 * (1 - rise), 0.72, t, hands='rest', aura=1.0)
    got = t > tc + 0.6
    vishnu(c, VX - 20, VG, VS, t, aura=0.5, chakra_on=got, bless=got)
    if t < 0.9:   # the light-lotus returns to his eye
        q = clamp(t / 0.9)
        light_lotus(c, lerp(760, VX - 20, ease(q)), lerp(600, VG - 860 * VS, ease(q)), 0.7, t, 1 - q * 0.8)
    if tc <= t <= tc + 0.6:
        q = ease((t - tc) / 0.6)
        sx_, sy_ = 760 - 30, 1250 - 900 * 0.72
        ex_, ey_ = VX - 20 - 262 * VS, VG - 1030 * VS
        chakra(c, lerp(sx_, ex_, q), lerp(sy_, ey_, q) - 160 * math.sin(math.pi * q), 60, t, 1.0, spin=16)
    if got and t < tc + 1.0:
        k2 = clamp((t - tc - 0.6) / 0.4)
        glow(c, VX - 20 - 262 * VS, VG - 1030 * VS, 200, '#FFF3B0', 0.9 * (1 - k2))
    if t < tc: label(c, 'l_mh', 'महादेव!', t, 140, fill=(210, 235, 255, 255), stroke=(20, 40, 120, 255), y=200)
    else:
        petals(c, t, 0.6, seed=6, n=16)
        label(c, 'l_su', 'सुदर्शन चक्र!', t - tc, 130, fill=(255, 214, 64, 255), stroke=(120, 30, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh: Shiv ji and Vishnu ji (with the chakra) side by side in divine light."""
    mandir_bg(c, t, 'divine')
    light_rays(c, 540, 1000, t, 0.45, col='#FFFFFF')
    shiv(c, 770, 1760, 0.8, t, hands='rest', aura=0.8)
    vishnu(c, 300, 1760, 0.7, t, aura=0.8, bless=True)
    petals(c, t, 0.5, seed=3, n=14)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#D84315'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(200, 60, 20, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
    if L:
        a = ease((t - L[-1][0] + .15) / .25)
        draw_img(c, T(('ls', 1), L[-1][2], 70, maxw=860, fill=(40, 30, 60, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 385, a)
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

FN = dict(hook=s_hook, pran=s_pran, kami=s_kami, netra=s_netra, chakra=s_chakra, lesson=s_lesson, outro=s_outro)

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
