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
def cast(s,recent=()):
    """recent = cast records of the latest stories, newest last"""
    r=random.Random('cast'+s['id']);old=list(recent)[-25:];near=old[-6:];C={}
    for who,B,H,T,N,V,K in(('M',F,FH,FT,FN,FV,FK),('L',M,MH,MT,MN,MV,MK)):
        for _ in range(60):
            b,mode=r.choice(B);h=r.choice(H);hc=r.choice([z for z in HC if not(who=='L' and C['M']['hc']==z)]);top=r.choice(T[mode]);key=f'{b}/{h}/{hc}'
            if all(o[who]['key']!=key and(o[who]['h'],o[who]['hc'])!=(h,hc) for o in old) and all(o[who]['hc']!=hc or o[who]['h']!=h for o in near) and(not old or(old[-1][who]['h']!=h and old[-1][who]['hc']!=hc)): break
        skin=pick(r,range(4 if hc in('blonde','honey','auburn') else len(SK)),[o[who]['s'] for o in old[-1:]]);name=pick(r,N,[o[who]['n'] for o in old]+re.findall(r'\b[A-Z][a-z]+\b',' '.join(l['t'] for l in s['lines'])));gl=int(r.random()<(.2 if who=='M' else .35))
        C[who]=dict(key=key,h=h,hc=hc,s=skin,n=name,v=pick(r,V,[o[who]['v'] for o in old[-3:]]),k=r.choice(K),look=dict(body=b,hair=h,hc=HC[hc],eye=r.choice(EY),skin=SK[skin],top=top,mode=mode,neck=0,glasses=gl,frame=r.choice(['#20181c','#5a3a28','#8a7a5a'])))
    C['N']=dict(v=NV[r.randrange(4)]);return C
def apply(s,C):
    """put names, looks and voices into the story"""
    a,b=C['M']['n'],C['L']['n'];sw=lambda t:re.sub(r'\bMaya\b','\x01',re.sub(r'\bLeo\b','\x02',re.sub(r'\bMAYA\b','\x03',re.sub(r'\bLEO\b','\x04',t)))).replace('\x01',a).replace('\x02',b).replace('\x03',a.upper()).replace('\x04',b.upper()) if t else t
    for l in s['lines']: l['t']=sw(l['t'])
    for k in('hook','ask','chip','noteTop'):
        if s.get(k): s[k]=sw(s[k])
    s['note']=[sw(x) for x in s['note']];s['end']=[sw(x) for x in s['end']];K=s['cast']={k:dict(v) for k,v in s['cast'].items()}
    for w in'ML': K[w].update(name=C[w]['n'].upper(),vrm=C[w]['look']['body'],look=C[w]['look'],voice=C[w]['k'],gv=C[w]['v'])
    K['N']['gv']=C['N']['v'];return s
if __name__=='__main__':
    import json,sys
    from parse import parse
    rec=[]
    for s in parse(open('hand.txt').read()+'\n'+open('stories.txt').read())[:int(sys.argv[1])]:
        c=cast(s,rec);rec.append(c);apply(s,c);json.dump(s,open(f"stories/{s['id']}.json",'w'));print(s['id'],c['M']['n'],c['M']['key'],'+',c['L']['n'],c['L']['key'])
