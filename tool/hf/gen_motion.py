#!/usr/bin/env python3
"""Build a HyperFrames vertical reel (index.html + audio) from a spec JSON, using style_guide.json."""
import json, sys, os, re, html, shutil
import numpy as np, wave

spec = json.load(open(sys.argv[1]))
out = sys.argv[2]
G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'style_guide.json')))
C = G['colors']; T = G['type']
os.makedirs(f'{out}/assets/fonts', exist_ok=True)
for w in ['Black', 'Bold', 'Medium']:
    dst = f'{out}/assets/fonts/NotoKR-{w}.otf'
    if not os.path.exists(dst):
        shutil.copy(f'/home/claude/hf/fonts/NotoKR-{w}.otf', dst)

DUR = 26.0
ITEM0, ITEMLEN = 4.0, 6.0
OUT0 = ITEM0 + ITEMLEN * 3  # 19

def esc(s):
    return html.escape(s, quote=False)

def words(text, cls, idp):
    """split into word spans; *x*suffix -> accent span glued to suffix"""
    toks = re.findall(r'\*[^*]+\*\S*|\S+', text)
    res = []; k = 0
    for p in toks:
        m = re.match(r'\*([^*]+)\*(\S*)', p)
        if m:
            g = f'<span class="w {cls} acc" id="{idp}{k}">{esc(m.group(1))}</span>'; k += 1
            if m.group(2):
                g += f'<span class="w {cls}" id="{idp}{k}">{esc(m.group(2))}</span>'; k += 1
            res.append(g)
        else:
            res.append(f'<span class="w {cls}" id="{idp}{k}">{esc(p)}</span>'); k += 1
    return ' '.join(res), k

js = []      # timeline statements
typers = []  # (id, text, start, dur, clear)
sfx = []     # (time, kind)

def rise(idp, n, t0, stagger=0.07):
    js.append(f'for(let k=0;k<{n};k++){{tl.fromTo("#{idp}"+k,{{y:60,scale:0.86,opacity:0}},{{y:0,scale:1,opacity:1,duration:0.42,ease:"back.out(1.6)"}},{t0}+k*{stagger});}}')

body = []
# ---------- persistent: progress bar + brand ----------
body.append(f'''<div id="bg"></div>
<div id="prog" class="clip" data-start="0" data-duration="{DUR}" data-track-index="3"><div id="progfill"></div></div>
<div id="brand" class="clip" data-start="0" data-duration="{DUR}" data-track-index="4">KANG AI <span>· 매일 AI 꿀팁</span></div>''')
js.append(f'tl.fromTo("#progfill",{{scaleX:0}},{{scaleX:1,duration:{DUR-0.05},ease:"none"}},0);')

# ---------- S0 hook (frame 0 fully composed = thumbnail) ----------
h = spec['hook']
h1, n1 = words(h['l1'], 'xl', 'h1w')
h2, n2 = words(h['l2'], 'xl', 'h2w')
body.append(f'''<div id="s0" class="clip scene" data-start="0" data-duration="2" data-track-index="1">
  <div class="pill navy" id="h0pill">{esc(h['top'])}</div>
  <div class="hook"><div class="ln">{h1}</div><div class="ln">{h2}</div></div>
  <div class="hookbar" id="hookbar"></div>
  <div class="sub" id="hooksub">{esc(h['sub'])}</div>
</div>''')
# punch: keyword pulse + underline sweep + sub rise (frame0 already readable)
js.append('tl.fromTo("#s0 .acc",{scale:1},{scale:1.14,duration:0.18,ease:"power2.out",yoyo:true,repeat:1},0.25);')
js.append('tl.fromTo("#hookbar",{scaleX:0},{scaleX:1,duration:0.4,ease:"power3.out"},0.35);')
js.append('tl.fromTo("#hooksub",{y:30,opacity:0},{y:0,opacity:1,duration:0.35,ease:"power2.out"},0.7);')
js.append('tl.fromTo("#s0 .hook",{scale:1},{scale:1.04,duration:1.6,ease:"none"},0.1);')
js.append('tl.fromTo("#s0",{y:0,opacity:1},{y:-90,opacity:0,duration:0.22,ease:"power2.in"},1.76);')
sfx += [(0.25, 'pop'), (0.35, 'whoosh_s')]

