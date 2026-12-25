"""story json -> voice track + exact timeline (words, mouth shapes). Acted by Gemini voices; Kokoro (Apache-2.0) steps in if they are unavailable."""
import sys,json,re,os,subprocess,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
import speech
S=json.load(open(sys.argv[1]));K=Kokoro('kokoro-v1.0.int8.onnx','voices-v1.0.bin');SR=24000;L=S['lines']
VIS={**{c:'aa' for c in 'ɑaæʌɐAI'},**{c:'ih' for c in 'ɪəɜɚɾsztdnlkɡ'},**{c:'ou' for c in 'uʊwOWʧʤʃʒɹ'},**{c:'ee' for c in 'iejY'},**{c:'oh' for c in 'oɔQ'},**{c:'x' for c in 'mbpfv'}};LONG=set('ɑaæɔoiuɜeAIOWYQ')
def trim(a):
    e=np.convolve(np.abs(a),np.ones(480)/480,'same');i=np.where(e>.006)[0];return a[max(0,i[0]-300):i[-1]+900]
HOW={'angry':'hurt and angry, voice tight, holding back tears','sad':'quiet and heavy, close to tears, slower','Surprised':'shocked, breath caught, the words just fall out','relaxed':'soft, tender, honest','happy':'warm, a small smile in the voice'}
def style(l,i):
    h=HOW[l['e']]
    if l.get('phone'): return h+', talking on the phone, an older parent'
    if l.get('remote'): return 'a relaxed voice message from an ordinary day, easy and alive, no sadness'
    if l['k']>=92: h+=', this is the moment it all comes out'
    return h+', like a real person in a private conversation, never like an announcer'
