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
        tail = {'lesson': 0.4, 'reveal': 0.3, 'mani': 0.2, 'hook': 0.15}.get(sid, 0.12)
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



# ---- Ram ji / prince from story 22 ----
def prince(c, x, gy, s=1.0, t=0.0, skin='#F2C9A0', dhoti='#FFC107', sash='#D84315', mood='calm', closed=False, kneel=False,
           bow=True, talk=False, look=0.0, rot=0.0, aura=0.0, bless=False, point=None):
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
    if point is not None:   # right arm stretched out, pointing (local coords of the fingertip)
        px, py = point; c.drawLine(95, -605, px, py, ap); c.drawCircle(px, py, 20, P(C(skin)))
        c.drawLine(px, py, px + (30 if px > 0 else -30), py - 6, P(C(skin), 12))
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

# ---- helpers from story 19 ----
RAMSKIN = '#4F7FC0'

# ---- Krishna from story 20 ----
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
    elif arms == 'fight':   # right hand reaching out to grip, left arm up in guard; flute tucked in the waist sash
        flute(c, -60, -430, 60, -470)
        arm(c, KSKIN, -96, -600, -175, -500, band=None); arm(c, KSKIN, -175, -500, -120, -650)
        c.drawCircle(-120, -655, 26, P(C(KSKIN)))
        arm(c, KSKIN, 96, -600, 180, -650, band=None); arm(c, KSKIN, 180, -650, 262, -700)
        c.drawCircle(266, -702, 28, P(C(KSKIN)))
    elif arms == 'touch':   # right hand stretched forward-down in blessing (on Jambavan ji's head), left holds the flute
        arm(c, KSKIN, -96, -600, -130, -440); flute(c, -150, -470, -110, -230)
        arm(c, KSKIN, 96, -600, 200, -610, band=None); arm(c, KSKIN, 200, -610, 300, -560)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(285, -590, 345, -530), 22, 22), P(C(KSKIN)))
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
def vaikunth_bg(c, t):
    grad_bg(c, '#140F4A', '#3A2A8A', '#FFCF8A', 1400); glow(c, 760, 700, 800, '#FFF3B0', 0.35)
    light_rays(c, 760, 600, t, 0.45, col='#FFF3B0')
    for i in range(6):   # soft clouds of Vaikunth
        x = ((i * 230 + t * 18) % (W + 300)) - 150; y = 1250 + (i % 3) * 40
        c.save(); c.translate(x, y); c.scale(1, 0.35); glow(c, 0, 0, 260, '#FFFFFF', 0.45); c.restore()
    fl = skia.Path(); fl.moveTo(-20, 1300); fl.quadTo(540, 1260, W + 20, 1300); fl.lineTo(W + 20, H); fl.lineTo(-20, H); fl.close()
    c.drawPath(fl, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1280), skia.Point(0, H)], [C('#E8C88A'), C('#4A2A48')])))

def palace_bg(c, t):
    grad_bg(c, '#2A0E2A', '#8A2A3A', '#E89A4A', 1300)
    fl = skia.Path(); fl.moveTo(-20, 1280); fl.quadTo(540, 1250, W + 20, 1280); fl.lineTo(W + 20, H); fl.lineTo(-20, H); fl.close()
    c.drawPath(fl, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1260), skia.Point(0, H)], [C('#C9A060'), C('#3A1A14')])))
    for x in (70, 1010):
        c.drawRect(skia.Rect(x - 40, 300, x + 40, 1280), P(C('#7A2A2A'))); c.drawRect(skia.Rect(x - 52, 280, x + 52, 320), P(C(GOLD)))
        c.drawRect(skia.Rect(x - 52, 1250, x + 52, 1285), P(C(GOLD)))
    for i in range(11):   # marigold toran
        x = lerp(90, 990, i / 10); sw = math.sin(t * 2 + i) * 4
        c.drawArc(skia.Rect(x - 45, 300, x + 45, 370 + sw), 0, 180, False, P(C('#FF8F00'), 12)); c.drawCircle(x, 370 + sw, 13, P(C('#E53935')))



# ================= story 23: Jambavan vs Krishna (Bhagwat Puran, 10th Skandh, adhyay 56) =================
JFUR = '#4A2E1E'; JFUR2 = '#6E4A30'; JMUZ = '#C9A27A'