# ---------- S1 title ----------
t = spec['title']
t1, m1 = words(t['l1'], 'l2x', 't1w')
t2, m2 = words(t['l2'], 'l2x', 't2w')
body.append(f'''<div id="s1" class="clip scene" data-start="2" data-duration="2" data-track-index="1">
  <div class="pill navy" id="t0pill">{esc(t['top'])}</div>
  <div class="title"><div class="ln">{t1}</div><div class="ln">{t2}</div></div>
  <div class="steps" id="steps"><span id="st0">01</span><span id="st1">02</span><span id="st2">03</span></div>
</div>''')
js.append('tl.fromTo("#t0pill",{y:-30,opacity:0},{y:0,opacity:1,duration:0.3,ease:"power2.out"},2.0);')
rise('t1w', m1, 2.1); rise('t2w', m2, 2.1 + m1 * 0.07 + 0.08)
for k in range(3):
    js.append(f'tl.fromTo("#st{k}",{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:"back.out(2)"}},{2.9 + k * 0.15});')
    sfx.append((2.9 + k * 0.15, 'tick'))
js.append('tl.fromTo("#s1",{y:0,opacity:1},{y:-90,opacity:0,duration:0.22,ease:"power2.in"},3.76);')
sfx += [(2.0, 'whoosh')]

