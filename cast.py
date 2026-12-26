"""Casts a new couple for every story: body, hair, colours, names and voices. No look comes back while it is still fresh in viewers' minds."""
import random,re
F=[('AvatarSample_A','tint'),('HairSample_Female','dye'),('HairSample_Female','dye'),('Darkness_Shibu','hue')]
FH=['AvatarSample_A','Sendagaya_Shino','Vivi','Victoria_Rubin','Sendagaya_Shibu']
M=[('HairSample_Male','dye'),('AvatarSample_C','dye'),('Sakurada_Fumiriya','dark')]
MH=['HairSample_Male','AvatarSample_C','Sakurada_Fumiriya']
HC=dict(black='#2b2630',brown='#5b3a2b',chestnut='#8a4a2c',blonde='#d9b06c',auburn='#a5432c',dark='#3a2a2c',honey='#b98346',wine='#54283a',coffee='#6f4a35')
SK=[None,None,'#ffeedd','#f6d9c0','#dcb092','#b58468'];EY=['#6b4a34','#3f6f8f','#4f7a52','#7a5a86','#8a6a3c','#4a4a5c']
FT=dict(tint=['#ffffff','#f3cfc8','#cfdcf3','#e6d9b8','#d6cdea','#bfe0cf'],dye=['#b8485a','#2f5d7c','#3f7a63','#d98a4a','#7a5aa0','#e7ddd0','#c96f8e','#33344a','#d2b04c'],hue=[0,70,140,200,290])
MT=dict(dye=['#4f6b8f','#59755f','#7a4a58','#5a5a66','#a88a5a','#8a6450','#33404f','#b9b2a6','#93483f'],dark=['#5a3a3a','#2f4f4a','#6a5a48','#3a3a4a','#7d6b8a','#35507a'])
FN='Maya Ava Nora Elena Sofia Clara Zoe Hannah Ruby Amelia Iris Naomi Leah Julia Tessa Grace Layla Anna Eva Lucy Olivia Rosa Alice Emma Sara Lena Holly Kate Mila Diana Priya Aisha Jade Nina Carmen Audrey Stella Paige Vera Joy'.split()
MN='Leo Adam Noah Ethan Daniel Marcus Ryan Lucas Owen James Eli Samuel Theo Jack Caleb Omar Julian Nathan Henry Victor Miles Aaron Ben Chris David Evan Felix George Hugo Ivan Jonah Kai Liam Max Oscar Paul Raj Simon Tom Will'.split()
FV=['Sulafat','Achernar','Vindemiatrix','Aoede','Kore','Despina','Callirrhoe','Autonoe','Erinome','Laomedeia'];MV=['Achird','Algieba','Iapetus','Umbriel','Charon','Enceladus','Zubenelgenubi','Orus','Schedar','Algenib'];NV=['Gacrux','Sadaltager','Rasalgethi','Alnilam']
FK=['af_heart','af_bella','af_nova','bf_emma','af_sarah'];MK=['am_michael','am_fenrir','bm_george','am_puck','bm_fable']
def pick(r,L,bad): L2=[x for x in L if x not in bad] or L;return r.choice(L2)
OLDV=dict(f=['Gacrux','Vindemiatrix','Sulafat'],m=['Algenib','Charon','Iapetus'])
def cast(s,recent=(),also=None):
    """recent = cast records of the latest stories, newest last. also = the other part of the same story"""
    r=random.Random('cast'+re.sub('[ab]$','',s['id']));old=list(recent)[-25:];near=old[-6:];C={};CS={**(also or {}).get('cast',{}),**s['cast']};said=re.findall(r'\b[A-Z][a-z]+\b',' '.join(l['t'] for q in(s,also) if q for l in q['lines']))
    for who in 'MLT':
        if who not in CS: continue
        girl=CS[who].get('g',{'M':'f','T':'f'}.get(who,'m'))=='f';B,H,T,N,V,K=(F,FH,FT,FN,FV,FK) if girl else(M,MH,MT,MN,MV,MK);mates=list(C.values())
        for _ in range(90):
            b,mode=r.choice(B);h=r.choice([z for z in H if z!='AvatarSample_A' or b==z]);hc=r.choice([z for z in HC if not any(o['hc']==z for o in mates)]);top=r.choice(T[mode]);key=f'{b}/{h}/{hc}'
            if any(o['look']['body']==b or o['h']==h for o in mates): continue
            if who=='T': break
            if all(o[who]['key']!=key and(o[who]['h'],o[who]['hc'])!=(h,hc) for o in old) and all(o[who]['hc']!=hc or o[who]['h']!=h for o in near) and(not old or(old[-1][who]['h']!=h and old[-1][who]['hc']!=hc)): break
        skin=pick(r,range(4 if hc in('blonde','honey','auburn') else len(SK)),[o[who]['s'] for o in old[-1:]] if who!='T' else []);name=pick(r,N,[o[q]['n'] for o in old for q in 'ML']+[o['n'] for o in mates]+said);gl=int(r.random()<(.2 if girl else .35))
        C[who]=dict(key=key,h=h,hc=hc,s=skin,n=name,v=pick(r,V,[o['v'] for o in mates]+([o[who]['v'] for o in old[-3:]] if who!='T' else [])),k=pick(r,K,[o['k'] for o in mates]),look=dict(body=b,hair=h,hc=HC[hc],eye=r.choice(EY),skin=SK[skin],top=top,mode=mode,neck=0,glasses=gl,frame=r.choice(['#20181c','#5a3a28','#8a7a5a'])))
    if C['L']['s']!=C['M']['s'] and re.search('BROTHER|SISTER|FAMILY',s['chip']): C['L']['s']=C['M']['s'];C['L']['look']['skin']=SK[C['M']['s']]
    kin=' '.join(l['t'].lower() for q in(s,also) if q for l in q['lines'] if l['w']=='M')
    if 'T' in C and re.search(r'\bmy (brother|sister)\b',kin): C['T']['s']=C['M']['s'];C['T']['look']['skin']=SK[C['M']['s']]   # family looks alike
    if 'P' in CS: C['P']=dict(v=pick(r,OLDV[CS['P']['g']],[o['v'] for o in C.values()]))
    if s['chip']=='WEDDING DAY': C['M']['look'].update(top='#fbf6ee',mode='tint' if C['M']['look']['body']=='AvatarSample_A' else 'dye',body='AvatarSample_A' if C['M']['look']['body']=='Darkness_Shibu' else C['M']['look']['body'])
    C['N']=dict(v=NV[r.randrange(4)]);return C
