"""The judge. Watches every finished film like a stranger on a phone, with sound, and gives a score from 1 to 100.
90 or more: it may go out. Less: commands for the robot, how to make it again. The same file works for all pages.
python3 jury.py film.mp4 meta.json [cover.jpg]   ->  prints the verdict, writes film.verdict.json; exit 0 pass, 3 not good enough, 4 no verdict (no free questions left)
meta: page, niche, title, caption, tags (list or text), script (what is said), main (search phrase), more, min, max (seconds), proof (what this page's viewers really watched)
Every point is earned by something that can be seen or measured; the score is a strict editor's estimate, never a promise of views."""
import sys,os,re,json,time,base64,subprocess,tempfile,urllib.request,urllib.parse,urllib.error,xml.etree.ElementTree as ET
PASS=90;KEY=os.environ.get('GEMINI_API_KEY','').split(',')[0].strip();G='https://generativelanguage.googleapis.com/v1beta'
class NoVerdict(Exception): pass
safe=lambda s:str(s).replace(KEY,'***') if KEY else str(s)
# ---- the watchers: small quick models first (they have their own free questions), then the big ones
_M=[];_G=[];REST={}   # _G: open models that only write, with many more free questions: they do the writing when they can, so the watchers keep theirs for films
def models():
    if not _M:
        try: L=json.load(urllib.request.urlopen(urllib.request.Request(G+'/models?pageSize=300',headers={'x-goog-api-key':KEY}),timeout=60))['models']
        except Exception as e: raise NoVerdict('no list of models: '+safe(repr(e))[:100])
        for m in L:
            z=re.fullmatch(r'models/gemini-(\d+(?:\.\d+)?)-flash(-lite)?(-preview)?(?:-\d\d-\d+)?',m['name'])
            if z and float(z[1])>=2.5 and 'generateContent' in m.get('supportedGenerationMethods',[]): _M.append((not z[2],-float(z[1]),bool(z[3]),m['name']))
        _M.sort();_M.append((True,0,False,'models/gemini-4-helium')) if any(m['name']=='models/gemini-4-helium' for m in L) else None;_G[:]=sorted([m['name'] for m in L if re.fullmatch(r'models/gemma-\d+-\d+b.*-it',m['name'])],key=lambda n:-int(re.search(r'-(\d+)b',n)[1]));print('judges:',[m[-1][14:] for m in _M],flush=True)
    return [m[-1] for m in _M]
def ask(parts,fmt,temp=.3,big=False,wait=240):
    """-> (answer, model). Tries every model once, waits once for a used-up minute"""
    if not KEY: raise NoVerdict('no key')
    end=time.time()+wait
    while True:
        L=models();L=sorted(L,key=lambda m:('lite' in m)==big) if big else L
        if not any('inlineData' in p for p in parts): L=([m for m in L if 'lite' not in m and 'helium' not in m] if big else [])+_G+[m for m in L if 'lite' in m or 'helium' in m or not big]
        else: L=[m for m in L if re.search(r'gemini-(3|4)',m)] or L   # the old small one finds everything wonderful (96 where the others say 84)
        for m in L:
            if REST.get(m,0)>time.time(): continue
            d=dict(contents=[dict(role='user',parts=parts)],generationConfig=dict(temperature=temp,maxOutputTokens=16000,responseMimeType='application/json',responseJsonSchema=fmt))
            if 'gemma' in m: d=dict(contents=[dict(role='user',parts=[*parts,dict(text='Answer with one JSON object and nothing else, following this schema exactly: '+json.dumps(fmt))])],generationConfig=dict(temperature=temp,maxOutputTokens=24000))
            try:
                r=json.load(urllib.request.urlopen(urllib.request.Request(f'{G}/{m}:generateContent',json.dumps(d).encode(),{'Content-Type':'application/json','x-goog-api-key':KEY}),timeout=240))
                t=''.join(q.get('text','') for q in r['candidates'][0]['content'].get('parts',[]) if not q.get('thought'));a=json.loads(t[t.index('{'):t.rindex('}')+1],strict=False);miss=[k for k in fmt.get('required',[]) if k not in a]
                if miss: raise ValueError(f'no {miss[:3]}')
                return a,m.split('/')[1].replace('gemini-','')
            except urllib.error.HTTPError as e:
                b=e.read().decode('utf8','replace');print('  ',m[14:],e.code,' '.join(re.findall(r'"quotaId": ?"([^"]+)"|"quotaValue": ?"(\d+)"',b) and [a or b_ for a,b_ in re.findall(r'"quotaId": ?"([^"]+)"|"quotaValue": ?"(\d+)"',b)] or [safe(b).replace('\n',' ')[:110]]),flush=True);REST[m]=time.time()+(9e9 if e.code not in(429,500,502,503,504) or re.search('PerDay|per day',b) else 65)
            except Exception as e: print('  ',m[14:],'no answer',safe(repr(e))[:100],flush=True);REST[m]=time.time()+65
        w=min((REST.get(m,0) for m in L),default=9e9)-time.time()
        if time.time()+max(w,5)>end: raise NoVerdict('no free questions left now')
        time.sleep(max(w,5)+1)