# ---------- items ----------
for i, it in enumerate(spec['items']):
    b = ITEM0 + ITEMLEN * i
    tt, nt = words(it['t'], 'l', f'i{i}t')
    d1, nd1 = words(it['d1'], 'm', f'i{i}a')
    d2, nd2 = words(it['d2'], 'm', f'i{i}b')
    resp = ''.join(f'<div class="rl{" rb" if k == 0 else ""}" id="i{i}r{k}">{esc(l)}</div>' for k, l in enumerate(it['resp']))
    before = it.get('before')
    body.append(f'''<div id="s{i+2}" class="clip scene" data-start="{b}" data-duration="{ITEMLEN}" data-track-index="1">
  <div class="ihead"><div class="badge" id="i{i}badge">0{i+1}</div><div class="it">{tt}</div></div>
  <div class="win" id="i{i}win">
    <div class="wbar"><i></i><i></i><i></i><span>새 대화</span></div>
    <div class="msgs">
      <div class="ub" id="i{i}ub">{esc(it['prompt'])}</div>
      <div class="ab" id="i{i}ab"><div class="av">AI</div><div class="rls">{resp}</div></div>
    </div>
    <div class="inp" id="i{i}inp"><div class="itx"><span id="i{i}tx" class="tx"></span><span class="caret" id="i{i}caret"></span>{f'<div class="strike" id="i{i}strike"></div>' if before else ''}</div><div class="send" id="i{i}send">↑</div></div>
    {f'<div class="nope" id="i{i}nope">이렇게 쓰면 다시 묻게 돼요</div>' if before else ''}
  </div>
  <div class="cap"><div class="ln">{d1}</div><div class="ln">{d2}</div></div>
  <div class="cursor" id="i{i}cur"><svg viewBox="0 0 24 24" width="64" height="64"><path d="M4 2 L4 19 L8.5 14.8 L11.6 21.5 L14.4 20.3 L11.4 13.8 L17.5 13.8 Z" fill="#14233f" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/></svg><div class="rip" id="i{i}rip"></div></div>
</div>''')
    js.append(f'tl.fromTo("#i{i}badge",{{scale:0,rotation:-40}},{{scale:1,rotation:0,duration:0.38,ease:"back.out(2.2)"}},{b});')
    rise(f'i{i}t', nt, b + 0.1)
    js.append(f'tl.fromTo("#i{i}win",{{y:120,opacity:0,scale:0.96}},{{y:0,opacity:1,scale:1,duration:0.45,ease:"power3.out"}},{b+0.25});')
    sfx += [(b, 'whoosh'), (b + 0.05, 'pop')]
    # cursor path: start low-right -> input -> send
    js.append(f'tl.fromTo("#i{i}cur",{{x:900,y:1500,opacity:0}},{{x:520,y:1080,opacity:1,duration:0.5,ease:"power2.inOut"}},{b+0.5});')
    def click(tc):
        js.append(f'tl.fromTo("#i{i}cur svg",{{scale:1}},{{scale:0.82,duration:0.08,yoyo:true,repeat:1,ease:"power1.inOut"}},{tc});')
        js.append(f'tl.fromTo("#i{i}rip",{{scale:0,opacity:0.6}},{{scale:2.4,opacity:0,duration:0.4,ease:"power2.out"}},{tc});')
        sfx.append((tc, 'click'))
    click(b + 1.0)
    tcur = b + 1.1
    if before:
        typers.append((f'i{i}tx', before, tcur, 0.5, b + 2.4)); tcur += 0.5
        js.append(f'tl.fromTo("#i{i}strike",{{scaleX:0}},{{scaleX:1,duration:0.25,ease:"power2.out"}},{b+1.7});')
        js.append(f'tl.fromTo("#i{i}strike",{{opacity:1}},{{opacity:0,duration:0.01}},{b+2.4});')
        js.append(f'tl.fromTo("#i{i}nope",{{y:20,opacity:0}},{{y:0,opacity:1,duration:0.25,ease:"power2.out"}},{b+1.72});')
        js.append(f'tl.fromTo("#i{i}nope",{{opacity:1}},{{opacity:0,duration:0.15}},{b+2.3});')
        sfx.append((b + 1.7, 'buzz'))
        tcur = b + 2.45
    tdur = min(1.0, 0.045 * len(it['prompt']))
    tsend = tcur + tdur + 0.25
    typers.append((f'i{i}tx', it['prompt'], tcur, tdur, tsend + 0.05))
    js.append(f'tl.fromTo("#i{i}cur",{{x:520,y:1080}},{{x:912,y:1085,duration:0.3,ease:"power2.inOut"}},{tsend-0.32});')
    click(tsend)
    js.append(f'tl.fromTo("#i{i}send",{{scale:1}},{{scale:1.25,duration:0.1,yoyo:true,repeat:1}},{tsend});')
    js.append(f'tl.fromTo("#i{i}ub",{{y:40,opacity:0,scale:0.9}},{{y:0,opacity:1,scale:1,duration:0.3,ease:"back.out(1.6)"}},{tsend+0.08});')
    js.append(f'tl.fromTo("#i{i}ab",{{opacity:0}},{{opacity:1,duration:0.2}},{tsend+0.3});')
    for k in range(len(it['resp'])):
        js.append(f'tl.fromTo("#i{i}r{k}",{{y:16,opacity:0,clipPath:"inset(0 100% 0 0)"}},{{y:0,opacity:1,clipPath:"inset(0 0% 0 0)",duration:0.32,ease:"power2.out"}},{tsend+0.4+k*0.17});')
    js.append(f'tl.fromTo("#i{i}cur",{{opacity:1}},{{opacity:0,duration:0.2}},{tsend+0.35});')
    sfx += [(tsend + 0.08, 'send')]
    tcap = max(tsend + 0.5, b + 3.2)
    rise(f'i{i}a', nd1, tcap); rise(f'i{i}b', nd2, tcap + 0.25)
    js.append(f'tl.fromTo("#s{i+2}",{{y:0,opacity:1}},{{y:-90,opacity:0,duration:0.22,ease:"power2.in"}},{b+ITEMLEN-0.24});')

