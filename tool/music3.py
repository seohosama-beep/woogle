# 잔잔한 로파이 비트 (KANG AI v2) — music(total, seed, key)
import numpy as np, random
SR = 44100
def _add(buf, x, at):
    i = int(at * SR); e = min(len(buf), i + len(x))
    if e > i: buf[i:e] += x[:e - i]
def _f(m): return 440 * 2 ** ((m - 69) / 12)
def _env(n, a=.01, r=.3):
    t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-t / r)
def rhodes(m, du, v=.12):
    n = int(du * SR); t = np.arange(n) / SR; f = _f(m)
    x = np.sin(2*np.pi*f*t) + .35*np.sin(2*np.pi*2*f*t)*np.exp(-t*3) + .12*np.sin(2*np.pi*3.01*f*t)*np.exp(-t*6)
    trem = 1 + .15*np.sin(2*np.pi*4.5*t)
    return v * x * trem * np.minimum(t/.008, 1) * np.exp(-t/1.6)
def kick(v=.55):
    n = int(.3*SR); t = np.arange(n)/SR; f = 90*np.exp(-t*18)+42
    return v*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*9)
def snare(v=.18):
    n = int(.22*SR); t = np.arange(n)/SR
    nz = np.convolve(np.random.randn(n), np.ones(6)/6, 'same')
    return v*(nz*np.exp(-t*22) + .4*np.sin(2*np.pi*190*t)*np.exp(-t*30))
def hat(v=.035):
    n = int(.06*SR); t = np.arange(n)/SR
    nz = np.random.randn(n); nz = nz - np.convolve(nz, np.ones(4)/4, 'same')
    return v*nz*np.exp(-t*60)
def bass(m, du, v=.22):
    n = int(du*SR); t = np.arange(n)/SR
    return v*np.sin(2*np.pi*_f(m)*t)*np.minimum(t/.01, 1)*np.exp(-t/.9)
PROGS = [
    [[50,53,57,60],[55,59,62,65],[48,52,55,59],[45,48,52,55]],   # Dm9-G13-Cmaj7-Am7
    [[53,57,60,64],[52,55,59,62],[50,53,57,60],[55,59,62,65]],   # Fmaj7-Em7-Dm7-G7
    [[48,52,55,59],[45,48,52,55],[50,53,57,60],[55,58,62,65]],   # Cmaj7-Am7-Dm7-G7sus
]
def music(total, seed=1, key=0):
    np.random.seed(seed); rng = random.Random(seed)
    bpm = rng.choice([82, 86, 90]); b = 60 / bpm; sw = b * .08
    prog = rng.choice(PROGS)
    buf = np.zeros(int((total + 2) * SR))
    t = 0; bar = 0
    while t < total + 1:
        ch = [m + key for m in prog[bar % 4]]
        for j, m in enumerate(ch): _add(buf, rhodes(m, b*4), t + j*.012)
        _add(buf, bass(ch[0]-12, b*2), t); _add(buf, bass(ch[0]-12, b*1.5), t + b*2.5)
        for k in range(4):
            bt = t + k*b
            if k in (0,) or (k == 2 and bar % 2): _add(buf, kick(), bt)
            if k == 2 and not bar % 2: _add(buf, kick(.4), bt + b/2)
            if k in (1, 3): _add(buf, snare(), bt)
            _add(buf, hat(), bt); _add(buf, hat(.022), bt + b/2 + sw)
        if bar % 2 == 1:  # 짧은 멜로디
            for k in range(3):
                _add(buf, rhodes(ch[rng.randrange(4)] + 12, b, .05), t + b*(1 + k) + sw)
        t += b*4; bar += 1
    crackle = np.zeros(len(buf)); idx = np.random.randint(0, len(buf), int(len(buf)/2500))
    crackle[idx] = np.random.uniform(-.08, .08, len(idx))
    buf += crackle + .004*np.random.randn(len(buf))
    # 부드럽게: 간단한 로우패스
    buf = np.convolve(buf, np.ones(5)/5, 'same')
    buf = buf[:int(total*SR)]
    buf = np.tanh(buf * 1.4) / np.tanh(1.4)
    fi = int(.5*SR); buf[:fi] *= np.linspace(0, 1, fi)
    return buf
