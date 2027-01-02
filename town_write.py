"""Writes new two-part "Little Town" stories for town_bank.txt with the free Gemini API: idea, narration, shots, check, repair, judge, compare.
python3 town_write.py --keep 20 --max 4 --minutes 100      the key comes from GEMINI_API_KEY and is never printed"""
import json,re,sys,time,random,urllib.request,urllib.error,os,argparse,math,glob
import jury
D=os.path.dirname(os.path.abspath(__file__));os.chdir(D);sys.path.insert(0,D)
import tvoice,town_check as TC,learn
KEY=os.environ.get('GEMINI_API_KEY','').strip();G='https://generativelanguage.googleapis.com/v1beta';BANK='town_bank.txt';NOTE='town_writer.json'
MODELS=[];REST={};PLAIN=set();END=[float('inf')];CALLS=[0]
class Quota(Exception): pass
class Bad(Exception): pass
safe=lambda s:str(s).replace(KEY,'***') if KEY else str(s)
def http(u,d=None):
    r=urllib.request.Request(u,json.dumps(d).encode() if d else None,{'Content-Type':'application/json','x-goog-api-key':KEY});return json.load(urllib.request.urlopen(r,timeout=300))
def badkey(code,b): return code in(400,401,403) and re.search(r'api[ _]key|unauthenticated|permission_denied',b,re.I)
def models():
    """Newest full-size Flash model first, then older ones, so a retired model never stops the writer."""
    if not MODELS:
        try: L=http(G+'/models?pageSize=300')['models']
        except urllib.error.HTTPError as e:
            if badkey(e.code,e.read().decode('utf8','replace')): raise SystemExit('Google did not accept the Gemini key. Run the connect tool again.')
            raise Quota(f'no list of models ({e.code})')
        except (OSError,ValueError,KeyError) as e: raise Quota('no list of models: '+safe(repr(e))[:80])
        for m in L:
            z=re.fullmatch(r'models/gemini-(\d+(?:\.\d+)?)-flash(-preview)?(-lite)?(?:-preview)?',m['name'])
            if z and 'generateContent' in m.get('supportedGenerationMethods',[]): MODELS.append((bool(z[3]),-float(z[1]),bool(z[2]),m['name']))
        MODELS.sort();MODELS[:]=[m for m in MODELS if not m[0]] or MODELS;MODELS.extend((False,0,False,m['name']) for m in L if m['name'] in('models/gemma-4-31b-it','models/gemini-4-helium'));print('models:',[m[-1][7:] for m in MODELS],flush=True)
        if not MODELS: raise Quota('no Flash model is offered')
    return [m[-1] for m in MODELS]
def ask(p,temp=.9,fmt=None,pics=()):
    if fmt: p+='\n\nAnswer only with JSON that follows this schema: '+json.dumps(fmt)
    for go in range(5):
        for m in models():
            if time.time()>END[0]: raise Quota('the time for this run is over')
            if REST.get(m,0)>time.time(): continue
            try:
                CALLS[0]+=1;r=http(f'{G}/{m}:generateContent',dict(contents=[dict(role='user',parts=[dict(text=p),*pics])],generationConfig=dict(temperature=temp,maxOutputTokens=30000 if 'gemma' in m else 48000,**({} if 'gemma' in m else dict(responseMimeType='application/json',**(dict(responseJsonSchema=fmt) if m not in PLAIN else {})) if fmt else {}))))
                t=''.join(q.get('text','') for q in r['candidates'][0]['content'].get('parts',[]) if not q.get('thought'))
                if t.strip(): time.sleep(8);return t
                print('  ',m,'empty answer',flush=True)
            except urllib.error.HTTPError as e:
                b=e.read().decode('utf8','replace');print('  ',m,e.code,safe(b).replace('\n',' ')[:120],flush=True)
                if badkey(e.code,b): raise SystemExit('Google did not accept the Gemini key. Run the connect tool again.')
                if e.code==400 and fmt and m not in PLAIN: PLAIN.add(m);continue
                # a used-up day does not come back in this run, a used-up minute does
                REST[m]=time.time()+(9e9 if e.code==429 and re.search('PerDay|per day',b) else 240 if e.code in(429,500,502,503,504) else 9e9)
            except (KeyError,IndexError): print('  ',m,'empty answer',flush=True)
            except (OSError,ValueError) as e: print('  ',m,'no answer:',safe(repr(e))[:80],flush=True);REST[m]=time.time()+240
        w=max(10,min((REST.get(m,0) for m in models()),default=0)-time.time())
        if w>900 or time.time()+w>END[0]: raise Quota('the free limit is used up for now')
        if go<4: time.sleep(w+2)
    raise Quota('every model is busy')
def js(t):
    t=re.sub(r'^\s*```\w*\s*|\s*```\s*$','',t)
    try: j=json.loads(t[t.index('{'):t.rindex('}')+1])
    except ValueError as e: raise Bad('the answer was not JSON') from e
    if not isinstance(j,dict): raise Bad('the answer was not a JSON object')
    return j
