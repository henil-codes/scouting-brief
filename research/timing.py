"""Hold-out test for habits measured as numbers: can we predict a team's average
first-kill time and plant time in its next match from earlier matches only?

Three guesses are compared for each team, map and side:
  league   the league average so far on that map and side
  raw      the team's own past average
  blended  the two mixed, leaning on the league when the team has few rounds.
           'map' uses this map only; 'all maps' also uses the team's usual gap elsewhere.
K (how hard small samples are pulled to the league) is chosen on the first half of
matches and scored on the second. Early ability use is included as a yardstick.

Scores: 'per round' is the error on single rounds, comparable with holdout.py.
'match average' is the error on the team's average in that match. It looks better
because averaging removes round-to-round luck, so compare it only with itself.
"""
from metrics import *

def nums(r):
    o=[]
    for s in 'AD':
        t=r[s]
        o.append((t,s,'early abilities (count, 20s)',float(sum(1 for c in r['casts'] if 0<=c[0]<=20 and c[1] in r['pl'] and r['pl'][c[1]]['team']==t))))
        if r['ks']: o.append((t,s,'first kill time (s)',min(r['ks'][0][0],100.)))
    if r['plant']: o.append((r['A'],'A','plant time (s)',r['plant'][0]))
    return o
def collect(order,S,nums=nums):
    """One row per team, map, side, measure and match, using only matches before it."""
    lg=C.defaultdict(lambda:[0.,0]);tm=C.defaultdict(lambda:[0.,0]);al=C.defaultdict(lambda:[0.,0]);rec=[]
    for i,s in enumerate(order):
        new=C.defaultdict(list)
        for r in S[s]:
            for t,a,b,v in nums(r): new[t,r['map'],a,b].append(v)
        snap=[]
        for k,v in new.items():
            L=lg[k[1:]];h=tm[k];g=al[k[0],k[2],k[3]];n=len(v)
            if L[1]>=100:
                p=L[0]/L[1]
                if h[1]: rec.append((i>=len(order)//2,k[2]+' '+k[3],n,sum(v)/n,sum(x*x for x in v),p,h[0]/h[1],h[1],g[0],g[1],s))
                snap.append((k,sum(v)-n*p,n))
        for k,v in new.items():
            for q in(lg[k[1:]],tm[k]): q[0]+=sum(v);q[1]+=len(v)
        for k,x,n in snap: g=al[k[0],k[2],k[3]];g[0]+=x;g[1]+=n
    return rec
def cols(rs):
    return [np.array(c,float) for c in list(zip(*rs))[2:10]]
def guess(c,K1,K2):
    n,m,ss,p,h,hn,g,G=c
    q=p+g/(G+K1);return (h*hn+K2*q)/(hn+K2)
def err(c,q):
    """Squared error on single rounds, and on the match average, per row."""
    n,m,ss=c[:3];return ss-2*q*n*m+n*q*q,n*(m-q)**2
Ks=[3,5,10,20,40,80,160,320,1000];OFF=1e12
def main():
    rec=collect(order,S);rng=np.random.default_rng(0)
    print('gain over the league average (+ = better), second half of matches')
    for name in sorted({x[1] for x in rec}):
        tr=cols([x for x in rec if x[1]==name and not x[0]]);rows=[x for x in rec if x[1]==name and x[0]];te=cols(rows)
        fit=lambda K1s:min(((a,b) for a in K1s for b in Ks),key=lambda k:err(tr,guess(tr,*k))[0].sum())
        k1=fit([OFF]);k2=fit(Ks)
        G={'raw':te[4],'map':guess(te,*k1),'all maps':guess(te,*k2)};base=err(te,te[3]);n=te[0]
        # Uncertainty: resample whole matches, since rounds within one are related.
        ids={s:i for i,s in enumerate(sorted({x[10] for x in rows}))};ix=np.array([ids[x[10]] for x in rows])
        W=rng.multinomial(len(ids),np.ones(len(ids))/len(ids),1000)
        sums=lambda e:np.bincount(ix,e,len(ids))
        print(f"\n{name}  rounds={int(n.sum())} team-map cases={len(n)}  K map={k1[1]} all maps={k2}")
        print(f"  typical miss on match average, league: {np.average(abs(te[1]-te[3]),weights=n):.2f}")
        for l,q in G.items():
            e=err(te,q);o=[]
            for b,x in zip(base,e):
                sb,sx=sums(b),sums(x);lo,hi=np.percentile(100*(1-(W@sx)/(W@sb)),[2.5,97.5])
                o.append(f'{100*(1-x.sum()/b.sum()):+5.1f}% [{lo:+.1f}, {hi:+.1f}]')
            print(f"  {l:9s} per round {o[0]:24s} match average {o[1]:26s} typical miss {np.average(abs(te[1]-q),weights=n):.2f}")
if __name__=='__main__': main()
