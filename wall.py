"""Couple wallpapers for the Two Coffees page: one picture post a day, in the morning, hours before the first reel. Pairs are one picture cut into two matching phones.
python3 wall.py          post what is due     --check   is anything due     --dry N   draw the next N without posting     --write   top up the lines"""
import datetime,json,os,random,re,subprocess,sys,time,pathlib,struct
import run as R, cast as CAST
from parse import parse
CFG=R.CFG;TZ=R.TZ;BANK='walls.txt';ST='walls.json';W=json.load(open(ST)) if os.path.exists(ST) else dict(used=[],posted={},looks=[],n=0)
SETS=['rooftop','beach','rain','park','kitchen','station'];ORDER='PSOPSPCSPS'
norm=lambda s:re.sub(r'[^a-z0-9 ]','',s.lower()).strip()
def bank(): return [l.split('|') for l in open(BANK).read().split('\n') if l.count('|')==2]
def save(msg):
    json.dump(W,open(ST,'w'),indent=0,ensure_ascii=False)
    if not os.environ.get('GITHUB_ACTIONS'): return
    for c in(['git','add',ST,BANK],['git','commit','-qm',msg]): subprocess.run(c,check=False)
    for _ in range(5):
        if subprocess.run(['git','push','-q']).returncode==0: return
        subprocess.run(['git','pull','-q','--rebase'])
    raise SystemExit('could not save; stopping so nothing is posted twice')
def due(now):
    """only the newest slot, so a late start never turns into a burst"""
    k=None
    for i,h in enumerate(CFG['walls'],1):
        hh,mm=map(int,h.split(':'));at=now.replace(hour=hh,minute=mm,second=0,microsecond=0)
        if at-datetime.timedelta(minutes=25)<=now<=at+datetime.timedelta(minutes=40): k=f'{now.date()}-{i}'
    if not k or k in W['posted'] or R.last_out()+R.GAP>now+datetime.timedelta(minutes=25): return None
    return None if R.state['start'] and R.missing(now,0) else k   # a reel that is late goes first, a wallpaper never crowds it
def choose():
    """next line of the wanted kind; when a kind runs dry take any other; when all are used, the oldest line comes back with new people in a new place"""
    n=W['n'];want=ORDER[n%len(ORDER)];B=bank();new=[l for l in B if norm(l[1]+' '+l[2]) not in set(W['used'])]
    if new: return next((l for l in new if l[0]==want),None) or max(new,key=lambda l:sum(z[0]==l[0] for z in new))
    old={u:i for i,u in enumerate(W['used'])};return min(B,key=lambda l:old[norm(l[1]+' '+l[2])])
def build(l):
    n=W['n'];r=random.Random(f'wall{n}');kd=l[0];idn=f'w{n+1:04d}';near=[x['set'] for x in W['looks'][-4:]];st=r.choice([s for s in(['rooftop','rain','kitchen','beach','station'] if kd=='C' else SETS) if s not in near] or SETS)
    s=parse(f'#{idn}|{st}|-|TOGETHER|WALL|-|-|A;B|q\nM h70 = a\nL h70 = b')[0];rec=[x['c'] for x in W['looks'] if x.get('c')];k=CAST.cast(s,rec);CAST.apply(s,k);far=kd=='O'
    side='M' if n//len(ORDER)%2 else 'L';e=lambda:'relaxed' if far else r.choice(['happy','relaxed','happy']);s['lines']=[dict(w=w,t='',words=[],env=[0],mouth=[[0,'x',0]],t0=0,t1=.4,e=e(),p='lap' if w=='L' and s['cast'][w]['vrm']!='AvatarSample_C' else r.choice(['table','lap']),s='wide',k=70) for w in 'ML'];s['dur']=10
    cam={'P':dict(px=0),'S':dict(d=r.uniform(5.15,5.4),y=.77,up=r.uniform(.05,.4),px=r.uniform(-.5,.5)),'O':dict(d=2.95,y=1.1,up=.05,x=.62 if side=='M' else -.62,px=r.uniform(-.2,.2)),'C':dict(d=1.95,y=.74,up=r.uniform(.6,.8))}[kd]
    s['wall']=dict(pair=kd=='P',kind='cups' if kd=='C' else 'scene',cam=cam,t=round(r.uniform(1.2,7),2),ty=.86,hand=n%2,say=[[l[1]],[l[2]]] if kd=='P' else [l[1],l[2]])
    pathlib.Path('out').mkdir(exist_ok=True);json.dump(s,open(f'out/{idn}.json','w'),ensure_ascii=False);subprocess.run(['node','render.mjs',idn,'wall'],check=True,timeout=600)
    F=[f'out/{idn}_{i}.jpg' for i in((1,2) if kd=='P' else (1,))]
    for f in F:
        if size(f)!=(1440,2560) or os.path.getsize(f)<90000: raise RuntimeError(f'bad picture {f} {size(f)}')
    W['looks']=(W['looks']+[dict(set=st,c={w:{q:k[w][q] for q in('key','h','hc','s','n','v')} for w in'ML'} if kd!='C' else None)])[-30:];return F