# ---- search words: what people type right now
def _get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=12).read()
def suggest(q,yt=True):
    """what the search field of YouTube (or Google) offers to people in the US when they begin to type this"""
    try: return [x for x in json.loads(_get('https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=us'+('&ds=yt' if yt else '')+'&q='+urllib.parse.quote(q)).decode('utf8','replace'))[1] if len(x)<60]
    except Exception: return []
def trending():
    try: return [i.findtext('title') for i in ET.fromstring(_get('https://trends.google.com/trending/rss?geo=US')).iter('item')][:25]
    except Exception: return []
def _o(**p): return dict(type='object',properties=p,required=list(p))
_s=dict(type='string');_i=dict(type='integer');_l=dict(type='array',items=_s)
def keywords(m):
    """-> main (the one phrase people really search), more (3 to 5), tags (5 hashtags), line (first line of the caption with the main phrase). {} when nobody answers: the robot keeps its own words"""
    what=f"PAGE: {m.get('page')} ({m.get('niche','')})\nVIDEO: {m.get('title')}\nSAID: {str(m.get('script',''))[:1500]}\nCAPTION NOW: {m.get('caption','')}\nHASHTAGS NOW: {m.get('tags','')}"
    try:
        seeds=ask([dict(text=what+'\n\nA viewer in the US could look for this video in the search of Instagram, YouTube or Facebook. Give 8 short things they would begin to type (2 to 4 words each): the subject, its type of video, the feeling or question behind it. Everyday words, all true for THIS video.')],_o(seeds=_l),.5)[0]['seeds'][:8]
        real=list(dict.fromkeys(x for s in seeds for x in suggest(s)[:7]+suggest(s,False)[:3]))[:70];now=trending()
        r=ask([dict(text=what+f"""

REAL SEARCHES people make (from the search fields): {'; '.join(real) or 'not available, use your knowledge'}
TRENDING IN THE US TODAY: {'; '.join(now) or 'not available'}

Choose the search words for this video. Only words that are honestly true for what the viewer sees; a popular word that does not fit sends the video to the wrong people and kills it. Use a trending word only if the video is really about it, otherwise ignore them all.
main: the one phrase with the most searches that fits exactly (2 to 5 words, no brand or game name the video does not show).
more: 3 to 5 further phrases, different from each other.
tags: exactly 5 hashtags, small letters, with #: two that say the subject, two for the type of video, one broad. Never #fyp, #viral, #foryou, #explore.
line: the first line of the caption, at most 110 letters, a real sentence a person would write, makes curious without hype words (never: speechless, mind-blowing, you won't believe), it takes the place of the first sentence of CAPTION NOW, holds the main phrase word for word where it reads naturally (a good pattern: "A sad animated story about a town where crying is illegal."), gives no ending away, never asks for likes, shares, saves, tags or comments.
about: one more natural sentence for the end of the caption, at most 130 letters, that says what kind of video this is and holds two of the phrases from more word for word.""")],_o(main=_s,more=_l,tags=_l,line=_s,about=_s),.4)[0]
        r['tags']=list(dict.fromkeys('#'+re.sub(r'\W','',t).lower() for t in r['tags'] if re.sub(r'\W','',t) and not re.fullmatch(r'#?(fyp|viral|foryou|foryoupage|explore|trending)',t.strip().lower())))[:5];r['more']=r['more'][:5]
        if r['main'].lower() not in r['line'].lower(): r['line']=r['main'][:1].upper()+r['main'][1:]+': '+r['line']
        r['searched']=len(real);return r if len(r['tags'])>2 and 1<len(r['main'].split())<8 else {}
    except Exception as e: print('no search words:',safe(repr(e))[:140],flush=True);return {}
