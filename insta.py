"""Several 3D stories a day on the owner's own Instagram profile. Its key is separate from the Two Coffees page and never touches it.
python3 insta.py --check | --prepare [--dry ID | --now ID] | --id ID --finish 8 [--dry]"""
import os,sys,json,re,random,subprocess,datetime,urllib.parse,time,hashlib
import jury,sendback
from zoneinfo import ZoneInfo
for k in('FB_PAGE_ID','FB_PAGE_TOKEN','FB_USER_TOKEN'): os.environ.pop(k,None);os.environ['TOWN_FILES']='ads.txt night.txt night_bank.txt usa.txt usa_bank.txt'
import run,tvoice,viral
BOX='insta_key.enc';F='insta_state.json';NEW=['night.txt','night_bank.txt'];BANKS=[*NEW,'usa.txt','usa_bank.txt'];grown=lambda i:int(i[1:4])>=600;MOODS=('love','revenge','mystery','sad','funny','drama');TZ=ZoneInfo('America/New_York')
S=dict(posted={},used=[],bad={},per_day=1,trial=False,key='');S.update(json.load(open(F)) if os.path.exists(F) else {})
def box(d,x): # the renewed key is kept locked; only GitHub's secret MY_IG_BOX opens it
    return subprocess.run(['openssl','enc','-aes-256-cbc','-pbkdf2','-iter','200000','-a','-A',*(['-d'] if d else []),'-pass','env:MY_IG_BOX'],input=x,capture_output=True,text=True,check=True).stdout.strip()
def key():
    k=os.environ.get('MY_IG_TOKEN','').strip()
    if k and os.path.exists(BOX) and S.get('key')==mark(k):
        try: k=box(1,open(BOX).read()) or k
        except subprocess.CalledProcessError: pass
    if k and os.environ.get('GITHUB_ACTIONS'): print('::add-mask::'+k,flush=True)
    return k
mark=lambda k:hashlib.sha256(k.encode()).hexdigest()[:12]
SLOTS=[(10,0),(13,0),(16,0),(19,0),(22,0)];LEAD=170;GAP=run.GAP   # New York time, best hours first; per_day says how many are used
TOK=run.TOK=key();API='https://graph.'+('facebook' if TOK.startswith('EA') else 'instagram')+'.com/v25.0'   # two kinds of key, two addresses
def blocks(): return [b for f in BANKS if os.path.exists(f) for b in tvoice.blocks(f)]
def moods(): return {ident(b):m[1] for b in blocks() for m in [re.search(r'(?m)^mood:\s*(\w+)',b)] if m}
def ident(b): return b[1:].split('|')[0]
def used(): return {i.rstrip('ab') if i[-1] in 'ab' else i for i in S['used']}
sha=lambda b:hashlib.sha256(b.encode()).hexdigest()[:12]
def points(r): return (r.get('views') or r.get('reach') or 25*(r.get('likes') or 0))+60*(r.get('comments') or 0)+40*(r.get('shares') or 0)+20*(r.get('saved') or 0)
def power():
    """what every mood has earned so far: 1 is average, more than 1 gets more turns. Few reels move it only a little"""
    P={m:1. for m in MOODS}
    try: R=json.load(open('insta_learn.json'))['reels']
    except (OSError,KeyError,ValueError): return P
    M=moods();X={i:points(r) for i,r in R.items() if i in M}
    if len(X)<4: return P
    avg=sum(X.values())/len(X) or 1
    for m in MOODS:
        q=[X[i]/avg for i in X if M[i]==m];P[m]=max(.6,min(1.6,(sum(min(v,3) for v in q)+3)/(len(q)+3)))
    return P
