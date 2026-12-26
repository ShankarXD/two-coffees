"""Little Town: writes the full production package for a story, both parts, as one readable file.
python3 package.py t001    reads town.txt, out/t001a.json, out/t001b.json and (if there) meta/t001.json; writes out/t001.package.md
Stops with an error if a quality score is below 8. No meta file: the creative parts are simple defaults, marked [DEFAULT]."""
import json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;DEF='[DEFAULT, write this by hand in meta/{}.json] '
CRIT=['Opening hook','Curiosity','Story coherence','Emotional engagement','Character consistency','Dialogue quality','Visual potential','Ending payoff','Part 2 continuation potential','Overall quality']

# ---------------------------------------------------------------- how people look (must match ROLE in town/people.js)
BODY="Everyone is a rounded toy-block person: boxy body with soft edges, big rounded-cube head, large brown eyes, brows and mouth painted flat on the face, small ball nose, simple block hands with a thumb, dark shoes."
LOOK=dict(
 kid='a small child, about two thirds of adult height with a slightly bigger head, {skin} skin, {hair} hair under a red cap, white shirt with blue stripes, bare forearms, grey-blue trousers',
 girl='a small girl, about two thirds of adult height with a slightly bigger head, {skin} skin, {hair} pigtails with pink ties, plain mustard-yellow top, purple skirt',
 grandpa='an old man, {skin} skin, bald on top with white hair at the sides and back, thick square white beard and moustache, pale grey brows, brown and tan plaid shirt, dark brown suspenders and trousers',
 grandma='an old woman, {skin} skin, white hair in a high bun with a small red ball in it, round dark-rimmed glasses, deep red blouse with small pink and yellow flowers, dark plum skirt',
 baker='a broad man, {skin} skin, tall puffy white chef hat, {hair} moustache, cream shirt, tan apron with a small pocket, brown trousers',
 teacher='a woman, {skin} skin, {hair} bob haircut, round dark-rimmed glasses, plain dark green top, dark slate skirt',
 dad='a man, {skin} skin, short {hair} hair, red and black plaid shirt, dark blue trousers',
 mom='a woman, {skin} skin, long {hair} hair, teal top with white dots, cream skirt',
 mayor='a broad man, {skin} skin, black top hat with a dark red band, {hair} moustache, dark navy suit, dark red waistcoat over a white shirt, small gold bow tie',
 doctor='a man, {skin} skin, short grey-beige hair, round dark-rimmed glasses, long white coat with a small red badge, grey trousers',
 bride='a young woman, {skin} skin, long {hair} hair with a ring of white, pink and yellow flowers, plain cream wedding dress',
 groom='a young man, {skin} skin, short {hair} hair, navy suit, cream waistcoat over a white shirt, small gold bow tie',
 guard='a man, {skin} skin, {hair} hair under a dark blue cap, plain blue uniform',
 farmer='a man, {skin} skin, {hair} hair under a straw hat with a red band, yellow and brown plaid shirt, brown suspenders, blue trousers',
 man='a man, {skin} skin, {hair} {cut}, {top} {pat} shirt, plain trousers',
 woman='a woman, {skin} skin, {hair} {cut}, {top} {pat} top, simple skirt')
CROWD='townspeople: a mix of toy-block men and women and one small girl, with different skin tones, short, curly, bob, bun and long hair, some caps and straw hats, bright shirts in plain, striped, plaid, dotted and knitted cloth'
NAMES=dict(kid='the boy',girl='the girl',grandpa='the old man',grandma='the old woman',mom='the mother',man='the man',woman='the woman',dad='the dad')
SKIN=['light peach','tan','warm mid-brown','brown','deep brown','fair'];HAIR=['very dark brown','brown','light brown','golden','auburn','black'];CLO=['red','blue','green','mustard','purple','pink','teal','orange','slate'];PAT=['plain','striped','plaid','knitted','dotted']
def rng(s):
    """same number stream as rng() in town/util.js, so skin and hair match the film"""
    s=[(s*7919+13)%2**32]
    def f(): s[0]=(s[0]*1664525+1013904223)%2**32;return ((s[0]>>8)^(s[0]<<3)%2**32)%10**6/1e6
    return f
def hstr(s):
    h=2166136261
    for c in s: h=((h^ord(c))*16777619)%2**32
    return h
def looks(c,cast):
    role=c['role'];r=rng(hstr(role)+c['seed']*97);pick=lambda a:a[int(r()*len(a))];r();d=dict(skin=pick(SKIN));k=cast.get(c.get('like'))
    if k: q=rng(hstr(k['role'])+k['seed']*97);q();d['skin']=SKIN[int(q()*6)]          # name~other in the cast line: same skin as the other
    if role not in('grandpa','grandma','doctor'): d['hair']='grey' if r()<.12 else pick(HAIR)
    if role=='kid': d['hair']='very dark brown'
    if role in('man','woman'): d['cut']=pick(['bob haircut','long hair','hair in a bun','ponytail','curly hair'] if role=='woman' else ['short hair','short hair','curly hair','hair under a cap','hair under a straw hat','side-parted hair']);d['top']=pick(CLO);d['pat']=pick(PAT)
    return LOOK.get(role,LOOK['man']).format(**{**dict(hair='brown',cut='short hair',top='blue',pat='plain'),**d})

