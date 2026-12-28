import json,re,sys,unicodedata
O={r['key']:r for r in map(json.loads,open('old.jsonl'))}
def rows(raw):
    side=None;ent=None
    for l in raw.splitlines():
        l=l.strip()
        if m:=re.match(r'=== (left|right) \|?\s*(.*)',l): side=m[1]; yield ('side',side,m[2]); continue
        if m:=re.match(r'--- (\w+)',l): yield ('entry',m[1],None); continue
        if m:=re.match(r'([\d+?]+)\s*\|\s?(.*)',l): yield ('line',m[1],m[2])
        elif l: yield ('odd',l,None)
def norm(s,strict=False):
    s=re.sub(r'\^|~~|\[\?\]','',s).replace('(','').replace(')','').strip()
    if strict: return s
    s=unicodedata.normalize('NFKD',s.lower()); s=''.join(c for c in s if not unicodedata.combining(c)); s=s.replace('ß','s').replace('j','i').replace('y','i').replace('v','u')
    return re.sub(r'[^a-z0-9ɉ ]','',s)
def lev(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]
if __name__=='__main__':
    T=[0,0,0,0]
    for r in map(json.loads,open(sys.argv[1])):
        old=O[r['key']]['lines']
        if not any(l['t'].strip() for l in old): continue
        e=n=es=0
        for t,a,b in rows(r['raw']):
            if t!='line' or '?' in a: 
                if '-v' in sys.argv: print('      ',t,a,b or '')
                continue
            ids=[int(x) for x in a.split('+')]; 
            if any(i>len(old) for i in ids): continue
            o=' '.join(old[i-1]['t'] for i in ids)
            if not o.strip(): continue
            d=lev(norm(o),norm(b)); e+=d; n+=len(norm(o)); es+=lev(norm(o,1),norm(b,1))
            if '-v' in sys.argv and d: print(a,'ALT',o,'\n    NEU',b)
        T[0]+=e;T[1]+=n;T[2]+=es
        print(r['key'],f'{e/max(n,1):.3f} locker {es/max(n,1):.3f} streng',n)
    print('gesamt',round(T[0]/T[1],4),round(T[2]/T[1],4),T[1])
