"""Writes new Block Town stories by itself: idea, script with pictures, a technical check with real pictures, a hard judge. Good ones go to bank/auto.txt.
python3 write.py --max 3 --minutes 60 --keep 15"""
import sys,os,re,json,random,subprocess,base64,argparse,time
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);sys.path[:0]=[HERE,os.path.dirname(HERE)]
import tell,robot,jury
cwd=os.getcwd();os.chdir('..');import town_write as W;os.chdir(cwd)
BANK='bank/auto.txt'
src=open('world.js').read();PROPS=re.findall(r'^ (\w+)\((?:\w*)\)\{',src,re.M)
STAND=['button','pile','chest','door','portal','clock','sign','board','plant','tree','bench','throne','podium','car','rocket','tv','bed','desk','pc','fence','wallp','hole','cart','statue','cage','cloud','heart','hats','ladder','bush','boxes'];HAND=[p for p in PROPS if p not in STAND+['grave']]
PLACES=dict(town='town square with a fountain',street='long street with houses',school='classroom',home='bedroom',office='office with computers',shop='shop with shelves',stage='stage with neon lights',gym='gym',lava='floating platforms over lava, people stand at z 3 (use time red)',sky='rainbow stairs in the clouds',hill='hill with a bench at 0.6,-0.6 (chairs: act chair at z -0.45), people stand at z 1.5 to 2.5',wall='giant town wall with a gate',dark='black room with one spotlight')
TIMES=['day','sunset','night','grey','red'];ACTS=sorted(set(re.findall(r'[,{]\s*([a-z]+)\(\)\{',open('act.js').read())));FACES='calm happy laugh angry sad cry shock sleep smirk tender worry flirt suspect proud'.split();ROLES=[r for r in dict.fromkeys(re.findall(r'[{,]\s*(\w+):\{(?:k|f|any|old|hair|bot)',open('folk.js').read())) if r!='any']
CAMS='xcu cu mid full low high two wide est'.split();MOVES='in out crash fast pull orbit left right rise drop follow dutch world'.split();CH='x y z ry head size tall fat spin tilt grow press pop fire fast hop jump tint eyes nod turn from till lin glow'.split();FX='rain confetti coins shake flash danger dim gray text spot rise hold crowdtint fadein lightsoff quiet s fire tc'.split()
def sounds():
    try: import kit;return set(kit.info().get('kinds',{}))
    except Exception: return set()