# ---------------------------------------------------------------- what the shot words mean (town.js, people.js, world.js)
ACT=dict(stand='standing still',shrug='shrugging, both hands up',watch='looking up',down='standing with the head bowed',laugh='laughing hard, both hands on the belly',laughpoint='laughing and pointing',point='pointing ahead with a straight arm',cheer='jumping with both arms in the air',hammer='hammering, one arm swinging up and down',
 walk='walking',run='running, arms pumping',climb='climbing the stairs step by step',sit='sitting on the ground',sitsad='sitting slumped on the ground, shoulders low',chair='sitting on a wooden chair',hands='leaning forward and reaching out with both hands',bed='lying in bed, propped up on pillows',talk='talking with small hand moves',shout='calling out, hands cupped around the mouth',
 gasp='gasping, both hands to the cheeks',peek='peeking in with both hands on the window ledge',sneak='sneaking on bent knees',carry='walking slowly with {held} in both arms',overhead='walking with {x} held up high',hold='holding {x} close',give='holding out {x} with both arms',stop='holding both arms out in front, as if to stop something',wave='waving',hipshand='standing with hands on hips',cross='standing with arms crossed',
 bell='pulling the bell rope up and down',snap='breaking {x} over one knee',dance='dancing slowly, swaying from side to side',hug='hugging',held='being carried in the arms of {carrier}',kneel='kneeling on one knee',cheerlow='cheering with both arms up',look='looking far away with one hand over the eyes',mix='standing around, some with arms crossed, some with hands on hips, some talking')
FACE=dict(calm='calm (open eyes, straight mouth)',happy='happy (raised brows, warm smile, rosy cheeks)',laugh='laughing (eyes squeezed shut, big open mouth)',angry='angry (brows pulled down, hard frown)',sad='sad (inner brows up, small frown)',cry='crying (half-closed eyes, big blue tears, shaky mouth)',shock='shocked (very wide eyes, brows high, round open mouth)',sleep='asleep (eyes closed, still face)',smirk='smirking (narrow eyes, one-sided smile)',tender='tender (soft eyes, small gentle smile, rosy cheeks)',worry='worried (wide eyes, tilted brows, wobbly mouth)')
THING=dict(hammer='a hammer',plank='a wooden plank',door='a green wooden door',table='a wooden table',desk='a school desk',headboard='a red wooden bed board',board='a yellow and red skateboard',tickets='a fan of yellow tickets',lantern='a glowing lantern',paper='a sheet of paper',ring='a gold ring',flowers='a bunch of red, yellow and pink flowers',umbrella='a red umbrella',letter='a letter',suitcase='a brown suitcase',mix='planks, doors, tables, desks and bed boards')
WHERE=dict(bench='at the workbench by the bottom step',foot='at the foot of the stairs',mud='in the mud under the stairs',heap='beside the pile of broken wood',gate='at the bottom of the hill',lane='on the path',lane2='on the path',bell='under the chapel bell',stand='at the ticket stand',win='outside the bedroom window',room='in the bedroom',roomR='in the bedroom',hill='on the hill',stairs='on the stairs',path='on the path',cafe='by the café',bakery='by the bakery',top='on the top platform',topL='on the top platform',topR='on the top platform',top2='on the top platform')
PLACE=dict(square=('Town square','a round cobblestone town square with plaster and stone cottages, tiled roofs, wooden shutters, market stalls with striped awnings, black lamp posts, a stone fountain and a bell tower; a green hill rises behind the town'),
 hill=('The hill','a grassy green hill above the small town, with a tall handmade wooden staircase on posts and handrails climbing into the sky; soft low-poly trees, cottages below'),
 path=('The path','a narrow dirt path through tall grass from the town to the hill, with lamp posts and cottages behind'),
 room=('Rosa\'s bedroom','a small cosy bedroom: wooden floor and ceiling beams, tan plaster walls, a wooden bed with a colourful patchwork quilt and white pillows, a bedside table with a brass lamp, a wooden chair, a round dark red rug and one square window'),
 beach=('The beach','a quiet sandy beach with a calm blue sea, a line of white foam and a few grey rocks'))
