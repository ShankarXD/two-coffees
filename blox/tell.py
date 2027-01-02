"""Block Town: story text -> narrator, exact word times, shots, sounds, final mix.  python3 tell.py ID   (stories.txt, bank/*.txt)
#id|TITLE / mood: motivation|comedy|serious / rule: LINE|LINE / cast: me=hero kid=boy:3 / music: 0=fun 6=heart / cover: shot|at|LINE|LINE / caption: text / N words / words / > shot"""
import sys,re,json,os,glob,subprocess
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);sys.path.insert(0,os.path.dirname(HERE))   # voices and sounds are shared with the other stories
import numpy as np
SR=24000;MOOD={'motivation':['phonk','stad'],'comedy':['fun','play'],'serious':['tense','heart']}
def files(): return ['stories.txt',*sorted(glob.glob('bank/*.txt'))]
def blocks():
    L=[b.strip() for f in files() if os.path.exists(f) for b in re.split(r'\n(?=#)','\n'+open(f).read()) if b.strip().startswith('#')];return list({b.split('|')[0]:b for b in L}.values())   # a remade story (bank/zz_remade.txt) takes the place of its first version
def parse(b):
    L=b.split('\n');i,t=L[0][1:].split('|',1);J=dict(id=i,js='blox',page='paysoff1',title=t.strip(),seed=int(re.sub(r'\D','',i) or 1),fps=60,cast={},beats=[],mood='comedy')
    for l in L[1:]:
        l=l.strip()
        if not l or l.startswith('//'): continue
        if l.startswith('cast:'):
            for c in l[5:].split(): k,v=c.split('=');r,_,s=v.partition(':');J['cast'][k]=dict(role=r,seed=int(s or 1))
        elif l.startswith('cover:'): a=l[6:].strip().split('|');J['cover']=dict(shot=int(a[0]),at=float(a[1]),text=a[2:])
        elif l.startswith('rule:'): J['rule']=l[5:].strip().split('|')
        elif l.startswith('music:'): J['music']=[[int(q.split('=')[0]),q.split('=')[1]] for q in l[6:].split()]
        elif re.match(r'(mood|caption|voice|theme):',l): k,v=l.split(':',1);J[k]=v.strip()
        elif l.startswith('N '): J['beats'].append(dict(parts=[p.strip() for p in l[2:].split(' / ')],shots=[]))
        elif l.startswith('>'): J['beats'][-1]['shots'].append(l[1:].strip())
        else: raise ValueError(f'{i}: {l}')
    for q in J['beats']:
        if len(q['parts'])!=len(q['shots']): raise ValueError(f"{i}: {len(q['parts'])} cuts but {len(q['shots'])} shots: {q['parts']}")
    return J
def load(i): return parse(next(b for b in blocks() if b.startswith(f'#{i}|')))
SAY='The narrator of a viral animated short, a witty teenager telling the strangest true thing about his own town. Dry, deadpan and very sure of himself, quick and clear, never an announcer, never reading. Every number and every twist lands. Quoted words are acted a little like the person who says them. Only tiny pauses. American English.'
HOW={'comedy':('deadpan, as if this was completely normal','quick, dry and deadpan','completely flat, then let it land'),'motivation':('low and sure, a hook','quick, tense, more and more determined','strong and warm, believing it'),'serious':('quiet and curious, a hook','close and honest, a little afraid','soft, almost breaking, let it hurt')}
RATE={'comedy':3.55,'motivation':3.5,'serious':3.3}   # words a second
def faster(a,sp):
    import soundfile as sf
    if abs(sp-1)<.02: return a
    sf.write('out/_a.wav',a,SR);subprocess.run(['ffmpeg','-y','-v','error','-i','out/_a.wav','-af',f'atempo={sp:.4f}','out/_b.wav'],check=True);return sf.read('out/_b.wav')[0]
