"""Connects your own Instagram profile, without any Facebook Page. The key is read from the clipboard, checked, and stored only in GitHub's encrypted secrets."""
import getpass,json,re,secrets,subprocess,sys,urllib.parse
R='ShankarXD/two-coffees';A='https://graph.instagram.com/v25.0';ID='17841448505127701'  # @shankarxd__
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
if not re.fullmatch(r'(IG|EA)[\w-]{60,}',t):t=getpass.getpass('The clipboard holds no key. Paste it here (it stays hidden): ').strip()
if t.startswith('EA'):A='https://graph.facebook.com/v25.0'
subprocess.run(['pbcopy'],input='',text=True)
me=api(ID,{'fields':'username','access_token':t})
if not me.get('username') and t.startswith('IG'):me=api('me',{'fields':'user_id,username','access_token':t});ID=str(me.get('user_id') or ID)
if not me.get('username'):sys.exit('This key does not open @shankarxd__: '+str(me.get('error',{}).get('message','no answer'))[:200])
lim=api(f'{ID}/content_publishing_limit',{'access_token':t})
if 'error' in lim:sys.exit('This key may not post yet: '+str(lim['error'].get('message'))[:200])
if input(f"This is @{me['username']}. Five 3D stories a day will be posted there, to people who do not follow you first. Type yes to start: ").strip().lower()!='yes':sys.exit('Nothing was changed.')
for n,v in(('MY_IG_ID',ID),('MY_IG_BOX',secrets.token_hex(32)),('MY_IG_TOKEN',t)):
    if gh('secret','set',n,'-R',R,input=v).returncode:sys.exit('GitHub did not accept the key.')
print(f"\nConnected @{me['username']}. The first story is posted at the next time slot. Nothing else is needed. You can close this window.")
