"""Little Town story checker.  python3 town_check.py FILE [id]     from town_check import check; check(text) -> list of problems
The allowed words are read out of town.js and town/*.js every time, so the checker grows with the engine.  --words prints them."""
import re,os,sys,glob,difflib,wear
D=os.path.dirname(os.path.abspath(__file__));KW={'for','if','while','switch','function','return','catch'}
def block(s,start):
    """the {...} that follows `start`, brackets matched and quoted text skipped"""
    i=s.find(start)
    if i<0: raise SystemExit(f'town_check: cannot find "{start}" in the engine')
    i=s.index('{',i);n=0;q=None;j=i
    while j<len(s):
        c=s[j]
        if q:
            if c=='\\': j+=1
            elif c==q: q=None
        elif c in '\'"`': q=c
        elif c=='{': n+=1
        elif c=='}':
            n-=1
            if not n: return s[i+1:j]
        j+=1
    raise SystemExit(f'town_check: "{start}" never closes')
def top(b):
    """only what stands at the first level of a block, so words inside bodies are never taken for names"""
    o=[];n=0;q=None;j=0
    while j<len(b):
        c=b[j]
        if q:
            if c=='\\': j+=1
            elif c==q: q=None
        elif c in '\'"`': q=c
        elif c in '{[(':
            if n==0: o.append(c)
            n+=1
        elif c in '}])':
            n-=1
            if n==0: o.append(c)
        elif n==0: o.append(c)
        j+=1
    return ''.join(o)
def keys(b): return set(re.findall(r'(?:^|,)\s*(\w+)\s*(?::|\(\)\s*\{)',top(re.sub(r'(?m)^\s*//.*$','',b))))-KW
_V={}
def vocab():
    fs=[os.path.join(D,'town.js')]+sorted(glob.glob(os.path.join(D,'town','*.js')));st=tuple((f,os.path.getmtime(f)) for f in fs)
    if _V.get('st')==st: return _V
    s='\n'.join(open(f,encoding='utf8').read() for f in fs);V=dict(st=st)
    V['acts']=keys(block(s,'const M={'))-{'legsWalk'};V['roles']=keys(block(s,'ROLE={'));V['times']=keys(block(s,'TIME={'));V['faces']=keys(block(s,'const E={calm'))
    V['props']=keys(block(s,'const TH={'));V['cams']=set(re.search(r'\^\(((?:\w+\|)+est[\w|]*)\)',s)[1].split('|'))
    e=block(s,'const EST={');V['est']=keys(e);V['estX']={a:float(b) for a,b in re.findall(r'(\w+):t=>\[\[(-?[\d.]+),',e)}
    m=block(s,'const MARK={');V['marks']=keys(m);V['markX']={a:float(b) for a,b in re.findall(r'(\w+):\[(-?[\d.]+),',m)}
    if "m=='bed'" in s: V['marks'].add('bed');V['markX']['bed']=600.6
    if "startsWith('top')" in s: V['marks']|={'top'}|{'top'+k for k in re.findall(r"\bk=='(\w)'",s)}
    V['steps']="startsWith('step')" in s
    V['crowdAt']=set(re.findall(r"cr\.at=='(\w+)'",s));V['places']=(set(re.findall(r"\bpl==='?(\w+)'|\bpl=='(\w+)'",s) and [a or b for a,b in re.findall(r"\bpl==='(\w+)'|\bpl=='(\w+)'",s)])|{'square'}|set(IND)|set(OUT))-{'stairs'}
    V['to']=set(re.findall(r"q\.face=='(\w+)'",s));V['moves']=set(re.findall(r"mv\.includes\('(\w+)'\)",s))|{'down'}
    V['fx']=set(re.findall(r'\bfx\.([a-zA-Z]\w*)',s));V['crowdHold']={'mix'} if "cr.hold=='mix'" in s else set();V['crowdAct']={'mix'} if "cr.act=='mix'" in s else set()
    _V.clear();_V.update(V);return _V
