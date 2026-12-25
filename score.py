"""Original score + sound design cut to the story: soft piano and strings that rise with each line's tension. python3 score.py out/ID.json"""
import sys,json,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve,resample_poly
J=json.load(open(sys.argv[1]));SR=44100;D=J['dur'];n=int(D*SR);R=np.random.default_rng(J['seed']);L=J['lines']
mu=np.zeros((n,2));fx=np.zeros((n,2));tt=lambda d:np.arange(int(d*SR))/SR;mid=lambda m:440*2**((m-69)/12)
def fader(spans,n,low,SR=44100,down=.32,up=.75,hold=.55):
    """music level: glides down just before a voice starts, stays down through short pauses, rises gently after it"""
    S=[]
    for a,b in sorted(spans):
        if S and a-S[-1][1]<hold+up*.5: S[-1][1]=max(b,S[-1][1])
        else: S.append([a,b])
    t=np.arange(n)/SR;g=np.ones(n);sm=lambda u:(lambda v:v*v*(3-2*v))(np.clip(u,0,1))
    for a,b in S: g=np.minimum(g,1-(1-low)*sm((t-(a-down))/down)*(1-sm((t-b-.12)/up)))
    return g
def flt(x,f,k):return sosfilt(butter(2,f,k,fs=SR,output='sos'),x)
def put(b,at,x,g=1,p=.5):
    i=int(at*SR)
    if i<0:x=x[-i:];i=0
    if i<n:x=x[:n-i];b[i:i+len(x),0]+=x*g*np.cos(p*np.pi/2)*1.3;b[i:i+len(x),1]+=x*g*np.sin(p*np.pi/2)*1.3
def piano(m,v=1,d=3.2):
    f=mid(m);t=tt(d);x=sum(a*np.sin(2*np.pi*f*k*np.sqrt(1+.0004*k*k)*t)*np.exp(-t*(1.1+.55*k)*(f/260)**.35) for k,a in((1,1),(2,.42*v),(3,.2*v),(4,.1*v),(5,.05*v)));return (x+.05*flt(R.normal(size=len(t)),1800,'low')*np.exp(-t*60))*np.minimum(1,t*260)*v
def string(m,d,v=1):
    f=mid(m);t=tt(d);x=sum(((f*c*t+p)%1-.5) for c,p in((1,0),(1.004,.3),(.996,.7)));return flt(x,900+900*v,'low')*np.minimum(1,t/.9)*np.minimum(1,(d-t)/.9)*.22*v
bpm=J.get('bpm',72);B=60/bpm;key=J.get('key',57+J['seed']*5%7)
# minor feeling while it hurts, lifts to major once they turn towards each other
lift=next((l['t0'] for l in L if l['e'] in('happy','relaxed') and l['t0']>D*.5),D*.62)
lift=D*2 if J.get('part')==1 else lift # part 1 never resolves
sad=[[0,3,7],[-4,0,3],[3,7,10],[-2,2,5]];hope=[[3,7,10],[-2,2,5],[0,3,7],[-4,0,3]]
ten=lambda t:np.interp(t,[l['t0'] for l in L],[l['k']/100 for l in L])
b=0;bar=0
while b*B<D-1.2:
    t0=b*B;ch=(hope if t0>=lift else sad)[bar%4];k=ten(t0);put(mu,t0,piano(key-24+ch[0],.75,4),.34,.42)
    arp=[ch[0],ch[1],ch[2],ch[1]+12,ch[2],ch[1]] if k<.85 else [ch[0],ch[2],ch[1]+12,ch[2]+12,ch[1]+12,ch[2]]
    for i,q in enumerate(arp): put(mu,t0+i*B*4/6+R.uniform(0,.018),piano(key+q,.5+.3*k),.21+.07*(i==3),.35+.3*(i%2))
    for q in ch: put(mu,t0,string(key-12+q+(12 if t0>=lift else 0),4*B+.9,.45+.75*k*(1.15 if t0>=lift else 1)),.5,.5)
    b+=4;bar+=1
mel=[(0,15),(1.5,14),(2,12),(4,10),(5.5,12),(6,14),(8,15),(10,19)];[put(mu,lift+a*B,piano(key+12+m-12,.8),.27,.6) for a,m in mel if lift+a*B<D-1]
# rain-of-city air, heartbeat under the peaks, whoosh into each spike, a soft hit on the hook, page turn, cup
air=flt(R.normal(size=n),420,'low')*.05;fx+=np.stack([air,np.roll(air,900)],1)
ST=J.get('set','rooftop');swell=lambda p,ph:(.5+.5*np.sin(2*np.pi*np.arange(n)/SR/p+ph))**2
if ST=='rain': q=flt(R.normal(size=(n,2)).T,[900,7500],'band').T*.05;fx+=q
if ST=='beach': fx+=np.stack([flt(R.normal(size=n),1500,'low')*swell(7.3,f)*.22 for f in(0,.5)],1)
if ST=='station':
    fx+=np.stack([flt(R.normal(size=n),[200,900],'band')*swell(9,f)*.10 for f in(0,1)],1);tr=min(D-6,D*.52-2.5);z=tt(6);put(fx,tr,(flt(R.normal(size=len(z)),[70,700],'band')*(1+.7*np.sign(np.sin(2*np.pi*3.1*z))*.4))*np.sin(np.pi*z/6)**2,.42,.7)
