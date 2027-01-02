"""Two Coffees: takes the next story, voices and renders it, posts it as a Reel with its cover, caption and hashtags, remembers it.
python3 run.py            normal run (GitHub asks every 20 minutes)
python3 run.py --dry ID   make one story without posting"""
import datetime,json,os,random,re,subprocess,sys,time,urllib.parse,pathlib
from zoneinfo import ZoneInfo
from parse import parse
import cast as CAST
import tvoice as TOWN
import viral,jury,sendback
isT=lambda i:i[0]=='t' # Little Town: narrated 3D stories with many characters
BASE=lambda i:i[:-1] if i[0] in'pqt' else i
PART=lambda i:{'a':1,'b':2}[i[-1]] if i[0] in'pqt' else 0
CFG=json.load(open('config.json'));API=f"https://graph.facebook.com/{CFG['graph_version']}";TZ=ZoneInfo(CFG['timezone']);ST='state.json'
PAGE,TOK=os.environ.get('FB_PAGE_ID',''),os.environ.get('FB_PAGE_TOKEN','')
USER=os.environ.get('FB_USER_TOKEN','')
state=json.load(open(ST)) if os.path.exists(ST) else dict(start=None,used=[],posted={})
def clean(s):
    s=str(s)
    for k in(TOK,USER): s=s.replace(k,'***') if k else s
    return s
def call(method,url,data=None,headers=(),file=None,t=300):
    cmd=['curl','-sS','-m',str(t),'-X',method,url]
    for h in headers: cmd+=['-H',h]
    if file: cmd+=['--data-binary','@'+file]
    for k,v in (data or {}).items(): cmd+=['--data-urlencode',f'{k}={v}']
    r=subprocess.run(cmd,capture_output=True,text=True)
    try: j=json.loads(r.stdout)
    except Exception: raise RuntimeError(clean(f'bad reply {r.returncode} {r.stdout[:200]} {r.stderr[:200]}'))
    if isinstance(j,dict) and 'error' in j: raise RuntimeError(clean(json.dumps(j['error'])[:500]))
    return j
import bare
def retry(f,n=3):
    for i in range(n):
        try: return f()
        except Exception as e:
            print('  attempt',i+1,'failed:',clean(e),flush=True)
            if i==n-1 or '"code": 190' in str(e) or '"code": 368' in str(e): raise
            time.sleep(20*(i+1))
def facebook(mp4,c):
    size=os.path.getsize(bare.bare(mp4))
    def up():
        s=call('POST',f'{API}/{PAGE}/video_reels',dict(upload_phase='start',access_token=TOK))
        call('POST',f"https://rupload.facebook.com/video-upload/{CFG['graph_version']}/{s['video_id']}",headers=[f'Authorization: OAuth {TOK}','offset: 0',f'file_size: {size}','Content-Type: application/octet-stream'],file=mp4);return s['video_id']
    v=retry(up)                      # publishing is retried on the same upload, so a hiccup cannot double-post
    retry(lambda:call('POST',f'{API}/{PAGE}/video_reels',dict(upload_phase='finish',video_id=v,video_state='PUBLISHED',title=c['title'],description=c['text']+'\n\n'+c['tags'],is_ai_generated='true',access_token=TOK)));return v
def ig_id(): return call('GET',f'{API}/{PAGE}?fields=instagram_business_account&access_token={urllib.parse.quote(TOK)}').get('instagram_business_account',{}).get('id')
def instagram(mp4,c,ig,thumb):
    size=os.path.getsize(bare.bare(mp4))
    def up():
        m=call('POST',f'{API}/{ig}/media',dict(media_type='REELS',is_ai_generated='true',upload_type='resumable',caption=(c['text']+'\n\n'+c['tags'])[:2150],share_to_feed='true',thumb_offset=thumb,access_token=TOK))
        call('POST',m.get('uri') or f"https://rupload.facebook.com/ig-api-upload/{CFG['graph_version']}/{m['id']}",headers=[f'Authorization: OAuth {TOK}','offset: 0',f'file_size: {size}','Content-Type: application/octet-stream'],file=mp4)
        for _ in range(60):
            s=call('GET',f"{API}/{m['id']}?fields=status_code,status&access_token={urllib.parse.quote(TOK)}")
            if s.get('status_code')=='FINISHED': return m['id']
            if s.get('status_code') in('ERROR','EXPIRED'): raise RuntimeError(clean(s))
            time.sleep(8)
        raise RuntimeError('Instagram is still processing')
    m=retry(up);return retry(lambda:call('POST',f'{API}/{ig}/media_publish',dict(creation_id=m,access_token=TOK))['id'])
