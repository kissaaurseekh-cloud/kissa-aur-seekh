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



# ================= story 29: Ardhanarishwar (Bhringi rishi katha, Shiv Puran tradition) =================
import random
from sart import shiv, parvati
from gart import sparkle

def kailash_bg(c, t, warm=0.0):
    """Kailash at dusk: indigo sky melting into saffron, snowy peak with a gold rim, stars, slow light rays."""
    grad_bg(c, '#140C3A', blend('#3A1E5A', '#7A2E40', warm), blend('#C4622A', '#E08A2A', warm), 1350)
    twinkle(c, t, 0.8, 650)
    light_rays(c, 540, 640, t, 0.30 + 0.15 * warm, col='#FFE7A0')
    pk = skia.Path(); pk.moveTo(-60, 1230); pk.lineTo(230, 860); pk.lineTo(380, 930); pk.lineTo(540, 600); pk.lineTo(700, 930)
    pk.lineTo(850, 860); pk.lineTo(1140, 1230); pk.close()
    c.drawPath(pk, P(C('#B9C6E6'))); c.drawPath(pk, P(C('#FFD98A', 150), 6))
    sn = skia.Path(); sn.moveTo(470, 745); sn.lineTo(540, 600); sn.lineTo(610, 745); sn.lineTo(575, 720); sn.lineTo(540, 760); sn.lineTo(505, 720); sn.close()
    c.drawPath(sn, P(C('#FFFFFF')))
    c.drawRect(skia.Rect(0, 1220, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1220), skia.Point(0, H)], [C('#6A4A6A'), C('#1E0C18')])))
    mist(c, t, 1180, 0.25)

def shiv_m(c, x, gy, s, t, **kw):
    """Shiv ji mirrored, so the trishul is on the viewer's left (his right side)."""
    c.save(); c.translate(x, 0); c.scale(-1, 1); shiv(c, 0, gy, s, t + 1.5, **kw); c.restore()

def parv(c, x, gy, s, t, **kw):
    """Mata Parvati scaled to Shiv ji's height (head at the same place)."""
    parvati(c, x, gy, s * 1.1, t + 1.5, **kw)

def ardh(c, x, gy, s, t, aura=1.0):
    """Ardhanarishwar: viewer's left = Shiv ji (ash skin, jata + moon, tiger skin, trishul),
    viewer's right = Mata Parvati (golden skin, red saree, crown, lotus); a soft gold seam down the middle."""
    if aura > 0:
        glow(c, x, gy - 900 * s, 520 * s, '#FFE9A8', 0.55 * aura)
        c.drawCircle(x, gy - 900 * s, (230 + 6 * math.sin(t * 3)) * s, P(C('#FFD54F', int(190 * aura)), 9 * s))
    c.save(); c.clipRect(skia.Rect(-2000, -2000, x, 4000)); shiv_m(c, x, gy, s, t, eyes='open', smile=True, hands='rest'); c.restore()
    c.save(); c.clipRect(skia.Rect(x, -2000, 4000, 4000)); parv(c, x, gy, s, t, mood='happy')
    lotus(c, x + 136 * s * 1.1, gy - 500 * s * 1.1, 0.6 * s, 1.0, 0.0, t)
    c.restore()
    mc = (x - 40 * s, gy - 1080 * s)
    moon = skia.Path(); moon.addCircle(mc[0], mc[1], 30 * s); cut = skia.Path(); cut.addCircle(mc[0] + 12 * s, mc[1] - 10 * s, 26 * s)
    c.drawPath(skia.Op(moon, cut, skia.PathOp.kDifference_PathOp), P(C('#FFF8E1')))
    c.drawLine(x, gy - 1150 * s, x, gy, P(C('#FFE082', 150), 4 * s))