LIGHT=dict(day='bright midday sun, clear blue sky, crisp soft-edged shadows',morning='low golden morning sun, pale warm sky, long soft shadows',sunset='low orange sun from the side, peach and violet sky, long shadows, first windows glowing',sunrise='bright early sun over the sea, clear blue sky with a golden horizon, warm light on faces',dawn='low golden sunrise from behind the hill, pale orange haze, warm light on the edges of faces',night='deep blue moonlight, stars, warm glowing windows and lamps',storm='dark grey-green storm light, low heavy clouds, almost no sun',grey='flat pale light under an overcast sky, muted colours, soft shadows')
ROOMLIGHT=dict(night='warm amber light from the bedside lamp on faces and quilt, dark blue night outside the window, soft deep shadows')
KIND=dict(xcu='extreme close-up of {x}, the face fills the frame',cu='close-up of {x}',mid='waist-up shot of {x}',full='full-body shot of {x}',wide='wide shot around {x}',low='low angle looking up at {x}',high='high angle looking down at {x}',two='two-shot of {x} and {y}, both in frame',over='over the shoulder of {x}, looking toward {y}')
EST=dict(town='high wide view over the whole town square',hill='wide low view from the edge of the square, looking up at the hill and the stairs',hillfar='wide shot from behind the people in the square, with the hill and the stairs far behind them',side='very wide side view of the whole staircase against the sky',stairs='view from the grass by the bottom step, looking up along the stairs',under='low view from under the stairs, looking up at the steps',topview='from above the top of the stairs, looking out over the mountains to the sea',sea='from behind and above the top platform, looking out at the sea',back='distant side view of the top platform, high in the air',window='from outside the bedroom, looking in through the window',inwin='from just inside the window, looking across the room at the bed',bed='from the foot of the bed, looking at the bed',paper='close view straight down at the paper on the bedside table',bell='low view from the ground by the bell tower, looking up at the big bell',beach='wide view along the beach to the sea',photo='close view of the framed photo on the wall',sky='looking up at the open sky',heap='wide view of the pile of broken wood on the grass',gap='close view of the missing step near the top',feet='close view of the first steps at the bottom')
MOVE=[('in','slow push in'),('out','slow pull back'),('left','slow slide left'),('right','slow slide right'),('up','slow rise'),('down','slow drop'),('rise','slow tilt up'),('tilt','slightly tilted frame'),('still','held still'),('shake','short shake')]
SFX=dict(hammer='hammer hits',laugh='crowd laughing',cheer='crowd cheering',rain='rain and wind',thunder='thunder',crash='wood cracking and falling',bell='big bell ringing',step='footsteps',hit='one soft deep hit',pop='small wooden pops',sea='sea waves',crickets='night crickets')
TIME=dict(grey='grey morning',storm='stormy night',sunset='sunset',day='daytime')
MOOD=dict(play='light and teasing: plucked strings, wooden marimba and soft shaker, medium speed',storm='tense and fast: low trembling strings and deep drums',sad='slow and lonely: low strings with a few single piano notes',sneak='careful tiptoe: soft low plucks and a quiet heartbeat drum',tender='warm and gentle: slow rolling piano with soft strings',build='driving and hopeful: quick strings, drums and shaker that climb higher and higher',rise='holding its breath: piano and strings rising step by step, ending in a cymbal swell',warm='the full happy tune: strings, piano and small bells, the loudest and warmest part',end='quiet and settled: soft piano, slowing down to one full, peaceful chord',dread='dark and still: low trembling strings and a slow heartbeat, ending in a rising chord that is cut off')
LONG={'laugh','cheer','rain','sea','crickets'}

# ---------------------------------------------------------------- small helpers
up=lambda s:s[:1].upper()+s[1:]
norm=lambda s:re.sub(r'[^a-z0-9 ]','',s.lower().replace('’',"'")).strip()
clock=lambda t:f'{int(t//60)}:{t%60:04.1f}' if round(t%60,1)<60 else f'{int(t//60)+1}:00.0'
join=lambda a:a[0] if len(a)==1 else ', '.join(a[:-1])+' and '+a[-1] if a else ''
uniq=lambda a:list(dict.fromkeys(a))
def per_shot(a):
    """one text per shot -> say it once if it never changes, else name the shots"""
    g={}
    for i,x in enumerate(a,1):
        if x: g.setdefault(x,[]).append(str(i))
    if len(g)==1 and len(next(iter(g.values())))==len(a): return up(next(iter(g)))+'.'
    return ' '.join(f"Shot{'s' if len(n)>1 else ''} {join(n)}: {x}." for x,n in g.items())
def parse_shot(s,i):
    """same reading of a shot line as town.js"""
    a,b,c=[q.strip() for q in (s['do']+'||').split('|')[:3]];pl,tm,*cm=a.split();cam=dict(k='mid',who=None,a=None,d=1,e=0,s=0,mv='')
    for q in cm:
        m=re.match(r'^(xcu|cu|mid|full|wide|low|high|over|two|est)(?:[@:](.+))?$',q)
        if m: cam['k'],cam['who']=m[1],m[2];continue
        m=re.match(r'^([adefs])(-?[\d.]+)$',q)
        if m: cam[m[1]]=float(m[2])
        else: cam['mv']+=' '+q
    who=[]
    for q in b.split():
        m=re.match(r'^([a-zA-Z0-9]+)(?::([a-z]+))?(?::([a-z]+))?(?:@([\w.,-]+))?(?:\+(\w+))?(?:>(\w+))?(!)?$',q)
        if not m: raise SystemExit(f'cannot read "{q}" in shot {i}: {s["do"]}')
        who.append(dict(id=m[1],act=m[2] or 'stand',ex=m[3] or 'calm',at=m[4],hold=m[5],face=m[6],say=bool(m[7])))
    fx={k:(v or True) for k,_,v in (q.partition('=') for q in c.split())}
    return dict(s,pl=pl,tm=tm,cam=cam,who=who,fx=fx,i=i)

