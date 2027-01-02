"""Writes new complete stories (one Reel each) for insta.py with the free Gemini key: idea -> words -> strict editor -> pictures -> checker.
python3 usa_write.py --keep 21 --max 2"""
import os,sys,json,re,random,argparse,time
os.environ['TOWN_FILES']='night.txt night_bank.txt usa.txt usa_bank.txt'
import town_write as W,insta,tvoice,jury
TC=W.TC;NOTE='usa_writer.json';BANK='night_bank.txt';IDEAS='night_concepts.txt'
IN=('ward','diner','school','home','candy','arcade','bar','hotel','train','loft');W.SPOT.update({p:W.SPOT['room'] for p in IN},**{p:['-600,1.4,0','-600.38,1.5,45','-599.62,1.5,-45'] for p in('street','fair')});W.HOME.update({p:(590,610) for p in IN},**{p:(-620,-580) for p in('street','fair')})
CAT=dict(A='story of desire and temptation',B='story of betrayal and elegant revenge',C='mystery: a strange rule, room, object or stranger',D='story of a double life or a secret identity',E='story of dating, phones and messages',F='story of a night out that went too far: drunk, far too high, the morning after',G='moral dilemma or a test between two people who love each other')
MOOD=dict(love='attraction that we feel in every line, and a happy end that was earned',revenge='somebody is betrayed, stays calm, and the last line is a cold, elegant punishment',mystery='strange people, real confusion, rising unease, and an ending that answers one thing and opens something worse; the last line gives chills',sad='no happy end: somebody loses, and the last line is small, plain and hurts for hours',funny='deadpan comedy of an embarrassing situation that keeps getting worse',drama='two people, one hard choice, everything at stake, and a turn nobody saw coming')
RULES="""You write short 3D films for Instagram, for grown-ups in the United States, 18 to 35. One person tells a friend a secret late at night. ONE complete story of 50 to 60 seconds about desire, temptation, jealousy, betrayal, revenge, lies, double lives, strange rules or nights that went too far. Everybody in it is an adult with an adult problem.
HOW THE MOST WATCHED ONES ARE BUILT
- Line 1 is a confession or an impossible fact, in the present tense, that makes us take a side: "Every Friday, a woman in a red dress books room 714. And every Friday, she asks for me." "My husband is writing to another woman. Her name is Ruby." "We were four last night. This morning, we were five."
"""+jury.CHAIN+"""
- Within 5 seconds we know who wants what, and what it can cost.
- Every 5 to 8 seconds the floor moves: a new fact, a wrong step closer, a lie that is almost found out. Each answer opens a better question. Never explain, never sum up.
- Attraction is tension, not skin: a look held too long, a tie that gets fixed, a door held open, one glass too many, what is almost said. At the strongest moment cut away.
- Somebody makes a choice we would argue about with a friend.
- The viewer is led to a wrong, believable idea by true clues. The turn comes late, was in plain sight, and makes line 1 mean something else.
- The last line is short and dry, and lands like a door: the most quotable line of the story. It may be funny, cruel, sad or frightening, as the mood asks. Nothing after it.
- Speech sounds like real people who hide what they feel. One odd, exact detail (a lamp, a sandwich with mustard, 12:47) in every scene. Real spoken American English, short whole sentences, common words.
- The one person who should receive this story is obvious: the friend who texts her ex, the one who trusts nobody, the one who got too high.
- A cut " / " stands between complete phrases of about 3 to 8 words, never inside a phrase. A colour is only named if somebody wears exactly that.
WHAT RUINS THEM
- Sweet, harmless stories about kind families, gifts, grandparents, a small good deed. A moral. Poetry (soul, forever, destiny, whisper, echo, shattered). Billionaires in disguise, dreams, ghosts as the answer, coincidence, a twist that needs explaining, an ending that is only nice.
- Anything explicit: no sex scenes, no undressing, no body parts. Nobody under 21. No drug or drink looks like a good idea, nobody is shown taking it and nothing explains how: we only live through the consequences. No violence, crime as a hero's job, abuse, self-harm, suicide or a hint of it, politics, religion, real people, brands, asking for likes, shares or follows."""
BAD=re.compile(r"\b(nude|nipples?|breasts?|boobs?|moan\w*|orgasm\w*|horny|undress\w*|lingerie|erotic|cocaine|heroin|meth|fentanyl|ketamine|mdma|bong|milligrams?|dealer|teenagers?|high school|underage|schoolgirl|left no note|end(?:ed)? it all|(?:took|take|taking) (?:his|her|their|my) own life|wanted to die)\b",re.I)
S,ARR,OBJ=W.STR,W.ARR,W.OBJ
FORM=OBJ(what_really_happened=ARR(S),wrong_idea=S,twist=S,last_line=S,cast=ARR(OBJ(name=S,role=S,number=dict(type='integer'),same_skin_as=S)),paper=ARR(S),title=S,mood=dict(type='string',enum=list(TC.MOODS)),cover_line_1=S,cover_line_2=S,say=S,ask=S,narrator=dict(type='string',enum=['man','funny man','woman','old man']),lines=ARR(S))
MARKS=['hook','send_it','tension','curiosity','originality','emotion','twist','logic','natural_speech','pictures','ending','overall'];VER=OBJ(what_happened=S,contradictions=S,confusing=S,same_as_earlier=S,**{k:dict(type='integer') for k in MARKS},note=S)
hand=lambda:tvoice.blocks('night.txt');stories=insta.blocks
def concepts():
    o=[]
    for l in open(IDEAS,encoding='utf8'):
        q=l.rstrip('\n').split('|')
        if len(q)==13 and l[0]!='#': o.append(dict(id=q[1],cat=q[0],premise=q[2],hook=q[3],picture=q[4],question=q[5],people=q[6],twist=q[7],feeling=q[8],ending=q[9],mood=q[11] if q[11] in TC.MOODS else 'drama',score=sum(map(int,q[12].split()))))
    return o
