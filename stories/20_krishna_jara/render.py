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
        tail = {'lesson': 0.4, 'shrap': 0.25, 'teer': 0.35, 'bali': 0.35, 'dham': 0.3, 'hook': 0.3}.get(sid, 0.12)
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


# ================= story 20: who shot Bhagwan Krishna? (Mahabharat, Stri Parva + Mausal Parva) =================
GSKIN = '#D9A57A'; JSKIN = '#8A5A3A'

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

def peepal(c, x, gy, s=1.0, t=0.0):
    c.save(); c.translate(x, gy); c.scale(s, s)
    tr = skia.Path(); tr.moveTo(-70, 0); tr.quadTo(-40, -300, -60, -620); tr.lineTo(60, -620); tr.quadTo(40, -300, 90, 0); tr.close()
    c.drawPath(tr, P(C('#3A2418')))
    for i in range(9):
        rr = random.Random(i * 13 + 2)
        lx = rr.uniform(-380, 380); ly = rr.uniform(-1000, -600) + math.sin(t * 1.5 + i) * 6
        c.drawCircle(lx, ly, rr.uniform(150, 230), P(C(['#1E4A2A', '#24552E', '#2E6A36'][i % 3])))
    c.restore()

def krishna_seated(c, x, gy, s=1.0, t=0.0, aura=0.6, mood='calm', foot=True):
    """Krishna sitting in yoga (padmasana), eyes calm; the left foot rests on the right knee (the 'foot' Jara saw)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    c.save(); c.clipRect(skia.Rect(-600, -2000, 600, -430))
    krishna(c, 0, 0, 1.0, t, arms='bless', aura=aura, mood=mood)
    c.restore()
    lg = skia.Path(); lg.moveTo(-250, -440); lg.quadTo(0, -480, 250, -440); lg.quadTo(290, -330, 230, -300); lg.lineTo(-230, -300); lg.quadTo(-290, -330, -250, -440); lg.close()
    c.drawPath(lg, P(C('#FFC107'))); c.drawLine(-230, -306, 230, -306, P(C('#E65100'), 12))
    if foot:
        c.drawOval(skia.Rect(110, -425, 260, -365), P(C(KSKIN)))   # foot resting on the knee
        for k in range(5): c.drawCircle(250 - k * 3, -415 + k * 11, 9, P(C(KSKIN)))   # toes
        c.drawOval(skia.Rect(150, -408, 235, -382), P(C('#8FA8E0')))   # lighter sole
        c.drawLine(110, -395, 70, -395, P(C('#FFC107'), 16))   # anklet
    c.restore()

def gandhari(c, x, gy, s=1.0, t=0.0, point=0.0):
    """Gandhari: white saree with a maroon border, cloth band over her eyes, grieving; point>0 raises her right arm."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -740
    sr = skia.Path(); sr.moveTo(-95, -620); sr.quadTo(0, -650, 95, -620); sr.lineTo(140, 0); sr.lineTo(-140, 0); sr.close()
    c.drawPath(sr, P(C('#F4F1EA'))); c.drawLine(-140, -8, 140, -8, P(C('#7A1E2A'), 16))
    pl = skia.Path(); pl.moveTo(-100, -620); pl.lineTo(-40, -630); pl.lineTo(120, -200); pl.lineTo(70, -180); pl.close(); c.drawPath(pl, P(C('#E8E2D6')))
    c.drawLine(-40, -630, 120, -200, P(C('#7A1E2A'), 10))
    arm(c, GSKIN, -92, -600, -120, -430, w=26, band='#C8A24A')
    if point > 0:
        arm(c, GSKIN, 92, -600, lerp(130, 300, point), lerp(-430, -760, point), w=26, band='#C8A24A')
    else:
        arm(c, GSKIN, 92, -600, 120, -430, w=26, band='#C8A24A')
    c.drawRect(skia.Rect(-22, -660, 22, -615), P(C(GSKIN)))
    hd = skia.Path(); hd.addCircle(0, cy - 10, 92); c.drawPath(hd, P(C('#E8E2D6')))   # pallu over the head
    calm_face(c, 0, cy, 70, GSKIN, 'sad', False, t, 0, tilak=None, closed=True)
    c.drawRect(skia.Rect(-80, cy - 30, 80, cy + 2), P(C('#3A2A4A')))   # the eye band
    c.drawLine(-80, cy - 30, 80, cy - 30, P(C('#1E1428'), 3))
    c.restore()