class Part:
    def __init__(p,J,meta):
        p.J=J;p.meta=meta;p.n=J.get('part');p.key=J['id'][-1] if p.n else 'a';p.m=meta.get('parts',{}).get(p.key,{});p.warn=[]
        p.things={**THING,**meta.get('things',{})}
        S=[parse_shot(s,i) for i,s in enumerate(J['shots'])];p.shots=S;p.scenes=[];k=0
        for l in J['lines']:                                      # a scene = the shots that share one narration line
            g,t=[],''
            while k<len(S) and norm(t)!=norm(l['t']): t=(t+' '+S[k]['say']).strip();g.append(S[k]);k+=1
            p.scenes.append(dict(text=l['t'],shots=g,t0=g[0]['t0'],t1=g[-1]['t1']))
        W=J['words'];p.caps=[];i=0                                # same word grouping as the captions in town.js
        while i<len(W):
            a,s,_=W[i]
            while i+1<len(W) and W[i+1][1]-s<.2 and len(a+W[i+1][0])<11: i+=1;a+=' '+W[i][0]
            p.caps.append((re.sub(r'[.,;:]+$','',re.sub(r'[“”"]','',a)),s));i+=1
        for s in S:
            for k,t in [(s['pl'],PLACE),(s['tm'],LIGHT)]+[(w['act'],ACT) for w in s['who']]+[(w['ex'],FACE) for w in s['who']]+[(w['hold'],p.things) for w in s['who'] if w['hold']]+([(s['cam']['who'],EST)] if s['cam']['k']=='est' else []):
                if k not in t: p.warn.append(f'no plain-English text for "{k}" in package.py')
            for w in s['who']:
                if w['id']!='crowd' and J['cast'].get(w['id'],{}).get('role') not in LOOK: p.warn.append(f'no appearance text for "{w["id"]}" in package.py')
        p.warn=uniq(p.warn);p.end=S[-1]['t1'];last=None
        for q in p.scenes:                                        # spoken lines: the shot's "!" marks who moves the mouth
            q['quotes']=re.findall(r'["“]([^"”]+)["”]',q['text']);q['narr']=re.sub(r'\s+',' ',re.sub(r'["“][^"”]+["”]','',q['text'])).strip()
            sp=next((w['id'] for s in q['shots'] for w in s['who'] if w['say'] and (w['id']!='kid' or 'I ' in q['narr'])),None)
            q['by']=meta.get('speakers',{}).get(q['text']) or sp or last
            if q['quotes']: last=q['by']
    def name(p,i):
        if i=='crowd': return 'the townspeople'
        n=p.meta.get('names',{}).get(i);r=p.J['cast'].get(i,{}).get('role',i)
        if n: return n
        if i in LOOK or i in('old','boy'): return NAMES.get(r,'the '+r)   # a plain role word; anything else is a first name
        return i.capitalize()
    def crowd(p,s): return int(s['fx'].get('n',13))
    def action(p,s,w):
        many=w['id']=='crowd';x=p.things.get(w['hold'],w['hold']) if w['hold'] else 'something';by=lambda act,d:next((p.name(v['id']) for v in s['who'] if v['act']==act),d)
        a=ACT.get(w['act'],w['act'])
        if w['act']=='hands' and s['pl']=='room': a='sitting on the wooden chair by the bed, '+a
        if w['act']=='chair' and s['pl']=='room': a+=' by the bed'
        if w['act']=='hold' and not w['hold']: a='standing with both hands in front of the chest'
        slot='{x}' in a;a=a.format(x=x,held=by('held','someone'),carrier=by('carry','someone'))
        if w['hold'] and not slot and w['act'] not in('hammer','bell'): a+=(', with ' if w['act'] in('walk','run','sneak','climb') else ', holding ')+x
        at=w['at'] or '';place='on the stairs' if at.startswith('step') and w['act']!='climb' else WHERE.get(at,'')
        f=w['face'];tops=at.startswith('top')
        if f in p.J['cast']: a+=(' with ' if w['act'] in('dance','hug') and f in[v['id'] for v in s['who']] else ', turned to ')+p.name(f)
        elif f=='hill': a+=', looking out at the sea' if tops else ', facing the hill'
        elif f=='town': a+=', heading back to town' if w['act'] in('run','walk') else ', facing the town'
        a=re.sub(r'^hugging with','hugging',re.sub(r'^dancing slowly, swaying from side to side with (.+)$',r'dancing slowly with \1, swaying from side to side',a))
        t=f"{'about '+str(p.crowd(s))+' townspeople are' if many else p.name(w['id'])+' is'} {a}";t=up(place+', '+t if place else t)
        return t+('; the mouth moves with the words' if w['say'] else '')
    def world(p,s):
        """what the place itself does: stairs, weather, light effects"""
        f=s['fx'];o=[];sees=s['pl']=='hill' or s['cam'].get('who')=='hillfar' or str(s['cam']['who']).endswith('>hill')
        if 'stairs' in f and sees:
            n=int(f['stairs']);to=int(f.get('to',n))
            if to>n: o.append(f'new steps drop into place one after another, from about step {n} up to about step {to}')
            elif 'fall' in f: o.append(f"the staircase breaks: everything above about step {f['fall']} comes loose and falls")
            elif n>=65: o.append('the staircase is finished, 66 steps up to a small railed platform in the sky')
            elif n<=12: o.append(f'the staircase is only {n} steps high')
            elif 'heap' in f or n<=24: o.append(f'only the lower {n} steps of the staircase still stand')
            else: o.append(f'the staircase stops in the open air after {n} steps, with nothing at the end')
            if 'found' in f: o.append(f"all steps above step {f['found']} are made from painted doors, desk tops and coloured boards")
        if 'board' in f and 'gap' not in f and sees: o.append(f"one step near the top is {p.things['board']}")
        if f.get('gap')=='fill': o.append(f"{p.things['board'] if 'board' in f else 'the last step'} drops into the gap and completes the stairs")
        elif 'gap' in f: o.append('one step near the top is missing')
        for k,t in dict(heap='a pile of broken planks lies on the grass',rain='heavy slanting rain',lightning='a white lightning flash at the start',confetti='coloured paper confetti falls',fireflies='small golden fireflies drift by',lamps='warm work lamps glow',bell='the big bronze bell swings',booth='a wooden ticket stand with a dark red sign: "SEE HIM FALL, TICKETS $2"',flashback='a warm amber tint, like an old memory',dark='the picture slowly fades to dark').items():
            if k in f and not(k=='heap' and s['pl']!='hill'): o.append(t)
        if s['cam']['who']=='paper' and p.J.get('note'): o.append('the paper has a red cross and reads "'+' / '.join(p.J['note'])+'"')
        return o
    def camera(p,s):
        c=s['cam'];w=c['who'] or (s['who'][0]['id'] if s['who'] else 'crowd');mv=[t for k,t in MOVE if k in c['mv'].split()] or ['very slow drift forward']
        if c['k']=='est': t=EST.get(w,w)
        else:
            a,_,b=w.partition('>');far=dict(hill='the hill and the stairs',sky='the open sky',sea='the sea')
            t=KIND[c['k']].format(x=p.name(a),y=far.get(b) or (p.name(b) if b in p.J['cast'] else 'the other person'))
            if c['k']!='over':
                g=c['a'] if c['a'] is not None else(26 if s['i']%2 else -24);side='left' if g>0 else 'right';t+=', almost straight on' if abs(g)<=12 else f', three-quarter view from the {side} side of the face' if abs(g)<55 else f', side view from the {side}' if abs(g)<115 else ', seen from behind'
            if c['e']<=-.15: t+=', camera a little below eye level'
            if c['d']>=1.25: t+=', with extra space around'
        return t+'; '+', '.join(mv)+('; short shake at the start' if c['s'] else '')
    def compose(p,s):
        k=s['cam']['k'];w=s['cam']['who']
        if k=='est': return dict(paper='the paper sits in the middle of the frame, large enough to read',gap='the gap sits in the middle, sky behind it',window='the window frame makes a picture inside the picture',hillfar='people low in the frame, the staircase tall above them',sea='the couple or platform low, the wide sea and sky above').get(w,'deep picture with clear foreground, middle and background; the main shape rises through the tall frame')
        return dict(xcu='eyes on the upper third, nothing else to look at',cu='face in the upper middle, soft simple background',mid='head on the upper third, hands and props visible',full='whole body in the middle, feet inside the frame, room above the head',low='the figure looms tall against the sky or roofs',high='the figure looks small in the wide ground',wide='small figures in a big place',two='both faces on the upper third, turned to each other, a clear gap between them',over='dark shoulder at one edge, the target sharp in the open side')[k]
    def light(p,s): return ROOMLIGHT.get(s['tm'],'soft '+LIGHT.get(s['tm'],s['tm'])+' coming through the window') if s['pl']=='room' else LIGHT.get(s['tm'],s['tm'])
    def sounds(p,a,b):
        g={}
        for t,k,v in p.J.get('sfx',[]):
            if a-.001<=t<b-.001: g.setdefault(k,[]).append((t,v))
        o=[]
        for k,v in g.items():
            n=SFX.get(k,k)
            if k in LONG: o.append(f'{n}, {clock(v[0][0])} to {clock(max(t+d for t,d in v))}')
            else: o.append(f'{n}, '+(f'at {clock(v[0][0])}' if len(v)==1 else f'{len(v)} times from {clock(v[0][0])}'))
        return o
    def subs(p,a,b): return [c for c,s in p.caps if a-.001<=s<b-.001]
    def style(p,i,t):                                             # same rule as tvoice.py
        return 'bright' if i<2 else 'soft' if re.search(r'cried|sorry|days|Rosa|gone|word|eyes|late|know|danced',t) else 'quick'
    def cues(p):
        try:                                                      # what tscore.py really plays, section by section
            import tscore
            say=lambda t:min(p.shots,key=lambda s:abs(s['t0']-t))['say']
            return [(a,say(a),MOOD.get(m,m)) for a,_,m in tscore.sections(p.J,p.J['dur'])],0
        except Exception as e: p.warn.append(f'could not read the real music plan from tscore.py ({type(e).__name__}), using a guess')
        o=[]
        for q in p.scenes:
            F={k for s in q['shots'] for k in s['fx']};X={w['ex'] for s in q['shots'] for w in s['who']};A={w['act'] for s in q['shots'] for w in s['who']}
            d='low tense strings under the rain' if 'rain' in F else 'warm slow waltz' if 'flashback' in F or 'dance' in A else 'slow quiet piano' if 'cry' in X else 'driving drums and strings' if A&{'overhead','run','bell'} else 'light teasing plucked strings' if A&{'laugh','laughpoint'} else 'hopeful strings, slowly rising' if q['shots'][0]['tm']=='dawn' else 'soft thoughtful piano' if X&{'sad','worry'} else 'soft warm guitar'
            if not o or o[-1][2]!=d: o.append((q['t0'],q['shots'][0]['say'],d))
        return o,1

