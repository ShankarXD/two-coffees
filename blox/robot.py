"""Keeps a stock of finished Block Town films for the page @paysoff1. Its own robot (repo rivaltoons-engine) reads films.json and posts them.
--next : is another film needed, and which story   --prepare ID : voice, sounds, shots   --finish ID N [--test] : join N stretches, put the film on the release "blox", note it in films.json"""
import sys,os,json,re,subprocess,time,urllib.request,datetime
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);sys.path[:0]=[HERE,os.path.dirname(HERE)]
import tell,jury
STOCK=12;TRIES=3;ROUND=['comedy','motivation','serious'];REPO=os.environ.get('GITHUB_REPOSITORY','ShankarXD/two-coffees');RAW='https://raw.githubusercontent.com/ShankarXD/rivaltoons-engine/main/data/'
films=lambda:json.load(open('films.json')) if os.path.exists('films.json') else []
notes=lambda:json.load(open('judge.json')) if os.path.exists('judge.json') else {}   # what the judge sent back: id -> tries, score, commands, new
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
    said=' '.join(' '.join(q['parts']) for q in J['beats']) if 'beats' in J else ' '.join(w[0] for w in J['words']);m=dict(page='@paysoff1',niche=NICHE,title=e['title'],caption=e['caption'],tags=e.get('tags',[]),script=said,min=46,max=62,proof=proof())
    k=e.get('search') or jury.keywords(m)
    if k: e.update(caption=jury.dress(e['caption'],k),tags=k['tags'],search=k)
    m.update(caption=e['caption'],tags=e.get('tags') or ['#animation','#3danimation','#animatedstory','#storytime'],main=(k or {}).get('main',''),more=(k or {}).get('more',[]))
    v=jury.judge(mp4,m,jpg);print(jury.show(v),flush=True);e.update(score=v['score'],judged=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'));return v
def decide(e,v):
    """on the list, or back to the writer with the judge's commands"""
    def ch(F,N):
        F[:]=[f for f in F if f['id']!=e['id']]
        if v['passed']: e.pop('spare',None);F.append(e);N.pop(e['id'],None)
        else:
            if v['score']>=80 and not v.get('broken'): F.append(dict(e,spare=1))   # only for a place of the day that would stay empty
            n=N.setdefault(e['id'],dict(tries=0));n.update(tries=n['tries']+1,score=v['score'],leaves=v['leaves_at'],commands=v['commands'],new=v['new'])
    save(ch,f"{e['id']}: judge {v['score']}, "+('goes out' if v['passed'] else 'sent back'))
def choose(F,done,stories):
    """the next story: moods take turns, no story twice"""
    made={f['id'] for f in F if not f.get('spare')};N=notes();stories=[J for J in stories if J['id'] not in done]
    back=[i for i,n in N.items() if n['tries']<TRIES and i not in made and any(J['id']==i for J in stories)]
    if back: return max(back,key=lambda i:N[i]['score'])   # first what the judge sent back, the best one of them
    L=[J for J in stories if J['id'] not in made and J['id'] not in N]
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
def save(change,msg='',text=None):
    """change(films, notes) on top of whatever is on GitHub now. text: a remade story"""
    for n in range(6):
        sh('git','fetch','-q','origin','main');sh('git','reset','-q','--hard','origin/main');F,N=films(),notes();change(F,N);json.dump(F,open('films.json','w'),ensure_ascii=False,indent=0);json.dump(N,open('judge.json','w'),ensure_ascii=False,indent=0)
        if text:
            f='bank/zz_remade.txt';old=open(f).read() if os.path.exists(f) else '';k=text.split('|')[0]+'|';open(f,'w').write('\n\n'.join([b.strip() for b in re.split(r'\n(?=#)',old) if b.strip() and not b.strip().startswith(k)]+[text])+'\n')
        sh('git','add','films.json','judge.json','bank')
        if subprocess.run(['git','diff','--cached','--quiet']).returncode==0: return
        sh('git','commit','-qm',msg or 'Block Town films')
        if subprocess.run(['git','push','-q','origin','HEAD:main']).returncode==0: return
        time.sleep(4+4*n)
    raise SystemExit('the list could not be saved')
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='--next':
        F=films();S=good()
        try: P=posted()
        except Exception as e: print('the page cannot be read now:',repr(e)[:120]);out(go=0);sys.exit()
        ready=[f['id'] for f in F if f['id'] not in P and f.get('score',0)>=jury.PASS];left=len([J for J in S if J['id'] not in {f['id'] for f in F}]);print(len(ready),'films ready,',left,'stories left')
        i=choose(F,P,S) if len(ready)<STOCK else None;out(go=int(bool(i)),id=i or '')
    elif a[0]=='--waiting':   # exit 0: there are films nobody has judged yet
        L=[f['id'] for f in films() if 'score' not in f]
        try: L=L and [i for i in L if i not in posted()]
        except Exception: L=[]
        print('waiting for the judge:',L);sys.exit(not L)
    elif a[0]=='--judge':   # films that were made before there was a judge, or that found no free judge
        for e in [f for f in films() if (f['id'] in a[1:] if len(a)>1 else 'score' not in f and f['id'] not in posted())]:
            os.makedirs('out',exist_ok=True);f=f"out/{e['id']}"
            for x in('mp4','jpg'): urllib.request.urlretrieve(e[x],f'{f}.{x}')
            try: v=verdict(e,f+'.mp4',f+'.jpg',tell.load(e['id']))
            except jury.NoVerdict as x: print(e['id'],'no verdict:',x);break
            json.dump(v,open(f+'.verdict.json','w'),ensure_ascii=False,indent=1)
            if os.environ.get('SAVE'): decide(e,v)
    elif a[0]=='--prepare':
        n=notes().get(a[1]);J0=next((J for J in good() if J['id']==a[1]),None);short=bool(J0) and sum(len(p.split()) for q in J0['beats'] for p in q['parts'])<150
        if not n and short: n=dict(tries=0,score=0,leaves='',new={},commands=['Tell it as a film of 50 to 60 seconds: the same rule, more turns, and the chain of questions from the first to the last second.'])   # the first stories were written for 25 seconds
        if n:   # the judge sent it back: the writer follows his commands first
            import importlib.util as U;q=U.spec_from_file_location('blox_write',HERE+'/write.py');write=U.module_from_spec(q);q.loader.exec_module(write)   # the folder above has a write.py too
            write.W.END[0]=time.time()+1500
            try: b=write.remake(a[1],n)
            except Exception as x: b=None;print('not remade:',write.W.safe(repr(x))[:200])
            if not b and n['score']: print('The story waits for its next chance.');sys.exit()
            if b: save(lambda F,N:None,f'{a[1]}: '+('remade after the judge' if n['score'] else 'the long version'),b)
        tell.tell(a[1]);out(ok=1)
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
        try: v=verdict(e,mp4,f'out/{i}.jpg',J)
        except jury.NoVerdict as x: print('no verdict yet, it is judged later:',x);save(lambda F,N:F.__setitem__(slice(None),[f for f in F if f['id']!=i]+[e]),f'{i}: waits for the judge');sys.exit()
        decide(e,v);print('ready:' if v['passed'] else 'sent back:',i,J['title'],v['score'])