BEG=re.compile(r"\b(like if|like and share|(?:like|share|save|comment|tag|follow|subscribe)\s+(?:this|me|us|for|below|if you|someone|somebody|a friend|your|the page|and)\b[^.!?]*(?:video|post|page|part|friend|reel|story|below|someone|more|agree)|share this|share (?:it )?with|tag (?:someone|somebody|a friend|your)|follow (?:us|for)|comment (?:yes|below)|link in bio|smash that)",re.I)
BRAND=re.compile(r"\b(facebook|instagram|tiktok|youtube|whatsapp|snapchat|twitter|netflix|spotify|google|iphone|ipad|samsung|disney|lego|pixar|barbie|coca-?cola|coke|pepsi|starbucks|mcdonald'?s?|nike|adidas|gucci|rolex|ferrari|tesla|toyota|bmw|mercedes|uber|airbnb|tinder|walmart|ikea|amazon|playstation|xbox|nintendo)\b",re.I)
OPT=re.compile(r'^([adefs])(-?(?:\d+\.?\d*|\.\d+))$');WHO=re.compile(r'^([a-zA-Z0-9]+)(?::([a-z]+))?(?::([a-z]+))?(?:@([\w.,-]+))?(?:\+(\w+))?(?:>(\w+))?(?:#([^\s|!]+))?(!)?$');NUM=re.compile(r'^-?(?:\d+\.?\d*|\.\d+)$')
MOODS=('love','revenge','mystery','sad','funny','drama');CHILD={'kid','kido','kidz','girl','hero','teen','skater','gamer','candy'};IND=('room','ward','diner','school','home','candy','arcade','bar','hotel','train','loft');OUT=('beach','street','fair');KNOWN=IND+OUT+('square','hill','path')
def parse(t):
    """-> dict, problems. The same text format as tvoice.load, but it does not stop at the first mistake"""
    P=[];L=[l.strip() for l in t.strip().split('\n')];h=L[0].split('|');J=dict(id=h[0][1:].strip(),title=h[1].strip() if len(h)>1 else '',cast={},beats=[],note=None,cover=None,next=None,say=None,ask=None)
    if not J['title']: P.append('first line must be #id|TITLE')
    if not re.fullmatch(r't\d{3,4}[ab]|u\d{3,4}[ab]?',J['id']): P.append(f"id '{J['id']}' must look like t500a or t500b")
    for l in L[1:]:
        if not l: continue
        if l.startswith('cast:'):
            for c in l[5:].split():
                m=re.fullmatch(r'([a-zA-Z0-9]+)=(\w+)(?::(\d+))?(?:~(\w+))?',c)
                if not m: P.append(f"cast '{c}' must be name=role:number or name=role:number~othername")
                else: J['cast'][m[1]]=(m[2],m[3],m[4])
        elif l.startswith('wear:'):
            try: J['wear']=wear.parse(l[5:])
            except ValueError as e: P.append(str(e))
        elif l.startswith('about:'): J['about']=l[6:].strip()
        elif re.match(r'(note|cover):',l): k,v=l.split(':',1);J[k]=[x.strip() for x in v.strip().split('|')]
        elif re.match(r'(next|say|ask|voice|mood):',l): k,v=l.split(':',1);J[k]=v.strip()
        elif l.startswith('N '): J['beats'].append(dict(parts=[p.strip() for p in l[2:].split(' / ')],shots=[]))
        elif l.startswith('>'):
            if J['beats']: J['beats'][-1]['shots'].append(l[1:].strip())
            else: P.append('a shot stands before the first N line: '+l)
        else: P.append('cannot read this line: '+l[:80])
    return J,P
def near(w,S):
    m=difflib.get_close_matches(str(w),list(S),3,.5);return f" (did you mean {' / '.join(m)}?)" if m else ''
