"""The judge sent a finished film back: its story is written again by his commands, checked by the picture language, and takes the old one's place in its file.
Works for the stories of Two Coffees (t…a / t…b) and of @shankarxd__ (u…).  state: dict id -> {tries, score, leaves, commands, new, text}"""
import os,re,hashlib
import jury
BEST=3   # so many times a story may come back, then it is let go for good
FMT=jury._o(story=jury._s)
sha=lambda b:hashlib.sha1(b.encode()).hexdigest()[:12]
def note(box,i,v,b):
    """write down what the judge said"""
    n=box.setdefault(i,dict(tries=0));n.update(tries=n['tries']+1,score=v['score'],leaves=v['leaves_at'],commands=v['commands'],new=v['new'],text=sha(b) if b else '');return n
def waits(box,i,b):
    """sent back and not written again yet, or let go for good"""
    n=box.get(i);return bool(n) and (n['tries']>=BEST+30*(i[-1]=='b') or n['text']==sha(b))
def town(i):
    """-> file, block, the other part, tools"""
    if i[0]=='u':
        import usa_write as U,tvoice
        for f in ('night.txt','night_bank.txt'):
            for b in tvoice.blocks(f):
                if U.W.ident(b)==i: return f,b,None,U.guide(),lambda t,o:U.tidy(t,i,o),U.problems,U.RULES
    import town_write as W,tvoice
    f='town_bank.txt' if any(W.ident(b)==i for b in tvoice.blocks('town_bank.txt')) else 'town.txt';B={W.ident(b):b for b in tvoice.blocks(f)};b=B[i];o=B.get(i[:-1]+('b' if i[-1]=='a' else 'a'))
    pair=(lambda x:[x,o] if i[-1]=='a' else [o,x]) if o else (lambda x:[x]);at=0 if i[-1]=='a' else 1
    return f,b,o,W.guide(),lambda t,old:W.tidy(t,i[:-1],pair(old))[at],lambda x:[p for p in W.problems(pair(x)) if p.startswith(i)],'You write narrated two-part 3D stories about love and family for a big American audience: one clear secret, a question that gets bigger every few seconds, real people, a turn that was in plain sight, and a last line that hurts or heals. '+('Part a ends at the most unbearable moment.' if i[-1]=='a' else 'Part b answers everything that part a opened.')
def remake(i,n,say=print):
    f,b,other,guide,tidy,problems,rules=town(i);w=n.get('new') or {};base=rules+'\n\n'+guide+('\n\nTHE OTHER PART, it stays as it is and must still fit:\n\n'+other if other else '')+f"\n\nTHIS FILM WAS MADE AND SENT BACK. The judge gave {n['score']} of 100, it needs 90.\n\n"+b+f"\n\nA stranger leaves: {n.get('leaves','')}\nHIS COMMANDS, follow every one that words, order, cuts, pictures, labels, cover or the caption lines (say, ask, about) can do:\n- "+'\n- '.join(n['commands'])+f"\nHis ideas, only where they are better and fit the facts: first line \"{w.get('first_line','')}\", cover \"{w.get('cover_text','')}\", ending \"{w.get('ending','')}\".\n\nKeep what works. Something stronger has to happen at the second where people leave, the slow part gets shorter, the last line becomes the best line. Every line N needs exactly one > line for each of its pieces between \" / \". Same id, same format. Answer with the complete story."
    def think(p,t):
        a,m=jury.ask([dict(text=p)],FMT,t,big=True,wait=600);say('  written by',m,flush=True);return tidy(a['story'],b)
    x=think(base,.8)
    for go in range(5):
        P=problems(x)
        if not P and x!=b: break
        if go==4 or x==b and go>1: say('  not remade:',P[:2] or 'nothing new');return
        say(f'  repair {go+1}: {len(P)} problems:',str(P[:1])[:160],flush=True);x=think(base+'\n\nYOUR NEW VERSION:\n\n'+x+'\n\nTHE PICTURE MACHINE CANNOT READ THIS (shots are counted from 0), repair it and change nothing else:\n- '+'\n- '.join(map(str,P[:40])),.4)
    t=open(f,encoding='utf8').read()
    if b not in t: say('  the story is not in its file any more');return
    open(f+'.new','w',encoding='utf8').write(t.replace(b,x,1));os.replace(f+'.new',f);say('REMADE',i,'\n'+x,flush=True);return x
def gate(box,searches,i,mp4,jpg,b,m,at=None):
    """search words into the caption, then the judge. True: goes out. False: sent back with commands. None: no judge had time"""
    try: v,k=jury.one(mp4,m,jpg)
    except jury.NoVerdict as e: print('no verdict, nothing goes out without one:',e,flush=True);return None
    if k: searches[i]=k;[searches.pop(x) for x in list(searches)[:-40]]
    print(jury.show(v),flush=True)
    if jury.ok(v,at):
        if not v['passed']: print(f"  its time has come: the best there is goes out with {v['score']}",flush=True)
        box.pop(i,None);return v['score']
    note(box,i,v,b);return False
def again(box,find):
    """the best story that came back and may still be written again. find(i) -> its text now, or None"""
    L=[i for i,n in box.items() if n['tries']<BEST+30*(i[-1]=='b') and (b:=find(i)) and n['text']==sha(b)]
    return max(L,key=lambda i:(i[-1]=='b',box[i]['score'])) if L else None