# ---- what is there already
def ident(b): return b[1:].split('|')[0].strip()
def pairs(f=None): B={ident(b):b for b in tvoice.blocks(f) if b.startswith('#t')};return [(B[k],B[k[:-1]+'b']) for k in B if k[-1]=='a' and k[:-1]+'b' in B]
def used(): return set(json.load(open('state.json')).get('used',[])) if os.path.exists('state.json') else set()
def waiting(): U=used();return sum(ident(a) not in U and ident(b) not in U for a,b in pairs())
def spoken(b): return '\n'.join(l[2:] for l in b.split('\n') if l.startswith('N '))
def head(b,k): return next((l.split(':',1)[1].strip() for l in b.split('\n') if l.startswith(k+':')),'')
title=lambda b:b.split('\n')[0].split('|')[1].strip()
words=lambda t:re.findall(r"[a-z]+(?:'[a-z]+)?",t.lower())
def grams(t,n=6): w=words(t);return {tuple(w[i:i+n]) for i in range(len(w)-n+1)}
STOP=set("a an the and or but so then when while if of to in on at for from with without into up down out over under off by as is was were be been are am do did does had has have he she they we i you it his her their my our your him them me us its this that these those there here not no never nobody every everyone all one two just only now still again said says asked told what why who how where because day night years year town whole my's i'm don't didn't couldn't it's he's she's can't wasn't than too very could would will about after before back came went go come got".split())
def bag(t):
    d={}
    for w in words(t):
        if w not in STOP and len(w)>2: d[w]=d.get(w,0)+1
    return d
class Old:
    """every earlier story, old style and new. A new one may not share its sentences, its title or its subject"""
    def __init__(s):
        s.g=[];s.b=[]
        for f in('hand.txt','series.txt','stories.txt'):
            if os.path.exists(f):
                for b in TC.blocks(open(f,encoding='utf8').read()): s.g.append((ident(b),grams('\n'.join(re.sub(r'^[MLNTP] \w\d\d [*=]?\s*','',l) for l in b.split('\n')[1:]))))
        for a,b in pairs(): s.add(a,b)
    def add(s,a,b): t=spoken(a)+'\n'+spoken(b);s.g.append((title(a),grams(t)));s.b.append((title(a),bag(t),set(words(title(a)))-STOP))
    def like(s,a,b):
        t=spoken(a)+'\n'+spoken(b);g=grams(t);q=bag(t);n=len(s.b)+1;df={}
        for _,z,_ in s.b:
            for w in z: df[w]=df.get(w,0)+1
        W=lambda z:{w:(1+math.log(c))*math.log(1+n/(1+df.get(w,0))) for w,c in z.items()};Q=W(q);N=lambda v:math.sqrt(sum(x*x for x in v.values())) or 1
        for nm,og in s.g:
            x=g&og
            if len(x)>3: return f'it repeats sentences of "{nm}": '+' / '.join(' '.join(z) for z in sorted(x)[:2])
        for nm,z,tw in s.b:
            c=W(z);v=sum(Q[w]*c[w] for w in Q if w in c)/N(Q)/N(c)
            if v>.26: return f'it is too close to "{nm}" ({v:.2f})'
            u=set(words(title(a)))-STOP
            if u and tw and len(u&tw)/len(u|tw)>=.6: return f'its title is nearly "{nm}"'
# ---- how to write
RULES="""You write "Little Town": true-sounding love and family stories, told in the voice of someone who lives in a small town, usually a child of about ten. Toy-like 3D people act them out in a video for phones. Every story has TWO PARTS of 50 to 60 seconds. A stranger must stop scrolling, understand every word, need part 2, and end up moved.
WHAT MAKES THEM WORK
- Very simple English, spoken out loud: short sentences, common words, active verbs. Somebody with basic English follows it the first time.
- Line 1 is one strange, visible, public fact that makes us ask why. By line 3 the town has got it wrong: they laugh, gossip or blame.
- We SEE everything. People do things with their hands: carry, hide, dig, pack, knock, run, wait. Never tell a feeling that an action can show.
- One plot only. Every line follows from the line before, because of it or in spite of it. Few people: 2 to 4 who matter, plus the town.
- Every question that is answered opens a bigger one. Something real is at stake: a marriage, a home, a last chance, a goodbye.
- Small, funny, exact details (a fight about soup) make the big moment hurt. At least one laugh in each part.
- Speech is short, ordinary and hides the feeling. A character says one or two unforgettable plain sentences. Characters keep the same nature, age and reasons in both parts.
- Part 1 ends on a real fact that turns the story over. Part 2 starts by catching up a stranger in one or two lines, answers it with something nobody guessed that was in plain sight, and then goes one step further. The last line looks back at line 1 of part 1 and gives it a new meaning.
"""+jury.CHAIN+"""
WHAT RUINS THEM
- Coincidence, dreams, magic, a twist that could not be guessed even when looking back, facts that contradict each other, explaining the moral, poetic words (soul, forever, destiny, whisper, shattered, echo).
- Religion, politics, crime, violence, sex, abuse, self-harm, real people, brands, asking for likes, shares, tags or follows."""
BAN=re.compile(r"\b(suicid\w*|overdose|self-harm|raped?|abus\w+|sex|sexy|naked|murder\w*|gun|stabb\w*|god|jesus|allah|bible|church|mosque|temple|trump|biden|soulmates?|destiny|tapestry|shattered)\b",re.I)
def lines(b): return f'TITLE: {title(b)}\n'+'\n'.join('- '+l for l in spoken(b).split('\n'))
def hand():
    """hand-made stories that pass the checker, to learn from"""
    P=[p for f in('town_more.txt','town.txt') if os.path.exists(f) for p in pairs(f)];return [p for p in P if not TC.check('\n\n'.join(p))] or P