def size(f):
    b=open(f,'rb').read();i=2
    while i<len(b):
        m,L=b[i+1],struct.unpack('>H',b[i+2:i+4])[0]
        if m in(0xC0,0xC1,0xC2): h,w=struct.unpack('>HH',b[i+5:i+9]);return w,h
        i+=2+L
def caption(l):
    r=random.Random(W['n']*7919+3);kd=l[0];a,b=l[1],l[2]
    if kd=='P': return f"{a} {b}\n\n"+r.choice(['Matching wallpapers for two. The first is for your phone, the second is for theirs.','One picture, two phones. Put them side by side and the table meets in the middle.','Yours and theirs. Lay the phones next to each other and it becomes one picture.','A lock screen for each of you. Free to keep.'])+'\n\n'+r.choice(['Which side are you?','Who gets the left one?','Who is on the other side of your table?','Who would you share this with tonight?'])+'\n\n'+' '.join(['#couplewallpaper','#matchingwallpapers',r.choice(['#lockscreen','#couplegoals','#relationships']),'#twocoffees'])
    q={'S':['Who does this remind you of?','What small thing says love to you?','How did the two of you meet?','What is your perfect quiet evening?','Tea or coffee for two?'],'O':['Who would you keep a seat for?','Is there someone you still think about?','What would you say if they sat down now?','Who do you miss tonight?'],'C':['Where was your first date?','Which place still feels like yours?','What do you two always order?','Who takes the other cup?']}[kd]
    return f"{a} {b}\n\n"+r.choice(['Phone wallpaper, free to keep.','A quiet one for your lock screen.','Made for your phone, with room for the clock.','Full size for your lock screen.'])+'\n\n'+r.choice(q)+'\n\n'+' '.join(['#wallpaper',r.choice(['#lovequotes','#relationships','#couplequotes']) if kd!='O' else '#missingyou',r.choice(['#lockscreen','#phonewallpaper']),'#twocoffees'])
def post(F,text):
    def up(f):
        r=subprocess.run(['curl','-sS','-m','180','-X','POST',f'{R.API}/{R.PAGE}/photos','--form-string','published=false','--form-string','access_token='+R.TOK,'-F',f'source=@{f};type=image/jpeg'],capture_output=True,text=True)
        try: return json.loads(r.stdout)['id']
        except Exception: raise RuntimeError(R.clean(f'photo upload {r.returncode} {r.stdout[:300]} {r.stderr[:200]}'))
    d={'message':text,'access_token':R.TOK}
    for i,f in enumerate(F): d[f'attached_media[{i}]']=json.dumps(dict(media_fbid=R.retry(lambda:up(f))))
    for n in range(3):
        try: return R.call('POST',f'{R.API}/{R.PAGE}/feed',d)['id']
        except Exception as e: # a clear refusal is safe to repeat; a lost reply is not, it may have gone out
            print('  publish',R.clean(e),flush=True)
            if 'bad reply' in str(e): return 'reply lost'
            if n==2: raise
            time.sleep(20*(n+1))
