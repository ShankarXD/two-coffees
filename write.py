"""Writes new stories for the bank (stories.txt) from plan.json with an open model running locally (Ollama). Each story is checked
for shape, length, sense and similarity to every earlier story; weak ones are thrown away.   python3 write.py --keep 40 --max 12 --minutes 300"""
import json,re,sys,time,random,urllib.request,urllib.error,os,argparse
from parse import parse
A=argparse.ArgumentParser();A.add_argument('--keep',type=int,default=60);A.add_argument('--max',type=int,default=12);A.add_argument('--minutes',type=float,default=300);A.add_argument('--model',default=os.environ.get('MODEL','gemma4:12b'));A.add_argument('--show',action='store_true');A.add_argument('--bar',type=int,default=0);a=A.parse_args()
HAND=open('hand.txt').read();SERIES=open('series.txt').read();BANK='stories.txt';bank=open(BANK).read() if os.path.exists(BANK) else '';PL=json.load(open('plan.json'))
W=json.load(open('writer.json')) if os.path.exists('writer.json') else dict(next=0)
used=json.load(open('state.json'))['used'] if os.path.exists('state.json') else []
WHERE=dict(rooftop='a rooftop cafe at dusk',beach='a beach table at sunset',rain='a cafe window on a rainy night',park='an autumn park',kitchen='their kitchen at midnight',station='a snowy train platform')
CAT={'tragedy':'h071 h078 h080 h077'.split(),'winback':'h074 h059 h057 h081'.split(),'fix':'h072 h073 h082 h063'.split(),'sweet':'h070 h079 h076 h051'.split()}
blocks=lambda t:[b.strip() for b in re.split(r'\n(?=#)','\n'+t.strip()) if b.strip()]
H={b[1:5]:b for b in blocks(HAND)}
KEY=os.environ.get('GEMINI_API_KEY','');G='https://generativelanguage.googleapis.com/v1beta';MODELS=[];REST={};PLAIN=set()
def http(u,d=None,h={}):
    r=urllib.request.Request(u,json.dumps(d).encode() if d else None,{'Content-Type':'application/json',**h});return json.load(urllib.request.urlopen(r,timeout=150 if KEY else 2400))
def models():
    """Newest full-size Flash model first, then older ones, so a retired model never stops the writer."""
    if not MODELS:
        for m in http(G+'/models?pageSize=300',h={'x-goog-api-key':KEY})['models']:
            z=re.fullmatch(r'models/gemini-(\d+(?:\.\d+)?)-flash(-preview)?(-lite)?(?:-preview)?',m['name'])
            if z and 'generateContent' in m['supportedGenerationMethods']: MODELS.append((bool(z[3]),-float(z[1]),bool(z[2]),m['name']))
        MODELS.sort();MODELS[:]=[m for m in MODELS if not m[0]] or MODELS;print('models:',[m[-1][7:] for m in MODELS],flush=True)
    return [m[-1] for m in MODELS]
class Quota(Exception): pass
def ask(p,temp=.9,n=900,fmt=None,think=False):
    if KEY:
        if fmt: p+='\n\nAnswer only with JSON that follows this schema: '+json.dumps(fmt)
        for go in range(4):
            for m in models():
                if REST.get(m,0)>time.time(): continue
                try:
                    r=http(f'{G}/{m}:generateContent',dict(contents=[dict(role='user',parts=[dict(text=p)])],generationConfig=dict(temperature=temp,maxOutputTokens=24000,**(dict(responseMimeType='application/json',**(dict(responseJsonSchema=fmt) if m not in PLAIN else {})) if fmt else {}))),{'x-goog-api-key':KEY})
                    t=''.join(q.get('text','') for q in r['candidates'][0]['content'].get('parts',[]) if not q.get('thought'))
                    if t.strip(): time.sleep(5);return t
                except urllib.error.HTTPError as e:
                    b=e.read().decode()[:200].replace(KEY,'***');print('  ',m,e.code,b.replace('\n',' ')[:120],flush=True)
                    if e.code in(400,401,403) and 'key' in b.lower(): raise SystemExit('Google did not accept the Gemini key. Run the connect tool again.')
                    
                    if e.code==400 and fmt and m not in PLAIN: PLAIN.add(m);continue
                    REST[m]=time.time()+(240 if e.code in(429,500,503) else 9e9)
                except (KeyError,IndexError): print('  ',m,'empty answer',flush=True)
                except (OSError,ValueError) as e: print('  ',m,'no answer:',repr(e)[:80],flush=True);REST[m]=time.time()+240
            time.sleep(75)
        raise Quota('every model is busy')
    d=dict(model=a.model,prompt=p,stream=False,think=think,keep_alive='30m',options=dict(temperature=temp,top_p=.95,num_predict=n,num_ctx=8192,seed=random.randrange(1<<30)))
    if fmt: d['format']=fmt
    return http(os.environ.get('OLLAMA','http://127.0.0.1:11434')+'/api/generate',d)['response']