STAIRS=dict(est={'stairs','side','under','topview','sea','back','gap','heap','feet','photo'},fx={'found','to','gap','board','heap','fall','top','booth','stairs','cv','cz','nopaper','tablerings'},props={'doorback','hammerb','tickets','split','board'},marks={'bench','foot','mud','heap','top','top2','topL','topR','stand'})
SAYS=dict(board='skateboard',money='sack and coins',split='broken planks',doorby='a door standing beside the person',door='a door, for act overhead',plank='for act overhead or climb',headboard='a bed',table='for act overhead',desk='for act overhead',closed='closed umbrella',broken='ripped umbrella',opencase='open empty suitcase on the floor, act kneel',packedcase='open full suitcase on the floor, act kneel',holedown='a hole in the ground, act dig or kneel',rockdown='a rock on the ground',rock='a rock, act overhead',flowersdown='flowers dropped on the ground',hammerdown='a hammer dropped on the ground',paper='the paper from note:',letter='the paper from note:',bandage='bandaged hand')
FXS=dict(frame='the picture is an old painting in a gold frame',cctv='seen by a security camera',n='=number of people in the crowd, 5 to 13',dark='=.2 to .35 darker',lantern='=2 to 6 light of a lantern in the shot',lift='=.2 to .5 lifts what is held overhead or a lantern in the window',flashback='warm look for the past',alllit='every window in town lit',asleep='every window dark but one',lamps='street lamps on',sil='=name, that person is only a dark shape',notes='music notes in the air',bell='the bell swings, with est:bell')
def guide():
    V=TC.vocab();seen=set(re.findall(r'\best:(\w+)','\n'.join(open(f,encoding='utf8').read() for f in['town.txt','town_more.txt',*sorted(glob.glob('bank/*.txt'))] if os.path.exists(f))))
    L=lambda S,d={}:', '.join(k+(f' ({d[k]})' if k in d else '') for k in sorted(S))
    return f"""THE SHOT LANGUAGE. Each part is text like this:
#t500a|TITLE IN CAPITALS
cast: name=role:number name=role:number~othername      (number picks the looks; the same name keeps the same role and number in both parts; ~ gives the skin of another, for family or the same person when young)
note: A|B|C      (only if a paper is shown with est:paper, +paper or +letter: exactly 3 short texts that stand on it)
cover: shot|0.5|LINE ONE|LINE TWO      (shot = number of the strongest picture, the first shot is 0; at most 16 characters a line)
say: caption, 1 or 2 curious sentences, no spoiler
ask: one real question
next: is next on this page      (part a only)
N spoken words / spoken words / spoken words
> one shot for the first piece
> one shot for the second piece
> one shot for the third piece
So every " / " starts a new cut, and there are exactly as many > lines as pieces.
A shot is:   > place time camera options | people | effects
PLACES: {L(V['places'])}.   TIMES: {L(V['times'])}
CAMERA, one of: xcu cu mid full wide low high @name   (from eyes only to far away; low looks up) · two@a>b (both people) · over@a>b (over a's shoulder at b) · est:NAME (a view of the place)
est NAMES: {L(((V['est']&seen or V['est'])|{'beach'})-STAIRS['est'])}. window, inwin, bed and paper are for place room (window looks in from outside), beach is for place beach, all others are outside.
OPTIONS: a20 or a-20 = angle in degrees from the front of the face (a160 = from behind); d.8 = closer, d1.3 = further; e.3 = higher; f38 = lens; s.5 = shake; and one move: {L(V['moves']-{'still','rise','shake','tilt'})}
PEOPLE: name:act:face@mark+thing>lookat! separated by spaces. Only name:act:face is always needed. ! = this person's mouth speaks. >front, >left, >right or >name turns them.
acts: {L(V['acts']-{'cheerlow','snap','climb'})}. (bell = pulls the rope, only @bell in the square; bed = lies in bed @bed; hands = sits by the bed holding hands @chairside; held needs another person who does carry; overhead = carries over the head; peek with @win looks in at the window)
faces: {L(V['faces'])}
things: {L(V['props']-STAIRS['props'],SAYS)}
crowd = the townspeople. Never in cast. crowd:laugh:laugh, crowd:watch:worry>hill; its act may be mix; its marks: only path or hill, or none. It stands behind the people in the square by itself.
MARKS: x,z,angle or one of: {L(V['marks']-STAIRS['marks'])}.  Copy these places, they are tested:
 square: one person @0,-9.6,180 · two people a@-.42,-9.6,130 b@.42,-9.6,-130 with camera two@a>b a50 f38 · walking or running through @0,-8,180
 path: @-.6,-24,180 walks up to the hill, @-.6,-24,0 walks home · two side by side @-.95,-24,180 and @-.05,-24,180 with two@a>b a0 d1.3
 hill: one @-1,-52,0 · two a@-1.5,-53,50 b@-.6,-53,-40 with two@a>b a-50 · est:hill, est:overlook f32 (the town from above)
 room (x near 599, never 0): close-up cu@name with @599.4,.4,0 · mid@name d.85 with @599.4,-.3,0 · two a@598.62,-.3,50 b@599.38,-.3,-50 with two@a>b a-50 d.8 f40 · at the window est:window with @599.55,2.5,0 · in bed :bed: @bed with est:bed, est:inwin or cu
 beach (x near -600): one @-600,2.2,0 · two a@-600.45,2.2,140 b@-599.65,2.2,-140 with two@a>b a40 f40
EFFECTS: stairs=0 on EVERY square, hill and path shot, and any of: {L(V['fx']-STAIRS['fx'],FXS)}
GOOD DIRECTING: the picture shows exactly what the words say at that moment, and who is spoken about. Change size, angle and place at nearly every cut; never the same shot twice in a row. Start each part with its most striking picture. Close faces (cu, xcu) for feelings and for speech with !, full or wide for actions, est at most 6 times a part. Give the crowd a reaction. Say what cannot be shown (vehicles, animals, food, phones) with a face instead."""
STR=dict(type='string');ARR=lambda x:dict(type='array',items=x);OBJ=lambda **k:dict(type='object',required=list(k),properties=k)
PART=OBJ(title=STR,cover_line_1=STR,cover_line_2=STR,say=STR,ask=STR,lines=ARR(STR))
STORY=OBJ(timeline=ARR(STR),town_believes=STR,cliffhanger=STR,last_surprise=STR,cast=ARR(OBJ(name=STR,role=STR,number=dict(type='integer'),same_skin_as=STR,who=STR)),paper=ARR(STR),part1=PART,part2=PART)
def tell(idea,old):
    ex=random.sample(hand(),min(2,len(hand())));V=TC.vocab()
    return RULES+'\n\nTWO GOOD ONES (learn the craft; never reuse their events, objects, names or lines; " / " marks a cut to a new picture)\n\n'+'\n\n'.join('PART 1 '+lines(a)+'\nPART 2 '+lines(b) for a,b in ex)+f"""{chr(10)*2+'WHAT VIEWERS OF THIS PAGE LIKED (follow it where it fits; the rules above come first)'+chr(10)+LEARNED if LEARNED else ''}

ALREADY TOLD, stay far away from these: {'; '.join(t for t,_,_ in old.b[-400:])}.

YOUR TASK
People: {idea['who']}. Places: {idea['place']}.
What the town sees: {idea['situation']}.
What is really true: {idea['secret']}.
The turn: {idea['twist']}
What it should leave us with, never said out loud: {idea['lesson']}.
Bend all of this freely until it is ONE simple, believable story that a tired person understands on first hearing. If a piece does not fit, invent a better one.
It can only be shown with: a town square, a path, a hill above the town, a room with a bed and a window, a beach. Townspeople, and things people can hold or stand beside: {', '.join(sorted({SAYS.get(k,k).split(',')[0] if k in('money','broken','closed','headboard','bandage') else k for k in V['props']-STAIRS['props']-{'hammerdown','flowersdown','rockdown','holedown','doorby','opencase','packedcase','letter','ring'}}))}, a hole somebody digs, the town bell.

Answer with JSON, in this order.
timeline: what really happened, 4 to 7 short facts in order, with who knew what. Everything must agree with it.
town_believes, cliffhanger (last line of part 1), last_surprise.
cast: 3 to 7 people. name: one short word in small letters (never crowd). role: one of {', '.join(sorted(V['roles']))}. number: 1 to 40. same_skin_as: another name for family or a younger self, else "". who: a few words. The narrator is in the cast if he is seen.
paper: exactly 3 very short texts if a letter, list or note is read in the story, else empty.
part1 and part2:
 title: 4 to 8 words in capitals that raise a question. Part 2's title promises the answer and does not give it.
 cover_line_1, cover_line_2: together one hook of 2 to 6 words, each AT MOST 16 characters.
 say: Facebook caption, 1 or 2 curious sentences, no spoiler. ask: one genuine question that people want to answer. Never ask for shares, tags, likes or follows.
 lines: 13 to 17 narrated lines. Each line is cut into 1 to 5 pieces with " / " where the picture changes. 158 to 170 spoken words and 36 to 43 pieces in total for each part, count them. At most 2 lines may have more than 20 words. Speech goes in straight double quotes inside the line."""
