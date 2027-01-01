"""Clothes that the script names are the clothes the picture shows.   wear: kay=blue-dress,yellow-bow dad=red-shirt"""
import re
COL=dict(red='#e02f3a',blue='#2f74e0',navy='#23356e',green='#25a35e',yellow='#ffcb2e',orange='#ff8425',purple='#8746d6',pink='#ff74b1',white='#fbf8f0',black='#25242c',brown='#7a4d2c',grey='#8d949c',gold='#e8b52f',teal='#16b3a8',blonde='#e9c56a')
SAME=dict(gray='grey',golden='gold',violet='purple',turquoise='teal',blond='blonde',silver='grey')
G=dict(dress='dress gown',shirt='shirt sweater hoodie jacket coat uniform t-shirt tshirt blouse jersey cardigan vest costume',pants='pants jeans trousers shorts',skirt='skirt',cap='cap hat helmet beanie',hair='hair ponytail curls',shoes='shoes shoe sneakers sneaker boots boot heels',glasses='glasses',scarf='scarf',cape='cape',bow='bow ribbon',suit='suit tuxedo',crown='crown',headphones='headphones',apron='apron')
KIND={w:k for k,v in G.items() for w in v.split()}
PUT=dict(dress=lambda c:dict(top=c,pat='plain',skirt=c,skpat='plain',apron=None,vest=None,coat=None),shirt=lambda c:dict(top=c,pat='plain',vest=None,coat=None),pants=lambda c:dict(leg=c,skirt=0),skirt=lambda c:dict(skirt=c,skpat='plain'),cap=lambda c:dict(hair='cap',hatc=c),hair=lambda c:dict(hairc=c),shoes=lambda c:dict(shoe=c),glasses=lambda c:dict(glasses=c),scarf=lambda c:dict(scarf=c),cape=lambda c:dict(cape=c),bow=lambda c:dict(bow=c),suit=lambda c:dict(top=c,pat='plain',leg=c,skirt=0,vest='#fbf8f0',coat=None),crown=lambda c:dict(crown=c),headphones=lambda c:dict(phones=c),apron=lambda c:dict(apron=c))
# things the engine always draws in one colour
FIX={('yellow','bus'),('green','umbrella'),('red','door'),('green','door'),('red','stool'),('red','stools'),('yellow','ticket'),('yellow','tickets'),('pink','notebook'),('blue','lockers'),('blue','locker'),('red','popcorn'),('purple','machine'),('pink','cotton'),('red','joystick')}
FREE=re.compile(r"\b(black and white|white lies?|red[- ]handed|out of the blue|green light|red light|traffic light|black eye|(?:went|turned|turns|goes|go|going|face) (?:\w+ )?(?:white|red|pale|green|purple|pink|blue|grey|gray)|blue sky|sky (?:is|was|turned) \w+|white as|red as|gold medal|white house|black out|heart of gold|gr[ea]y hairs?)\b",re.I)
W=re.compile(r"\b("+'|'.join([*COL,*SAME])+r")\b",re.I)
def parse(v):
    o={}
    for t in v.split():
        n,_,x=t.partition('=');L=[]
        for g in x.split(','):
            c,_,k=g.partition('-');c=SAME.get(c,c);k=KIND.get(k,k)
            if c not in COL or k not in PUT: raise ValueError(f"wear '{t}': write name=colour-thing, colours {', '.join(COL)}; things {', '.join(PUT)}")
            L.append((c,k))
        o[n]=L
    return o
def look(L,role=''):
    d={}
    for c,k in L: d.update(dict(top=COL[c],leg=COL[c],jacket=COL[c]) if k=='suit' and role in('suit','exec') else PUT[k](COL[c])) # their jacket is a piece of its own
    return d
def said(x):
    """(colour, thing) pairs a sentence names"""
    x=FREE.sub(' ',x);o=[]
    for m in W.finditer(x):
        c=m[1].lower();c=SAME.get(c,c);n=re.findall(r"[a-z']+",x[m.end():].split('.')[0].split(',')[0].lower())[:3];o.append((c,next((KIND[w] for w in n if w in KIND),None),n))
    return o
def problems(J,wear):
    P=[];B=J['beats'];ids=lambda i:{m for d in (B[i]['shots'] if 0<=i<len(B) else []) for m in re.findall(r'(?:^|\s)([a-zA-Z0-9]+)(?=:)',d.split('|')[1] if '|' in d else '')}
    for n in wear:
        if n not in J['cast']: P.append(f"wear: '{n}' is not in cast")
    for i,q in enumerate(B):
        x=' '.join(q['parts'])
        for c,k,n in said(x):
            if k:
                own=[a for a,L in wear.items() if (c,k) in L or k=='shirt' and (c,'suit') in L]
                if not own: P.append(f'"{x[:60]}" says {c} {k}, but nobody wears it. Add a line under cast, like wear: NAME={c}-{k}, for the person who wears it, or drop the colour')
                elif not any(a in ids(j) for a in own for j in(i-1,i,i+1)): P.append(f'"{x[:60]}" says {c} {k}, but {own[0]}, who wears it, is not in the pictures of that line')
            elif not any((c,w) in FIX for w in n) and not('one' in n[:1] and any(c==a for L in wear.values() for a,_ in L)): P.append(f'"{x[:60]}" says {c} {" ".join(n[:1])}, but the picture cannot promise that colour: drop the colour word')
    for h in('say','title','ask'):
        for c,k,n in said(str(J.get(h) or '')):
            if k and not any((c,k) in L for L in wear.values()): P.append(f'{h}: names {c} {k}, but nobody wears it')
    return P