RULES="""You write 33-second spoken stories about two adults, Maya and Leo, for a video that must make strangers stop scrolling and then cry, smile, or call someone.
HOW THE GOOD ONES WORK
- Very simple English. A twelve-year-old, or someone whose English is basic, understands every line the first time they hear it. Short sentences, common words.
- One BIG event with high stakes: a wedding, a secret, a hospital, a lie, a goodbye, a second chance. Never a small habit and never a counting puzzle.
- One concrete event, not a general mood. Something was done, hidden, kept, counted or bought. A viewer hearing it once, with no context, understands exactly what happened.
- Line 1 starts mid-crisis with a fact or an accusation. Line 2 or 3 hits harder: a confession or a shocking fact that makes us ask why.
- It gets more intense with every line: each answer raises a worse question. Around line 7 one plain sentence turns the story over. Then the LAST line that Maya or Leo speaks is the biggest shock of all: one short, simple sentence nobody saw coming, that changes everything before it and makes perfect sense. Nothing after it explains it.
- People answer the line before. They use short, ordinary words. They hide feelings behind small practical things, then crack once.
- The Narrator closes with 5 to 10 words that let the shock land, like: And every Thursday, he does. Never a lesson that repeats the story.
WHAT RUINS THEM
- Vague talk: being seen, being a ghost, a team, looking at each other, safe, silence, space, noise, the past, waiting for a sign.
- A clever line that does not follow from the one before. A turn nobody can follow. Explaining the feeling.
- Numbers that need explaining, inside jokes, metaphors. Poetry words, stage directions, quotation marks, brands, religion, politics, sex, abuse, suicide or self-harm.
- Winning someone back by begging or pressure. It works only by owning the mistake and having changed something real."""
def solo(p): return {'-':'Both sit at the table and talk to each other.','L':'Maya has died. Only Leo is there, talking to us. Every Maya line is a real recording, message or note of hers that Leo plays or reads: it must sound like her, alive, not knowing. Leo has at least 6 lines, Maya 3 or 4.','M':'Leo has died. Only Maya is there, talking to us. Every Leo line is a real recording, message or note of his that Maya plays or reads: it must sound like him, alive, not knowing. Maya has at least 6 lines, Leo 3 or 4.'}[p['solo']]
def show(b):
    h,*l=b.split('\n');return 'HOOK: '+h.split('|')[4]+'\n'+'\n'.join({'M':'Maya: ','L':'Leo: ','N':'Narrator: '}[x[0]]+re.sub(r'^[*=]\s*','',x[6:]) for x in l)
def draft(p):
    ex=random.sample(CAT[p['cat']],3)
    pr={'-':'','ring':' A ring in a small box appears.','book':' A small notebook appears, and we can read one page of it.','letter':' A handwritten note appears, and we can read it.','phone':' A phone with messages appears, and we can read it.'}[p['prop']]
    q=(RULES+'\n\nTHREE GOOD ONES (learn the craft, never reuse their events, numbers or lines)\n\n'+'\n\n'.join(show(H[e]) for e in ex)+f"""

YOUR TASK
What it starts from: {p['sit']}.
What turns out to be true: {p['turn']}.
Place: {WHERE[p['set']]}. {solo(p)}{pr}
Bend both parts freely, swap he and she, or change them, until it is ONE simple, believable, high-stakes event that a tired person understands on first hearing. If the two parts do not fit together, keep the first and invent a better truth. No habits, no cups of coffee or tea, no counting.
Plan silently: what happened, in order? What do we wrongly believe at first, and which plain sentence turns it? Does line 1 make a stranger ask why?
Then answer with 11 or 12 lines as Maya:/Leo:, then one line as Narrator:. 88 to 104 spoken words in total, each line at most 15 words.""")
    return q if KEY else ask(q,.85,6000,think=True)
