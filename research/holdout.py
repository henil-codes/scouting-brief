from metrics import *

league=C.defaultdict(lambda:[0,0]);team=C.defaultdict(list) # key-> [(sid,date,k,n)]
rec=[]
for s in order:
    new=C.defaultdict(lambda:[0,0])
    for r in S[s]:
        for t,a,b,c,d in mets(r): q=new[t,r['map'],a,b,c];q[0]+=d;q[1]+=1
    for (t,m,a,b,c),(k,n) in new.items():
        L=league[m,a,b,c];h=team[t,m,a,b,c]
        if L[1]>=100 and h:
            now=ros[s,t];ov=np.average([len(now&ros[x[0],t]) for x in h],weights=[x[3] for x in h]);age=np.average([(dt[s]-x[1]).days for x in h],weights=[x[3] for x in h])
            rec.append((a+' '+b,k,n,L[0]/L[1],sum(x[2] for x in h),sum(x[3] for x in h),ov,age,dt[s]>=dt[cut]))
    for (t,m,a,b,c),(k,n) in new.items():
        L=league[m,a,b,c];L[0]+=k;L[1]+=n;team[t,m,a,b,c].append((s,dt[s],k,n))
def brier(rs,f):return sum(k*(1-f(p,hk,hn))**2+(n-k)*f(p,hk,hn)**2 for _,k,n,p,hk,hn,*_ in rs)/sum(x[2] for x in rs)
def ev(rs,K):
    b=brier(rs,lambda p,k,n:p);r=brier(rs,lambda p,k,n:k/n);s=brier(rs,lambda p,k,n:(k+K*p)/(n+K));return 100*(1-r/b),100*(1-s/b)
Ks=[3,5,10,20,40,80,160,320,1000]
print('skill vs league baseline (+ = better). K fitted on first half, scored on second half')
KK={}
for name in sorted({x[0] for x in rec}):
    tr=[x for x in rec if x[0]==name and not x[8]];te=[x for x in rec if x[0]==name and x[8]]
    K=max(Ks,key=lambda K:ev(tr,K)[1]);KK[name]=K;r,s=ev(te,K);print(f'{name:32s} K={K:5d} raw {r:+6.1f}%  shrunk {s:+5.1f}%  rounds={sum(x[2] for x in te)}')
print('\nraw vs shrunk by history size, all non-win metrics, second half')
al=[x for x in rec if x[8] and 'win' not in x[0]]
def multi(rs):
    b=r=s=0
    for x in rs:
        _,k,n,p,hk,hn=x[:6];K=KK[x[0]]
        for q,i in((p,0),(hk/hn,1),((hk+K*p)/(hn+K),2)):
            v=k*(1-q)**2+(n-k)*q*q
            if i==0:b+=v
            elif i==1:r+=v
            else:s+=v
    return f'raw {100*(1-r/b):+.1f}% shrunk {100*(1-s/b):+.1f}%  cases={len(rs)}'
for lo,hi in((1,10),(10,20),(20,40),(40,80),(80,9999)):print(lo,hi,multi([x for x in al if lo<=x[5]<hi]))
print('roster overlap');
for lo,hi in((0,3.01),(3.01,4.5),(4.5,6)):print(lo,hi,multi([x for x in al if lo<=x[6]<hi and x[5]>=15]))
print('age days')
for lo,hi in((0,30),(30,90),(90,180),(180,999)):print(lo,hi,multi([x for x in al if lo<=x[7]<hi and x[5]>=15]))
# false alarms: tendencies >=15pts from league w n in 10..25
for lo,hi in((8,15),(15,30),(30,60)):
    q=[x for x in al if lo<=x[5]<hi and abs(x[4]/x[5]-x[3])>=.2 and x[2]>=8]
    if q: same=[np.sign(x[4]/x[5]-x[3])*(x[1]/x[2]-x[3]) for x in q];print('claimed gap>=20pts, n',lo,hi,'cases',len(q),'mean claimed',round(np.mean([abs(x[4]/x[5]-x[3]) for x in q]),3),'mean actual next',round(np.mean(same),3),'vanished/reversed',round(np.mean(np.array(same)<=0),3))
