"""Takes every label off a finished film before it goes out: program names, encoder settings, dates, titles, chapters.
The picture and the sound are not touched, not one value of them. `python3 bare.py film.mp4 ...` or bare.bare('film.mp4')"""
import os,re,subprocess,sys
MARK=re.compile(rb'Lav[cf]\d+\.\d+\.\d+');DONE=set()
def count(f):
    r=subprocess.run(['ffprobe','-v','error','-count_packets','-show_entries','stream=codec_type,nb_read_packets','-of','csv=p=0',f],capture_output=True,text=True,timeout=300);return sorted(set(r.stdout.split()))
def bare(f):
    """works on the file itself. If anything looks wrong the film stays as it was, so a post is never lost. Returns the same path"""
    t=f+'.bare.mp4'
    try:
        s=os.stat(f);key=(os.path.abspath(f),s.st_mtime_ns,s.st_size)
        if key in DONE: return f
        b=open(f,'rb').read();whole=b'elst' in b[:4_000_000] or b'elst' in b[-4_000_000:];del b
        subprocess.run(['ffmpeg','-y','-v','error','-i',f,'-map','0:v:0','-map','0:a?','-c','copy','-map_metadata','-1','-map_metadata:s','-1','-map_chapters','-1','-bsf:v','filter_units=remove_types=6',
            '-fflags','+bitexact','-flags:v','+bitexact','-flags:a','+bitexact','-empty_hdlr_name','1',*([] if whole else ['-use_editlist','0']),'-movflags','+faststart',t],check=True,timeout=600)
        b,n=MARK.subn(lambda m:b'\0'*len(m[0]),open(t,'rb').read())   # the sound encoder signs its name inside the filler of the sound track
        open(t,'wb').write(b)
        if count(t)!=count(f): raise RuntimeError('the copy is not complete')
        if re.search(rb'x264 - core|videolan|Lav[cf]\d',b): raise RuntimeError('a label is still there')
        os.utime(t,ns=(s.st_atime_ns,s.st_mtime_ns));os.replace(t,f);s=os.stat(f);DONE.add((os.path.abspath(f),s.st_mtime_ns,s.st_size));print('metadata removed:',os.path.basename(f),flush=True)
    except Exception as e:
        print('metadata NOT removed:',os.path.basename(f),repr(e)[:160],flush=True)
        if os.path.exists(t): os.remove(t)
    return f
if __name__=='__main__':
    for f in sys.argv[1:]: bare(f)