SCH=dict(type='object',properties=dict(chip=dict(type='string'),hook=dict(type='string'),lines=dict(type='array',items=dict(type='object',properties=dict(who=dict(type='string',enum=['Maya','Leo','Narrator']),feeling=dict(type='string',enum=['angry','sad','surprised','warm','happy']),text=dict(type='string')),required=['who','feeling','text'])),prop_line=dict(type='integer'),hands_line=dict(type='integer'),written_on_prop=dict(type='array',items=dict(type='string')),end_card=dict(type='array',items=dict(type='string')),question=dict(type='string')),required=['chip','hook','lines','prop_line','hands_line','written_on_prop','end_card','question'])
def cast(d,p,rid,once=False):
    pr={'-':'There is no prop: prop_line 0, written_on_prop empty.','ring':'prop_line = the line number where the ring box is shown. written_on_prop empty.','book':'prop_line = the line number where we look at the notebook. written_on_prop = 3 to 6 very short lines of that page.','letter':'prop_line = the line number where we look at the note. written_on_prop = the note itself in 3 to 6 very short lines.','phone':'prop_line = the line number where we look at the phone. written_on_prop = 3 to 5 very short messages; put > before messages sent by the person holding the phone.'}[p['prop']]
    fix='Keep the lines as they are, but fix any line that is vague, unclear or does not follow, and cut until the whole is 88 to 104 spoken words, each line at most 15 words, 11 or 12 lines plus the last one by the Narrator.'
    head=d+'\n\nGive only the finished story, as JSON.' if once else 'Turn this story into JSON. '+fix+'\n\n'+d[-2600:]
    j=json.loads(ask(head+f"""

chip: 2 to 4 words that say who they are to each other at this moment, and must match the story, like MARRIED 6 YEARS, WIDOWED AT 34, ENGAGED, EX, 3 YEARS AGO.
hook: 4 to 8 words that raise a question without giving away the turn, like SHE CAME TO LEAVE HIM or HE KEPT THE RING FOR 3 YEARS.
{pr} Each written line has at most 20 characters and matches the story.
hands_line: the line number near the end where they take each other's hands, or 0 if they do not{'' if p['solo']=='-' else ' (0 here)'}.
end_card: two parts of 1 to 3 words each that together make one short call to the viewer, like CALL THEM / TONIGHT or WOULD YOU / FORGIVE HIM? Never ask for tags, likes, shares, saves, follows or votes
question: a short question for the comments, answerable in one line.""",.9 if once else .4,1200,SCH))
    F=dict(angry='a',sad='s',surprised='u',warm='r',happy='h');L=j['lines'];n=len(L);T=[74,84,90,78,86,82,90,84,93,86,92,95,90,94]
    ls=[f"{l['who'][0]} {F[l['feeling']]}{T[min(i,13)]} {'* ' if i+1==j['prop_line'] and p['prop']!='-' else '= ' if i+1==j['hands_line'] and p['solo']=='-' and i+1<n else ''}{l['text']}" for i,l in enumerate(L)]
    return '|'.join(['#'+rid,p['set'],p['solo'],re.sub(r'[^A-Z0-9 ,]','',j['chip'].upper()).strip()[:26] or p['chip'],j['hook'].replace('|',' '),p['prop'],';'.join(x.replace(';',',').replace('|','')[:24] for x in j['written_on_prop'][:7]) or '-',';'.join(x.strip(' /') for x in j['end_card'][:2]),j['question'].replace('|',' ').replace('\n',' ')])+'\n'+'\n'.join(ls)