LEARN=''
def words(b): return 'TITLE: '+W.title(b)+'\n'+'\n'.join('- '+l for l in W.spoken(b).split('\n'))
def tell(c):
    V=TC.vocab();H=hand();same=[b for b in H if W.head(b,'mood')==c['mood']];ex=[random.choice(same or H)];ex.append(random.choice([b for b in H if b!=ex[0]]))
    return RULES+'\n\nTWO GOOD ONES (learn the craft, reuse nothing; " / " is a cut to a new picture)\n\n'+'\n\n'.join(map(words,ex))+('\n\nWHAT OUR VIEWERS LIKED SO FAR (follow it where it fits)\n'+LEARN if LEARN else '')+'\n\nALREADY TOLD, stay away from: '+'; '.join(W.title(b) for b in stories()[-300:])+f"""

YOUR TASK, a {CAT[c['cat']]}. MOOD: {c['mood']}, which means {MOOD[c['mood']]}. Keep this mood to the last word
{c['id']}: {c['premise']} First line idea: {c['hook']} First picture: {c['picture']}. Question: {c['question']} People: {c['people']}. Twist: {c['twist']} Ending: {c['ending']}.
Improve anything that is weak. It can only be shown in: a cocktail bar at night, a hotel floor with a golden elevator, the last train of the night, a penthouse with a view over the city (also an office, a gallery or a wedding hall), a living room with a kitchen table, a suburb street, a bedroom with a window, a diner, a hospital room, a beach. Use two or three of them, the first four most. Over any head a short label can float (a number, a price, an age, DAY 3). Things people can hold: {', '.join(sorted(V['props']-W.STAIRS['props']))}. What cannot be shown is said, with a face as the picture.
JSON: cast 2 to 6 people, name one short word in small letters (never crowd), role one of {', '.join(sorted(V['roles']-TC.CHILD))} (vera: striking woman in a red dress; lady: woman in an evening dress, the number changes dress and hair; exec: woman in a white suit; suit: man in a suit; guy: man in a sweater, the number changes both; barman; trench: man in a long coat; porter: hotel porter), number 1 to 40, same_skin_as another name for family or a younger self, else "". paper: exactly 3 very short texts of at most 20 letters each if a letter or note is read, else empty. title 3 to 7 words in capitals. cover lines: one hook together, each at most 16 characters. say: caption, 1 or 2 true, curious sentences without a spoiler. ask: one honest question people want to answer. mood: {c['mood']}. narrator: who tells it. lines: 13 to 17 narrated lines, each cut into 1 to 4 pieces with " / " where the picture changes, 155 to 180 spoken words and 34 to 42 pieces in total, count them. Speech in straight double quotes."""
def skeleton(j,n):
    j['paper']=[q if len(q:=W.flat(x))<=22 else q[:23].rsplit(' ',1)[0] for x in(j.get('paper') or [])]
    j2=dict(cast=[dict(q,who='') for q in j['cast']],paper=j.get('paper'),part1={k:j[k] for k in('title','cover_line_1','cover_line_2','say','ask','lines')});j2['part2']=j2['part1']
    b=W.skeleton(j2,'t999')[0].replace('#t999a|',f'#{n}|',1);b=re.sub(r'\nnext:.*','',b);v={'woman':'Despina','old man':'Charon','funny man':'Puck'}.get(j.get('narrator'),'Algieba');m=j.get('mood') if j.get('mood') in TC.MOODS else 'drama';return b.replace('\ncast:',f'\nmood: {m}\nvoice: {v}\ncast:',1)