def dress(text,k):
    """the caption with the search words in natural sentences: first line, then the old text without doubling"""
    if not k: return text
    b=text.strip();P=b.split('\n\n');W=lambda t:{w for w in re.findall(r'[a-z]{4,}',t.lower())}
    if len(W(P[0])&W(k['line']))>=.45*max(1,len(W(P[0]))): b='\n\n'.join(P[1:])   # it says the same again
    b=(k['line'].strip()+'\n\n'+b) if k['main'].lower() not in b.split('\n')[0].lower() else b
    return b if k.get('about','')[:30] in b or not k.get('about') else b+'\n\n'+k['about'].strip()
# ---- what can be measured
def sh(*a): return subprocess.run(a,capture_output=True,text=True)
def measure(f,m):
    """-> points (26), facts, commands"""
    q=json.loads(sh('ffprobe','-v','error','-show_entries','stream=codec_type,width,height,avg_frame_rate','-show_entries','format=duration','-of','json',f).stdout);v=next(s for s in q['streams'] if s['codec_type']=='video');d=float(q['format']['duration']);a,b=map(int,v['avg_frame_rate'].split('/'));fps=a/b
    e=sh('ffmpeg','-hide_banner','-i',f,'-filter_complex',"[0:v]scale=270:480,split=3[a][b][c];[a]select='gt(scene,0.1)',showinfo[x];[b]freezedetect=n=0.002:d=2.2[y];[c]blackdetect=d=0.12:pix_th=0.06[z];[0:a]silencedetect=n=-42dB:d=0.7,ebur128=peak=true[s]",'-map','[x]','-f','null','-','-map','[y]','-f','null','-','-map','[z]','-f','null','-','-map','[s]','-f','null','-').stderr
    cuts=[float(x) for x in re.findall(r'showinfo.*?pts_time:([\d.]+)',e)];cuts=[c for i,c in enumerate(cuts) if not i or c-cuts[i-1]>.25];freeze=[float(x) for x in re.findall(r'freeze_duration: ?([\d.]+)',e)];black=[float(x) for x in re.findall(r'black_duration: ?([\d.]+)',e)];sil=[float(x) for x in re.findall(r'silence_duration: ?([\d.]+)',e)]
    L=re.findall(r'I:\s+(-?[\d.]+) LUFS',e);lufs=float(L[-1]) if L else -99
    o=sh('ffmpeg','-hide_banner','-t','0.5','-i',f,'-af','volumedetect','-f','null','-').stderr;on=float((re.findall(r'max_volume: (-?[\d.]+)',o) or [-99])[0])
    o=sh('ffmpeg','-hide_banner','-t','1.5','-i',f,'-vf',"scale=270:480,fps=10,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG",'-an','-f','null','-').stderr;mv=[float(x) for x in re.findall(r'YAVG=([\d.]+)',o)];move=sum(mv)/max(1,len(mv))
    edges=[0,*cuts,d];hold=max(b-a for a,b in zip(edges,edges[1:]));lo,hi=m.get('min',15),m.get('max',60);P={};do=[]
    def part(n,mx,ok,half,cmd):
        P[n]=[mx if ok else mx/2 if half else 0,mx]
        if not ok: do.append(cmd)
    part('first second',6,on>-26 and move>1.2,on>-34 or move>.5,f'Start with sound and movement in the very first half second (now loudest {on:.0f} dB, movement {move:.1f}).')
    part('pace',6,hold<=4.2 and not freeze,hold<=6.5 and sum(freeze)<3,f'Change the picture more often: the longest time without a new view is {hold:.1f} s'+(f', and it stands still for {max(freeze):.1f} s' if freeze else '')+'. Nothing longer than 4 seconds.')
    part('sound',5,-15.6<=lufs<=-12.4 and not sil,-18<=lufs<=-11 and sum(sil)<1.6,f'Sound: bring the whole film to -14 LUFS without gaps (now {lufs:.1f} LUFS, silent {sum(sil):.1f} s).')
    part('picture',5,(v['width'],v['height'])==(1080,1920) and fps>=29.9 and not black,(v['width'],v['height'])==(1080,1920) and sum(black)<.4,f"Picture: 1080 x 1920, at least 30 frames a second, no dark holes (now {v['width']}x{v['height']}, {fps:.0f} fps, dark {sum(black):.1f} s).")
    part('length',4,lo<=d<=hi,lo*.8<=d<=hi*1.25,f'Length {d:.0f} s: make it {lo} to {hi} s.')
    return P,dict(seconds=round(d,1),views=len(cuts)+1,longest=round(hold,1),lufs=lufs,start_db=on,start_move=round(move,1)),do
