"""Writes new complete stories (one Reel each) for insta.py with the free Gemini key: idea -> words -> strict editor -> pictures -> checker.
python3 usa_write.py --keep 21 --max 2"""
import os,sys,json,re,random,argparse,time
os.environ['TOWN_FILES']='usa.txt usa_bank.txt'
import town_write as W,insta,tvoice
TC=W.TC;NOTE='usa_writer.json';BANK='usa_bank.txt'
IN=('ward','diner','school','home','candy','arcade');W.SPOT.update({p:W.SPOT['room'] for p in IN},**{p:['-600,1.4,0','-600.38,1.5,45','-599.62,1.5,-45'] for p in('street','fair')});W.HOME.update({p:(590,610) for p in IN},**{p:(-620,-580) for p in('street','fair')})
CAT=dict(A='mystery and suspense',B='emotional story',C='psychological story',D='fantasy with one clear rule',E='comedy with a twist',F='social experiment or moral dilemma',G='survival and adventure')
RULES="""You write original short animated films for Instagram, for young adults in the United States. Toy-like 3D people act them out while one person who was there tells the story. ONE complete story of 38 to 50 seconds: a strange visible fact, a question we need answered, a turn, and a real ending.
WHAT MAKES THEM WORK
- Natural spoken American English. Short sentences, common words. Nobody would think a machine wrote it.
- The first line is the strange thing itself, already happening. No greeting, no introduction.
- The viewer forms a wrong idea early, from fair clues. Every 5 to 8 seconds something new is learned, decided or lost.
- We SEE it. People act with their hands. A feeling that an action can show is never named.
- Whole spoken sentences. A cut " / " stands between complete phrases of about 3 to 8 words, never inside a phrase.
- The rule of the world costs somebody something, and we see who pays.
- Exact, small, funny details. At least one laugh, also in a sad story.
- The twist explains line 1 completely, was in plain sight, and shows a person we judged wrongly in a new way. Then one last step further: a final line that is short, quotable and gives the first line a new meaning.
- A rule of the world, if there is one, is said once, is simple, and is never broken.
- Somebody watching has to think of ONE person they know and send it to them: a dad, a sister, a best friend, a grandma, a partner. Build the story on a true, everyday thing between two such people that everybody recognises.
- Colourful and playful: bright places, odd jobs, funny props, people you would like to meet.
- Words and pictures agree. A colour is only named if it matters, and then somebody wears exactly that.
WHAT RUINS THEM
- Chopped-up fragments, poetic riddles, a last line that needs explaining, an ending without any hope or laugh.
- Morals said out loud, motivational talk, billionaires in disguise, abandoned houses, dreams, coincidence, twists nobody could guess even looking back, an ending that does not answer the beginning.
- Politics, religion, crime, violence, sex, self-harm, real people, brands, asking for likes, shares or follows."""
S,ARR,OBJ=W.STR,W.ARR,W.OBJ
FORM=OBJ(what_really_happened=ARR(S),wrong_idea=S,twist=S,last_line=S,cast=ARR(OBJ(name=S,role=S,number=dict(type='integer'),same_skin_as=S)),paper=ARR(S),title=S,cover_line_1=S,cover_line_2=S,say=S,ask=S,narrator=dict(type='string',enum=['young man','woman','old man']),lines=ARR(S))
MARKS=['hook','send_it','curiosity','originality','emotion','twist','logic','natural_speech','pictures','ending','overall'];VER=OBJ(what_happened=S,contradictions=S,confusing=S,same_as_earlier=S,**{k:dict(type='integer') for k in MARKS},note=S)
hand=lambda:tvoice.blocks('usa.txt');stories=insta.blocks
def concepts():
    o=[]
    for l in open('usa_concepts.txt',encoding='utf8'):
        q=l.rstrip('\n').split('|')
        if len(q)==13 and l[0]!='#': o.append(dict(id=q[1],cat=q[0],premise=q[2],hook=q[3],picture=q[4],question=q[5],people=q[6],twist=q[7],feeling=q[8],ending=q[9],score=sum(map(int,q[12].split()))))
    return o