# ---------- outro ----------
o = spec['outro']
o1, p1 = words(o['l1'], 'l', 'o1w')
o2, p2 = words(o['l2'], 'l', 'o2w')
cnt = o['counter']
body.append(f'''<div id="s5" class="clip scene" data-start="{OUT0}" data-duration="{DUR-OUT0}" data-track-index="1">
  <div class="counter"><span class="cl">{esc(cnt['label'])}</span><div class="cv"><span id="cnum">{cnt['from']}</span><b>{esc(cnt['unit'])}</b></div></div>
  <div class="sumpill" id="sump">{esc(spec['summary'])}</div>
  <div class="otitle"><div class="ln">{o1}</div><div class="ln">{o2}</div></div>
  <div class="save" id="save"><svg viewBox="0 0 24 24" width="54" height="54"><path d="M6 3h12v18l-6-4.5L6 21z" fill="#f26b3a"/></svg><span>{esc(o['save'])}</span></div>
</div>''')
js.append(f'tl.fromTo("#s5 .counter",{{scale:0.7,opacity:0}},{{scale:1,opacity:1,duration:0.35,ease:"back.out(1.8)"}},{OUT0});')
js.append(f'tl.fromTo("#sump",{{y:40,opacity:0}},{{y:0,opacity:1,duration:0.35,ease:"power3.out"}},{OUT0+0.9});')
rise('o1w', p1, OUT0 + 1.2); rise('o2w', p2, OUT0 + 1.45)
js.append(f'tl.fromTo("#save",{{y:30,opacity:0}},{{y:0,opacity:1,duration:0.35,ease:"back.out(1.8)"}},{OUT0+1.8});')
js.append(f'tl.fromTo("#save svg",{{scale:1}},{{scale:1.25,duration:0.2,yoyo:true,repeat:3,ease:"power1.inOut"}},{OUT0+2.2});')
sfx += [(OUT0, 'whoosh'), (OUT0 + 0.95, 'ding'), (OUT0 + 1.8, 'pop')]
for k in range(8):
    sfx.append((OUT0 + 0.15 + k * 0.09, 'tick'))
count_js = f'{{const p=Math.min(1,Math.max(0,(t-{OUT0+0.15})/0.75));const e=1-Math.pow(1-p,3);document.getElementById("cnum").textContent=Math.round({cnt["from"]}+({cnt["to"]}-{cnt["from"]})*e);}}'

for (_, txt, s0, dd, _) in typers:
    n = len(txt)
    for k in range(0, n, 2):
        sfx.append((s0 + dd * k / n, 'type'))

_seen=set()
def _fix(st):
    m=re.match(r'tl\.fromTo\("([^"]+)",(\{[^}]*\}),\{',st)
    if not m: return st
    if m.group(1) in _seen:
        st=st[:m.end()]+'immediateRender:false,'+st[m.end():]
    _seen.add(m.group(1)); return st
js=[_fix(x) for x in js]
typer_js = json.dumps([[a, b_, c, d, e] for (a, b_, c, d, e) in typers], ensure_ascii=False)