BAN=re.compile(r"\b(suicid|kill(?:ed|ing)? (?:my|your|him|her)self|overdose|self-harm|rape|abus|sex|naked|soul|forever|destiny|universe|shatter|whisper|tapestry|god|jesus|allah|trump|biden|facebook|instagram|netflix|tag (?:the|your|a|some)|share this|save this|like if|follow (?:us|for)|tinder|uber|google)",re.I)
words=lambda t:re.findall(r"[a-z']+",t.lower())
def grams(t,n=5): w=words(t);return {tuple(w[i:i+n]) for i in range(len(w)-n+1)}
def body(b): return ' . '.join(re.sub(r'^[MLNTP] \w\d\d [*=]?\s*','',l) for l in b.split('\n')[1:])
OLD=[];
def remember(b): OLD.append((b.split('|')[4],grams(body(b)),words(b.split('\n')[-1][6:])))
for b in blocks(HAND)+blocks(SERIES)+blocks(bank): remember(b)
def tidy(t,p,rid):
    t=t.replace('’',"'").replace('“','').replace('”','').replace('"','').replace('—',', ').replace('–',', ').replace('…','...').replace('**','');
    ls=[l.strip() for l in t.split('\n') if l.strip() and not l.startswith('```')];h=ls[0].split('|');assert len(h)==9,'header has %d parts'%len(h)
    h[0]='#'+rid;h[1]=p['set'];h[2]=p['solo'];h[3]=h[3].strip().upper()[:26] or p['chip'];h[4]=h[4].strip().upper().rstrip('.');h[5]=p['prop'];h[7]=h[7].upper()
    note=[x.strip() for x in h[6].split(';')]
    if p['prop'] in('-','ring'): h[6]='-'
    else: assert 2<=len(note)<=8 and max(map(len,note))<=24,'note';h[6]=';'.join(note[:7])
    e=[x.strip() for x in h[7].split(';')][:2];assert len(e)==2 and max(map(len,e))<=19,'end card';h[7]=';'.join(e);assert 2<=len(h[4].split())<=11 and len(h[4])<=58,'hook'
    out=[];star=hand=False
    for l in ls[1:]:
        m=re.match(r'^([MLN])\s*:?\s*([asurh])\s*(\d\d)\s*([*=]?)\s*(.+)$',l);assert m,'line: '+l[:50];w,e,k,f,x=m.groups();x=re.sub(r'\s+,',',',re.sub(r'\s+',' ',re.sub(r'\([^)]*\)','',x))).strip(' *=')
        assert re.match(r"^[A-Za-z0-9 ,.?!'\-:;&$%]+$",x),'odd characters: '+x;f='' if(f=='*' and(star or p['prop']=='-')) or(f=='=' and(hand or p['solo']!='-')) else f;star|=f=='*';hand|=f=='='
        if x[-1] not in '.?!': x+='.'
        out.append([w,e,min(97,max(70,int(k))),f,x])
    assert 10<=len(out)<=14,'%d lines'%len(out);assert out[-1][0]=='N' and all(o[0]!='N' for o in out[:-1]),'narrator must close';assert out[0][0]!='N'
    if p['prop']!='-': assert star,'prop never shown'
    n=[len(o[4].split()) for o in out];assert 78<=sum(n)<=122,'%d words'%sum(n);assert max(n)<=18,'line too long';assert 4<=n[-1]<=15,'closing line'
    if p['solo']=='-': assert min(sum(o[0]==w for o in out) for w in 'ML')>=4,'one-sided'
    # the arc is enforced here: 70s hook, a spike by line 3, a dip, then climbing peaks
    ks=[o[2] for o in out];ks[0]=min(80,ks[0]);j=1 if ks[1]>=ks[2] else 2;ks[j]=max(90,ks[j]);ks[3]=min(82,ks[3]) if j==2 else ks[3]
    if j==1: ks[2]=min(82,ks[2])
    for i in range(1,len(ks)-1):
        if ks[i]<80 and ks[i-1]<80 and i>1: ks[i]=86
    if max(ks[6:-1])<93: q=6+max(range(len(ks[6:-1])),key=lambda z:ks[6+z]);ks[q]=95
    ks[-1]=96
    for o,k in zip(out,ks): o[2]=k
    b='|'.join(h)+'\n'+'\n'.join(f"{w} {e}{k} {f+' ' if f else ''}{x}" for w,e,k,f,x in out)
    m=BAN.search(b);assert not m,'word: '+(m and m.group(0) or '');g=grams(body(b));hk=set(words(h[4]))
    for oh,og,ol in OLD:
        assert len(g&og)<=2,'repeats '+' / '.join(' '.join(z) for z in list(g&og)[:3]);u=set(words(oh));assert len(hk&u)/max(1,len(hk|u))<.7,'same hook as '+oh
        z=set(ol);y=set(words(out[-1][4]));assert len(z&y)/max(1,len(z|y))<.6,'same ending'
    parse(b);return b
WEAK="""HOOK: THE TWO CUPS
Leo: I still set out two cups every single morning.
Maya: I thought you were just being a polite ghost.
Leo: I never stopped making the space for you.
Maya: I actually set the other cup out too.
Leo: I was too busy looking at the empty chair.
Narrator: Sometimes the hardest part is waiting for a sign."""
def judge(b):
    """Scored against stories we know work (8) and one we know does not (3), because a bare 1 to 10 drifts far too low."""
    p=dict(solo=b.split('|')[2]);note=b.split('|')[6];ref=[H[k] for k in('h073','h082','h072') if not b.startswith('#'+k)][:2]
    r=ask('You choose scripts for 33-second emotional videos that ordinary people watch on their phones. Simple words and a warm closing sentence are wanted here.\n\nTHESE TWO WERE ACCEPTED, each is an 8:\n\n'+'\n\n'.join(show(x) for x in ref)+'\n\nTHIS ONE WAS REFUSED, it is a 3, because nothing happens and the lines do not answer each other:\n\n'+WEAK+'\n\nNOW SCORE THIS ONE on the same scale.\n'+solo(p)+'\n\n'+show(b)+(('\n\nWritten on the '+b.split('|')[5]+': '+note.replace(';',' / ')) if note!='-' else '')+"""

what_happened: the story in one sentence. contradiction: quote any line that contradicts another, belongs to the wrong speaker, or would confuse a twelve-year-old; empty if none. Then sense (clear and consistent on first hearing), hook (a stranger wants the next line after line 2) feeling (would move people) and ending (the last line spoken by Maya or Leo is a real surprise that changes the story: 8 or more only if you did not expect it; 4 if it is just a kind sentence), each 1 to 10 on the scale above.""",.2,5000,dict(type='object',properties=dict(what_happened=dict(type='string'),contradiction=dict(type='string'),sense=dict(type='integer'),hook=dict(type='integer'),feeling=dict(type='integer'),ending=dict(type='integer')),required=['what_happened','contradiction','sense','hook','feeling','ending']));j=json.loads(r);j['weakest_line']=str(j.get('contradiction') or '-');return j
# ---- two-part stories with more people than a couple
WHO=[('-','Maya (wife) and Leo (husband)'),('T:f',"Maya (wife), Leo (husband) and Tara, a woman who walks in: a sister, an old friend, a stranger, an ex"),('T:m','Maya (wife), Leo (husband) and Tom, a man who walks in: a brother, his best friend, her old boss, a stranger'),
('P:f:Mom','Maya, Leo, and Mom, an older woman heard only on the phone'),('L:f','Maya and Lea, two women who are best friends. Lea is she'),('T:f','Maya and Leo, a sister and her brother, and Tara, a woman they have never met'),('P:m:Dad','Maya, Leo, and Dad, an older man heard only on the phone'),
('M:m','Max and Leo, two men: brothers, or old friends who stopped talking. Max is he'),('-','Maya and Leo, two strangers who meet for the first time and turn out to be connected'),('T:m','Maya and Leo, a sister and her brother, and Tom, a man who knew their late father'),('L:f;T:m','Maya and Lea, two sisters, and Tom, the husband of one of them. Lea is she'),
('P:f:Grandma','Maya, Leo, and Grandma, heard only on the phone'),('L:f','Maya and Lea, a mother-in-law problem: Lea is the older sister of the husband. Lea is she'),('M:m;T:f','Max and Leo, two brothers, and Tara, the woman who raised one of them. Max is he')]
ARC={1:[78,84,90,84,92,86,90,88,92,93,92,94,95,96],2:[80,88,90,84,92,86,90,84,92,90,94,92,95,95]}
def names(sp): d=dict(q.split(':',1) for q in sp.split(';') if ':' in q);return ['Max' if d.get('M')=='m' else 'Maya','Lea' if d.get('L')=='f' else 'Leo']+([] if 'T' not in d else ['Tom' if d['T']=='m' else 'Tara'])+([d['P'].split(':')[1]] if 'P' in d else [])
def showp(b):
    h=b.split('\n')[0].split('|');n=names(h[9].replace('+',''));m={'M':n[0],'L':n[1],'N':'Narrator','T':next((x for x in n if x in('Tara','Tom')),''),'P':n[-1]};return f"HOOK: {h[4]}\n"+'\n'.join(m[x[0]]+': '+re.sub(r'^[*=]\s*','',x[6:]) for x in b.split('\n')[1:])