def clean(t):
    t=str(t)
    for a,b in(('’',"'"),('‘',"'"),('“','"'),('”','"'),('…','...'),('\u00a0',' '),('**','')): t=t.replace(a,b)
    return re.sub(r'[ \t]+',' ',re.sub(r'\s*[—–]\s*',', ',t)).strip()
flat=lambda x:clean(x).replace('\n',' ').replace('|',' ')
def skeleton(j,n):
    """the narration as story text, still without pictures"""
    try:
        c=[];K={re.sub(r'\W|_','',str(q['name'])).lower():q for q in j['cast']};K.pop('crowd',None)
        for k,q in K.items():
            if not k: continue
            like=re.sub(r'\W|_','',str(q.get('same_skin_as') or '')).lower();c.append(f"{k}={str(q['role']).strip().lower()}:{abs(int(q.get('number') or 1))}"+(f'~{like}' if like in K and like!=k else ''))
        note=[q if len(q:=flat(x))<=22 else q[:23].rsplit(' ',1)[0].strip(' ,') for x in(j.get('paper') or []) if str(x).strip()];o=[]
        for p,s in((1,'a'),(2,'b')):
            x=j[f'part{p}'];L=[re.sub(r'\s*/\s*',' / ',re.sub(r'^(N|-)\s+','',flat(l))).strip(' /') for l in x['lines'] if str(l).strip()]
            o.append('\n'.join([f"#{n}{s}|{flat(x['title']).upper()}",'cast: '+' '.join(c)]+(['note: '+'|'.join(note[:3])] if len(note)>=3 else [])+[f"cover: 0|0.5|{flat(x['cover_line_1']).upper()}|{flat(x['cover_line_2']).upper()}",'say: '+flat(x['say']),'ask: '+flat(x['ask'])]+(['next: is next on this page'] if p==1 else [])+['N '+l for l in L]))
        return o
    except (KeyError,TypeError,ValueError,AttributeError) as e: raise Bad('the story had a piece missing: '+repr(e)[:60])
