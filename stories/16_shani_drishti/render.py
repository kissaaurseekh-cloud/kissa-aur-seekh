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
        tail = {'lesson': 0.4, 'reveal': 0.3, 'sleep': 0.4, 'hook': 0.1}.get(sid, 0.12)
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






# ================= story 16: Shani Dev's lowered gaze (Brahma Puran) =================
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

def calm_face(c, cx, cy, r, skin, mood='calm', talk=False, t=0.0, look=0.0, tilak='#C62828', closed=False, line='#2B1A0E', mouth_on=True):
    c.drawCircle(cx, cy, r, P(C(skin)))
    c.drawCircle(cx - r * .95, cy + 5, r * .2, P(C(skin))); c.drawCircle(cx + r * .95, cy + 5, r * .2, P(C(skin)))
    ey = cy - r * .1
    for ex in (cx - r * .36, cx + r * .36):
        if closed:
            c.drawArc(skia.Rect(ex - r * .19, ey - r * .1, ex + r * .19, ey + r * .1), 15, 150, False, P(C(line), 5 * max(1, r / 80))); continue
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
        if mood == 'stern': c.drawLine(o, by - r * .1, i_, by + r * .07, bp)
        else:
            bp2 = skia.Path(); bp2.moveTo(o, by + 2); bp2.quadTo((o + i_) / 2, by - 8, i_, by); c.drawPath(bp2, bp)
    c.drawPath(nose(cx, cy, r), P(C('#000000', 45), 4))
    if mouth_on: mouth(c, cx, cy + r * .42, r, {'calm': 'happy', 'stern': 'neutral'}[mood], talk, t)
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

def crown_at(c, cx, cy, r, col=GOLD, gem='#E53935', tall=1.0):
    """crown sized for a head of radius r centred at (cx, cy)."""
    c.save(); c.translate(cx, cy); c.scale(r / 78, r / 78); crown(c, -22, 62, 100 * tall, col, gem); c.restore()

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
    c.drawLine(lerp(x0, x1, .72) - 2, lerp(y0, y1, .72) - 8, lerp(x0, x1, .72) + 2, lerp(y0, y1, .72) + 8, P(C(band), 12))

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

def _hair_back(cy):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(-100, cy - 60, 100, cy + 240), 60, 60)); return p

def word_card(c, key, txt, x, y, a, size=100, strike=0.0, fill=(255, 255, 255, 255), stroke=(120, 20, 20, 255), scale=1.0):
    if a <= 0: return
    img = T(key, txt, size, fill=fill, stroke=stroke, sw=10)
    draw_img(c, img, x, y, a, scale)
    if strike > 0:
        w = img.width() * scale * 0.5
        c.drawLine(x - w, y + 30, x - w + 2 * w * ease(strike), y - 30 + 0, P(C('#FF1744', int(255 * a)), 16))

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