LEARN=''
def words(b): return 'TITLE: '+W.title(b)+'\n'+'\n'.join('- '+l for l in W.spoken(b).split('\n'))
def tell(c):
    V=TC.vocab();ex=random.sample(hand(),2)
    return RULES+'\n\nTWO GOOD ONES (learn the craft, reuse nothing; " / " is a cut to a new picture)\n\n'+'\n\n'.join(map(words,ex))+('\n\nWHAT OUR VIEWERS LIKED SO FAR (follow it where it fits)\n'+LEARN if LEARN else '')+'\n\nALREADY TOLD, stay away from: '+'; '.join(W.title(b) for b in stories()[-300:])+f"""

YOUR TASK, a {CAT[c['cat']]}
{c['id']}: {c['premise']} First line idea: {c['hook']} First picture: {c['picture']}. Question: {c['question']} People: {c['people']}. Twist: {c['twist']} Ending: {c['ending']}.
Improve anything that is weak. It can only be shown in: a suburb street, a high school hallway, a diner, a hospital room, a living room with a kitchen table, a bedroom with a window, a bright candy shop, a neon game arcade, a summer fair with a big wheel and a fortune machine, an old town square, a path, a beach. Use at least one of candy shop, arcade, fair or beach when it fits. Over any head a short label can float (a number, a price, an age, DAY 3). Things people can hold: {', '.join(sorted(V['props']-W.STAIRS['props']))}. What cannot be shown is said, with a face as the picture.
JSON: cast 2 to 6 people, name one short word in small letters (never crowd), role one of {', '.join(sorted(V['roles']))}, number 1 to 40, same_skin_as another name for family or a younger self, else "". paper: exactly 3 very short texts if a letter or note is read, else empty. title 3 to 7 words in capitals. cover lines: one hook together, each at most 16 characters. say: caption, 1 or 2 true, curious sentences without a spoiler. ask: one honest question people want to answer. lines: 11 to 16 narrated lines, each cut into 1 to 4 pieces with " / " where the picture changes, 115 to 150 spoken words and 28 to 37 pieces in total, count them. Speech in straight double quotes."""
def skeleton(j,n):
    j2=dict(cast=[dict(q,who='') for q in j['cast']],paper=j.get('paper'),part1={k:j[k] for k in('title','cover_line_1','cover_line_2','say','ask','lines')});j2['part2']=j2['part1']
    b=W.skeleton(j2,'t999')[0].replace('#t999a|',f'#{n}|',1);b=re.sub(r'\nnext:.*','',b);v={'woman':'Aoede','old man':'Charon'}.get(j.get('narrator'));return b.replace('\ncast:',f'\nvoice: {v}\ncast:',1) if v else b
def problems(b):
    P=[p for p in TC.check(b) if not((m:=re.search(r': (\d+) spoken words',p)) and 100<=int(m[1])<=170 or (m:=re.search(r': (\d+) cuts',p)) and 24<=int(m[1])<=45)]
    return P+[f'the word "{m[0]}" is not allowed' for m in W.BAN.finditer(b)]
def guide():
    g=W.guide().replace("#t500a|TITLE","#u500|TITLE").replace("Each part is text like this","The story is text like this").replace("next: is next on this page      (part a only)\n","voice: Aoede      (only if it is already there)\n")
    g=re.sub(r'est NAMES:.*',"est NAMES: street, porch and bus for place street · fair, wheel (the big wheel) and fortune (the fortune machine, a person beside it stands @-601.8,-.7,-60) for place fair · candy · arcade · diner · school · ward and photos (a wall of framed photographs) for place ward · home · window, inwin, bed, paper for place room only (every note is shown as: room day est:paper in | | )",g)
    return g+"""
MORE PLACES (x near 600, just like room, one person @599.4,.2,0 close, @599.5,-.3,0 mid or full): ward (hospital, a bed @bed), diner, school (hallway), home (living room), candy (candy shop), arcade (neon games; act play with +joystick). fair (outdoors) uses the same numbers as street. street: one @-600,1.4,0 · two a@-600.42,1.5,45 b@-599.6,1.5,-45 with two@a>b a-50 d.85 f40 · walking along the sidewalk @-601.5,1.6,70
Everybody has two arms and two legs. Somebody who cannot stand or walk is always shown in bed (@bed) or close up (cu), never standing.
CLOTHES: a line  wear: name=colour-thing,colour-thing name=colour-thing  under cast sets them, for example wear: kay=blue-dress dad=red-cap. Colours: red blue navy green yellow orange purple pink white black brown grey gold teal. Things: dress shirt pants skirt cap hair shoes glasses scarf cape bow suit crown headphones apron. If the words name a colour of clothes or hair, this line MUST say the same, for the same person, who is in the picture. Any other colour word is not allowed in the words.
about: one line under say, 4 to 9 plain words people would search for, no spoiler, like  about: a dad, his son and a secret at the arcade
In room, ward, diner, school, home, candy, arcade, street and fair use two@a>b with a NEGATIVE angle, a on the left facing 45, b on the right facing -45. No stairs= is needed.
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
            l=re.sub(r'(> (?:room|ward|diner|school|home|candy|arcade|street|fair|beach) .*?two@\w+>\w+ (?:.*? )?)a(\d)',r'\1a-\2',l) if ' a180' not in l else l
        elif l.startswith('N '): l='N '+re.sub(r'\s+/\s+',' / ',l[2:]).strip(' /')
        elif l.startswith('cover:'): l='cover: '+'|'.join(x.strip() for x in l[6:].split('|'))
        o.append(l)
    b=W.fix('\n'.join(o));return b if len(W.spoken(b).split())>=.7*len(W.spoken(old).split()) else old
def judge(b):
    r=random.choice(hand());j=W.js(W.ask('You are the strictest story editor of an animation studio for American viewers. You turn most stories down.\n\nThis one was made, it is an 8 to 9 everywhere:\n\n'+words(r)+'\n\nThis one was refused, a 2 to 3 everywhere:\n\n'+W.WEAK+'\n\nEARLIER STORIES: '+'; '.join(W.title(x)+': '+W.head(x,'say') for x in stories()[-200:])+'\n\nJUDGE THIS ONE\n\n'+words(b)+"""