FACE=dict(sick='sad',cold='angry',serious='calm',neutral='calm',happy='smile',scared='shock',afraid='worry',tired='sad',crying='cry',surprised='shock',confused='worry',proud='smile',nervous='worry')
SPOT=dict(square=['0,-9.6,180','-.42,-9.6,130','.42,-9.6,-130'],path=['-.6,-24,180','-.95,-24,180','-.05,-24,180'],hill=['-1,-52,0','-1.5,-53,50','-.6,-53,-40'],room=['599.4,-.3,0','598.62,-.3,50','599.38,-.3,-50'],beach=['-600,2.2,0','-600.45,2.2,140','-599.65,2.2,-140'])
HOME=dict(room=(590,610),beach=(-620,-580))
def near(w,S,d):
    import difflib
    return w if w in S else (difflib.get_close_matches(w,sorted(S),1,.7) or [d])[0]
def person(q,pl,k,n,V):
    m=re.match(r'([a-z]\w*):([\w]+)(?::(\w+))?(.*)$',q)
    if not m: return q
    i,act,face,r=m.groups();act=act if i=='crowd' and act in V['crowdAct'] else near(act,V['acts'],'stand')
    if face: face=face if face in V['faces'] else FACE[face] if FACE.get(face) in V['faces'] else near(face,V['faces'],'calm')
    t=re.search(r'\+(\w+)',r)
    if t and t[1] not in V['props']:
        z=near(t[1],V['props'],'');r=r.replace(t[0],'+'+z if z else '',1)
    c=re.search(r'@(-?[\d.]+),(-?[\d.]+)(?:,(-?[\d.]+))?',r)
    if c and pl in SPOT and i!='crowd':
        lo,hi=HOME.get(pl,(-200,200))
        if not lo<=float(c[1])<=hi: r=r.replace(c[0],'@'+SPOT[pl][0 if n<2 else 1+min(k,1)],1)
    if i=='crowd' and c: r=r.replace(c[0],'',1)
    return f"{i}:{act}"+(':'+face if face else '')+r
def fix(b):
    """one shot for each piece, only words the engine knows, and people standing in the place that is shown"""
    V=TC.vocab();o=[];L=b.split('\n');i=0
    if not any(l.startswith('>') for l in L): return b
    while i<len(L):
        l=L[i];o.append(l);i+=1
        if not l.startswith('N '): continue
        S=[]
        while i<len(L) and L[i].startswith('>'): S.append(L[i]);i+=1
        n=len(l[2:].split(' / '));S=S[:n]
        while S and len(S)<n: # the same people again, from another side and another distance
            q=S[-1][1:].split('|');c=q[0].split();c=[x for x in c if not re.match(r'a-?[\d.]+$',x)]
            m=re.search(r' a(-?[\d.]+)',q[0]);a=-float(m[1]) if m else 18
            c=[('mid' if x.startswith('cu@') else 'cu')+x[x.index('@'):] if re.match(r'(cu|mid)@',x) else x for x in c];q[0]=' '+' '.join(c)+f' a{a:g} '
            S.append('>'+'|'.join(q))
        for z in S:
            q=[x.strip() for x in z[1:].split('|')]
            if len(q)==3 and q[0]:
                pl=q[0].split()[0];W=q[1].split();n2=sum(not w.startswith('crowd') for w in W);k=0;R=[]
                for w in W: R.append(person(w,pl,k,n2,V));k+=not w.startswith('crowd')
                H=[w.split(':')[0] for w in R]
                R=[re.sub(r'>(\w+)',lambda m:m[0] if m[1] in V['to'] or m[1] in H else '',w) for w in R];q[1]=' '.join(R)
                m=re.search(r'\b(xcu|cu|mid|full|wide|low|high)@(\w+)',q[0]) # the camera looks at somebody who is there
                if m and H and m[2] not in H: q[0]=q[0].replace(m[0],m[1]+'@'+H[0],1)
                m=re.search(r'\b(two|over)@(\w+)>(\w+)',q[0])
                if m and H and not(m[2] in H and m[3] in H): q[0]=q[0].replace(m[0],(m[1]+'@'+H[0]+'>'+H[1]) if len(H)>1 and 'crowd' not in H[:2] else 'mid@'+H[0],1)
                z='> '+' | '.join(q).rstrip()
            o.append(z)
    b='\n'.join(o)
    if re.search(r'^> .*(est:paper|\+(paper|letter)\b)',b,re.M) and not head(b,'note'): b=re.sub(r'\+(paper|letter)\b','+pad',b) if 'est:paper' not in b else b
    return b
def tidy(t,n,old):
    """the model's text -> the two parts. A part that is not in the answer stays as it was; small slips are put right here, without a request"""
    P={};t=clean_lines(t)
    for b in TC.blocks(t):
        m=re.match(r'#\s*t?\w*?([ab])\s*\|',b,re.I)
        if not m: continue
        o=[]
        for i,l in enumerate(b.split('\n')):
            l=l.strip()
            if not l or l.startswith('```'): continue
            if i==0: l=f'#{n}{m[1].lower()}|'+l.split('|',1)[1].strip().upper()
            elif l.startswith('>'):
                q=[x.strip() for x in l[1:].split('|')];q+=['']*(3-len(q))
                if len(q)==3 and re.match(r'(square|hill|path)\b',q[0]) and not re.search(r'\bstairs\b',q[2]): q[2]=('stairs=0 '+q[2]).strip()
                l='> '+' | '.join(q).rstrip()
            elif l.startswith('cover:'):
                q=l[6:].split('|');l='cover: '+'|'.join([x.strip() for x in q[:2]]+[x.strip().upper() for x in q[2:]])
            elif l.startswith('N '): l='N '+re.sub(r'\s+/\s+',' / ',l[2:]).strip(' /')
            o.append(l)
        P[m[1].lower()]='\n'.join(o)
    r=[P.get('a',old[0]),P.get('b',old[1])]
    # an answer that was cut off may not replace a good part
    return [fix(x if len(spoken(x).split())>=.7*len(spoken(y).split()) else y) for x,y in zip(r,old)]
