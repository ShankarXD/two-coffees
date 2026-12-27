"""Connects your own Instagram profile, without any Facebook Page. The key is read from the clipboard, checked, and stored only in GitHub's encrypted secrets."""
import getpass,json,re,secrets,subprocess,sys,urllib.parse
R='ShankarXD/two-coffees';A='https://graph.instagram.com/v25.0'
def api(p,d):
    cfg=f'url = "{A}/{p}"\nget\n'+''.join(f'data = "{k}={urllib.parse.quote(str(v),safe="")}"\n' for k,v in d.items())  # via stdin: never in the process list
    r=subprocess.run(['curl','-sS','-m','60','-K','-'],input=cfg,capture_output=True,text=True)
    try:return json.loads(r.stdout)
    except Exception:return {'error':{'message':'no answer from Meta'}}
def gh(*a,**k):return subprocess.run(['gh',*a],capture_output=True,text=True,**k)
print('\n=== Connect my Instagram ===\n')
if gh('auth','status').returncode:sys.exit('GitHub is not signed in on this Mac. Run: gh auth login')
input('Copy the Instagram key (the "Generate token" window has a copy button), then press Enter here. ')
t=subprocess.run(['pbpaste'],capture_output=True,text=True).stdout.strip()
if not re.fullmatch(r'IG[\w-]{60,}',t):t=getpass.getpass('The clipboard holds no Instagram key. Paste it here (it stays hidden): ').strip()
subprocess.run(['pbcopy'],input='',text=True)
me=api('me',{'fields':'user_id,username,account_type','access_token':t})
if not me.get('username'):sys.exit('Instagram did not accept that key: '+str(me.get('error',{}).get('message','no answer'))[:160])
lim=api(f"{me['user_id']}/content_publishing_limit",{'access_token':t})
if 'error' in lim:sys.exit('This key may not post. Switch on content publishing for it in the app, make a new key, run this again.\n'+str(lim['error'].get('message'))[:160])
if input(f"This is @{me['username']}. One 3D story a day will be posted there. Type yes to start: ").strip().lower()!='yes':sys.exit('Nothing was changed.')
for n,v in(('MY_IG_ID',str(me['user_id'])),('MY_IG_BOX',secrets.token_hex(32)),('MY_IG_TOKEN',t)):
    if gh('secret','set',n,'-R',R,input=v).returncode:sys.exit('GitHub did not accept the key.')
print(f"\nConnected @{me['username']}. The first story goes out at 7 PM New York time (5:45 AM in Nepal). You can close this window.")
