"""read.py KEYFILE OUT.jsonl [-j N] [--effort E]: Opus 5.6 reads each opening through Claude Code. Resumable.
The transcription of 2019 is never shown to the reader; only its line finder's numbers are."""
import argparse,json,math,shutil,subprocess,tempfile,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
MODEL='claude-opus-5-6'; F=lambda s: ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',int(s))
OLD={r['key']:r for r in map(json.loads,open('old.jsonl'))}
def lines(k):
    L=[]
    for i,l in enumerate(OLD[k]['lines'],1):
        b=[[int(float(a)) for a in p.split(',')] for p in l['b'].split()]
        if len(b)>=2: L.append((i,b))
    return L
def tiles(k,d):
    im=Image.open(f'img/{k}.jpg').convert('RGB'); W,H=im.size; L=lines(k); n=0
    ov=im.copy(); dr=ImageDraw.Draw(ov)
    for i,b in L:
        dr.line([tuple(p) for p in b],fill=[(220,0,0),(0,90,220)][i%2],width=3); dr.text((max(0,b[0][0]-62),b[0][1]-40),str(i),fill=(0,140,0),font=F(38))
    ov.thumbnail((1900,1900)); ov.save(d/'overview.jpg',quality=88)
    xs=[p[0] for _,b in L for p in b] or [250,W-250]; ys=[p[1] for _,b in L for p in b] or [400,H-300]
    x0,x1=max(0,min(xs)-130),min(W,max(xs)+130); y0,y1=max(0,min(ys)-190),min(H,max(ys)+190)
    if len(L)<12: x0,x1,y0,y1=150,W-60,250,H-150
    s=1.25; ny=max(1,math.ceil((y1-y0)*s/1350)); names=[]; ox=(x1-x0)*.05
    for r in range(ny):
        for c in (0,1):
            a0=max(0,int(x0+(x1-x0)*c/2-ox)); a1=min(W,int(x0+(x1-x0)*(c+1)/2+ox)); b0=max(0,int(y0+(y1-y0)*r/ny-110)); b1=min(H,int(y0+(y1-y0)*(r+1)/ny+110))
            t=im.crop((a0,b0,a1,b1)); t=t.resize((round(t.width*s),round(t.height*s)),Image.LANCZOS); q=Image.new('RGB',(t.width+60,t.height),'white'); q.paste(t,(60,0)); dq=ImageDraw.Draw(q)
            for i,b in L:
                x,y=(b[0][0]-a0)*s,(b[0][1]-b0)*s
                if -40<x<t.width-60 and 10<y<t.height: dq.text((max(4,60+x-46),y-30),str(i),fill=(0,140,0),font=F(24))
            nm=f'detail_{"left" if c==0 else "right"}_{r+1}.jpg'; q.save(d/nm,quality=91); names.append(nm)
    return names,len(L)
def message(d,names,n):
    return f"""

# The opening

{d}/overview.jpg shows the whole photograph; a line finder has drawn {n} numbered baselines on it (green numbers at the start of each line). The enlarged details are {', '.join(str(d/x) for x in names)}: the left and the right half, from top to bottom, overlapping. The green numbers in them are the same line numbers. Open the overview and every detail with the Read tool, all in one go, and transcribe from the details.

# The answer

Only the following, no remarks:

=== left | folio        (the folio number the writer put at the head of the page, if there is one; otherwise nothing after the bar)
--- open                (head of each entry: "open", or "struck" if the entry as a whole is crossed through by long strokes, or "index" for the alphabetical list of names, or "blank" is never used)
12 | text of the line with number 12
7+8 | when the numbers 7 and 8 mark parts of one written line: its whole text once
? | text of a written line that has no number
--- struck
...
=== right | 6
...

The folio number itself is not repeated as a line. Lines of one page in the order in which they are to be read. A number without writing is left out; the line finder errs, the text decides. If one side has no writing, give its === row alone. If neither has, answer only: LEER"""
def main():
    a=argparse.ArgumentParser(); a.add_argument('keys'); a.add_argument('out'); a.add_argument('-j',type=int,default=6); a.add_argument('--effort',default='medium'); a.add_argument('--keep'); a=a.parse_args()
    P=Path('prompt.md').read_text(); out=Path(a.out); done={json.loads(l)['key'] for l in out.open()} if out.exists() else set(); lock=threading.Lock(); fails=[0]
    def one(k):
        if fails[0]>=5: return
        d=Path(tempfile.mkdtemp(prefix='sb-')).resolve()
        try:
            names,n=tiles(k,d); t0=time.time(); j=None
            if a.keep: shutil.copytree(d,Path(a.keep)/k,dirs_exist_ok=True)
            for _ in range(2):
                try:
                    r=subprocess.run(['claude','-p','--model',MODEL,'--effort',a.effort,'--allowedTools','Read','--tools','Read','--strict-mcp-config','--setting-sources','','--no-session-persistence','--system-prompt','You transcribe historical manuscript pages.','--output-format','json'],input=P+message(d,names,n),capture_output=True,text=True,timeout=1200,cwd=d); j=json.loads(r.stdout)
                    if not j.get('is_error'): break
                except Exception as e: print(k,'retry',type(e).__name__,flush=True)
            if not j or j.get('is_error') or MODEL not in j.get('modelUsage',{}):
                fails[0]+=1; print(k,'FAIL',str((j or {}).get('result'))[:200],flush=True); return
            fails[0]=0
            with lock,out.open('a') as f: f.write(json.dumps(dict(key=k,raw=j['result'],nlines=n,effort=a.effort,s=round(time.time()-t0),usd=j.get('total_cost_usd')),ensure_ascii=False)+'\n')
            print(k,n,'lines',len(j['result']),'chars',round(time.time()-t0),'s',round(j.get('total_cost_usd') or 0,3),flush=True)
        except Exception as e: print(k,'ERR',type(e).__name__,str(e)[:200],flush=True)
        finally: shutil.rmtree(d,ignore_errors=True)
    with ThreadPoolExecutor(a.j) as ex: list(ex.map(one,[k for k in Path(a.keys).read_text().split() if k not in done]))
if __name__=='__main__': main()
