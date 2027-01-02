"""Viral score, 1 to 100: would somebody in the US stop scrolling, stay to the end and send it to a friend? Everything that waits is compared, the best goes out first.
Each thing is asked about once a week. Without an answer it counts as 50, so posting never depends on this."""
import json,os,re,time,datetime,urllib.request
G='https://generativelanguage.googleapis.com/v1beta';N=40
def ask(p,key):
    h={'x-goog-api-key':key,'Content-Type':'application/json'};go=lambda u,d=None:json.load(urllib.request.urlopen(urllib.request.Request(G+u,json.dumps(d).encode() if d else None,h),timeout=150))
    M=[(bool(z[2]),-float(z[1]),m['name']) for m in go('/models?pageSize=300')['models'] for z in[re.fullmatch(r'models/gemini-(\d+(?:\.\d+)?)-flash(-lite)?',m['name'])] if z]
    for _,_,m in [(0,0,'models/gemma-4-31b-it'),*sorted(M)[-3:],*sorted(M)[:3]]:   # the open model has far more free questions
        try:
            r=go(f'/{m}:generateContent',dict(contents=[dict(role='user',parts=[dict(text=p)])],generationConfig=dict(temperature=.2,maxOutputTokens=16000,**({} if 'gemma' in m else dict(responseMimeType='application/json')))))
            t=''.join(q.get('text','') for q in r['candidates'][0]['content']['parts'] if not q.get('thought'));return json.loads(t[t.index('{'):t.rindex('}')+1])
        except Exception as e: print('  viral score',m[7:],repr(e)[:80].replace(key,'***'),flush=True);time.sleep(3)
def rate(items,box,what,proof=''):
    """items: [(id, text)]. box: the saved scores, filled in here. Returns True when something new came in"""
    key=os.environ.get('GEMINI_API_KEY','').strip();day=datetime.date.today();week=str(day-datetime.timedelta(days=7));todo=[(i,t) for i,t in items if box.get(i,[0,''])[1]<week][:N]
    if not key or not todo: return False
    p=f'You decide which videos go out on {what}. Only the strongest three a day are posted, for viewers in the United States.\n\nScore every one from 1 to 100 for how likely it is to go viral there:\n- a stranger stops in the first second, because it is instantly clear and touches something they already care about or argue about\n- they have to see how it ends\n- they would send it to a friend or take a side in the comments\n- it needs no background knowledge\nUse the whole range. An ordinary one is 40, only a few deserve more than 80. Be honest, most are ordinary.\n'+(f'\nHOW EARLIER ONES REALLY DID ON THIS PAGE, trust this more than taste:\n{proof}\n' if proof else '')+'\nTHE LIST\n'+'\n'.join(f'{n}. {t}' for n,(_,t) in enumerate(todo,1))+'\n\nAnswer only with JSON: {"1": score, "2": score, ...} for every number.'
    try: a=ask(p,key) or {}
    except Exception as e: print('  no viral scores this time:',repr(e)[:80].replace(key,'***'),flush=True);return False
    new=0
    for n,(i,_) in enumerate(todo,1):
        try: box[i]=[max(1,min(100,int(float(a[str(n)])))),str(day)];new+=1
        except (KeyError,TypeError,ValueError): pass
    print(f'viral scores: {new} new',flush=True);return bool(new)
def score(box,i): return box.get(i,[50])[0]