def jara(c, x, gy, s=1.0, t=0.0, pose='aim', draw=1.0, facing=1, mood='stern'):
    """Jara the hunter: dark skin, brown dhoti, headband with a feather, bow. pose: aim / kneel (folded hands, crying)."""
    c.save(); c.translate(x, gy); c.scale(s * facing, s)
    if pose == 'kneel': c.translate(0, 210)
    cy = -720
    if pose == 'kneel':
        lg = skia.Path(); lg.addRRect(skia.RRect.MakeRectXY(skia.Rect(-130, -280, 160, -200), 40, 40)); c.drawPath(lg, P(C('#5D3A1A')))
    else:
        dh = skia.Path(); dh.moveTo(-80, -430); dh.lineTo(80, -430); dh.lineTo(95, -200); dh.lineTo(-95, -200); dh.close(); c.drawPath(dh, P(C('#5D3A1A')))
        for lx in (-45, 45): c.drawLine(lx, -220, lx * 1.2, -10, P(C(JSKIN), 36))
    tor = skia.Path(); tor.moveTo(-95, -620); tor.quadTo(0, -640, 95, -620); tor.lineTo(80, -420); tor.lineTo(-80, -420); tor.close(); c.drawPath(tor, P(C(JSKIN)))
    c.drawLine(-90, -615, 70, -430, P(C('#3A2A14'), 10))   # quiver strap
    c.drawRect(skia.Rect(-22, -660, 22, -615), P(C(JSKIN)))
    if pose == 'aim':
        bx = 300
        bw = skia.Path(); bw.moveTo(bx - 40, -900); bw.quadTo(bx + 90, -660, bx - 40, -420); c.drawPath(bw, P(C('#6D4C2A'), 12))
        pull = lerp(0, 150, draw)
        c.drawLine(bx - 40, -900, bx - 40 - pull, -660, P(C('#F5E6C8'), 3)); c.drawLine(bx - 40 - pull, -660, bx - 40, -420, P(C('#F5E6C8'), 3))
        arm(c, JSKIN, 90, -600, bx, -660, w=26, band=None)
        arm(c, JSKIN, -90, -600, bx - 40 - pull, -660, w=26, band=None)
        if draw > 0: arrow(c, bx + 40, -660, 0, 0.8, 1.0, 0.0)
    else:   # folded hands, tears
        for sx in (-1, 1): c.drawLine(sx * 90, -600, sx * 30, -700, P(C(JSKIN), 26))
        c.drawOval(skia.Rect(-26, -790, 26, -690), P(C(JSKIN)))
    calm_face(c, 0, cy, 68, JSKIN, 'sad' if pose == 'kneel' else mood, False, t, 0.5 if pose == 'aim' else 0.0, tilak=None, closed=pose == 'kneel')
    hp = skia.Path(); hp.moveTo(-72, cy - 5); hp.quadTo(-75, cy - 85, 0, cy - 80); hp.quadTo(75, cy - 85, 72, cy - 5); hp.quadTo(30, cy - 60, -72, cy - 5); c.drawPath(hp, P(C('#1A0E08')))
    c.drawRect(skia.Rect(-72, cy - 52, 72, cy - 36), P(C('#C62828')))
    c.save(); c.translate(-60, cy - 50); c.rotate(-25); c.drawOval(skia.Rect(-12, -80, 12, 0), P(C('#2E7D32'))); c.restore()
    if pose == 'kneel':
        for j, sx in enumerate((-1, 1)):
            ph = (t * 0.7 + j * 0.5) % 1.0; tx = sx * 24; ty = cy + 10 + ph * 50
            tp = skia.Path(); tp.moveTo(tx, ty - 12); tp.quadTo(tx + 8, ty + 2, tx, ty + 7); tp.quadTo(tx - 8, ty + 2, tx, ty - 12)
            c.drawPath(tp, P(C('#BFE9FF', 230)))
    c.restore()