# ---------- Shani Dev: deep indigo-dark skin, dark blue dhoti, gold crown with a blue sapphire (neelam), sword, crow vahan ----------
SSK = '#3A4A86'; SLINE = '#090B1C'
def shani_face(c, cx, cy, r, t, eyes='down', talk=False, mood='calm'):
    c.drawCircle(cx, cy, r, P(C(SSK)))
    c.drawCircle(cx - r * .95, cy + 5, r * .2, P(C(SSK))); c.drawCircle(cx + r * .95, cy + 5, r * .2, P(C(SSK)))
    ey = cy - r * .1; lw = 4 * max(1, r / 80)
    for ex in (cx - r * .36, cx + r * .36):
        if eyes == 'closed':
            c.drawArc(skia.Rect(ex - r * .19, ey - r * .1, ex + r * .19, ey + r * .1), 15, 150, False, P(C(SLINE), lw * 1.2)); continue
        e = skia.Path(); e.moveTo(ex - r * .2, ey); e.quadTo(ex, ey - r * .17, ex + r * .2, ey); e.quadTo(ex, ey + r * .11, ex - r * .2, ey)
        c.drawPath(e, P(C('#FFFFFF')))
        c.save(); c.clipPath(e, skia.ClipOp.kIntersect, True)
        if eyes == 'down':   # half-lowered lids, eyes turned down and to the side (the "tedhi nazar")
            c.drawCircle(ex + r * .05, ey + r * .045, r * .09, P(C('#0A0816')))
            c.drawRect(skia.Rect(ex - r * .3, ey - r * .3, ex + r * .3, ey - r * .015), P(C(SSK)))
        else:
            c.drawCircle(ex, ey - r * .015, r * .09, P(C('#0A0816')))
        c.restore()
        if eyes == 'down':
            lid = skia.Path(); lid.moveTo(ex - r * .22, ey - r * .005); lid.quadTo(ex, ey - r * .05, ex + r * .22, ey - r * .005)
        else:
            lid = skia.Path(); lid.moveTo(ex - r * .23, ey + 1); lid.quadTo(ex, ey - r * .19, ex + r * .23, ey + 1)
        c.drawPath(lid, P(C(SLINE), lw))
    by = ey - r * .3; bp = P(C(SLINE), 5 * max(1, r / 80))
    for sx in (-1, 1):
        o, i_ = cx + sx * r * .56, cx + sx * r * .16
        if mood == 'stern': c.drawLine(o, by - r * .08, i_, by + r * .05, bp)
        else:
            bp2 = skia.Path(); bp2.moveTo(o, by + 2); bp2.quadTo((o + i_) / 2, by - r * .1, i_, by); c.drawPath(bp2, bp)
    c.drawPath(nose(cx, cy, r), P(C('#000000', 70), lw))
    my = cy + r * .44
    if talk and math.sin(t * 12) > 0: c.drawOval(skia.Rect(cx - r * .14, my, cx + r * .14, my + r * .16), P(C('#2A0A10')))
    elif eyes == 'down': c.drawLine(cx - r * .14, my + r * .04, cx + r * .14, my + r * .04, P(C('#1A0810'), lw))   # serene, not smiling
    else: c.drawArc(skia.Rect(cx - r * .2, my - r * .12, cx + r * .2, my + r * .08), 35, 110, False, P(C('#1A0810'), lw))
    tp = skia.Path(); tp.moveTo(cx - r * .09, cy - r * .64); tp.lineTo(cx, cy - r * .32); tp.lineTo(cx + r * .09, cy - r * .64)
    c.drawPath(tp, P(C('#E53935')))
    for sx in (-1, 1):
        c.drawCircle(cx + sx * r * 1.0, cy + r * .32, r * .17, P(C('#FFC107'))); c.drawCircle(cx + sx * r * 1.0, cy + r * .32, r * .07, P(C('#1565C0')))

def sword(c, x, y0, y1, s=1.0):
    """upright sword, hilt at y0 (in hand), tip at y1 (above)."""
    bl = skia.Path(); bl.moveTo(x - 14 * s, y0 - 30 * s); bl.lineTo(x - 12 * s, y1 + 40 * s); bl.lineTo(x, y1); bl.lineTo(x + 12 * s, y1 + 40 * s); bl.lineTo(x + 14 * s, y0 - 30 * s); bl.close()
    c.drawPath(bl, P(C('#CFD8E6'))); c.drawLine(x, y0 - 35 * s, x, y1 + 30 * s, P(C('#8A9AB5'), 3 * s))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 42 * s, y0 - 38 * s, x + 42 * s, y0 - 22 * s), 8, 8), P(C('#E0B44A')))
    c.drawRect(skia.Rect(x - 9 * s, y0 - 24 * s, x + 9 * s, y0 + 40 * s), P(C('#5A2A10')))
    c.drawCircle(x, y0 + 46 * s, 11 * s, P(C('#E0B44A')))

