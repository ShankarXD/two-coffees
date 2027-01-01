"""Little Town story: text -> narrator voice, exact word times, one shot per cut. python3 tvoice.py ID"""
import sys,re,json,os,glob,subprocess
FILES=os.environ['TOWN_FILES'].split() if os.environ.get('TOWN_FILES') else ['town.txt','town_more.txt',*sorted(glob.glob('bank/*.txt')),'town_bank.txt']
def blocks(f=None):
    return [b.strip() for q in ([f] if f else FILES) if os.path.exists(q) for b in re.split(r'\n(?=#)','\n'+open(q).read()) if b.strip()]
def load(idn,f=None):
    b=next(b for b in blocks(f) if b.startswith('#'+idn+'|')).split('\n');J=dict(id=idn,js='town',page='town',title=b[0].split('|')[1],part={'a':1,'b':2}.get(idn[-1]),seed=int(re.sub(r'\D','',idn)),cast={},beats=[])
    for l in b[1:]:
        l=l.strip()
        if l.startswith('cast:'):
            for c in l[5:].split(): k,v=c.split('=');v,_,like=v.partition('~');r,_,s=v.partition(':');J['cast'][k]=dict(role=r,seed=int(s or 1),**({'like':like} if like else {}))
        elif l.startswith('wear:'):
            import wear
            for k,L in wear.parse(l[5:]).items(): J['cast'][k]['look']=wear.look(L,J['cast'][k].get('role',''))
        elif l.startswith('about:'): J['about']=l[6:].strip()
        elif l.startswith('note:'): J['note']=l[5:].strip().split('|')
        elif l.startswith('cover:'): a=l[6:].strip().split('|');J['cover']=dict(shot=int(a[0]),at=float(a[1]),text=a[2:])
        elif re.match(r'(say|ask):',l): J[l[:3]]=l[4:].strip()
        elif l.startswith('voice:'): J['voice']=l[6:].strip()
        elif l.startswith('brand:'): J['brand']=l[6:].strip().split('|')
        elif l.startswith('mood:'): J['mood']=l[5:].strip()
        elif l.startswith('next:'): J['next']=l[5:].strip()
        elif l.startswith('N '): J['beats'].append(dict(parts=[p.strip() for p in l[2:].split(' / ')],shots=[]))
        elif l.startswith('>'): J['beats'][-1]['shots'].append(l[1:].strip())
        elif l: raise ValueError(l)
    for q in J['beats']:
        if len(q['parts'])!=len(q['shots']): raise ValueError(f"{idn}: {len(q['parts'])} cuts but {len(q['shots'])} shots: {q['parts']}")
    return J