def mani(c, x, y, s=1.0, t=0.0, a=1.0):
    """Syamantak mani: a radiant red-gold gem in a gold setting, glowing like a small sun (it was a gift of Surya Dev)."""
    if a <= 0: return
    c.save(); c.translate(x, y); c.scale(s, s)
    glow(c, 0, 0, 230, '#FFD54F', 0.55 * a); glow(c, 0, 0, 110, '#FFF3B0', 0.8 * a)
    for k in range(8):
        ang = k / 8 * math.tau + t * 0.8; L_ = 120 + 25 * math.sin(t * 4 + k)
        c.drawLine(math.cos(ang) * 50, math.sin(ang) * 50, math.cos(ang) * L_, math.sin(ang) * L_, P(C('#FFF3B0', int(150 * a)), 5))
    hx = skia.Path()
    for k in range(6):
        ang = math.radians(60 * k - 90); (hx.moveTo if k == 0 else hx.lineTo)(math.cos(ang) * 50, math.sin(ang) * 50)
    hx.close(); c.drawPath(hx, P(C('#E0B44A', int(255 * a)))); c.drawPath(hx, P(C('#8A5A10', int(255 * a)), 4))
    dm = skia.Path(); dm.moveTo(0, -36); dm.lineTo(28, 0); dm.lineTo(0, 36); dm.lineTo(-28, 0); dm.close()
    c.drawPath(dm, P(C('#E53935', int(255 * a)))); c.drawLine(-28, 0, 28, 0, P(C('#FF8A80', int(255 * a)), 3))
    c.drawLine(0, -36, 0, 36, P(C('#B71C1C', int(200 * a)), 2)); c.drawCircle(-8, -12, 6, P(C('#FFFFFF', int(230 * a))))
    c.restore()

def cave_bg(c, t, bright=1.0, mouth=True, day=None):
    """Jambavan ji's cave in the Rikshvan hills: warm amber-lit rock (the mani lights it), arched mouth with sky behind."""
    grad_bg(c, '#3A1A2A', '#8A4A2A', '#E0A060', 1500)
    if mouth:   # cave mouth at the top centre: sky outside (day: saffron-blue; night: indigo + moon)
        mp = skia.Path(); mp.addOval(skia.Rect(250, 120, 830, 760))
        c.save(); c.clipPath(mp, skia.ClipOp.kIntersect, True)
        if day is None or day > 0.5:
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 120), skia.Point(0, 760)], [C('#3A6AC8'), C('#FFC680')])))
            glow(c, 690, 470, 160, '#FFF3B0', 0.9); c.drawCircle(690, 470, 60, P(C('#FFE082')))
        else:
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 120), skia.Point(0, 760)], [C('#0A0A30'), C('#3A2A6A')])))
            c.drawCircle(690, 470, 50, P(C('#FFF3D6'))); glow(c, 690, 470, 140, '#FFF3D6', 0.3)
        for i in range(4):   # far hills through the mouth
            hp = skia.Path(); hp.moveTo(200 + i * 170, 760); hp.lineTo(300 + i * 170, 600 - (i % 2) * 50); hp.lineTo(420 + i * 170, 760); hp.close(); c.drawPath(hp, P(C('#5A3A5A')))
        c.restore()
    # rock walls framing the mouth
    for sx in (-1, 1):
        w = skia.Path(); x0 = 0 if sx < 0 else W
        w.moveTo(x0, 0); w.lineTo(540 + sx * 120, 0); w.quadTo(540 + sx * 330, 120, 540 + sx * 300, 500); w.quadTo(540 + sx * 360, 900, 540 + sx * 560, 1300); w.lineTo(x0, 1300); w.close()
        c.drawPath(w, P(C('#5A2E22')))
        for k in range(6):   # rock strata
            yy = 150 + k * 190; c.drawLine(x0, yy, x0 - sx * (200 + 60 * (k % 3)), yy + 40, P(C('#7A4030'), 8))
    top = skia.Path(); top.moveTo(0, 0); top.lineTo(W, 0); top.lineTo(W, 60); top.quadTo(540, 180, 0, 60); top.close(); c.drawPath(top, P(C('#4A241C')))
    for i in range(9):   # stalactites
        x = 60 + i * 120 + (i % 2) * 30; h = 70 + (i * 37) % 60
        st = skia.Path(); st.moveTo(x - 26, 40 + (i % 3) * 20); st.lineTo(x, 40 + h + (i % 3) * 20); st.lineTo(x + 26, 40 + (i % 3) * 20); st.close(); c.drawPath(st, P(C('#6A3428')))
    fl = skia.Path(); fl.moveTo(-20, 1290); fl.quadTo(540, 1240, W + 20, 1290); fl.lineTo(W + 20, H); fl.lineTo(-20, H); fl.close()
    c.drawPath(fl, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1260), skia.Point(0, H)], [C('#B87A4A'), C('#3A1A14')])))
    glow(c, 540, 900, 820, '#FFB060', 0.28 * bright)