def shani(c, x, gy, s=1.0, t=0.0, pose='stand', eyes='down', aura=0.0, talk=False, mood='calm', sword_on=True):
    """Shani Dev. pose: stand (abhay mudra + sword) / sit (dhyan, hands joined)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    if pose == 'sit': c.translate(0, 200)
    cy = -760
    if aura > 0:
        glow(c, 0, cy + 60, 430, '#6F8BFF', 0.55 * aura)
        c.drawCircle(0, cy - 10, 200 + 6 * math.sin(t * 3), P(C('#9FB4FF', int(170 * aura)), 7))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-96, cy - 40, 96, cy + 150), 40, 40), P(C('#0A0814')))   # long hair behind
    if pose == 'sit':
        c.save(); c.scale(1.25, 1.0); body(c, SSK, '#1E3A8A', '#0B0F2E', border='#F2C14E', kneel=True); c.restore()
    else:
        body(c, SSK, '#1E3A8A', '#0B0F2E', border='#F2C14E')
    for i in range(3): c.drawArc(skia.Rect(-80 - i * 14, -640, 80 + i * 14, -520 + i * 20), 15, 150, False, P(C('#FFC107' if i % 2 else '#F2C14E'), 7))
    if pose == 'sit':
        arm(c, SSK, -100, -600, -14, -520, 32); arm(c, SSK, 100, -600, 14, -520, 32)
        hp_ = skia.Path(); hp_.moveTo(-20, -505); hp_.lineTo(0, -610); hp_.lineTo(20, -505); hp_.close(); c.drawPath(hp_, P(C(SSK)))
    else:
        if sword_on:
            arm(c, SSK, -96, -600, -160, -450); sword(c, -160, -450, -930)
            c.drawOval(skia.Rect(-190, -480, -130, -420), P(C(SSK)))
        else:
            arm(c, SSK, -96, -600, -120, -440)
        arm(c, SSK, 96, -600, 170, -760)   # abhay mudra
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(145, -850, 195, -770), 20, 20), P(C(SSK)))
        c.drawCircle(170, -800, 7, P(C('#FFC107')))
    shani_face(c, 0, cy, 78, t, eyes, talk, mood)
    hp = skia.Path(); hp.moveTo(-80, cy - 5); hp.quadTo(-82, cy - 92, 0, cy - 86); hp.quadTo(82, cy - 92, 80, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 60); hp.quadTo(-40, cy - 66, -80, cy - 5)
    c.drawPath(hp, P(C('#0A0814')))
    crown_at(c, 0, cy, 78, col='#F2C14E', gem='#1565C0', tall=1.15)
    glow(c, 0, cy - 120, 30, '#90CAF9', 0.6 + 0.3 * math.sin(t * 4))   # neelam sparkle
    c.restore()

def crow(c, x, y, s=1.0, t=0.0, facing=1, fly=True):
    """Shani Dev's vahan: a big black crow with a soft blue rim light."""
    c.save(); c.translate(x, y); c.scale(s * facing, s)
    glow(c, 0, 0, 170, '#7F9CFF', 0.25)
    rim = P(C('#8FA4E0'), 3)
    tail = skia.Path(); tail.moveTo(-60, -5); tail.lineTo(-150, -30); tail.lineTo(-140, 0); tail.lineTo(-150, 28); tail.close()
    c.drawPath(tail, P(C('#12121A'))); c.drawPath(tail, rim)
    if fly:
        f = math.sin(t * 6 + 1.2)
        for k, col in ((0, '#1C1C26'), (1, '#12121A')):
            w = skia.Path(); w.moveTo(-30 + 20 * k, -10)
            tipy = -150 * f if k == 0 else -120 * f - 10
            w.quadTo(-30 + 20 * k, tipy * .6 - 20, -110 + 30 * k, tipy - 10); w.quadTo(-10 + 20 * k, tipy * .3, 40, -5); w.close()
            c.drawPath(w, P(C(col))); c.drawPath(w, rim)
    bd = skia.Path(); bd.addOval(skia.Rect(-75, -38, 70, 38)); c.drawPath(bd, P(C('#15151E'))); c.drawPath(bd, rim)
    if not fly:
        wg = skia.Path(); wg.moveTo(-50, -20); wg.quadTo(10, -40, 45, -5); wg.quadTo(0, 20, -60, 10); wg.close(); c.drawPath(wg, P(C('#0E0E16'))); c.drawPath(wg, rim)
        for lx in (-10, 15): c.drawLine(lx, 35, lx, 80, P(C('#3A3A44'), 6))
    c.drawCircle(72, -30, 34, P(C('#15151E'))); c.drawCircle(72, -30, 34, rim)
    bk = skia.Path(); bk.moveTo(98, -40); bk.lineTo(148, -24); bk.lineTo(98, -14); bk.close(); c.drawPath(bk, P(C('#4A4A58')))
    c.drawCircle(84, -38, 8, P(C('#FFFFFF'))); c.drawCircle(86, -38, 4, P(C('#000000')))
    c.restore()