def write():
    """ask Gemini for more lines when fewer than 60 are left; each is checked for length, plain words and likeness to every earlier one"""
    import urllib.request
    key=os.environ.get('GEMINI_API_KEY','');B=bank();left=[l for l in B if norm(l[1]+' '+l[2]) not in set(W['used'])];print('lines left',len(left))
    if (len(left)>=60 and '--force' not in sys.argv) or not key: return
    G='https://generativelanguage.googleapis.com/v1beta';h={'x-goog-api-key':key,'Content-Type':'application/json'};ex=random.Random(len(B)).sample(B,24)
    go=lambda u,d=None:json.load(urllib.request.urlopen(urllib.request.Request(G+u,json.dumps(d).encode() if d else None,h),timeout=150))
    M=sorted((-float(z[1]),m['name']) for m in go('/models?pageSize=300')['models'] for z in[re.fullmatch(r'models/gemini-(\d+(?:\.\d+)?)-flash(-lite)?',m['name'])] if z)
    p='Write 60 original two-part lines for couple phone wallpapers. Two adults at a small cafe table. Warm, simple, a little surprising, never cheesy, never a famous quote, song or saying. Very plain English that a twelve-year-old understands. Each part is 2 to 6 words and at most 28 letters. No emojis, no brands, no religion, no sex, no sadness about death, no "soulmate", "forever", "universe", "stars", "destiny".\nKINDS: P = two halves on two phones, the second answers the first. S = one line about the two of them. O = one person alone, missing or waiting for someone. C = only two cups and a table.\nWrite 24 P, 20 S, 8 O, 8 C. One per line, exactly in this form and nothing else:\n'+'\n'.join('|'.join(l) for l in ex)+'\n\nDo not repeat or lightly change any of these:\n'+'\n'.join(l[1]+' '+l[2] for l in B[-260:])
    def say(p,temp):
        for v,m in M:
            if 'lite' in m and len(left)>=20: continue # the small model writes flat lines, so it is only for emergencies
            try: return ''.join(q.get('text','') for q in go(f'/{m}:generateContent',dict(contents=[dict(role='user',parts=[dict(text=p)])],generationConfig=dict(temperature=temp,maxOutputTokens=20000)))['candidates'][0]['content']['parts'] if not q.get('thought'))
            except Exception as e: print(m,repr(e)[:80].replace(key,'***'));time.sleep(5)
        return ''
    t=say(p,1)
    if t.strip(): t=say('You choose lines for couple phone wallpapers. People should smile, or feel caught out, and want it on their phone. These are the standard:\n'+'\n'.join('|'.join(l) for l in ex[:16])+'\n\nFrom the list below return ONLY the lines that are as good as those, 25 at most, copied exactly, one per line, nothing else. Leave out anything flat, vague, generic, odd, creepy, hard to follow, or where the second part does not answer or turn the first.\n\n'+t,.2)
    seen=[set(norm(l[1]+' '+l[2]).split()) for l in B];ok=[];bad=re.compile(r'soulmate|forever|universe|\bstars?\b|destin|\bgod\b|\bdie|dead|kill|\bsex|\bbed\b|naked|pray|bless|suicid|hurt myself',re.I)
    for l in t.split('\n'):
        q=[x.strip() for x in l.strip().split('|')]
        if len(q)!=3 or q[0] not in'PSOC' or not all(6<=len(x)<=30 for x in q[1:]) or bad.search(l) or re.search(r'[^\x20-\x7e]',l.replace('’',"'")): continue
        w=set(norm(q[1]+' '+q[2]).split())
        if any(len(w&s)/max(1,len(w|s))>.55 for s in seen): continue
        seen.append(w);ok.append('|'.join(q).replace('’',"'"))
    if ok: open(BANK,'a').write('\n'.join(ok)+'\n');save(f'{len(ok)} new wallpaper lines')
    print('added',len(ok));print('\n'.join(ok))
def main():
    now=datetime.datetime.now(TZ);k=due(now)
    if '--check' in sys.argv: print('wallpaper due:',k);open(os.environ.get('GITHUB_OUTPUT','/dev/null'),'a').write(f'go={int(bool(k))}\n');return
    if '--write' in sys.argv: write();return
    if '--dry' in sys.argv:
        for _ in range(int(R.arg('--dry') or 1)): l=choose();F=build(l);print(F,'\n'+caption(l)+'\n---',flush=True);W['used'].append(norm(l[1]+' '+l[2]));W['n']+=1
        return
    if '--now' in sys.argv: k=f'{now.date()}-extra{W["n"]}'
    if not k: print('Nothing due.');return
    R.connect()
    if not(R.PAGE and R.TOK): print('no key');return
    l=choose();F=build(l);W['used']=[u for u in W['used'] if u!=norm(l[1]+' '+l[2])]+[norm(l[1]+' '+l[2])];rec=dict(line=l[1]+' '+l[2],kind=l[0],at=now.isoformat(timespec='minutes'));text=caption(l);W['n']+=1
    if '--now' not in sys.argv: R.hold(R.clock(CFG['walls'][int(k.split('-')[-1])-1],now));rec['at']=datetime.datetime.now(TZ).isoformat(timespec='minutes')
    rec['facebook']=post(F,text);W['posted'][k]=rec;save(f'Wallpaper {k}: {rec["line"]}')
    try: print('link',R.call('GET',f"{R.API}/{rec['facebook']}?fields=permalink_url&access_token={R.urllib.parse.quote(R.TOK)}")['permalink_url'],flush=True)
    except Exception: print('posted',rec['facebook'])
if __name__=='__main__': main()