def jambavan(c, x, gy, s=1.0, t=0.0, pose='fight', tired=0.0, look=-0.6, tears=0.0, push=0.0):
    """Jambavan ji, the wise old king of the bears (Ramayan's Riksharaj): dark-brown bear standing upright, white
    eyebrows and chin fur (old), small gold mukut, gold armlets, rudraksha mala, maroon dhoti with a gold border.
    pose: fight (paws reaching left) / namaste (kneeling, palms together) / offer (kneeling, holding the mani up-left)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    kneel = pose in ('namaste', 'offer')
    if kneel: c.translate(0, 230)
    cy = -820 + tired * 25
    # legs + dhoti
    if not kneel:
        for sx in (-1, 1): c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(sx * 75 - 48, -260, sx * 75 + 48, 0), 30, 30), P(C(JFUR)))
        for sx in (-1, 1): c.drawOval(skia.Rect(sx * 75 - 60, -30, sx * 75 + 60, 12), P(C('#2E1A10')))
    dh = skia.Path(); dh.moveTo(-140, -470); dh.lineTo(140, -470); dh.lineTo(160, -230 if not kneel else -240); dh.quadTo(0, -200, -160, -230 if not kneel else -240); dh.close()
    c.drawPath(dh, P(C('#7A1A2A'))); c.drawLine(-158, -232, 158, -232, P(C(GOLD), 14))
    if kneel:
        kn = skia.RRect.MakeRectXY(skia.Rect(-190, -290, 190, -200), 45, 45); c.drawRRect(kn, P(C(JFUR)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-170, -300, 170, -230), 40, 40), P(C('#7A1A2A'))); c.drawLine(-168, -236, 168, -236, P(C(GOLD), 12))
    # torso
    tor = skia.Path(); tor.moveTo(-170, -700 + tired * 20); tor.quadTo(-210, -560, -150, -460); tor.lineTo(150, -460); tor.quadTo(210, -560, 170, -700 + tired * 20)
    tor.quadTo(0, -780 + tired * 20, -170, -700 + tired * 20); tor.close(); c.drawPath(tor, P(C(JFUR)))
    ch = skia.Path(); ch.moveTo(-90, -660 + tired * 20); ch.quadTo(0, -600, 90, -660 + tired * 20); ch.quadTo(70, -520, 0, -500); ch.quadTo(-70, -520, -90, -660 + tired * 20); ch.close()
    c.drawPath(ch, P(C(JFUR2)))
    c.drawRect(skia.Rect(-150, -485, 150, -458), P(C(GOLD)))
    for i in range(15):   # rudraksha mala
        a = math.pi * (0.1 + 0.8 * i / 14); c.drawCircle(math.cos(a) * 95, -700 + tired * 20 + math.sin(a) * 150, 11, P(C('#6A3A1A')))
    ap = P(C(JFUR), 60)
    def paw(px, py, r=40):
        c.drawCircle(px, py, r, P(C(JFUR))); c.drawCircle(px, py + 6, r * .5, P(C('#2E1A10')))
        for k in (-1, 0, 1): c.drawCircle(px + k * r * .45, py - r * .55, r * .2, P(C('#2E1A10')))
    sy = -680 + tired * 20
    if pose == 'fight':
        dx = -20 * push
        c.drawLine(-150, sy, -260 + dx, sy - 20, ap); c.drawLine(-260 + dx, sy - 20, -330 + dx, -680, ap); paw(-335 + dx, -685)
        c.drawLine(150, sy, 235, -560, ap); c.drawLine(235, -560, 190, -740, ap); paw(190, -748, 36)   # guard arm
        c.drawLine(-241, sy - 30, -229, sy - 10, P(C(GOLD), 16)); c.drawLine(206, -592, 220, -576, P(C(GOLD), 16))
    elif pose == 'namaste':
        for sx in (-1, 1): c.drawLine(sx * 150, sy, sx * 120, -520, ap); c.drawLine(sx * 120, -520, sx * 28, -600, ap)
        pm = skia.Path(); pm.moveTo(0, -700); pm.quadTo(50, -620, 36, -560); pm.lineTo(-36, -560); pm.quadTo(-50, -620, 0, -700); pm.close()
        c.drawPath(pm, P(C(JFUR2))); c.drawLine(0, -690, 0, -565, P(C('#2E1A10'), 4))
        for sx in (-1, 1): c.drawLine(sx * 128, -560, sx * 140, -540, P(C(GOLD), 16))
    else:   # offer: both paws raised up-left holding the mani
        for sx, ox in ((-1, -40), (1, 40)):
            c.drawLine(sx * 150, sy, sx * 120 - 140, -620, ap); c.drawLine(sx * 120 - 140, -620, -230 + ox * 0.6, -820, ap); paw(-230 + ox * 0.6, -825, 34)
    # head
    hy = cy
    for sx in (-1, 1):
        c.drawCircle(sx * 92, hy - 92, 40, P(C(JFUR))); c.drawCircle(sx * 92, hy - 92, 22, P(C(JFUR2)))
    c.drawCircle(0, hy, 120, P(C(JFUR)))
    c.drawOval(skia.Rect(-72, hy + 6, 72, hy + 110), P(C(JMUZ)))
    c.drawOval(skia.Rect(-26, hy + 18, 26, hy + 50), P(C('#1A0E08')))
    c.drawCircle(-8, hy + 26, 5, P(C('#FFFFFF', 160)))
    mpth = skia.Path(); mpth.moveTo(-26, hy + 78); mpth.quadTo(0, hy + (94 if pose != 'fight' else 82), 26, hy + 78); c.drawPath(mpth, P(C('#3A1A08'), 5))
    c.drawLine(0, hy + 50, 0, hy + 78, P(C('#3A1A08'), 4))
    ey = hy - 28
    for sx in (-1, 1):
        ex = sx * 48
        if pose == 'namaste' and tears == 0:
            c.drawArc(skia.Rect(ex - 18, ey - 10, ex + 18, ey + 12), 15, 150, False, P(C('#1A0E08'), 5))
        else:
            c.drawCircle(ex, ey, 17, P(C('#FFFFFF'))); c.drawCircle(ex + look * 6, ey, 11, P(C('#1A0E08'))); c.drawCircle(ex + look * 6 + 4, ey - 4, 3, P(C('#FFFFFF')))
            if tired > 0: c.drawLine(ex - 20, ey - 8, ex + 20, ey - 8, P(C(JFUR), 10 * tired))
        bw = skia.Path(); bw.moveTo(ex - sx * 4 - 26, ey - 24); bw.quadTo(ex, ey - 44 + (8 if pose == 'fight' and sx * look > 0 else 0), ex + 26, ey - 26)   # white old-age brows
        c.drawPath(bw, P(C('#F2EEE6'), 11))
    bd = skia.Path(); bd.moveTo(-56, hy + 92); bd.quadTo(-40, hy + 150, 0, hy + 162); bd.quadTo(40, hy + 150, 56, hy + 92)   # soft white old-age beard
    bd.quadTo(0, hy + 122, -56, hy + 92); bd.close(); c.drawPath(bd, P(C('#EDE8DE')))
    c.drawOval(skia.Rect(-72, hy + 6, 72, hy + 106), P(C(JMUZ)))
    c.drawOval(skia.Rect(-26, hy + 18, 26, hy + 50), P(C('#1A0E08'))); c.drawCircle(-8, hy + 26, 5, P(C('#FFFFFF', 160)))
    c.drawPath(mpth, P(C('#3A1A08'), 5)); c.drawLine(0, hy + 50, 0, hy + 78, P(C('#3A1A08'), 4))
    if tears > 0:
        for j, sx in enumerate((-1, 1)):
            ph = (t * 0.7 + j * 0.5) % 1.0; tx = sx * 48; ty = ey + 18 + ph * 60
            tp = skia.Path(); tp.moveTo(tx, ty - 12); tp.quadTo(tx + 8, ty + 2, tx, ty + 8); tp.quadTo(tx - 8, ty + 2, tx, ty - 12)
            c.drawPath(tp, P(C('#BFE9FF', int(235 * tears))))
    crown(c, hy - 60, 56, 85)
    c.restore()

def sparks(c, x, y, t, a=1.0, n=10, seed=3):
    """impact sparks where the two grips meet (gold, divine, not violent)."""
    for i in range(n):
        rr = random.Random(seed * 41 + i); q = (t * rr.uniform(1.6, 2.6) + rr.uniform(0, 1)) % 1
        ang = rr.uniform(0, math.tau); d = 30 + 170 * q
        c.drawCircle(x + math.cos(ang) * d, y + math.sin(ang) * d, rr.uniform(4, 9) * (1 - q), P(C('#FFE082', int(255 * a * (1 - q)))))
    glow(c, x, y, 120, '#FFE7A8', 0.55 * a * (0.7 + 0.3 * math.sin(t * 15)))

def pebbles(c, t, n=8, y0=60, y1=1300, seed=7):
    for i in range(n):
        rr = random.Random(seed * 13 + i); q = (t * rr.uniform(0.7, 1.2) + rr.uniform(0, 1)) % 1
        x = rr.uniform(80, W - 80); y = lerp(y0, y1, q * q)
        c.drawCircle(x, y, rr.uniform(7, 14), P(C('#3A2018')))

def dust(c, t, x, y, a=0.5):
    for k in range(4):
        q = (t * 0.9 + k / 4) % 1
        c.save(); c.translate(x + (k - 1.5) * 150 + q * 60 * (1 if k > 1 else -1), y - q * 60); c.scale(1, 0.4)
        glow(c, 0, 0, 120 + 80 * q, '#E8C89A', a * (1 - q)); c.restore()

def fight(c, t, kx, jx, gy, ks, js, seed=3):
    """Krishna (left) and Jambavan ji (right) locked hand to paw; the grip sways back and forth."""
    sw = 28 * math.sin(t * 4.2) + 8 * math.sin(t * 11)
    dust(c, t, (kx + jx) / 2, gy - 10, 0.5)
    krishna(c, kx + sw, gy, ks, t, arms='fight', mood='calm', look=1.0)
    jambavan(c, jx + sw, gy, js, t, pose='fight', look=-1.0, push=math.sin(t * 4.2))
    sparks(c, kx + sw + 264 * ks, gy - 700 * ks, t, 1.0, seed=seed)

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK (v4): the 28-day fight already happening - Krishna and Jambavan ji locked in combat in the mani-lit cave,
    sparks at the grip, pebbles falling from the roof."""
    cave_bg(c, t)
    mani(c, 140, 640, 0.8, t)
    fight(c, t, 275, 805, 1460, 0.98, 1.0)
    pebbles(c, t + 0.35)