# ---------------------------------------------------------------- reading the files
def load(idn):
    idn=re.sub(r'(?<=\d)[ab]$','',idn);f=HERE/'meta'/f'{idn}.json';meta=json.loads(f.read_text()) if f.exists() else {};txt=(HERE/'town.txt').read_text()
    ids=re.findall(rf'^#({re.escape(idn)}[ab]?)\|',txt,re.M)
    if not ids: raise SystemExit(f'{idn} is not in town.txt')
    P=[]
    for i in ids:
        j=HERE/'out'/f'{i}.json'
        if not j.exists(): raise SystemExit(f'out/{i}.json is missing. Run: python3 tvoice.py {i}')
        p=Part(json.loads(j.read_text()),meta);block=next(b for b in re.split(r'\n(?=#)','\n'+txt) if b.strip().startswith(f'#{i}|'));p.src=block
        want=[l.strip()[1:].strip() for l in block.split('\n') if l.strip().startswith('>')];say=norm(' '.join(re.sub(r' / ',' ',l.strip()[2:]) for l in block.split('\n') if l.strip().startswith('N ')))
        if want!=[s['do'] for s in p.shots] or say!=norm(' '.join(q['text'] for q in p.scenes)): p.warn.append(f'out/{i}.json is older than town.txt. Run: python3 tvoice.py {i}')
        P.append(p)
    return idn,meta,P
