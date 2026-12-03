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






# ================= story 15: Kumbhakarna's six-month sleep (Valmiki Ramayan, Uttar Kand) =================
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

# ---------- Kumbhakarna: giant rakshasa prince, dark skin, bushy hair, big moustache, small tusks, gold crown ----------
KSK = '#6A4A3C'; KLINE = '#1A0E08'
def kface(c, cx, cy, r, t, eyes='closed', talk=False, snore=0.0, look=0.0, mood='calm'):
    hair = skia.Path(); hair.addOval(skia.Rect(cx - r * 1.28, cy - r * 1.15, cx + r * 1.28, cy + r * .75))
    c.drawPath(hair, P(C('#140A10')))
    for k in range(9):   # curly locks
        ang = math.pi * (0.95 + 1.1 * k / 8)
        c.drawCircle(cx + math.cos(ang) * r * 1.18, cy - r * .2 + math.sin(ang) * r * .95, r * .22, P(C('#140A10')))
    calm_face(c, cx, cy, r, KSK, mood, False, t, look, tilak='#E53935', closed=(eyes == 'closed'), line=KLINE, mouth_on=False)
    my = cy + r * .48
    o = snore if not talk else (abs(math.sin(t * 12)) * .8 + .2)
    if o > 0.05:
        c.drawOval(skia.Rect(cx - r * .2, my - r * .05, cx + r * .2, my + r * .05 + r * .25 * o), P(C('#4A140C')))
    else:
        c.drawLine(cx - r * .2, my + r * .03, cx + r * .2, my + r * .03, P(C('#3A0E08'), max(4, r * .04)))
    for sx in (-1, 1):   # small white tusks at the mouth corners (dignified, not scary)
        tp = skia.Path(); tp.moveTo(cx + sx * r * .2, my + r * .06); tp.lineTo(cx + sx * r * .27, my - r * .14); tp.lineTo(cx + sx * r * .31, my + r * .06); tp.close()
        c.drawPath(tp, P(C('#FFF8E8')))
    for sx in (-1, 1):   # thick moustache curling up
        mp = skia.Path(); mp.moveTo(cx, my - r * .12); mp.quadTo(cx + sx * r * .32, my - r * .2, cx + sx * r * .5, my - r * .02)
        mp.quadTo(cx + sx * r * .62, my - r * .2, cx + sx * r * .52, my - r * .3)
        mp.quadTo(cx + sx * r * .6, my - r * .06, cx + sx * r * .42, my + r * .02); mp.quadTo(cx + sx * r * .25, my - r * .06, cx, my - r * .04); mp.close()
        c.drawPath(mp, P(C('#140A10')))
    for sx in (-1, 1):   # big gold kundal
        c.drawCircle(cx + sx * r * 1.0, cy + r * .3, r * .16, P(C('#FFC107'))); c.drawCircle(cx + sx * r * 1.0, cy + r * .3, r * .07, P(C('#E53935')))
    crown_at(c, cx, cy, r, col='#D4A030', gem='#2E7D32', tall=1.1)

def zzz(c, x, y, t, a=1.0, s=1.0):
    for k in range(3):
        ph = (t * 0.6 + k / 3) % 1
        sz = int(60 + 40 * k)
        img = T(('z', k), 'Z', sz, fill=(230, 240, 255, 255), stroke=(30, 30, 90, 255), sw=7)
        draw_img(c, img, x + 120 * ph * s + 30 * k, y - 260 * ph * s, a * math.sin(math.pi * ph), s)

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