def problems(b):
    P=[p for p in TC.check(b) if not((m:=re.search(r': (\d+) spoken words',p)) and 145<=int(m[1])<=190 or (m:=re.search(r': (\d+) cuts',p)) and 24<=int(m[1])<=45)]
    for l in b.split('\n'):
        m=re.search(r' two@\w+>\w+ ',l);x=[float(v) for v in re.findall(r'@(-?\d+\.?\d*),',l)]
        if m and len(x)>1 and not .35<=abs(x[0]-x[1])<=1.1: P.append(f'{W.ident(b)}: "{l[:70]}" has two people too far apart or too close, use the numbers of the guide')
    return P+[f'the word "{m[0]}" is not allowed' for m in [*W.BAN.finditer(b),*BAD.finditer(b)]]
def guide():
    g=W.guide().replace("#t500a|TITLE","#u500|TITLE").replace("Each part is text like this","The story is text like this").replace("next: is next on this page      (part a only)\n","mood: love\nvoice: Algieba      (both lines stay as they are)\n")
    g=re.sub(r'est NAMES:.*',"est NAMES: street, porch and bus for place street · fair, wheel (the big wheel) and fortune (the fortune machine, a person beside it stands @-601.8,-.7,-60) for place fair · candy · arcade · bar · hotel · lift (the golden elevator) · train · loft (penthouse) · diner · school · ward and photos (a wall of framed photographs) for place ward · home · window, inwin, bed, paper for place room only (every note is shown as: room day est:paper in | | )",g)
    return g+"""
MORE PLACES (x near 600, just like room, one person @599.4,.2,0 close, @599.5,-.3,0 mid or full, walking towards us with full: @599.6,-2,0 d1.1 in hotel and loft, @599.6,-.9,0 d1.1 f44 in bar, train and diner, where a counter or seats stand behind, two people with two@a>b d1.05): bar (cocktail bar), hotel (hotel floor), train (night train, walking there @599.6,-.9,0), loft (penthouse), ward (hospital, a bed @bed), diner, school (hallway), home (living room), candy (candy shop), arcade (neon games; act play with +joystick). fair (outdoors) uses the same numbers as street. street: one @-600,1.4,0 · two a@-600.42,1.5,45 b@-599.6,1.5,-45 with two@a>b a-50 d.85 f40 · walking along the sidewalk @-601.5,1.6,70
NEW FACES: flirt (half-closed eyes, a small smile), suspect (narrow eyes). NEW THINGS: cocktail, whiskey, rose, photo, keycard, wallet, brownies, ring, phone, letter.\nEverybody has two arms and two legs. Somebody who cannot stand or walk is always shown in bed (@bed) or close up (cu), never standing.
CLOTHES: a line  wear: name=colour-thing,colour-thing name=colour-thing  under cast sets them, for example wear: kay=blue-dress dad=red-cap. Colours: red blue navy green yellow orange purple pink white black brown grey gold teal. Things: dress shirt pants skirt cap hair shoes glasses scarf cape bow suit crown headphones apron. If the words name a colour of clothes or hair, this line MUST say the same, for the same person, who is in the picture. Any other colour word is not allowed in the words.
about: one line under say, 4 to 9 plain words people would search for, no spoiler, like  about: a dad, his son and a secret at the arcade
In room, ward, diner, school, home, candy, arcade, bar, hotel, train, loft, street and fair use two@a>b with a NEGATIVE angle, a on the left facing 45, b on the right facing -45. No stairs= is needed.
LABELS OVER A HEAD: add #TEXT at the end of a person, before !: dad:stand:sad@599.4,.2,0#$4 · _ is a space · #$4/$3 changes during the shot · ~ makes it red, ^ green · crowd takes a list: crowd:watch:calm#$90K,$2M,$75K"""
def tidy(t,n,old):
    m=re.search(r'#\s*'+n+r'\s*\|',t)
    if not m: return old
    o=[]
    for k,l in enumerate(W.clean_lines(t[m.start():]).split('\n')):
        l=l.strip()
        if not l or l.startswith('```'): continue
        if k and l[0]=='#': break
        if l.startswith('>'):
            q=[x.strip() for x in l[1:].split('|')];q+=['']*(3-len(q));l='> '+' | '.join(q).rstrip()
            l=re.sub(r'(> (?:room|ward|diner|school|home|candy|arcade|bar|hotel|train|loft|street|fair|beach) .*?two@\w+>\w+ (?:.*? )?)a(\d)',r'\1a-\2',l) if ' a180' not in l else l
        elif l.startswith('N '): l='N '+re.sub(r'\s+/\s+',' / ',l[2:]).strip(' /')
        elif l.startswith('cover:'): l='cover: '+'|'.join(x.strip() for x in l[6:].split('|'))
        o.append(l)
    b=W.fix('\n'.join(o));return b if len(W.spoken(b).split())>=.7*len(W.spoken(old).split()) else old
