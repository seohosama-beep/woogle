# KANG AI 카드뉴스 릴스 v2 — python3 aicard.py spec.json
# spec: name, seed, key, title{top, l1, l2}, icon, items[{icon, t, d}], cta, out, (theme: cream|midnight|paper, 없으면 seed로 자동)
import json, sys, os, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from music3 import music, SR

W, H, FPS = 1080, 1920, 30
BLK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
BLD = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
_fc = {}
def F(sz, w='black'):
    k = (sz, w)
    if k not in _fc: _fc[k] = ImageFont.truetype(BLK if w == 'black' else BLD, sz, index=1)
    return _fc[k]

THEMES = {
    'cream':    dict(bg=(244, 239, 229), bg2=(233, 226, 211), ink=(18, 18, 20), sub=(92, 88, 82), hl=(255, 210, 60), acc=(38, 88, 255), chip=(18, 18, 20), chipt=(255, 255, 255), tile=(255, 255, 255), line=(222, 216, 204)),
    'midnight': dict(bg=(13, 17, 31), bg2=(28, 34, 62), ink=(245, 246, 250), sub=(165, 172, 194), hl=(118, 86, 255), acc=(70, 226, 178), chip=(245, 246, 250), chipt=(13, 17, 31), tile=(30, 37, 66), line=(52, 60, 96)),
    'bar':      dict(bg=(16, 12, 10), bg2=(40, 29, 22), ink=(250, 240, 222), sub=(200, 182, 154), hl=(196, 120, 40), acc=(244, 180, 84), chip=(250, 240, 222), chipt=(16, 12, 10), tile=(46, 35, 28), line=(78, 60, 46)),
    'paper':    dict(bg=(250, 250, 248), bg2=(236, 238, 242), ink=(14, 14, 16), sub=(104, 106, 112), hl=(255, 196, 170), acc=(255, 92, 60), chip=(14, 14, 16), chipt=(255, 255, 255), tile=(255, 255, 255), line=(224, 226, 232)),
}

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def tw(d, s, f): b = d.textbbox((0, 0), s, font=f); return b[2] - b[0]

def wrap(d, s, f, maxw):
    words, lines, cur = s.split(' '), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if tw(d, t, f) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def fit_lines(d, s, sz, maxw, maxl, w='black'):
    while sz > 40:
        ls = wrap(d, s, F(sz, w), maxw)
        if len(ls) <= maxl and all(tw(d, l, F(sz, w)) <= maxw for l in ls): return ls, F(sz, w)
        sz -= 4
    return wrap(d, s, F(sz, w), maxw), F(sz, w)

def background(th, seed):
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 1, H)[:, None, None]
    a = np.array(th['bg'], float)[None, None, :]; b = np.array(th['bg2'], float)[None, None, :]
    g = np.repeat(a * (1 - y * .9) + b * (y * .9), W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = rng.uniform(.2, .8) * W, rng.uniform(.15, .45) * H
    glow = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (W * .45) ** 2)))[..., None]
    g = g + glow * (np.array(th['hl'], float) - g) * .10
    g = g + rng.normal(0, 3.0, g.shape)
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))