if __name__=='__main__':
    import numpy as np,soundfile as sf
    idn=sys.argv[1];J=load(idn);SR=24000;T=[' '.join(q['parts']) for q in J['beats']];cut=None
    try:
        import speech
        style=lambda i,n:'pulling the listener in, bright and quick, like sharing a secret' if i<2 else 'soft and emotional, slower, close to tears' if re.search(r'cried|sorry|days|Rosa|gone|word|eyes|late|know|danced|alone|never|last|quiet|tears|secret|because|love|home|forgive|blind|empty|waited|held',T[i]) else 'quick, alive, telling a story to a friend'
        say='A young storyteller telling a true story from their own town. Natural, fast, warm and full of feeling, never like an announcer. American English. Short pauses only.'
        if J.get('mood'): # stories for grown-ups: one friend, late at night
            end={'sad':'very quiet, almost breaking, let it hurt','mystery':'almost a whisper, slow, chilling','love':'warm, a small smile you can hear','funny':'completely dry, then let it land','revenge':'calm and cold, enjoying it','drama':'soft, holding the breath'}[J['mood']];body={'sad':'honest and close, holding back the feeling','mystery':'low and uneasy, more and more afraid','love':'warm and teasing','funny':'quick, dry, deadpan','revenge':'controlled, sharp, a little dangerous','drama':'tense and alive'}[J['mood']]
            style=lambda i,n:'low and close to the microphone, like admitting a secret, a hook' if i==0 else end if i>=n-1 else body+', the surprise is landing now, a tiny pause before it' if i==n-2 or i==int(n*.7) else body
            say='One adult telling a friend a true secret late at night. A magnetic, intimate, natural voice with real emotion, good timing and clear changes of speed: quick where it is light, slow where it matters. Every quoted line is acted a little like the person who says it. Never an announcer, never reading. Brisk overall, like a story told in under a minute, with only a few short pauses. American English.'
        r=speech.speak([dict(sp='N',text=t,style=style(i,len(T))) for i,t in enumerate(T)],{'N':J.get('voice') or os.environ.get('TOWN_VOICE','Puck')},say)
        if r:
            x,W=r;cut=[];
            for k,w in enumerate(W):
                a=max(0,w[0][1]-.05,(W[k-1][-1][2] if k else 0));b=min(len(x)/SR,w[-1][2]+.16,(W[k+1][0][1] if k+1<len(W) else 1e9));q=x[int(a*SR):int(b*SR)].copy();f=min(200,len(q)//4);q[:f]*=np.linspace(0,1,f);q[-f:]*=np.linspace(1,0,f);cut.append((q,[(z,s-a,e-a) for z,s,e in w]))
    except ImportError as e: print('no Gemini voice here:',e)
    J['voiced']='gemini' if cut else 'kokoro'
    if not cut:
        from kokoro_onnx import Kokoro
        K=Kokoro('kokoro-v1.0.int8.onnx','voices-v1.0.bin');cut=[]
        for t in T:
            a,_=K.create(t,voice={'Aoede':'af_heart','Despina':'af_heart','Charon':'am_michael','Algieba':'am_michael'}.get(J.get('voice'),'am_puck'),speed=1.0,lang='en-us');e=np.convolve(np.abs(a),np.ones(480)/480,'same');i=np.where(e>.006)[0];a=a[max(0,i[0]-200):i[-1]+700];d=len(a)/SR;tk=t.split();wt=[len(re.sub(r'\W','',w))+1.5+(4 if w[-1] in '.?!"' else 2 if w[-1]==',' else 0) for w in tk];tot=sum(wt);u=0;W=[]
            for w,g in zip(tk,wt): W.append((w,u/tot*d,(u+g)/tot*d));u+=g
            cut.append((a,W))
    # speed: one part is 50 to 60 seconds
    gap=.16;tail=1.9 if J['part']==1 else 1.5;snd=sum(len(a) for a,_ in cut)/SR;sp=max(1,snd/((51 if idn[0]=='u' else 59)-tail-gap*len(cut)));sp=min(sp,1.24 if J.get('mood') else 1.18)
    if sp>1.01:
        for i,(a,W) in enumerate(cut): sf.write('out/_a.wav',a,SR);subprocess.run(['ffmpeg','-y','-v','error','-i','out/_a.wav','-af',f'atempo={sp:.4f}','out/_b.wav'],check=True);b,_=sf.read('out/_b.wav');cut[i]=(b,[(w,s/sp,e/sp) for w,s,e in W])
    if snd/sp+gap*len(cut)+tail<50 and idn[0]!='u': gap=min(.42,(50.5-tail-snd/sp)/len(cut))
    t=.08;wav=[];J['lines']=[];J['words']=[];J['shots']=[];n=len(cut)
    for i,(q,(a,W)) in enumerate(zip(J['beats'],cut)):
        d=len(a)/SR;wav.append((t,a));k=0;st=[]
        for p in q['parts']: st.append(max(0,t+W[min(k,len(W)-1)][1]-.07));k+=len(p.split())
        J['words']+=[[w,round(t+s,3),round(t+e,3)] for w,s,e in W];J['shots']+=[dict(t0=round(s,3),do=z,say=p) for s,z,p in zip(st,q['shots'],q['parts'])]
        sad=bool(re.search(r'cried|sorry|days|gone|word|broken|missing|laughed\.|either|bed',T[i]));J['lines'].append(dict(w='N',t=T[i],t0=round(t,3),t1=round(t+d,3),e='sad' if sad else 'happy' if J['part']==2 and i>n*.6 else 'angry',k=int(72+20*i/n+(6 if sad else 0)),s='',p='',env=[]));t+=d+gap
    J['shots'][0]['t0']=0;end=t-gap+(.55 if J['part']==1 else tail)
    for a,b in zip(J['shots'],J['shots'][1:]+[dict(t0=end)]): a['t1']=round(b['t0'],3)
    J['dur']=round(t-gap+tail,2);b=np.zeros(int(J['dur']*SR)+1)
    for s,a in wav: i=int(s*SR);m=min(len(a),len(b)-i);b[i:i+m]+=a[:m]
    b*=.85/np.abs(b).max();sf.write(f'out/{idn}.voice.wav',b,SR)
    # sounds that belong to the picture
    X=[]
    for s in J['shots']:
        pl,_,fx=s['do'].split('|');d=s['t1']-s['t0'];add=lambda ty,dt=0,g=1:X.append([round(s['t0']+dt,3),ty,g])
        if ':hammer' in _: [add('hammer',.25+k*.8,.8) for k in range(int(d/.8)+1) if .25+k*.8<d]
        if re.search(r'crowd:(laugh|laughpoint)',_): add('laugh',0,d)
        if re.search(r'crowd:cheer|dad:cheer',_): add('cheer',0,d)
        if 'rain' in fx: add('rain',0,d)
        if 'lightning' in fx: add('thunder',.05)
        if 'fall=' in fx: add('crash',.15)
        if 'bell' in fx: [add('bell',.2+k*.9) for k in range(int(d/.9)+1)]
        if ':run' in _ or ':walk' in _ or ':sneak' in _ or ':overhead' in _ or ':carry' in _: [add('step',k*(.29 if ':run' in _ else .5),.5) for k in range(int(d/(.29 if ':run' in _ else .5))+1)]
        if ':gasp' in _ or 'xcu' in pl: add('hit')
        if 'gap=fill' in fx: add('pop',d*.45)
        if ':snap' in _: add('crash',.2,.5)
        if ' to=' in fx: [add('pop',k*.22,.5) for k in range(int(d/.22))]
        if 'est:sea' in pl or pl.startswith('beach'): add('sea',0,d)
        if 'night' in pl and not pl.startswith('room'): add('crickets',0,d)
    J['sfx']=X;del J['beats'];json.dump(J,open(f'out/{idn}.json','w'),ensure_ascii=False);print(idn,J['dur'],'s',J['voiced'],len(J['shots']),'shots, speed',round(sp,2))
