"""One-time connect for the Two Coffees page. You copy, it stores the keys in GitHub's secret store. Nothing is shown or saved here."""
import getpass,json,subprocess,sys,time,urllib.parse
R='ShankarXD/two-coffees';A='https://graph.facebook.com/v25.0';NAME='Two Coffees';PID='PAGE_ID_HERE'
def api(m,p,d=None):
    cfg=f'url = "{A}/{p}"\nrequest = {m}\n'+('get\n' if m=='GET' else '')+''.join(f'data = "{k}={urllib.parse.quote(str(v),safe="")}"\n' for k,v in(d or {}).items())
    r=subprocess.run(['curl','-sS','-m','90','-K','-'],input=cfg,capture_output=True,text=True)
    try:return json.loads(r.stdout)
    except Exception:return {'error':{'message':(r.stdout or r.stderr)[:200]}}
def opened(u): subprocess.run(['open',u])
def copied(label,ok):
    input(label+'\nWhen it is copied, press Enter here (no need to paste). ')
    v=subprocess.run(['pbpaste'],capture_output=True,text=True).stdout.strip()
    while not ok(v):
        v=getpass.getpass('That did not look right. Copy it again and paste it here (it stays hidden), or press Enter to stop: ').strip()
        if not v: sys.exit('Stopped. Run this again any time.')
    subprocess.run(['pbcopy'],input='',text=True);return v
def secret(n,v):
    if subprocess.run(['gh','secret','set',n,'-R',R],input=v,text=True,capture_output=True).returncode: sys.exit('GitHub did not accept the secret.')
print('\n=== Two Coffees: connect ===')
have=subprocess.run(['gh','secret','list','-R',R,'--json','name'],capture_output=True,text=True).stdout
if 'GEMINI_API_KEY' in have and input('\nThe story writer already has a key. Press Enter to keep it, or type n for a new one: ').strip().lower()!='n': pass
else:
    opened('https://aistudio.google.com/apikey')
    secret('GEMINI_API_KEY',copied('\nSTEP 1 of 3: the story writer. In the page that opened press "Create API key" (free, no card), then copy the key.',lambda v:len(v)>=30 and ' ' not in v and not v.startswith('EAA')));print('Saved.')
    subprocess.run(['gh','workflow','run','write.yml','-R',R],capture_output=True)
opened('https://developers.facebook.com/tools/explorer/1220517447599314/')
tok=lambda v:v.startswith('EAA') and ' ' not in v and len(v)>=60
t=copied(f'\nSTEP 2 of 3: the Page. In the Facebook page that opened press "Generate Access Token".\nChoose "Edit settings" / "Edit previous settings", tick {NAME} and leave your other pages ticked, then finish.\nCopy the token with the copy button.',tok)
got={x['permission'] for x in api('GET','me/permissions',{'access_token':t}).get('data',[]) if x['status']=='granted'}
if not got: sys.exit('That token was not accepted. Copy it again and re-run.')
if {'pages_manage_posts','pages_show_list'}-got: sys.exit('Posting permission is missing. Tick pages_manage_posts and pages_show_list in Explorer, generate again, then re-run.')
info=api('GET','debug_token',{'input_token':t,'access_token':t}).get('data',{})
if info.get('expires_at',1)!=0 and info.get('expires_at',1)-time.time()<5*86400:
    subprocess.run(['pbcopy'],input=t,text=True);opened('https://developers.facebook.com/tools/debug/accesstoken/')
    t=copied('\nSTEP 3 of 3: make it last. In the page that opened paste (Cmd+V), press Debug, scroll down,\npress "Extend Access Token", then copy the NEW long token.',lambda v:tok(v) and v!=t)
P=[p for p in api('GET','me/accounts',{'limit':100,'fields':'id,name,access_token,instagram_business_account{username}','access_token':t}).get('data',[]) if p['id']==PID or p['name']==NAME]
if not P: sys.exit(f'{NAME} was not ticked. In Explorer press Generate Access Token, choose "Edit settings", tick {NAME}, then re-run this.')
p=P[0];secret('FB_PAGE_ID',p['id']);secret('FB_PAGE_TOKEN',p['access_token']);print('\nPage connected.')
ig=(p.get('instagram_business_account') or {}).get('username');print('Instagram:','@'+ig+' is linked, reels go there too.' if ig else 'not linked yet, Facebook only for now.')
for w in('post.yml','clock.yml'): subprocess.run(['gh','workflow','run',w,'-R',R],capture_output=True)
print('\nAll set. The first reel is being made now. You can close this window.')
