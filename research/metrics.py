"""Per-round team measures shared by holdout.py and pooling.py."""
from paths import ROUNDS
import pickle,collections as C,numpy as np,math,datetime as D
R=pickle.load(open(ROUNDS,'rb'))
half=(1,13)
lv=lambda r,t:sum(p['lv'] for p in r['pl'].values() if p['team']==t)
nc=C.defaultdict(list)
for r in R:
    for s in 'AD': nc[r['map'],s].append(sum(1 for c in r['casts'] if 0<=c[0]<=20 and c[1] in r['pl'] and r['pl'][c[1]]['team']==r[s]))
med={k:np.median(v) for k,v in nc.items()}
def mets(r):
    o=[]
    gun=r['rnd'] not in half
    for s in 'AD':
        t=r[s];full=gun and lv(r,t)>=18000
        if s=='A' and 'site' in r:
            for k in range(3 if r['map'] in('haven','lotus') else 1): o.append((s,f'plant site choice',k,r['site']==k))
        if s=='A' and r['plant']: o.append((s,'fast plant (<=35s)',0,r['plant'][0]<=35))
        if full: o.append((s,'Operator held on full buy',0,any('operator' in p['items'] for p in r['pl'].values() if p['team']==t)))
        e=sum(1 for c in r['casts'] if 0<=c[0]<=20 and c[1] in r['pl'] and r['pl'][c[1]]['team']==t)
        o.append((s,'heavy early utility (20s)',0,e>med[r['map'],s]))
        if r['ks']:
            o.append((s,'takes first kill',0,r['pl'][r['ks'][0][1]]['team']==t))
            if s=='D':o.append((s,'first fight within 20s',0,r['ks'][0][0]<=20))
        o.append((s,'round win',0,r['win']==t))
    return [(r[a],a,b,c,d) for a,b,c,d in o]
S=C.defaultdict(list);dt={};ros=C.defaultdict(set)
for r in R:S[r['sid']].append(r);dt.setdefault(r['sid'],D.datetime.fromisoformat(r['date'].replace('Z','+00:00')))
for r in R:
    for p,q in r['pl'].items(): ros[r['sid'],q['team']].add(p)
order=sorted(S,key=lambda s:dt[s]);cut=order[len(order)//2]