def saturn(c, x, y, r, t):
    """Shani graha: golden ringed planet."""
    glow(c, x, y, r * 2.2, '#FFE0A0', 0.25)
    c.save(); c.translate(x, y); c.rotate(-18 + 2 * math.sin(t * .8))
    ring = skia.Rect(-r * 2.1, -r * .45, r * 2.1, r * .45)
    c.drawOval(ring, P(C('#E8D2A0', 200), r * .14))
    c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, -r), skia.Point(0, r)], [C('#F2D59A'), C('#B8884A'), C('#7A5A30')])))
    c.save(); c.clipPath(skia.Path().addCircle(0, 0, r), skia.ClipOp.kIntersect, True)
    for k in (-0.45, -0.1, 0.3): c.drawRect(skia.Rect(-r, k * r, r, k * r + r * .12), P(C('#8A6030', 90)))
    c.restore()
    c.save(); c.clipRect(skia.Rect(-r * 2.3, 0, r * 2.3, r)); c.drawOval(ring, P(C('#F5E2B8'), r * .14)); c.restore()
    c.restore()

def night_bg(c, t, top='#070A2A', mid='#1C1A52', bot='#3A1A4A'):
    grad_bg(c, top, mid, bot, 1400); twinkle(c, t, 1.0, 1100)
    hp = skia.Path(); hp.moveTo(0, 1250)
    for i in range(13): hp.lineTo(i * 90, 1200 - 50 * math.sin(i * 0.9) - 25 * (i % 2))
    hp.lineTo(W, 1320); hp.lineTo(0, 1320); hp.close(); c.drawPath(hp, P(C('#140C26')))
    c.drawRect(skia.Rect(0, 1310, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1310), skia.Point(0, H)], [C('#2A1A3A'), C('#0A0612')])))