def pairs(b): return re.findall(r'^N (.*)((?:\n>.*)*)',b,re.M)
def near(a,b): import difflib;return difflib.SequenceMatcher(None,W.words(a),W.words(b)).ratio()
def keepwords(x,old,least=1.01):
    """the director and the repairer may only touch the pictures: every line gets the words back that the editor approved"""
    X,O=x.split('\n'),[l for l in old.split('\n') if l.startswith('N ')];n=[i for i,l in enumerate(X) if l.startswith('N ')]
    if len(n)!=len(O): raise W.Bad(f'the director changed the story ({len(O)} lines became {len(n)})')
    for i,l in zip(n,O):
        if near(X[i],l)<least or X[i].count(' / ')!=l.count(' / '): X[i]=l
    for k in('say','ask','mood','voice','note'):
        h=next((l for l in old.split('\n') if l.startswith(k+':')),None)
        if h: X=[h if l.startswith(k+':') else l for l in X]
    t=old.split('\n')[0].split('|')[1];X[0]=X[0].split('|')[0]+'|'+t;return '\n'.join(X)
LAST=OBJ(retold=S,unexplained=S,last_line_lands=dict(type='integer'),complete=dict(type='boolean'),makes_sense=dict(type='integer'),spelling=S,dark=S)
def proof(b):
    """somebody who knows nothing about the plan reads the finished text one last time"""
    j=W.js(W.ask('You see this short film for the first time, tired, on a phone. You know nothing about it.\n\n'+words(b)+'\n\nCover: '+W.head(b,'cover')+'\nCaption: '+W.head(b,'say')+"""

retold: what really happened, in two sentences. unexplained: every person, thing or sentence that is never explained or has nothing to do with the rest, else "". last_line_lands 1 to 10: is the last line a real ending that hits, and not just where the text stops? complete: is the question of the first line answered? makes_sense 1 to 10. spelling: words that are misspelled or cut off, in the cover and caption too, else "". dark: the sentence that hints at suicide, self-harm or abuse, or makes a drug look good, else "". Be honest, most first versions fail.""",.1,LAST))
    no=lambda k:not str(j.get(k) or '').strip() or re.match(r'(none|no\b|n/a|nothing)',str(j[k]).strip(),re.I);F=[]
    if not no('dark'): raise W.Bad('too dark: '+str(j['dark'])[:90])
    if not j.get('complete') or int(j['last_line_lands'])<8 or int(j['makes_sense'])<8: F.append(f"not clear or no real ending ({j['makes_sense']}, {j['last_line_lands']}): {str(j.get('unexplained') or j.get('retold'))[:160]}")
    if not no('spelling'): F.append('spelling: '+str(j['spelling'])[:90])
    return F