BSK = '#C89A70'
def bhringi(c, x, gy, s=1.0, t=0.0, pose='walk', walk=0.0, pale=0.0, facing=1):
    """Bhringi rishi: thin old sage, grey jata bun, long white beard, saffron dhoti, rudraksha.
    pose: walk / namaste / weak (kneeling, slumped, trembling)."""
    skin = blend(BSK, '#B8B0A8', pale)
    c.save(); c.translate(x, gy); c.scale(s * facing, s)
    if pose == 'weak':   # collapsed: sitting on the ground, head bowed, one hand propping him up, trembling
        c.translate(3 * math.sin(t * 30) * pale, 0)
        c.drawOval(skia.Rect(-150, -110, 150, 0), P(C(blend('#E8892A', '#B0A090', pale * .6))))   # folded legs in dhoti
        c.drawOval(skia.Rect(110, -40, 175, -5), P(C(skin)))   # foot
        tor = skia.Path(); tor.moveTo(-52, -400); tor.lineTo(62, -400); tor.lineTo(56, -100); tor.lineTo(-56, -100); tor.close()
        c.drawPath(tor, P(C(skin)))
        for k in range(4): c.drawLine(-34, -350 + k * 30, 34, -350 + k * 30, P(C('#000000', 45), 3))   # ribs: very thin
        c.drawLine(-50, -390, -130, -200, P(C(skin), 18)); c.drawLine(-130, -200, -135, -20, P(C(skin), 18))   # hand on the ground
        c.drawLine(56, -390, 95, -250, P(C(skin), 18)); c.drawLine(95, -250, 40, -160, P(C(skin), 18))
        sage_head(c, 20, -470, t, closed=True, skin=skin)
        c.restore(); return
    for i, lx in enumerate((-30, 30)):
        st = math.sin(t * 7 + i * math.pi) * walk
        c.drawLine(lx, -250, lx + st * 35, -10, P(C(skin), 20))
        c.drawOval(skia.Rect(lx + st * 35 - 26, -18, lx + st * 35 + 26, 4), P(C(skin)))
    dh = skia.Path(); dh.moveTo(-70, -420); dh.lineTo(70, -420); dh.lineTo(95, -190); dh.lineTo(-95, -190); dh.close()
    c.drawPath(dh, P(C('#E8892A'))); c.drawLine(-95, -195, 95, -195, P(C('#B8551A'), 8))
    tor = skia.Path(); tor.moveTo(-62, -660); tor.lineTo(62, -660); tor.lineTo(52, -420); tor.lineTo(-52, -420); tor.close()
    c.drawPath(tor, P(C(skin)))
    for k in range(3): c.drawLine(-36, -600 + k * 30, 36, -600 + k * 30, P(C('#000000', 30), 3))
    for i in range(11):
        a = math.pi * (0.1 + 0.8 * i / 10); c.drawCircle(math.cos(a) * 52, -660 + math.sin(a) * 90, 7, P(C('#6D3B1F')))
    ap = P(C(skin), 18)
    if pose == 'namaste':
        for sx in (-1, 1): c.drawLine(sx * 60, -650, sx * 80, -540, ap); c.drawLine(sx * 80, -540, sx * 10, -580, ap)
        pm = skia.Path(); pm.moveTo(0, -650); pm.quadTo(22, -600, 14, -560); pm.lineTo(-14, -560); pm.quadTo(-22, -600, 0, -650); pm.close()
        c.drawPath(pm, P(C(skin)))
    else:   # walking with a staff
        c.drawLine(-60, -650, -95, -500, ap); c.drawLine(-95, -500, -60, -430, ap)
        c.drawLine(60, -650, 110, -520, ap); c.drawLine(110, -520, 130, -560, ap)
        c.drawLine(140, -820, 140, -10, P(C('#7A4A22'), 10)); c.drawCircle(132, -560, 14, P(C(skin)))
    sage_head(c, 0, -740, t, skin=skin)
    c.restore()

def sage_head(c, cx, cy, t, closed=False, skin=BSK):
    r = 62
    c.drawOval(skia.Rect(cx - 42, cy - 170, cx + 42, cy - 60), P(C('#BDBDBD')))   # jata bun
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(cx - 66, cy - 30, cx + 66, cy + 90), 40, 40), P(C('#BDBDBD')))
    calm_face(c, cx, cy, r, skin, 'calm', False, t, 0.0, tilak=None, closed=closed, mouth_on=False)
    for i in range(3): c.drawLine(cx - 32, cy - 44 + i * 8, cx + 32, cy - 44 + i * 8, P(C('#F5F5F5'), 4))
    bd = skia.Path(); bd.moveTo(cx - 50, cy + 18); bd.quadTo(cx - 40, cy + 150, cx, cy + 170); bd.quadTo(cx + 40, cy + 150, cx + 50, cy + 18)
    bd.quadTo(cx, cy + 50, cx - 50, cy + 18); c.drawPath(bd, P(C('#F2F2F2')))
    c.drawLine(cx - 24, cy + 30, cx + 24, cy + 30, P(C('#E0E0E0'), 10))