SND=sounds()
def problems(b):
    """what the picture machine would not understand, in plain words"""
    P=[]
    try: J=tell.parse(b)
    except Exception as e: return [str(e)[:200]]
    n=sum(len(' '.join(q['parts']).split()) for q in J['beats']);c=sum(len(q['shots']) for q in J['beats'])
    if not 150<=n<=205: P.append(f'{n} spoken words, wanted 160 to 195: '+('tell more, one more turn and one more proof' if n<150 else 'cut'))
    if not 38<=c<=60: P.append(f'{c} cuts, wanted 42 to 55')
    if not J['beats'] or not ' '.join(J['beats'][0]['parts']).startswith('In this town,'): P.append('line 1 must start with: In this town,')
    if J['mood'] not in tell.MOOD: P.append('unknown mood')
    if len(J.get('rule',[]))!=2 or any(len(r)>22 for r in J['rule']): P.append('rule: two lines of at most 22 letters')
    if 'cover' not in J or not 0<=J['cover']['shot']<c or not 1<=len(J['cover']['text'])<=2: P.append('cover: shot|0.5|LINE|LINE with an existing shot number')
    for k,v in J['cast'].items():
        if v['role'] not in ROLES: P.append(f"no role {v['role']}")
        if not re.fullmatch(r'[a-z]+',k) or k=='crowd': P.append(f'bad name {k}')
    for m in J.get('music',[]):
        if m[1] not in('fun','play','tense','heart','phonk','stad','duel','noir'): P.append(f'no music {m[1]}')
    k=-1
    for q in J['beats']:
        for s in q['shots']:
            k+=1;a=[z.strip() for z in s.split('|')]+['','']
            say=lambda t:P.append(f'picture {k} "{s[:60]}": {t}')
            h=a[0].split();ids={'bench'} if s.startswith('hill') else set()
            if len(h)<3: say('needs place, time, camera');continue
            if h[0] not in PLACES: say('no place '+h[0])
            if h[1] not in TIMES: say('no time '+h[1])
            C=re.fullmatch(r'(\w+)@([\w,]+)',h[2])
            if not C or C[1] not in CAMS: say('camera must be like mid@name')
            for z in h[3:]:
                if z not in MOVES and not re.fullmatch(r'[adexy]-?[\d.]+',z): say('no camera move '+z)
            for z in a[1].split():
                m=re.match(r'(\*?)([a-zA-Z]+)(\d*)',z)
                if not m: say('cannot read '+z);continue
                if m[1]:
                    ids.add(m[2])
                    if m[2] not in STAND+HAND: say('no thing '+m[2])
                elif m[2]=='crowd': ids.add('crowd')
                else:
                    ids.add(m[2]+m[3])
                    if m[2]+m[3] not in J['cast']: say(f'{m[2]+m[3]} is not in the cast')
                body=re.sub(r'=[^@%\s]+','',z,count=1) if m[1] else z;w=re.match(r'\*?\w+(?::([a-z]+))?(?::([a-z]+))?',body)
                if not m[1]:
                    if w[1] and w[1] not in ACTS: say('no act '+w[1])
                    if w[2] and w[2] not in FACES: say('no face '+w[2])
                    for p in re.findall(r'\+([a-z]+)',z):
                        if p not in HAND: say('cannot be held: '+p)
                for p in re.findall(r'%([a-z]+)',z):
                    if p not in CH: say('no change %'+p)
                t=re.search(r'#([^\s%!]+)',body)
                if t and max(len(y) for y in re.split(r'[,/>]',t[1]))>18: say('label too long')
            if C:
                for z in C[2].split(','):
                    if z not in ids: say(f'camera looks at {z}, who is not in the picture')
            for z in a[2].split():
                f,_,v=z.partition('=')
                if f not in FX: say('no effect '+f)
                if f=='s' and SND:
                    for y in v.split('+'):
                        if y.split('@')[0] not in SND|{'no'}: say('no sound '+y)
    return P[:12]