def found(m):
    """search words: 10 points that a machine can check"""
    norm=lambda t:re.sub(r'[^a-z0-9 ]+',' ',str(t).lower()).split();main=norm(m.get('main',''));cap=str(m.get('caption',''));first=' '.join(norm(cap.split('\n')[0]));tags=m.get('tags') or re.findall(r'#\w+',cap);tags=tags if isinstance(tags,list) else re.findall(r'#\w+',tags);P={};do=[]
    stem=lambda w:re.sub(r'(ing|ies|es|s|ed)$','',w);has=lambda t:bool(main) and all(stem(w) in {stem(x) for x in norm(t)} for w in main if len(w)>2)
    for n,mx,ok,cmd in(('search phrase in the first line',4,has(first),f"Write the search phrase \"{m.get('main','')}\" into the first line of the caption."),('further search words',3,sum(all(stem(w) in {stem(x) for x in norm(cap+' '+str(m.get('title'))+' '+str(m.get('script'))+' '+' '.join(tags))} for w in norm(k) if len(w)>3) for k in m.get('more',[]))>=2,'Use at least two more search phrases in caption or narration: '+', '.join(m.get('more',[])[:4])+'.'),('hashtags',3,3<=len(tags)<=5 and not any(t.lower() in('#fyp','#viral','#foryou','#explore') for t in tags),'Three to five exact hashtags, none of the empty ones (#fyp, #viral).')):
        P[n]=[mx if ok else 0,mx]
        if not ok: do.append(cmd)
    return P,do
# ---- what has to be watched
CHAIN="""THE QUESTION CHAIN, the reason why nobody scrolls on. It carries the whole film:
- The hook opens one question in the first two seconds.
- Every 6 to 10 seconds the open question gets its real answer, and the same sentence or the very next one opens a new, bigger question. So 5 to 7 links in 50 to 60 seconds, and never one second without something the viewer still has to know.
- Most questions are not asked aloud: a fact, an object, a half sentence or a wrong step opens them ("The second glass was not for me." "Then I saw the date."). At most two are spoken as real questions. Never "but wait", "guess what", "stay until the end".
- Never hold an answer back longer than 10 seconds and never answer with nothing: each answer is a reward of its own, surprising or useful.
- The last answer is the biggest. It answers the question of the hook and makes line 1 mean something new, so the film runs back into its start."""
LOOK=dict(hook=(14,'The first two seconds, as if it came up between others: does the thumb stop? 10 = the picture alone raises a question and the first words make it bigger. 5 = one understands the topic but feels nothing.'),
 hold=(12,'From second 3 to the end: the chain of questions. The hook opens one, its answer comes within 6 to 10 seconds and opens the next and bigger one, and so on to the end; something new happens every two to four seconds. Name the exact second where a stranger would leave. 10 = no such second; 7 at most if for more than 10 seconds no new question is opened or an answer never comes.'),
 clear=(8,'Seen once on a phone without sound: does one know who, what and why all the time? Text big enough, nothing cut off or covered, pictures show what is said. 10 = a ten year old can retell it.'),
 payoff=(10,'The ending: is it worth the wait, surprising and yet logical, or the answer one wanted? 10 = one says "no way" or swallows. 5 = it just stops.'),
 send=(10,'Is there one certain person one would send this to, or a fight one wants to join in the comments, without being asked to? 10 = one has the name in mind at once.'),
 craft=(5,'Voice, music, effects, animation: does it sound and look like a good studio, human voice, no mistakes, no cheap template? 10 = nothing to improve.'),
 loop=(5,'Does the end flow back into the start, or make one watch again? 10 = one does not notice the restart.'))