def clean_lines(t): return '\n'.join(clean(l) for l in str(t).split('\n'))
def problems(ab):
    P=[p for p in TC.check('\n\n'.join(ab)) if not((m:=re.search(r': (\d+) spoken words',p)) and 142<=int(m[1])<=190 or (m:=re.search(r': (\d+) cuts',p)) and 28<=int(m[1])<=48)]
    for b in ab:
        for m in {m[0].lower() for m in BAN.finditer(b)}: P.append(f'{ident(b)}: the word "{m}" is not allowed')
    A,B=[dict(re.findall(r'(\w+)=(\w+:\d+)',head(b,'cast'))) for b in ab]
    P+=[f'{ident(ab[1])}: {k} is {B[k]} here but {A[k]} in part a, the same person must look the same' for k in A if k in B and A[k]!=B[k]];return P
def shotless(P): return [p for p in P if not re.search(r'pieces but 0 shots|^\w+: 0 cuts|cover shot',p)]
def narrate(idea,old,n):
    """both parts as narration. Counting mistakes are repaired here, before any pictures are made"""
    q=tell(idea,old);why='';best=None
    for go in range(3):
        try: ab=skeleton(js(ask(q+why,.95 if go==0 else .6,STORY)),n)
        except Bad as e:
            print('  narration:',e,flush=True);why='\n\nYour last answer could not be used: '+str(e)+'. Give the complete JSON.';continue
        P=shotless(problems(ab))
        for b in ab:
            c=sum(len(l[2:].split(' / ')) for l in b.split('\n') if l.startswith('N '))
            if not 34<=c<=45: P.append(f'{ident(b)}: {c} pieces between " / ", must be 36 to 43')
        P=list(dict.fromkeys(P))
        if best is None or len(P)<len(best[1]): best=(ab,P)
        if not P: break
        print(f'  narration: {len(P)} to repair',flush=True)
        why='\n\nYOUR LAST DRAFT\n'+'\n\n'.join(best[0])+'\n\nWHAT IS WRONG WITH IT\n- '+'\n- '.join(best[1])+'\nKeep the story, repair exactly these, and give the complete JSON again.'
    if not best: raise Bad('no usable narration')
    return best[0]
def example(): a,b=random.choice(hand());return 'A COMPLETE REFERENCE STORY (learn how words and pictures fit; use none of its events)\n\n'+a+'\n\n'+b
def shots(ab,ex):
    return tidy(ask('You are the director of "Little Town", narrated videos with toy-like 3D people.\n\n'+guide()+'\n\n'+ex+'\n\nYOUR TASK. Here is a new story, words only. Put one > line under each N line for every piece of it. Keep the words as they are. Set cover: to the shot number of the strongest picture in each part. Answer with both complete parts as plain text in exactly this format, and nothing else.\n\n'+'\n\n'.join(ab),.7),ident(ab[0])[:-1],ab)
def repair(ab,ex,tries=4):
    P=problems(ab)
    for go in range(tries):
        if not P: break
        print(f'  repair {go+1}: {len(P)} problems, first: {P[0][:150]}',flush=True);bad=[b for b in ab if any(p.startswith(ident(b)+':') for p in P)] or ab
        new=tidy(ask('You repair a story file for "Little Town", narrated videos with toy-like 3D people.\n\n'+guide()+'\n\n'+ex+'\n\nTHE FILE\n\n'+'\n\n'.join(bad)+'\n\nPROBLEMS FOUND BY THE CHECKER (shots are counted from 0 in each part)\n- '+'\n- '.join(P[:60])+'\n\nRepair every one of them and change nothing else. When words are cut or added, keep the story clear and keep one > line for each piece. Answer with the complete corrected part'+('s' if len(bad)>1 else '')+' as plain text in the same format, and nothing else.',.3),ident(ab[0])[:-1],ab)
        Q=problems(new)
        if len(Q)<=len(P): ab,P=new,Q
    return ab,P