def save(msg):
    json.dump(state,open(ST,'w'),indent=0)
    if not os.environ.get('GITHUB_ACTIONS'): return
    for c in(['git','add',ST],['git','commit','-qm',msg]): subprocess.run(c,check=False)
    for _ in range(4):
        if subprocess.run(['git','push','-q']).returncode==0: return
        subprocess.run(['git','pull','-q','--rebase'])
    raise SystemExit('could not save state; stopping so nothing is posted twice')
def cover(v,jpg):
    r=subprocess.run(['curl','-sS','-m','120','-X','POST',f'{API}/{v}/thumbnails','--form-string','is_preferred=true','--form-string','access_token='+TOK,'-F',f'source=@{jpg};type=image/jpeg'],capture_output=True,text=True)
    try: ok=bool(json.loads(r.stdout).get('success'))
    except Exception: ok=False
    print('cover',ok or clean(r.stdout[:300]),flush=True);return ok
def queue():
    t='\n'.join(open(f).read() for f in('series.txt','hand.txt','stories.txt') if os.path.exists(f))
    return [b for b in TOWN.blocks() if b[1:].split('|')[0] not in state['used']]+[b.strip() for b in re.split(r'\n(?=#)','\n'+t) if b.strip() and b.strip()[1:].split('|')[0] not in state['used']]
def pitch(b):
    """what a viewer gets to know in the first seconds"""
    L=b.split('\n');g=lambda k:next((l[len(k):].strip() for l in L if l.startswith(k)),'');return f"{L[0].split('|')[1]}. First words: \"{g('N ').replace(' / ',' ')}\" {g('say:')}"
def proof():
    try: import learn;L=learn.ranked(learn.load());return learn.table(L[:5]+L[-5:] if len(L)>9 else L)
    except Exception: return ''
def rate():
    """score the stories that wait, with what earlier ones really did on the page"""
    try: import learn;L=learn.ranked(learn.load());proof=learn.table(L[:5]+L[-5:] if len(L)>9 else L)
    except Exception: proof=''
    if viral.rate([(BASE(b[1:].split('|')[0]),pitch(b)) for b in queue() if b[1]=='t' and PART(b[1:].split('|')[0])==1],state.setdefault('viral',{}),'"Two Coffees", emotional 3D stories about love and family on Facebook',proof): save('Viral scores')
def ordered(slot):
    """Part 2 always follows its Part 1 in the very next slot. New two-part stories start in slots 1, 2 and 4; slots 3 and 5 carry a complete story unless a Part 2 is waiting. Little Town stories come first in every slot; the older style only fills in when none is left."""
    Q=[b for b in queue() if not sendback.waits(state.get('judge',{}),b[1:].split('|')[0],b)];I={b[1:].split('|')[0]:b for b in Q};n=len(CFG['slots'][:CFG['per_day']]);two=[i for i in I if PART(i)==2 and BASE(i)+'a' in state['used']]
    town=sorted([i for i in I if isT(i) and PART(i)==1 and BASE(i)+'b' in I],key=lambda i:-viral.score(state.get('viral',{}),BASE(i)))[:3]   # the highest viral score first
    one=[i for i in I if PART(i)==1 and BASE(i)+'b' in I and not isT(i)];sg=[i for i in I if not PART(i)];rest=one[:3]+sg[:3] if slot in(1,2,4) else sg[:3]+one[:3]
    return [I[i] for i in two[:1]+town+rest]
