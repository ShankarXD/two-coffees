"""pictures of every shot before a film is made: python3 check.py ID -> out/ID.json without sound; prints the frames in the middle of each shot"""
import sys,json,tell
i=sys.argv[1];J=tell.load(i);t=0;J['words']=[];J['shots']=[];J['sfx']=[]
for b in J['beats']:
    for p,s in zip(b['parts'],b['shots']):
        J['shots'].append(dict(t0=t,t1=t+1,do=s,say=p));n=p.split();J['words']+=[[w,t+k/len(n),t+(k+1)/len(n)] for k,w in enumerate(n)];t+=1
del J['beats'];J['dur']=t;json.dump(J,open(f'out/{i}.json','w'),ensure_ascii=False);print(','.join(str(k*60+38) for k in range(t)))