def close(a,W,most=.17):
    """long breaths inside a line are shortened, so the cuts keep coming"""
    cut=[];V=[list(w) for w in W];off=0
    for k in range(1,len(W)):
        g=W[k][1]-W[k-1][2]
        if g>most+.06: cut.append((W[k-1][2]+most*.6,W[k][1]-most*.4));off+=cut[-1][1]-cut[-1][0]
        V[k][1]-=off;V[k][2]-=off
    if not cut: return a,W
    o=[];p=0;f=90
    for s,e in [*cut,(len(a)/SR,0)]:
        q=a[p:int(s*SR)].copy();n=min(f,len(q)//3)
        if n: q[:n]*=np.linspace(0,1,n);q[-n:]*=np.linspace(1,0,n)
        o.append(q);p=int(e*SR)
    return np.concatenate(o),[tuple(v) for v in V]
def speak(T,J):
    """-> [(sound of the line, [(word,start,end)])]: a human-sounding voice when there is one left today, else the voice that lives on this machine; word times are measured"""
    o=None;M=J['mood'];n=len(T)
    try: import speech
    except Exception as e: speech=None;print('no word listener',repr(e)[:100])
    if speech and speech.KEY:
        r=speech.speak([dict(sp='N',text=t,style=HOW[M][0] if i<2 else HOW[M][2] if i>=n-2 else HOW[M][1]) for i,t in enumerate(T)],{'N':J.get('voice','Puck')},SAY)
        if r:
            x,W=r;o=[];J['voiced']='gemini'
            for k,w in enumerate(W):
                a=max(0,w[0][1]-.04,(W[k-1][-1][2] if k else 0));b=min(len(x)/SR,w[-1][2]+.14,(W[k+1][0][1] if k+1<n else 1e9));q=x[int(a*SR):int(b*SR)].astype(float).copy();f=min(160,len(q)//4);q[:f]*=np.linspace(0,1,f);q[-f:]*=np.linspace(1,0,f);o.append((q,[(z,max(0,s-a),max(.03,e-a)) for z,s,e in w]))
    if not o:
        from kokoro_onnx import Kokoro
        K=Kokoro('../kokoro-v1.0.int8.onnx','../voices-v1.0.bin');A=[];J['voiced']='kokoro'
        for t in T: a,_=K.create(t,voice='am_puck',speed=.92,lang='en-us');e=np.convolve(np.abs(a),np.ones(480)/480,'same');i=np.where(e>.006)[0];A.append(a[max(0,i[0]-160):i[-1]+500])
        W=None
        if speech:
            try:
                gap=np.zeros(int(.35*SR));x=np.concatenate([np.concatenate([a,gap]) for a in A]).astype(np.float32);w,ok=speech.align([dict(text=t) for t in T],speech.listen(x),len(x));print('words heard',f'{ok:.0%}')
                if ok>.8:
                    W=[];p=0
                    for a,z in zip(A,w): s=p/SR;e=len(a)/SR;W.append([(q,min(e,max(0,b-s)),min(e,max(.03,c-s))) for q,b,c in z]);p+=len(a)+len(gap)
            except Exception as e: print('word times are estimated:',repr(e)[:120])
        if not W:
            W=[]
            for a,t in zip(A,T):
                d=len(a)/SR;tk=t.split();wt=[len(re.sub(r'\W','',w))+1.5+(4 if w[-1] in '.?!"' else 2 if w[-1]==',' else 0) for w in tk];u=0;Q=[]
                for w,g in zip(tk,wt): Q.append((w,u/sum(wt)*d,(u+g)/sum(wt)*d));u+=g
                W.append(Q)
        o=list(zip(A,W))
    o=[close(a,W) for a,W in o]
    words=sum(len(t.split()) for t in T);snd=sum(len(a) for a,_ in o)/SR;sp=min(1.3,max(.94,snd/(words/RATE[M]-GAP[M]*(n-1))));J['speed']=round(sp,2)
    return [(faster(a,sp),[(w,s/sp,e/sp) for w,s,e in W]) for a,W in o]
GAP={'comedy':.12,'motivation':.13,'serious':.19}
AUTO=[(r':run',lambda d:('steps',0,-10,d)),(r':walk',lambda d:('steps',0,-15,d)),(r'crowd\d+:cheer',lambda d:('cheer',0,-5,d)),(r'crowd\d+:laugh',lambda d:('laugh',0,-4,d)),(r':cry',lambda d:('drip',.1,-10,None)),(r'%(head|size|tall|fat)=([\d.]+)>([\d.]+)',None),(r'#[~^]?[^\s%>/]*\d+>\d',lambda d:('count',.15,-9,None)),(r'#\S+/\S+',lambda d:('ding',d*.45,-7,None)),(r':jump',lambda d:('bounce',.02,-5,None)),(r':fall',lambda d:('faller',.05,-4,None)),(r':kick',lambda d:('hit',.35,-4,None)),(r'%press',lambda d:('switch',.08,0,None)),(r'%pop',lambda d:('poof',.02,-5,None))]
FX=dict(rain=('rain',0,-9,1),coins=('coin',0,-3,0),confetti=('confetti',0,-4,0),shake=('big',0,-2,0),flash=('hit',0,-2,0),danger=('alarm',0,-12,0),text=('pop',0,-2,0))
def sounds(J):
    X=[];add=lambda t,k,g,d=None:X.append(dict(t=round(max(0,t),3),type=k,db=g,**({'dur':round(d,2)} if d else {})))
    last=-9
    for i,s in enumerate(J['shots']):
        t,d=s['t0'],s['t1']-s['t0'];cam,w,fx=(s['do'].split('|')+['',''])[:3];given=re.findall(r'\bs=(\S+)',fx)
        for q in (given[0].split('+') if given else []):
            if q!='no': k,_,at=q.partition('@');add(t+float(at or 0),k,-1,d if k in('clock','heart','typing','applause','roar','laugh','cheer') else None)
        if not given:
            hit=0
            for r,f in AUTO:
                m=re.search(r,w)
                if not m: continue
                if f is None: add(t+.05,'grow' if float(m[3])>float(m[2]) else 'shrink',-4);hit=1;continue
                k,at,g,D=f(d);add(t+at,k,g,D);hit|=k not in('steps',)
            for q in fx.split():
                k=q.split('=')[0]
                if k in FX: n,at,g,D=FX[k];add(t+at,n,g,d if D else None);hit=1
            if re.search(r':shock',w) and re.search(r'\bx?cu',cam) and not hit: add(t,'sting' if t-last>7 else 'hit',-7);last=t;hit=1
            if re.search('crash|fast',cam): add(t,'whoosh',-5);hit=1
            if not hit and i and i%2==0: add(t,'swish' if i%4 else 'whoosh_soft',-9)
    return X
def mix(J,voice):
    """music changes with the story, sinks under every word; then the master at -14 LUFS"""
    import kit,soundfile as sf
    from scipy.signal import oaconvolve,resample_poly
    from scipy.ndimage import uniform_filter1d as U,maximum_filter1d as MX
    S=kit.SR;D=J['dur'];n=int(D*S);db=kit.db;v=resample_poly(voice,2,1)[:n];v=kit.polish(np.pad(v,(0,n-len(v))),S);mu=np.zeros((n,2));M=J.get('music') or [[0,MOOD[J['mood']][0]]];B=[b['t0'] for b in J['lines']]
    for k,(b,g) in enumerate(M):
        a=B[min(b,len(B)-1)] if b else 0;e=B[min(M[k+1][0],len(B)-1)] if k+1<len(M) else D
        if g!='none':
            x,m=kit.bed([g],f"{J['id']}{g}{k}",e-a+.3,sr=S,tail=.5 if k+1<len(M) else .05);r=np.sqrt(U((x**2).mean(1),S)+1e-12);x=x*(.17/np.percentile(r,80));i=int(a*S);x=x[:n-i]
            if k: q=int(.06*S);x[:q]*=np.linspace(0,1,q)[:,None]
            mu[i:i+len(x)]+=x;print('music',g,m['id'])
    fx=kit.track(J['sfx'],D,J['seed'],S);on=np.sqrt(U(v*v,int(.05*S))+1e-14)>.018;k=U(MX(on.astype(float),int(.5*S)),int(.2*S));h=np.random.default_rng(3).normal(size=(int(.25*S),2))*np.exp(-np.arange(int(.25*S))/S*18)[:,None];h/=np.sqrt((h**2).sum(0))
    out=mu*(1-(1-db(-10))*k)[:,None]+fx*.85*(1-(1-db(-4))*k)[:,None]+v[:,None]+np.stack([oaconvolve(v,h[:,c])[:n] for c in(0,1)],1)*.025
    sf.write(f"out/{J['id']}.wav",kit.master(out,S,-14),S,subtype='PCM_16');open(f"out/{J['id']}.mastered.json",'w').write('{}')
def tell(i):
    J=load(i);T=[' '.join(q['parts']) for q in J['beats']];cut=speak(T,J);gap=GAP[J['mood']];t=.05;V=[];J['lines']=[];J['words']=[];J['shots']=[]
    for q,(a,W) in zip(J['beats'],cut):
        V.append((t,a));k=0;st=[];J['lines'].append(dict(t0=round(t,3)))
        for p in q['parts']: st.append(max(0,t+W[min(k,len(W)-1)][1]-.05));k+=len(p.split())
        J['words']+=[[w,round(t+s,3),round(t+e,3)] for w,s,e in W];J['shots']+=[dict(t0=round(s,3),do=z,say=p) for s,z,p in zip(st,q['shots'],q['parts'])];t+=len(a)/SR+(.02 if q['parts'][-1].endswith('-') else gap)
    J['shots'][0]['t0']=0;J['dur']=round(t-gap+.22,2)   # ends at once, so the loop runs straight back into the first line
    for a,b in zip(J['shots'],J['shots'][1:]+[dict(t0=J['dur'])]): a['t1']=round(b['t0'],3)
    J['ruleEnd']=round(J['words'][len(T[0].split())-1][2]+.25,2);J['sfx']=sounds(J);v=np.zeros(int(J['dur']*SR)+1)
    for s,a in V: j=int(s*SR);m=min(len(a),len(v)-j);v[j:j+m]+=a[:m]
    mix(J,v*.85/np.abs(v).max());del J['beats'];json.dump(J,open(f'out/{i}.json','w'),ensure_ascii=False);print(i,J['dur'],'s',len(J['shots']),'shots',J['voiced'],'speed',J['speed'])
if __name__=='__main__': tell(sys.argv[1])