css = f'''
@font-face{{font-family:"KR";src:url("assets/fonts/NotoKR-Black.otf");font-weight:900}}
@font-face{{font-family:"KR";src:url("assets/fonts/NotoKR-Bold.otf");font-weight:700}}
@font-face{{font-family:"KR";src:url("assets/fonts/NotoKR-Medium.otf");font-weight:500}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:{C['ground']}}}
#root{{width:1080px;height:1920px;position:relative;font-family:"KR",sans-serif;color:{C['navy']};overflow:hidden}}
#bg{{position:absolute;inset:0;background:{C['ground']};background-image:radial-gradient(rgba(20,35,63,.07) 2px,transparent 2.5px);background-size:44px 44px}}
#prog{{position:absolute;left:72px;right:72px;top:150px;height:10px;border-radius:6px;background:rgba(20,35,63,.1);overflow:hidden;z-index:20}}
#progfill{{width:100%;height:100%;background:{C['accent']};transform-origin:0 50%}}
#brand{{position:absolute;left:72px;top:180px;font-size:28px;font-weight:900;letter-spacing:.06em;z-index:20}}
#brand span{{font-weight:500;color:{C['muted']};letter-spacing:0}}
.scene{{position:absolute;inset:0;z-index:5}}
.w{{display:inline-block;will-change:transform}}
.acc{{color:{C['accent']}}}
.ln{{white-space:nowrap}}
.pill{{position:absolute;left:50%;transform:translateX(-50%);top:390px;padding:18px 40px;border-radius:60px;font-size:{T['s']+4}px;font-weight:700;white-space:nowrap}}
.navy{{background:{C['navy']};color:#fff}}
.hook{{position:absolute;left:0;right:0;top:570px;text-align:center;font-size:{T['xl']}px;font-weight:900;line-height:1.22;letter-spacing:-.03em}}
.hookbar{{position:absolute;left:180px;right:180px;top:900px;height:16px;border-radius:8px;background:{C['accent']};opacity:.85;transform-origin:0 50%}}
.sub{{position:absolute;left:0;right:0;top:980px;text-align:center;font-size:{T['m']}px;font-weight:700;color:{C['muted']}}}
.title{{position:absolute;left:0;right:0;top:600px;text-align:center;font-size:104px;font-weight:900;line-height:1.25;letter-spacing:-.03em}}
.title .ln:last-child .w{{color:{C['accent']}}}
.steps{{position:absolute;left:0;right:0;top:990px;display:flex;justify-content:center;gap:28px}}
.steps span{{width:110px;height:110px;border-radius:50%;background:{C['accent']};color:#fff;font-size:44px;font-weight:900;display:flex;align-items:center;justify-content:center}}
.ihead{{position:absolute;left:72px;right:72px;top:300px;display:flex;align-items:center;gap:26px}}
.badge{{flex:none;width:120px;height:120px;border-radius:50%;background:{C['accent']};color:#fff;font-size:52px;font-weight:900;display:flex;align-items:center;justify-content:center;box-shadow:0 10px 24px rgba(242,107,58,.35)}}
.it{{font-size:{T['l']}px;font-weight:900;letter-spacing:-.03em;line-height:1.15}}
.win{{position:absolute;left:72px;right:72px;top:455px;height:720px;background:#fff;border-radius:36px;box-shadow:0 24px 60px rgba(20,35,63,.14);overflow:hidden}}
.wbar{{height:70px;border-bottom:2px solid #eef0ec;display:flex;align-items:center;gap:12px;padding:0 28px}}
.wbar i{{width:16px;height:16px;border-radius:50%;background:#dfe3dc}}
.wbar span{{margin-left:16px;font-size:26px;font-weight:700;color:{C['muted']}}}
.msgs{{padding:24px 30px;height:500px;display:flex;flex-direction:column;gap:20px}}
.ub{{align-self:flex-end;max-width:86%;background:{C['navy']};color:#fff;font-size:34px;font-weight:500;line-height:1.4;padding:20px 26px;border-radius:26px 26px 6px 26px}}
.ab{{display:flex;gap:16px;align-items:flex-start}}
.av{{flex:none;width:52px;height:52px;border-radius:50%;background:{C['accent']};color:#fff;font-size:28px;font-weight:900;display:flex;align-items:center;justify-content:center}}
.rls{{display:flex;flex-direction:column;gap:10px;padding-top:6px}}
.rl{{font-size:34px;font-weight:500;line-height:1.35;color:{C['navy']}}}
.rb{{font-weight:900}}
.inp{{position:absolute;left:24px;right:24px;bottom:24px;height:104px;border:3px solid #e3e7e0;border-radius:52px;display:flex;align-items:center;padding:0 16px 0 34px}}
.itx{{position:relative;flex:1;font-size:33px;font-weight:500;white-space:nowrap;overflow:hidden}}
.caret{{display:inline-block;width:3px;height:36px;background:{C['accent']};vertical-align:middle;margin-left:2px}}
.strike{{position:absolute;left:0;top:50%;height:5px;width:260px;background:{C['accent']};transform-origin:0 50%}}
.nope{{position:absolute;right:40px;bottom:140px;background:#fff1ea;color:{C['accent']};font-size:26px;font-weight:700;padding:10px 20px;border-radius:30px}}
.send{{flex:none;width:72px;height:72px;border-radius:50%;background:{C['accent']};color:#fff;font-size:40px;font-weight:900;display:flex;align-items:center;justify-content:center}}
.cap{{position:absolute;left:0;right:0;top:1215px;text-align:center;font-size:54px;font-weight:900;line-height:1.38;letter-spacing:-.02em}}
.cursor{{position:absolute;left:0;top:0;width:64px;height:64px;z-index:30}}
.rip{{position:absolute;left:-14px;top:-14px;width:40px;height:40px;border-radius:50%;border:5px solid {C['accent']};opacity:0}}
.counter{{position:absolute;left:0;right:0;top:400px;text-align:center}}
.cl{{font-size:36px;font-weight:700;color:{C['muted']}}}
.cv{{font-size:220px;font-weight:900;line-height:1;color:{C['accent']};letter-spacing:-.04em}}
.cv b{{font-size:90px;margin-left:10px}}
.sumpill{{position:absolute;left:50%;transform:translateX(-50%);top:760px;background:{C['navy']};color:#fff;font-size:38px;font-weight:700;padding:22px 44px;border-radius:60px;white-space:nowrap}}
.otitle{{position:absolute;left:0;right:0;top:920px;text-align:center;font-size:{T['l']}px;font-weight:900;line-height:1.35}}
.save{{position:absolute;left:50%;transform:translateX(-50%);top:1170px;display:flex;align-items:center;gap:16px;background:#fff;border:3px solid {C['accent']};padding:18px 38px;border-radius:60px;font-size:38px;font-weight:900;white-space:nowrap}}
'''

