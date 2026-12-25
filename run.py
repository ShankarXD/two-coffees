"""Two Coffees: takes the next story, voices and renders it, posts it as a Reel with its cover, caption and hashtags, remembers it.
python3 run.py            normal run (GitHub asks every 20 minutes)
python3 run.py --dry ID   make one story without posting"""
import datetime,json,os,random,re,subprocess,sys,time,urllib.parse,pathlib
from zoneinfo import ZoneInfo
from parse import parse
import cast as CAST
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
def retry(f,n=3):
    for i in range(n):
        try: return f()
        except Exception as e:
            print('  attempt',i+1,'failed:',clean(e),flush=True)
            if i==n-1 or '"code": 190' in str(e) or '"code": 368' in str(e): raise
            time.sleep(20*(i+1))
def facebook(mp4,c):
    size=os.path.getsize(mp4)
    def up():
        s=call('POST',f'{API}/{PAGE}/video_reels',dict(upload_phase='start',access_token=TOK))
        call('POST',f"https://rupload.facebook.com/video-upload/{CFG['graph_version']}/{s['video_id']}",headers=[f'Authorization: OAuth {TOK}','offset: 0',f'file_size: {size}','Content-Type: application/octet-stream'],file=mp4);return s['video_id']
    v=retry(up)                      # publishing is retried on the same upload, so a hiccup cannot double-post
    retry(lambda:call('POST',f'{API}/{PAGE}/video_reels',dict(upload_phase='finish',video_id=v,video_state='PUBLISHED',title=c['title'],description=c['text']+'\n\n'+c['tags'],is_ai_generated='true',access_token=TOK)));return v
def ig_id(): return call('GET',f'{API}/{PAGE}?fields=instagram_business_account&access_token={urllib.parse.quote(TOK)}').get('instagram_business_account',{}).get('id')
def instagram(mp4,c,ig,thumb):
    size=os.path.getsize(mp4)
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
    t=open('hand.txt').read()+'\n'+(open('stories.txt').read() if os.path.exists('stories.txt') else '')
    return [b.strip() for b in re.split(r'\n(?=#)','\n'+t) if b.strip() and b.strip()[1:].split('|')[0] not in state['used']]
TAGS=dict(sad='#sadstory #heartbreak #grief #missingyou'.split(),warm='#marriage #secondchance #loveadvice #reallove'.split(),more='#shortstory #animatedstory #storytime #couple'.split())
def caption(s):
    r=random.Random(s['id']);h=s['hook'].strip().rstrip('.');h=h[0]+h[1:].lower() if h.isupper() else h
    h=re.sub(r"\b(maya|leo|sofia|ella|"+'|'.join(c['name'].lower() for c in s['cast'].values() if c.get('name'))+r")\b",lambda m:m[0].title(),h);h=re.sub(r"(?<=[.?!] )[a-z]",lambda m:m[0].upper(),h);h=re.sub(r"\bi('m|'ll|)\b",lambda m:'I'+m[1],h)
    if h[-1] not in '?!': h+='.'
    sad=bool(s['solo']);tg=['#lovestory','#relationships']+r.sample(TAGS['sad' if sad else 'warm'],1)+r.sample(TAGS['more'],2)
    return dict(title=h.rstrip('.')[:90],text=f"{h}\n\n{s['ask']}\n\nAn original animated story by Two Coffees, with AI voices.",tags=' '.join(dict.fromkeys(tg)))
def make(want=None):
    pathlib.Path('out').mkdir(exist_ok=True);pathlib.Path('stories').mkdir(exist_ok=True)
    for b in queue()[:4] if not want else [x for x in queue() if x[1:].startswith(want+'|')]:
        idn=b[1:].split('|')[0]
        try:
            s=parse(b)[0];k=CAST.cast(s,state.get('looks',[]));CAST.apply(s,k);s['castrec']=k;json.dump(s,open(f'stories/{idn}.json','w'),ensure_ascii=False)
            subprocess.run([sys.executable,'voice.py',f'stories/{idn}.json'],check=True,timeout=600)
            d=json.load(open(f'out/{idn}.json'))['dur']
            if not 27<=d<=45: raise RuntimeError(f'{d}s long')
            subprocess.run(['node','render.mjs',idn],check=True,timeout=5400)
            d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'out/{idn}.mp4'],capture_output=True,text=True).stdout)
            if not 27<=d<=45.5 or os.path.getsize(f'out/{idn}.mp4')<2e6: raise RuntimeError(f'bad video {d}s')
            return idn,s,f'out/{idn}.mp4',f'out/{idn}.jpg'
        except Exception as e:
            print('story skipped:',idn,clean(repr(e))[:300],flush=True)
            if want: raise
            state['used'].append(idn)
    raise SystemExit('No story could be made. The writer needs attention.')
def due(now):
    d=(now.date()-datetime.date.fromisoformat(state['start'])).days+1;o=[]
    for i,h in enumerate(CFG['slots'][:CFG['per_day']],1):
        hh,mm=map(int,h.split(':'));at=now.replace(hour=hh,minute=mm,second=0,microsecond=0)
        if at-datetime.timedelta(minutes=CFG['lead_minutes'])<=now and f'{d}-{i}' not in state['posted']: o.append((d,i))
    return o
def connect():
    """No Page key saved: take the Page's key from the owner's long-lived one, fresh each run."""
    global PAGE,TOK
    if (PAGE and TOK) or not USER: return
    for p in retry(lambda:call('GET',f'{API}/me/accounts?limit=100&fields=id,name,access_token&access_token='+urllib.parse.quote(USER))).get('data',[]):
        if p['name']==CFG['page']: PAGE,TOK=p['id'],p['access_token']
    if not TOK: raise SystemExit(CFG['page']+' is not ticked in the saved key.')
def main():
    if '--dry' in sys.argv:
        idn,s,f,_=make(sys.argv[sys.argv.index('--dry')+1]);c=caption(s);print(c['title'],'\n---\n'+c['text']+'\n\n'+c['tags']);return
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
    if not todo: print('Nothing due.');return
    d,i=todo[0];ig=retry(ig_id);idn,s,mp4,jpg=make();c=caption(s);rec=dict(story=idn,at=now.isoformat(timespec='minutes'));err=[]
    for name,fn in(('facebook',lambda:facebook(mp4,c)),('instagram',lambda:instagram(mp4,c,ig,900) if ig else None)):
        try: rec[name]=fn();print(name,rec[name],flush=True)
        except Exception as e: err.append(f'{name}: {clean(e)}')
    if rec.get('facebook'):
        for k in range(4):
            time.sleep(20*k)
            if cover(rec['facebook'],jpg): rec['cover']=1;break
    if rec.get('facebook') or rec.get('instagram'): state['posted'][f'{d}-{i}']=rec;state['used'].append(idn);k=s['castrec'];state['looks']=(state.get('looks',[])+[{w:{q:k[w][q] for q in('key','h','hc','s','n','v')} for w in'ML'}])[-30:];rec['cast']=k['M']['n']+' + '+k['L']['n']
    if err: state['last_error']=err
    save(f"Day {d} reel {i}: {idn} {s['hook'][:60]}")
    if err: raise SystemExit('\n'.join(err))
if __name__=='__main__': main()