def shot(do,J,V):
    P=[];bad=lambda k,w,S:P.append(f"unknown {k} '{w}'"+near(w,S));Q=do.split('|')
    # the engine reads a missing last field as "no effects"
    if len(Q) not in(2,3): return [f'a shot has 3 fields split by |, this has {len(Q)}']
    a,b,c=[q.strip() for q in Q+['']][:3];A=a.split()
    if len(A)<3: return ['the first field needs: place time camera']
    pl,tm,*cm=A
    if pl not in V['places']: bad('place',pl,V['places'])
    if tm not in V['times']: bad('time',tm,V['times'])
    cast=J['cast'];who=[];ids=[]
    def side(X,w):
        if pl in IND and X<500: P.append(f"{w} is not in the room (room x is 597 to 603)")
        elif pl in OUT and X>-500: P.append(f"{w} is not at the {pl} (x there is -604 to -596)")
        elif pl in('square','hill','path') and abs(X)>500: P.append(f"{w} is not in the {pl}")
    for q in b.split():
        m=WHO.match(q)
        if not m: P.append(f"cannot read person '{q}' (who:act:face@mark+thing>lookat!)");continue
        i,ac,ex,at,ho,to,tg,_=m.groups();cr=i=='crowd';ids.append(i);who.append((q,ac,to))
        if not cr and i not in cast: P.append(f"'{i}' is not in cast")
        if ac and ac not in V['acts']|(V['crowdAct'] if cr else set()): bad('act',ac,V['acts'])
        if ex and ex not in V['faces']: bad('face',ex,V['faces'])
        if ho and ho!='none' and ho not in V['props']|(V['crowdHold'] if cr else set()): bad('thing',ho,V['props'])
        if at:
            if ',' in at:
                n=at.split(',')
                if not 2<=len(n)<=3 or not all(NUM.match(x) for x in n): P.append(f"position '{at}' must be x,z,angle")
                elif cr: P.append(f"the crowd cannot stand at numbers '{at}'")
                else: side(float(n[0]),q)
            elif cr:
                if at not in V['crowdAt']: bad('crowd mark',at,V['crowdAt'])
            elif re.fullmatch(r'step\d+',at) and V['steps']: pass
            elif at not in V['marks']: bad('mark',at,V['marks'])
            elif at in V['markX']: side(V['markX'][at],q)
    for i in sorted({i for i in ids if ids.count(i)>1}): P.append(f"'{i}' appears twice in one shot")
    for q,ac,to in who:
        if to and to not in V['to'] and to not in ids: P.append(f"'>{to}' in {q}: must be someone in this shot or "+' / '.join(sorted(V['to'])))
    ac=[x[1] for x in who]
    if 'held' in ac and 'carry' not in ac: P.append("act 'held' needs another person with act 'carry' in the same shot")
    cams=0
    for i,q in enumerate(cm):
        m=re.fullmatch(r'([a-z]+)(?:[@:]([\w>]+))?',q)
        if m and m[1] in V['cams']:
            cams+=1;k,w=m.groups()
            if i: P.append(f"camera '{q}' must come right after the time, and only one camera")
            if k=='est':
                if w not in V['est']: bad('est camera',w,V['est'])
                elif pl in KNOWN:
                    X=V['estX'].get(w,0)
                    if (X>500)!=(pl in IND) or (X<-500)!=(pl in OUT): P.append(f"camera est:{w} does not show the place {pl}")
            else:
                f,_,t=(w or '').partition('>')
                if not ids: P.append(f"camera '{q}' has nobody to look at")
                if f and f not in ids: P.append(f"camera '{q}' looks at '{f}', who is not in this shot")
                if k in('over','two') and not t: P.append(f"camera '{q}' needs two people, like {k}@{f or 'a'}>b")
                if t and t not in ids and not(k=='over' and (t=='sky' or t in V['est'])): P.append(f"camera '{q}' looks at '{t}', who is not in this shot")
        elif OPT.match(q) or q in V['moves']: pass
        else: P.append(f"unknown camera word '{q}'"+near(q,V['moves']|V['cams']))
    if not cams: P.append('no camera (like mid@name or est:hill)')
    fx=[]
    for q in c.split():
        k,eq,v=q.partition('=');fx.append(k)
        if k not in V['fx']: bad('effect',k,V['fx'])
        elif k=='sil':
            if v not in cast: P.append(f"sil={v}: not in cast")
        elif eq and not NUM.match(v) and not(k=='gap' and v=='fill'): P.append(f"effect '{q}' needs a number")
        elif not eq and k in('stairs','to','found','n','dark','fall','lift','cv','cz'): P.append(f"effect '{k}' needs =number")
    if not J['id'].startswith('u') and pl in KNOWN[2:] and 'stairs' not in fx: P.append('stairs= is missing (use stairs=0 when the stairs are not part of the story)')
    return P