def icon(d, kind, cx, cy, r, th):
    acc = th['acc']; k = r * .55
    fg = th['tile'] if sum(th['bg']) < 200 else (255, 255, 255)
    d.rounded_rectangle([cx - r, cy - r + 6, cx + r, cy + r + 6], int(r * .42), fill=th['line'])
    d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], int(r * .42), fill=th['tile'])
    if kind == 'bolt':
        d.polygon([(cx + .15*k, cy - k), (cx - .6*k, cy + .15*k), (cx - .05*k, cy + .15*k), (cx - .2*k, cy + k), (cx + .6*k, cy - .2*k), (cx + .05*k, cy - .2*k)], fill=acc)
    elif kind == 'chart':
        for i, h in enumerate([.5, .9, 1.4, 2.0]):
            x = cx - k + i * .55 * k; d.rounded_rectangle([x, cy + k - h*k*.9, x + .38*k, cy + k], 6, fill=acc)
    elif kind == 'mail':
        d.rounded_rectangle([cx - k, cy - .65*k, cx + k, cy + .65*k], 12, fill=acc)
        d.line([(cx - k + 10, cy - .55*k), (cx, cy + .1*k), (cx + k - 10, cy - .55*k)], fill=fg, width=10)
    elif kind == 'doc':
        d.rounded_rectangle([cx - .7*k, cy - k, cx + .7*k, cy + k], 14, fill=acc)
        for i in range(4): d.rounded_rectangle([cx - .45*k, cy - .55*k + i*.35*k, cx + (.45 if i < 3 else .1)*k, cy - .43*k + i*.35*k], 4, fill=fg)
    elif kind == 'clock':
        d.ellipse([cx - k, cy - k, cx + k, cy + k], fill=acc)
        d.line([(cx, cy), (cx, cy - .6*k)], fill=fg, width=11); d.line([(cx, cy), (cx + .45*k, cy + .2*k)], fill=fg, width=11)
    elif kind == 'robot':
        d.rounded_rectangle([cx - .85*k, cy - .55*k, cx + .85*k, cy + .85*k], 26, fill=acc)
        d.line([(cx, cy - .55*k), (cx, cy - k)], fill=acc, width=9); d.ellipse([cx - 12, cy - k - 12, cx + 12, cy - k + 12], fill=th['hl'])
        for sx in (-1, 1): d.ellipse([cx + sx*.4*k - 15, cy - .05*k - 15, cx + sx*.4*k + 15, cy - .05*k + 15], fill=fg)
        d.rounded_rectangle([cx - .35*k, cy + .4*k, cx + .35*k, cy + .55*k], 5, fill=fg)
    else:
        for a_ in range(8):
            t = a_ * np.pi / 4; L = k if a_ % 2 == 0 else .6*k
            d.line([(cx, cy), (cx + L*np.cos(t), cy + L*np.sin(t))], fill=acc, width=14)

def layer_text(base, xy, s, f, col, alpha, dy=0):
    if alpha <= 0: return
    lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((xy[0], xy[1] + dy), s, font=f, fill=tuple(col) + (int(255 * alpha),))
    base.alpha_composite(lay)

AV = {}
def avatar(path, sz):
    k = (path, sz)
    if k not in AV:
        a = Image.open(path).convert('RGB').resize((sz, sz), Image.LANCZOS)
        m = Image.new('L', (sz, sz), 0); ImageDraw.Draw(m).ellipse([0, 0, sz - 1, sz - 1], fill=255)
        AV[k] = (a, m)
    return AV[k]
def header(im, th, page, total):
    d = ImageDraw.Draw(im); f = F(34)
    s = 'KANG AI'; w = tw(d, s, f) + 96; x, y = 72, 150
    d.rounded_rectangle([x, y, x + w, y + 64], 32, fill=th['chip'])
    if th.get('avatar'):
        a, m = avatar(th['avatar'], 46); im.paste(a, (x + 9, y + 9), m)
    else:
        d.ellipse([x + 10, y + 10, x + 54, y + 54], fill=th['acc'])
        d.text((x + 21, y + 8), 'K', font=F(30), fill=(255, 255, 255))
    d.text((x + 66, y + 9), s, font=f, fill=th['chipt'])
    if page:
        ps = f'{page} / {total}'; pf = F(34, 'bold')
        d.text((W - 72 - tw(d, ps, pf), y + 12), ps, font=pf, fill=th['sub'])
        d.rounded_rectangle([72, 250, W - 72, 258], 4, fill=th['line'])
        d.rounded_rectangle([72, 250, 72 + (W - 144) * page / total, 258], 4, fill=th['acc'])

def hl_bar(im, th, x, y, w, h, p):
    if p <= 0: return
    ImageDraw.Draw(im).rectangle([x - 10, y, x - 10 + (w + 20) * ease(p), y + h], fill=th['hl'])