what_happened: two sentences, only from what is said. contradictions: facts that do not agree, or anything in line 1 that the ending does not explain, else "". confusing: any line a twelve-year-old would not follow on first hearing, else "". same_as_earlier: title of an earlier story ONLY if somebody who saw it would guess this ending in advance because the hidden fact is the same one; a similar feeling, a kind parent or a similar setting is not enough, else "". Whole numbers 1 to 10: hook, send_it (would a viewer send this to one certain person at once), curiosity, originality, emotion (feeling or laughter), twist (surprising and fair), logic, natural_speech, pictures, ending, overall. 8 means publish today. Do not be kind. note: exactly what to change, at most 120 words.""",.2,VER));s={k:int(j[k]) for k in MARKS};f=[str(j.get(k) or '') for k in('contradictions','confusing')]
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
    if not drawn: b=tidy(W.ask('You are the director of narrated 3D films with toy-like people.\n\n'+guide()+'\n\n'+ex+'\n\nYOUR TASK. Put one > line under each N line for every piece of it. Keep the words. Set cover: to the shot with the strongest face. Answer with the complete story as plain text in this format, nothing else.\n\n'+b,.7),n,b)
    if '\n>' in b: keep(b)
    for go in range(4):
        P=problems(b)
        if not P: return b,s
        say(f'  repair {go+1}: {len(P)}, first: {P[0][:140]}');x=tidy(W.ask('You repair a story file.\n\n'+guide()+'\n\n'+ex+'\n\nTHE FILE\n\n'+b+'\n\nPROBLEMS (shots are counted from 0)\n- '+'\n- '.join(P[:50])+'\n\nRepair them, change nothing else, answer with the complete file as plain text.',.3),n,b)
        if len(problems(x))<=len(P): b=x
    P=problems(b)
    if P: raise W.Bad(f'{len(P)} mistakes left: {P[0][:100]}')
    return b,s
def mend(N,say=print):
    """stories that were held back because the picture showed something else than the words said"""
    for i,w in list((insta.S.get('wrong') or {}).items()):
        f,b=next(((f,b) for f in insta.BANKS for b in tvoice.blocks(f) if insta.ident(b)==i),(None,None))
        if not b or i in insta.S['used'] or insta.sha(b)!=w['text'] or N.setdefault('mends',{}).get(i,0)>=3: continue
        N['mends'][i]=N['mends'].get(i,0)+1;x=tidy(W.ask('You repair a story file. In the finished film some pictures did not show what the words said.\n\n'+guide()+'\n\nTHE FILE\n\n'+b+'\n\nWRONG (shots are counted from 0)\n- '+'\n- '.join(w['note'])+'\n\nRepair the wear: line, the cast, the shots, or take the detail out of the words. Change nothing else, answer with the complete file as plain text.',.3),i,b);P=problems(x);say('repair of',i,'after the picture check:',P[:1] or 'done')
        if not P and x!=b: t=open(f).read();W.store(f,t.replace(b,x,1))
def study(N):
    global LEARN
    p='insta_learn.json'
    if not os.path.exists(p): return
    d=json.load(open(p));LEARN=d.get('lessons','');T={insta.ident(b):b for b in stories()};R=sorted(((r.get('views') or r.get('reach') or 25*(r.get('likes') or 0))+60*(r.get('comments') or 0)+40*(r.get('shares') or 0)+20*(r.get('saved') or 0),i,r) for i,r in d['reels'].items() if i in T)[::-1]
    if len(R)<8 or len(R)-d.get('learned',0)<5: return
    n=max(3,len(R)//3);L=lambda q:'\n'.join(f"- {W.title(T[i])}: first line \"{W.spoken(T[i]).splitlines()[0]}\" {r}" for _,i,r in q)
    j=W.js(W.ask('Reels with their Instagram numbers two days after posting (watch time in milliseconds).\n\nBEST\n'+L(R[:n])+'\n\nWEAKEST\n'+L(R[-n:])+'\n\nBELIEVED SO FAR\n'+(LEARN or 'nothing')+'\n\nrules: at most 6 short concrete rules for the next stories (first line, subject, tone, title) that these numbers support. Few numbers mean careful rules: chance is likely. Never a rule to repeat a story.\nideas: 12 completely new concepts in the direction viewers liked, but in different categories '+json.dumps(CAT)+'. Not: '+'; '.join(c['id'] for c in concepts()),.7,OBJ(rules=ARR(S),ideas=ARR(OBJ(category=S,title=S,premise=S,hook=S,first_picture=S,question=S,people=S,twist=S,feeling=S,ending=S,sequel=S,why_us=S)))))
    d['lessons']=LEARN='\n'.join('- '+W.flat(r)[:200] for r in (j.get('rules') or [])[:6]);d['learned']=len(R);W.store(p,json.dumps(d,ensure_ascii=False,indent=1));add(j.get('ideas') or []);print('learned:\n'+LEARN)
def add(I):
    have={c['id'].lower() for c in concepts()};o=[]
    for x in I:
        try: q=[x['category'].strip()[:1].upper()]+[W.flat(x[k]) for k in('title','premise','hook','first_picture','question','people','twist','feeling','ending','sequel','why_us')]
        except (KeyError,AttributeError): continue
        if q[0] in CAT and all(q) and q[1].lower() not in have and not W.BAN.search(' '.join(q)): o.append('|'.join(q)+'|17 13 13 12 13 8 5 4')
    open('usa_concepts.txt','a',encoding='utf8').write(''.join(l+'\n' for l in o));print(len(o),'new ideas')
def invent():
    add(W.js(W.ask(RULES+'\n\nInvent 20 completely new story concepts, spread over these categories: '+json.dumps(CAT)+('\n\nViewers liked\n'+LEARN if LEARN else '')+'\n\nNot any of these: '+'; '.join(c['id'] for c in concepts()),1.0,OBJ(ideas=ARR(OBJ(category=S,title=S,premise=S,hook=S,first_picture=S,question=S,people=S,twist=S,feeling=S,ending=S,sequel=S,why_us=S))))).get('ideas') or [])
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
            last=[N['made'][k]['cat'] for k in list(N['made'])[-3:]];d=N.get('draft') or {};c=next((x for x in C if x['id']==d.get('concept')),None) or max(C,key=lambda c:c['score']-15*(c['cat'] in last));d=d if d.get('concept')==c['id'] else {};n=f"u{max([499]+[int(k[1:]) for k in N['made']])+1}";print(n,c['id'],flush=True)
            try:
                b,s=write(c,n,lambda *q:print(*q,flush=True),lambda b:N.update(draft=dict(concept=c['id'],text=b)),re.sub(r'^#u\d+',f'#{n}',d['text']) if d.get('text') else None);t=open(BANK).read().rstrip() if os.path.exists(BANK) else '';W.store(BANK,(t+'\n\n' if t else '')+b+'\n');N['made'][n]=dict(concept=c['id'],cat=c['cat'],scores=s);made+=1;print('  accepted',flush=True)
                if a.show: print(b)
            except W.Bad as e: N['dropped'][c['id']]=str(e);print('  thrown away:',e,flush=True)
            N['tried'].append(c['id']);N.pop('draft',None);save()
    except W.Quota as e: print('Stopping for now:',e)
    save();print(made,'new,',len(insta.queue()),'waiting,',W.CALLS[0],'requests')
if __name__=='__main__': main()