FMT=_o(seen=_l,questions=dict(type='array',items=_o(opened=_s,question=_s,answered=_s)),leaves_at=_s,**{k:_o(why=_s,points=_i) for k in LOOK},broken=_l,commands=_l,new=_o(hook_on_screen=_s,first_line=_s,cover_text=_s,ending=_s))
def watch(f,m,cover=None,n=2,base=None):
    """two independent viewings of a small copy, sound included"""
    with tempfile.TemporaryDirectory() as T:
        s=T+'/s.mp4'
        for h,c in((960,30),(720,33)):
            subprocess.run(['ffmpeg','-y','-v','error','-i',f,'-vf',f'scale=-2:{h},fps=15','-c:v','libx264','-preset','fast','-crf',str(c),'-pix_fmt','yuv420p','-c:a','aac','-b:a','64k','-ac','1','-movflags','+faststart',s],check=True)
            if os.path.getsize(s)<13e6: break
        film=dict(inlineData=dict(mimeType='video/mp4',data=base64.b64encode(open(s,'rb').read()).decode()),videoMetadata=dict(fps=3));pic=[]
        if cover and os.path.exists(cover): subprocess.run(['ffmpeg','-y','-v','error','-i',cover,'-vf','scale=540:-2',T+'/c.jpg'],check=True);pic=[dict(text='THE COVER:'),dict(inlineData=dict(mimeType='image/jpeg',data=base64.b64encode(open(T+'/c.jpg','rb').read()).decode()))]
        p=f"""You decide for a network of short video pages what may go out. You have watched ten thousand reels and know which ones got ten million views and which ones died at two hundred. You are fair but very hard to impress: most films you see are a 5 or 6. 8 is better than nearly everything in the feed today, 9 is one you would bet your own money on, 10 comes once a month. Never give a point out of politeness, and never hold one back from something that is really that good.

PAGE: {m.get('page')} ({m.get('niche','')}). Viewers: mostly the United States, phone in hand, half of them without sound.
TITLE: {m.get('title')}
CAPTION: {m.get('caption')}
{('WHAT THE VIEWERS OF THIS PAGE REALLY DID: '+str(m['proof'])[:1500]) if m.get('proof') else ''}

Watch the whole film with its sound. First write in "seen" what happens every two or three seconds, so that you judge what is there and not what was meant. Then judge, each with one sentence of proof from the film and 1 to 10 points:
"""+'\n'.join(f'{k}: {t}' for k,(w,t) in LOOK.items())+"""
questions: every question the film opens in the viewer's head, in order: the second it opens, the question, the second it is really answered (or never).
leaves_at: the second where the first strangers leave, and why.
broken: only real faults that must not go out: unreadable or cut-off text, a wrong or contradictory number, a face or main thing hidden, wrong picture for the words, sound that breaks, content that platforms restrict. Empty list if there are none.
commands: 3 to 6 orders for the robot that makes the film again, the most valuable first. Each one exact and doable by changing words, order, timing, pictures or cover: what, where, and how it should be instead. Nothing about filming, actors, budgets or asking for likes and comments.
new: hook_on_screen (at most 6 words), first_line (spoken, at most 12 words), cover_text (at most 4 words), ending (the last spoken sentence). Better than now, true to the facts of the film. If one is already perfect, repeat it."""
        o=[]
        for k in range(n):
            try: o.append(ask([film,*pic,dict(text=p)],FMT,.35+.1*k,wait=420 if not o else 90))
            except NoVerdict:
                if not o: raise
            if o and base is not None and base+sum(w*max(1,min(10,o[0][0][k]['points']))/10 for k,(w,_) in LOOK.items())<PASS-8: break
        return o