MARKS=['opening_hook','curiosity','coherence','emotional_engagement','character_consistency','dialogue','visual_potential','ending_payoff','part2_pull','overall']
WEAK="""TITLE: THE COUPLE WHO SMILED
- There was a couple in my town who loved each other very much.
- Every day they felt the magic of being together.
- But life is not always easy, and one day things changed.
- He realised that she had always been his light.
- So he told her how he felt, and she smiled.
- Love is about being there for each other."""
VER=OBJ(what_happened=STR,contradictions=STR,confusing=STR,same_as_earlier=STR,**{k:dict(type='integer') for k in MARKS},note=STR)
def judge(ab,old):
    r=random.choice(hand());q='You are the strictest story editor of a page that posts emotional 3D story videos for ordinary people on their phones. You turn most stories down.\n\nTHE SCALE. This one was made and did well, it is an 8 to 9 everywhere:\n\nPART 1 '+lines(r[0])+'\nPART 2 '+lines(r[1])+'\n\nThis one was refused, it is a 2 to 3 everywhere, because nothing happens and we are only told feelings:\n\n'+WEAK+'\n\nEARLIER STORIES\n'+'\n'.join(f'- {title(a)}: {head(a,"say")}' for a,b in pairs()[-250:])+'\n\nNOW JUDGE THIS ONE. N lines are spoken, " / " marks a cut, each > line is the picture for one piece (place, time, camera | who:act:face | effects).\n\n'+'\n\n'.join(ab)+"""

what_happened: the whole story in two sentences, only from what is said. contradictions: any facts, ages, reasons or pictures that do not agree, else "". explained: does the ending explain the strange thing from line 1 completely and believably? If not, say what is missing under contradictions. confusing: any line a twelve-year-old would not understand on first hearing, else "". same_as_earlier: the title of an earlier story with the same secret or the same main event, else "".
Then whole numbers from 1 to 10 on that scale. opening_hook: a stranger stops at line 1. curiosity: each answer opens a new question. coherence: every line follows, nothing is unexplained. emotional_engagement. character_consistency. dialogue: short, real, memorable. visual_potential: actions and pictures, not talk. ending_payoff: surprising and, looking back, bound to happen. part2_pull: after part 1 we must see part 2. overall.
8 means good enough to publish today, 7 means it needs work. Do not be kind.
note: for everything below 8, exactly what to change and how, line by line, in at most 150 words."""
    for go in range(2):
        try:
            j=js(ask(q,.2,VER));s={k:int(j[k]) for k in MARKS};return s,j
        except (Bad,KeyError,TypeError,ValueError) as e: print('  judge gave no usable answer:',repr(e)[:80],flush=True)
    raise Bad('no usable judgement')
def reword(idea,old,n,ab,s,note):
    """a better version of the words, before any picture exists"""
    q=tell(idea,old)+'\n\nYOUR LAST VERSION WAS SENT BACK BY THE EDITOR\n\n'+'\n\n'.join(lines(b) for b in ab)+'\n\nSCORES, everything must reach 8: '+', '.join(f'{k} {v}' for k,v in s.items())+'\nWHAT THE EDITOR SAYS: '+note+'\n\nWrite it again so that every score is 8 or more. Solve the cause, not only the line: change events, order and speech where needed, keep what works, and make the secret explain the strange habit completely. Give the complete JSON.'
    for go in range(2):
        try: return skeleton(js(ask(q,.8,STORY)),n)
        except Bad as e: print('  rewrite:',e,flush=True)
    raise Bad('no usable rewrite')
