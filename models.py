"""Which free models answer right now? One tiny question to each, prints names and limits, never the key."""
import json,re,urllib.request,urllib.error,jury as J
L=json.load(urllib.request.urlopen(urllib.request.Request(J.G+'/models?pageSize=300',headers={'x-goog-api-key':J.KEY}),timeout=60))['models']
for m in L:
    n=m['name']
    if 'generateContent' not in m.get('supportedGenerationMethods',[]) or re.search(r'tts|image|pro|embed|robot|computer|audio|live|learn|deep|lyria|nano',n): print('-',n[7:]);continue
    d=dict(contents=[dict(role='user',parts=[dict(text='Answer only with this JSON: {"ok": "yes"}')])],generationConfig=dict(maxOutputTokens=600))
    try: r=json.load(urllib.request.urlopen(urllib.request.Request(f"{J.G}/{n}:generateContent",json.dumps(d).encode(),{'Content-Type':'application/json','x-goog-api-key':J.KEY}),timeout=60));print('OK',n[7:],''.join(p.get('text','') for p in r['candidates'][0]['content'].get('parts',[]) if not p.get('thought'))[:40].replace('\n',' '),m.get('inputTokenLimit'))
    except urllib.error.HTTPError as e: b=e.read().decode('utf8','replace');print(e.code,n[7:],[a or c for a,c in re.findall(r'"quotaId": ?"([^"]+)"|"quotaValue": ?"(\d+)"',b)] or J.safe(b)[:120].replace('\n',' '))
    except Exception as e: print('?',n[7:],J.safe(repr(e))[:80])