def sleeping_giant(c, cx, cy, r, t, snore=None, eyes='closed', talk=False):
    """huge sleeping Kumbhakarna on a golden bed, belly rising and falling, head on a pillow."""
    br = 0.5 + 0.5 * math.sin(t * 2.4)   # breathing
    if snore is None: snore = 0.3 + 0.5 * br
    k = r / 200
    # bed frame + mattress
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(cx - 560 * k, cy + 330 * k, cx + 560 * k, cy + 560 * k), 30, 30), P(C('#B8862A')))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(cx - 540 * k, cy + 300 * k, cx + 540 * k, cy + 380 * k), 30, 30), P(C('#E8D2A8')))
    # pillow
    c.drawOval(skia.Rect(cx - 330 * k, cy - 230 * k, cx + 330 * k, cy + 180 * k), P(C('#B71C1C')))
    c.drawOval(skia.Rect(cx - 330 * k, cy - 230 * k, cx + 330 * k, cy + 180 * k), P(C(GOLD), 8 * k))
    # belly mound under a maroon-gold blanket
    bh = 300 * k * (1 + 0.05 * br)
    bp = skia.Path(); bp.moveTo(cx - 560 * k, cy + 360 * k)
    bp.cubicTo(cx - 480 * k, cy + 360 * k - bh, cx + 480 * k, cy + 360 * k - bh, cx + 560 * k, cy + 360 * k); bp.close()
    c.drawPath(bp, P(C(KSK)))
    blk = skia.Path(); blk.moveTo(cx - 560 * k, cy + 380 * k)
    blk.cubicTo(cx - 470 * k, cy + 380 * k - bh * .72, cx + 470 * k, cy + 380 * k - bh * .72, cx + 560 * k, cy + 380 * k); blk.close()
    c.drawPath(blk, P(C('#7A1430'))); c.drawPath(blk, P(C(GOLD), 10 * k))
    for i in range(5):   # gold necklaces on the chest
        c.drawArc(skia.Rect(cx - (150 + i * 22) * k, cy + 120 * k, cx + (150 + i * 22) * k, cy + (210 + i * 26) * k), 15, 150, False, P(C('#FFC107' if i % 2 else GOLD), 7 * k))
    for sx in (-1, 1):   # big hands resting on the belly
        c.drawOval(skia.Rect(cx + sx * 300 * k - 70 * k, cy + 250 * k - bh * .35, cx + sx * 300 * k + 70 * k, cy + 330 * k - bh * .35), P(C(KSK)))
        c.drawRect(skia.Rect(cx + sx * 300 * k - 72 * k, cy + 250 * k - bh * .35, cx + sx * 300 * k + 72 * k, cy + 270 * k - bh * .35), P(C(GOLD)))
    kface(c, cx, cy, r, t, eyes, talk, snore)

def brahma(c, x, gy, s=1.0, t=0.0, aura=0.0, talk=False, look=0.0):
    """Brahma ji: four heads (three seen), golden skin, white beard, red dhoti, Veda in one hand, blessing with the other, on a lotus."""
    BS = '#E9A65A'
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    if aura > 0:
        glow(c, 0, cy + 100, 420, '#FFE7A8', 0.7 * aura)
        c.drawCircle(0, cy - 10, 230, P(C('#FFD54F', int(170 * aura)), 8))
    lotus(c, 0, -10, 3.0, 1.0, 0.4, t)
    body(c, BS, '#C62828', '#FFB300', border='#FFD54F')
    arm(c, BS, -96, -600, -200, -470); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-260, -520, -150, -440), 8, 8), P(C('#8D3A12')))   # Veda
    c.drawRect(skia.Rect(-260, -490, -150, -476), P(C('#FFD54F')))
    arm(c, BS, 96, -600, 180, -760); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(155, -850, 205, -770), 20, 20), P(C(BS)))
    c.drawCircle(180, -800, 7, P(C('#D50000')))
    for sx in (-1, 1):   # side heads
        calm_face(c, sx * 98, cy + 8, 58, BS, 'calm', False, t, sx * 1.0, tilak=None, closed=True)
        bd = skia.Path(); bd.moveTo(sx * 98 - 46, cy + 30); bd.quadTo(sx * 98, cy + 140, sx * 98 + 46, cy + 30); bd.quadTo(sx * 98, cy + 70, sx * 98 - 46, cy + 30)
        c.drawPath(bd, P(C('#F5F5F5')))
        crown_at(c, sx * 98, cy + 8, 58, col='#F2C14E')
    calm_face(c, 0, cy, 76, BS, 'calm', talk, t, look, tilak='#D50000')
    bd = skia.Path(); bd.moveTo(-64, cy + 20); bd.quadTo(-50, cy + 150, 0, cy + 190); bd.quadTo(50, cy + 150, 64, cy + 20); bd.quadTo(30, cy + 62, 0, cy + 50); bd.quadTo(-30, cy + 62, -64, cy + 20)
    c.drawPath(bd, P(C('#FAFAFA')))
    if talk and math.sin(t * 12) > 0: c.drawOval(skia.Rect(-12, cy + 40, 12, cy + 56), P(C('#6A2414')))
    for sx in (-1, 1):
        mp = skia.Path(); mp.moveTo(0, cy + 30); mp.quadTo(sx * 30, cy + 22, sx * 46, cy + 40); mp.quadTo(sx * 26, cy + 34, 0, cy + 38); c.drawPath(mp, P(C('#FAFAFA')))
    crown_at(c, 0, cy, 76, col='#F2C14E', tall=1.2)
    c.restore()