def hook_title(c, t, a=1.0):
    """v4: ONE line, fully visible on frame 1; the voice says the same words first."""
    draw_img(c, T('h1', '28 दिन का युद्ध?', 104, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=11), W / 2, 240, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -300)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((575, 250), (75, 190)))
    else:
        hook_title(c, t); qmarks(c, t, 0.2, pos=((570, 470), (90, 430)))

def s_aarop(c, t, Tt, L):
    """Dwarka sabha: Satrajit points at Krishna - the mani is gone (a faint outline with a question mark)."""
    palace_bg(c, t)
    jab = 0.5 + 0.5 * math.sin(t * 6)
    prince(c, 820, 1330, 0.74, t, skin='#E8B88A', dhoti='#1565C0', sash='#6A1B9A', mood='stern', bow=False, look=-1,
           point=(-260 - 30 * jab, -700))
    prince(c, 980, 1340, 0.6, t, skin='#D9A57A', dhoti='#2E7D32', sash='#FF8F00', mood='stern', bow=False, look=-1)
    krishna(c, 330, 1330, 0.82, t, arms='bless', mood='calm', look=1.0)
    gx, gy_ = 560, 520 + 10 * math.sin(t * 3)   # the missing mani: a ghost outline
    c.save(); c.translate(gx, gy_)
    hx = skia.Path()
    for k in range(6):
        ang = math.radians(60 * k - 90); (hx.moveTo if k == 0 else hx.lineTo)(math.cos(ang) * 60, math.sin(ang) * 60)
    hx.close(); c.drawPath(hx, P(C('#FFE082', 200), 6)); c.restore()
    draw_img(c, T('qm', '?', 120, fill=(255, 214, 64, 255), stroke=(80, 40, 0, 255), sw=8), gx, gy_ + 4, 1, 0.9 + 0.1 * math.sin(t * 5))
    label(c, 'l_a', 'झूठा आरोप!', t, 140, fill=(255, 140, 110, 255), stroke=(90, 10, 0, 255), y=200)