def pairs(t): B={b[1:].split('|')[0]:b for b in blocks(t)};return [(B[k],B[k[:-1]+'b']) for k in B if k[0] in'pq' and k[-1]=='a' and k[:-1]+'b' in B]
PSCH=lambda nm:dict(type='object',required=['timeline','first_belief','cliffhanger','final_surprise','chip','part1','part2'],properties=dict(timeline=dict(type='array',items=dict(type='string')),first_belief=dict(type='string'),cliffhanger=dict(type='string'),final_surprise=dict(type='string'),chip=dict(type='string'),**{f'part{k}':dict(type='object',required=['hook','lines','prop_line','written_on_prop','question']+(['end_card','narrator_recap','narrator_close'] if k==2 else []),properties=dict(hook=dict(type='string'),**({'narrator_recap':dict(type='string')} if k==2 else {}),lines=dict(type='array',items=dict(type='object',required=['who','feeling','text'],properties=dict(who=dict(type='string',enum=nm),feeling=dict(type='string',enum=['angry','sad','surprised','warm','happy']),text=dict(type='string')))),prop_line=dict(type='integer'),written_on_prop=dict(type='array',items=dict(type='string')),question=dict(type='string'),end_card=dict(type='array',items=dict(type='string')),**({'narrator_close':dict(type='string')} if k==2 else {}))) for k in(1,2)}))
NO=re.compile(r"\b(murder|gun|knife|stab|shot|brakes|poison|kidnap|stole a child|police|prison|jail|drunk|drugs?|casket|coffin|blackmail|hostage|affair|killed|bomb|explod|statute)",re.I)
# what the secret is about. One after the other, so that neighbouring stories never feel alike
THEME=["one of them reads a message on the other's phone, and gets it completely wrong", "someone kept coming to a place every week, and why", "money is missing from the shared account", "a name nobody in the family is allowed to say", "his mother and her, and the thing nobody dares to say", "a wedding guest who was never invited", "he comes home late every Thursday", "an apology that arrived twenty years late", "she finds a receipt for two", "a recipe, and who really wrote it", "an ex who writes at midnight", "a job somebody pretended to have", "a password that was changed", "a photograph with one person cut out", "a forgotten birthday, and what was behind it", "a birthday nobody will talk about", "she said she is fine, and she is not", "a song, and who it was written for", "a friend who never paid the money back", "a teacher who was not what the class believed", "he will not meet her parents, and why", "a phone number that still works", "they sleep in separate rooms, and the children noticed", "a child who asks one honest question", "a wedding budget, and who secretly paid", "a neighbour who hears everything", "she got the job in another city and hid it", "a promise made in a hospital waiting room", "a sister who was not invited", "a letter delivered to the wrong person", "a coat with something sewn inside", "two people who both think they were the one who was left", "an adoption, told at the wrong moment", "a language somebody secretly learned", "a competition somebody lost on purpose", "a train somebody missed on purpose", "a diary read by the wrong sister", "a friend who took the blame at school", "a grandmother's test for the new boyfriend", "a father who came to every match and hid", "an old video nobody finished watching", "a uniform, and the day it was taken off", "a bride who asks the wrong person to stand up", "twins who swapped one day of their lives", "a stranger who knows her childhood nickname", "a chair that is always kept empty", "a voice on the radio", "a tattoo and the date in it", "a seat on a plane given away", "somebody who has been watering the plants on a grave"]
GROUP=dict(house=r"house|home|land|mortgage|deed|landlord|lease|rent",money=r"savings?|dollars?|debts?|bank|loan|cash|paid|money|cents?|dime",illness=r"hospital|sick|doctor|surgery|cancer|treatment|kidney|nurse")
def about(t): w=re.findall(r"[a-z]+",t.lower());return {g for g,x in GROUP.items() if sum(bool(re.fullmatch(x,q)) for q in w)>=3}
def crowded():
    """subjects that two or more of the last six two-part stories already used"""
    L=[about(body(x)+' '+body(y)) for x,y in pairs(bank)[-6:]];return {g for g in GROUP if sum(g in s for s in L)>=(1 if g=='house' else 2)}