def scores(meta,P):
    """[(name, score or None, reason, fix)]. "unless" holds a lower score for as long as the named words are still in town.txt"""
    src='\n'.join(p.src for p in P);o=[]
    for c in CRIT:
        s=meta.get('scores',{}).get(c)
        if not s: o.append((c,None,'not scored yet',''));continue
        u=s.get('unless');s={**s,**u} if u and u['find'] in src else s;o.append((c,s['score'],s['why'],s.get('fix','')))
    return o
def publishing(p,idn):
    m=p.m;T=p.J['title'].capitalize();two=p.n is not None;d=DEF.format(idn);r={}
    r['title']=m.get('title') or d+T+(f' (Part {p.n})' if two else '');q=m.get('question') or d+'What would you have done?'
    link={1:'Part 2 is next on this page.',2:'Part 1: {PART_1_LINK}'}.get(p.n);r['link']=link
    r['caption']='\n\n'.join(x for x in[m.get('caption') or d+p.scenes[0]['text'],link,q] if x)
    r['tags']=m.get('hashtags') or ['#animatedstory','#shortstory','#storytime'];r['tagdef']=not m.get('hashtags');return r
def problems(idn,meta,P):
    e=[f'{c} scored {s}: {w}'+(f' FIX: {f}' if f else '') for c,s,w,f in scores(meta,P) if s is not None and s<8]
    for p in P:
        r=publishing(p,idn);w=f'Part {p.n}: ' if p.n else ''
        if len(r['tags'])>5: e.append(w+'more than 5 hashtags')
        if not r['caption'].rstrip().endswith('?'): e.append(w+'the caption must end with a question')
        if re.search(r'\b(share this|please share|share if|tag (a|your|someone)|follow (for|us|me)|like and)\b',r['caption'],re.I): e.append(w+'the caption begs for shares, tags or follows')
        if p.m.get('hooks') and len(p.m['hooks'])!=5: e.append(w+'there must be exactly five hooks')
    return e

