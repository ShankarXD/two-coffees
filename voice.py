"""story json -> narration wav + exact timeline (words, mouth shapes). Voices: Kokoro (Apache-2.0)."""
import sys,json,re,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
S=json.load(open(sys.argv[1]));K=Kokoro('kokoro-v1.0.int8.onnx','voices-v1.0.bin');SR=24000
VIS={**{c:'aa' for c in 'ɑaæʌɐAI'},**{c:'ih' for c in 'ɪəɜɚɾsztdnlkɡ'},**{c:'ou' for c in 'uʊwOWʧʤʃʒɹ'},**{c:'ee' for c in 'iejY'},**{c:'oh' for c in 'oɔQ'},**{c:'x' for c in 'mbpfv'}}
LONG=set('ɑaæɔoiuɜeAIOWYQ');t=.12;wav=[];out=[]
def trim(a):
    e=np.convolve(np.abs(a),np.ones(480)/480,'same');i=np.where(e>.006)[0];return a[max(0,i[0]-300):i[-1]+900]
for l in S['lines']:
    c=S['cast'][l['w']];lang='en-gb' if c['voice'][0]=='b' else 'en-us';a,_=K.create(l['t'],voice=c['voice'],speed=c['speed'],lang=lang);a=trim(a);a=a/np.abs(a).max()*.82;d=len(a)/SR
    t+=l.get('gap',.25)+.13;toks=l['t'].split();caps=l.get('cap',l['t']).split();ph=[K.tokenizer.phonemize(w,lang) for w in toks];wt=[];
    for w,p in zip(toks,ph): wt.append(sum(1.5 if x in LONG else 1 for x in p if x.isalpha() or x in VIS)+(3.2 if w[-1] in '.?!' else 1.8 if w[-1] in ',' else 0)+(4 if w.endswith('...') else 0))
    tot=sum(wt)-(3.2 if toks[-1][-1] in '.?!' else 0);x=0;W=[];M=[]
    for w,p,g in zip(toks,ph,wt):
        pause=(3.2 if w[-1] in '.?!' else 1.8 if w[-1] in ',' else 0)+(4 if w.endswith('...') else 0);s=t+x/tot*d;e=t+min(tot,x+g-pause)/tot*d;W.append([s,e]);q=[z for z in p if z in VIS];u=s
        for z in q: dz=(e-s)*(1.5 if z in LONG else 1)/max(1e-6,sum(1.5 if y in LONG else 1 for y in q));M.append([round(u,3),VIS[z],1 if z in LONG else .55]);u+=dz
        M.append([round(e,3),'x',0]);x+=g
    # captions may be written differently from what is spoken: spread their words over the same span
    cw=[]
    for i,w in enumerate(caps): j=i*len(W)/len(caps);k=min(len(W)-1,int(j));cw.append([w,round(W[k][0]+(W[k][1]-W[k][0])*(j-k),3)])
    env=[round(float(v),3) for v in np.sqrt(np.convolve(a**2,np.ones(800)/800,'same'))[::800]]
    out.append(dict(l,t0=round(t,3),t1=round(t+d,3),words=cw,mouth=M,env=env));wav.append((t,a));t+=d
S['lines']=out;S['dur']=round(t+2.3,2);b=np.zeros(int(S['dur']*SR))
for s,a in wav:i=int(s*SR);b[i:i+len(a)]+=a[:len(b)-i]
sf.write(f"out/{S['id']}.voice.wav",b,SR);json.dump(S,open(f"out/{S['id']}.json",'w'),ensure_ascii=False);print(S['id'],S['dur'],'s',[(l['w'],l['t0'],l['t1']) for l in out])