def veena(c, x0, y0, x1, y1, s=1.0):
    c.drawLine(x0, y0, x1, y1, P(C('#8D4A14'), 18 * s))
    for u in (0.15, 0.3, 0.45, 0.6, 0.75): c.drawCircle(lerp(x0, x1, u), lerp(y0, y1, u), 4 * s, P(C('#FFD54F')))
    c.drawCircle(x0, y0, 62 * s, P(C('#A0521A'))); c.drawCircle(x0, y0, 62 * s, P(C('#FFD54F'), 5 * s))
    c.drawCircle(lerp(x0, x1, .85), lerp(y0, y1, .85) + 50 * s, 42 * s, P(C('#A0521A'))); c.drawCircle(lerp(x0, x1, .85), lerp(y0, y1, .85) + 50 * s, 42 * s, P(C('#FFD54F'), 4 * s))
    c.drawLine(x0, y0, x1, y1, P(C('#FFF3D6'), 2))

def saraswati(c, x, gy, s=1.0, t=0.0, aura=0.0, look=0.0, talk=False):
    """Maa Saraswati: white sari with gold border, crown, veena, on a white lotus."""
    SS = '#F0C9A0'
    c.save(); c.translate(x, gy); c.scale(s, s)
    cy = -760
    if aura > 0:
        glow(c, 0, cy + 120, 440, '#FFFDE7', 0.8 * aura)
        c.drawCircle(0, cy - 10, 200, P(C('#FFF59D', int(190 * aura)), 8))
    c.save(); c.translate(0, -10); c.scale(3.0, 3.0)
    for i in range(7):   # white lotus
        ang = -90 + (i - 3) * 25
        c.save(); c.rotate(ang + 90)
        pt = skia.Path(); pt.moveTo(0, 0); pt.quadTo(31, -38, 0, -70); pt.quadTo(-31, -38, 0, 0); pt.close()
        c.drawPath(pt, P(C('#FFFFFF'))); c.drawPath(pt, P(C('#F8BBD0'), 2)); c.restore()
    c.restore()
    c.drawPath(_hair_back(cy), P(C('#140A14')))
    body(c, SS, '#FAFAFA', '#FFFFFF', border='#E0B44A')
    sh = skia.Path(); sh.moveTo(-102, -620); sh.quadTo(-40, -560, 60, -430); sh.lineTo(100, -440); sh.lineTo(102, -620); sh.close()
    c.drawPath(sh, P(C('#FFFFFF'))); c.drawPath(sh, P(C('#E0B44A'), 5))
    veena(c, 150, -470, -150, -830, 1.0)
    arm(c, SS, -96, -600, -95, -700); arm(c, SS, 96, -600, 120, -500)
    for i in range(9):   # pearl mala
        a = math.pi * (0.15 + 0.7 * i / 8); c.drawCircle(math.cos(a) * 60, -640 + math.sin(a) * 80, 8, P(C('#FFFFFF')))
    calm_face(c, 0, cy, 74, SS, 'calm', talk, t, look, tilak=None, line='#2A1408')
    c.drawCircle(0, cy - 44, 7, P(C('#D50000')))   # bindi
    hp = skia.Path(); hp.moveTo(-76, cy - 5); hp.quadTo(-80, cy - 90, 0, cy - 84); hp.quadTo(80, cy - 90, 76, cy - 5); hp.quadTo(40, cy - 66, 0, cy - 58); hp.quadTo(-40, cy - 66, -76, cy - 5)
    c.drawPath(hp, P(C('#140A14')))
    for sx in (-1, 1): c.drawCircle(sx * 76, cy + 22, 12, P(C('#FFC107')))
    crown_at(c, 0, cy, 74, col='#F2C14E', gem='#1E88E5', tall=0.8)
    c.restore()