TAGS=dict(family='#family #familystory #siblings'.split(),friends='#friendship #bestfriends #friendshipstory'.split(),sad='#sadstory #heartbreak #grief #missingyou'.split(),warm='#marriage #secondchance #loveadvice #reallove'.split(),more='#shortstory #animatedstory #storytime #couple'.split())
def town_caption(s):
    r=random.Random(s['id']);p=s['part'];h=re.sub(r"[A-Za-z][A-Za-z']*",lambda m:m[0].capitalize(),s['title']);more='Part 2 is next on this page.'
    if p==2: o=state.get('series',{}).get(BASE(s['id']));more=f"Part 1: https://www.facebook.com/reel/{o['video']}" if o and o.get('video') else ''
    return dict(title=f"{h} (Part {p})"[:90],text='\n\n'.join(x for x in(s.get('say') or h+'.',s.get('ask'),more,'An original animated story by Two Coffees.') if x),tags=' '.join(['#lovestory',*r.sample(['#marriage','#relationships','#couple','#truelove'],2),*r.sample(['#animatedstory','#shortstory','#storytime'],2)]))
def caption(s):
    c=caption0(s);k=state.get('search',{}).get(s['id'])   # the words people search for, chosen with the judge
    if k: c.update(text=jury.dress(c['text'],k),tags=' '.join(k['tags']))
    return c
def judged(s,mp4,jpg,at=None):
    idn=s['id'];W=json.load(open(f'out/{idn}.json'));c=caption(s);b0=next((b for b in queue() if b[1:].startswith(idn+'|')),'')
    return sendback.gate(state.setdefault('judge',{}),state.setdefault('search',{}),idn,mp4,jpg,b0,dict(page='Two Coffees',niche='emotional 3D stories about love and family, often in two parts',title=c['title'],caption=c['text'],tags=c['tags'],script=' '.join(p for q in TOWN.load(idn)['beats'] for p in q['parts']) if isT(idn) else '',min=48,max=62,proof=proof()),at)
def caption0(s):
    if isT(s['id']): return town_caption(s)
    r=random.Random(s['id']);h=s['title'];p=s.get('part');h+='' if h[-1] in '?!' else '.'
    kind='family' if re.search('BROTHER|SISTER|MOTHER|FATHER|FAMILY|MUM|DAD|SON|DAUGHTER',s['chip']) else 'friends' if 'FRIEND' in s['chip'] else 'sad' if s['solo'] else 'warm'
    tg=(['#lovestory','#relationships']+r.sample(TAGS[kind],1) if kind in('sad','warm') else r.sample(TAGS[kind],3))+r.sample(TAGS['more'][:3],2)
    more='';o=state.get('series',{}).get(BASE(s['id'])) if p==2 else None
    if p==1: more='\n\nPart 2 is next on this page.'
    if o and o.get('video'): more=f"\n\nPart 1: https://www.facebook.com/reel/{o['video']}"
    return dict(title=(h.rstrip('.')+(f' (Part {p})' if p else ''))[:90],text=f"{h}{f' Part {p} of 2.' if p else ''}\n\n{s['ask']}{more}\n\nAn original animated story by Two Coffees.",tags=' '.join(dict.fromkeys(tg)))
