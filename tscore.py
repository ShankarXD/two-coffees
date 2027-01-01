"""Music, sound effects and final mix for the narrated 3D town stories. Music and effects come from the sound kit (kit.py); without the kit everything is synthesised here.
python3 tscore.py out/ID.json   reads out/ID.json + out/ID.voice.wav, writes out/ID.wav (44.1 kHz stereo)"""
import sys,json,re,os,numpy as np,soundfile as sf,kit
from scipy.signal import butter,sosfilt,lfilter,fftconvolve,resample_poly
from scipy.ndimage import uniform_filter1d,maximum_filter1d
SR=44100;TAU=2*np.pi;R=np.random.default_rng(1)
tt=lambda d:np.arange(max(1,int(d*SR)))/SR
mid=lambda m:440*2**((m-69)/12)
db=lambda x:10**(x/20)
sm=lambda u:(lambda v:v*v*(3-2*v))(np.clip(u,0,1))
noise=lambda k:R.normal(size=int(k))
def flt(x,f,k,o=2):return sosfilt(butter(o,f,k,fs=SR,output='sos'),x,axis=0)
def edges(x,a=.004,b=.02):
    a,b=min(len(x)//2,int(a*SR)),min(len(x)//2,int(b*SR));x=x.copy()
    w=lambda k:sm(np.arange(k)/k).reshape((-1,)+(1,)*(x.ndim-1))
    if a:x[:a]*=w(a)
    if b:x[-b:]*=w(b)[::-1]
    return x
def put(b,at,x,g=1.,p=.5):
    """add mono (panned) or stereo sound x to the stereo bus b"""
    i=int(at*SR)
    if i<0:x=x[-i:];i=0
    x=x[:max(0,len(b)-i)]
    if not len(x):return
    if x.ndim==2:b[i:i+len(x)]+=x*g
    else:b[i:i+len(x),0]+=x*g*np.cos(p*np.pi/2)*1.41;b[i:i+len(x),1]+=x*g*np.sin(p*np.pi/2)*1.41
def loud(x,w=.05):
    """RMS of the loudest w seconds"""
    e=x*x if x.ndim==1 else (x*x).mean(1);k=max(1,min(len(e),int(w*SR)));return np.sqrt(max(np.convolve(e,np.ones(k)/k,'same').max() if k<64 else uniform_filter1d(e,k,mode='constant').max(),1e-18))
def fader(spans,n,low,down=.32,up=.75,hold=.55):
    """level that glides down just before speech, stays down through short pauses and rises gently after"""
    S=[]
    for a,b in sorted(spans):
        if S and a-S[-1][1]<hold+up*.5:S[-1][1]=max(b,S[-1][1])
        else:S.append([a,b])
    t=np.arange(n)/SR;g=np.ones(n)
    for a,b in S:g=np.minimum(g,1-(1-low)*sm((t-(a-down))/down)*(1-sm((t-b-.12)/up)))
    return g

# ---------------------------------------------------------------- instruments
CACHE={}
def memo(f):
    def w(*a):
        k=(f.__name__,)+tuple(round(x,2) if isinstance(x,float) else x for x in a)
        if k not in CACHE:CACHE[k]=f(*k[1:])
        return CACHE[k]
    return w
@memo
def piano(m,v=.7,d=3.):
    f=mid(m);t=tt(d);x=np.zeros(len(t))
    for k in range(1,9):
        fk=f*k*np.sqrt(1+.0004*k*k)
        if fk>9000:break
        a=(1,.5,.3,.16,.1,.06,.04,.02)[k-1]*v**(.45*(k-1));dec=(.9+.5*k)*(f/260)**.4
        x+=a*(np.sin(TAU*fk*t)+.6*np.sin(TAU*fk*1.0007*t+1))*(.75*np.exp(-t*dec*1.7)+.25*np.exp(-t*dec*.5))
    return edges((x+.09*flt(noise(len(t)),900,'low')*np.exp(-t*70))*np.minimum(1,t*300)*v*.6,.001,.25)
@memo
def pizz(m,v=.7,d=.75):
    """plucked string: a noise burst circulating in a damped loop, through a small wooden body"""
    f=mid(m);n=int(d*SR);s=.42;P=SR/f-s;M=int(P);fr=P-M;tap=np.convolve([1-s,s],[1-fr,fr])*np.exp(-5.2/f*(f/300)**.35)
    e=np.zeros(n);b=flt(noise(M+1),1500+2600*v,'low',1);b-=b.mean();e[:M+1]=b-np.roll(b,max(1,M//5))
    a=np.zeros(M+3);a[0]=1;a[M:M+3]-=tap;x=lfilter([1],a,e);x+=.9*flt(x,[190,420],'band',1);t=tt(d)[:n]
    x=x/np.abs(x).max()*np.exp(-t*3.2);return edges(x*v*.75,.0015,.12)
@memo
def marimba(m,v=.7,d=1.1):
    f=mid(m);t=tt(d);x=np.sin(TAU*f*t)*np.exp(-t*4.6*(f/300)**.5)+.24*np.sin(TAU*f*3.93*t)*np.exp(-t*17)+.07*np.sin(TAU*f*9.2*t)*np.exp(-t*45)*(f<900)
    return edges((x+.12*flt(noise(len(t)),1400,'low')*np.exp(-t*160))*np.minimum(1,t*900)*v*.7,.001,.1)
@memo
def glock(m,v=.5,d=2.2):
    f=mid(m);t=tt(d);return edges(sum(a*np.sin(TAU*f*r*t)*np.exp(-t*k) for a,r,k in((1,1,2.6),(.25,2.76,5),(.08,5.4,11)) if f*r<12000)*np.minimum(1,t*500)*v*.4,.001,.2)
@memo
def wave(m,bright):
    f=mid(m);k=np.arange(1,max(2,min(60,int(9000/f)))+1);h=k*f;a=1/k*np.exp(-h/(900+2600*bright))*(1+.8*np.exp(-((h-450)/160)**2)+.6*np.exp(-((h-1100)/300)**2))
    s=np.zeros(2049,complex);s[1:len(k)+1]=a*np.exp(1j*np.random.default_rng(m).uniform(0,TAU,len(k)));w=np.fft.irfft(s,4096);return w/np.sqrt((w*w).mean())
def strings(m,d,v=.6,bright=.4,att=.45,rel=.5,trem=0,curve=None):
    """a small section: five slightly detuned players with vibrato, spread left to right"""
    f=mid(m);t=tt(d+rel);w=wave(int(m),round(float(bright),1));out=np.zeros((len(t),2));env=sm(t/att)*sm((d+rel-t)/rel)
    if curve is not None:env=env*curve(t/(d+rel))
    for c,p in((-7,.12),(-3,.35),(0,.5),(4,.66),(8,.9)):
        ph=f*2**(c/1200)*t+f*.0028/5.4/TAU*np.sin(TAU*(5.1+R.uniform(0,.7))*t+R.uniform(0,6))*sm(t/.6)+R.uniform()
        x=w[(ph*4096).astype(np.int64)&4095]
        if trem:x=x*(.62+.38*np.sin(TAU*(trem+R.uniform(-.7,.7))*t+R.uniform(0,6)))
        out[:,0]+=x*np.cos(p*np.pi/2);out[:,1]+=x*np.sin(p*np.pi/2)
    return out*env[:,None]*v*.085
@memo
def spicc(m,v=.6,d=.2):
    t=tt(d);w=wave(int(m),.6);f=mid(m);x=sum(w[((f*c*t+q)*4096).astype(np.int64)&4095] for c,q in((1,.1),(1.004,.4),(.996,.8)));return edges(x*np.exp(-t*13)*v*.13,.008,.05)
@memo
def drum(f=70.,v=.7,d=.6):
    t=tt(d);return edges((np.sin(TAU*(f*t+1.6*(1-np.exp(-t*28))))*np.exp(-t*8.5)+.45*np.sin(TAU*f*2.2*t)*np.exp(-t*17)+.25*flt(noise(len(t)),700,'low')*np.exp(-t*38))*v*.8,.002,.08)
def shaker(v=.4):t=tt(.07);return edges(flt(noise(len(t)),[4200,8500],'band',1)*np.exp(-((t-.018)/.016)**2)*v*.3,.004,.01)
def tick(v=.4):t=tt(.09);return (np.sin(TAU*1050*t)+.5*np.sin(TAU*1720*t))*np.exp(-t*75)*np.minimum(1,t*2500)*v*.3
def cymbal(d,v=.5):
    t=tt(d+1.2);u=t/d;e=np.where(u<1,np.clip(u,0,1)**2.6,np.exp(-(t-d)*3.6));return edges(flt(noise(len(t)),[2600,8200],'band',1)*e*v*.2,.02,.3)

# ---------------------------------------------------------------- reading the story
def words_of(s):
    w=s['do'].split()+['',''];return w[0],w[1]
def sections(J,D):
    """[[start,end,mood]] : play storm sad sneak tender build rise warm end dread"""
    S,L,part=J['shots'],J['lines'],J.get('part');line=lambda t:next((l for l in reversed(L) if l['t0']<=t+.35),L[0]);M=[]
    joy=lambda d:len(re.findall(r':(?:happy|laugh|smirk)\b|confetti',d));hurt=lambda d:len(re.findall(r':(?:sad|cry|shock|worry)\b|:(?:down|sitsad)\b',d))
    work=lambda d:len(re.findall(r':(?:hammer|overhead|snap|build)\b|\bto=\d',d));T=lambda s:s['t0']
    for s in S:
        d=s['do'];pl,tm=words_of(s);l=line(s['t0'])
        if tm=='storm' or ' rain' in d or 'lightning' in d:m='storm'
        elif pl in('room','beach') or 'flashback' in d:m='tender'
        elif tm=='grey' or (l['e']=='sad' and tm=='night'):m='sad'
        elif tm=='night':m='sneak'
        elif l['e']=='sad' or (hurt(d)>joy(d) and s['t0']>D*.35):m='tender'
        elif s['t0']>D*.6 and l['e']=='happy':m='warm'
        else:m='play'
        M.append(m)
    rel=bs=be=None
    if part!=1:
        # release: they reach the top / dance / hug after the story has turned happy
        lift=next((l['t0'] for l in L if l['e']=='happy' and l['t0']>D*.5),D*.68)
        c=[T(s) for s in S if T(s)>=lift-.3 and re.search(r'@top|:(?:dance|hug|cheer|spin|jump)\b|confetti',s['do'])];rel=c[0] if c else min((T(s) for s in S),key=lambda t:abs(t-lift))
        # build: the longest run of shots in which people work together
        W=[(work(s['do'])>=1 and joy(s['do'])+work(s['do'])>=2) and T(s)<rel and T(s)>D*.12 for s in S];best=(0,0,0);i=0
        while i<len(S):
            if W[i]:
                j=i
                while j+1<len(S) and (W[j+1] or (j+2<len(S) and W[j+2])):j+=1
                best=max(best,(S[j]['t1']-T(S[i]),i,j));i=j
            i+=1
        if best[0]>=3:
            bs,be=T(S[best[1]]),S[best[2]]['t1']
            if best[1]>0 and re.search(r'confetti|:overhead|:shout|:bell',S[best[1]-1]['do']) and bs-T(S[best[1]-1])<2:bs=T(S[best[1]-1])
        up=max([l['t1'] for l in L if l['e']=='sad' and l['t1']<rel]+[rel-7,be or 0]);up=min((T(s) for s in S),key=lambda t:abs(t-up))
        fin=L[-1]['t0'] if D-L[-1]['t0']<8 else D-6;fin=min((T(s) for s in S if T(s)>rel),key=lambda t:abs(t-fin),default=D-5);fin=min(fin,D-3.2)
        for i,s in enumerate(S):
            t=T(s)+.01
            if bs is not None and bs<=t<be:M[i]='build'
            elif t>=fin:M[i]='end'
            elif t>=rel:M[i]='warm'
            elif t>=up:M[i]='rise'
            elif M[i]=='warm':M[i]='tender'
    else:
        dr=L[-2]['t0'] if len(L)>1 and D-L[-2]['t0']<7 else D-5;dr=min((T(s) for s in S),key=lambda t:abs(t-dr))
        for i,s in enumerate(S):
            if T(s)+.01>=dr:M[i]='dread'
    X=[]
    for s,m in zip(S,M):
        if X and X[-1][2]==m:X[-1][1]=s['t1']
        else:X.append([T(s),s['t1'],m])
    while len(X)>1: # swallow flashes shorter than two seconds
        i=min(range(len(X)),key=lambda i:X[i][1]-X[i][0])
        if X[i][1]-X[i][0]>=2:break
        j=i-1 if i and (i==len(X)-1 or X[i-1][2] not in('build','rise') or X[i+1][2]=='warm') else i+1
        X[j][0]=min(X[i][0],X[j][0]);X[j][1]=max(X[i][1],X[j][1]);X.pop(i);k=1
        while k<len(X):
            if X[k][2]==X[k-1][2]:X[k-1][1]=X[k][1];X.pop(k)
            else:k+=1
    X[0][0]=0;X[-1][1]=D
    for a,b in zip(X,X[1:]):a[1]=b[0]
    return X

# ---------------------------------------------------------------- the score
I,II,III7,IV,V,VI,SUS,IVM=[0,4,7],[2,5,9],[4,8,11,14],[5,9,12],[7,11,14],[9,12,16],[7,12,14],[5,9,12,16]
PROG=dict(play=[I,VI,II,V],storm=[VI,IV,II,III7],sad=[VI,IV,II,III7],sneak=[VI,III7],tender=[IVM,I,II,VI],build=[VI,IV,I,V],rise=[IV,V,VI,SUS],warm=[I,V,VI,IV],end=[IV,I],dread=[VI,II,III7])
TRIM=dict(play=(-2.5,-2.5),storm=(-1,-1),sad=(-2,-2),sneak=(-2,-2),tender=(-3,-2.5),build=(-6,-.5),rise=(-3,0),warm=(.5,.5),end=(-1,-1),dread=(-2,0)) # dB at start and end of a section
BPM=dict(play=104,storm=112,sad=72,sneak=96,tender=74,build=116,rise=96,warm=100,end=80,dread=72)
TUNE=[[(0,7),(1,12),(2,16),(3.5,14)],[(0,14),(1.5,12),(2,14)],[(0,12),(1,9),(2,12),(3,16)],[(0,14),(1.5,12),(2,9)]] # over I V vi IV
def near(pc,lo):return int(lo+(pc-lo)%12)
def score(J,D,n,X):
    dry=np.zeros((n,2));low=np.zeros((n,2));key=58+J.get('seed',1)*5%6;hum=lambda s=.008:R.uniform(0,s);P=lambda t,x,g=1,p=.5:put(dry,t,x,g,p)
    K=[(l['t0'],l['k']/100) for l in J['lines']];ten=lambda t:float(np.interp(t,*zip(*K)));idx=0
    for a,b,m in X:
        nb=max(2,2*round((b-a)*BPM[m]/120));B=(b-a)/nb;bars=[(q,min(4,nb-q)) for q in range(0,nb,4)];nbar=len(bars)
        if nbar>1 and bars[-1][1]==2 and m in('end','warm'):bars[-2:]=[(bars[-2][0],6)];nbar-=1
        for c,(q,ln) in enumerate(bars):
            t0=a+q*B;u=c/max(1,nbar-1);ch=PROG[m][c%len(PROG[m])];last=c==nbar-1
            if m in('build','rise') and last and nbar>1:ch=V
            if m=='end' and last:ch=I
            if m=='dread' and last:ch=III7
            bass=near(key+ch[0],36);pad=[near(key+x,52) for x in ch];hi=[near(key+x,64) for x in ch];Ld=ln*B;at=lambda x:t0+x*B;tail=2.5 if m=='end' and last else 0
            if m=='play':
                P(t0,pizz(bass+(12 if bass<40 else 0),.85),.9,.45);P(at(2),pizz(near(key+ch[2],40),.65),.75,.5) if ln>2 else 0
                for h in range(int(ln*2)): # off-beat plucks answered by marimba
                    if h%2:[P(at(h/2)+hum(),pizz(x,.45),.34,.3+.1*i) for i,x in enumerate(pad)]
                    if h in(0,3,4,6) and not (h==6 and c%2):P(at(h/2)+hum(),marimba(hi[(h+c)%len(hi)],.55),.5,.68)
                    P(at(h/2)+hum(),shaker(.5 if h%2 else .28),.6,.62)
                if c%2==0:[P(at(o)+hum(),pizz(key+12+x+(0 if ch is I else 0),.7),.62,.4) for o,x in TUNE[0] if o<ln]
                else:[P(at(o)+hum(),marimba(key+12+x,.7),.6,.6) for o,x in((.5,14),(1,11),(1.5,14),(2.5,7)) if o<ln]
                [P(t0+i*.02,piano(x,.4),.34,.45) for i,x in enumerate(pad)];P(at(1),tick(.4),.6,.7);P(at(3),tick(.55),.6,.7) if ln>3 else 0
                [P(t0,strings(x,Ld,.28,.2),.7) for x in pad[:2]]
            elif m=='sneak':
                for h in range(int(ln*2)):P(at(h/2)+hum(),pizz(near(key+ch[(0,2,1,2)[h%4]],45 if h%2 else 40),.6 if h%2 else .8),.8,.35+.3*(h%2))
                [P(t0,strings(x,Ld,.5,.3,.3,.4,8),.9) for x in pad[:2]+[bass+12]];P(t0,drum(62.,.5),.6);P(at(2),drum(62.,.4),.5) if ln>2 else 0
                P(at(1.5),marimba(hi[1],.5),.4,.65)
            elif m=='storm':
                put(low,t0,strings(bass,Ld,1.1,.5,.2,.4));put(low,t0,strings(bass+12,Ld,.9,.5,.2,.4,9))
                [P(t0,strings(x,Ld,.75,.5,.2,.4,10),1) for x in pad]
                for h in range(int(ln*2)):P(at(h/2)+hum(),spicc(bass+12+(1 if h%4==3 else 0),.8),.8,.4)
                P(t0,drum(52.,1.),1.);P(at(1.5),drum(58.,.6),.8);P(at(2.5),drum(52.,.7),.8) if ln>2 else 0
            elif m=='sad':
                put(low,t0,strings(bass,Ld,1.1,.25,.5,.6));put(low,t0,strings(near(key+ch[2],43),Ld,.8,.25,.5,.6));[P(t0,strings(x,Ld,.55,.25),1) for x in pad[:2]]
                [P(at(o)+hum(.02),piano(x,.5,3.4),.55,.55) for o,x in((0,hi[0]),(1.5,hi[1]),(2,hi[-1])) if o<ln]
            elif m=='tender':
                P(t0,piano(bass+12,.55,3.6),.6,.42)
                for h in range(int(ln*2)):P(at(h/2)+hum(.015),piano(pad[(0,2,1,2)[h%4]%len(pad)]+(12 if h%8==6 else 0),.4+.08*(h%4==0),3.),.42,.35+.06*(h%4))
                [P(at(o)+hum(.02),piano(near(key+x,69),.62,3.4),.62,.6) for o,x in((.0,ch[2]),(1.5,ch[1]),(2,ch[2]+2 if ch in(I,IVM) else ch[0])) if o<ln]
                [P(t0,strings(x,Ld,.42+.25*u,.2+.1*u,.7,.8),1) for x in pad[:3]];put(low,t0,strings(bass+12,Ld,.45,.2,.7,.8))
            elif m=='build':
                g=.55+.45*u;put(low,t0,strings(bass,Ld,.7*g+.2,.4,.2,.4))
                rise=[near(key+x,52+round(12*u)) for x in ch];[P(t0,strings(x,Ld,.5+.5*u,.3+.4*u,.3,.4,curve=lambda z:.75+.45*z),1) for x in rise]
                P(t0,strings(near(key+(0,2,4,7,9,11)[min(5,round(u*5))],69),Ld,.3+.6*u,.4+.3*u,.4,.4),.9) # a line climbing over the top
                for h in range(int(ln*2)):
                    P(at(h/2)+hum(.005),spicc(rise[(0,2,1,2)[h%4]]+(12 if u>.5 and h%2 else 0),.5+.4*u),.85,.62);P(at(h/2)+hum(.005),pizz(near(key+ch[(0,1,2,1)[h%4]],57),.55),.5,.35)
                    P(at(h/2),shaker(.35+.4*u+.15*(h%2)),.8,.65)
                    if u>.35:P(at(h/2+.25),shaker(.25+.3*u),.7,.4)
                for o,v in((0,1),(1.5,.55),(2,.8),(3,.45))+(((.5,.4),(2.5,.5),(3.5,.7)) if u>.6 else ()):
                    if o<ln:P(at(o),drum(64. if o in(0,2) else 84.,v),.55+.45*u,.48)
                [P(at(o),tick(.6),.8,.7) for o in(1,3) if o<ln]
                [P(at(o),marimba(x,.6),.45,.7) for o,x in zip((0,.75,1.5,2,2.75),(hi*2)[:5]) if o<ln]
            elif m=='rise':
                put(low,t0,strings(near(key+7,36) if last else bass,Ld,.6+.3*u,.35,.3,.4));[P(t0,strings(near(key+x,55+round(9*u)),Ld,.5+.4*u,.3+.4*u,.35,.4,curve=lambda z:.7+.5*z),1) for x in ch]
                for h in range(int(ln*2)):P(at(h/2)+hum(),piano(near(key+ch[h%3],60)+12*(h%4==3),.45+.25*u,2.4),.5,.4+.05*(h%4))
                for o in((0,2) if u<.6 else (0,1,2,2.5,3,3.5)):
                    if o<ln:P(at(o),drum(60.,.4+.4*u),.7)
            elif m in('warm','end'):
                w=1. if m=='warm' else .5;put(low,t0,strings(bass,Ld+tail,.8*w,.35,.25,.6));[P(t0,strings(x,Ld+tail,.75*w,.55*w,.25 if c==0 and w==1 else .4,.6),1) for x in pad]
                tune=TUNE[{0:0,7:1,9:2,5:3}[ch[0]]]
                if m=='warm':
                    [P(t0,strings(x,Ld,.5,.6,.3,.5),1) for x in hi[:2]]
                    for i,(o,x) in enumerate(tune):
                        if o>=ln:continue
                        nx=tune[i+1][0] if i+1<len(tune) else ln;P(at(o),strings(key+12+x,(min(nx,ln)-o)*B,.95,.7,.09,.22),1);P(at(o)+hum(),glock(key+24+x,.5),.45,.66);P(at(o)+hum(),piano(key+12+x,.75),.6,.55)
                    P(t0,piano(bass,.8,3.6),.6,.4)
                    for h in range(int(ln*2)):P(at(h/2)+hum(),piano(pad[h%3]+12*(h%4==3),.55,2.2),.42,.35);P(at(h/2),shaker(.35+.2*(h%2)),.6,.62)
                    [P(at(o),drum(62.,v),.7) for o,v in((0,.8),(2,.5),(2.5,.35)) if o<ln];P(t0,drum(48.,1.,1.1),.9) if c==0 else 0
                else:
                    P(t0,piano(bass+12,.5,3.6),.55,.4);[P(at(h/2)+h*h*.004,piano((pad+[pad[0]+12])[h%4],.42,3.4),.45,.4) for h in range(4 if last else int(ln*2)) if h/2<ln]
                    [P(at(o)+hum(.02),piano(near(key+x,70),.55,3.6),.6,.58) for o,x in((0,ch[1]),(1.5,ch[2]),(2.5,ch[0])) if o<ln]
                    if last:
                        e=min(D-1.6,J['lines'][-1]['t1']+.1);[P(e+i*.09,piano(key+x,.6,3.6),.6,.5) for i,x in enumerate((-12,0,7,12,16))];P(e+.45,glock(key+28,.5),.4,.6);[P(e-.2,strings(key+x,D-e+.2,.5,.3,.5,.5),1) for x in(-12,4,7,12)]
            elif m=='dread':
                put(low,t0,strings(bass,Ld,.9+.3*u,.35,.4,.5));put(low,t0,strings(bass+12,Ld,.7+.3*u,.35,.4,.5,7));[P(t0,strings(x,Ld,.45+.2*u,.3,.5,.5,8),1) for x in pad[:2]]
                P(t0,piano(near(key+ch[1],69),.5,3.4),.55,.6);[P(at(o),drum(46.,.75*g),.9) for o,g in((0,1),(.35,.65),(2,1),(2.35,.65)) if o<ln]
        if m in('build','rise') and b<D: P(b-min(2.4,b-a),cymbal(min(2.4,b-a),.7 if m=='rise' else .5),.8)
    if J.get('part')==1: # the question is left hanging: a dissonant swell that is cut off, never resolved
        d=1.55;grow=lambda z:.03+.85*np.minimum(1,z/.72)**2.2;dip=np.interp(np.arange(n)/SR,[D-1.75,D-1.15],[1,.22])[:,None];dry*=dip;low*=dip
        for x in(4,8,11,14,17):P(D-d,strings(near(key+x,55),d,1.25,.6,.05,.05,11,grow),1.1);P(D-d,strings(near(key+x,67),d,.8,.7,.05,.05,12,grow),1)
        put(low,D-d,strings(near(key+4,36),d,1.6,.5,.05,.05,0,grow));P(D-d,cymbal(d,.6),1.)
        [P(D-d*(1-z),drum(50.,.25+.8*z,.35),.8) for z in np.linspace(0,.94,12)]
    h=np.stack([noise(2.6*SR),noise(2.6*SR)],1);t=np.arange(len(h))/SR;h=flt(flt(h*(np.exp(-t*2.6)*sm(t/.02))[:,None],4200,'low',1),180,'high');h/=np.sqrt((h**2).sum(0))
    pre=np.zeros((int(.018*SR),2));h=np.concatenate([pre,h]);send=dry+.35*low;wet=np.stack([fftconvolve(send[:,c],h[:,c])[:n] for c in(0,1)],1)
    mu=(dry+low)*.8+wet*.42;return flt(mu,32,'high')

# ---------------------------------------------------------------- sound effects
def knock(f=220.,v=1.,hard=.6,d=.4):
    """struck wood: short click, stiff-plate modes, hollow body"""
    t=tt(d);x=sum(a*np.sin(TAU*f*r*R.uniform(.985,1.015)*t+R.uniform(0,1))*np.exp(-t*k) for a,r,k in((1,1,24),(.75,1.93,34),(.55,3.17,52),(.4*hard,4.9,85),(.22*hard,7.3,130)))
    c=flt(noise(len(t)),1500+2800*hard,'low')*np.exp(-t*420)*1.1;return edges((x+c+.35*flt(c,[f*.9,f*2.2],'band',1)*3)*v,.0006,.05)
def hammer(v=.8):
    f=R.uniform(205,250);x=np.zeros(int(.6*SR));a=knock(f,1,.75);x[:len(a)]+=a;i=int(R.uniform(.085,.11)*SR);b=knock(f*1.04,.2,.5);x[i:i+len(b)]+=b
    e=int(.031*SR);y=x.copy();y[e:]+=.22*flt(x,2200,'low',1)[:-e];return y
VOW=dict(a=((760,90,1),(1250,110,.6),(2600,170,.25),(3500,250,.12)),e=((560,80,1),(1800,120,.5),(2550,170,.3),(3600,250,.12)),o=((480,80,1),(900,100,.6),(2500,170,.12),(3300,250,.06)),u=((350,70,1),(780,90,.4),(2300,170,.08),(3200,250,.04)),i=((310,60,1),(2250,120,.45),(2950,170,.3),(3600,250,.15)))
def formant(x,v,size):
    y=np.zeros(len(x))
    for f,bw,g in VOW[v]:
        f*=size;r=np.exp(-np.pi*bw*1.25/SR);y+=g*lfilter([(1-r)*1.6,0,-(1-r)*1.6*r],[1,-2*r*np.cos(TAU*f/SR),r*r],x)
    return y
def glottis(f0):
    f0=f0*(1+.012*flt(noise(len(f0)),14,'low',1)*np.sqrt(SR/14)/2);p=np.cumsum(f0)/SR%1;q=np.minimum(p/.64,1);return np.diff(q*q*(1-q)*6.75,prepend=0)*SR/f0/8
PEOPLE=((95,130,1.),(110,160,1.02),(190,250,1.16),(210,290,1.18),(270,340,1.3)) # men, women, children
def crowd_wrap(b):
    b=flt(flt(b,190,'high'),5200,'low',1);o=b.copy()
    for d,g in((.023,.3),(.041,.24),(.067,.17),(.098,.1)):k=int(d*SR);o[k:]+=g*flt(b[:-k,::-1],3000,'low',1)
    return o
def laugh(d,crew=13):
    """many people, each a chain of voiced 'ha' bursts that falls in pitch, with breaths between chains"""
    n=int((d+.4)*SR);b=np.zeros((n,2));vow='aaaeaoeaia'
    for w in range(crew):
        lo,hi,size=PEOPLE[R.integers(5)];size*=R.uniform(.95,1.06);t=R.uniform(0,.1) if w<6 else R.uniform(0,min(.6,d*.4));f0=np.full(n,150.);vo=np.zeros(n);br=np.zeros(n);end=d+R.uniform(-.1,.22);base=R.uniform(lo,hi)
        while t<end-.08:
            rate=R.uniform(4.3,6.2);cnt=R.integers(4,9);top=R.uniform(1.35,1.85)
            for k in range(cnt):
                T=1/rate*(1+.05*k);i=int(t*SR);j=min(n,int((t+T)*SR))
                if t>end or j-i<400:break
                u=np.arange(j-i)/(T*SR);f0[i:j]=base*(top-(top-1)*k/cnt)*(1.08-.26*u);A=(1-.075*k)*R.uniform(.75,1.1)
                vo[i:j]=A*sm((u-.2)/.12)*sm((.78-u)/.3);br[i:j]=A*np.exp(-((u-.17)/.1)**2);t+=T
            t+=R.uniform(.12,.3)
        ex=glottis(f0)*vo+.16*flt(noise(n),[500,5000],'band',1)*br;x=formant(ex,vow[R.integers(10)],size);x/=loud(x,.1)+1e-9;put(b,0,x,R.uniform(.25,.6) if w>2 else 1,R.uniform(.08,.92) if w>2 else (.5,.25,.75)[w]) # three clear laughers in front
    b=crowd_wrap(b);return edges(b,.006,.25)
def cheer(d,crew=17):
    """overlapping 'yeah', 'woo', 'hey' calls with warbling pitch, plus loose clapping"""
    n=int((d+.55)*SR);b=np.zeros((n,2));full=np.arange(n)/SR
    for w in range(crew):
        lo,hi,size=PEOPLE[R.integers(5)];size*=R.uniform(.95,1.06);t=R.uniform(0,.12) if w<8 else R.uniform(0,d*.55);x=np.zeros(n)
        while t<d-.1:
            L=min(R.uniform(.45,1.15),d+.4-t);i=int(t*SR);j=min(n,i+int(L*SR));m=j-i;u=np.arange(m)/m;kind=R.integers(3);v1,v2=(('e','a'),('u','u'),('e','i'))[kind]
            f=R.uniform(lo,hi)*R.uniform(1.5,2.)*(1+(.3 if kind==1 else .16)*np.sin(np.pi*u**.7)-.22*u*u)*(1+.022*np.sin(TAU*R.uniform(4.5,7.5)*u*L+R.uniform(0,6)))
            g=glottis(f)*sm(u/.1)*sm((1-u)/.35)+.02*noise(m)*np.sin(np.pi*u);mix=sm((u-.1)/.35);y=formant(g,v1,size)*(1-mix)+formant(g,v2,size)*mix;x[i:j]+=y/(loud(y,.1)+1e-9)*R.uniform(.6,1);t+=L+R.uniform(.05,.3)
        put(b,0,x,R.uniform(.45,1),R.uniform(.06,.94))
    for w in range(9):
        t=R.uniform(0,.2);T=R.uniform(.17,.25);f=R.uniform(900,1700);p=R.uniform(.1,.9)
        while t<d+.15:z=tt(.045);put(b,t,flt(noise(len(z)),[f*.7,f*1.6],'band',1)*np.exp(-z*130)*np.minimum(1,z*1500),R.uniform(.5,1.1),p);t+=T*R.uniform(.88,1.12)
    return edges(crowd_wrap(b),.03,.45)
def rain(d):
    n=int((d+.6)*SR);t=np.arange(n)/SR;o=[]
    for c in(0,1):
        drops=np.zeros(n);k=int(340*(d+.6));drops[R.integers(0,n,k)]=R.exponential(1,k)**1.6*R.choice([-1,1],k);dr=np.zeros(n)
        for f in R.uniform(900,4200,7):r=np.exp(-1700/SR);dr+=lfilter([1-r],[1,-2*r*np.cos(TAU*f/SR),r*r],np.roll(drops,R.integers(n)))
        hiss=flt(noise(n),[900,6500],'band',1);hiss/=hiss.std();body=flt(noise(n),[250,900],'band',1);body/=body.std()
        gust=1+.28*np.sin(TAU*t/2.7+c)+.15*np.sin(TAU*t/1.1+2*c);o.append((hiss*.55+body*.4)*gust+dr/dr.std()*.55)
    w=flt(noise(n),[180,520],'band');w=w/w.std()*(.5+.5*np.sin(TAU*t/3.1+1))*.45;return edges(flt(np.stack(o,1),6000,'low',1)+w[:,None],.18,.5)
def thunder(v=1.):
    d=3.4;t=tt(d);n=len(t);e=np.zeros(n)
    for k in range(11):a=0 if k==0 else R.uniform(.05,1.7);z=np.maximum(0,t-a);e+=(t>=a)*np.minimum(1,z*14)*np.exp(-z*R.uniform(2.2,5))*(1 if k==0 else R.uniform(.25,.8)*np.exp(-a*.6))
    lo=np.stack([flt(noise(n),[34,130],'band') for _ in'ab'],1);md=np.stack([flt(noise(n),[110,520],'band',1) for _ in'ab'],1);o=(lo/lo.std()+.42*md/md.std()*np.exp(-t*.9)[:,None])*e[:,None]
    crack=np.zeros(n)
    for a in np.sort(R.uniform(0,.22,7)):crack+=(t>=a)*np.exp(-np.maximum(0,t-a)*R.uniform(18,45))*R.uniform(.4,1)*np.minimum(1,np.maximum(0,t-a)*600)
    c=flt(noise(n),[260,2000],'band',1);o+=(c/c.std()*crack*.75)[:,None];return edges(flt(np.tanh(o*.45),2400,'low'),.004,.9)
def crash(v=1.):
    o=np.zeros((int(2.3*SR),2));k=int(26+30*v)
    for a in np.sort(np.minimum(R.exponential(.3,k),1.5)):
        g=np.exp(-a*1.3)*R.uniform(.25,1);p=R.uniform(.1,.9);put(o,a,knock(R.uniform(140,620),g,R.uniform(.3,.9),.3),1,p)
        if R.uniform()<.55:z=tt(.09);put(o,a,flt(noise(len(z)),[500,3400],'band',1)*np.exp(-z*70)*np.minimum(1,z*900)*(.4+.6*(np.sin(TAU*R.uniform(70,140)*z)>0)),g*1.5,p) # splintering
    for a in(0,.16,.37,.62,.95):put(o,a+R.uniform(0,.06),drum(round(R.uniform(58,92)),1.),1.5*np.exp(-a*1.1),R.uniform(.35,.65))
    r=noise(len(o));t=np.arange(len(o))/SR;put(o,0,flt(r,[180,1500],'band',1)*np.exp(-t*3.2)*sm(t/.05),.5);return edges(np.tanh(o*.5),.001,.5)
def bell(v=1.):
    t=tt(4.2);f=392.;x=sum(a*w*np.sin(TAU*f*r*(1+q)*t+p)*np.exp(-t*k) for a,r,k,p in((.55,.5,.6,0),(1,1,.95,1),(.7,1.19,1.3,2),(.35,1.5,1.9,0),(.8,2.,1.6,1),(.35,2.52,2.8,3),(.3,3.01,3.4,0),(.2,4.17,5,1),(.1,5.43,8,2)) for q,w in((0,1),(.0013,.3)))
    x+=flt(noise(len(t)),[700,3200],'band',1)*np.exp(-t*90)*2;return edges(x*np.minimum(1,t*900),.001,.9)
def step(v=.5):
    t=tt(.26);x=np.sin(TAU*(R.uniform(72,92)*t+.7*(1-np.exp(-t*60))))*np.exp(-t*42)+.35*np.sin(TAU*R.uniform(165,210)*t)*np.exp(-t*60)
    for a,g,f in((.0,.8,900),(.075,.55,1700)):z=np.maximum(0,t-a);s=flt(noise(len(t)),[f*.5,f*2],'band',1)*(t>=a)*np.minimum(1,z*400)*np.exp(-z*48);x+=s*g*(.6+.4*np.abs(flt(noise(len(t)),90,'low',1)*12).clip(0,2))
    return edges(x,.002,.05)
def hit(v=1.):
    t=tt(1.5);return edges((np.sin(TAU*(46*t+1.9*(1-np.exp(-t*13))))+.35*np.sin(TAU*(92*t+2.4*(1-np.exp(-t*16))))*np.exp(-t*2)+.14*np.sin(TAU*184*t)*np.exp(-t*7))*np.exp(-t*3.1)*np.minimum(1,t*160),.004,.4)
def pop(up=0):
    t=tt(.14);f=430*2**((0,2,4,7,9,12)[min(5,up)]/12);x=np.sin(TAU*(f*t+f*.9*(t+np.exp(-t*55)/55-1/55)*.6))*np.exp(-t*34)*np.minimum(1,t*350);return edges(x+.3*knock(f*.8,.5,.2,.14)[:len(x)],.002,.04)
def sea(d):
    n=int((d+.9)*SR);t=np.arange(n)/SR;o=[]
    for c in(0,1):
        s=.55+.45*np.sin(TAU*t/2.9-1.2+c*.5);x=flt(noise(n),[160,900],'band',1);y=flt(noise(n),[900,5200],'band',1);o.append(x/x.std()*(.5+.5*s)+y/y.std()*.5*s**2)
    return edges(np.stack(o,1),.35,.8)
def crickets(d):
    n=int((d+.4)*SR);t=np.arange(n)/SR;b=np.zeros((n,2))
    for f,r,g,p in((4250,2.3,1,.2),(4620,1.9,.6,.8),(3950,2.7,.45,.55)):
        u=(t*r+R.uniform())%1;ch=sm(u/.05)*sm((.42-u)/.08)*np.maximum(0,np.sin(TAU*u*3.5/.42*.999))**1.3;put(b,0,np.sin(TAU*f*t+.6*np.sin(TAU*31*t))*ch,g,p)
    return edges(b,.2,.35)
def whoosh(d=.5):
    t=tt(d);u=t/d;lo=flt(noise(len(t)),[220,700],'band');hi=flt(noise(len(t)),[600,2000],'band');e=np.sin(np.pi*u**1.5)**2;x=(lo*(1-u)+hi*u*.8)*e;p=u;return edges(np.stack([x*np.cos(p*1.2+.18),x*np.sin(p*1.2+.18)],1),.02,.05)
#         loudness against the narrator before ducking (dB), reverb send
LEVEL=dict(hammer=(-2,.25),laugh=(-2.5,.25),cheer=(-2.5,.25),rain=(-11,.05),thunder=(1,.3),crash=(3,.3),bell=(-4,.5),step=(-9,.12),hit=(0,.1),pop=(-8,.2),sea=(-11,.1),crickets=(-20,.1),whoosh=(-13,.15))
MAKE=dict(hammer=hammer,laugh=laugh,cheer=cheer,rain=rain,thunder=thunder,crash=crash,bell=bell,step=step,hit=hit,pop=pop,sea=sea,crickets=crickets,whoosh=whoosh)
LONG=('laugh','cheer','rain','sea','crickets')
def effects(J,D,n,vr):
    fx=np.zeros((n,2));send=np.zeros((n,2));E=[]
    for t,k,v in sorted(J['sfx'],key=lambda e:(e[1],e[0])): # one continuous sound across neighbouring shots
        if k not in MAKE:print('tscore: no sound for',k);continue
        if k in LONG and E and E[-1][1]==k and t-E[-1][0]-E[-1][2]<.3:E[-1][2]=max(E[-1][2],t+v-E[-1][0])
        elif not (k not in LONG and E and E[-1][1]==k and t-E[-1][0]<.09):E.append([t,k,v])
    big=[t for t,k,_ in E if k in('thunder','crash','hit','bell')]
    if kit.ready(): # the yellow word bubbles pop, and the last line lands
        q=-9
        for s in J['shots']:
            if '#' in s['do'] and s['t0']-q>2.2 and s['t0']>.4 and all(abs(s['t0']-t)>.5 for t in big): E.append([s['t0']+.06,'pop',.3]);q=s['t0']
    for i,s in enumerate(J['shots'][1:],1):
        if i%3==0 and all(abs(s['t0']-t)>.35 for t in big):E.append([s['t0']-.3,'whoosh',.5])
    run=0;prev={}
    for t,k,v in sorted(E):
        near_=t-prev.get(k,-9);run=run+1 if k=='pop' and near_<.4 else (run if k!='pop' else 0);prev[k]=t
        K=kmake(k,min(v,D-t),run,t) if kit.ready() else None;x,sy=K if K else (MAKE[k](*((min(v,D-t),) if k in LONG else (run,) if k=='pop' else (v,))),0);t0=t;t=max(0,t-sy+(.3 if K and k=='whoosh' else 0));g=vr*db(LEVEL[k][0])/loud(x,.2 if k in LONG or k in('thunder','crash') else .05)
        if k in('hammer','step','pop','crash','thunder','hit'):g*=np.clip({'hammer':v/.8,'step':v/.5,'pop':v/.5}.get(k,v),.25,1.3)**.6
        if k in('step','hammer'):g*=R.uniform(.8,1.05)
        if k in('thunder',) and near_<2.5:g*=.7
        p=R.uniform(.38,.62);put(fx,t,x,g,p);put(send,t,x,g*LEVEL[k][1],1-p)
    if kit.ready():
        for t,k,g in spoken(J,[t for t,*_ in E]):
            q=kit.fx(k,int(t*7),SR)
            if q: x=edges(q[0][:int(1.7*SR)],.003,.25);y=x*vr*db(g)/loud(x,.05);put(fx,max(0,t-q[1]),y);put(send,max(0,t-q[1]),y,.15)
    h=np.stack([noise(1.1*SR),noise(1.1*SR)],1);t=np.arange(len(h))/SR;h=flt(flt(h*np.exp(-t*6)[:,None],3500,'low',1),200,'high');h/=np.sqrt((h**2).sum(0))
    return fx+np.stack([fftconvolve(send[:,c],h[:,c])[:n] for c in(0,1)],1)

# ---------------------------------------------------------------- the sound kit: real music and recorded effects
GROUP=dict(play='play',storm='tense',sad='heart',sneak='tense',tender='heart',build='tense',rise='heart',warm='heart',end='heart',dread='tense')
def kscore(J,D,n,X):
    """one piece of music for each big stretch of the story, never shorter than nine seconds, changed on a cut"""
    Y=[];adult={'love':dict(play='noir',sneak='noir',tender='noir',sad='heart',warm='heart',end='heart',rise='heart',build='noir'),'revenge':dict.fromkeys(GROUP,'noir'),'mystery':dict.fromkeys(GROUP,'tense'),'sad':dict(play='noir',sneak='noir',tender='heart'),'funny':dict(play='noir',sneak='play',tender='play',warm='play',end='play',rise='play',build='play'),'drama':dict(play='noir',sneak='noir',tender='noir',storm='tense',warm='heart',end='heart')}.get(J.get('mood'));dark=not adult and len(re.findall(r'myster|strange|secret|haunt|ghost|curse|missing|stranger|vanish|disappear|midnight|creep|weird|lagging|watching|unknown|nobody|dark\b|warning|lags?\b|reflection|mirror',' '.join([J.get('title',''),J.get('about',''),J.get('say','')]+[l['t'] for l in J['lines']]).lower()))>=2
    for a,b,m in X:
        g=(adult or {}).get(m,GROUP[m])
        if dark and g in('heart','play') and a<D*.72 and m!='warm': g='tense'
        if Y and Y[-1][2]==g: Y[-1][1]=b
        else: Y.append([a,b,g])
    while len(Y)>1:
        i=min(range(len(Y)),key=lambda i:Y[i][1]-Y[i][0])
        if Y[i][1]-Y[i][0]>=9 and len(Y)<=3: break
        j=i-1 if i and (i==len(Y)-1 or Y[i-1][1]-Y[i-1][0]>=Y[i+1][1]-Y[i+1][0]) else i+1;Y[j][0]=min(Y[i][0],Y[j][0]);Y[j][1]=max(Y[i][1],Y[j][1]);Y.pop(i);k=1
        while k<len(Y):
            if Y[k][2]==Y[k-1][2]: Y[k-1][1]=Y[k][1];Y.pop(k)
            else: k+=1
    mu=np.zeros((n,2));ids=[];base=J['id'].rstrip('ab')
    for a,b,g in Y:   # both parts of a story share their music
        x,m=kit.bed([g],f'{base}{g}',min(b+.5,D)-max(0,a-.25),recent=[] if g in('play','tense','noir') else ids,sr=SR,peak=None,tail=1.0 if b<D-.1 else 1.6)
        if x is None: return None
        q=int(.25*SR)
        if a>.3: x[:q]*=sm(np.arange(q)/q)[:,None]
        e=slow(x);x=x*.16/max(1e-6,np.percentile(e,80));i=int(max(0,a-.25)*SR);x=x[:n-i];mu[i:i+len(x)]+=x;ids.append(m['id'])
    print('music',ids,[(round(a),g) for a,_,g in Y],flush=True);return mu
KFX=dict(hammer=('tap',-5),laugh=('laugh',0),cheer=('cheer',0),rain=('rain',-2),thunder=('thunder',0),crash=('big',-1),bell=('bell',-1),hit=('hit',-1),pop=('pop',0),whoosh=('whoosh',-1))
SAID=[(r'elevator|lift','bell',-9),(r'whiskey|drinks?|poured|cocktail|margaritas?','glass',-7),(r'train','whoosh',-7),(r'knock\w*|doors?','door',-4),(r'phones?|rang|ringing|buzz\w*|texted|calls?|called','phone',-7),(r'glass\w*|windows?|mirrors?','glass',-3),(r'clocks?|seconds?|ticking|midnight|alarm','clock',-7),(r'keys?|lock\w*|unlock\w*','lock',-5),(r'letters?|papers?|notes?|envelopes?|pages?|recipe','page',-4),(r'books?|diary|album','book',-5),
    (r'money|dollars?|coins?|cash|paid|bucks|wallet','coin',-5),(r'photos?|pictures?|camera','shutter',-6),(r'lights?|switch\w*|lamp|click\w*','switch',-6),(r'wrote|writes?|signed|writing|drew|draws?','write',-6),(r'box\w*|packages?|gifts?|drawers?','box',-6),(r'suitcases?|zipp?\w*|backpack|bag|jacket|coat','zip',-7),
    (r'sink|water|splash\w*|pool|drip\w*|tears?','splash',-8),(r'stairs|footsteps|walked|walks|steps?|ran|running','steps',-9),(r'laugh\w*|giggl\w*','laugh_one',-6),(r'clapp\w*|applau\w*|cheer\w*','applause',-8),(r'bells?|doorbell','bell',-6),(r'typ(?:ed|es|ing)|computer|keyboard|e-?mail','typing',-8),
    (r'heart\w*','heart',-6),(r'vanish\w*|disappear\w*|gone','vanish',-5),(r'appear\w*|magic\w*|suddenly','poof',-6),(r'broke|broken|smash\w*|crash\w*|shatter\w*|fell','crack',-6),(r'dress|blanket|curtains?|sheets?|sweater|scarf','cloth',-3),(r'table|desk|chair|bench|wood\w*','wood',-5),(r'secret|truth|real','sub',-6)]
def spoken(J,taken):
    """things the narrator names are heard at that very word; never crowded, never the same twice in a row"""
    o=[];last=-9;prev=None
    for w,a,b in J.get('words',[]):
        z=re.sub(r"[^a-z'-]",'',w.lower())
        if a-last<1.5 or a<.5 or a>J['dur']-1.2 or any(abs(a-t)<.45 for t in taken): continue
        for p,k,g in SAID:
            if k!=prev and re.fullmatch(p,z): o.append((a,k,g));last=a;prev=k;break
    return o
def kmake(k,v,run,t):
    """(sound, seconds before its moment) from the kit, or None"""
    if k not in KFX: return None
    q=kit.fx(KFX[k][0],int(t*7)+run,SR)
    if not q: return None
    x,sy=q
    if k in LONG:
        m=int(v*SR);L=len(x);c=int(.4*SR)
        while len(x)<m and L>2*c: w=sm(np.arange(c)/c)[:,None];x=np.concatenate([x[:-c],x[-c:]*(1-w)+x[:c]*w,x[c:L]])
        x=edges(x[:max(m,int(.3*SR))],.05,min(.5,v/3))
    return x*db(KFX[k][1]),sy if k not in LONG else 0
# ---------------------------------------------------------------- mix
def rms(x):return float(np.sqrt(np.mean(np.square(x))+1e-18))
slow=lambda x:np.sqrt(np.maximum(uniform_filter1d((x**2).mean(1),int(1.5*SR),mode='nearest'),0))
def narrator(path,n):
    v,sr=sf.read(path);v=v.mean(1) if v.ndim>1 else v;g=np.gcd(sr,SR);v=resample_poly(v,SR//g,sr//g)[:n];v=np.pad(v,(0,n-len(v)));v=flt(v,85,'high')
    v+=.22*flt(v,[2200,5200],'band',1) # a little presence for phone speakers
    s=flt(v,4800,'high');es=np.sqrt(np.maximum(uniform_filter1d(s*s,int(.008*SR)),0)+1e-12);v+=s*(uniform_filter1d(np.minimum(1,.33*np.sqrt(np.mean(v[np.abs(v)>.01]**2))/es),int(.006*SR))-1) # de-ess
    e=np.sqrt(np.maximum(uniform_filter1d(v*v,int(.03*SR)),0)+1e-12);act=e>e.max()*.08;ref=np.sqrt(np.mean(v[act]**2));e=maximum_filter1d(e,int(.05*SR));g=np.minimum(1,(e/(ref*.8))**-.55) # about 2.2:1
    v=v*uniform_filter1d(uniform_filter1d(g,int(.04*SR)),int(.04*SR));return v*(.16/np.sqrt(np.mean(v[act]**2))),act
def kvoice(path,n): v,sr=sf.read(path);v=v.mean(1) if v.ndim>1 else v;g=np.gcd(sr,SR);v=resample_poly(v,SR//g,sr//g)[:n];return kit.polish(np.pad(v,(0,n-len(v))),SR)
def mix(jp):
    global R
    J=json.load(open(jp));D=J['dur'];n=round(D*SR);R=np.random.default_rng(J.get('seed',1)*7919+(J.get('part') or 0));CACHE.clear();L=J['lines'];X=sections(J,D)
    v,act=narrator(jp.replace('.json','.voice.wav'),n);v=kvoice(jp.replace('.json','.voice.wav'),n) if kit.ready() else v;vr=.16;sp=[(l['t0'],l['t1']) for l in L]
    mu=kscore(J,D,n,X) if kit.ready() else None;real=mu is not None;mu=mu if real else score(J,D,n,X);env=slow(mu);mu*=(np.maximum(env,1e-5)/np.percentile(env,90))[:,None]**(-.12 if real else -.35) # even out sections, keep the shape
    env=slow(mu);mu*=vr*db(-1.5)/np.percentile(env,92);fx=effects(J,D,n,vr)
    mu*=1 if real else db(np.interp(np.arange(n)/SR,[t for a,b,_ in X for t in(a,b-.05)],[g for *_,m in X for g in TRIM[m]]))[:,None]
    mu*=fader(sp,n,db(-9 if real else -11))[:,None];fx*=fader(sp,n,db(-6),up=.5)[:,None]
    # guarantee: wherever the bed still crowds a line, lean it back there, sharing the room between music and effects
    band=lambda x:flt(x,[250,4000],'band');P=lambda x,i,j:float(np.mean(x[i:j]**2))+1e-15;vb,mb,fb=band(v),band(mu),band(fx);t=np.arange(n)/SR;lm=np.zeros(n);lf=np.zeros(n)
    for a,b in sp:
        for c in np.arange(a,b,1.5): # 1.5 s windows, so a single hit may still punch through
            i,j=int(c*SR),int(min(b,c+1.5)*SR)
            if j-i<.5*SR:i=max(0,j-int(.8*SR))
            share=.3 if any(x<=c+.3<y and z in('warm','build','rise') for x,y,z in X) else .62 # the big moment belongs to the music
            for V,M,F,room in((vb,mb,fb,13.3),(v,mu,fx,13)):
                E=P(V,i,j)*10**(-room/10);m,f=P(M,i,j),P(F,i,j);gm=min(1,(E-min(f,share*E))/m);gf=min(1,max(E-gm*m,.1*E)/f);lm[i:j]=np.maximum(lm[i:j],-10*np.log10(gm));lf[i:j]=np.maximum(lf[i:j],-10*np.log10(gf))
    lm,lf=(uniform_filter1d(maximum_filter1d(x,int(.25*SR)),int(.25*SR)) for x in(lm,lf));mu*=db(-lm)[:,None];fx*=db(-lf)[:,None]
    if kit.ready(): # a breath of room around the voice, then the master: -14 LUFS, no pumping
        h=np.stack([noise(.45*SR),noise(.45*SR)],1)*np.exp(-np.arange(int(.45*SR))/SR*11)[:,None];h=flt(flt(h,5500,'low',1),300,'high',1);h/=np.sqrt((h**2).sum(0));out=np.stack([v+.045*fftconvolve(v,h[:,c])[:n] for c in(0,1)],1)+mu+fx;f=np.minimum(sm(t/.008),sm((D-t-1/SR)/.6));return kit.master(out*f[:,None],SR),dict(v=np.stack([v,v],1),mu=mu,fx=fx,X=X,J=J,lean=lm,leanfx=lf)
    out=np.stack([v,v],1)+mu+fx;pk=np.abs(out).max(1);G=.62;need=np.minimum(1,G/np.maximum(maximum_filter1d(pk,int(.012*SR)),1e-9));lim=uniform_filter1d(need,int(.008*SR)) # look-ahead limiter
    f=np.minimum(sm(t/.008),sm((D-t-1/SR)/.6));out*=(lim*f)[:,None];k=.8/np.abs(out).max();out*=k;q=(lim*f*k)[:,None]
    return out,dict(v=np.stack([v,v],1)*q,mu=mu*q,fx=fx*q,X=X,J=J,lean=lm,leanfx=lf)
if __name__=='__main__':
    out,S=mix(sys.argv[1]);assert np.isfinite(out).all();sf.write(sys.argv[1].replace('.json','.wav'),out,SR,subtype='PCM_16')
    if kit.ready(): open(sys.argv[1].replace('.json','.mastered.json'),'w').write('1')
    print('mix',S['J'].get('id',''),round(len(out)/SR,2),'s |',' '.join(f'{m}@{a:.1f}' for a,b,m in S['X']))
