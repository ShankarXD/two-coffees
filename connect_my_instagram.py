"""Connects your own Instagram profile to the daily 3D stories. The Meta token is read from the clipboard, checked, and stored only in GitHub's encrypted secrets."""
import base64,getpass,json,re,subprocess,sys,time,urllib.parse
R='ShankarXD/two-coffees';A='https://graph.facebook.com/v25.0';OTHERS={'paysoff1'}
NEED=['pages_show_list','pages_read_engagement','instagram_basic','instagram_content_publish','instagram_manage_insights']
def api(p,d):
    cfg=f'url = "{A}/{p}"\nget\n'+''.join(f'data = "{k}={urllib.parse.quote(str(v),safe="")}"\n' for k,v in d.items())  # via stdin: never in the process list
    r=subprocess.run(['curl','-sS','-m','60','-K','-'],input=cfg,capture_output=True,text=True)
    try:return json.loads(r.stdout)
    except Exception:return {'error':{'message':'no answer from Meta'}}
def gh(*a,**k):return subprocess.run(['gh',*a],capture_output=True,text=True,**k)
def ask(msg):
    input(msg+'\nThen press Enter here. ')
    v=subprocess.run(['pbpaste'],capture_output=True,text=True).stdout.strip()
    if not re.fullmatch(r'EAA\w{60,}',v):v=getpass.getpass('That was not a token. Paste it here (it stays hidden): ').strip()
    subprocess.run(['pbcopy'],input='',text=True);return v
print('\n=== Connect my Instagram ===\n')
if gh('auth','status').returncode:sys.exit('GitHub is not signed in on this Mac. Run: gh auth login')
subprocess.run(['open','https://developers.facebook.com/tools/explorer/'])
t=ask('STEP 1: in the page that opened (Graph API Explorer) press "Generate Access Token" and approve.\nKeep every Page and Instagram account that is already ticked, and also tick your own Instagram and the Page it is linked to.\nThen press the copy button.')
have={x['permission'] for x in api('me/permissions',{'access_token':t}).get('data',[]) if x['status']=='granted'}
if not have:sys.exit('Meta did not accept that token. Generate a new one and run this again.')
miss=[p for p in NEED if p not in have]
if miss:sys.exit('Missing permissions: '+', '.join(miss)+'\nTick them in Explorer, generate again, then run this again.')
info=api('debug_token',{'input_token':t,'access_token':t}).get('data',{})
if info.get('expires_at',1) and info.get('expires_at',1)-time.time()<5*86400:
    subprocess.run(['pbcopy'],input=t,text=True);subprocess.run(['open','https://developers.facebook.com/tools/debug/accesstoken/'])
    t=ask('\nSTEP 2: make it long-lasting. In the page that opened: paste (Cmd+V), press Debug, scroll down, press "Extend Access Token", then copy the NEW token.')
pages=[p for p in api('me/accounts',{'limit':100,'fields':'id,name,access_token,instagram_business_account{id,username}','access_token':t}).get('data',[]) if p.get('instagram_business_account')]
if not pages:sys.exit('No Instagram account is linked to a Page yet. In the Instagram app: Edit profile, Page, connect one. Then run this again.')
print('\nSTEP 3: which one is your own profile?')
for n,p in enumerate(pages,1):print(f"  {n}. @{p['instagram_business_account']['username']}   (Page: {p['name']})"+('   already used by another engine' if p['instagram_business_account']['username'] in OTHERS else ''))
try:p=pages[int(input('Type its number and press Enter: '))-1]
except (ValueError,IndexError):sys.exit('That was not one of the numbers. Run this again.')
u=p['instagram_business_account']['username']
if input(f'One 3D story a day will be posted on @{u}. Type yes to start: ').strip().lower()!='yes':sys.exit('Nothing was changed.')
key=p['access_token']
if api('debug_token',{'input_token':key,'access_token':t}).get('data',{}).get('expires_at'):sys.exit('This key would expire soon because Step 2 was not done with the NEW long token. Run this again.')
for n,v in(('MY_IG_ID',p['instagram_business_account']['id']),('MY_IG_PAGE_ID',p['id']),('MY_IG_PAGE_TOKEN',key)):
    if gh('secret','set',n,'-R',R,input=v).returncode:sys.exit('GitHub did not accept the key.')
print(f'\nConnected @{u}. The first story goes out at 7 PM New York time (5:45 AM in Nepal). You can close this window.')