def judge(b):
    r=random.choice(hand());j=W.js(W.ask('You are the strictest story editor of a studio whose short dramas are watched by millions of American grown-ups. You turn most stories down. A sweet, harmless story with kind people and a nice ending is a 3: nobody sends it.\n\nThis one was made, it is an 8 to 9 everywhere:\n\n'+words(r)+'\n\nThis one was refused, a 2 to 3 everywhere:\n\n'+W.WEAK+'\n\nEARLIER STORIES: '+'; '.join(W.title(x)+': '+W.head(x,'say') for x in stories()[-200:])+'\n\nJUDGE THIS ONE\n\n'+words(b)+"""

what_happened: two sentences, only from what is said. contradictions: facts that do not agree, or anything in line 1 that the ending does not explain, else "". confusing: any line a tired person would not follow on first hearing, else "". same_as_earlier: title of an earlier story ONLY if somebody who saw it would guess this ending in advance because the hidden fact is the same one; a similar feeling, a kind parent or a similar setting is not enough, else "". Whole numbers 1 to 10: hook, send_it (would a grown-up send this to one certain person at once, or start an argument about it), tension (desire, jealousy, danger or dread in every line; for a comedy: does it get worse and worse), curiosity, originality, emotion (feeling or laughter), twist (surprising and fair), logic, natural_speech, pictures, ending, overall. 8 means publish today. Do not be kind. note: exactly what to change, at most 120 words.""",.2,VER));s={k:int(j[k]) for k in MARKS};f=[str(j.get(k) or '') for k in('contradictions','confusing')]
    if any(len(x)>12 and not re.match(r'(none|no |n/a|nothing)',x,re.I) for x in f): s['logic']=min(s['logic'],7)
    return s,' '.join(f+[str(j.get('note') or '')]).strip(),str(j.get('same_as_earlier') or '').strip()
def write(c,n,say=print,keep=lambda b:None,b=None):
    # what is finished is kept, so a run that hits the free limit goes on from there next time
    drawn=bool(b and '\n>' in b)
    if not b: b=skeleton(W.js(W.ask(tell(c),.95,FORM)),n);keep(b)
    s={k:8 for k in MARKS};G=[W.grams(W.spoken(x)) for x in stories()]
    for go in range(0 if drawn else 4):
        s,note,same=judge(b);low=[k for k in MARKS if s[k]<(8 if k in('hook','ending','overall','send_it') else 7)];rep=any(same.lower().strip('".')==W.title(x).lower() for x in stories());say('  scores',s)
        cut=len(W.spoken(b).replace('/',' ').split())/max(1,W.spoken(b).count(' / ')+W.spoken(b).count('\n')+1)
        if cut<3.3: low.append('natural_speech');note+=' The lines are chopped into fragments: write whole sentences and cut less often.'
        if rep: low.append('originality');note+=f' The hidden fact is the same as in "{same}": change what is really going on.'
        if not low: break
        if go==2 or go==0 and sum(v<6 for v in s.values())>=5: raise W.Bad('still too weak: '+', '.join(low))
        say('  rewrite:',note[:220]);b=skeleton(W.js(W.ask(tell(c)+'\n\nYOUR LAST VERSION WAS SENT BACK\n\n'+words(b)+'\n\nSCORES, all must reach 8: '+json.dumps(s)+'\nTHE EDITOR SAYS: '+note+'\n\nSolve the cause, keep what works, give the complete JSON.',.8,FORM)),n);keep(b)
    if any(len(g&W.grams(W.spoken(b)))>3 for g in G): raise W.Bad('repeats sentences of an earlier story')
    ex='A COMPLETE REFERENCE STORY (use none of its events)\n\n'+random.choice(hand())
    script=b
    if not drawn:
        F=proof(b)
        if F:
            say('  last reading:',' '.join(F)[:220]);b=skeleton(W.js(W.ask(tell(c)+'\n\nYOUR LAST VERSION\n\n'+words(b)+'\n\nSOMEBODY WHO SAW IT FOR THE FIRST TIME SAYS: '+' '.join(F)+'\n\nRepair exactly that, keep everything that works, give the complete JSON.',.6,FORM)),n);keep(b);script=b;F=proof(b)
            if F: raise W.Bad('last reading: '+' '.join(F))
        b=tidy(W.ask('You are the director of narrated 3D films with toy-like people.\n\n'+guide()+'\n\n'+ex+'\n\nYOUR TASK. Put one > line under each N line for every piece of it. Keep the words. Set cover: to the shot with the strongest face. Answer with the complete story as plain text in this format, nothing else.\n\n'+b,.7),n,b);b=keepwords(b,script)
    if '\n>' in b: keep(b)
    for go in range(4):
        P=problems(b)
        if not P: return b,s
        older=b
        say(f'  repair {go+1}: {len(P)}, first: {P[0][:140]}');x=tidy(W.ask('You repair a story file.\n\n'+guide()+'\n\n'+ex+'\n\nTHE FILE\n\n'+b+'\n\nPROBLEMS (shots are counted from 0)\n- '+'\n- '.join(P[:50])+'\n\nRepair them, change nothing else, answer with the complete file as plain text.',.3),n,b)
        try: x=keepwords(x,older,.8)
        except W.Bad: continue
        if len(problems(x))<=len(P): b=x
    P=problems(b)
    if P: raise W.Bad(f'{len(P)} mistakes left: {P[0][:100]}')
    return b,s