def s_gufa(c, t, Tt, L):
    """wide cave shot: the fight goes on day and night - day counter 1 -> 28, sky in the cave mouth turns day/night."""
    q = clamp((t - 0.3) / max(Tt - 0.6, 0.1)); day = 1 + int(round(q * 27))
    cave_bg(c, t, day=1.0 if (day % 2) else 0.0)
    mani(c, 940, 600, 0.6, t)
    fight(c, t * 1.2, 330, 790, 1340, 0.8, 0.82, seed=5)
    draw_img(c, T(('day', day), f'दिन {day}', 96, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), sw=9), W / 2, 380, 1, 1.0 + 0.06 * (1 - ((t * 3) % 1)))
    label(c, 'l_g', 'जाम्बवान!', t, 140, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def see_time(L): return L[0][0] + (L[0][1] - L[0][0]) * 0.45

def s_reveal(c, t, Tt, L):
    """close-up: tired Jambavan ji looks up - and in Krishna he sees his Prabhu Ram (Ram ji fades in over Krishna,
    bow in hand, golden light). Deity close-up rule."""
    at = see_time(L); k = ease(clamp((t - at) / 0.5))
    cave_bg(c, t, mouth=True)
    light_rays(c, 440, 760, t, 0.25 + 0.4 * k, col='#FFF3B0')
    glow(c, 440, 820, 520, '#FFF3B0', 0.25 + 0.35 * k)
    if k < 1:   # cross-fade Krishna -> Ram ji (so the mor-pankh does not show on Ram ji's crown)
        c.saveLayerAlpha(None, int(255 * (1 - k)))
        krishna(c, 440, 1880, 1.32, t, arms='bless', mood='calm', aura=0.6, look=1.0)
        c.restore()
    if k > 0:
        c.saveLayerAlpha(None, int(255 * k))
        prince(c, 440, 1880, 1.34, t, skin=RAMSKIN, dhoti='#FFC107', sash='#E65100', mood='calm', aura=1.0, bless=True, look=1.0)
        c.restore()
    jambavan(c, 900, 1420, 0.58, t, pose='namaste' if t > at else 'fight', tired=0.0 if t > at else 1.0, look=-1.0,
             tears=k, push=0.0)
    label(c, 'l_r', 'प्रभु राम!' if t > at else 'थकान…', t if t <= at else t - at, 150, fill=(255, 214, 64, 255), stroke=(130, 20, 0, 255), y=200)

def s_mani(c, t, Tt, L):
    """Jambavan ji kneels and lays the Syamantak mani at Krishna's feet; Krishna blesses him; the mani rises in light."""
    cave_bg(c, t, bright=1.3)
    light_rays(c, 330, 700, t, 0.3, col='#FFF3B0')
    krishna(c, 320, 1330, 0.86, t, arms='touch', mood='calm', aura=0.7, look=1.0)
    jambavan(c, 700, 1330, 0.84, t, pose='offer', look=-1.0, tears=0.5)
    q = ease(clamp((t - 0.4) / 1.2))
    mani(c, lerp(700 - 230 * 0.84, 520, q), lerp(1330 + 230 * 0.84 - 825 * 0.84 - 40, 620, q), 0.7 + 0.2 * q, t)
    if q >= 1:
        for j in range(6):
            ang = j / 6 * math.tau + t * 2; sparkle(c, 520 + math.cos(ang) * 150, 620 + math.sin(ang) * 110, 16, 0.8)
    label(c, 'l_m', 'स्यमंतक मणि', t, 130, fill=(255, 236, 200, 255), stroke=(120, 30, 0, 255), y=200)

def s_lesson(c, t, Tt, L):
    """one-line seekh over Krishna blessing Jambavan ji."""
    vaikunth_bg(c, t)
    krishna(c, 420, 1640, 0.98, t, arms='bless', mood='calm', aura=1.0, look=1.0)
    jambavan(c, 820, 1640, 0.7, t, pose='namaste', look=-1.0)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#D84315'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(200, 60, 20, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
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

FN = dict(hook=s_hook, aarop=s_aarop, gufa=s_gufa, reveal=s_reveal, mani=s_mani, lesson=s_lesson, outro=s_outro)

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