# ---- learning from the page, and new ideas for ever
LEARNED=''
IDEA=OBJ(who=STR,place=STR,situation=STR,secret=STR,twist=STR,lesson=STR)
def study(W):
    """when enough new Reels have results: what the best ones have in common, in plain rules for the next stories"""
    global LEARNED
    d=learn.load();L=learn.ranked(d);LEARNED=d.get('lessons','')
    if len(L)<8 or len(L)-d.get('learned',0)<6: return False
    n=max(3,min(12,len(L)//3));j=js(ask('These are Reels of "Little Town", narrated 3D love and family stories, with their results on Facebook about two days after posting (watch = average milliseconds watched).\n\nTHE BEST\n'+learn.table(L[:n])+'\n\nTHE WEAKEST\n'+learn.table(L[-n:])+'\n\nWHAT WE BELIEVED UNTIL NOW\n'+(LEARNED or 'nothing yet')+'\n\nWrite rules: at most 6 short, concrete rules for the next stories, about the kind of first line, subject, people, title and length of suspense that keep strangers watching. Only what the numbers support; small differences are chance. Keep an old rule only if the numbers still agree. Never a rule to copy an event, and no rule about asking for likes or shares.',.3,OBJ(rules=ARR(STR)))) 
    R=[flat(r)[:220] for r in j.get('rules') or [] if str(r).strip()][:6]
    if not R: return False
    d['lessons']=LEARNED='\n'.join('- '+r for r in R);d['learned']=len(L);learn.store(d);print('learned:\n'+LEARNED,flush=True);return True
def invent(IDEAS,W,n=25,first=False):
    """new ideas, so the page never runs out. They are led by what viewers liked and may not repeat an idea or a story"""
    told=[title(a) for a,_ in pairs()];have=[bag(x['situation']+' '+x['secret']) for x in IDEAS];ex=random.sample(IDEAS,min(8,len(IDEAS)))
    j=js(ask(RULES+'\n\nIDEAS LOOK LIKE THIS\n'+json.dumps([{k:x[k] for k in IDEA['properties']} for x in ex],ensure_ascii=False)+'\n\nALREADY TOLD: '+'; '.join(told[-300:])+'\nALREADY PLANNED: '+'; '.join(x['situation'][:70] for x in IDEAS[-150:])+('\n\nWHAT VIEWERS OF THE PAGE LIKED\n'+LEARNED if LEARNED else '')+f'\n\nInvent {n} completely new ideas, each with another kind of people, visible strange habit, secret and turn. Everything must be playable in a town square, a path, a hill, a bedroom with a window or a beach. The secret must explain the strange habit fully.',1.0,OBJ(ideas=ARR(IDEA))));new=[]
    k=max([int(m[1]) for x in IDEAS if (m:=re.fullmatch(r'n(\d+)',x['id']))],default=0)
    for x in j.get('ideas') or []:
        try: q={f:flat(x[f]) for f in IDEA['properties']}
        except (KeyError,TypeError): continue
        b=bag(q['situation']+' '+q['secret'])
        if not all(q.values()) or BAN.search(' '.join(q.values())) or any(len(b.keys()&h.keys())>=.6*max(1,min(len(b),len(h))) for h in have): continue
        k+=1;have.append(b);new.append(dict(id=f'n{k}',**q))
    if first:
        at=next((i for i,x in enumerate(IDEAS) if x['id'] not in W['used']),len(IDEAS));IDEAS[at:at]=new
    else: IDEAS+=new
    store('town_plan.json',json.dumps(IDEAS,ensure_ascii=False,indent=0)+'\n');print(f'{len(new)} new ideas',flush=True);return len(new)
# ---- the run
def store(p,t): open(p+'.new','w',encoding='utf8').write(t);os.replace(p+'.new',p)
def main(argv=None):
    A=argparse.ArgumentParser();A.add_argument('--keep',type=int,default=20,help='stop when this many two-part stories wait to be posted');A.add_argument('--max',type=int,default=4,help='new stories in one run');A.add_argument('--minutes',type=float,default=100);A.add_argument('--show',action='store_true');a=A.parse_args(argv)
    if not KEY: print('No Gemini key yet.');return
    END[0]=time.time()+a.minutes*60;W=dict(used=[],accepted={},dropped={},next=500);made=0
    if os.path.exists(NOTE): W.update(json.load(open(NOTE)))
    save=lambda:store(NOTE,json.dumps(W,ensure_ascii=False,indent=1)+'\n');old=Old();IDEAS=json.load(open('town_plan.json'));I={x['id']:x for x in IDEAS}
    ids=[int(m[1]) for x in [ident(b) for b in tvoice.blocks()]+list(used()) if (m:=re.fullmatch(r't(\d+)[ab]',x))];W['next']=max([W['next'],500]+[x+1 for x in ids if x>=500])
    try:
        try:
            if study(W): invent(IDEAS,W,12,True);I.update({x['id']:x for x in IDEAS})
        except Bad as e: print('  learning skipped:',e,flush=True)
        while made<a.max:
            w=waiting()
            if w>=a.keep: print(f'{w} two-part stories are waiting, that is enough.');break
            if time.time()>END[0]: raise Quota('the time for this run is over')
            if sum(x['id'] not in W['used'] for x in IDEAS)<30:
                try: invent(IDEAS,W);I.update({x['id']:x for x in IDEAS})
                except Bad as e: print('  no new ideas this time:',e,flush=True)
            d=W.get('draft') or {};idea=I.get(d.get('idea')) or next((x for x in IDEAS if x['id'] not in W['used']),None);d=d if d.get('idea') in I else {}
            if not idea: print('Every idea in town_plan.json is used.');break
            n=f"t{W['next']}";print(f"{n} {idea['id']} ({w} waiting): {idea['situation'][:90]}",flush=True);ex=example();why=None;ab=d.get('text');s={};go=d.get('rewrites',0)
            if ab: ab=tidy('\n\n'.join(ab),n,ab)
            keepdraft=lambda:W.update(draft=dict(idea=idea['id'],text=ab,rewrites=go))
            try:
                if not ab: ab=narrate(idea,old,n);keepdraft()
                while not any(l.startswith('>') for q in ab for l in q.split('\n')):
                    why=old.like(*ab)
                    if why: break
                    s,j=judge(ab,old);flaw=[str(j.get(k) or '').strip() for k in('contradictions','confusing')]
                    if any(len(f)>12 and not re.match(r'(none|no |n/a|nothing)',f,re.I) for f in flaw): s['coherence']=min(s['coherence'],7)
                    low=[k for k in MARKS if s[k]<8];print('  scores:',' '.join(f'{k}={v}' for k,v in s.items()),flush=True);same=str(j.get('same_as_earlier') or '').strip()
                    if same and any(same.lower().strip('".')==t.lower() for t,_,_ in old.b): why=f'the judge says it is "{same}" again';break
                    if low:
                        if go>=2: why='still below 8 after 2 rewrites: '+', '.join(low);break
                        go+=1;note=' '.join([*flaw,str(j.get('note') or '')]).strip();print(f'  rewrite {go}: {note[:260]}',flush=True);ab=reword(idea,old,n,ab,s,note);keepdraft();continue
                    ab=shots(ab,ex);ab,P=repair(ab,ex);keepdraft()
                    if P: why=f'{len(P)} mistakes left after 4 repairs: {P[0][:120]}'
                    elif not any(l.startswith('>') for l in ab[1].split('\n')): why='no pictures came back'
                    break
                else:
                    ab,P=repair(ab,ex)
                    if P: why=f'{len(P)} mistakes left after 4 repairs: {P[0][:120]}'
            except Bad as e: why=str(e)
            W['used'].append(idea['id']);W.pop('draft',None)
            if why: W['dropped'][idea['id']]=why;print('  thrown away:',why,flush=True);save();continue
            t=open(BANK,encoding='utf8').read().rstrip() if os.path.exists(BANK) else '';store(BANK,(t+'\n\n' if t else '')+'\n\n'.join(ab)+'\n');W['accepted'][n]=dict(idea=idea['id'],scores=s);W['next']+=1;made+=1;save();old.add(*ab);print(f'  accepted: {title(ab[0])}',flush=True)
            if a.show: print('\n\n'.join(ab),flush=True)
    except Quota as e: print('Stopping for now:',e)
    save();print(f'{made} new, {waiting()} waiting, {CALLS[0]} requests.')
if __name__=='__main__': main()
