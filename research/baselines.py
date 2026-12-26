from paths import ROUNDS
from load import *;import collections as C,math,pickle
from sklearn.cluster import KMeans
import numpy as np
R=rounds()
def W(k,n):
    if not n:return 'n=0'
    p=k/n;z=1.96;d=1+z*z/n;c=(p+z*z/2/n)/d;h=z*math.sqrt(p*(1-p)/n+z*z/4/n/n)/d
    return f'{100*p:.1f}% [{100*(c-h):.1f}-{100*(c+h):.1f}] n={n}'
def rate(name,L): L=list(L);print(f'{name:52s}',W(sum(L),len(L)))
for r in R:
    r['ks']=sorted([k for k in r['kills'] if k[6]=='player-killed-player' and k[1] in r['pl'] and k[2] in r['pl'] and r['pl'][k[1]]['team']!=r['pl'][k[2]]['team']]);r['aw']=r['win']==r['A']
for m in {r['map'] for r in R}:
    P=[r for r in R if r['map']==m and r['plant'] and r['plant'][2]]
    if len(P)<50: continue
    X=np.array([r['plant'][2] for r in P]);k=3 if m in('haven','lotus') else 2
    km=KMeans(k,n_init=10,random_state=0).fit(X)
    for r,l,x in zip(P,km.labels_,X): r['site']=int(l)
    print(m,k,km.cluster_centers_.round(-2).tolist(),np.bincount(km.labels_).tolist(),'spread',round(math.sqrt(km.inertia_/len(X))))
fk=[r for r in R if r['ks']]
rate('win after first kill',(r['win']==r['pl'][r['ks'][0][1]]['team'] for r in fk))
rate(' ..attack got it',(r['aw'] for r in fk if r['pl'][r['ks'][0][1]]['team']==r['A']))
rate(' ..defence got it',(not r['aw'] for r in fk if r['pl'][r['ks'][0][1]]['team']==r['D']))
def traded(r,i,w=5):
    k=r['ks'][i];return any(q[2]==k[1] and 0<=q[0]-k[0]<=w for q in r['ks'][i+1:])
rate('first death traded within 5s',(traded(r,0) for r in fk))
rate(' win for FK team if NOT traded',(r['win']==r['pl'][r['ks'][0][1]]['team'] for r in fk if not traded(r,0)))
rate(' win for FK team if traded',(r['win']==r['pl'][r['ks'][0][1]]['team'] for r in fk if traded(r,0)))
rate('plant rate',(bool(r['plant']) for r in R)); rate('attack win | plant',(r['aw'] for r in R if r['plant'])); rate('attack win | no plant',(r['aw'] for r in R if not r['plant']))
st=C.defaultdict(list)
for r in R:
    if r['plant']:
        d={r['A']:0,r['D']:0}
        for k in r['kills']:
            if k[0]<=r['plant'][0] and k[2] in r['pl']: d[r['pl'][k[2]]['team']]+=1
        st[5-d[r['A']],5-d[r['D']]].append(r['aw'])
for k in [(5,5),(5,4),(4,5),(4,4),(5,3),(3,5),(4,3),(3,4),(3,3),(3,2),(2,3)]: rate(f' post-plant attack win {k[0]}v{k[1]}',st[k])
half=lambda n:n in(1,13)
rate('attack win pistol',(r['aw'] for r in R if half(r['rnd'])))
bg=C.defaultdict(dict)
for r in R:bg[r['gid']][r['rnd']]=r
rate('pistol winner wins next',(g[n]['win']==g[n+1]['win'] for g in bg.values() for n in(1,13) if n in g and n+1 in g))
def tl(r,t):return sum(p['lv'] for p in r['pl'].values() if p['team']==t)
def b(v):return 'eco' if v<10000 else 'half' if v<18000 else 'full'
ec=C.defaultdict(list)
for r in R:
    if half(r['rnd']):continue
    for t,o in((r['A'],r['D']),(r['D'],r['A'])): ec[b(tl(r,t)),b(tl(r,o))].append(r['win']==t)
for k in[('full','eco'),('full','half'),('half','eco')]:rate(f' {k[0]} vs {k[1]}',ec[k])
print('loadout quantiles',np.percentile([tl(r,t) for r in R for t in r['teams'] if not half(r['rnd'])],[5,10,25,50,75,90]))
for sd,k in(('attack','A'),('defence','D')):
    q=[r for r in R if b(tl(r,r['A']))=='full'==b(tl(r,r['D']))]
    op=lambda r,t:any('operator' in p['items'] for p in r['pl'].values() if p['team']==t)
    rate(f'full v full {sd}: OP held',(op(r,r[k]) for r in q));o='D' if k=='A' else 'A'
    rate(f'  win with OP (opp none)',(r['win']==r[k] for r in q if op(r,r[k]) and not op(r,r[o])));rate(f'  win, no OP either side',(r['win']==r[k] for r in q if not op(r,r[k]) and not op(r,r[o])))
# unused utility
un=[];tot=[]
for r in R:
    if half(r['rnd']): continue
    use=C.Counter((c[1],c[2]) for c in r['casts'] if c[0]>=0)
    ded={}
    for k in r['kills']: ded.setdefault(k[2],k[0])
    r['un']={};
    for p,t in ded.items():
        if p not in r['pl']:continue
        ab=r['pl'][p]['ab'];u=sum(max(0,(c or 0)-use[p,a]) for a,c in ab.items());r['un'][p]=u;un.append(u)
print('mean charges unspent at death',np.mean(un),'share dying with >=2',np.mean(np.array(un)>=2),len(un))
pickle.dump(R,open(ROUNDS,'wb'))
