"""One 3D story a day on the owner's own Instagram profile. Its key is separate from the Two Coffees page and never touches it.
python3 insta.py --check | --prepare [--dry ID | --now ID] | --id ID --finish 8 [--dry]"""
import os,sys,json,re,random,subprocess,datetime,urllib.parse,time
from zoneinfo import ZoneInfo
os.environ['FB_PAGE_ID']=os.environ.get('MY_IG_PAGE_ID','');os.environ['FB_PAGE_TOKEN']=os.environ.get('MY_IG_PAGE_TOKEN','');os.environ.pop('FB_USER_TOKEN',None);os.environ['TOWN_FILES']='usa.txt usa_bank.txt'
import run,tvoice
TOK=os.environ['FB_PAGE_TOKEN'];API=run.API;F='insta_state.json';BANKS=['usa.txt','usa_bank.txt'];TZ=ZoneInfo('America/New_York')
S=dict(posted={},used=[],bad={},per_day=1);S.update(json.load(open(F)) if os.path.exists(F) else {})
SLOTS=[(19,0),(12,0)];LEAD=40   # New York time: the evening first, noon only when per_day is 2
def blocks(): return [b for f in BANKS for b in tvoice.blocks(f)]
def ident(b): return b[1:].split('|')[0]
def used(): return {i.rstrip('ab') if i[-1] in 'ab' else i for i in S['used']}
def queue(): return [ident(b) for b in blocks() if ident(b) not in S['used'] and S['bad'].get(ident(b),0)<3]
def due():
    n=datetime.datetime.now(TZ)
    for i,(h,m) in sorted(enumerate(SLOTS[:S['per_day']]),key=lambda q:q[1]):
        t=n.replace(hour=h,minute=m,second=0,microsecond=0);k=f'{n.date()}-{i+1}'
        if t-datetime.timedelta(minutes=LEAD)<=n<=t+datetime.timedelta(hours=4) and k not in S['posted']: return k
def ready(): return bool(TOK and os.environ.get('MY_IG_ID') and not S.get('paused'))
def store(msg):
    json.dump(S,open(F,'w'),ensure_ascii=False,indent=1)
    if not os.environ.get('GITHUB_ACTIONS'): return
    for c in(['git','add',F],['git','commit','-qm',msg]): subprocess.run(c)
    for _ in range(5):
        if subprocess.run(['git','push','-q']).returncode==0: return
        subprocess.run(['git','pull','-q','--rebase'])
    raise SystemExit('could not save; stopping so nothing is posted twice')
def caption(J):
    r=random.Random(J['id']);t=' '.join(' '.join(q['parts']) for q in J['beats']).lower()
    tag=['#animatedstory','#storytime']+r.sample(['#shortstory','#plottwist','#3danimation'],1)+(['#family'] if re.search(r'mom|dad|grand',t) else ['#mystery'] if re.search(r'who|locker|secret',t) else ['#shortfilm'])+(['#highschool'] if 'school' in t else ['#emotionalstory'])
    return '\n\n'.join([J['say'],J['ask'],'An original animated story.',' '.join(tag)])
def make(i):
    J=tvoice.load(i);subprocess.run([sys.executable,'tvoice.py',i],check=True,timeout=1500);d=json.load(open(f'out/{i}.json'))['dur']
    if not 38<=d<=68: raise RuntimeError(f'{d}s long')
    subprocess.run([sys.executable,'tscore.py',f'out/{i}.json'],check=True,timeout=600);json.dump(dict(id=i,title=J['title']),open(f'out/{i}.meta.json','w'))