def _hair_back(cy):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(-100, cy - 60, 100, cy + 240), 60, 60)); return p

def indrasan(c, x, y, s=1.0, t=0.0, glw=1.0):
    """Indra's golden throne with a royal umbrella (chhatra)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    glow(c, 0, -80, 420, '#FFE082', 0.55 * glw)
    light_rays(c, 0, -120, t, 0.6 * glw, col='#FFF3B0', n=12, L=500)
    c.drawLine(0, -480, 0, -230, P(C('#B8862A'), 10))
    um = skia.Path(); um.moveTo(-200, -440); um.quadTo(0, -620, 200, -440); um.close(); c.drawPath(um, P(C('#FFFFFF')))
    c.drawPath(um, P(C(GOLD), 8))
    for i in range(9): c.drawCircle(-180 + i * 45, -440, 11, P(C('#E53935' if i % 2 else '#FFC107')))
    back = skia.Path(); back.moveTo(-170, 60); back.lineTo(-170, -260); back.quadTo(0, -400, 170, -260); back.lineTo(170, 60); back.close()
    c.drawPath(back, P(C('#E0B44A'))); c.drawPath(back, P(C('#8A5A10'), 6))
    c.drawCircle(0, -230, 40, P(C('#1E88E5'))); c.drawCircle(0, -230, 40, P(C('#FFE082'), 6))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-220, 20, 220, 120), 20, 20), P(C('#B71C1C'))); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-220, 20, 220, 120), 20, 20), P(C(GOLD), 8))
    for sx in (-1, 1):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(sx * 230 - 30, -60, sx * 230 + 30, 120), 14, 14), P(C('#D4A030')))
        c.drawCircle(sx * 230, -70, 34, P(C('#F2C14E')))
    for sx in (-1, 1): c.drawRect(skia.Rect(sx * 170 - 20, 120, sx * 170 + 20, 260), P(C('#B8862A')))
    c.restore()

def heaven_bg(c, t):
    grad_bg(c, '#1A2A6C', '#6A3A8A', '#E89A6A', 1350)
    glow(c, 540, 820, 800, '#FFF3B0', 0.35)
    for (x, y, sc) in ((150, 1180, 1.4), (900, 1220, 1.6), (540, 1290, 2.0)):
        for k in range(5): c.drawCircle(x + (k - 2) * 70 * sc, y + (k % 2) * 20, 70 * sc, P(C('#F3E5F5', 230)))
    c.drawRect(skia.Rect(0, 1300, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1300), skia.Point(0, H)], [C('#C9A0D0'), C('#3A1E4A')])))

def tapas_bg(c, t):
    grad_bg(c, '#0E0A2E', '#3A1650', '#A0402A', 1300); twinkle(c, t, 0.9, 700)
    hp = skia.Path(); hp.moveTo(0, 1150)
    for i in range(13): hp.lineTo(i * 90, 1100 - 60 * math.sin(i * 0.8) - 30 * (i % 2))
    hp.lineTo(W, 1300); hp.lineTo(0, 1300); hp.close(); c.drawPath(hp, P(C('#2A1020')))
    c.drawRect(skia.Rect(0, 1280, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1280), skia.Point(0, H)], [C('#4A2018'), C('#1A0A06')])))

def flames(c, x, y, t, s=1.0):
    for k in range(3):
        h = (90 + 25 * math.sin(t * 11 + k * 2)) * s; w = (40 - k * 9) * s
        fp = skia.Path(); fp.moveTo(x - w, y); fp.quadTo(x - w * .6, y - h * .6, x, y - h); fp.quadTo(x + w * .6, y - h * .6, x + w, y); fp.close()
        c.drawPath(fp, P(C(['#FF6D00', '#FFAB00', '#FFF59D'][k])))
    glow(c, x, y - 40 * s, 160 * s, '#FF9100', 0.4)

def kumbha_sitting(c, x, gy, s=1.0, t=0.0, eyes='closed', talk=False, aura=0.0):
    """Kumbhakarna in meditation (tapas): seated, hands joined."""
    c.save(); c.translate(x, gy); c.scale(s, s); c.translate(0, 200)
    if aura > 0: glow(c, 0, -700, 420, '#FFB74D', 0.6 * aura)
    c.save(); c.scale(1.25, 1.0)
    body(c, KSK, '#5D1A1A', '#E0B44A', kneel=True)
    c.restore()
    for i in range(3): c.drawArc(skia.Rect(-80 - i * 14, -640, 80 + i * 14, -520 + i * 20), 15, 150, False, P(C('#FFC107' if i % 2 else GOLD), 7))
    arm(c, KSK, -110, -600, -16, -520, 40); arm(c, KSK, 110, -600, 16, -520, 40)
    hp_ = skia.Path(); hp_.moveTo(-22, -500); hp_.lineTo(0, -620); hp_.lineTo(22, -500); hp_.close(); c.drawPath(hp_, P(C(KSK)))
    kface(c, 0, -760, 100, t, eyes, talk, 0.0)
    c.restore()

def word_card(c, key, txt, x, y, a, size=100, strike=0.0, fill=(255, 255, 255, 255), stroke=(120, 20, 20, 255), scale=1.0):
    if a <= 0: return
    img = T(key, txt, size, fill=fill, stroke=stroke, sw=10)
    draw_img(c, img, x, y, a, scale)
    if strike > 0:
        w = img.width() * scale * 0.5
        c.drawLine(x - w, y + 30, x - w + 2 * w * ease(strike), y - 30 + 0, P(C('#FF1744', int(255 * a)), 16))

# ---------- scenes ----------
def hook_scene(c, t):
    """HOOK RULE: the giant asleep fills the screen, tiny soldiers with drums can't wake him - from frame 1."""
    palace_bg(c, t)
    sleeping_giant(c, 540, 890, 195, t)
    zzz(c, 780, 860, t, 1.0, 1.1)
    for x, f in ((110, 1), (970, -1)):   # tiny soldiers beating nagadas next to the bed (shows his size)
        asura(c, x, 1340, 0.24, 'shocked', t, 'down', facing=f)
        dx = x + 70 * f; c.drawOval(skia.Rect(dx - 55, 1250, dx + 55, 1340), P(C('#8D3A12'))); c.drawOval(skia.Rect(dx - 55, 1240, dx + 55, 1270), P(C('#F3E0C0')))
        hit = abs(math.sin(t * 9 + x))
        c.drawLine(x + 25 * f, 1230, dx - 10 * f, 1250 - 25 * hit, P(C('#5A2A10'), 8))