def prepare(want=None,slot=1):
    """pick the next story, cast it, record the voices and the music. Everything the film needs is then in out/"""
    pathlib.Path('out').mkdir(exist_ok=True);pathlib.Path('stories').mkdir(exist_ok=True);n0=len(state['used'])
    if not want:
        try: rate()
        except Exception as e: print('no viral scores:',clean(repr(e))[:100],flush=True)
        B={b[1:].split('|')[0]:b for b in TOWN.blocks()};q=sendback.again(state.get('judge',{}),lambda i:B.get(i) if i not in state['used'] and isT(i) else None)
        if q:   # first what the judge sent back: it is written again by his commands
            try:
                if sendback.remake(q,state['judge'][q]): subprocess.run(['git','add','town_bank.txt','town.txt']);state.setdefault('viral',{})[BASE(q)]=[97,0];save(f'{q}: written again after the judge')
            except Exception as e: print('not written again:',clean(repr(e))[:200],flush=True)
    todo=ordered(slot) if not want else [x for x in queue() if x[1:].startswith(want+'|')]
    for b in todo:
        idn=b[1:].split('|')[0]
        if isT(idn):
            try:
                J=TOWN.load(idn);s={k:J.get(k) for k in('id','title','part','say','ask')};s['hook']=J['title']
                subprocess.run([sys.executable,'tvoice.py',idn],check=True,timeout=1500);d=json.load(open(f'out/{idn}.json'))['dur']
                if not 42<=d<=66: raise RuntimeError(f'{d}s long')
                subprocess.run([sys.executable,'tscore.py',f'out/{idn}.json'],check=True,timeout=600);json.dump(s,open(f'out/{idn}.meta.json','w'),ensure_ascii=False)
                if len(state['used'])>n0 and not want: save('Skipped a story that could not be made')
                return idn
            except Exception as e:
                print('story skipped:',idn,clean(repr(e))[:300],flush=True)
                if want: raise
                failed(idn,3);continue
        try:
            s=parse(b)[0];tw=next((x for x in queue() if PART(idn)==1 and x[1:].startswith(BASE(idn)+'b|')),None);k=state.get('series',{}).get(BASE(idn),{}).get('cast') if PART(idn)==2 else None
            if PART(idn)==2 and not k: tw=next((x for x in queue() if x[1:].startswith(BASE(idn)+'a|')),None)
            k=k or CAST.cast(s,state.get('looks',[]),parse(tw)[0] if tw else None);CAST.apply(s,k);s['castrec']=k;s['title']=CAST.title(s);json.dump(s,open(f'stories/{idn}.json','w'),ensure_ascii=False)
            subprocess.run([sys.executable,'voice.py',f'stories/{idn}.json'],check=True,timeout=600)
            d=json.load(open(f'out/{idn}.json'))['dur']
            if not 24<=d<=55: raise RuntimeError(f'{d}s long')
            subprocess.run([sys.executable,'score.py',f'out/{idn}.json'],check=True,timeout=600);json.dump(s,open(f'out/{idn}.meta.json','w'),ensure_ascii=False)
            if len(state['used'])>n0 and not want: save('Skipped a story that could not be made')
            return idn
        except Exception as e:
            print('story skipped:',idn,clean(repr(e))[:300],flush=True)
            if want: raise
            failed(idn,3)
    raise SystemExit('No story could be made. The writer needs attention.')
def failed(idn,limit):
    """viewers are waiting for a Part 2, and a render can fail by chance, so try again before giving up"""
    t=state.setdefault('tries',{});t[idn]=t.get(idn,0)+1
    if (PART(idn)==2 or limit==2) and t[idn]<limit: save(f'{idn} will be tried again');raise SystemExit(f'{idn} failed, trying again on the next check.')
    state['used']+=[idn]+([BASE(idn)+'b'] if PART(idn)==1 else [])
def film(idn,parts=0):
    """join the stretches (or render the lot here) and check the result: length, 1080 x 1920, 60 frames a second"""
    if parts:
        n=len([f for f in os.listdir('out') if f.startswith(idn+'.part')])
        if n!=parts: raise RuntimeError(f'only {n} of {parts} stretches arrived')
        subprocess.run(['node','render.mjs',idn,'join'],check=True,timeout=600)
    else: subprocess.run(['node','render.mjs',idn],check=True,timeout=14000)
    f=f'out/{idn}.mp4';v=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height,avg_frame_rate,nb_frames:format=duration','-of','json',f],capture_output=True,text=True).stdout);q=v['streams'][0];d=float(v['format']['duration']);want=json.load(open(f'out/{idn}.json'))['dur']
    print('film',q['width'],'x',q['height'],q['avg_frame_rate'],'fps',round(d,1),'s',round(os.path.getsize(f)/1e6),'MB',flush=True)
    a,b=map(int,q['avg_frame_rate'].split('/'))
    if abs(d-want)>.6 or (q['width'],q['height'])!=(1080,1920) or abs(a/b-60)>.5 or os.path.getsize(f)<2e6: raise RuntimeError(f'bad video {d}s {q}')
    return json.load(open(f'out/{idn}.meta.json')),f,f'out/{idn}.jpg'