def post(i,mp4,jpg):
    """the upload is made once and only its publishing is retried, so a hiccup cannot post twice"""
    ig=os.environ['MY_IG_ID'];J=tvoice.load(i);size=os.path.getsize(mp4);link=None
    try: # the drawn cover has to stand at a public address for a moment
        os.makedirs('covers',exist_ok=True);subprocess.run(['cp',jpg,f'covers/{i}.jpg'],check=True)
        for c in(['git','add','covers'],['git','commit','-qm',f'cover {i}'],['git','pull','-q','--rebase'],['git','push','-q']): subprocess.run(c,check=c[1]!='commit')
        link=f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True).stdout.strip()}/covers/{i}.jpg"
    except Exception as e: print('no cover link:',run.clean(repr(e))[:120])
    def up(extra):
        m=run.call('POST',f'{API}/{ig}/media',dict(media_type='REELS',upload_type='resumable',caption=caption(J)[:2150],share_to_feed='true',access_token=TOK,**extra))
        run.call('POST',m.get('uri') or f"https://rupload.facebook.com/ig-api-upload/{run.CFG['graph_version']}/{m['id']}",headers=[f'Authorization: OAuth {TOK}','offset: 0',f'file_size: {size}','Content-Type: application/octet-stream'],file=mp4)
        for _ in range(75):
            s=run.call('GET',f"{API}/{m['id']}?fields=status_code,status&access_token={urllib.parse.quote(TOK)}")
            if s.get('status_code')=='FINISHED': return m['id']
            if s.get('status_code') in('ERROR','EXPIRED'): raise RuntimeError(run.clean(s))
            time.sleep(8)
        raise RuntimeError('Instagram is still processing')
    ways=[dict(is_ai_generated='true',cover_url=link)] if link else [];ways+=[dict(is_ai_generated='true',thumb_offset=900),dict(thumb_offset=900)];m=None
    for k,w in enumerate(ways):
        try: m=up(w);break
        except Exception as e:
            print('  way',k+1,'did not work:',run.clean(e)[:300],flush=True)
            if k==len(ways)-1 or '"code": 190' in str(e): raise
    v=run.retry(lambda:run.call('POST',f'{API}/{ig}/media_publish',dict(creation_id=m,access_token=TOK))['id'])
    try: u=run.call('GET',f'{API}/{v}?fields=permalink&access_token={urllib.parse.quote(TOK)}').get('permalink')
    except Exception: u=None
    return v,u
def results():
    """numbers of every Reel about two days after it was posted"""
    P='insta_learn.json';d=json.load(open(P)) if os.path.exists(P) else dict(reels={},lessons='',learned=0);now=datetime.datetime.now(TZ)
    for q in S['posted'].values():
        i=q['story']
        if i in d['reels'] or (now-datetime.datetime.fromisoformat(q['at'])).total_seconds()<44*3600: continue
        o={}
        for m in('views','reach','saved','shares','likes','comments','ig_reels_avg_watch_time'):
            try: o[m]=run.call('GET',f"{API}/{q['id']}/insights?metric={m}&access_token={urllib.parse.quote(TOK)}")['data'][0]['values'][0]['value']
            except Exception as e: print('  not given:',m,run.clean(e)[:100])
        if o: d['reels'][i]=o
    json.dump(d,open(P,'w'),ensure_ascii=False,indent=1);print(len(d['reels']),'results')
def main():
    A=sys.argv;arg=run.arg
    if '--results' in A: return results() if ready() else print('Not connected yet.')
    if '--check' in A: k=due();print('connected',ready(),'| due',k,'| waiting',len(queue()));run.out(go=int(bool(k and ready() and queue())));return
    os.makedirs('out',exist_ok=True);want=arg('--dry') or arg('--now')
    if '--prepare' in A:
        for i in [want] if want else queue():
            try: make(i);json.dump(want and f"{datetime.date.today()}-x-{i}" or due(),open(f'out/{i}.slot.json','w'));run.out(id=i);return
            except Exception as e:
                print('skipped',i,run.clean(repr(e))[:300],flush=True)
                if want: raise
                S['bad'][i]=S['bad'].get(i,0)+1;store(f'{i} could not be made')
        raise SystemExit('No story could be made.')
    i=arg('--id');_,mp4,jpg=run.film(i,int(arg('--finish') or 0))
    if '--test' in A: print('Test only, nothing was posted.');return
    k=json.load(open(f'out/{i}.slot.json'))
    if i in S['used'] or k in S['posted']: print('Already posted.');return
    v,u=post(i,mp4,jpg);S['posted'][k]=dict(story=i,id=v,link=u,at=datetime.datetime.now(TZ).isoformat(timespec='minutes'));S['used'].append(i);print('posted',u or v);store(f'Instagram: {i} {tvoice.load(i)["title"]}')
if __name__=='__main__': main()