def guide(): return f"""HOW A PICTURE IS WRITTEN (one line per cut, exactly as many lines as the spoken line has pieces):
> PLACE TIME CAMERA@WHO extras | everybody and everything in the picture | effects
PLACE: {'; '.join(f'{k} = {v}' for k,v in PLACES.items())}. TIME: {' '.join(TIMES)}.
CAMERA: xcu eyes, cu face, mid head to knees, full one person, low from below (hero), high from above (lonely), two for two people, wide group, est whole place. After it: a and degrees from the front (a10, a-12, a150 is from behind), moves: {' '.join(MOVES)}. Change size and angle at every cut, half of all pictures are cu or xcu.
WHO in the picture: name:act:face@x,z,degrees+thing#LABEL!%change   (0,0 is the middle, +z is towards the camera, 0 degrees looks at the camera, 180 away; two people talking: a@-.7,0,35 and b@.7,0,-35). ! means the mouth moves.
 acts: {' '.join(ACTS)}. faces: {' '.join(FACES)}. things to hold: {' '.join(HAND)}.
 crowd8:act:face@x,z,degrees = 8 townspeople (crowd1 to crowd14). Standing things: *name@x,z with name one of {' '.join(STAND)}; text on a sign or board: *sign=NO_ENTRY@0,0.
 LABEL floats over the head: #7  #1,204  #^10 green  #~0 red  #10>0 counts  #3/2 flips in the middle  #hp80>20 a life bar. _ is a space.
 %changes, a>b moves during the picture: %z=-3>1 %x= %y=0>3 (floats) %head=1>3 (head grows) %size=1>.3 %tall= %fat= %tint=gold|ice|ghost|stone|grey %spin=2
EFFECTS: rain confetti coins shake=1 flash=1 danger gray=1 text=WORD, and one sound if it helps: s=boom|ding|cash|heart|riser1|fail|scratch|twinkle|poof|door|clock|sub|no
In the bed: home, name:bed:face@-2.5,-.9,0%y=.5"""
RULES="""You write viral 50 to 60 second animated shorts about one strange little town where people are made of blocks. Every story is ONE impossible rule that everybody in town obeys, told by a boy in an orange shirt who lives there. It is watched without sound by half of the viewers, so every line must be a picture.
THE SHAPE: 1 the rule, as if it was normal ("In this town, ..."). 2 two or three quick proofs that everybody obeys, funny or uncomfortable, the last one shows that the rule can hurt. 3 me: I have a problem with this rule. 4 I try something, it works, and that makes it worse. 5 somebody knows more about the rule than they say. 6 it gets as big as it can get. 7 a turn nobody expects that was possible all along. 8 a last line that runs straight back into line 1 when the film loops (it often ends with "in this town").
"""+jury.CHAIN+"""
LANGUAGE: very short sentences a ten year old understands at first hearing. Concrete things and numbers. Dry and deadpan, never explaining a feeling, never a moral speech. No filler.
comedy: it gets sillier step by step and the last joke is the best. motivation: the smallest, most laughed at person wins through a hidden detail of the rule. serious: a tender secret about a parent, a friend, being forgotten, being honest; the last picture hurts a little or warms.
NEVER: weapons, blood, death scenes, self-harm, drugs, alcohol, romance, religion, politics, real people, brands, other games or films, asking for likes or comments. No rule that somebody else made famous: not stepping on the ground, a limit of words a day, never saying a name, choosing a power, parties while one trains."""
def stories():
    o=[]
    for b in tell.blocks():
        try: o.append((b,tell.parse(b)))
        except Exception: pass
    return o
_S=dict(type='string');_L=dict(type='array',items=_S)
FMT=dict(type='object',properties=dict(title=_S,mood=_S,rule=_L,cast=_S,music=_S,cover=_S,caption=_S,lines=dict(type='array',items=dict(type='object',properties=dict(pieces=_L,pictures=_L),required=['pieces','pictures']))),required=['title','mood','rule','cast','music','cover','caption','lines'])
HOWTO='\n\nThe answer is JSON: title, mood, rule (two lines), cast, music, cover, caption (each the text that stands behind its word in the examples), and lines, one entry for each spoken line N: pieces = the words between the cuts, pictures = exactly one picture for each piece, in the same order, written as in the examples without the leading >.'
def build(a,i):
    """the parts of the answer -> the text the picture machine reads; every piece of a line gets exactly one picture"""
    if a.get('story'): return a['story']
    f=lambda k:re.sub(r'^(title|mood|rule|cast|music|cover|caption)\s*:\s*','',str(a.get(k,'')).replace('\n',' ').strip(),flags=re.I);o=[f"#{i}|{f('title').split('|')[-1].strip(' #').upper()}",'mood: '+f('mood').lower(),'rule: '+'|'.join(str(x).strip() for x in a['rule'][:2]),'cast: '+f('cast'),'music: '+f('music'),'cover: '+f('cover'),'caption: '+f('caption')]
    for l in a['lines']:
        P=[q.strip(' /') for x in l.get('pieces',[]) for q in re.split(r'\s+/\s+',re.sub(r'^N\s+','',str(x).replace('\n',' ').strip())) if q.strip(' /')];G=[re.sub(r'^>\s*','',str(x).replace('\n',' ').strip()) for x in l.get('pictures',[]) if str(x).strip()]
        if not P: continue
        G=G[:len(P)] or [o[-1][2:] if o[-1].startswith('>') else 'town day wide@crowd | crowd8:stand:calm@0,0,0']
        while len(G)<len(P):   # the same people again, closer or wider
            h=G[-1].split('|');c=h[0].split();c=c[:2]+[('cu' if c[2].startswith('mid') else 'mid')+c[2][c[2].index('@'):]] if len(c)>2 and re.match(r'(xcu|cu|mid|full|low)@',c[2]) else c[:3];G.append('|'.join([' '.join(c)+' ',*h[1:]]))
        o+=['N '+' / '.join(P)]+['> '+g for g in G]
    return '\n'.join(o)