def bali(c, x, gy, s=1.0, t=0.0):
    """Bali, the vanara king (Kishkindha): drawn with the vanara figure in his own grey-gold colours and crown."""
    global HFUR, HFACE
    old = (HFUR, HFACE); HFUR, HFACE = '#9C7A4A', '#E2C49A'
    hanuman(c, x, gy, s, t, aura=0.0, look=(-0.6, 0), arms='bless', blink_off=0.7, dhoti='#2E5E3A', ang='#9E9E9E')
    HFUR, HFACE = old

def dust(c, t, y0=700, y1=1350, a=0.6):
    for i in range(14):
        rr = random.Random(i * 7 + 5)
        x = (rr.uniform(-200, W + 200) + t * rr.uniform(60, 160)) % (W + 400) - 200
        y = rr.uniform(y0, y1)
        glow(c, x, y, rr.uniform(160, 300), '#C89A6A', a * rr.uniform(0.3, 0.6))

def sea_bg(c, t):
    grad_bg(c, '#2A0A1A', '#8A2A1E', '#E07A3A', 1000)
    glow(c, 540, 950, 500, '#FFB060', 0.4)
    c.drawRect(skia.Rect(0, 940, W, 1180), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 940), skia.Point(0, 1180)], [C('#5A3A6A'), C('#2A2A50')])))
    for i in range(10):
        rr = random.Random(i * 3 + 1); y = rr.uniform(960, 1170); x = (rr.uniform(0, W) - t * 40) % (W + 200) - 100
        c.drawLine(x, y, x + 120, y, P(C('#FFD0A0', 110), 4))
    c.drawRect(skia.Rect(0, 1170, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1170), skia.Point(0, H)], [C('#B08A5A'), C('#3A2414')])))

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK RULE: Shri Krishna in a big close-up, calm and smiling, in a dusk forest; a glowing arrow hangs in the air
    flying towards him - from frame 1."""
    forest_bg(c, t, 'dusk')
    light_rays(c, 540, 1000, t, 0.45, col='#FFE7A8')
    mist(c, t, 1180, 0.3)
    krishna(c, 500, 2260 + 6 * math.sin(t * 2), 1.6, t, arms='flute', aura=0.9)
    ax = 730 + 25 * math.sin(t * 2.5)
    arrow(c, ax, 1430 + 6 * math.sin(t * 6), 190, 1.35, 1.0, 1.0)
    for k in range(4):   # speed streaks behind the arrow
        c.drawLine(ax + 300 + k * 10, 1470 + k * 22 - 20, ax + 420 + k * 10, 1490 + k * 22 - 20, P(C('#FFFFFF', 110), 4))
    mist(c, t + 6, 1450, 0.25, 60)

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'कृष्ण को तीर', 130, fill=(255, 255, 255, 255), stroke=(20, 10, 50, 255), sw=12), W / 2, 215, a)
    draw_img(c, T('h2', 'किसने मारा?', 150, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 390, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -230)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((975, 520), (105, 440)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((990, 760), (90, 680)))

def s_gandhari(c, t, Tt, L):
    kuru_bg(c, t, 'dusk')
    mist(c, t, 1200, 0.2)
    u = t / Tt
    gandhari(c, lerp(330, 360, u), 1360, 0.9, t)
    krishna(c, 780, 1360, 0.78, t, arms='bless', aura=0.5, look=-0.6)
    label(c, 'l_g', 'गांधारी', t, 140, fill=(255, 236, 220, 255), stroke=(110, 20, 30, 255), y=190)

def curse_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.22

def s_shrap(c, t, Tt, L):
    ct = curse_time(L)
    kuru_bg(c, t, 'fire' if t > ct else 'dusk')
    k = ease(clamp((t - ct) / 0.35)) if t > ct else 0.0
    gandhari(c, 340, 1360, 0.95, t, point=k)
    krishna(c, 790, 1360, 0.78, t, arms='bless', aura=0.5, look=-0.6)
    if t > ct:
        u = t - ct
        for j in range(3):   # the curse: red rings from her raised hand
            q = clamp((u - j * 0.25) / 0.9)
            if 0 < q < 1: c.drawCircle(560, 640, 40 + 420 * q, P(C('#FF5A3A', int(180 * (1 - q))), 7))
        draw_img(c, T('s36', '36 साल बाद…', 92, fill=(255, 236, 200, 255), stroke=(110, 20, 0, 255), sw=9), W / 2, 380, k, 0.8 + 0.2 * k)
        if u < 0.25: c.drawRect(skia.Rect(0, 0, W, H), P(C('#FFFFFF', int(150 * (1 - u / 0.25)))))
    label(c, 'l_s', 'श्राप!', t, 170, fill=(255, 220, 190, 255), stroke=(150, 20, 20, 255), y=200)

def s_smile(c, t, Tt, L):
    """close-up: Krishna accepts the curse with a smile."""
    kuru_bg(c, t, 'divine')
    light_rays(c, 540, 900, t, 0.6, col='#FFF3B0')
    krishna(c, 540, 2420 - 30 * ease(t / Tt), 2.0, t, arms='bless', aura=0.8)
    label(c, 'l_m', 'तथास्तु', t, 150, fill=(255, 240, 210, 255), stroke=(30, 40, 120, 255), y=200)

def s_yadav(c, t, Tt, L):
    """Prabhas: the Yadavas fight each other with iron musals in a storm of dust (silhouettes only, non-graphic)."""
    sea_bg(c, t)
    dust(c, t, 800, 1300, 0.5)
    for i in range(6):   # crossing musals (iron clubs)
        rr = random.Random(i * 11 + 4)
        x = rr.uniform(150, 930); y = rr.uniform(850, 1200); ang = rr.uniform(-60, 60) + 40 * math.sin(t * 5 + i)
        c.save(); c.translate(x, y); c.rotate(ang)
        c.drawLine(0, -150, 0, 150, P(C('#2A2A30'), 18)); c.drawOval(skia.Rect(-22, -190, 22, -120), P(C('#2A2A30')))
        c.restore()
        if (t * 3 + i) % 1.0 < 0.15: glow(c, x, y - 120, 60, '#FFE0A0', 0.8)
    for i in range(7):   # small dark figures (no faces)
        rr = random.Random(i * 5 + 9); x = rr.uniform(100, 980) + 20 * math.sin(t * 4 + i); gy = 1320 + rr.uniform(-20, 20)
        c.drawCircle(x, gy - 230, 34, P(C('#1A1014'))); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 40, gy - 200, x + 40, gy), 18, 18), P(C('#1A1014')))
    dust(c, t + 3, 1000, 1350, 0.45)
    label(c, 'l_y', 'यदुवंश', t, 150, fill=(255, 220, 180, 255), stroke=(120, 30, 0, 255), y=200)

def s_van(c, t, Tt, L):
    forest_bg(c, t, 'dusk')
    light_rays(c, 560, 700, t, 0.35, col='#FFE7A8')
    peepal(c, 600, 1330, 1.0, t)
    krishna_seated(c, 560, 1360, 0.72, t, aura=0.6)
    mist(c, t, 1250, 0.25)
    label(c, 'l_v', 'अकेले…', t, 140, fill=(220, 230, 255, 255), stroke=(30, 30, 90, 255), y=200)

def shoot_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.8

def s_teer(c, t, Tt, L):
    st = shoot_time(L)
    forest_bg(c, t, 'dusk')
    peepal(c, 760, 1330, 0.85, t)
    krishna_seated(c, 760, 1360, 0.6, t, aura=0.5)
    for i in range(4):   # bushes Jara hides behind
        c.drawCircle(80 + i * 120, 1290 - (i % 2) * 30, 110, P(C('#16341E')))
    jara(c, 230, 1340, 0.62, t, pose='aim', draw=ease(clamp(t / max(st, .3))) if t < st else 0.0)
    if t > st:   # the arrow flies to the foot; a soft flash of light (no wound shown)
        u = clamp((t - st) / 0.3); fx, fy = 760 + 0.6 * 185, 1360 - 0.6 * 390
        arrow(c, lerp(430, fx - 10, ease(u)), lerp(925, fy, ease(u)), 15, 0.8, 1.0, 0.5)
        if u >= 1: glow(c, fx, fy, 140, '#FFF3B0', 0.9)
    label(c, 'l_t', 'जरा', t, 160, fill=(255, 220, 160, 255), stroke=(120, 30, 0, 255), y=200)

def s_kshama(c, t, Tt, L):
    forest_bg(c, t, 'dusk')
    light_rays(c, 700, 800, t, 0.5, col='#FFE7A8')
    peepal(c, 760, 1330, 0.85, t)
    krishna_seated(c, 760, 1360, 0.6, t, aura=0.9)
    jara(c, 330, 1340, 0.62, t, pose='kneel')
    label(c, 'l_k', 'क्षमा', t, 160, fill=(255, 240, 210, 255), stroke=(30, 40, 120, 255), y=200)

def s_bali(c, t, Tt, L):
    """the twist: a 'past life' vision - Ram ji shoots from behind a tree, Bali stands in the open (Kishkindha)."""
    grad_bg(c, '#1A1040', '#5A2A6A', '#E0904A', 1250)
    glow(c, 540, 900, 700, '#FFD08A', 0.35)
    c.drawRect(skia.Rect(0, 1230, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1230), skia.Point(0, H)], [C('#6A4A3A'), C('#1A0E0A')])))
    bali(c, 800, 1350, 0.62, t)
    prince(c, 220, 1350, 0.62, t, skin='#4F7FC0', dhoti='#FFC107', sash='#E65100', mood='calm', look=1)
    c.drawRect(skia.Rect(300, 640, 360, 1350), P(C('#3A2418')))   # Ram ji stands behind a tree trunk
    for k in range(4): c.drawCircle(330 + (k - 1.5) * 80, 640 - (k % 2) * 40, 95, P(C('#24552E')))
    for k in range(3): c.drawCircle(330 + (k - 1) * 40, 1290, 70, P(C('#16341E')))
    u = (t * 0.5) % 1.0
    arrow(c, lerp(470, 690, u), 860, 0, 0.7, 0.9 * math.sin(math.pi * u), 0.4)
    c.drawRect(skia.Rect(0, 0, W, H), P(C('#E8D8FF', 40)))   # dreamy 'past life' tint
    draw_img(c, T('pj', 'पिछला जन्म', 80, fill=(255, 240, 210, 255), stroke=(60, 20, 80, 255), sw=8), W / 2, 360, ease(t / .3))
    label(c, 'l_b', 'बाली!', t, 170, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_dham(c, t, Tt, L):
    kuru_bg(c, t, 'divine')
    k = ease(clamp(t / Tt))
    light_rays(c, 540, 600, t, 0.8, col='#FFFFFF')
    glow(c, 540, 500, 600, '#FFF8D8', 0.4 + 0.4 * k)
    krishna(c, 540, lerp(1500, 1250, k), 0.85, t, arms='flute', aura=1.0)
    for i in range(12):
        rr = random.Random(i * 9 + 1); q = (t * rr.uniform(0.3, 0.5) + rr.uniform(0, 1)) % 1
        c.drawCircle(rr.uniform(150, 930), lerp(1300, 300, q), rr.uniform(4, 8), P(C('#FFFFFF', int(220 * math.sin(math.pi * q)))))
    label(c, 'l_d', 'निज धाम', t, 150, fill=(255, 245, 220, 255), stroke=(30, 50, 140, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh over a calm Krishna with his flute (no long text card)."""
    kuru_bg(c, t, 'divine')
    light_rays(c, 540, 1000, t, 0.5, col='#FFFFFF')
    krishna(c, 540, 1850, 0.86, t, arms='flute', aura=0.7)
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

FN = dict(hook=s_hook, gandhari=s_gandhari, shrap=s_shrap, smile=s_smile, yadav=s_yadav, van=s_van, teer=s_teer, kshama=s_kshama, bali=s_bali, dham=s_dham, lesson=s_lesson, outro=s_outro)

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
