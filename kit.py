"""The sound kit of all pages: real music, recorded effects, a studio chain for the voice.
Music was made for these pages with ACE-Step 1.5 (MIT), effects are the CC0 "SFX Kit by Wyzowl" and public-domain recordings from Wikimedia Commons.
bed(groups,seed,dur,bpm,peak) -> music · fx(name,seed) -> (sound, moment that must hit) · polish(voice) -> voice. Every function returns None when the kit is missing, so the old sound can step in."""
import os,json,subprocess,tempfile,zlib
import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly
from scipy.ndimage import uniform_filter1d,maximum_filter1d
HERE=os.path.dirname(os.path.abspath(__file__));DIR=os.environ.get('SOUND_KIT') or HERE+'/soundkit';SR=48000
_J=[None]
def info():
    if _J[0] is None:
        try: _J[0]=json.load(open(DIR+'/kit.json'))
        except Exception: _J[0]={}
    return _J[0]
def ready(): return bool(info().get('music'))
db=lambda v:10**(v/20)
def read(f,sr=SR):
    x,s=sf.read(f,dtype='float32',always_2d=True);x=x[:,:2] if x.shape[1]>1 else np.repeat(x,2,1)
    if s!=sr: g=np.gcd(s,sr);x=resample_poly(x,sr//g,s//g,axis=0)
    return x.astype(float)
def stretch(x,r,sr):
    """r>1 is faster; the pitch stays"""
    if abs(r-1)<.002: return x
    with tempfile.TemporaryDirectory() as d:
        sf.write(d+'/a.wav',x,sr,subtype='FLOAT')
        for f in(f'rubberband=tempo={r:.6f}:transients=crisp:pitchq=quality',f'atempo={r:.6f}'):
            if subprocess.run(['ffmpeg','-y','-v','error','-i',d+'/a.wav','-af',f,'-c:a','pcm_f32le',d+'/b.wav'],capture_output=True).returncode==0: return sf.read(d+'/b.wav',always_2d=True)[0]
    return x
def pick(groups,seed,bpm=None,recent=(),tol=.09):
    """a track of these groups, near the wanted tempo (half and double count), not one of the recent ones; the same seed gives the same track"""
    A=info().get('music',[]);M=[m for m in A if m['group'] in groups] or [m for m in A if m['group'] in('heart','tense','play')] or A;o=[]
    for m in M:
        r=1
        if bpm: r=min((bpm*k/m['bpm'] for k in(.5,1,2)),key=lambda q:abs(np.log(q)))
        o.append((abs(np.log(r)),m,r))
    if not o: return None,1
    L=[q for q in o if q[0]<=tol] or sorted(o,key=lambda q:q[0])[:4];F=[q for q in L if q[1]['id'] not in recent] or L
    _,m,r=sorted(F,key=lambda q:zlib.crc32(f"{seed}{q[1]['id']}".encode()))[0];return m,r
def bed(groups,seed,dur,bpm=None,peak=None,recent=(),sr=SR,tail=.9):
    """-> stereo music of this length at a fixed level, the track. Starts on a bar; the strongest moment of the track falls on `peak`"""
    m,r=pick(groups,seed,bpm,recent)
    if not m: return None,None
    x=stretch(read(f"{DIR}/music/{m['file']}",sr),r,sr);bar=240/m['bpm']/r;t0=m['first']/r;L=len(x)/sr;n=int(round(dur*sr));starts=[t0+k*bar for k in range(int((L-t0)/bar)) if t0+k*bar+dur<=L-.3]
    if not starts: # longer than the track: repeat its best part with a short crossfade on a bar
        k=int((L-.5-t0)/bar);a=int(t0*sr);b=int((t0+k*bar)*sr);c=int(.02*sr);w=np.linspace(0,1,c)[:,None];y=x[a:b+c].copy()
        while len(y)<n+c: z=x[a+int(4*bar*sr)//1:b+c].copy();y[-c:]=y[-c:]*(1-w)+z[:c]*w;y=np.concatenate([y,z[c:]])
        y=y[:n]
    else:
        big=m.get('drop');s=starts[0]
        if peak and big: s=min(starts,key=lambda q:(abs(big/r-q-peak)+(0 if loudat(m,q*r)>-5 else 3),q))
        a=int(s*sr);y=x[a:a+n].copy()
    f=int(.004*sr);y[:f]*=np.linspace(0,1,f)[:,None];f=min(n,int(tail*sr));y[-f:]*=(np.cos(np.linspace(0,np.pi/2,f))**1.5)[:,None];return y,dict(m,rate=round(r,4))
def loudat(m,t):
    E=m.get('env') or [0];return E[min(len(E)-1,int(t))]
# ---- effects
_C={}
def fx(name,seed=0,sr=SR):
    """one recording of this kind: (stereo, seconds until its hit). Names: see kinds in kit.json"""
    L=info().get('kinds',{}).get(name)
    if not L: return None
    e=L[int(seed)%len(L)];k=(e['file'],sr)
    if k not in _C:
        x=read(f"{DIR}/fx/{e['file']}",sr);a=int(e.get('from',0)*sr);b=int(e['to']*sr) if e.get('to') else len(x);x=x[a:b].copy();q=min(len(x)//4,int(.006*sr));x[:q]*=np.linspace(0,1,q)[:,None];q=min(len(x)//3,int(.03*sr));x[-q:]*=np.linspace(1,0,q)[:,None];_C[k]=x
    return _C[k]*db(e.get('gain',0)),e.get('sync',0)
# ---- voice
def flt(x,f,k,sr,o=2): return sosfilt(butter(o,f,k,fs=sr,output='sos'),x)
def shelf(x,f,g,sr,high=True):
    y=sosfiltfilt(butter(1,f,'high' if high else 'low',fs=sr,output='sos'),x);return x+y*(db(g)-1)
def polish(v,sr=SR,level=.16):
    """a small studio: rumble out, hum and mud down, hiss gated in the pauses, two gentle compressors, s-sounds tamed, body and air"""
    v=np.asarray(v,float);v=sosfiltfilt(butter(3,75,'high',fs=sr,output='sos'),v);a=np.abs(v);env=np.sqrt(uniform_filter1d(v*v,int(.02*sr))+1e-14);act=env>np.percentile(env,95)*.07
    if not act.any(): return v
    floor=np.percentile(env[~act],50) if (~act).any() else 0;g=np.clip((env/(max(floor,1e-5)*3)),.25,1);v=v*uniform_filter1d(maximum_filter1d(g,int(.05*sr)),int(.03*sr))   # breath stays, hiss goes
    mud=sosfiltfilt(butter(1,[260,480],'band',fs=sr,output='sos'),v);v=v-.16*mud;v=shelf(v,190,1.2,sr,False);v=v+.2*sosfiltfilt(butter(1,[2600,5200],'band',fs=sr,output='sos'),v)
    if sr>=32000: v=shelf(v,7000,3.6,sr)
    rms=lambda x:np.sqrt(np.mean(x[act]**2)+1e-12)
    for look,ratio,rel in((.006,2.2,.06),(.03,1.9,.18)):   # fast one for peaks, slow one for evenness
        e=np.sqrt(uniform_filter1d(v*v,int(look*2*sr))+1e-14);e=maximum_filter1d(e,int(look*2*sr));G=np.minimum(1,(e/(rms(v)*1.05))**(1/ratio-1));v=v*uniform_filter1d(G,int(rel*sr))
    hi=sosfiltfilt(butter(2,[5200,min(11500,sr*.46)],'band',fs=sr,output='sos'),v);es=np.sqrt(uniform_filter1d(hi*hi,int(.006*sr))+1e-14);lim=rms(v)*.34;v=v+hi*(uniform_filter1d(np.minimum(1,lim/es),int(.005*sr))-1)
    v=v*(level/rms(v));return np.tanh(v/.72)*.72
# ---- loudness
def _k(sr):
    from scipy.signal import bilinear_zpk
    # ITU-R BS.1770 weighting, rebuilt for any rate
    import math
    f0,G,Q=1681.974450955533,3.999843853973347,.7071752369554196;K=math.tan(math.pi*f0/sr);Vh=10**(G/20);Vb=Vh**.4996667741545416;a0=1+K/Q+K*K
    s1=[(Vh+Vb*K/Q+K*K)/a0,2*(K*K-Vh)/a0,(Vh-Vb*K/Q+K*K)/a0,1,2*(K*K-1)/a0,(1-K/Q+K*K)/a0];f0,Q=38.13547087602444,.5003270373238773;K=math.tan(math.pi*f0/sr);a0=1+K/Q+K*K
    return np.array([s1,[1,-2,1,1,2*(K*K-1)/a0,(1-K/Q+K*K)/a0]])
def lufs(x,sr=SR):
    y=sosfilt(_k(sr),x,axis=0)**2;w,h=int(.4*sr),int(.1*sr);c=np.cumsum(np.concatenate([[0],y.sum(1)]));i=np.arange(0,max(1,len(x)-w),h);p=(c[np.minimum(i+w,len(x))]-c[i])/w
    if not(p>1e-9).any(): return -70.
    L=-.691+10*np.log10(p+1e-15);q=p[L>-70];g=-.691+10*np.log10(q.mean()+1e-15)-10;return float(-.691+10*np.log10(p[L>g].mean()+1e-15))
def master(x,sr=SR,target=-14.,ceil=-1.6):
    """glue, then loudness and a look-ahead limiter; true peaks stay under the ceiling"""
    x=sosfilt(butter(2,28,'high',fs=sr,output='sos'),x,axis=0);c=db(ceil);g=db(target-lufs(x,sr));pk4=lambda y:np.maximum(np.abs(y),0).max(1)
    for _ in range(4):
        y=x*g;need=np.minimum(1,c*.97/np.maximum(maximum_filter1d(pk4(y),int(.010*sr)),1e-9));y=y*uniform_filter1d(need,int(.008*sr))[:,None];d=target-lufs(y,sr)
        if abs(d)<.15: break
        g*=db(d)
    tp=max(np.abs(resample_poly(y[:,k],4,1)).max() for k in(0,1));return y*min(1,c/tp)
def get():
    """fetch the kit once (GitHub keeps it for all pages). Without it every page goes on with its old sound, so a bad connection never stops a reel"""
    import tarfile,urllib.request,time
    U='https://github.com/ShankarXD/versus-atlas/releases/download/sound-kit/soundkit.tar'
    if ready(): print('sound kit is here:',len(info()['music']),'tracks');return
    for n in range(4):
        try:
            os.makedirs(DIR,exist_ok=True);urllib.request.urlretrieve(U,DIR+'.tar')
            with tarfile.open(DIR+'.tar') as t: t.extractall(os.path.dirname(DIR),filter='data')
            os.remove(DIR+'.tar');_J[0]=None;print('sound kit:',len(info().get('music',[])),'tracks');return
        except Exception as e: print('sound kit not loaded:',repr(e)[:140],flush=True);time.sleep(4+6*n)
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['get']: get()