def clean(t,i):
    t=t.replace('\r','').strip();t=re.sub(r'^```\w*\n|\n```$','',t);L=[l.strip() for l in t.split('\n') if l.strip()];L[0]=f"#{i}|"+re.sub(r'^#?\w*\|','',L[0]).upper();t='\n'.join(L);t=re.sub(r'@crowd\d+',lambda m:'@crowd',t);t=re.sub(r'\*wall(?=[@%\s])','*wallp',t);t=re.sub(r'(?m)^(>.*\|[^|]*?)\s#\S+(?=[^|]*$)',lambda m:m[1] if m[0].count('|')>1 else m[0],t);return t.replace('“','"').replace('”','"').replace('’',"'")
def sheet(i):
    """draws the middle of every picture; gives back the error, or one picture with all of them"""
    F=subprocess.run([sys.executable,'check.py',i],capture_output=True,text=True,check=True).stdout.strip().split('\n')[-1];r=subprocess.run(['node','render.mjs',i,'still',F],capture_output=True,text=True,timeout=400)
    if r.returncode: m=re.findall(r'Error: ((?:shot|no ).*)',r.stderr);return 'The picture machine stopped: '+(m[-1] if m else r.stderr[-300:]),None
    f=[f'out/s_{i}_{k}.jpg' for k in F.split(',')];subprocess.run(['montage',*f,'-tile','9x','-geometry','200x356+3+3','-quality','82',f'out/{i}.sheet.jpg'],check=True)
    for q in f: os.remove(q)
    return '',base64.b64encode(open(f'out/{i}.sheet.jpg','rb').read()).decode()
def liked():
    """what the viewers of the page watched longest and sent on most"""
    try:
        import urllib.request
        with urllib.request.urlopen(robot.RAW+'history.json',timeout=30) as r: H=[h for h in json.load(r) if h.get('film') and (h.get('metrics') or {}).get('score')]
    except Exception: return ''
    H.sort(key=lambda h:-h['metrics']['score'])
    return '' if len(H)<6 else 'OUR VIEWERS liked these most: '+'; '.join(h['title'] for h in H[:5])+'. And these least: '+'; '.join(h['title'] for h in H[-3:])+'.'