def series(idn,s,c,rec):
    """remember the cast for Part 2, and once Part 2 is out, link it from Part 1"""
    if not PART(idn): return
    S=state.setdefault('series',{})
    if PART(idn)==1: S[BASE(idn)]=dict(cast=s.get('castrec'),video=rec.get('facebook'),text=c['text']+'\n\n'+c['tags']);return
    o=S.pop(BASE(idn),None)
    if not(o and o.get('video') and rec.get('facebook')): return
    try: call('POST',f"{API}/{o['video']}",dict(description=o['text'].replace('Part 2 is next on this page.',f"Part 2: https://www.facebook.com/reel/{rec['facebook']}"),access_token=TOK));print('part 1 now links to part 2',flush=True)
    except Exception as e: print('part 1 link not added:',clean(e),flush=True)
# breathing room: nothing new on the page until the last post has had about two hours to itself
GAP=datetime.timedelta(minutes=CFG.get('gap_minutes',115))
def fresh(f):
    """the newest saved copy: reels and wallpapers are made by separate jobs"""
    try: subprocess.run(['git','fetch','-q','origin','main'],check=True,timeout=90,capture_output=True);return json.loads(subprocess.run(['git','show','FETCH_HEAD:'+f],capture_output=True,text=True,check=True).stdout)
    except Exception: return json.load(open(f)) if os.path.exists(f) else {}
def last_out(): return max((datetime.datetime.fromisoformat(v['at']) for f in(ST,'walls.json') for v in fresh(f).get('posted',{}).values() if v.get('at')),default=datetime.datetime(2020,1,1,tzinfo=TZ))
def clock(h,day): hh,mm=map(int,h.split(':'));return day.replace(hour=hh,minute=mm,second=0,microsecond=0)
def hold(at,last=last_out):
    """everything is ready: wait for the exact time, and for the last post to have had its two hours"""
    for _ in range(3):
        t=max(at,last()+GAP);w=(t-datetime.datetime.now(TZ)).total_seconds()
        if w<=0: return
        print(f'ready, waiting {w/60:.0f} min until {t:%H:%M} New York time',flush=True);time.sleep(min(w,5400))
def due(now):
    if last_out()+GAP>now+datetime.timedelta(minutes=CFG['lead_minutes']): return []   # too close to the last post, a later check takes it
    return missing(now,CFG['lead_minutes'])
def missing(now,lead):
    d=(now.date()-datetime.date.fromisoformat(state['start'])).days+1;o=[]
    for i,h in enumerate(CFG['slots'][:CFG['per_day']],1):
        hh,mm=map(int,h.split(':'));at=now.replace(hour=hh,minute=mm,second=0,microsecond=0)
        if at-datetime.timedelta(minutes=lead)<=now and f'{d}-{i}' not in state['posted']: o.append((d,i))
    return o
def connect():
    """No Page key saved: take the Page's key from the owner's long-lived one, fresh each run."""
    global PAGE,TOK
    if (PAGE and TOK) or not USER: return
    for p in retry(lambda:call('GET',f'{API}/me/accounts?limit=100&fields=id,name,access_token&access_token='+urllib.parse.quote(USER))).get('data',[]):
        if p['name']==CFG['page']: PAGE,TOK=p['id'],p['access_token']
    if not TOK: raise SystemExit(CFG['page']+' is not ticked in the saved key.')
def arg(k): return sys.argv[sys.argv.index(k)+1] if k in sys.argv and sys.argv.index(k)+1<len(sys.argv) else None
def out(**k):
    for a,b in k.items(): print(a,b);open(os.environ.get('GITHUB_OUTPUT','/dev/null'),'a').write(f'{a}={b}\n')
