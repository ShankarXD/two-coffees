"""Keeps a stock of finished Block Town films for the page @paysoff1. Its own robot (repo rivaltoons-engine) reads films.json and posts them.
--next : is another film needed, and which story   --prepare ID : voice, sounds, shots   --finish ID N [--test] : join N stretches, put the film on the release "blox", note it in films.json"""
import sys,os,json,re,subprocess,time,urllib.request,datetime
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);sys.path[:0]=[HERE,os.path.dirname(HERE)]
import tell,jury
STOCK=7;ROUND=['comedy','motivation','serious'];REPO=os.environ.get('GITHUB_REPOSITORY','ShankarXD/two-coffees');RAW='https://raw.githubusercontent.com/ShankarXD/rivaltoons-engine/main/data/'
films=lambda:json.load(open('films.json')) if os.path.exists('films.json') else []
def out(**k):
    for a,b in k.items():
        print(a,'=',b)
        if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'],'a').write(f'{a}={b}\n')
def posted():
    """stories the page has shown (or is showing right now)"""
    S=set()
    for f in('history','queue'):
        with urllib.request.urlopen(RAW+f'{f}.json?{int(time.time())}',timeout=40) as r: d=json.load(r)
        S|={i['storyId'] for i in d if i.get('film') and i.get('status') in('published','rendering')}
    return S
NICHE='3D animated stories from one strange block town where everybody obeys one impossible rule; comedy, motivation and serious'
def proof():
    """what the page's own viewers did with earlier films"""
    try:
        with urllib.request.urlopen(RAW+'history.json',timeout=40) as r: H=[h for h in json.load(r) if h.get('film') and (h.get('metrics') or {}).get('views')]
        H.sort(key=lambda h:-(h['metrics'].get('avgWatch') or 0));return '' if len(H)<4 else 'watched longest: '+'; '.join(h['title'] for h in H[:4])+' | left soonest: '+'; '.join(h['title'] for h in H[-3:])
    except Exception: return ''
def verdict(e,mp4,jpg,J):
    """search words, then the judge. Fills the entry; True: it may go out"""
    said=' '.join(' '.join(q['parts']) for q in J['beats']) if 'beats' in J else ' '.join(w[0] for w in J['words']);m=dict(page='@paysoff1',niche=NICHE,title=e['title'],caption=e['caption'],tags=e.get('tags',[]),script=said,min=15,max=40,proof=proof())
    k=e.get('search') or jury.keywords(m)
    if k: e.update(caption=jury.dress(e['caption'],k),tags=k['tags'],search=k)
    m.update(caption=e['caption'],tags=e.get('tags') or ['#animation','#3danimation','#animatedstory','#storytime'],main=(k or {}).get('main',''),more=(k or {}).get('more',[]))
    v=jury.judge(mp4,m,jpg);print(jury.show(v),flush=True);e.update(score=v['score'],judged=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'));return v
def choose(F,done,stories):
    """the next story: moods take turns, no story twice"""
    made={f['id'] for f in F};L=[J for J in stories if J['id'] not in made]
    if not L: return None
    last=F[-1]['mood'] if F else ROUND[-1];k=ROUND.index(last)
    for s in range(1,4):
        for J in L:
            if J['mood']==ROUND[(k+s)%3]: return J['id']
def good():
    o=[]
    for b in tell.blocks():
        try: o.append(tell.parse(b))
        except Exception as e: print('story left out:',repr(e)[:160])
    return o
def sh(*a,**k): return subprocess.run(a,check=True,text=True,**k)
def save(change):
    for n in range(6):
        sh('git','fetch','-q','origin','main');sh('git','reset','-q','--hard','origin/main');F=films();change(F);json.dump(F,open('films.json','w'),ensure_ascii=False,indent=0);sh('git','add','films.json')
        if subprocess.run(['git','diff','--cached','--quiet']).returncode==0: return
        sh('git','commit','-qm',F[-1]['id']+': film ready for Block Town')
        if subprocess.run(['git','push','-q','origin','HEAD:main']).returncode==0: return
        time.sleep(4+4*n)
    raise SystemExit('the list could not be saved')
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='--next':
        F=films();S=good()
        try: P=posted()
        except Exception as e: print('the page cannot be read now:',repr(e)[:120]);out(go=0);sys.exit()
        ready=[f['id'] for f in F if f['id'] not in P];left=len([J for J in S if J['id'] not in {f['id'] for f in F}]);print(len(ready),'films ready,',left,'stories left')
        i=choose(F,P,S) if len(ready)<STOCK else None;out(go=int(bool(i)),id=i or '')
    elif a[0]=='--judge':   # films that were made before there was a judge, or that found no free judge
        for e in [f for f in films() if (f['id'] in a[1:] if len(a)>1 else 'score' not in f)]:
            os.makedirs('out',exist_ok=True);f=f"out/{e['id']}"
            for x in('mp4','jpg'): urllib.request.urlretrieve(e[x],f'{f}.{x}')
            try: v=verdict(e,f+'.mp4',f+'.jpg',tell.load(e['id']))
            except jury.NoVerdict as x: print(e['id'],'no verdict:',x);break
            json.dump(v,open(f+'.verdict.json','w'),ensure_ascii=False,indent=1)
    elif a[0]=='--prepare': tell.tell(a[1])
    elif a[0]=='--finish':
        i,n=a[1],int(a[2]);J=json.load(open(f'out/{i}.json'));parts=[f'out/{i}.part{k:02d}.mp4' for k in range(n)];miss=[p for p in parts if not os.path.exists(p)]
        if miss: raise SystemExit(f'missing {miss}')
        sh('node','render.mjs',i,'join')
        # Instagram sometimes hangs on a heavy file, so the film that waits is the lighter one (still 1080 x 1920, 60 frames a second)
        sh('ffmpeg','-y','-v','error','-i',f'out/{i}.mp4','-c:v','libx264','-preset','medium','-crf','19','-maxrate','9M','-bufsize','18M','-profile:v','high','-level','4.2','-pix_fmt','yuv420p','-bf','2','-g','120','-flags','+cgop','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:a','copy','-use_editlist','0','-movflags','+faststart',f'out/{i}.light.mp4');os.replace(f'out/{i}.light.mp4',f'out/{i}.mp4')
        import bare;mp4=bare.bare(f'out/{i}.mp4');d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',mp4],capture_output=True,text=True).stdout)
        if abs(d-J['dur'])>.5: raise SystemExit(f"length {d} instead of {J['dur']}")
        if '--test' in a: print('test only');sys.exit()
        if subprocess.run(['gh','release','view','blox','-R',REPO],capture_output=True).returncode: sh('gh','release','create','blox','-R',REPO,'--prerelease','--title','Block Town films','--notes','Finished films that wait for their day.')
        sh('gh','release','upload','blox',mp4,f'out/{i}.jpg','--clobber','-R',REPO);U=f'https://github.com/{REPO}/releases/download/blox/{i}'
        e=dict(id=i,title=J['title'],mood=J['mood'],rule=J['rule'],caption=J.get('caption',''),cover=J['cover']['text'],dur=J['dur'],voice=J['voiced'],made=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),mp4=U+'.mp4',jpg=U+'.jpg')
        def ch(F): F[:]=[f for f in F if f['id']!=i]+[e]
        save(ch);print('ready:',i,J['title'])