if ST in('park','rooftop'):
    for _ in range(9 if ST=='park' else 0): z=tt(.5);a0=R.uniform(.3,D-1);f0=R.uniform(2600,4200);[put(fx,a0+.13*k,np.sin(2*np.pi*(f0*z[:3500]+R.uniform(300,900)*np.sin(40*z[:3500])/40))*np.sin(np.pi*np.arange(3500)/3500)**2,.022,R.uniform(.1,.9)) for k in range(R.integers(2,5))]
if ST=='kitchen':
    for k in range(int(D)): z=tt(.03);put(fx,k+.4,flt(R.normal(size=len(z)),[2500,6000],'band')*np.exp(-z*220),.05 if k%2 else .035,.8)
def beat(t):
    for q,g in((0,1),(.23,.7)): z=tt(.25);put(fx,t+q,np.sin(2*np.pi*(52*z+3*(1-np.exp(-z*30))))*np.exp(-z*17),.6*g)
def whoosh(t,d=.55,g=.3): z=tt(d);u=z/d;put(fx,t-d,flt(R.normal(size=len(z)),[500,5200],'band')*u**2.4*np.minimum(1,(1-u)*14),g)
for i,l in enumerate(L):
    up=l['k']-(L[i-1]['k'] if i else 40)
    if l['k']>=88 and l['t0']<lift: beat(l['t1']-.05)
    if up>=13: whoosh(l['t0']-.02);z=tt(1.6);put(fx,l['t0']-.03,np.sin(2*np.pi*(41*z+2.2*(1-np.exp(-z*9))))*np.exp(-z*2.6),.4)
    if l.get('act')=='book' and (not i or L[i-1].get('act')!='book' or l['s']=='book'): z=tt(.3);put(fx,l['t0']-.22,flt(R.normal(size=len(z)),[2200,9000],'band')*np.sin(np.pi*z/.3)**2*(1+.8*np.sin(z*90)),.13,.65)
z=tt(1.2);put(fx,L[-1]['t1']+.35,sum(np.sin(2*np.pi*mid(key+24+q)*z)*np.exp(-z*4.2) for q in(3,10,15))*.2,.5)
h=R.normal(size=(int(2.2*SR),2))*np.exp(-np.arange(int(2.2*SR))/SR*2.7)[:,None];h=np.stack([flt(h[:,0],3800,'low'),flt(h[:,1],3800,'low')],1);h/=np.sqrt((h**2).sum(0));wet=np.stack([fftconvolve(mu[:,c],h[:,c])[:n] for c in(0,1)],1);mu=mu*.72+wet*.5
rv=next((i for i,l in enumerate(L) if l.get('reveal')),None)
if rv:
    a0,a1,a2=L[rv-1]['t1'],L[rv]['t0'],L[rv]['t1'];T_=np.arange(n)/SR;hush=np.interp(T_,[0,a0-.1,a1-.12,a2-.15,a2+.5,D],[1,1,.05,.12,1.25,1.25]);mu*=hush[:,None];fx*=np.interp(T_,[0,a0,a1,a2,a2+.2,D],[1,1,.35,.35,1,1])[:,None]
    z=tt(2.6);put(fx,a2+.02,np.sin(2*np.pi*(36*z+4*(1-np.exp(-z*7))))*np.exp(-z*1.5),.75);put(mu,a2+.05,piano(key-12,1.1,4),.4,.45);put(mu,a2+.05,piano(key+7,1,4),.3,.6);put(fx,a1-.05,np.sin(2*np.pi*(48*tt(.5)))*np.exp(-tt(.5)*9),.45)
v,_=sf.read(sys.argv[1].replace('.json','.voice.wav'));v=resample_poly(v,147,80)[:n];v=np.pad(v,(0,n-len(v)));
for l in L: # a voice from a phone, letter or memory sounds far away
    if l.get('remote'): i,j=int(max(0,l['t0']-.05)*SR),int((l['t1']+.08)*SR);q=flt(flt(v[i:j],380,'high'),3000,'low');v[i:j]=np.tanh(q*2.2)*.62
v=flt(v,85,'high');lv=np.abs(v);cg=1/np.maximum(1,(np.convolve(lv,np.ones(900)/900,'same')/.16)**.45);v=v*cg;room=fftconvolve(v,h[:,0])[:n]
sp=[(l['t0'],l['t1']) for l in L];duck=fader(sp,n,.30);fd=fader(sp,n,.6)
mu/=np.abs(mu).max();out=mu*.46*duck[:,None]+fx*.5*fd[:,None]+(v*1.0+room*.045)[:,None]*.95;f=int(.7*SR);out[-f:]*=np.linspace(1,0,f)[:,None];out=np.tanh(out*.95);out*=.8/np.abs(out).max();sf.write(sys.argv[1].replace('.json','.wav'),out,SR)