page = f'''<!doctype html>
<html lang="ko">
<head><meta charset="UTF-8"/><meta name="viewport" content="width=1080, height=1920"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>{css}</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
{chr(10).join(body)}
<audio id="music" class="clip" src="assets/audio.wav" data-start="0" data-duration="{DUR}" data-track-index="9" data-volume="1"></audio>
</div>
<script>
const tl = gsap.timeline({{paused:true}});
{chr(10).join(js)}
const TY = {typer_js};
function upd(){{
  const t = tl.time();
  for (const [id, txt, s, d, clr] of TY) {{
    if (t < s || t >= clr + 0.0001) {{ if (t >= clr || t < s) {{ const prev = TY.filter(x => x[0]===id && x[4] <= t && x[2] < t); }} }}
  }}
  const byId = {{}};
  for (const [id, txt, s, d, clr] of TY) {{
    if (!(id in byId)) byId[id] = '';
    if (t >= s && t < clr) byId[id] = txt.slice(0, Math.round(Math.min(1, (t - s) / d) * txt.length));
  }}
  for (const id in byId) document.getElementById(id).textContent = byId[id];
  document.querySelectorAll('.caret').forEach(c => c.style.opacity = (Math.floor(t * 2.5) % 2 === 0) ? 1 : 0);
  {count_js}
}}
tl.eventCallback("onUpdate", upd);
window.__timelines["main"] = tl;
tl.seek(0); upd();
</script>
</body></html>'''
open(f'{out}/index.html', 'w').write(page)

# ---------------- audio: 120bpm bed + sfx ----------------
SR = 44100
N = int(SR * DUR)
t = np.arange(N) / SR
mus = np.zeros(N)
rng = np.random.default_rng(int(spec.get('seed', 7)))
def env(n, a, d):
    x = np.arange(n) / SR
    return np.minimum(1, x / max(a, 1e-4)) * np.exp(-x / d)