def best():
    """the moods take turns: never one of the last two, rarely one of the last four; inside that the viral score times what the mood has earned decides"""
    B={ident(b):b for b in blocks()};Q=queue()
    try:
        if viral.rate([(i,run.pitch(B[i])) for i in Q],S.setdefault('viral',{}),'an Instagram profile with 3D animated short dramas for grown-ups of 18 to 35: temptation, jealousy, betrayal, secrets, mystery, sad endings and nights that went too far'): store('Viral scores')
    except Exception as e: print('no viral scores:',run.clean(repr(e))[:100])
    M=moods();P=power();last=[M[i] for i in S['used'] if i in M][::-1];far=lambda m:last.index(m) if m in last else 9;turn=lambda i:{0:.35,1:.5,2:.8,3:.9}.get(far(M.get(i)),1.1);print('moods so far:',last[:6],{m:round(v,2) for m,v in P.items()})
    return sorted(Q,key=lambda i:(S['bad'].get(i,0),-viral.score(S.get('viral',{}),i)*P.get(M.get(i),1)*turn(i)))   # one that failed before waits behind all others
def queue(): # a story whose pictures did not fit its words waits until its text has been repaired
    return [ident(b) for b in blocks() if grown(ident(b)) and ident(b) not in S['used'] and ident(b) not in {p['story'] for p in S.get('pending',[])} and S['bad'].get(ident(b),0)<3 and S.get('wrong',{}).get(ident(b),{}).get('text')!=sha(b) and not sendback.waits(S.get('judge',{}),ident(b),b)]
def look(i,mp4):
    """somebody watches the finished film with the script in hand: do the pictures contradict the words? Two looks must agree"""
    import base64,pathlib,town_write as W
    if not W.KEY: print('no picture check: no key');return
    J=json.load(open(f'out/{i}.json'));H=J['shots'];im=[];W.END[0]=time.time()+420;box=[]
    for k in range(0,len(H),12):
        q=H[k:k+12];f=f'out/_look{k}.jpg'
        for n,z in enumerate(q): subprocess.run(['ffmpeg','-y','-v','error','-ss',f"{(z['t0']+z['t1'])/2:.2f}",'-i',mp4,'-frames:v','1','-vf','scale=270:480',f'out/_l{n:02d}.png'],check=True)
        subprocess.run(['ffmpeg','-y','-v','error','-framerate','1','-start_number','0','-i','out/_l%02d.png','-frames:v','1','-vf',f'trim=end_frame={len(q)},tile=6x2','-q:v','3',f],check=True);im.append(dict(inlineData=dict(mimeType='image/jpeg',data=base64.b64encode(open(f,'rb').read()).decode())))
        for n in range(len(q)): pathlib.Path(f'out/_l{n:02d}.png').unlink(missing_ok=True)
    say='\n'.join(f"{n+1}: {z['say']}" for n,z in enumerate(H))
    ask='These sheets show a toy-like animated film, one small picture for each numbered piece of narration, 12 to a sheet, left to right, top row first. The numbers run on from sheet to sheet.\n\nNARRATION\n'+say+'\n\nFind only places where a viewer would say "that is wrong": the words name a colour, a piece of clothing, a number or a person, and the picture of that piece plainly shows a different one. Something that is only talked about, remembered, joked or simply not visible is NOT an error. Labels over heads are part of the story. Most films have none. For each error: piece (number), said, shown, sure (1 to 10).'
    F=W.OBJ(errors=W.ARR(W.OBJ(piece=dict(type='integer'),said=W.STR,shown=W.STR,sure=dict(type='integer'))));find=lambda:{e['piece']:e for e in W.js(W.ask(ask,.1,F,im)).get('errors') or [] if e.get('sure',0)>=9 and 1<=e.get('piece',0)<=len(H)}
    try:
        a=find();b=find() if a else {}
    except (W.Bad,W.Quota,Exception) as e: print('no picture check this time:',run.clean(repr(e))[:160]);return
    bad=[f"shot {k-1} \"{H[k-1]['say']}\": says {a[k]['said']}, shows {a[k]['shown']}" for k in a if k in b];print('picture check:',bad or 'words and pictures fit',flush=True);return bad