def bee(c, x, y, s=1.0, t=0.0, facing=1, glow_a=0.6):
    """Bhringi as a bhanwra (big black-gold bee) with fluttering wings and a soft gold glow."""
    c.save(); c.translate(x, y); c.scale(s * facing, s)
    glow(c, 0, 0, 150, '#FFE082', glow_a)
    f = math.sin(t * 60)
    for k, dx in ((0, -10), (1, 14)):
        c.save(); c.translate(dx, -24); c.rotate(-30 + 25 * f - k * 12)
        c.drawOval(skia.Rect(-26, -80, 26, 0), P(C('#E3F2FD', 170))); c.drawOval(skia.Rect(-26, -80, 26, 0), P(C('#FFFFFF', 220), 3))
        c.restore()
    bd = skia.Rect(-70, -32, 50, 32)
    c.drawOval(bd, P(C('#FFB300')))
    c.save(); c.clipPath(skia.Path().addOval(bd), skia.ClipOp.kIntersect, True)
    for sx in (-48, -18, 12): c.drawRect(skia.Rect(sx, -40, sx + 16, 40), P(C('#1A1208')))
    c.restore()
    c.drawCircle(62, -4, 28, P(C('#1A1208')))
    c.drawCircle(72, -12, 7, P(C('#FFFFFF'))); c.drawCircle(74, -12, 3.5, P(C('#000000')))
    for sx in (-1, 1): c.drawLine(70, -28, 86 + sx * 6, -62, P(C('#1A1208'), 4))
    c.drawLine(-70, 0, -88, 0, P(C('#1A1208'), 5))
    c.restore()

# hook: the bee darts at the middle line every 1.2 s and bounces off; first impact ~0.05 s into the video
def dart(t):
    ph = ((t + 0.85) % 1.2) / 1.2
    if ph < 0.75: return lerp(930, 575, (ph / 0.75) ** 2), None
    q = (ph - 0.75) / 0.25
    return lerp(575, 930, 1 - (1 - q) ** 2), q

AX, AGY, AS = 540, 1400, 0.88
def hook_scene(c, t):
    """HOOK (v4): the Ardhanarishwar form glowing on Kailash, and Bhringi (as a bee) keeps flying at the middle line,
    trying to pass between Shiv and Shakti, and bounces off in a flash."""
    kailash_bg(c, t)
    ardh(c, AX, AGY, AS, t, 1.0)
    bx, imp = dart(t)
    by = 820 + 40 * math.sin(t * 7)
    bee(c, bx, by, 0.9, t, facing=-1)
    if imp is not None and imp < 0.6:
        glow(c, 560, by, 200, '#FFFFFF', 0.9 * (1 - imp / 0.6))
        for j in range(8):
            ang = j * math.tau / 8; d = 160 * imp
            sparkle(c, 560 + math.cos(ang) * d, by + math.sin(ang) * d, 16, 1 - imp / 0.6)

def hook_title(c, t, a=1.0):
    """v4: ONE line, fully visible on frame 1; the voice says the same words first."""
    draw_img(c, T('h1', 'आधे शिव, आधी पार्वती?', 92, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=11), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'
    if cover:
        c.save(); c.translate(0, -300)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((990, 360), (90, 380)))
    else:
        hook_title(c, t); qmarks(c, t, 0.2, pos=((1000, 470), (80, 470)))

def s_bhringi(c, t, Tt, L):
    """Shiv ji and Mata Parvati stand on Kailash; Bhringi rishi walks round Shiv ji ALONE, leaving Parvati out."""
    kailash_bg(c, t)
    cx, rx, ry = 340, 250, 70
    a = -math.pi / 2 + t * 2.2   # starts at the back
    bx = cx + rx * math.cos(a); dep = math.sin(a); bgy = 1330 + ry * dep; bs = 0.6 + 0.06 * dep
    face_dir = -1 if math.sin(a) > 0 else 1
    if dep < 0: bhringi(c, bx, bgy, bs, t, 'walk', 1.0, facing=face_dir)
    shiv_m(c, cx, 1310, 0.78, t, eyes='calm', smile=True, hands='rest')
    parv(c, 790, 1310, 0.78, t, mood='sad', facing=-1)
    if dep >= 0: bhringi(c, bx, bgy, bs, t, 'walk', 1.0, facing=face_dir)
    label(c, 'l_b', 'भृंगी ऋषि!', t, 130, fill=(255, 236, 180, 255), stroke=(120, 40, 0, 255), y=200)

def s_bhanwra(c, t, Tt, L):
    """Mata Parvati sits close to Shiv ji; Bhringi becomes a bee and flies right between them, a gold trail behind."""
    kailash_bg(c, t)
    shiv_m(c, 400, 1320, 0.8, t, eyes='calm', smile=True, hands='rest')
    parv(c, 690, 1320, 0.8, t, mood='sad', facing=-1)
    k = clamp((t - 0.3) / 2.2)
    bx = lerp(1150, -120, ease(k)); by = 760 + 90 * math.sin(k * math.pi * 2) - 60 * k
    for j in range(10):   # gold trail
        kk = clamp(k - j * 0.025); tx = lerp(1150, -120, ease(kk)); ty = 760 + 90 * math.sin(kk * math.pi * 2) - 60 * kk
        sparkle(c, tx, ty, 14 - j, 0.8 * (1 - j / 10))
    if t < 0.35:   # the rishi turns into a bee: a flash at the start point
        glow(c, 1000, 760, 220, '#FFF3B0', 1 - t / 0.35)
    bee(c, bx, by, 0.85, t, facing=-1)
    label(c, 'l_bh', 'भँवरा बने!', t, 130, fill=(255, 220, 90, 255), stroke=(100, 30, 0, 255), y=200)