def mend(N,say=print):
    """stories that were held back because the picture showed something else than the words said"""
    for i,w in list((insta.S.get('wrong') or {}).items()):
        f,b=next(((f,b) for f in insta.NEW for b in tvoice.blocks(f) if insta.ident(b)==i),(None,None))
        if not b or i in insta.S['used'] or insta.sha(b)!=w['text'] or N.setdefault('mends',{}).get(i,0)>=3: continue
        N['mends'][i]=N['mends'].get(i,0)+1;x=tidy(W.ask('You repair a story file. In the finished film some pictures did not show what the words said.\n\n'+guide()+'\n\nTHE FILE\n\n'+b+'\n\nWRONG (shots are counted from 0)\n- '+'\n- '.join(w['note'])+'\n\nRepair the wear: line, the cast, the shots, or take the detail out of the words. Change nothing else, answer with the complete file as plain text.',.3),i,b);P=problems(x);say('repair of',i,'after the picture check:',P[:1] or 'done')
        if not P and x!=b: t=open(f).read();W.store(f,t.replace(b,x,1))
def study(N):
    global LEARN
    p='insta_learn.json'
    if not os.path.exists(p): return
    d=json.load(open(p));LEARN=d.get('lessons','');T={insta.ident(b):b for b in stories() if insta.grown(insta.ident(b))};R=sorted(((r.get('views') or r.get('reach') or 25*(r.get('likes') or 0))+60*(r.get('comments') or 0)+40*(r.get('shares') or 0)+20*(r.get('saved') or 0),i,r) for i,r in d['reels'].items() if i in T)[::-1]
    if len(R)<6 or len(R)-d.get('learned',0)<4: return
    n=max(3,len(R)//3);L=lambda q:'\n'.join(f"- {W.title(T[i])} (mood {W.head(T[i],'mood')}): first line \"{W.spoken(T[i]).splitlines()[0]}\" {r}" for _,i,r in q)
    j=W.js(W.ask('Reels with their Instagram numbers two days after posting (watch time in milliseconds).\n\nBEST\n'+L(R[:n])+'\n\nWEAKEST\n'+L(R[-n:])+'\n\nBELIEVED SO FAR\n'+(LEARN or 'nothing')+'\n\nrules: at most 6 short concrete rules for the next stories (first line, subject, mood, kind of ending, title) that these numbers support. Few numbers mean careful rules: chance is likely. Never a rule to repeat a story.\nideas: 14 new concepts: 3 of them continue the strongest story above with the same people and a new secret (title it so that it also works alone), the others completely new in the direction viewers liked, in different categories and at least 2 of every mood '+json.dumps(MOOD)+'. Categories '+json.dumps(CAT)+'. Not: '+'; '.join(c['id'] for c in concepts()),.7,OBJ(rules=ARR(S),ideas=ARR(OBJ(category=S,title=S,premise=S,hook=S,first_picture=S,question=S,people=S,twist=S,feeling=S,ending=S,sequel=S,mood=dict(type='string',enum=list(TC.MOODS)))))))
    d['lessons']=LEARN='\n'.join('- '+W.flat(r)[:200] for r in (j.get('rules') or [])[:6]);d['learned']=len(R);W.store(p,json.dumps(d,ensure_ascii=False,indent=1));add(j.get('ideas') or []);print('learned:\n'+LEARN)
def add(I):
    have={c['id'].lower() for c in concepts()};o=[]
    for x in I:
        try: q=[x['category'].strip()[:1].upper()]+[W.flat(x[k]) for k in('title','premise','hook','first_picture','question','people','twist','feeling','ending','sequel','mood')]
        except (KeyError,AttributeError): continue
        if q[0] in CAT and all(q) and q[1].lower() not in have and not W.BAN.search(' '.join(q)): o.append('|'.join(q)+'|17 13 13 12 13 8 5 4')
    open(IDEAS,'a',encoding='utf8').write(''.join(l+'\n' for l in o));print(len(o),'new ideas')
def invent():
    add(W.js(W.ask(RULES+'\n\nInvent 24 completely new story concepts, 4 for every mood '+json.dumps(MOOD)+', spread over these categories: '+json.dumps(CAT)+('\n\nViewers liked\n'+LEARN if LEARN else '')+'\n\nNot any of these: '+'; '.join(c['id'] for c in concepts()),1.0,OBJ(ideas=ARR(OBJ(category=S,title=S,premise=S,hook=S,first_picture=S,question=S,people=S,twist=S,feeling=S,ending=S,sequel=S,mood=dict(type='string',enum=list(TC.MOODS))))))).get('ideas') or [])
def main():
    A=argparse.ArgumentParser();A.add_argument('--keep',type=int,default=21);A.add_argument('--max',type=int,default=2);A.add_argument('--minutes',type=float,default=70);A.add_argument('--show',action='store_true');a=A.parse_args()
    if not W.KEY: print('No Gemini key.');return
    W.END[0]=time.time()+a.minutes*60;N=dict(tried=[],made={},dropped={});N.update(json.load(open(NOTE)) if os.path.exists(NOTE) else {});made=0;save=lambda:W.store(NOTE,json.dumps(N,ensure_ascii=False,indent=1))
    if not N.get('again'):
        for k,v in list(N['dropped'].items()):
            if v.startswith('too close') or v.count(',')<4: N['tried'].remove(k);del N['dropped'][k]
        N['again']=1
    done={W.title(b).lower() for b in hand()}|{t.lower() for t in N['tried']}|{'the number over grandpa','the man at table nine','the phone rings at 3:15'}
    try:
        try: mend(N)
        except W.Bad as e: print('repair skipped:',e)
        try: study(N)
        except W.Bad as e: print('learning skipped:',e)
        while made<a.max and len(insta.queue())<a.keep:
            C=[c for c in concepts() if c['id'].lower() not in done and c['id'] not in N['tried']]
            if len(C)<10:
                try: invent()
                except W.Bad as e: print('no new ideas:',e)
                C=[c for c in concepts() if c['id'].lower() not in done and c['id'] not in N['tried']]
            if not C: break
            last=[N['made'][k]['cat'] for k in list(N['made'])[-2:]];B={insta.ident(b):W.head(b,'mood') for b in stories()};wait={m:sum(B.get(i)==m for i in insta.queue()) for m in TC.MOODS};P=insta.power();d=N.get('draft') or {};c=next((x for x in C if x['id']==d.get('concept')),None) or max(C,key=lambda c:c['score']-12*(c['cat'] in last)-9*wait[c['mood']]/P[c['mood']]);d=d if d.get('concept')==c['id'] else {};n=f"u{max([649]+[int(k[1:]) for k in N['made']])+1}";print(n,c['id'],flush=True)
            try:
                b,s=write(c,n,lambda *q:print(*q,flush=True),lambda b:N.update(draft=dict(concept=c['id'],text=b)),re.sub(r'^#u\d+',f'#{n}',d['text']) if d.get('text') else None);t=open(BANK).read().rstrip() if os.path.exists(BANK) else '';W.store(BANK,(t+'\n\n' if t else '')+b+'\n');N['made'][n]=dict(concept=c['id'],cat=c['cat'],scores=s);made+=1;print('  accepted',flush=True)
                if a.show: print(b)
            except W.Bad as e: N['dropped'][c['id']]=str(e);print('  thrown away:',e,flush=True)
            N['tried'].append(c['id']);N.pop('draft',None);save()
    except W.Quota as e: print('Stopping for now:',e)
    save();print(made,'new,',len(insta.queue()),'waiting,',W.CALLS[0],'requests')
if __name__=='__main__': main()