# ---------- his wife (Chitrarath's daughter, a Gandharva princess): red-maroon sari, gold border, small tiara ----------
WSK = '#E2AC82'
def wife(c, x, gy, s=1.0, t=0.0, pose='thali', mood='calm', talk=False, look=1.0, glw=0.0):
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    c.drawPath(_hair_back(cy), P(C('#140A14')))
    body(c, WSK, '#9A1238', '#C2185B', border='#F2C14E')
    sh = skia.Path(); sh.moveTo(-102, -620); sh.quadTo(-40, -560, 60, -430); sh.lineTo(100, -440); sh.lineTo(102, -620); sh.close()
    c.drawPath(sh, P(C('#B0123A'))); c.drawPath(sh, P(C('#F2C14E'), 6))
    for i in range(9):
        a = math.pi * (0.15 + 0.7 * i / 8); c.drawCircle(math.cos(a) * 60, -640 + math.sin(a) * 80, 8, P(C('#FFC107')))
    if pose == 'thali':
        arm(c, WSK, -96, -600, -50, -520); arm(c, WSK, 96, -600, 70, -520)
        c.drawOval(skia.Rect(-110, -545, 130, -500), P(C('#E0B44A'))); c.drawOval(skia.Rect(-110, -545, 130, -500), P(C('#8A5A10'), 4))
        for k, col in ((-60, '#FF7043'), (-25, '#FFEB3B'), (85, '#E53935')): c.drawCircle(k, -535, 14, P(C(col)))
        fl = 0.85 + 0.15 * math.sin(t * 13)
        glow(c, 30, -580, 90 * fl, '#FFB74D', 0.6)
        c.drawOval(skia.Rect(8, -548, 52, -530), P(C('#C07020')))
        fp = skia.Path(); fp.moveTo(20, -546); fp.quadTo(30, -590 - 8 * fl, 40, -546); fp.close(); c.drawPath(fp, P(C('#FFE082')))
    elif pose == 'curse':
        arm(c, WSK, -96, -600, -120, -440)
        arm(c, WSK, 96, -600, 290, -650)
        c.drawOval(skia.Rect(280, -680, 345, -625), P(C(WSK)))
        if glw > 0:
            glow(c, 320, -655, 170, '#FF6D00', 0.8 * glw); glow(c, 320, -655, 70, '#FFF3B0', 0.9 * glw)
    else:   # stand: hands joined softly
        arm(c, WSK, -96, -600, -16, -520, 28); arm(c, WSK, 96, -600, 16, -520, 28)
    calm_face(c, 0, cy, 74, WSK, 'stern' if mood == 'stern' else 'calm', talk, t, look, tilak=None, line='#2A1408', mouth_on=(mood != 'sad'))
    if mood == 'sad': mouth(c, 0, cy + 74 * .42, 74, 'sad', False, t)
    c.drawCircle(0, cy - 44, 7, P(C('#D50000')))
    hp = skia.Path(); hp.moveTo(-76, cy - 5); hp.quadTo(-80, cy - 90, 0, cy - 84); hp.quadTo(80, cy - 90, 76, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 58); hp.quadTo(-40, cy - 66, -76, cy - 5)
    c.drawPath(hp, P(C('#140A14')))
    for sx in (-1, 1): c.drawCircle(sx * 76, cy + 22, 12, P(C('#FFC107')))
    crown_at(c, 0, cy, 74, col='#F2C14E', gem='#E91E63', tall=0.6)
    c.restore()

def devotee(c, x, gy, s=1.0, t=0.0, col='#7A3A1A'):
    """small villager with folded hands and a diya (safe under Shani Dev's lowered gaze)."""
    c.save(); c.translate(x, gy); c.scale(s, s)
    b = skia.Path(); b.moveTo(-55, 0); b.lineTo(-40, -150); b.quadTo(0, -170, 40, -150); b.lineTo(55, 0); b.close(); c.drawPath(b, P(C(col)))
    c.drawCircle(0, -195, 42, P(C('#C98A5E'))); c.drawArc(skia.Rect(-44, -240, 44, -170), 180, 180, True, P(C('#1A0E08')))
    for ex in (-14, 14): c.drawArc(skia.Rect(ex - 8, -200, ex + 8, -190), 15, 150, False, P(C('#2B1A0E'), 3))
    c.drawArc(skia.Rect(-12, -185, 12, -170), 20, 140, False, P(C('#5A1E10'), 3))
    c.drawLine(-30, -130, 0, -100, P(C('#C98A5E'), 16)); c.drawLine(30, -130, 0, -100, P(C('#C98A5E'), 16))
    fl = 0.85 + 0.15 * math.sin(t * 13 + x)
    glow(c, 0, -60, 80 * fl, '#FFB74D', 0.55)
    c.drawOval(skia.Rect(-24, -60, 24, -44), P(C('#C07020')))
    fp = skia.Path(); fp.moveTo(-8, -58); fp.quadTo(0, -92 - 6 * fl, 8, -58); fp.close(); c.drawPath(fp, P(C('#FFE082')))
    c.restore()

