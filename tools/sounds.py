"""Synthesises every sound in the pack from scratch (mono Ogg Vorbis, loops are sample-seamless)."""
import numpy as np, os, subprocess, soundfile as sf
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'assets', 'apexsc', 'sounds'); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
def save(n, x, peak=.89, drive=0):
    x = x - x.mean(); x = np.tanh(drive*x/x.std()) if drive else x; x = x / (np.abs(x).max() + 1e-9) * peak; w = f'/tmp/_{os.getpid()}.wav'; sf.write(w, x, SR, subtype='PCM_16')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',w,'-ac','1','-c:a','libvorbis','-q:a','5',os.path.join(OUT, n + '.ogg')], check=True); os.remove(w)
def band(n, res, tilt, lo=30, hi=14000):
    f = np.fft.rfftfreq(n, 1/SR); H = (f/lo)**2/(1+(f/lo)**2) / (1+(f/hi)**4) * (1+f/250.)**(-tilt); P = np.full(len(f), .35)
    for fc, q, g in res: P += g/(1+((f-fc)*q/fc)**2)
    return H*P
def noise(n): return rng.standard_normal(n)
ENG = dict(v12=dict(N=12, res=[(170,2,.9),(480,3,1.5),(1150,3,1.7),(2300,4,1.3),(4200,4,.6)], tilt=.75, sub=.10, turbo=0, var=.07),
           v8=dict(N=8, res=[(120,2,1.5),(330,3,1.8),(820,3,1.6),(1900,4,1.0),(3600,4,.45)], tilt=.95, sub=.30, turbo=.05, var=.10),
           w16=dict(N=16, res=[(75,1.6,2.4),(190,2,2.0),(420,3,1.2),(1000,3,.7),(2600,4,.3)], tilt=1.25, sub=.26, turbo=.11, var=.12))