def judge(f,m,cover=None):
    """-> dict(score, passed, parts, commands, new, broken, facts, judges)"""
    P,facts,do=measure(f,m);K,do2=found(m);P.update(K);V=watch(f,m,cover,base=sum(a for a,_ in P.values()));cap=lambda x:max(1,min(10,int(x)))
    links=sum(len([q for q in v['questions'] if re.search(r'\d',q['answered'])]) for v,_ in V)/len(V);need_=max(2,round(facts['seconds']/13))
    if links<need_:
        do.append(f'Build the chain of questions: now only {links:.0f} questions are opened and answered. Every 6 to 10 seconds an answer that opens the next, bigger question, {need_+1} or more links.')
        for v,_ in V: v['hold']['points']=min(7,int(v['hold']['points']))
    facts['questions']=round(links,1)
    for k,(w,_) in LOOK.items(): P[k]=[round(w*sum(cap(v[k]['points']) for v,_ in V)/len(V)/10,1),w]
    broken=[b for v,_ in V for b in v['broken'] if len(b)>4];both=all(v['broken'] for v,_ in V);total=sum(a for a,_ in P.values())
    if both: total=min(total,84)   # a fault that every viewing sees never goes out
    low=min(V,key=lambda v:sum(cap(v[0][k]['points'])*LOOK[k][0] for k in LOOK))[0];C=list(dict.fromkeys([*(broken if both else []),*low['commands'],*do,*do2]))[:10]
    return dict(score=round(total),passed=round(total)>=PASS,parts=P,why={k:low[k]['why'] for k in LOOK},leaves_at=low['leaves_at'],commands=C,new=low['new'],broken=broken if both else [],facts=facts,judges=[m for _,m in V])
def show(v):
    """what may stand in a public log: points and orders, no private numbers"""
    return f"JUDGE {v['score']}/100 {'GOES OUT' if v['passed'] else 'NOT YET'} | "+' '.join(f"{k} {a:g}/{b}" for k,(a,b) in v['parts'].items())+f" | {v['facts']} | {v['judges']}"+('' if v['passed'] else '\n  leaves: '+v['leaves_at']+'\n  - '+'\n  - '.join(v['commands']))
def need(at=None,now=None):
    """Points a film needs. Five reels a day have to go out, so close to its time the best that is there may go, but never under 80: 90, from 40 minutes before its time 85, after its time 80"""
    import datetime
    if at is None: return PASS
    left=(at-(now or datetime.datetime.now(datetime.timezone.utc))).total_seconds()/60;return PASS if left>40 else 85 if left>0 else 80
def ok(v,at=None,now=None): return bool(v['passed'] or v['score']>=need(at,now) and not v.get('broken'))
def one(f,m,cover=None):
    """search words, caption, verdict. Returns (verdict, search words)"""
    k=m.get('search') or keywords(m)
    if k: m.update(caption=dress(m.get('caption',''),k),tags=k['tags'],main=k['main'],more=k['more'])
    return judge(f,m,cover),k
if __name__=='__main__' and sys.argv[1]=='--lab':
    import glob
    for g in sorted(glob.glob(sys.argv[2]+'/*.meta.json')):
        f=g[:-10];m=json.load(open(g));print('=====',os.path.basename(f),m['page'],'|',m['title'],flush=True)
        try: v,k=one(f+'.mp4',m,f+'.jpg')
        except NoVerdict as e: print('NO VERDICT:',e);break
        print(show(v),'\nCAPTION:',m['caption'].replace('\n',' / '),m['tags'],'\nNEW:',v['new'],flush=True);json.dump(v,open(f+'.verdict.json','w'),ensure_ascii=False,indent=1)
    sys.exit()
if __name__=='__main__':
    f=sys.argv[1];m=json.load(open(sys.argv[2]))
    try: v,k=one(f,m,sys.argv[3] if len(sys.argv)>3 else None);v.update(caption=m.get('caption',''),tags=m.get('tags',[]))
    except NoVerdict as e: print('NO VERDICT:',e);sys.exit(4)
    json.dump(v,open(re.sub(r'\.\w+$','',f)+'.verdict.json','w'),ensure_ascii=False,indent=1);print(show(v));sys.exit(0 if v['passed'] else 3)