def main():
    if '--dry' in sys.argv:
        idn=arg('--dry')
        if '--prepare' in sys.argv: out(id=prepare(idn));return
        if '--finish' not in sys.argv: prepare(idn)
        s,f,j=film(idn,int(arg('--finish') or 0));print('would go out:',judged(s,f,j)) if os.environ.get('GEMINI_API_KEY') else None;c=caption(s);print(c['title'],'\n---\n'+c['text']+'\n\n'+c['tags']);return
    if '--check' in sys.argv:
        n=len(due(datetime.datetime.now(TZ))) if state['start'] else 1;ok=bool(PAGE and TOK or USER);go=int(ok and n>0);print('due',n,'ready',ok);open(os.environ.get('GITHUB_OUTPUT','/dev/null'),'a').write(f'go={go}\n');return
    connect()
    if not(PAGE and TOK): print('Waiting for FB_PAGE_ID and FB_PAGE_TOKEN secrets.');return
    now=datetime.datetime.now(TZ)
    if not state['start']:
        state['start']=str(now.date());todo=due(now)
        for d,i in todo[:-1]: state['posted'][f'{d}-{i}']=dict(skipped='before launch')
        if not todo: todo=[(1,1)]
    else: todo=due(now)
    if '--now' in sys.argv and '--prepare' in sys.argv: # an extra reel, outside the normal times
        w=arg('--now');idn=prepare(w);json.dump([(now.date()-datetime.date.fromisoformat(state['start'])).days+1,'x-'+idn],open(f'out/{idn}.slot.json','w'));out(id=idn);return
    if not todo and not arg('--id'): print('Nothing due.');return
    d,i=todo[0] if todo else (0,0)
    if '--prepare' in sys.argv: idn=prepare(slot=i);json.dump([d,i],open(f'out/{idn}.slot.json','w'));out(id=idn);return
    idn=arg('--id')
    if idn:
        d,i=json.load(open(f'out/{idn}.slot.json'))
        if f'{d}-{i}' in state['posted'] or idn in state['used']: print('Already posted.');return
        if state.get('sending')==idn: state['used'].append(idn);state['posted'][f'{d}-{i}']=dict(story=idn,at=now.isoformat(timespec='minutes'),facebook=None,unsure=1);state.pop('sending');save(f'{idn} was sent before a crash, not sent again');print('Sent before a crash.');return
        try: s,mp4,jpg=film(idn,int(arg('--finish')))
        except Exception as e: print('film failed:',clean(repr(e))[:300],flush=True);failed(idn,2 if PART(idn)!=2 else 3);save(f'{idn} given up');raise SystemExit('Film failed.')
    else: idn=prepare(slot=i);s,mp4,jpg=film(idn)
    at=clock(CFG['slots'][i-1],datetime.datetime.combine(datetime.date.fromisoformat(state['start'])+datetime.timedelta(days=d-1),datetime.time(12),TZ)) if isinstance(i,int) and i else None
    good=judged(s,mp4,jpg,at)
    if not good: save(f"{idn}: "+('the judge had no time' if good is None else f"judge {state['judge'][idn]['score']}, sent back"));return
    # Facebook only: a linked Instagram may be somebody's own profile
    if isinstance(i,int) and i and '--dry' not in sys.argv: hold(clock(CFG['slots'][i-1],datetime.datetime.combine(datetime.date.fromisoformat(state['start'])+datetime.timedelta(days=d-1),datetime.time(12),TZ)));now=datetime.datetime.now(TZ)
    ig=retry(ig_id) if CFG.get('instagram') else None;c=caption(s);rec=dict(story=idn,at=now.isoformat(timespec='minutes'));err=[]
    state['sending']=idn;save(f'{idn} is going out')   # written down BEFORE the upload: a crash can lose a reel, never repeat one
    for name,fn in(('facebook',lambda:facebook(mp4,c)),('instagram',lambda:instagram(mp4,c,ig,900) if ig else None)):
        try: rec[name]=fn();print(name,rec[name],flush=True)
        except Exception as e: err.append(f'{name}: {clean(e)}')
    if rec.get('facebook'):
        for k in range(4):
            time.sleep(20*k)
            if cover(rec['facebook'],jpg): rec['cover']=1;break
    if rec.get('facebook') or rec.get('instagram'): state['posted'][f'{d}-{i}']=rec;state['used'].append(idn);k=s.get('castrec');series(idn,s,c,rec)
    if (rec.get('facebook') or rec.get('instagram')) and k: state['looks']=(state.get('looks',[])+[{w:{q:k[w][q] for q in('key','h','hc','s','n','v')} for w in'ML'}] if PART(idn)!=2 else state.get('looks',[]))[-30:];rec['cast']=k['M']['n']+' + '+k['L']['n']
    state.pop('sending',None)
    if err: state['last_error']=err
    else: state.pop('last_error',None)
    state.get('tries',{}).pop(idn,None)
    save(f"Day {d} reel {i}: {idn} {s['hook'][:60]}")
    if err: raise SystemExit('\n'.join(err))
if __name__=='__main__': main()
