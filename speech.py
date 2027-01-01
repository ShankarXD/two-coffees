"""Human-sounding speech. Gemini's voices act each line; the exact time of every word is then measured from the audio itself.
speak([{sp,text,style}], {sp:voice}) -> (samples at 24 kHz, [[(word,start,end),..] per turn])   None if no voice service answers."""
import base64,difflib,io,json,os,re,time,urllib.error,urllib.request
import numpy as np,soundfile as sf
KEY=os.environ.get('GEMINI_API_KEY','');G='https://generativelanguage.googleapis.com/v1beta';SR=24000
MODELS=['gemini-3.8-flash-tts','gemini-3.1-flash-tts-preview','gemini-3.8-flash-lite-tts','gemini-2.5-pro-preview-tts','gemini-2.5-flash-preview-tts'];REST={};last=[0];W=[None]
norm=lambda w:re.sub(r"[^a-z0-9']",'',w.lower())
def post(u,d):
    r=urllib.request.Request(u,json.dumps(d).encode(),{'Content-Type':'application/json','x-goog-api-key':KEY});return json.load(urllib.request.urlopen(r,timeout=240))
def request(m,turns,voices,direction):
    sp=list(dict.fromkeys(t['sp'] for t in turns))
    if m.startswith('gemini-2.5') or '-3.1-' in m:   # 3.1 takes its directions as text only
        text=direction+'\n\n'+'\n'.join((f"{t['sp']}: " if len(sp)>1 else '')+t['text'] for t in turns);vc=lambda v:dict(prebuiltVoiceConfig=dict(voiceName=v))
        sc=dict(multiSpeakerVoiceConfig=dict(speakerVoiceConfigs=[dict(speaker=s,voiceConfig=vc(voices[s])) for s in sp])) if len(sp)>1 else dict(voiceConfig=vc(voices[sp[0]]))
        r=post(f'{G}/models/{m}:generateContent',dict(contents=[dict(parts=[dict(text=text)])],generationConfig=dict(responseModalities=['AUDIO'],speechConfig=sc)))
        b=base64.b64decode(r['candidates'][0]['content']['parts'][0]['inlineData']['data']);return np.frombuffer(b,'<i2').astype(np.float32)/32768
    c=[dict(type='text',text=t['text'],annotations=[dict(type='speech_metadata',style=t['style'],**(dict(speaker=t['sp']) if len(sp)>1 else {}))]) for t in turns]
    sc=dict(speakers=[dict(speaker=s,voice=voices[s]) for s in sp]) if len(sp)>1 else [dict(voice=voices[sp[0]])]
    r=post(f'{G}/interactions',dict(model=m,input=[dict(type='user_input',content=c)],response_format=dict(type='audio'),generation_config=dict(speech_config=sc)))
    a=[x for s in r['steps'] if s.get('type')=='model_output' for x in s['content'] if x.get('type')=='audio'];b=b''.join(base64.b64decode(x['data']) for x in a[-1:])
    x,s=sf.read(io.BytesIO(b),dtype='float32') if b[:4]==b'RIFF' else (np.frombuffer(b,'<i2').astype(np.float32)/32768,SR)
    if x.ndim>1:x=x.mean(1)
    if s!=SR:
        from scipy.signal import resample_poly;from math import gcd
        g=gcd(s,SR);x=resample_poly(x,SR//g,s//g)
    return x
def listen(x):
    """word times, measured with Whisper"""
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    W[0]=W[0] or WhisperModel('small.en',device='cpu',compute_type='int8');s,_=W[0].transcribe(resample_poly(x,2,3).astype(np.float32),word_timestamps=True,beam_size=3,condition_on_previous_text=False,vad_filter=False);return[(w.word.strip(),w.start,w.end) for q in s for w in q.words]
def align(turns,heard,n):
    T=[(i,w) for i,t in enumerate(turns) for w in clean(t['text']).split()];a=[norm(w) for _,w in T];b=[norm(h[0]) for h in heard];t=[None]*len(T);ok=0
    for q in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
        for k in range(q.size): t[q.a+k]=[heard[q.b+k][1],heard[q.b+k][2]];ok+=1
    i=0
    while i<len(t): # words heard differently get an even share of the gap they sit in
        if t[i] is None:
            j=i
            while j<len(t) and t[j] is None: j+=1
            s=t[i-1][1] if i else 0;e=t[j][0] if j<len(t) else n/SR
            e=min(e,s+.42*(j-i)+.1) if j==len(t) else e;s=max(s,e-.5*(j-i)) if not i else s
            for k in range(i,j): t[k]=[s+(e-s)*(k-i)/(j-i),s+(e-s)*(k-i+1)/(j-i)]
            i=j
        else: i+=1
    out=[[] for _ in turns]
    for (i,w),(s,e) in zip(T,t): out[i].append((w,float(s),float(max(e,s+.05))))
    return out,ok/max(1,len(T))
clean=lambda s:re.sub(r'\s+',' ',re.sub(r'<[^>]*>','',s)).strip()
def speak(turns,voices,direction='',need=.8):
    if not KEY: return None
    for go in range(2):
        for m in MODELS:
            if REST.get(m,0)>time.time(): continue
            time.sleep(max(0,21-(time.time()-last[0])));last[0]=time.time()
            try: x=request(m,turns,voices,direction)
            except urllib.error.HTTPError as e:
                b=e.read().decode()[:260].replace(KEY,'***').replace('\n',' ');print('  voice',m,e.code,re.sub(r'\s+',' ',b)[:200],flush=True);REST[m]=time.time()+(9e9 if e.code in(400,403,404) else 90);continue
            except Exception as e: print('  voice',m,repr(e)[:160].replace(KEY,'***'),flush=True);REST[m]=time.time()+60;continue
            if len(x)<SR*.4 or np.abs(x).max()<.01: print('  voice',m,'silent');continue
            w,ok=align(turns,listen(x),len(x));print('  voice',m,f'{len(x)/SR:.1f}s, words matched {ok:.0%}',flush=True)
            if ok>=need: return x/np.abs(x).max()*.85,w
        time.sleep(30)
    return None
