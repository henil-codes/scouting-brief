from paths import DATA_DIR, ROUNDS
import pickle,collections as C,numpy as np,io,zstandard,orjson,os,datetime as D,math
R=pickle.load(open(ROUNDS,'rb'))
sup={};Q=C.Counter();ing=C.Counter()
for s in {r['sid'] for r in R}:
    f=DATA_DIR/'val-ability-supplements'/f'{s}.jsonl.zst'
    if not os.path.exists(f):continue
    for l in io.BufferedReader(zstandard.open(f,'rb')):
        x=orjson.loads(l);Q[x['quality']]+=1;ing[x['in_grid']]+=1
        if x['in_grid'] and x['quality']=='ok': sup[x['grid_event_id']]=x['interpolated']['position']
print(Q,ing)
d=[];miss=0;tot=0
S=C.defaultdict(list)
for r in R:
    S[r['sid']].append(r)
    for c in r['casts']:
        tot+=1;p=sup.get(c[4])
        if p is None: miss+=1
        elif c[3]: d.append(math.hypot(p['x']-c[3][0],p['y']-c[3][1]))
print('casts',tot,'no ok supplement',miss/tot,'GRID-vs-supp distance m median/p90',np.median(d)/100,np.percentile(d,90)/100)
order=sorted(S,key=lambda s:S[s][0]['date']);cut=len(order)//2
for (name,lo,hi) in (('first 20s',-0.01,20),('20s onward',20,200)):
  for cell in (1000,2000):
    lg=C.defaultdict(C.Counter);tm=C.defaultdict(C.Counter);rec=[]
    for i,s in enumerate(order):
        new=C.defaultdict(C.Counter)
        for r in S[s]:
            for c in r['casts']:
                p=sup.get(c[4])
                if p and lo<=c[0]<hi and c[1] in r['pl']:
                    q=r['pl'][c[1]];new[q['team'],r['map'],q['side'],q['agent'],c[2]][int(p['x']//cell),int(p['y']//cell)]+=1
        for k,v in new.items():
            L=lg[k[1:]];h=tm[k];n=sum(h.values());N=sum(L.values())
            if n>=10 and N-n>=200: rec.append((i>=cut,v,dict(L),N,dict(h),n))
        for k,v in new.items(): lg[k[1:]].update(v);tm[k].update(v)
    def sc(rs,K):
        b=t=a=0;top=[0,0,0,0]
        for _,v,L,N,h,n in rs:
            P={c:x/N for c,x in L.items()};nv=sum(v.values());T={c:x/n for c,x in h.items()}
            U={c:(h.get(c,0)+K*P.get(c,0))/(n+K) for c in P}
            for Z,i in((P,0),(T,1),(U,2)):
                sq=sum(z*z for z in Z.values());z=sum(m*(1-2*Z.get(c,0)) for c,m in v.items())+nv*sq
                if i==0:b+=z
                elif i==1:t+=z
                else:a+=z
            top[0]+=v[max(P,key=P.get)];top[1]+=v[max(T,key=T.get)];top[2]+=v[max(U,key=U.get)];top[3]+=nv
        return 100*(1-t/b),100*(1-a/b),[round(100*x/top[3],1) for x in top[:3]],top[3]
    tr=[x for x in rec if not x[0]];te=[x for x in rec if x[0]]
    K=max((3,5,10,20,40,80,160),key=lambda K:sc(tr,K)[1]);print(name,'cell m',cell/100,'K',K,'raw %.1f shrunk %.1f'%sc(te,K)[:2],'top-cell hit league/raw/shrunk',sc(te,K)[2:],'cases',len(te))
# stability: odd/even maps per team
X=C.defaultdict(lambda:C.defaultdict(list))
pp=C.defaultdict(list)
def al(r):
    d={r['A']:5,r['D']:5}
    for k in r['kills']:
        if k[0]<=r['plant'][0] and k[2] in r['pl']:d[r['pl'][k[2]]['team']]-=1
    return d[r['A']],d[r['D']]
for r in R:
    if r['plant']:r['al']=al(r);pp[r['al']].append(r['aw'])
pe={k:np.mean(v) for k,v in pp.items()}
gi={}
for r in R:
    for s in 'AD':
        t=r[s];key=lambda m:X[m][t]
        g=r['gid']
        gun=r['rnd'] not in(1,13)
        def add(m,v):X[m+' '+s][t].append((g,v))
        cs=[c for c in r['casts'] if c[1] in r['pl'] and r['pl'][c[1]]['team']==t]
        add('casts first 20s',sum(0<=c[0]<=20 for c in cs))
        if gun and 'un' in r:
            u=[v for p,v in r['un'].items() if r['pl'][p]['team']==t]
            if u:add('charges unspent at death',np.mean(u))
        if gun and sum(p['lv'] for p in r['pl'].values() if p['team']==t)>=18000:add('Operator on full buy',any('operator' in p['items'] for p in r['pl'].values() if p['team']==t))
        if r['ks']:
            k=r['ks'][0]
            add('time of first kill',min(k[0],100));add('first kill won',r['pl'][k[1]]['team']==t)
            if r['pl'][k[2]]['team']==t:add('first death traded 5s',any(q[2]==k[1] and q[0]-k[0]<=5 for q in r['ks'][1:]))
        if r['plant']:
            if s=='A':add('plant time',r['plant'][0])
            add('post-plant result vs expected',(r['win']==t)-(pe[r['al']] if s=='A' else 1-pe[r['al']]))
print('\nsplit-half (alternate maps) reliability, teams with >=12 maps')
for m,v in sorted(X.items()):
    a=[];b=[]
    for t,l in v.items():
        gs=list(dict.fromkeys(g for g,_ in l))
        if len(gs)<12:continue
        e=set(gs[::2]);x=[float(q) for g,q in l if g in e];y=[float(q) for g,q in l if g not in e]
        if len(x)>9 and len(y)>9:a.append(np.mean(x));b.append(np.mean(y))
    c=np.corrcoef(a,b)[0,1];print(f'{m:34s} r={c:.2f} teams={len(a)} mean={np.mean(a+b):.2f} between-team sd={np.std(a):.2f}')
