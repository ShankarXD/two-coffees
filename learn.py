"""Learns from the page: how each Little Town Reel did after about two days, what the best ones share, and new ideas in that direction.
python3 learn.py      needs FB_PAGE_TOKEN; writes town_learn.json, which town_write.py reads"""
import json,os,datetime,urllib.parse
import tvoice
F='town_learn.json';WAIT=36
def load(): return json.load(open(F)) if os.path.exists(F) else dict(reels={},lessons='',learned=0)
def store(d): json.dump(d,open(F+'.new','w'),ensure_ascii=False,indent=1);os.replace(F+'.new',F)
def numbers(call,api,tok,vid):
    """each number is asked for by itself, so one that Facebook does not give never costs the others"""
    o={};T='&access_token='+urllib.parse.quote(tok);seen=''
    for k,u in dict(views=f'{vid}?fields=views',likes=f'{vid}?fields=likes.limit(0).summary(true)',comments=f'{vid}?fields=comments.limit(0).summary(true)').items():
        try: v=call('GET',f'{api}/{u}{T}').get(k);o[k]=int(v['summary']['total_count'] if isinstance(v,dict) else v)
        except Exception as e: seen=str(e)[:160]
    for k,m in dict(plays='blue_reels_play_count',watch='post_video_avg_time_watched',social='post_video_social_actions').items():
        try:
            v=call('GET',f'{api}/{vid}/video_insights?metric={m}{T}')['data'][0]['values'][0]['value'];o[k]=round(sum(v.values()) if isinstance(v,dict) else v)
        except Exception as e: seen=str(e)[:160]
    return o,seen
def collect():
    import run
    d=load();now=datetime.datetime.now(datetime.timezone.utc);new=0;miss=''
    for p in run.state['posted'].values():
        i,v=p['story'],p.get('facebook')
        if not v or i in d['reels'] or i[0]!='t': continue
        h=(now-datetime.datetime.fromisoformat(p['at'])).total_seconds()/3600
        if h<WAIT: continue
        o,e=numbers(run.call,run.API,run.TOK,v);miss=e or miss
        if o: d['reels'][i]=dict(o,hours=round(h));new+=1
    store(d);print(f"{new} new results, {len(d['reels'])} in all.",'Not given by Facebook: '+miss if miss else '');return d
def points(r): # views count most, then how long people stay, then what they do
    v=max(r.get('plays',0),r.get('views',0));return v*(1+min(r.get('watch',0)/1000,60)/60)+30*(r.get('likes',0)+2*r.get('comments',0)+r.get('social',0))
def ranked(d):
    B={b[1:].split('|')[0]:b for b in tvoice.blocks()};L=[]
    for i,r in d['reels'].items():
        b=B.get(i)
        if b: L.append((points(r),i,b.split('\n')[0].split('|')[1],next(l[2:].replace(' / ',' ') for l in b.split('\n') if l.startswith('N ')),r))
    return sorted(L,reverse=True)
def table(L): return '\n'.join(f"- {t} (part {1 if i[-1]=='a' else 2}): first line \"{h}\", "+', '.join(f'{k} {v}' for k,v in r.items() if k!='hours') for _,i,t,h,r in L)
if __name__=='__main__': collect()