def write(i,mood,say=print):
    S=stories();same=[b for b,J in S if J['mood']==mood and J['id']<'p100'] or [S[0][0]];ex=random.sample(same,1)+random.sample([b for b,J in S if J['mood']!=mood and J['id']<'p100'],1);told='; '.join(J['title'] for _,J in S)
    learn=liked()
    ideas=W.js(W.ask(RULES+f"\n\nALREADY TOLD, think of something far away: {told}\n{learn}\nGive 12 new rules for a {mood} story, each in one sentence with its hidden turn and its last line. Then choose the best: would a stranger stop scrolling at the rule, and send the ending to one certain friend? It must be easy to SHOW with block people, labels over heads, growing, shrinking, floating, signs, boxes, doors, coins.",temp=1.1,fmt=dict(type='object',properties=dict(ideas=dict(type='array',items=dict(type='string')),best=dict(type='string'),why=dict(type='string')),required=['ideas','best','why'])))
    say('  idea:',ideas['best'][:160]);ask=RULES+'\n\n'+guide()+'\n\nTWO FINISHED ONES, learn the craft and the exact format, reuse nothing:\n\n'+'\n\n'.join(ex)+f"\n\nNOW WRITE THIS {mood} STORY: {ideas['best']}\nFormat exactly like the two: first line #{i}|TITLE, then mood, rule (two short lines), cast (me=hero is the boy; roles: {' '.join(sorted(set(ROLES)))}; kid=girl:4, the number changes the look; friend, mom, gal, woman, girl, oldwoman and teacher are she, all others he), music (0=fun or play or tense or phonk, N=heart or stad or phonk from spoken line N), cover (number of the strongest picture, counted from 0|0.5|LINE|LINE), caption (one dry sentence without the ending), then 28 to 36 spoken lines N, cut with \" / \", 160 to 195 spoken words and 42 to 55 cuts in total, each followed by its pictures. The picture shows exactly what is said at that moment."
    ask+=HOWTO;b=clean(build(W.js(W.ask(ask,temp=.95,fmt=FMT)),i),i);note=''
    for go in range(4):
        P=problems(b);pic=None
        if not P:
            open(BANK+'.new','w').write(b);os.replace(BANK+'.new','bank/try.txt')
            try: err,pic=sheet(i)
            finally: os.remove('bank/try.txt')
            if err: P=[err]
        if not P:
            j=ask_judge(b,told,pic)
            m=sum(j[k] for k in('hook','escalation','turn','ending','overall'))/5;say('  judge',round(m,1),'pictures',j['pictures'],'|',len(j['pictures_wrong']),'pictures to fix |',j['fix'][:140])
            if len(j['same_as'])>3 and not re.match('none|no\\b',j['same_as'],re.I): say('  too close to',j['same_as']);return None
            if m>=7.6 and j['pictures']>=7 and len(j['pictures_wrong'])<=1 and min(j['hook'],j['turn'],j['ending'])>=7: return b
            if go==3 or m<5: return None
            P=[*j['pictures_wrong'],j['confusing'],j['fix']]
        say('  repair:',' · '.join(map(str,P))[:300]);b=clean(build(W.js(W.ask(ask+'\n\nYOUR STORY SO FAR:\n\n'+b+'\n\nCHANGE THIS AND KEEP EVERYTHING THAT IS GOOD:\n- '+'\n- '.join(str(p) for p in P if p),temp=.7,fmt=FMT)),i),i)
    return None
def think(p,temp,i='p0'):
    """the big models first; when their free questions are gone the small ones, which have many more"""
    import jury;a,m=jury.ask([dict(text=p+HOWTO)],FMT,temp,big=True,wait=600);print('  written by',m,flush=True);return build(a,i)
def remake(i,n,say=print):
    """the same story again, after the judge of the finished film sent it back with commands"""
    b=next(b for b,J in stories() if J['id']==i);ex=random.choice([x for x,J in stories() if J['id']<'p100' and J['id']!=i]);w=n.get('new') or {}
    ask=RULES+'\n\n'+guide()+'\n\nA FINISHED ONE in the exact format, reuse nothing:\n\n'+ex+f"\n\n{'THIS FILM WAS MADE AND SENT BACK. The judge gave '+str(n['score'])+' of 100, it needs 90.' if n['score'] else 'THIS IS A SHORT VERSION OF 25 SECONDS. It was never filmed.'}\n\n"+b+f"\n\nA stranger leaves: {n.get('leaves','')}\nHIS COMMANDS, follow every one that can be done with words, order, cuts, pictures, labels, cover or sounds:\n- "+'\n- '.join(n['commands'])+f"\nHis ideas, use them if they are better than now: on the screen \"{w.get('hook_on_screen','')}\", first line \"{w.get('first_line','')}\", cover \"{w.get('cover_text','')}\", ending \"{w.get('ending','')}\".\n\nKeep the rule of the town and everything that works. Something stronger has to happen at the second where people leave. Line 1 still begins with In this town,. 160 to 195 spoken words, 42 to 55 cuts, so a film of 50 to 60 seconds: if it is shorter now, give it more turns, not more words for the same thing. The two examples are shorter than yours has to be. Give the complete story in the same format, first line #{i}|TITLE."
    x=clean(think(ask,.8,i),i)
    for go in range(6):
        P=problems(x)
        if not P:
            open('bank/zz_try.txt','w').write(x)
            try: err,_=sheet(i)
            finally: os.remove('bank/zz_try.txt')
            if not err: say('REMADE\n'+x);return x
            P=[err]
        say('  repair:',' · '.join(map(str,P))[:300]);x=clean(think(ask+'\n\nYOUR NEW VERSION:\n\n'+x+'\n\nTHE PICTURE MACHINE CANNOT READ THIS, repair it and change nothing else:\n- '+'\n- '.join(map(str,P)),.5,i),i)
