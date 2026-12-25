"""plain story text -> story json. Format:
#id|set|solo or -|CHIP|HOOK|prop|note;note;..|END ONE;END TWO|post question
M a70 text     who (M Maya, L Leo, N narrator), feeling (a angry s sad u surprised r warm h happy), tension 0-99
*  before the text = close-up on the prop      =  = they hold hands from here"""
import re,json
E={'a':'angry','s':'sad','u':'Surprised','r':'relaxed','h':'happy'}
CAST={'M':{'name':'MAYA','vrm':'AvatarSample_A','voice':'af_heart','speed':1.0,'c':'#ff9aa2'},'L':{'name':'LEO','vrm':'HairSample_Male','voice':'am_michael','speed':1.04,'c':'#8ecbff'},'N':{'name':'','voice':'bm_george','speed':1.0,'c':'#ffe3a3'}}
CAST.update({'T':{'name':'TARA','vrm':'AvatarSample_C','voice':'af_nova','speed':1.0,'c':'#ffd38a'},'P':{'name':'MOM','voice':'bf_emma','speed':1.0,'c':'#c9e6b0'}})
def people(x):
    """T:f = a third person who walks in, T+:f = is there from the start, M:m / L:f = another sex, P:f:Mom = a voice on the phone"""
    P={}
    for q in (x or '-').split(';'):
        z=[y.strip() for y in q.split(':')]
        if z[0] in('','-'): continue
        if not re.fullmatch(r'[MLTP]\+?',z[0]) or z[1] not in 'mf': raise ValueError('people: '+q)
        P[z[0][0]]=dict(g=z[1],here=z[0].endswith('+'),label=z[2] if len(z)>2 else None)
    return P
def parse(txt,seed=0):
    out=[]
    for blk in re.split(r'\n(?=#)','\n'+txt.strip()):
        blk=blk.strip()
        if not blk: continue
        h,*ls=blk.split('\n');h=[x.strip() for x in h[1:].split('|')];idn,st,solo,chip,hook,prop,note,end,ask=h[:9];PP=people(h[9] if len(h)>9 else '');L=[];prev='';hands=False;seen=False;stand=False;enter=None;near='M'
        ls=[l.strip() for l in ls if l.strip()];part={'a':1,'b':2}.get(idn[-1]);rv=max(i for i,l in enumerate(ls) if l[0]!='N');p0=next((i for i,l in enumerate(ls) if l[0]=='P'),0)
        if p0 and ls[p0-1][0] in 'ML' and 'voicemail' not in (PP.get('P',{}).get('label') or ''): near=ls[p0-1][0]
        if PP.get('T',{}).get('here'): enter=0
        for i,l in enumerate(ls):
            m=re.match(r'^([MLNTP]) ([asurh])(\d\d) ([*=]?)\s*(.+)$',l);reveal=i==rv
            if not m: raise ValueError(idn+': '+l)
            w,e,k,f,t=m.groups();k=int(k);last=i==len(ls)-1
            if w in 'TP' and w not in PP: raise ValueError(idn+': who is '+w)
            if f=='*' and prop!='-': seen=True
            if f=='=' and solo=='-': hands=True
            if i==0: stand=(w=='M' and e=='a' and solo=='-' and PP.get('M',{}).get('g','f')=='f')
            absent=(solo in'ML' and w not in(solo,'N')) or w=='P'
            if f=='*': s='book'
            elif w=='N': s='chair' if solo!='-' and prev!='chair' else 'wide' if last else 'two'
            elif w=='P': s=('push' if reveal else 'cu')+near
            elif absent: s=('chair' if prev!='chair' else 'cu'+solo)
            elif w=='T' and enter is None and not reveal and prev!='two': s='two'
            elif (k>=92 and prev!='push'+w) or reveal: s='push'+w
            elif i%4==3 and prev not in('two','wide') and not stand and w!='T': s='two'
            elif w=='L' and e in'rh' and prev!='osL': s='osL'
            else: s='cu'+w
            if w=='T' and enter is None: enter=i
            if s in('two','wide','book'): stand=False
            girl=PP.get(w,{}).get('g',{'M':'f','T':'f'}.get(w,'m'))=='f'
            p={'a':'handbag' if girl else 'offer','s':['table','heart'][i%2],'u':'heart','r':'table','h':['offer','heart'][i%2]}[e]
            if w=='T' and p=='table': p='rest'
            if f=='*' and w!='N': p='read'
            d=dict(w=w,t=t,e=E[e],p=p,s=s,k=k,gap=.12 if e in'a' else .3 if e=='s' else .2)
            if reveal: d['reveal']=1;d['k']=k=98
            if stand: d['stand']=1
            if hands: d['act']='hands'
            elif seen: d['act']='book'
            if absent: d['remote']=1
            if w=='P' and 'voicemail' not in (PP['P']['label'] or ''): d['phone']=1
            L.append(d);prev=s
        sd=seed or int(re.sub(r'\D','',idn) or 7)
        note=[x for x in note.split(';')] if note!='-' else []
        C={k:dict(v) for k,v in CAST.items() if k in 'MLN' or k in PP}
        for k,v in PP.items():
            C[k]['g']=v['g']
            if v['label']: C[k]['label']=v['label'];C[k]['name']=v['label'].upper()
        J=dict(id=idn,page='relationship',set=st,seed=sd,chip=chip,hook=hook,prop=prop,note=note,solo=solo if solo!='-' else None,cast=C,lines=L,end=[x for x in end.split(';') if x!='-'],ask=ask,part=part if idn[0] in 'pq' else None)
        J['seats']={'L':'left','M':'right',**({'T':'back'} if 'T' in PP else {})}
        if enter is not None: J['enter']=enter
        out.append(J)
    return out
if __name__=='__main__':
    import sys
    for s in parse(open(sys.argv[1]).read()): json.dump(s,open(f"stories/{s['id']}.json",'w'),ensure_ascii=False)