HERO = {}
def hero_bg(path, th):
    if path not in HERO:
        base = Image.new('RGB', (W, H), th['bg'])
        ph = Image.open(path).convert("RGB"); y0 = 600
        base.paste(ph, (0, y0))
        g = np.array(base).astype(float)
        yy = np.arange(H)[:, None, None]
        fade = np.clip((yy - y0) / 380, 0, 1)            # 사진 윗부분을 배경으로 자연스럽게
        g = g * fade + np.array(th['bg'], float) * (1 - fade)
        bot = np.clip((yy - (H - 420)) / 420, 0, 1) * .75   # 아래쪽 살짝 어둡게(캡션 영역)
        g = g * (1 - bot)
        g = g * .92 + np.random.default_rng(1).normal(0, 2.5, g.shape)
        HERO[path] = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
    return HERO[path]
def cover_frame(sp, th, bg, t):
    if sp.get('hero'): return hero_cover(sp, th, t)
    t = max(t, 9)  # 첫 프레임부터 완성된 표지(인스타 썸네일용)
    im = bg.convert('RGBA'); d = ImageDraw.Draw(im)
    header(im, th, 0, 0)
    a = ease(t / .35)
    icon(d, sp.get('icon', 'bolt'), W // 2, int(540 - 30 * (1 - a)), 105, th)
    top = sp['title']['top']; ft = F(58)
    while tw(d, top, ft) > 940: ft = F(ft.size - 4)
    tx = (W - tw(d, top, ft)) / 2; ty = 740
    b = d.textbbox((tx, ty), top, font=ft)
    hl_bar(im, th, tx, b[3] - 24, tw(d, top, ft), 28, (t - .25) / .4)
    layer_text(im, (tx, ty), top, ft, th['ink'], ease((t - .1) / .3))
    ls = [x for x in (sp['title']['l1'], sp['title']['l2']) if x]
    sz = 150
    while sz > 60 and max(tw(d, l, F(sz)) for l in ls) > 960: sz -= 4
    fb = F(sz)
    y = 860
    for i, l in enumerate(ls):
        p = ease((t - .3 - i * .16) / .35)
        layer_text(im, ((W - tw(d, l, fb)) / 2, y), l, fb, th['ink'], p, dy=int(40 * (1 - p)))
        y += int(fb.size * 1.22)
    s = '끝까지 보고 저장해 두세요'; fs = F(42, 'bold')
    layer_text(im, ((W - tw(d, s, fs)) / 2, max(y + 70, 1340)), s, fs, th['sub'], ease((t - 1.0) / .4))
    return im

def hero_cover(sp, th, t):
    im = hero_bg(sp['hero'], th).convert('RGBA'); d = ImageDraw.Draw(im)
    header(im, th, 0, 0)
    t = max(t, 9)  # 표지는 첫 프레임부터 완성된 모습(썸네일용)
    top = sp['title']['top']; ft = F(54)
    while tw(d, top, ft) > 940: ft = F(ft.size - 4)
    tx = (W - tw(d, top, ft)) / 2; ty = 300
    b = d.textbbox((tx, ty), top, font=ft)
    hl_bar(im, th, tx, b[3] - 22, tw(d, top, ft), 26, 1)
    layer_text(im, (tx, ty), top, ft, th['ink'], 1)
    ls = [x for x in (sp['title']['l1'], sp['title']['l2']) if x]
    sz = 132
    while sz > 60 and max(tw(d, l, F(sz)) for l in ls) > 960: sz -= 4
    fb = F(sz); y = 410
    for l in ls:
        x = (W - tw(d, l, fb)) / 2
        layer_text(im, (x + 3, y + 5), l, fb, (0, 0, 0), .45)
        layer_text(im, (x, y), l, fb, th['ink'], 1); y += int(sz * 1.2)
    return im

def item_frame(sp, th, bg, i, it, t):
    n = len(sp['items'])
    im = bg.convert('RGBA'); d = ImageDraw.Draw(im)
    header(im, th, i + 1, n)
    p0 = ease(t / .3)
    layer_text(im, (60, 300), f'{i + 1:02d}', F(250), th['acc'], p0, dy=int(30 * (1 - p0)))
    icon(d, it.get('icon', 'spark'), W - 72 - 85, 470, 85, th)
    ls, ft = fit_lines(d, it['t'], 104, 936, 2)
    y = 700
    for k, l in enumerate(ls):
        p = ease((t - .15 - k * .12) / .3)
        b = d.textbbox((72, y), l, font=ft)
        if k == len(ls) - 1: hl_bar(im, th, 72, b[3] - 26, tw(d, l, ft), 30, (t - .45) / .35)
        layer_text(im, (72, y), l, ft, th['ink'], p, dy=int(30 * (1 - p)))
        y += int(ft.size * 1.25)
    y += 40
    d.rounded_rectangle([72, y, 180, y + 6], 3, fill=th['ink']); y += 56
    fd = F(54, 'bold'); n_line = 0
    for l in it['d'].split('\n'):
        for w_ in wrap(d, l, fd, 936):
            p = ease((t - .7 - n_line * .18) / .35)
            layer_text(im, (72, y), w_, fd, th['sub'], p, dy=int(20 * (1 - p)))
            y += 84; n_line += 1
    return im

def outro_frame(sp, th, bg, t):
    im = bg.convert('RGBA'); d = ImageDraw.Draw(im)
    header(im, th, 0, 0)
    p = ease(t / .35)
    icon(d, 'robot', W // 2, int(580 - 30 * (1 - p)), 105, th)
    cta = sp.get('cta', '저장하고 하나씩 따라 해보세요'); fc = F(56)
    while tw(d, cta, fc) > 940: fc = F(fc.size - 4)
    cx = (W - tw(d, cta, fc)) / 2; b = d.textbbox((cx, 780), cta, font=fc)
    hl_bar(im, th, cx, b[3] - 24, tw(d, cta, fc), 28, (t - .2) / .4)
    layer_text(im, (cx, 780), cta, fc, th['ink'], ease((t - .1) / .3))
    fb = F(120)
    for k, l in enumerate(['팔로우하면', '매일 AI 꿀팁']):
        q = ease((t - .35 - k * .15) / .35)
        layer_text(im, ((W - tw(d, l, fb)) / 2, 920 + k * 150), l, fb, th['ink'], q, dy=int(30 * (1 - q)))
    s = '@kangdalcom'; fs = F(50, 'bold')
    layer_text(im, ((W - tw(d, s, fs)) / 2, 1290), s, fs, th['acc'], ease((t - .8) / .3))
    return im

def render(sp):
    name = sp['name']; seed = sp.get('seed', 1)
    th = dict(THEMES[sp.get('theme') or ['cream', 'midnight', 'paper'][seed % 3]])
    here = os.path.dirname(os.path.abspath(__file__))
    if sp.get('theme') == 'bar':
        sp.setdefault('hero', os.path.join(here, 'assets/cat_hero.jpg')); th['avatar'] = os.path.join(here, 'assets/cat_avatar.jpg')
    if sp.get('hero') and not os.path.isabs(sp['hero']): sp['hero'] = os.path.join(here, sp['hero'])
    bg = background(th, seed)
    scenes = [('c', None, 2.4)] + [('i', k, 3.2) for k in range(len(sp['items']))] + [('o', None, 2.2)]
    total = sum(s[2] for s in scenes)
    out = sp.get('out', f'{name}.mp4'); tmp = f'/tmp/ac2_{name}'; os.makedirs(tmp, exist_ok=True)
    a = music(total, seed, sp.get('key', 0)); a = a / (np.abs(a).max() + 1e-9) * .6
    fo = int(.8 * SR); a[-fo:] *= np.linspace(1, 0, fo)
    with wave.open(f'{tmp}/a.wav', 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', f'{tmp}/a.wav', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    prev = None
    for kind, idx, dur in scenes:
        nf = int(dur * FPS); last = None
        for f in range(nf):
            t = f / FPS
            fr = cover_frame(sp, th, bg, t) if kind == 'c' else outro_frame(sp, th, bg, t) if kind == 'o' else item_frame(sp, th, bg, idx, sp['items'][idx], t)
            fr = fr.convert('RGB')
            if prev is not None and f < 6: fr = Image.blend(prev, fr, ease((f + 1) / 6))
            ff.stdin.write(fr.tobytes()); last = fr
        prev = last
    ff.stdin.close(); ff.wait()
    cover_frame(sp, th, bg, 3.0).convert('RGB').save(out.replace('.mp4', '_cover.jpg'), quality=92)
    return out

if __name__ == '__main__':
    print(render(json.load(open(sys.argv[1]))))