def hook_title(c, t, a=1.0):
    """big question text, fully visible on frame 1 (no fade-in)."""
    draw_img(c, T('h1', 'कुम्भकर्ण क्यों', 124, fill=(255, 255, 255, 255), stroke=(40, 10, 30, 255), sw=12), W / 2, 200, a)
    draw_img(c, T('h2', '6 महीने सोता?', 150, fill=(255, 214, 64, 255), stroke=(110, 30, 0, 255), sw=13), W / 2, 365, a)

def s_hook(c, t, Tt, L):
    cover = globals().get('__name__') == 'cover'   # thumbnail: make_cover.py writes the question at the bottom itself
    if cover:
        c.save(); c.translate(0, -200)
    hook_scene(c, t)
    if cover:
        c.restore(); qmarks(c, t, 0.3, pos=((990, 520), (90, 420)))
    else:
        hook_title(c, t); qmarks(c, t, 0.3, pos=((1000, 760), (80, 620)))

def s_tapas(c, t, Tt, L):
    tapas_bg(c, t)
    u = t / Tt; app = ease((t - 0.8) / 0.7)
    light_rays(c, 800, 520, t, 0.8 * app, col='#FFE7A8')
    for x in (130, 950): flames(c, x, 1290, t, 1.0)
    kumbha_sitting(c, 360, 1270, 1.0, t, 'closed', aura=0.5)
    if app > 0:
        c.saveLayerAlpha(None, int(255 * app))
        brahma(c, 800, 1000 - 40 * app, 0.62, t, aura=0.9, look=-1)
        c.restore()
    label(c, 'l_tp', 'घोर तप!', t, 130, fill=(255, 224, 150, 255), stroke=(130, 30, 0, 255), y=190)