LASTJ=['']
def pair(p,sp,who,rid,why=''):
    nm=names(sp);ex=random.sample(pairs(SERIES),3);pr='letter' if p['prop']=='book' else p['prop']
    q=(RULES.replace('You write 33-second spoken stories about two adults, Maya and Leo,','You write spoken stories in TWO PARTS of about 35 seconds each, about adults,').replace(' They hide feelings',' They hide feelings')+'\n\nTWO GOOD ONES (learn the craft, never reuse their events or lines)\n\n'+'\n\n'.join('PART 1\n'+showp(x)+'\nPART 2\n'+showp(y) for x,y in ex)+f"""

YOUR TASK
People: {who}. All are adults. Use exactly these names: {', '.join(nm)}.
The secret of this story is about: {THEME[W.get('th',0)%len(THEME)]}. Build ONE simple event around it, of the kind that happens in ordinary families.
{('Already used too often lately, so keep it out completely: '+', '.join(dict(house='houses, homes, land and rent',money='savings, debts, banks and paying for things',illness='illness and hospitals')[g] for g in sorted(crowded()))+'. ') if crowded() else ''}Nobody secretly buys something back.
No crime, police, prison, accidents, fires, faked deaths, stolen children or secret agents. Nobody is a villain: the painful thing was done out of love, fear or shame.
Place: {WHERE[p['set']]}.
PART 1: 12 or 13 lines, 82 to 104 words, no Narrator. It opens mid-crisis. {'Someone new speaks for the first time between line 4 and line 9 and changes everything. ' if 'T:' in sp or 'P:' in sp else ''}The LAST line is a cliffhanger: one short sentence that turns the story over and makes people need Part 2. It must be a real fact, never a trick.
PART 2: the Narrator first says in one sentence, at most 16 words, what happened, so a stranger can follow. Then 10 to 12 lines, then the last line spoken by a character is the biggest surprise of all: it answers the cliffhanger with something nobody expected, that makes perfect sense and moves people. Then one closing Narrator line of 5 to 11 words. 100 to 124 words in total.
Every line at most 17 words. Prefer things people do and say to each other over things that are bought or paid.

Answer with JSON, in this order.
timeline: what really happened, in 4 to 6 short facts in the order they happened, with who knew what. Every line you write later must agree with it.
first_belief: what the viewer wrongly believes during part 1. cliffhanger: the last line of part 1. final_surprise: the last line spoken in part 2, a fact nobody guessed that was hidden in plain sight earlier.
chip: 2 to 4 words that say who they are to each other, like BROTHER AND SISTER, MARRIED 7 YEARS, BEST FRIENDS.
hook, for each part: 4 to 8 words. Part 1 raises a question without giving away the turn. Part 2 promises the answer without telling it.
{'prop_line: 0 and written_on_prop: empty, in both parts.' if pr in('-',) else 'prop_line: in one part, the line number where we look at the '+pr+'; 0 in the other part. '+('written_on_prop empty.' if pr=='ring' else 'written_on_prop, for that part = 3 to 5 lines of at most 20 characters.')}
lines: only the characters, never the Narrator. In part 2 the Narrator's first sentence goes in narrator_recap and his closing sentence in narrator_close.
end_card (part 2 only): two parts of 1 to 3 words that together ask or tell the viewer one thing, like WOULD YOU / FORGIVE HIM?
question, for each part: one short question for the comments. For part 1, let people guess. Never ask for tags, likes, shares, saves, follows or votes."""+(f'\n\nYour last attempt was refused: {why}. '+(f'Here is that draft:\n{LASTJ[0][:7000]}\n\nKeep what works, repair the problem everywhere it shows, check every line against the timeline, and give the full JSON again.' if LASTJ[0] else 'Write a better one.') if why else ''))
    t=ask(q,.7 if why and LASTJ[0] else .9,2400,PSCH(nm));LASTJ[0]='';j=json.loads(t);LASTJ[0]=json.dumps(j);F=dict(angry='a',sad='s',surprised='u',warm='r',happy='h');out=[];chip=re.sub(r'[^A-Z0-9 ,]','',j['chip'].upper()).strip()[:26]
    cl=lambda x,n=99:re.sub(r'\s+',' ',x.replace('|',' ').replace(';',',').replace('’',"'").replace('“','').replace('”','').replace('"','').replace('—',', ').replace('–',', ').replace(' ,',',')).strip()[:n]
    code={n:c for n,c in zip(nm,'ML')};code.update({n:('T' if n in('Tara','Tom') else 'P') for n in nm[2:]});code['Narrator']='N';late=False
    for k in(1,2):
        x=j[f'part{k}'];L=[l for l in x['lines'] if l.get('text','').strip() and l['who'] in nm]
        if k==2: L=[dict(who='Narrator',feeling='sad',text=x['narrator_recap'])]+L+[dict(who='Narrator',feeling='warm',text=x['narrator_close'])]
        if x['prop_line']: tl=x['lines'][min(len(x['lines']),max(1,x['prop_line']))-1];x['prop_line']=L.index(tl)+1 if tl in L else 0
        note=[cl(z,24) for z in x['written_on_prop'] if z.strip()][:6];pl=x['prop_line'] if pr=='ring' or (pr!='-' and 2<=len(note)) else 0;pl=pl if 1<=pl<=len(L) and L[pl-1]['who']!='Narrator' else 0;ls=[]
        for i,l in enumerate(L):
            t=cl(l['text'],200);t+='' if t[-1] in '.?!' else '.';assert re.match(r"^[A-Za-z0-9 ,.?!'\-:&$%]+$",t),'odd characters: '+t;assert len(t.split())<=22,'line too long';ls.append(f"{code[l['who']]} {F[l['feeling']]}{ARC[k][min(i,13)]} {'* ' if i+1==pl else ''}{t}")
        w=[l[0] for l in ls];n=sum(len(l[6:].replace('* ','').split()) for l in ls);assert 9<=len(ls)<=16,f'part {k}: {len(ls)} lines';assert (64 if k==1 else 80)<=n<=(120 if k==1 else 138),f'part {k}: {n} words'
        if k==1: assert 'N' not in w,'part 1 has a narrator'
        else: assert w[0]=='N' and w[-1]=='N' and w.count('N')==2,'part 2 narrator'
        assert w.count('M')>=2 and w.count('L')>=1,'one-sided';extra=set(w)&set('TP');late=late or bool(extra)
        spk=';'.join((z.replace('T:','T+:') if k==2 or w[0]=='T' else z) if z[0]!='T' or 'T' in w else '' for z in sp.split(';')).strip(';') or '-'
        e=[cl(z,19).upper() for z in x.get('end_card',[])][:2] if k==2 else [];assert k==1 or len(e)==2,'end card';h=cl(x['hook'],58).upper().rstrip('.');assert 2<=len(h.split())<=10,'hook'
        out.append('|'.join([f'#{rid}{"ab"[k-1]}',p['set'],'-',chip,h,pr if pl else '-',';'.join(note) if pl and pr!='ring' else '-',';'.join(e) or '-',cl(x['question'],120),spk])+'\n'+'\n'.join(ls))
    assert late or not re.search('[TP]:',sp),'the third person never speaks';both='\n'.join(out);old=about(both)&crowded();assert not old,'too many recent stories are about '+', '.join(old)+', tell a different one';m=BAN.search(both) or NO.search(both);assert not m,'it must be about ordinary life, without: '+(m and m[0] or '');g=grams(body(out[0])+' . '+body(out[1]))
    for oh,og,ol in OLD:
        assert len(g&og)<=2,'repeats '+oh;hk=set(words(out[0].split('|')[4]));u=set(words(oh));assert len(hk&u)/max(1,len(hk|u))<.7,'same hook as '+oh
    parse(both);return out