def acted():
    """one take for the couple, one for the narrator, then cut into lines"""
    cut=[None]*len(L)
    D='Two real people at a small table, talking in low, private voices. Natural timing, small breaths, uneven rhythm, real emotion. They are not reading. American English.'
    for who,dr in(('ML',D),('TP',D),('N','A calm, close, warm storyteller. One sentence, unhurried, as if telling a friend. American English.')):
        ix=[i for i,l in enumerate(L) if l['w'] in who]
        if not ix: continue
        nm={'M':S['cast']['M'].get('name') or 'Maya','L':S['cast']['L'].get('name') or 'Leo','N':'N'};nm.update({k:re.sub(r'[^A-Za-z]','',S['cast'][k]['name']) for k in'TP' if k in S['cast']});nm={k:v.title() for k,v in nm.items()}
        T=[dict(sp=nm[L[i]['w']],text=('<breath> ' if L[i]['e']=='sad' and L[i]['k']>=90 else '')+L[i]['t'],style=style(L[i],i) if who!='N' else 'calm, close and warm, landing the last words gently') for i in ix]
        r=speech.speak(T,{nm[w]:S['cast'][w]['gv'] for w in who if w in S['cast']},dr)
        if not r: return None
        x,W=r;e=np.convolve(np.abs(x),np.ones(720)/720,'same')
        for k,i in enumerate(ix):
            s=W[k][0][1];z=W[k][-1][2];lo=W[k-1][-1][2] if k else 0;hi=W[k+1][0][1] if k+1<len(ix) else len(x)/SR
            a=max(lo,s-.22) if lo<s else s-.02;b=min(hi,z+.35) if hi>z else z+.02;a=max(0,a)
            A,B=int(a*SR),int(b*SR);q=x[A:B].copy()
            loud=np.where(e[A:B]>.012)[0]
            p0=max(0,loud[0]-500) if len(loud) else 0;p1=min(len(q),loud[-1]+1400) if len(loud) else len(q);p0=min(p0,int(max(0,s-a)*SR));p1=max(p1,int((z-a)*SR));q=q[p0:p1];f=min(240,len(q)//4);q[:f]*=np.linspace(0,1,f);q[-f:]*=np.linspace(1,0,f)
            cut[i]=(q,[(w,u-a-p0/SR,v-a-p0/SR) for w,u,v in W[k]])
    # speakers at an even level, but keep who whispers and who raises their voice
    for w in 'MLTPN':
        ix=[i for i,l in enumerate(L) if l['w']==w]
        if not ix: continue
        rms=np.median([np.sqrt((cut[i][0]**2).mean()) for i in ix])
        for i in ix: g=.115/max(rms,1e-4);me=np.sqrt((cut[i][0]**2).mean())*g;g*=(.115/max(me,1e-4))**.45;q=cut[i][0]*g;cut[i]=(np.tanh(q*1.1)/1.1,cut[i][1])
    return cut
def spoken():
    cut=[]
    for l in L:
        c=S['cast'][l['w']];lang='en-gb' if c['voice'][0]=='b' else 'en-us';a,_=K.create(l['t'],voice=c['voice'],speed=c['speed'],lang=lang);a=trim(a);a=a/np.abs(a).max()*.82;d=len(a)/SR
        toks=l['t'].split();pz=lambda w:(3.2 if w[-1] in '.?!' else 1.8 if w[-1] in ',' else 0)+(4 if w.endswith('...') else 0);wt=[sum(1.5 if x in LONG else 1 for x in K.tokenizer.phonemize(w,lang) if x in VIS)+pz(w) for w in toks];tot=max(1,sum(wt)-pz(toks[-1]));x=0;W=[]
        for w,g in zip(toks,wt): W.append((w,x/tot*d,min(tot,x+g-pz(w))/tot*d));x+=g
        cut.append((a,W))
    return cut
C=acted();S['voiced']='gemini' if C else 'kokoro';C=C or spoken()
# long silences inside a line are shortened, the way an editor would
def tighten(a,W,most=.34):
    out=[];n=[];p=0;off=0
    for k,(w,s,e) in enumerate(W):
        if k and s-W[k-1][2]>most+.06:
            x=W[k-1][2];cut=s-x-most;i=int((x+most*.55)*SR);j=i+int(cut*SR);f=min(160,(j-i)//2,i,max(1,len(a)-j));seg=a[p:i].copy();seg[-f:]*=np.linspace(1,0,f);out.append(seg);p=j;off+=(j-i)/SR
        n.append((w,s-off,e-off))
    out.append(a[p:]);return np.concatenate(out),n
if S['voiced']=='gemini': C=[tighten(a,W) for a,W in C]
# natural gaps, a held breath before the last reveal, and never longer than a reel should be
last=max(i for i,l in enumerate(L) if l['w']!='N');gaps=[.12+l.get('gap',.25)+(.55 if i==last else .3 if i==last+1 else 0) for i,l in enumerate(L)]
sound=sum(len(a) for a,_ in C)/SR;gaps=[g*(.8 if sound+sum(gaps)>38 and g<.6 else 1) for g in gaps];sp=min(1.2,max(1,sound/max(20,(42 if S.get('part')==2 else 37.6)-sum(gaps))))
if sp>1.01:
    for i,(a,W) in enumerate(C):
        sf.write('out/_a.wav',a,SR);subprocess.run(['ffmpeg','-y','-v','error','-i','out/_a.wav','-af',f'atempo={sp:.4f}','out/_b.wav'],check=True);b,_=sf.read('out/_b.wav');C[i]=(b,[(w,s/sp,e/sp) for w,s,e in W])
t=.12;wav=[];out=[]
for l,(a,W),g in zip(L,C,gaps):
    t+=g;d=len(a)/SR;lang='en-us';M=[]
    for w,s,e in W:
        p=[z for z in K.tokenizer.phonemize(w,lang) if z in VIS] or ['ə'];u=t+s;U=sum(1.5 if y in LONG else 1 for y in p)
        for z in p: M.append([round(u,3),VIS[z],1 if z in LONG else .55]);u+=(e-s)*(1.5 if z in LONG else 1)/U
        M.append([round(t+e,3),'x',0])
    env=[round(float(v),3) for v in np.sqrt(np.convolve(a**2,np.ones(800)/800,'same'))[::800]]
    out.append(dict(l,t0=round(t,3),t1=round(t+d,3),words=[[w,round(t+s,3)] for w,s,_ in W],mouth=M,env=env));wav.append((t,a));t+=d
S['lines']=out;S['dur']=round(t+2.1,2);b=np.zeros(int(S['dur']*SR))
for s,a in wav: i=int(s*SR);b[i:i+len(a)]+=a[:len(b)-i]
sf.write(f"out/{S['id']}.voice.wav",b,SR);json.dump(S,open(f"out/{S['id']}.json",'w'),ensure_ascii=False);print(S['id'],S['dur'],'s',S['voiced'],f'speed {sp:.2f}')