def engine(e, rpm, sec=2.4, load=1.0):
    E = ENG[e]; N = E['N']; T = 120./rpm; K = max(8, round(sec/T)); n = int(round(K*T*SR)); os_ = 4; x = np.zeros(n*os_)
    cyl = 1 + E['var']*rng.standard_normal(N); cyl[::2] *= 1+E['sub']
    for k in range(K):
        for i in range(N):
            t = (k+(i+.012*rng.standard_normal()*(1800/rpm)**.5)/N)/K; a = cyl[i]*(1+.10*rng.standard_normal()*(1500/rpm)**.5); x[int(t*n*os_) % (n*os_)] += a
    X = np.fft.rfft(x)[:n//2+1]; roll = 14000*(.35+.65*min(1, rpm/6000)); y = np.fft.irfft(X*band(n, E['res'], E['tilt'], hi=roll), n); y /= np.abs(y).std()+1e-9; y = y/np.std(y)
    env = np.fft.irfft(np.fft.rfft(np.abs(y))*(np.fft.rfftfreq(n,1/SR) < 600), n); env = env/np.mean(np.abs(env)); ns = np.fft.irfft(np.fft.rfft(noise(n))*band(n, E['res'], .55, 200), n); ns /= ns.std()
    y = np.tanh(y*(.55+.35*load)) + ns*np.clip(env,0,3)*(.10+.06*rpm/8000)
    if E['turbo']:
        t = np.arange(n)/SR; f = round((2600+rpm*.55)*n/SR)*SR/n; y += E['turbo']*np.sin(2*np.pi*f*t+.6*np.sin(2*np.pi*round(5*n/SR)/n*np.arange(n)))*min(1.2, rpm/5000)
        w = np.fft.irfft(np.fft.rfft(noise(n))*np.exp(-((np.fft.rfftfreq(n,1/SR)-f)/500)**2), n); y += E['turbo']*.8*w/w.std()*min(1, rpm/5000)
    return y
# notes in Hz (whole numbers over a 2 s loop keep it seamless), then resonances of the trumpet: (centre, width, dB)
HORN = dict(tempesta=dict(notes=(440,554), res=((900,500,5),(2300,900,7),(3900,900,1)), fall=7.5),        # bright twin trumpets
            strale=dict(notes=(392,494,587), res=((800,450,5),(1900,800,7),(3300,900,2)), fall=8.5),       # three racing air horns
            corvus=dict(notes=(311,392), res=((600,350,6),(1500,700,6),(2600,800,0)), fall=9.5))          # deep and mellow
def horn(notes, res, fall):
    """Horn trumpets: a full overtone series shaped by the trumpet's resonances, slightly unsteady like a real diaphragm, with a short echo."""
    n = 2*SR; t = np.arange(n)/SR; r = np.random.default_rng(int(notes[0])); y = np.zeros(n)
    wob = lambda hz, k: sum(r.standard_normal()*np.sin(2*np.pi*(m/2)*t+r.uniform(0,6.28)) for m in range(1, int(hz*2)))/hz**.5*k      # smooth, loops with the sound
    for f0 in notes:
        ph = 2*np.pi*f0*t+wob(9, .10); x = np.zeros(n)
        for k in range(1, int(9500/f0)+1):
            f = f0*k; db = -fall*max(0, np.log2(f/700))+sum(g*np.exp(-((f-c)/w)**2) for c, w, g in res)+r.uniform(-1.5,1.5)-(3 if k == 1 else 0)
            x += 10**(db/20)*np.sin(k*ph+np.pi*k*k/12)
        y += x/x.std()*(1+wob(14, .025))
    y /= y.std(); w = np.fft.irfft(np.fft.rfft(r.standard_normal(n))*np.exp(-((np.fft.rfftfreq(n,1/SR)-2200)/1500)**2), n); y += .03*w/w.std()
    e = np.zeros(n); m = int(.11*SR); e[:m] = r.standard_normal(m)*np.exp(-np.arange(m)/(.028*SR)); e[:int(.004*SR)] = 0; e /= np.sqrt((e**2).sum()); e[0] = 1/.28; f = np.fft.rfftfreq(n,1/SR)
    y = np.fft.irfft(np.fft.rfft(y)*np.fft.rfft(e)/(1+(f/6500)**4), n); i = np.argmin(np.abs(y[:4000])+np.abs(np.roll(y,1)[:4000])); return np.tanh(np.roll(y,-i)/y.std()*.55)
def sweep(e, f, sec):
    """Engine note following rpm curve f(0..1)."""
    base = engine(e, 3000, 3); n = int(sec*SR); r = np.array([f(i/n) for i in range(0, n, 64)]); r = np.interp(np.arange(n), np.arange(0, n, 64), r)/3000; p = np.cumsum(r) % len(base)
    return np.interp(p, np.arange(len(base)), base)
def env_(n, a, d): t = np.arange(n)/SR; return np.minimum(1, t/a)*np.exp(-t/d)
def filt(x, lo, hi): f = np.fft.rfftfreq(len(x), 1/SR); return np.fft.irfft(np.fft.rfft(x)*((f/lo)**2/(1+(f/lo)**2))/(1+(f/hi)**4), len(x))
if __name__ == '__main__':
    for e, (a, b, c) in dict(v12=(1100,4000,7800), v8=(950,3600,7200), w16=(800,3000,6000)).items():
        save(e+'_idle', engine(e, a, 3, .3), .36, .9); save(e+'_mid', engine(e, b), .80); save(e+'_high', engine(e, c), .89)
        n = int(1.9*SR); t = np.linspace(0,1,n); x = sweep(e, lambda u: a*(.45+2.0*np.exp(-((u-.22)/.12)**2)+.55*min(1,u/.2)), 1.9)*np.minimum(1, t*14)*np.minimum(1,(1-t)*4)
        save(e+'_start', x, .85); n = int(1.1*SR); t = np.linspace(0,1,n); save(e+'_stop', sweep(e, lambda u: a*max(.12,1-u*.95), 1.1)*(1-t)**1.3, .5)
        n = int(.42*SR); q = filt(noise(n),60,2600)*env_(n,.002,.05)+.5*np.sin(2*np.pi*70*np.arange(n)/SR)*env_(n,.002,.09); q[int(.13*SR):] += .6*filt(noise(n),80,3200)[:n-int(.13*SR)]*env_(n,.002,.035)[:n-int(.13*SR)]; save(e+'_backfire', np.tanh(q*2.2), .8)
    n = int(1.0*SR); t = np.arange(n)/SR; k = 9; ph = (t*k) % 1; f = round(230)*1.; crank = (np.sin(2*np.pi*f*t)+.5*np.sin(4*np.pi*f*t)+.3*np.sin(6*np.pi*f*t))*(.45+.55*np.sin(np.pi*ph)**2)+.35*np.fft.irfft(np.fft.rfft(noise(n))*band(n,[(900,2,2)],.5),n)*np.sin(np.pi*ph)**2; save('crank', crank, .55)
    n = int(.5*SR); w = filt(noise(n),900,7000)*env_(n,.012,.13); save('blowoff', w, .55)
    n = int(.12*SR); save('shift', filt(noise(n),300,3500)*env_(n,.001,.014)+.5*np.sin(2*np.pi*160*np.arange(n)/SR)*env_(n,.001,.02), .6)
    for c in HORN: save('horn_'+c, horn(**HORN[c]), .8)
    n = int(.9*SR); t = np.arange(n)/SR; o = filt(noise(n),500,4000)*env_(n,.001,.018)*1.2+.12*np.sin(2*np.pi*(180+90*t)*t)*np.minimum(1,t*8)*np.maximum(0,1-t/.9)+.10*filt(noise(n),200,1500)*np.maximum(0,1-t/.8); save('door_open', o, .5)
    n = int(.55*SR); t = np.arange(n)/SR; c = np.sin(2*np.pi*78*t)*env_(n,.002,.07)*1.4+filt(noise(n),90,900)*env_(n,.002,.05)*1.2+filt(noise(n),1200,5000)*env_(n,.001,.012)*.5; save('door_close', c, .75)
    n = int(.05*SR); save('blinker', filt(noise(n),1500,7000)*env_(n,.0005,.004), .35)
