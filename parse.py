"""plain story text -> story json. Format:
#id|set|solo or -|CHIP|HOOK|prop|note;note;..|END ONE;END TWO|post question
M a70 text     who (M Maya, L Leo, N narrator), feeling (a angry s sad u surprised r warm h happy), tension 0-99
*  before the text = close-up on the prop      =  = they hold hands from here"""
import re,json
E={'a':'angry','s':'sad','u':'Surprised','r':'relaxed','h':'happy'}
CAST={'M':{'name':'MAYA','vrm':'AvatarSample_A','voice':'af_heart','speed':1.0,'c':'#ff9aa2'},'L':{'name':'LEO','vrm':'HairSample_Male','voice':'am_michael','speed':1.04,'c':'#8ecbff'},'N':{'name':'','voice':'bm_george','speed':1.0,'c':'#ffe3a3'}}
def parse(txt,seed=0):
    out=[]
    for blk in re.split(r'\n(?=#)','\n'+txt.strip()):
        blk=blk.strip()
        if not blk: continue
        h,*ls=blk.split('\n');h=h[1:].split('|');idn,st,solo,chip,hook,prop,note,end,ask=[x.strip() for x in h];L=[];prev='';hands=False;seen=False;stand=False
        ls=[l.strip() for l in ls if l.strip()]
        for i,l in enumerate(ls):
            m=re.match(r'^([MLN]) ([asurh])(\d\d) ([*=]?)\s*(.+)$',l);reveal=i==len(ls)-2
            if not m: raise ValueError(idn+': '+l)
            w,e,k,f,t=m.groups();k=int(k);last=i==len(ls)-1
            if f=='*' and prop!='-': seen=True
            if f=='=' and solo=='-': hands=True
            if i==0: stand=(w=='M' and e=='a' and solo=='-')
            absent=solo in'ML' and w not in(solo,'N')
            if f=='*': s='book'
            elif w=='N': s='chair' if solo!='-' and prev!='chair' else 'wide' if last else 'two'
            elif absent: s=('chair' if prev!='chair' else 'cu'+solo)
            elif (k>=92 and prev!='push'+w) or(reveal and not absent): s='push'+w
            elif i%4==3 and prev not in('two','wide') and not stand: s='two'
            elif w=='L' and e in'rh' and prev!='osL': s='osL'
            else: s='cu'+w
            if s in('two','wide','book'): stand=False
            p={'a':'handbag' if w=='M' else 'offer','s':['table','heart'][i%2],'u':'heart','r':'table','h':['offer','heart'][i%2]}[e]
            if f=='*' and w!='N': p='read'
            d=dict(w=w,t=t,e=E[e],p=p,s=s,k=k,gap=.12 if e in'a' else .3 if e=='s' else .2);
            if reveal: d['reveal']=1;d['k']=k=98
            if stand: d['stand']=1
            if hands: d['act']='hands'
            elif seen: d['act']='book'
            if absent: d['remote']=1
            L.append(d);prev=s
        sd=seed or int(re.sub(r'\D','',idn) or 7)
        note=[x for x in note.split(';')] if note!='-' else []
        out.append(dict(id=idn,page='relationship',set=st,seed=sd,chip=chip,hook=hook,prop=prop,note=note,solo=solo if solo!='-' else None,cast=CAST,lines=L,end=end.split(';'),ask=ask))
    return out
if __name__=='__main__':
    import sys
    for s in parse(open(sys.argv[1]).read()): json.dump(s,open(f"stories/{s['id']}.json",'w'),ensure_ascii=False)