ALIAS=dict(M=('Maya','Max'),L=('Leo','Lea'),T=('Tara','Tom'))
def apply(s,C):
    """put names, looks and voices into the story"""
    mp={x:C[w]['n'] for w,q in ALIAS.items() if w in C for x in q};mp.update({k.upper():v.upper() for k,v in mp.items()});rx=re.compile(r'\b('+'|'.join(mp)+r')\b');sw=lambda t:rx.sub(lambda m:mp[m[0]],t) if t else t
    for l in s['lines']: l['t']=sw(l['t'])
    for k in('hook','ask','chip','noteTop'):
        if s.get(k): s[k]=sw(s[k])
    s['note']=[sw(x) for x in s['note']];s['end']=[sw(x) for x in s['end']];K=s['cast']={k:dict(v) for k,v in s['cast'].items()}
    for w in'MLT':
        if w in K: K[w].update(name=C[w]['n'].upper(),vrm=C[w]['look']['body'],look=C[w]['look'],voice=C[w]['k'],gv=C[w]['v'],g=K[w].get('g') or {'M':'f','T':'f'}.get(w,'m'))
    if 'P' in K: K['P'].update(gv=C['P']['v'],voice='bf_emma' if K['P']['g']=='f' else 'bm_george')
    K['N']['gv']=C['N']['v'];return s
def title(s):
    """headline in normal writing, with names kept"""
    h=s['hook'].strip().rstrip('.').lower();h=re.sub(r"\b("+'|'.join([c['name'].lower() for c in s['cast'].values() if c.get('name') and 'label' not in c]+['zzz'])+r")\b",lambda m:m[0].title(),h)
    h=re.sub(r'(?<!her )(?<!his )\bgrandma\b','Grandma',h);h=re.sub(r'\b(mon|tues|wednes|thurs|fri|satur|sun)day\b|\b(december|january|christmas)\b',lambda m:m[0].title(),h)
    return re.sub(r"(^|[.?!] )([a-z])",lambda m:m[1]+m[2].upper(),re.sub(r"\bi('m|'ll|'ve|)\b",lambda m:'I'+m[1],h))
if __name__=='__main__':
    import json,sys
    from parse import parse
    rec=[];S={s['id']:s for s in parse('\n'.join(open(f).read() for f in sys.argv[2].split(',')))}
    for s in list(S.values())[:int(sys.argv[1])]:
        b=s['id'][:-1];tw=S.get(b+'b') if s['part']==1 else None
        c=rec[-1] if s['part']==2 else cast(s,rec,tw)
        if s['part']!=2: rec.append(c)
        apply(s,c);s['title']=title(s);json.dump(s,open(f"stories/{s['id']}.json",'w'),ensure_ascii=False);print(s['id'],s['title'],'|',' + '.join(f"{c[w]['n']} {c[w]['key']}" for w in'MLT' if w in c))
