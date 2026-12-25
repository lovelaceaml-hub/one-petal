"""Stops a publish if a file is too large or holds something private. Prints file and rule only, never the match."""
import re,subprocess,sys,os
R={'email':r'[A-Za-z0-9._%+-]+@(?!example\.|noreply)[A-Za-z0-9-]+\.(com|org|net|edu|gov|io|app|me|co|us|kr)\b','key':r'(?i)(sk-[a-z0-9]{16,}|xi-api-key["\']?\s*[:=]\s*["\'][^"\']{8,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN)','home path':r'/Users/[a-z]+/','long dash':'[\u2013\u2014]'}
extra=os.environ.get('PRIVATE_WORDS','').split('|') if os.environ.get('PRIVATE_WORDS') else []
fs=subprocess.run(['git','ls-files','-co','--exclude-standard'],capture_output=True,text=True,check=True).stdout.split('\n'); bad=0; tot=0
for f in filter(None,fs):
    n=os.path.getsize(f); tot+=n
    if n>90e6: print('TOO LARGE',f); bad+=1
    b=open(f,'rb').read(3_000_000)
    if f=='tools/public_check.py': continue
    if b'\0' in b[:4000]:
        if f.lower().endswith(('.jpg','.jpeg','.png','.tif')): print('PICTURE, look at it before publishing:',f)
        continue
    t=b.decode('utf8','ignore')
    for k,r in R.items():
        if k=='long dash' and not f.endswith(('.md','.html')): continue
        if re.search(r,t): print('FOUND',k,'in',f); bad+=1
    for w in extra:
        if w and re.search(re.escape(w),t,re.I): print('FOUND private word in',f); bad+=1
print(len(fs)-1,'files',round(tot/1e6,1),'MB',bad,'problems'); sys.exit(1 if bad else 0)