def last_out(): return max((datetime.datetime.fromisoformat(v['at']) for v in S['posted'].values() if v.get('at')),default=datetime.datetime(2020,1,1,tzinfo=TZ))
def due():
    n=datetime.datetime.now(TZ)
    if last_out()+GAP>n+datetime.timedelta(minutes=LEAD): return   # the last Reel gets its two hours first
    for i,(h,m) in sorted(enumerate(SLOTS),key=lambda q:q[1]):
        t=n.replace(hour=h,minute=m,second=0,microsecond=0);k=f'{n.date()}-{i+1}'
        if t-datetime.timedelta(minutes=LEAD)<=n<=t+datetime.timedelta(hours=7) and k not in S['posted'] and k not in {p['slot'] for p in S.get('pending',[])}: return k
def ready(): return bool(TOK and os.environ.get('MY_IG_ID') and not S.get('paused'))
def store(msg):
    json.dump(S,open(F,'w'),ensure_ascii=False,indent=1)
    if not os.environ.get('GITHUB_ACTIONS'): return
    for c in(['git','add',F],['git','commit','-qm',msg]): subprocess.run(c)
    for _ in range(5):
        if subprocess.run(['git','push','-q']).returncode==0: return
        subprocess.run(['git','pull','-q','--rebase'])
    raise SystemExit('could not save; stopping so nothing is posted twice')
TOPIC=[('husband|wife|married|marriage','#marriage','marriage'),('texts?|texted|date|dating|match','#datingstories','dating'),('bar|barman|drunk|margaritas|high|hangover','#nightout','a wild night'),('lied|lying|cheated|cheating|affair|secret','#plottwist','secrets'),('dad|father','#dad','a dad'),('grandpa|grandma|grandfather|grandmother','#grandparents','grandparents'),('sister|brother|twins','#siblings','siblings'),('mom|mother','#mom','a mom'),('girlfriend|boyfriend|kissed|married|wedding|prom','#lovestory','love'),('best friend|friends','#bestfriends','best friends'),('school|locker|teacher|homework','#highschool','school'),('arcade|game','#gaming','gaming'),('secret|stranger|locked|who ','#mystery','a mystery'),('island|storm|lost','#survival','survival')]
def caption(J):
    """hook, question, what it is about in plain search words, and five exact hashtags (Instagram allows five)"""
    t=(' '.join(' '.join(q['parts']) for q in J['beats'])+' '+J['title']+' '+J.get('about','')).lower();hit=sorted(((len(re.findall(r'\b(?:'+k+')',t)),g,w) for k,g,w in TOPIC),reverse=True);hit=[(g,w) for n,g,w in hit if n]
    about=J.get('about') or ' and '.join([w for _,w in hit[:2]] or ['a small town']);tag=[g for g,_ in hit[:2]]+['#animatedstory','#shortstory','#3danimation','#storytime']
    k=S.get('search',{}).get(J['id'])   # the words people search for, chosen with the judge
    if k: return jury.dress(J['say']+'\n\n'+J['ask'],k)+'\n\n'+' '.join(k['tags'])
    return '\n\n'.join([J['say'],J['ask'],f'A 3D short drama with a twist, about {about}.',' '.join(tag[:5])])
def make(i):
    J=tvoice.load(i);subprocess.run([sys.executable,'tvoice.py',i],check=True,timeout=1500);d=json.load(open(f'out/{i}.json'))['dur']
    if not (9 if i>='u900' else 32)<=d<=(76 if grown(i) else 68): raise RuntimeError(f'{d}s long')
    subprocess.run([sys.executable,'tscore.py',f'out/{i}.json'],check=True,timeout=600);json.dump(dict(id=i,title=J['title']),open(f'out/{i}.meta.json','w'))
class Later(Exception):
    """Instagram has the film but is not done with it: a later check publishes it"""
def go_live(i,m):
    ig=os.environ['MY_IG_ID'];S['sending']=i;store(f'{i} is going out')   # written down first: a crash can lose a Reel, never repeat one
    v=run.retry(lambda:run.call('POST',f'{API}/{ig}/media_publish',dict(creation_id=m,access_token=TOK))['id'])
    try: u=run.call('GET',f'{API}/{v}?fields=permalink&access_token={urllib.parse.quote(TOK)}').get('permalink')
    except Exception: u=None
    return v,u