def place(buf, start, sig, g=1.0):
    i = int(start * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[:j - i] * g
# kick
kn = int(0.35 * SR); kx = np.arange(kn) / SR
kick = np.sin(2 * np.pi * (45 + 90 * np.exp(-kx * 30)) * kx) * np.exp(-kx * 9)
hat = rng.standard_normal(int(0.05 * SR)); hat = np.diff(np.concatenate([[0], hat])) * env(len(hat), 0.001, 0.012)
clap = rng.standard_normal(int(0.18 * SR)) * env(int(0.18 * SR), 0.002, 0.05)
beat = 0.5
duck = np.ones(N)
for b in range(int(DUR / beat)):
    tb = b * beat
    if tb > DUR - 1.2: break
    place(mus, tb, kick, 0.55)
    s = int(tb * SR); e = min(N, s + int(0.25 * SR))
    duck[s:e] = np.minimum(duck[s:e], 0.45 + 0.55 * np.linspace(0, 1, e - s))
    place(mus, tb + 0.25, hat, 0.16)
    if b % 2 == 1: place(mus, tb, clap, 0.10)
# chords Fmaj7 - G6 - Em7 - Am7 (2s each)
chords = [[174.6, 220.0, 261.6, 329.6], [196.0, 246.9, 293.7, 329.6], [164.8, 196.0, 246.9, 293.7], [220.0, 261.6, 329.6, 392.0]]
pad = np.zeros(N)
for c in range(int(np.ceil(DUR / 2))):
    ch = chords[c % 4]; s = c * 2.0; n = int(2.0 * SR); x = np.arange(n) / SR
    e = np.minimum(1, x / 0.08) * np.minimum(1, (2.0 - x) / 0.3)
    sig = sum(np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2 * f * x) for f in ch) * e / 6
    place(pad, s, sig, 0.35)
    bass = np.sin(2 * np.pi * ch[0] / 2 * x) * e
    for q in range(4):  # pluck bass on beats
        place(pad, s + q * 0.5, np.sin(2 * np.pi * ch[0] / 2 * x[:int(0.45 * SR)]) * env(int(0.45 * SR), 0.005, 0.18), 0.5)
    # arp pluck 8ths
    for q in range(8):
        f = ch[[0, 2, 1, 3, 2, 3, 1, 2][q]] * 2
        n2 = int(0.22 * SR); x2 = np.arange(n2) / SR
        place(pad, s + q * 0.25, np.sin(2 * np.pi * f * x2) * env(n2, 0.002, 0.07), 0.12)
mus = (mus + pad * duck)
fade = np.ones(N); fl = int(1.2 * SR); fade[-fl:] = np.linspace(1, 0, fl)
mus *= fade * 0.55
# sfx
fx = np.zeros(N)
def tone(f0, f1, dur, d, g=1.0):
    n = int(dur * SR); x = np.arange(n) / SR
    f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, d) * g
def noise_sweep(dur, g):
    n = int(dur * SR); w = rng.standard_normal(n)
    k = np.linspace(0.02, 0.5, n)
    y = np.zeros(n); acc = 0
    for i2 in range(n):
        acc += k[i2] * (w[i2] - acc); y[i2] = acc
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return y * e * g
WH = noise_sweep(0.35, 1.6); WHS = noise_sweep(0.25, 1.0)
SFX = {
    'whoosh': WH, 'whoosh_s': WHS,
    'pop': tone(500, 1100, 0.12, 0.04, 0.5),
    'tick': tone(1800, 1800, 0.04, 0.01, 0.18),
    'click': np.concatenate([tone(2600, 1800, 0.03, 0.006, 0.45), tone(1200, 900, 0.04, 0.01, 0.25)]),
    'type': None,
    'send': tone(700, 1500, 0.18, 0.06, 0.35),
    'buzz': tone(160, 140, 0.22, 0.12, 0.35),
    'ding': tone(1568, 1568, 0.8, 0.3, 0.3) + tone(2093, 2093, 0.8, 0.25, 0.18),
}
for (tm, kind) in sfx:
    if kind == 'type':
        n = int(0.025 * SR); s = rng.standard_normal(n) * env(n, 0.0005, 0.004) * 0.22
        place(fx, tm, s)
    else:
        place(fx, tm, SFX[kind])
mix = mus + fx
mix = np.tanh(mix * 1.1) * 0.85
mix /= max(1e-6, np.abs(mix).max()) / 0.89
st = np.stack([mix, mix], 1)
st = (st * 32767).astype(np.int16)
with wave.open(f'{out}/assets/audio.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
print('ok', out, len(typers), len(sfx))
