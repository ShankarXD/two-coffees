"""Finds Reels that went out more than once on the page. python3 cleanup.py  lists them; --delete removes the copies and keeps the most viewed one of each"""
import os,sys,re,urllib.parse,time,run
def reels(since):
    u=f"{run.API}/{run.PAGE}/video_reels?fields=id,description,created_time,views&limit=50&since={since}&access_token={urllib.parse.quote(run.TOK)}";o=[]
    while u and len(o)<600: j=run.call('GET',u);o+=j.get('data',[]);u=(j.get('paging') or {}).get('next')
    return o
def probe():
    q=urllib.parse.quote(run.TOK);t=int(time.time())-4*86400
    for n,p in(('video_reels no since','video_reels?fields=id,description,created_time,views,status&limit=50'),('videos','videos?type=uploaded&fields=id,description,created_time,views,permalink_url&limit=50'),('published_posts','published_posts?fields=id,message,created_time,permalink_url,status_type&limit=50')):
        u=f"{run.API}/{run.PAGE}/{p}&access_token={q}";o=[]
        try:
            while u and len(o)<300: j=run.call('GET',u);o+=j.get('data',[]);u=(j.get('paging') or {}).get('next')
        except Exception as e: print(n,'ERR',run.clean(e)[:200])
        print('##',n,len(o),flush=True)
        for r in o[:110]:
            st=r.get('status') or {};print('  ',r['id'],r['created_time'][5:16],r.get('views'),r.get('status_type') or (st.get('video_status'),(st.get('publishing_phase') or {}).get('status')),(r.get('permalink_url') or '')[-45:],repr((r.get('description') or r.get('message') or '')[:45]),flush=True)
def main():
    if '--probe' in sys.argv: return probe()
    G={}
    for r in reels(int(time.time())-4*86400):
        k=re.sub(r'\W+',' ',re.sub(r'https?://\S+','',r.get('description') or '')).strip().lower()
        if k and r['created_time']>='2026-12-27T00:00': G.setdefault(k,[]).append(r)
    n=0
    for k,L in G.items():
        if len(L)<2: continue
        L.sort(key=lambda r:(-(r.get('views') or 0),r['created_time']));print(f"{len(L)} x {k[:70]} | keep {L[0]['id']} ({L[0].get('views')} views) | copies {len(L)-1}, together {sum(r.get('views') or 0 for r in L[1:])} views",flush=True)
        for r in L[1:]:
            n+=1
            if '--delete' in sys.argv:
                try: run.call('DELETE',f"{run.API}/{r['id']}?access_token={urllib.parse.quote(run.TOK)}");print('  removed',r['id'],flush=True)
                except Exception as e: print('  could not remove',r['id'],run.clean(e)[:160],flush=True)
                time.sleep(3)
    print(n,'copies','removed' if '--delete' in sys.argv else 'found, nothing removed')
if __name__=='__main__': main()