def status(c): return run.call('GET',f"{API}/{c}?fields=status_code,status&access_token={urllib.parse.quote(TOK)}")
def settle():
    """films that Instagram was still preparing: the first copy that is ready is published. True: something changed"""
    now=datetime.datetime.now(TZ)
    for p in list(S.get('pending',[])):
        i,k=p['story'],p['slot'];age=now-datetime.datetime.fromisoformat(p['at'])
        def drop(msg): S['pending'].remove(p);store(msg)
        if i in S['used'] or k in S['posted']: drop(f'{i}: already out');continue
        if S.get('sending')==i: S['used'].append(i);S.pop('sending');drop(f'{i} was sent before a crash');continue
        left=[];done=None
        for c in p['ids']:
            try: t=status(c)
            except Exception as e: print('  no answer:',run.clean(e)[:160]);left.append(c);continue
            print('  copy',p['ids'].index(c)+1,t.get('status_code'),str(t.get('status'))[:160],flush=True)
            if t.get('status_code')=='FINISHED': done=done or c
            if t.get('status_code') not in('ERROR','EXPIRED'): left.append(c)
        if done:
            if now-last_out()<datetime.timedelta(minutes=60): print('ready, but the last Reel is younger than an hour');continue
            v,u=go_live(i,done);S['posted'][k]=dict(story=i,id=v,link=u,at=now.isoformat(timespec='minutes'));S['used'].append(i);S.pop('sending',None);print('posted',u or v);drop(f'Instagram: {i} (was waiting)');return True
        if not left or age>datetime.timedelta(hours=20): drop(f'{i}: Instagram never finished it')
def post(i,mp4,jpg):
    """the upload is made once and only its publishing is retried, so a hiccup cannot post twice"""
    ig=os.environ['MY_IG_ID'];J=tvoice.load(i);link=None
    try: # the drawn cover has to stand at a public address for a moment
        os.makedirs('covers',exist_ok=True);subprocess.run(['cp',jpg,f'covers/{i}.jpg'],check=True)
        for c in(['git','add','covers'],['git','commit','-qm',f'cover {i}']): subprocess.run(c)
        for n in range(6): # another job may save in the same second
            subprocess.run(['git','pull','-q','--rebase'])
            if subprocess.run(['git','push','-q']).returncode==0: break
            time.sleep(2+n)
        else: raise RuntimeError('cover could not be saved')
        link=f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True).stdout.strip()}/covers/{i}.jpg"
    except Exception as e: print('no cover link:',run.clean(repr(e))[:120])
    # Instagram sometimes hangs on a heavy file. So a light copy (still 1080 x 1920, 60 frames a second) goes first; when it is not
    # ready after some minutes another copy follows. The first one that is ready is published, the others are left to expire.
    end=['-c:a','aac','-b:a','128k','-ar','48000','-use_editlist','0','-movflags','+faststart'];made=[]
    def copy(light):
        f=f'out/{i}.ig{int(light)}.mp4'
        try:
            if not os.path.exists(f): subprocess.run(['ffmpeg','-y','-v','error','-i',mp4]+(['-c:v','libx264','-preset','medium','-crf','20','-maxrate','8M','-bufsize','16M','-profile:v','high','-level','4.2','-pix_fmt','yuv420p','-bf','2','-g','120','-flags','+cgop'] if light else ['-c:v','copy'])+end+[f],check=True,timeout=1500)
            return run.bare.bare(f)
        except Exception as e: print('  copy as it is:',run.clean(repr(e))[:120],flush=True);return run.bare.bare(mp4)
    def up(f,extra):
        p=dict(media_type='REELS',is_ai_generated='true',upload_type='resumable',caption=caption(J)[:2150],share_to_feed='false',access_token=TOK,**extra)
        if S.get('trial'): p['trial_params']=json.dumps(dict(graduation_strategy='SS_PERFORMANCE')) # only people who do not follow the profile see it first
        m=run.call('POST',f'{API}/{ig}/media',p)
        run.call('POST',m.get('uri') or f"https://rupload.facebook.com/ig-api-upload/{run.CFG['graph_version']}/{m['id']}",headers=[f'Authorization: OAuth {TOK}','offset: 0',f'file_size: {os.path.getsize(f)}','Content-Type: application/octet-stream'],file=f);return m['id']
    def wait(rounds): # few questions, because Instagram counts them
        for n in range(rounds):
            time.sleep(15)
            for c in list(made) if n%4==3 else made[-1:]:
                try: t=status(c)
                except Exception as e:
                    print('  no answer:',run.clean(e)[:120],flush=True);time.sleep(90 if 'request limit' in str(e) else 5);continue
                if n%8==0: print('  ',t.get('status_code'),str(t.get('status'))[:120],flush=True)
                if t.get('status_code')=='FINISHED': return c
                if t.get('status_code') in('ERROR','EXPIRED'): print('  refused:',run.clean(t)[:200],flush=True);made.remove(c)
            if not made: return
    m=None;pic=dict(cover_url=link) if link else dict(thumb_offset=900)
    for k,(light,extra) in enumerate([(True,pic),(False,pic),(True,dict(thumb_offset=900))]):
        f=copy(light)
        try: made.append(up(f,extra));print('  copy',k+1,'sent',round(os.path.getsize(f)/1e6),'MB',flush=True)
        except Exception as e:
            print('  copy',k+1,'not taken:',run.clean(e)[:300],flush=True)
            if '"code": 190' in str(e): raise
            if 'request limit' in str(e): time.sleep(240)
        m=wait(20 if k<2 else 28) if made else None
        if m: break
    if not m and made: raise Later(list(made))
    if not m: raise RuntimeError('Instagram took no copy')
    if os.environ.get('PROBE'): print('TEST OK: Instagram took copy',k+1,'cover',bool(link),'- nothing published');return m,None
    return go_live(i,m)