def s_fear(c, t, Tt, L):
    heaven_bg(c, t)
    u = t / Tt
    indrasan(c, 540, 1010, 1.0, t, 1.0)
    shake = 6 * math.sin(t * 30) * clamp(u * 2)
    for x, f in ((150, 1), (930, -1)):
        deva(c, x + shake, 1340, 0.42, 'shocked', t, 'down', facing=f, look=(f, 0))
    # Kumbhakarna's eyes on the throne (awake now, about to ask)
    k = ease(t / 0.4)
    c.saveLayerAlpha(None, int(200 * k))
    kface(c, 540, 560 + 20 * (1 - k), 120, t, 'open', False, 0.0, 0.0, 'stern')
    c.restore()
    label(c, 'l_ind', 'इंद्रासन?!', t, 130, fill=(255, 236, 170, 255), stroke=(40, 30, 120, 255), y=190)

def s_reveal(c, t, Tt, L):
    tapas_bg(c, t)
    u = (t - L[0][0]) / max(.1, L[0][1] - L[0][0])
    saraswati(c, 270, 1000, 0.62, t, aura=0.9, look=1)
    # her light flows to his tongue
    kx, ky, kr = 720, 900, 170
    for i in range(14):
        q = (t * 0.9 + i / 14) % 1
        x = lerp(360, kx, q); y = lerp(560, ky + kr * .5, q) - 120 * math.sin(math.pi * q)
        sparkle(c, x, y, 16 * (1 - q * .4), clamp(u * 3) * math.sin(math.pi * q))
    glow(c, kx, ky + kr * .5, 120, '#FFF59D', 0.5 * clamp(u * 3))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(kx - 230, ky + 140, kx + 230, ky + 360), 60, 60), P(C('#5D1A1A')))   # shoulders
    kface(c, kx, ky, kr, t, 'open', sp(L, 0, t), 0.0, -1.0, 'calm')
    a1 = ease((u - 0.38) / 0.1) * (1 - ease((u - 0.72) / 0.08))
    word_card(c, 'w_ind', 'इंद्रासन', W / 2, 1240, a1, 100, strike=clamp((u - 0.5) / 0.15))
    a2 = ease((u - 0.72) / 0.1)
    word_card(c, 'w_nid', 'निद्रासन!', W / 2, 1240, a2, 120, fill=(255, 230, 120, 255), stroke=(40, 20, 90, 255), scale=0.8 + 0.2 * a2)
    label(c, 'l_sar', 'माँ सरस्वती', t, 120, fill=(255, 255, 235, 255), stroke=(150, 110, 20, 255), y=190)

def s_sleep(c, t, Tt, L):
    palace_bg(c, t)
    u = t / Tt
    # sun and moon race across the windows: months pass
    for i in range(3):
        ang = math.pi * ((t * 0.9 + i * 0.66) % 2)
        if ang < math.pi:
            x = 540 - 420 * math.cos(ang); y = 620 - 260 * math.sin(ang)
            if i % 2: c.drawCircle(x, y, 38, P(C('#FFF3D6')))
            else: glow(c, x, y, 90, '#FFD54F', 0.6); c.drawCircle(x, y, 42, P(C('#FFC107')))
    sleeping_giant(c, 540, 980, 170, t)
    zzz(c, 750, 980, t, 1.0, 1.0)
    label(c, 'l_6m', '6 महीने नींद', t, 120, fill=(220, 230, 255, 255), stroke=(30, 30, 100, 255), y=190)
    a = ease((u - 0.55) / 0.15)
    if a > 0:
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(290, 300, 790, 400), 50, 50), P(C('#FFB300', int(235 * a))))
        draw_img(c, T('one', '1 दिन जागना', 64, fill=(60, 20, 0, 255), stroke=(0, 0, 0, 0), sw=0), W / 2, 352, a)

def s_lesson(c, t, Tt, L):
    """one-line seekh over a calm Saraswati frame (vaani = speech)."""
    heaven_bg(c, t)
    light_rays(c, 540, 1100, t, 0.5, col='#FFFFFF')
    saraswati(c, 540, 1850, 0.86, t, aura=0.8)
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

FN = dict(hook=s_hook, tapas=s_tapas, fear=s_fear, reveal=s_reveal, sleep=s_sleep, lesson=s_lesson, outro=s_outro)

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