def krishna_vision(c, x, y, r, t, a=1.0):
    """what Shani Dev sees in his dhyan: Shri Krishna with flute inside a golden halo."""
    if a <= 0: return
    c.saveLayerAlpha(None, int(255 * a))
    glow(c, x, y, r * 1.5, '#FFE7A8', 0.7)
    c.drawCircle(x, y, r, P(C('#FFF3D6', 70))); c.drawCircle(x, y, r, P(C('#FFD54F'), 6))
    c.save(); c.clipPath(skia.Path().addCircle(x, y, r - 3), skia.ClipOp.kIntersect, True)
    ks = r / 190; krishna(c, x, y + 760 * ks + r * .08, ks, t, 'flute', 0.0)
    c.restore(); c.restore()

def thought_dots(c, x0, y0, x1, y1, a=1.0):
    for k, rr in enumerate((10, 15, 21)):
        u = (k + 1) / 4; c.drawCircle(lerp(x0, x1, u), lerp(y0, y1, u), rr, P(C('#FFE7A8', int(220 * a))))

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK RULE: Shani Dev's face fills the screen, eyes lowered and turned aside, crow circling - from frame 1."""
    night_bg(c, t)
    saturn(c, 180, 560, 78, t)
    light_rays(c, 540, 860, t, 0.55, col='#9FB4FF', n=14, L=900)
    c.save(); c.rotate(1.2 * math.sin(t * 1.3), 540, 900)
    shani(c, 540, 2730, 2.4, t, 'stand', 'down', aura=1.0, sword_on=False)
    c.restore()
    crow(c, 250 + 50 * math.sin(t * 1.4), 1260 + 30 * math.cos(t * 1.4), 0.95, t, facing=1)

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'शनि देव की', 124, fill=(255, 255, 255, 255), stroke=(20, 10, 50, 255), sw=12), W / 2, 200, a)
    draw_img(c, T('h2', 'नज़र टेढ़ी क्यों?', 146, fill=(255, 214, 64, 255), stroke=(40, 20, 90, 255), sw=13), W / 2, 365, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -230)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((990, 820), (90, 720)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((990, 1010), (90, 880)))

def s_dhyan(c, t, Tt, L):
    palace_bg(c, t)
    shani(c, 730, 1290, 0.9, t, 'sit', 'closed', aura=0.6)
    va = ease((t - 0.2) / 0.5)
    krishna_vision(c, 800, 420, 140, t, va)
    thought_dots(c, 760, 600, 800, 420 + 140, va)
    k = ease(t / 1.3)
    wife(c, lerp(60, 270, k), 1320 - 10 * abs(math.sin(t * 6)) * (1 - k), 0.64, t, 'thali', 'calm', False, 1.0)
    label(c, 'l_dh', 'कृष्ण ध्यान', t, 120, fill=(255, 236, 170, 255), stroke=(40, 30, 120, 255), y=190)

def s_wait(c, t, Tt, L):
    palace_bg(c, t)
    for i in range(3):   # sun and moon race across the windows: hours pass
        ang = math.pi * ((t * 0.9 + i * 0.66) % 2)
        if ang < math.pi:
            x = 540 - 420 * math.cos(ang); y = 640 - 260 * math.sin(ang)
            if i % 2: c.drawCircle(x, y, 36, P(C('#FFF3D6')))
            else: glow(c, x, y, 90, '#FFD54F', 0.6); c.drawCircle(x, y, 40, P(C('#FFC107')))
    shani(c, 730, 1290, 0.9, t, 'sit', 'closed', aura=0.6)
    krishna_vision(c, 800, 420, 120, t, 0.8)
    thought_dots(c, 760, 600, 800, 540, 0.8)
    u = t / Tt
    wife(c, 270, 1320, 0.64, t, 'thali', 'sad' if u > 0.35 else 'calm', False, 1.0 if u < 0.6 else 0.0)
    label(c, 'l_wt', 'घंटों इंतज़ार', t, 120, fill=(230, 235, 255, 255), stroke=(30, 30, 100, 255), y=190)