# ---------------------------------------------------------------- the document
def build(idn):
    idn,meta,P=load(idn);d=DEF.format(idn);o=[];A=o.append;two=len(P)>1
    head=lambda p:f'Part {p.n}' if p.n else 'Full story'
    music=[p.cues() for p in P];bad=problems(idn,meta,P);warn=[w for p in P for w in p.warn]
    A(f"# Production package: {idn}\n")
    A('**Status: '+('REWRITE NEEDED before publishing. See section H.**' if bad else 'NOT SCORED YET. See section H.**' if any(s is None for _,s,_,_ in scores(meta,P)) else 'passed quality control.**'))
    for w in warn: A(f'\n**Check:** {w}')
    # A
    cast={}
    for p in P:
        for k,c in p.J['cast'].items():
            if any(w['id']==k for s in p.shots for w in s['who']): cast.setdefault(k,(p,c))
    A('\n## A. STORY METADATA\n');A(f'- **Story ID:** {idn}'+(f" ({', '.join(p.J['id'] for p in P)})" if two else ''))
    A('- **Story title:** '+(meta.get('title') or ' / '.join(p.J['title'] for p in P)));
    for p in P if two else []: A(f"- **{head(p)} title:** {p.J['title']}")
    A('- **Format:** '+(meta.get('format') or f"{'Two-part' if two else 'One-part'} narrated 3D cartoon Reel, vertical 9:16, 1080 x 1920, 60 frames per second"))
    A('- **Category:** '+(meta.get('category') or d+'Love and relationships'));A('- **Main lesson:** '+(meta.get('lesson') or d+'Look closer before you judge someone.'))
    A('- **Target duration:** 50 to 60 seconds'+(' per part' if two else '')+'. Now: '+', '.join(f"{head(p)} {p.J['dur']:.1f} s"+('' if 50<=p.J['dur']<=60 else ' (outside the target)') for p in P))
    A('- **Emotional tone:** '+(meta.get('tone') or d+'Curious at first, then sad, then warm.'));A('- **Characters:**')
    for k,(p,c) in cast.items(): A(f"  - {up(p.name(k))}: {looks(c,p.J['cast'])}.")
    if any(w['id']=='crowd' for p in P for s in p.shots for w in s['who']): A(f'  - The {CROWD}.')
    # B
    A('\n## B. HOOK OPTIONS')
    for p in P:
        h=p.m.get('hooks');k=p.m.get('pick',1);A(f'\n### {head(p)}\n');first=p.scenes[0]['text']
        if not h: k=1;A(d.strip()+'\n');h=[first,f"{p.J['title'].capitalize()}. This is why.",p.scenes[min(1,len(p.scenes)-1)]['text'],'Nobody in town knew the real reason.','I saw it with my own eyes, and I still think about it.']
        for i,x in enumerate(h,1): A(f"{i}. {x}{'  **<- strongest**' if i==k else ''}")
        A(f"\n**Selected:** hook {k}. {p.m.get('why') or d+'It is the line already recorded, and it names the main problem at once.'}")
        if norm(h[k-1])!=norm(first): A(f'\n**Note:** the recorded script still opens with "{first}". Change the first line in town.txt to use this hook.')
    # C
    A('\n## C. COMPLETE SCRIPT\n\nA scene is one line of narration. Every shot inside it starts on a hard cut, on the words shown.')
    for p in P:
        A(f"\n### {head(p)}: {p.J['title']}")
        for n,q in enumerate(p.scenes,1):
            A(f"\n#### Scene {n} | {clock(q['t0'])} to {clock(q['t1'])}\n")
            A('- **Narration:** '+(q['narr'] or 'none, this line is all dialogue'))
            A('- **Dialogue:** '+(' '.join(f'{up(p.name(q["by"])) if q["by"] else "Unknown speaker"}: "{x}"' for x in q['quotes'])+' (spoken by the narrator, softly in character)' if q['quotes'] else 'none'))
            for i,s in enumerate(q['shots'],1):
                A(f"- **Shot {i}** ({clock(s['t0'])} to {clock(s['t1'])}) on: {s['say']}")
                A(f"  - Place: {PLACE.get(s['pl'],(s['pl'],))[0] if s['pl']!='room' else meta.get('room','The bedroom')}, {TIME.get(s['tm'],s['tm'])}")
                A('  - Action: '+'. '.join(up(x) for x in[p.action(s,w) for w in s['who']]+p.world(s) or ['No people. The place holds the shot'])+'.')
                A('  - Expression: '+('; '.join(f"{p.name(w['id'])} {FACE.get(w['ex'],w['ex'])}" for w in s['who']) or 'no faces in this shot'))
                A(f"  - Camera: {p.camera(s)}")
            A('- **Sound:** '+('; '.join(p.sounds(q['t0'],q['t1'])) or 'voice and music only'))
            A('- **Subtitles:** '+' | '.join(p.subs(q['t0'],q['t1'])))
        if p.n==1: A(f"\n#### End card | {clock(p.end)} to {clock(p.J['dur'])}\n\n- The last picture darkens. Big yellow text: PART 2. White line under it: {p.J.get('next','is next on this page')}.")
    # D
    A('\n## D. AI ANIMATION PROMPTS\n\nOne prompt per scene. Each one stands alone, so the full look is repeated on purpose.')
    for p in P:
        A(f'\n### {head(p)}')
        for n,q in enumerate(p.scenes,1):
            S=q['shots'];ids=uniq(w['id'] for s in S for w in s['who']);room=meta.get('room','The bedroom');pr=p.scenes[n-2] if n>1 else None
            A(f"\n#### Prompt for Scene {n} ({q['t1']-q['t0']:.1f} s, {len(S)} shot{'s' if len(S)>1 else ''})\n")
            A('- **Style:** warm 3D animated toy town, original design, smooth matte wood and cloth textures, soft film light.'+(f' {BODY}' if ids else ''))
            A('- **Character appearance:** '+(' '.join(f"{up(p.name(i))}: {looks(p.J['cast'][i],p.J['cast'])}." if i!='crowd' else f'The {CROWD}.' for i in ids) or 'no people in this scene.'))
            A('- **Environment:** '+per_shot([PLACE.get(s['pl'],('',s['pl']))[1]+''.join('; '+x for x in p.world(s)) for s in S]))
            A('- **Lighting:** '+per_shot([p.light(s) for s in S]))
            A('- **Character movement:** '+per_shot(['. '.join(p.action(s,w) for w in s['who']) or 'no people, only the place moves gently (clouds, grass, light)' for s in S]))
            A('- **Camera movement:** '+per_shot([p.camera(s) for s in S]))
            A('- **Facial expressions:** '+(' '.join(f"{up(p.name(i))}: "+', then '.join(uniq(FACE.get(w['ex'],w['ex']) for s in S for w in s['who'] if w['id']==i))+'.' for i in ids) or 'none.'))
            c=[f"Follows Scene {n-1} ({(PLACE.get(pr['shots'][-1]['pl'],('',))[0] if pr['shots'][-1]['pl']!='room' else room)}, {TIME.get(pr['shots'][-1]['tm'],pr['shots'][-1]['tm'])})." if pr else 'Opens the film.' if p.n!=2 else 'Opens Part 2 and continues straight from the end of Part 1.']
            if ids: c.append('Clothes, colours, body size and hair stay exactly as described in every shot.')
            if any(s['pl']=='hill' for s in S): c.append('Same hill, same side of the staircase, same step count as described.')
            if len(S)>1: c.append('Light and weather do not change between shots with the same description.')
            A('- **Visual continuity:** '+' '.join(c));A('- **Cinematic composition:** '+per_shot([p.compose(s) for s in S]))
            A('- **Framing:** vertical 9:16, 1080 x 1920. Keep faces and key objects above the lower third; leave the band around 68% of the height calm for subtitles. No subtitles, logos or watermarks in the picture.')
    # E
    A('\n## E. AUDIO\n');A('- **Voice assignment:** one narrator speaks everything, including the quoted lines. Main voice: Gemini "Puck". Backup if Gemini is not available: Kokoro "am_puck".')
    A('- **Audio file now:** '+', '.join(f"{head(p)} uses {'Gemini' if p.J.get('voiced')=='gemini' else 'the Kokoro backup'}" for p in P)+'.')
    A('- **Voice characteristics:** '+(meta.get('voice') or 'a young storyteller telling a true story from their own town. American English, natural, fast, warm, full of feeling. Never like an announcer. Only short pauses.'))
    A('- **Dialogue delivery:**')
    T=dict(bright='Bright and quick, like sharing a secret',quick='Quick and alive, like telling a friend',soft='Soft, slower, close to tears')
    for p in P:
        g={}
        for i,q in enumerate(p.scenes): g.setdefault(p.style(i,q['text']),[]).append(str(i+1))
        A(f'  - {head(p)} narration: '+'; '.join(f'{T[k]}: scene{"s" if len(v)>1 else ""} {join(v)}' for k,v in g.items())+'.')
        for i,q in enumerate(p.scenes,1):
            for x in q['quotes']:
                ex=next((w['ex'] for s in q['shots'] for w in s['who'] if w['id']==q['by'] and w['say']),'calm');A(f"  - {head(p)}, scene {i}, {p.name(q['by']) if q['by'] else 'unknown speaker'}: \"{x}\" {meta.get('delivery',{}).get(x) or 'Keep the narrator voice; feeling: '+FACE.get(ex,ex).split(' (')[0]+'.'}")
    A('- **Background music direction:** '+(meta.get('music') or 'Original instrumental score made by our own engine (tscore.py). One simple tune: light and plucked when the town is playful, full and warm when things turn good. It always drops under the voice and changes on a cut.'))
    A('- **Sound effects:**')
    for p in P: A(f'  - {head(p)}: '+'; '.join(uniq(SFX.get(k,k) for _,k,_ in p.J.get('sfx',[])))+'. A soft whoosh leads into some cuts. Exact times are in section C.')
    A('- **Music transitions:**')
    for p,(c,dflt) in zip(P,music):
        if dflt: A(f'  - {head(p)}: [GUESS] made from the pictures, not from the real score:')
        for t,at,do in c: A(f"  - {head(p)}, {clock(t)}"+(f' on "{at.strip(chr(34))}"' if t else '')+f': {do}.')
    # F
    A('\n## F. EDITING PLAN')
    for p in P:
        L=[s['t1']-s['t0'] for s in p.shots];a=sum(L)/len(L);lo,hi=min(p.shots,key=lambda s:s['t1']-s['t0']),max(p.shots,key=lambda s:s['t1']-s['t0']);W=p.J['words'];e3=sum(0<s['t0']<=3 for s in p.shots)
        A(f'\n### {head(p)}\n');A(f"- **Scene transitions:** hard cuts only, {len(L)-1} of them. No fades or wipes. Each cut lands just before the first word of its phrase.")
        A('- **Subtitle placement:** one word at a time (two very short words may share a beat), centred, about 68% down the frame. Heavy white letters with a dark outline; words ending in ! or ? are yellow.')
        A(f'- **Subtitle timing:** each word pops in as it is spoken and stays until the next one, never longer than 1.2 s. {len(p.caps)} subtitle beats for {len(W)} words.')
        A(f"- **Visual pacing:** {len(L)} shots, {a:.2f} s on average. Shortest {min(L):.1f} s (\"{lo['say'].strip(chr(34))}\"), longest {max(L):.1f} s (\"{hi['say'].strip(chr(34))}\"). Speech is about {len(W)/p.end*60:.0f} words a minute.")
        A(f"- **Hook emphasis:** voice, sound and movement start on the first frame, no intro. {'One cut' if e3==1 else str(e3)+' cuts'} in the first 3 seconds."+(f' A small yellow PART {p.n} label shows for 2.6 s, then fades.' if p.n else '')+(f" {p.m['hook_edit']}" if p.m.get('hook_edit') else ''))
        A('- **Ending treatment:** '+(p.m.get('ending') or (f"stop on the open question, then darken the picture and show PART 2 for {p.J['dur']-p.end:.1f} s." if p.n==1 else 'hold the last picture while the music ends. No end card, no outro.')))
    # G
    A('\n## G. FACEBOOK PUBLISHING PACKAGE')
    for p in P:
        r=publishing(p,idn);f=p.shots[0];c=p.J.get('cover');A(f'\n### {head(p)}\n')
        A(f"- **Reel title:** {r['title']}");A('- **Caption:**\n\n'+'\n'.join('  > '+l if l else '  >' for l in r['caption'].split('\n'))+'\n')
        A('- **Hashtags:** '+(d if r['tagdef'] else '')+' '.join(r['tags']));A(f"- **Part number:** {f'{p.n} of 2' if p.n else 'complete story, one part'}");A(f"- **Story ID:** {p.J['id']}")
        if c:
            s=p.shots[c['shot']];A(f"- **Cover text:** {' / '.join(c['text'])}"+(f' (plus a yellow PART {p.n} label)' if p.n else ''));A(f"- **Cover picture:** {up(p.camera(s).split(';')[0])}. "+'. '.join(up(x) for x in[p.action(s,w) for w in s['who']]+p.world(s))+'.')
        A(f"- **First frame:** {up(p.camera(f).split(';')[0])}, {TIME.get(f['tm'],f['tm'])}. "+'. '.join(up(x) for x in[p.action(f,w) for w in f['who']]+p.world(f))+f'. First subtitle: "{p.caps[0][0]}".')
        if p.n==1: A(f"- **Part 2 linking caption:** {r['link']}")
        if p.n==2: A(f"- **Part 1 linking caption:** {r['link']} (replace the placeholder with the real Part 1 Reel link)")
    # H
    A('\n## H. QUALITY CONTROL\n\n| Check | Score | Reason |\n|---|---|---|')
    for c,s,w,f in scores(meta,P): A(f"| {c} | {'-' if s is None else s} | {w} |")
    if bad: A('\n**Rewrite needed:**\n');o.extend(f'- {b}' for b in bad)
    elif not meta.get('scores'): A(f'\n{d}Nobody has scored this story yet, so it has not passed quality control.')
    else: A('\nNo score is below 8. The story can be published.')
    return '\n'.join(o)+'\n'
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit(__doc__)
    idn,meta,P=load(sys.argv[1]);f=HERE/'out'/f'{idn}.package.md';f.write_text(build(idn));[p.cues() for p in P];print('wrote',f)
    for w in uniq(w for p in P for w in p.warn): print('check:',w,file=sys.stderr)
    if not meta.get('scores'): print(f'check: no scores in meta/{idn}.json, quality control not done',file=sys.stderr)
    e=problems(idn,meta,P)
    if e: raise SystemExit('REWRITE NEEDED\n'+'\n'.join('- '+x for x in e))