def renew():
    """a key lives 60 days; it is renewed every week, so it never runs out"""
    j=run.call('GET','https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token='+urllib.parse.quote(TOK));k=j['access_token'];print('::add-mask::'+k) if os.environ.get('GITHUB_ACTIONS') else None
    open(BOX,'w').write(box(0,k)+'\n');S['key']=mark(os.environ['MY_IG_TOKEN'].strip());S['renewed']=str(datetime.date.today());subprocess.run(['git','add',BOX]);store('Instagram key renewed');print('renewed for',round(j.get('expires_in',0)/86400),'days')
def health():
    """every day: does the key still open the profile and may it post? A failure makes GitHub send an e-mail"""
    q=lambda p:run.call('GET',f'{API}/{p}'+('&' if '?' in p else '?')+'access_token='+urllib.parse.quote(TOK));g=os.environ['MY_IG_ID']
    print('profile @'+q(f'{g}?fields=username')['username'],'| posting limit',json.dumps(q(f'{g}/content_publishing_limit?fields=config,quota_usage').get('data')))
    old=[datetime.datetime.fromisoformat(p['at']) for p in S['posted'].values()];print('waiting stories',len(queue()),'| posted',len(old),'| last',max(old) if old else None)
    if old and datetime.datetime.now(TZ)-max(old)>datetime.timedelta(hours=18): raise SystemExit('No Reel for more than 18 hours.')