def paper(do): return ('est:paper' in do and not re.search(r'\b(tablerings|nopaper)\b',do)) or bool(re.search(r'\+(paper|letter)\b',do))
def one(t,V=None,warn=None):
    V=V or vocab();J,P=parse(t);N=0;prev=None;S=[];words=0;long=[];W=P if warn is None else warn
    if not J['cast']: P.append('cast: line is missing')
    if J['id'][0]=='u': P+=wear.problems(J,J.get('wear') or {})
    for k,(r,s,like) in J['cast'].items():
        if k=='crowd': P.append("'crowd' must not be in cast")
        if r not in V['roles']: P.append(f"cast {k}: unknown role '{r}'"+near(r,V['roles']))
        if like and like not in J['cast']: P.append(f"cast {k}: '~{like}' is not in cast")
    if J['id'][0]=='u' and int(J['id'][1:4])>=600:   # stories for grown-ups: grown-ups only
        P+=[f"cast {k}: '{r}' is a young person, use a grown-up" for k,(r,_,_) in J['cast'].items() if r in CHILD]
        if J.get('mood') not in MOODS: P.append('mood: must be one of '+', '.join(MOODS))
    if not J['say']: W.append('say: line is missing (caption, 1 or 2 curious sentences, no spoiler)')
    elif not 20<=len(J['say'])<=300: P.append(f"say: has {len(J['say'])} characters, must be 20 to 300")
    if not J['ask']: W.append('ask: line is missing (one real question)')
    elif not J['ask'].endswith('?') or J['ask'].count('?')!=1 or len(J['ask'])>140: P.append('ask: must be exactly one short question ending with ?')
    for q in J['beats']:
        x=' '.join(q['parts']);n=len(x.split());words+=n
        if n>20: long.append(f'"{x[:50]}..." ({n})')
        if len(q['parts'])!=len(q['shots']): P.append(f"{len(q['parts'])} pieces but {len(q['shots'])} shots, one shot per ' / ' piece: N {' / '.join(q['parts'])}")
        if any(not p for p in q['parts']): P.append('empty piece in: N '+x[:60])
        if re.search(r'[|><*()\[\]{}_#]',x) or re.search(r'(^|\s)/(\s|$)',x): P.append('odd sign in the spoken text: '+x[:60])
        for d in q['shots']:
            P+=[f'shot {N} "> {d}": {z}' for z in shot(d,J,V)];z=re.sub(r'\s+',' ',d)
            if z==prev: P.append(f'shot {N} "> {d}" is the same as the shot before it')
            prev=z;S.append(d);N+=1
    said=' '.join(' '.join(q['parts']) for q in J['beats']);head=' . '.join([J['title'],J['say'] or '',J['ask'] or '',J['next'] or '']+(J['note'] or [])+(J['cover'] or [])[2:])
    for w,x in(('the spoken text',said),('a header line',head)):
        for R,nm in((BEG,'begs for likes or shares'),(BRAND,'names a brand')):
            m=R.search(x)
            if m: P.append(f'{w} {nm}: "{m[0]}"')
    if not (100 if J['id'][0]=='u' else 150)<=words<=(185 if J['id'][0]=='u' else 175): P.append(f"{words} spoken words, must be 150 to 175 ({'cut at least '+str(words-175) if words>175 else 'add at least '+str(150-words)})")
    if not (24 if J['id'][0]=='u' else 34)<=N<=45: P.append(f"{N} cuts, must be 34 to 45 ({'join pieces' if N>45 else 'split pieces'})")
    if len(long)>2: P.append(f'{len(long)} lines are over 20 words, at most 2 may be: '+'; '.join(long))
    c=J['cover']
    if not c: P.append('cover: line is missing')
    elif len(c)!=4 or not c[0].isdigit() or not NUM.match(c[1]): P.append('cover must be: shot|moment 0 to 1|LINE ONE|LINE TWO')
    else:
        if int(c[0])>=N: P.append(f'cover shot {c[0]} does not exist, the last shot is {N-1}')
        if not 0<=float(c[1])<=1: P.append('cover moment must be 0 to 1')
        for z in c[2:]:
            if not 1<=len(z)<=16: P.append(f'cover line "{z}" has {len(z)} characters, must be 1 to 16')
    if any(paper(d) for d in S) and (not J['note'] or len(J['note'])!=3 or not all(J['note'])): P.append('a paper is shown, so a line "note: A|B|C" with 3 short texts is needed')
    return P
def blocks(t): return [b.strip() for b in re.split(r'\n(?=#)','\n'+t.strip()) if b.strip()]
def check(t,warn=None):
    """problems of every part in the text. Give a list as `warn` to collect missing say:/ask: lines there instead"""
    V=vocab();B=blocks(t);O=[];I=[re.split(r'[|\s]',b[1:])[0] for b in B]
    if not B: return ['no story found']
    for i,b in zip(I,B):
        w=None if warn is None else [];O+=[f'{i}: {p}' for p in (one(b,V,w) if b.startswith('#') else ['must start with #id|TITLE'])]
        if w: warn+=[f'{i}: {p}' for p in w]
    O+=[f'{i}: this id appears twice' for i in sorted({i for i in I if I.count(i)>1})];return O
if __name__=='__main__':
    if len(sys.argv)<2: raise SystemExit(__doc__)
    if sys.argv[1]=='--words':
        for k,v in vocab().items():
            if k!='st': print(f'{k}:',' '.join(sorted(v)) if isinstance(v,set) else v)
        raise SystemExit
    B=blocks(open(sys.argv[1],encoding='utf8').read());w=sys.argv[2] if len(sys.argv)>2 else None
    if w: B=[b for b in B if b[1:].split('|')[0].strip() in(w,w+'a',w+'b')]
    P=check('\n\n'.join(B)) if B else [f'{w}: not in this file']
    print('\n'.join(P) or f'OK: {len(B)} parts');raise SystemExit(1 if P else 0)