def judge2(o):
    x,y=random.choice([q for q in pairs(SERIES)])
    return json.loads(ask('You choose scripts for emotional two-part videos that ordinary people watch on their phones. Simple words are wanted.\n\nTHIS ONE WAS ACCEPTED, it is an 8:\n\nPART 1\n'+showp(x)+'\nPART 2\n'+showp(y)+'\n\nTHIS ONE WAS REFUSED, it is a 3, because nothing happens and the lines do not answer each other:\n\n'+WEAK+'\n\nNOW SCORE THIS ONE on the same scale.\n\nPART 1\n'+showp(o[0])+'\nPART 2\n'+showp(o[1])+"""

what_happened: both parts in one sentence. contradiction: first list to yourself what each person knew and when; then quote any line that contradicts another line or part, belongs to the wrong speaker, or would confuse a twelve-year-old; empty string if there is truly none. sense: clear, believable and consistent on first hearing; 5 or less if anything is contradicted. cliffhanger: the last line of part 1 makes people need part 2, and part 2 truly answers it. feeling: would move people. ending: the last line spoken by a character is a real surprise that fits (4 if it is just a kind sentence). Each 1 to 10 on the scale above.""",.2,5000,dict(type='object',required=['what_happened','contradiction','sense','cliffhanger','feeling','ending'],properties=dict(what_happened=dict(type='string'),contradiction=dict(type='string'),**{k:dict(type='integer') for k in('sense','cliffhanger','feeling','ending')}))))
for b in blocks(HAND)[:a.bar]: j=judge(b);print('bar',b.split('|')[0],j['sense'],j['hook'],j['feeling'],j['ending'],'| weak:',j['weakest_line'][:90],flush=True)
T0=time.time();made=0;fail=0;dry=0;W.setdefault('again',[]);W.setdefault('tries',{});W.setdefault('who',0)
def ids(): return set(b[1:].split('|')[0] for b in blocks(HAND)+blocks(SERIES)+blocks(bank))-set(used)
def left(): return len(ids())
def pairs_left(): return sum(i[0] in'pq' and i[-1]=='a' for i in ids())
def singles_left(): return sum(i[0] not in'pq' for i in ids())
while made<a.max and time.time()-T0<a.minutes*60 and(W['next']<len(PL) or W['again']) and fail<4 and dry<8:
    P2=pairs_left()<a.keep//2;
    if not P2 and singles_left()>=a.keep//4: break
    two=P2 and not(singles_left()<8 and pairs_left()>8);best=None
    if two: # ideas about someone who has died stay with the single stories
        while W['next']<len(PL) and PL[W['next']]['solo']!='-': W['again'].append(PL[W['next']]['n']);W['next']+=1
    new=W['next']<len(PL) and(two or not W['again']);p=PL[W['next']] if new else PL[W['again'][0]-1];rid=('q%04d' if two else 's%04d')%p['n'];sp,who=WHO[W['who']%len(WHO)]
    if two and p['solo']!='-': break
    if two: W['th']=W.get('th',0)+1
    why='';LASTJ[0]=''
    try:
        for k in range(5 if two else 4):
            try: b=pair(p,sp,who,rid,why) if two else tidy(cast(draft(p),p,rid,once=bool(KEY)),p,rid)
            except (AssertionError,ValueError,KeyError,IndexError,TypeError,json.JSONDecodeError) as e: print(rid,'try',k+1,'rejected:',str(e)[:110],flush=True);why=str(e)[:160] if isinstance(e,AssertionError) else '';continue
            try: j=judge2(b) if two else judge(b);hk=j['cliffhanger'] if two else j['hook'];sc=j['sense']+j['ending']+hk+j['feeling']
            except (ValueError,KeyError): continue
            print(rid,'try',k+1,'scores',j['sense'],hk,j['feeling'],j['ending'],'|',j['what_happened'][:200],'| weak:',(j['contradiction'] if two else j['weakest_line'])[:70],flush=True)
            if two: why=(j['contradiction'] or 'the last surprise was easy to guess, or the cliffhanger was weak')[:600]
            if (j['sense']>=8 and min(j['feeling'],hk,j['ending'])>=7 and sc>=31 if two else j['sense']>=7 and j['feeling']>=7 and hk>=7 and j['ending']>=8) and(not best or sc>best[0]): best=(sc,b)
            if best and best[0]>=(31 if two else 30): break
    except Quota as e: print(e);break
    except Exception as e: print('error',repr(e)[:200],flush=True);fail+=1;time.sleep(30);continue
    if new: W['next']+=1
    else: W['again'].pop(0)
    if best:
        o=best[1] if two else [best[1]];bank=bank.rstrip('\n')+'\n'+'\n'.join(o)+'\n';made+=1;dry=0;open(BANK,'w').write(bank);W['who']+=two
        for z in o: remember(z)
        if a.show: print('\n'.join(o),'\n',flush=True)
    else:
        dry+=1;W['tries'][rid]=W['tries'].get(rid,0)+1
        if W['tries'][rid]<4: W['again'].append(p['n'])
    json.dump(W,open('writer.json','w'))
n=left();print('wrote',made,'| ready to post:',n,'| two-part stories:',pairs_left(),'| next idea',W['next']+1,'| %.1f min'%((time.time()-T0)/60))
if n<8: sys.exit(f'Only {n} stories are left. Check the Gemini key.')