def stats():
    """what every Reel did so far, and who the followers are: printed only"""
    g=os.environ['MY_IG_ID'];q=lambda p:run.call('GET',f'{API}/{p}'+('&' if '?' in p else '?')+'access_token='+urllib.parse.quote(TOK))
    ids={v['id']:v for v in S['posted'].values()};L=q(f'{g}/media?fields=id,caption,media_type,media_product_type,timestamp,like_count,comments_count&limit=30').get('data',[])
    for i,v in ids.items():
        if i not in {m['id'] for m in L}: L.append(dict(id=i,caption='[not in list] '+v['story'],timestamp=v['at']))
    for m in L:
        o={}
        for k in('views','reach','likes','comments','shares','saved','ig_reels_avg_watch_time','reels_skip_rate','total_interactions'):
            try: d=q(f"{m['id']}/insights?metric={k}")['data'][0];o[k]=d['values'][0]['value'] if 'values' in d else d.get('total_value')
            except Exception as e: o[k]='-'
            if k=='views' and o[k]=='-' : break
        print('STAT',ids.get(m['id'],{}).get('story','own '),m['timestamp'][:16],m.get('media_product_type'),repr((m.get('caption') or '')[:34]),json.dumps(o),flush=True)
    for p in('reach&period=day&metric_type=total_value&breakdown=follow_type,media_product_type','views&period=day&metric_type=total_value&breakdown=follow_type,media_product_type','follower_demographics&period=lifetime&metric_type=total_value&breakdown=country','follower_demographics&period=lifetime&metric_type=total_value&breakdown=age'):
        try: b=q(f'{g}/insights?metric={p}')['data'][0]['total_value']['breakdowns'][0].get('results',[]);print('WHO',p.split('&')[0],p.split('=')[-1],sorted([(r['value'],*r['dimension_values']) for r in b],reverse=True)[:9])
        except Exception as e: print('WHO not given',p[:30],run.clean(e)[:160])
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
        if 'likes' not in o:
            try: j=run.call('GET',f"{API}/{q['id']}?fields=like_count,comments_count&access_token={urllib.parse.quote(TOK)}");o.update(likes=j.get('like_count',0),comments=j.get('comments_count',0))
            except Exception as e: print('  gone:',i,run.clean(e)[:100])
        if o: d['reels'][i]=o
    json.dump(d,open(P,'w'),ensure_ascii=False,indent=1);print(len(d['reels']),'results')