def ask_judge(b,told,pic):
    K=('hook','escalation','turn','ending','pictures','overall');F=dict(type='object',properties={**dict(seen=dict(type='array',items=dict(type='string')),pictures_wrong=dict(type='array',items=dict(type='string')),confusing=dict(type='string'),same_as=dict(type='string'),fix=dict(type='string')),**{k:dict(type='integer') for k in K}},required=['seen','pictures_wrong','confusing','same_as','fix',*K])
    return W.js(W.ask('You are the strictest editor of a channel with a billion views. Here is a finished short: its words, and a sheet with the middle of every cut in order, left to right, top to bottom.\n\n'+b+f"""

ALREADY TOLD: {told}

Judge what a stranger sees and hears. seen: first look at the cuts one after another and write for each, in at most 8 words, what is really visible (who, doing what, or: nobody, hidden behind X, only a roof). pictures_wrong: every cut (number from 0) where the picture does not fit what is said, somebody important is hidden or cut off, or the picture is nearly empty; an empty list if all is fine. Small style wishes do not belong here. confusing: a line that is not understood at first hearing, else "". same_as: title of an earlier story with the same rule or the same turn, else "". Whole numbers 1 to 10, do not be kind, 8 means publish today: hook, escalation, turn, ending, pictures, overall. fix: exactly what to change.""",temp=.4,fmt=F,pics=[dict(inlineData=dict(mimeType='image/jpeg',data=pic))]))
def main():
    p=argparse.ArgumentParser();p.add_argument('--max',type=int,default=3);p.add_argument('--minutes',type=int,default=60);p.add_argument('--keep',type=int,default=15);p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.check:
        bad=0
        for b in tell.blocks():
            q=problems(b);bad+=bool(q);print(b.split('\n')[0],q or 'ok')
        sys.exit(bad)
    W.END[0]=time.time()+a.minutes*60;made={f['id'] for f in robot.films()}|set(robot.notes());S=stories();left=[J for _,J in S if J['id'] not in made];print(len(left),'stories wait for their film')
    if len(left)>=a.keep: return
    n=max(100,*(int(J['id'][1:]) for _,J in S));got=0;count={m:sum(J['mood']==m for J in left) for m in robot.ROUND}
    for t in range(a.max*2):
        if got>=a.max: break
        mood=min(robot.ROUND,key=lambda m:count[m]);n+=1;i=f'p{n}';print(i,mood,flush=True)
        try: b=write(i,mood)
        except W.Quota as e: print('no questions left today:',str(e)[:100]);break
        except Exception as e: print('  not finished:',W.safe(repr(e))[:200]);count[mood]+=.5;continue
        if b: open(BANK,'a').write(b+'\n\n');got+=1;count[mood]+=1;print('KEPT\n'+b,flush=True)
        else: count[mood]+=.5;print('  thrown away')
    print(got,'new stories')
if __name__=='__main__': main()