def s_shakti(c, t, Tt, L):
    """Mata Parvati, glowing, raises her hand; golden light flows out of Bhringi back to her; he grows pale and
    sinks to his knees, too weak to stand."""
    kailash_bg(c, t)
    k = ease(clamp(t / 2.0))
    parv(c, 780, 1330, 0.85, t, mood='neutral', facing=-1, reach=(600, 640))
    glow(c, 640, 650, 120, '#FFE082', 0.8)
    for j in range(16):   # light stream from the rishi to her hand
        q = ((t * 0.9 + j / 16) % 1.0)
        x = lerp(340, 620, q); y = lerp(1100, 650, q) - 80 * math.sin(q * math.pi)
        sparkle(c, x, y, 16, 0.9 * (1 - k * 0.4) * math.sin(q * math.pi))
    if t < 0.9:
        bhringi(c, 320, 1330, 0.62, t, 'namaste', 0.0, pale=k * .6)
        c.saveLayerAlpha(None, int(255 * clamp(t / 0.9))); bhringi(c, 320, 1330, 0.62, t, 'weak', pale=k * .6); c.restore()
    else:
        bhringi(c, 320, 1330, 0.62, t, 'weak', pale=k * .6)
    label(c, 'l_s', 'शक्ति गई!', t, 130, fill=(255, 230, 150, 255), stroke=(120, 20, 0, 255), y=200)

def merge_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.35

def s_reveal(c, t, Tt, L):
    """Shiv ji and Mata Parvati move together and become ONE form in a burst of light: Ardhanarishwar."""
    kailash_bg(c, t, warm=clamp((t - merge_time(L)) / 0.6))
    mt = merge_time(L)
    if t < mt:
        k = ease(clamp(t / mt))
        shiv_m(c, lerp(330, 470, k), 1360, 0.8, t, eyes='calm', smile=True, hands='rest')
        parv(c, lerp(760, 610, k), 1360, 0.8, t, mood='happy', facing=-1)
        glow(c, 540, 900, 500, '#FFFFFF', 0.7 * clamp((t - (mt - 0.3)) / 0.3))
    else:
        q = t - mt
        ardh(c, 540, 1360, 0.8 + 0.03 * ease(clamp(q / 0.5)), t, 1.0)
        glow(c, 540, 850, 750, '#FFFFFF', 0.9 * clamp(1 - q / 0.4))
        for j in range(12):
            ang = j * math.tau / 12; d = 450 * ease(clamp(q / 0.8))
            sparkle(c, 540 + math.cos(ang) * d, 750 + math.sin(ang) * d, 22, clamp(1 - q / 0.9))
    label(c, 'l_r', 'अर्धनारीश्वर!', t, 125, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_samjhe(c, t, Tt, L):
    """Bhringi, at peace, folds his hands and walks round the WHOLE Ardhanarishwar form; petals fall."""
    kailash_bg(c, t, 0.6)
    cx, rx, ry = 540, 340, 60
    a = math.pi / 2 + 0.6 + t * 1.6
    bx = cx + rx * math.cos(a); dep = math.sin(a); bgy = 1335 + ry * dep; bs = 0.5 + 0.05 * dep
    if dep < 0: bhringi(c, bx, bgy, bs, t, 'namaste', 0.0)
    ardh(c, 540, 1320, 0.8, t, 0.9)
    if dep >= 0: bhringi(c, bx, bgy, bs, t, 'namaste', 0.0)
    for i in range(14):
        rr = random.Random(i * 7 + 9); q = (t * rr.uniform(0.25, 0.4) + rr.uniform(0, 1)) % 1
        x = rr.uniform(40, 1040) + math.sin(t * 2 + i) * 25; y = lerp(300, 1350, q)
        c.drawOval(skia.Rect(x - 11, y - 6, x + 11, y + 6), P(C(['#FFB300', '#E53935', '#FFF59D'][i % 3], 230)))
    label(c, 'l_sm', 'शिव-शक्ति एक!', t, 120, fill=(255, 236, 160, 255), stroke=(130, 30, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh over the Ardhanarishwar form, Bhringi bowing beside it."""
    kailash_bg(c, t, 0.6)
    ardh(c, 540, 1760, 0.85, t, 0.9)
    bhringi(c, 180, 1640, 0.5, t, 'namaste', 0.0)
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

FN = dict(hook=s_hook, bhringi=s_bhringi, bhanwra=s_bhanwra, shakti=s_shakti, reveal=s_reveal, samjhe=s_samjhe, lesson=s_lesson, outro=s_outro)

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