def main():
    A=sys.argv;arg=run.arg
    if '--renew' in A:
        if TOK.startswith('EA'): run.call('GET',f"{API}/{os.environ['MY_IG_ID']}?fields=username&access_token="+urllib.parse.quote(TOK));print('key works');return
        if ready() and (datetime.date.today()-datetime.date.fromisoformat(S.get('renewed','2026-01-01'))).days>=6: renew()
        return
    if '--stats' in A: return stats() if ready() else print('Not connected yet.')
    if '--health' in A: return health() if ready() else print('Not connected yet.')
    if '--probe' in A: post(arg('--probe'),f"out/{arg('--probe')}.mp4",f"out/{arg('--probe')}.jpg");return
    if '--publish' in A: # a film that is already made, outside the normal times
        i=arg('--publish');k=f"{datetime.datetime.now(TZ).date()}-x-{i}"
        if i in S['used'] or not ready(): print('Already posted, or not connected.');return
        v,u=post(i,f'out/{i}.mp4',f'out/{i}.jpg');S['posted'][k]=dict(story=i,id=v,link=u,at=datetime.datetime.now(TZ).isoformat(timespec='minutes'));S['used'].append(i);S.pop('sending',None);print('posted',u or v);store(f'Instagram: {i}');return
    if '--results' in A: return results() if ready() else print('Not connected yet.')
    if '--score' in A: return print('best first:',best()[:6]) # before the writer, which may use up the free questions of the day
    if '--check' in A:
        try: ready() and settle()
        except SystemExit: raise
        except Exception as e: print('waiting film:',run.clean(repr(e))[:300],flush=True)
        k=due();print('connected',ready(),'| due',k,'| waiting',len(queue()));run.out(go=int(bool(k and ready() and queue())));return
    os.makedirs('out',exist_ok=True);want=arg('--dry') or arg('--now')
    if '--prepare' in A:
        if not want:   # first what the judge sent back: it is written again by his commands
            B={ident(b):b for b in blocks()};q=sendback.again(S.get('judge',{}),lambda i:B.get(i) if i not in S['used'] and i not in {p['story'] for p in S.get('pending',[])} else None)
            if q:
                print('written again after the judge:',q,S['judge'][q]['score'])
                try:
                    if sendback.remake(q,S['judge'][q]): subprocess.run(['git','add',*NEW]);store(f'{q}: written again after the judge');S.setdefault('viral',{})[q]=[97,0]
                except Exception as e: print('not written again:',run.clean(repr(e))[:200])
        for i in [want] if want else best():
            try: make(i);json.dump(want and f"{datetime.date.today()}-x-{i}" or due(),open(f'out/{i}.slot.json','w'));run.out(id=i);return
            except Exception as e:
                print('skipped',i,run.clean(repr(e))[:300],flush=True)
                if want: raise
                S['bad'][i]=S['bad'].get(i,0)+1;store(f'{i} could not be made')
        raise SystemExit('No story could be made.')
    i=arg('--id')
    try: _,mp4,jpg=run.film(i,int(arg('--finish') or 0))
    except Exception:   # a film that cannot be drawn must never block the line
        if '--test' not in A: S['bad'][i]=S['bad'].get(i,0)+1;store(f'{i} could not be drawn, the next story takes its place')
        raise
    try: wrong=look(i,mp4) if os.environ.get('GEMINI_API_KEY') else None
    except Exception as e: wrong=None;print('picture check skipped:',run.clean(repr(e))[:160])
    J=tvoice.load(i);b0=next(b for b in blocks() if ident(b)==i);m=dict(page='@shankarxd__',niche='short 3D dramas with a twist for grown-ups of 18 to 35',title=J['title'],caption=J['say']+'\n\n'+J['ask'],tags=[],script=' '.join(' '.join(q['parts']) for q in J['beats']),min=30,max=75,proof=(json.load(open('insta_learn.json')).get('lessons') or '') if os.path.exists('insta_learn.json') else '')
    at=json.load(open(f'out/{i}.slot.json')) if os.path.exists(f'out/{i}.slot.json') else '';at=re.fullmatch(r'(\d{4}-\d\d-\d\d)-(\d)',at if isinstance(at,str) else '');at=at and datetime.datetime.combine(datetime.date.fromisoformat(at[1]),datetime.time(*SLOTS[int(at[2])-1]),TZ)
    good=sendback.gate(S.setdefault('judge',{}),S.setdefault('search',{}),i,mp4,jpg,b0,m,at) if os.environ.get('GEMINI_API_KEY') else None
    if '--test' in A: print('Test only, nothing was posted.');return
    if not good: store(f"{i}: "+('the judge had no time' if good is None else f"judge {S['judge'][i]['score']}, sent back"));return
    k=json.load(open(f'out/{i}.slot.json'))
    if i in S['used'] or k in S['posted']: print('Already posted.');return
    if S.get('sending')==i: S['used'].append(i);S.pop('sending');store(f'{i} was sent before a crash');return
    day=str(datetime.datetime.now(TZ).date())
    if wrong and S.get('stopped',{}).get(day,0)<2: # not shown to anybody; the writer repairs it and the next story takes this place
        S.setdefault('wrong',{})[i]=dict(text=sha(next(b for b in blocks() if ident(b)==i)),note=wrong);S['stopped']={day:S.get('stopped',{}).get(day,0)+1};store(f'{i} held back: words and pictures differ');return
    q=re.fullmatch(r'(\d+-\d+-\d+)-(\d)',k or '')
    if q: h,m=SLOTS[int(q[2])-1];run.hold(datetime.datetime.combine(datetime.date.fromisoformat(q[1]),datetime.time(h,m),TZ),last_out)
    try: v,u=post(i,mp4,jpg)
    except Later as e:
        S.setdefault('pending',[]).append(dict(story=i,slot=k,ids=e.args[0],at=datetime.datetime.now(TZ).isoformat(timespec='minutes')));store(f'{i}: Instagram is still preparing it');print('Instagram is still preparing it; the next checks publish it');return
    S['posted'][k]=dict(story=i,id=v,link=u,at=datetime.datetime.now(TZ).isoformat(timespec='minutes'));S['used'].append(i);S.pop('sending',None);print('posted',u or v);store(f'Instagram: {i} {tvoice.load(i)["title"]}')
    # Reels tab only: the main grid is for the owner's own photos. What Instagram made of it is written down
    try: S['posted'][k]['grid']=run.call('GET',f"{API}/{v}?fields=is_shared_to_feed&access_token={urllib.parse.quote(TOK)}").get('is_shared_to_feed');store(f'{i}: on the photo grid: '+str(S['posted'][k]['grid']))
    except Exception as e: print('grid not known:',run.clean(repr(e))[:120])
if __name__=='__main__': main()