def s_shraap(c, t, Tt, L):
    grad_bg(c, '#12041A', '#4A0E22', '#7A2010', 1500)
    u = (t - L[0][0]) / max(.1, L[0][1] - L[0][0])
    for i in range(10):   # embers rising
        q = (t * 0.5 + i / 10) % 1
        c.drawCircle(80 + i * 100 + 20 * math.sin(t * 2 + i), 1300 - 900 * q, 5, P(C('#FF9100', int(200 * math.sin(math.pi * q)))))
    shani(c, 810, 1300, 0.68, t, 'sit', 'closed' if u < 0.55 else 'open', aura=0.4)
    g = ease(u / 0.3)
    hx, hy = 300 + 320 * 0.82, 1340 - 655 * 0.82
    for i in range(16):   # curse energy flows from her hand to him
        q = (t * 1.1 + i / 16) % 1
        x = lerp(hx, 760, q); y = lerp(hy, 870, q) - 90 * math.sin(math.pi * q)
        sparkle(c, x, y, 15 * (1 - q * .4), g * math.sin(math.pi * q))
    wife(c, 300, 1340, 0.82, t, 'curse', 'stern', sp(L, 0, t), 1.0, glw=g)
    a = ease((u - 0.55) / 0.12)
    word_card(c, 'w_an', 'जिसे देखोगे… अनिष्ट!', W / 2, 400, a, 88, fill=(255, 220, 150, 255), stroke=(110, 10, 10, 255), scale=0.85 + 0.15 * a)
    label(c, 'l_sh', 'श्राप!', t, 140, fill=(255, 210, 160, 255), stroke=(130, 10, 10, 255), y=190)

def s_down(c, t, Tt, L):
    night_bg(c, t, '#0A0E36', '#28306A', '#4A2A5A')
    saturn(c, 160, 540, 60, t)
    light_rays(c, 540, 820, t, 0.5, col='#B0C4FF', n=12, L=700)
    shani(c, 540, 1340, 0.95, t, 'stand', 'down', aura=0.8)
    crow(c, 870, 1255, 0.65, t, facing=-1, fly=False)
    for x, gy, s_ in ((110, 1340, 0.75), (240, 1350, 0.68), (985, 1345, 0.72)):
        devotee(c, x, gy, s_, t, '#7A3A1A' if x < 200 else '#2E5A3A')
    label(c, 'l_dn', 'नज़र झुकी', t, 120, fill=(220, 230, 255, 255), stroke=(30, 30, 100, 255), y=190)

def s_lesson(c, t, Tt, L):
    """one-line seekh over Shani Dev and his wife standing together (time for our own people)."""
    night_bg(c, t, '#0A0E36', '#3A2A6A', '#7A3A4A')
    light_rays(c, 540, 1150, t, 0.4, col='#FFE7A8')
    shani(c, 360, 1820, 0.72, t, 'stand', 'open', aura=0.6, sword_on=False)
    wife(c, 740, 1830, 0.72, t, 'stand', 'calm', False, -1.0)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#FFF8EC', 235)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(60, 70, 1020, 560), 40, 40), P(C('#B8862A'), 6))
    draw_img(c, T('seekh', 'सीख', 100, fill=(150, 60, 10, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 160, 1)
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

FN = dict(hook=s_hook, dhyan=s_dhyan, wait=s_wait, shraap=s_shraap, down=s_down, lesson=s_lesson, outro=s_outro)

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

