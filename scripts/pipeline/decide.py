"""decide.py: where the two blind readings (a, b) or the hand transcription of 2019 differ, Opus 5.6 looks at the
image again and decides line by line; the candidates come unnamed and in shuffled order. -> c.jsonl"""
import json,random,shutil,subprocess,tempfile,threading,time,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from read import tiles,MODEL
from cmp import rows,norm,O
load=lambda f:{r['key']:r for r in map(json.loads,open(f))}
A,B=load('a.jsonl'),load('b.jsonl'); SKIP={'336_001','336_002','336_003','336_004','337_001','337_002'}
def clean(s): return s.strip()
def cases(k):
    """[(id, [candidates])] for the lines, and [(first line, [states])] for entry heads."""
    def lines(raw):
        out={};head={};st=None;u=0;first=False
        for t,a,b in rows(raw):
            if t=='entry': st=a;first=True
            elif t=='side': st=None;u=0 if a=='left' else 100
            elif t=='line':
                key=a
                if '?' in a: u+=1; key=f'?{u}'
                out[key]=clean(b)
                if first: head[key]=st;first=False
        return out,head
    la,ha=lines(A[k]['raw']); lb,hb=lines(B[k]['raw']); old={str(i):l['t'].strip() for i,l in enumerate(O[k]['lines'],1)}
    idx=lambda d:{x:(kk,t) for kk,t in d.items() for x in (kk.split('+') if '?' not in kk else [])}
    ia=idx(la); C=[]
    for kk,t in lb.items():
        if '?' in kk:
            C.append((kk,[t])) if False else None; continue
        ids=kk.split('+'); c=[t]
        x=' '.join(dict.fromkeys(ia[i][1] for i in ids if i in ia))
        if x: c.append(x)
        o=' '.join(old[i] for i in ids if old.get(i))
        if o and '#' not in o: c.append(o)
        seen={}
        for y in c: seen.setdefault(norm(y).replace(' ',''),y)
        if len(seen)>1 or '[?]' in t or '[...]' in t: C.append((kk,list(seen.values())))
    ca={i for kk in lb if '?' not in kk for i in kk.split('+')}
    for kk,t in la.items():
        if '?' not in kk and not set(kk.split('+'))&ca: C.append((kk,[t,'(no writing here, or already part of another line)']))
    H=[(kk,s) for kk,s in hb.items() if kk in ha and ha[kk]!=s]
    return C,H
def main():
    out=Path('c.jsonl'); done={json.loads(l)['key'] for l in out.open()} if out.exists() else set(); lock=threading.Lock(); P=Path('prompt.md').read_text()
    def one(k):
        C,H=cases(k)
        if not C and not H: return
        d=Path(tempfile.mkdtemp(prefix='sc-')).resolve(); names,_=tiles(k,d); rnd=random.Random(k); L=[]
        for kk,c in C: c=list(c); rnd.shuffle(c); L.append(f'line {kk}:\n'+'\n'.join(f'   ({"abcd"[i]}) {t}' for i,t in enumerate(c)))
        for kk,_ in H: L.append(f'entry beginning with line {kk}: open or struck (crossed through as a whole by long strokes)?')
        m=P+f"""

# The task

Do not transcribe the whole page. The opening is in {d}/overview.jpg (numbered baselines) and enlarged in {', '.join(str(d/x) for x in names)}. Open them all with the Read tool in one go. For the lines below, independent readers disagree, or one was unsure. Look at each of these lines in the detail images, compare the letters stroke by stroke with the same letters elsewhere on the page, and decide. None of the candidates need be right; one may be right in one word and another in the next. Differences in the marks for expansions do not matter, but your answer follows the conventions above.

{chr(10).join(L)}

# The answer

One row for each case, nothing else, no remarks:
12 | the whole text of the line as it should read   (for a line; "12 | -" if there is no writing or it belongs to another line)
E12 | open       (for an entry head: open or struck)"""
        j=None;t0=time.time()
        for _ in range(2):
            try:
                r=subprocess.run(['claude','-p','--model',MODEL,'--effort','high','--allowedTools','Read','--tools','Read','--strict-mcp-config','--setting-sources','','--no-session-persistence','--system-prompt','You transcribe historical manuscript pages.','--output-format','json'],input=m,capture_output=True,text=True,timeout=1200,cwd=d); j=json.loads(r.stdout)
                if not j.get('is_error'): break
            except Exception as e: print(k,'retry',type(e).__name__,flush=True)
        shutil.rmtree(d,ignore_errors=True)
        if not j or j.get('is_error') or MODEL not in j.get('modelUsage',{}): print(k,'FAIL',str((j or {}).get('result'))[:200],flush=True); return
        with lock,out.open('a') as f: f.write(json.dumps(dict(key=k,raw=j['result'],cases=C,heads=H,usd=j.get('total_cost_usd')),ensure_ascii=False)+'\n')
        print(k,len(C),'lines',len(H),'heads',round(time.time()-t0),'s',flush=True)
    K=[k for k in B if k in A and k not in done|SKIP]
    if len(sys.argv)>1: K=sys.argv[1:]
    with ThreadPoolExecutor(8) as ex: list(ex.map(one,K))
if __name__=='__main__': main()
