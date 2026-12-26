from metrics import *

lg=C.defaultdict(lambda:[0,0]);tm=C.defaultdict(lambda:[0,0]);al=C.defaultdict(lambda:[0.,0]);rec=[]
for i,s in enumerate(order):
    new=C.defaultdict(lambda:[0,0])
    for r in S[s]:
        for t,a,b,c,d in mets(r):
            q=new[t,r['map'],a,b,c];q[0]+=d;q[1]+=1
    snap=[]
    for k,(w,n) in new.items():
        L=lg[k[1:]]
        if L[1]>=100:
            p=L[0]/L[1];h=tm[k];g=al[k[0],k[2],k[3]] if k[3]!='plant site choice' else [0,0]
            if h[1]>0: rec.append((i>=len(order)//2,k[2]+' '+k[3],w,n,p,h[0],h[1],g[0],g[1]))
            snap.append((k,w-n*p,n))
    for k,v in new.items():
        for D_ in(lg[k[1:]],tm[k]):D_[0]+=v[0];D_[1]+=v[1]
    for k,x,n in snap:
        if k[3]!='plant site choice':g=al[k[0],k[2],k[3]];g[0]+=x;g[1]+=n
def sk(rs,K1,K2):
    b=s=0
    for _,_,w,n,p,h,m,g,G in rs:
        q=min(.99,max(.01,p+g/(G+K1)));q=(h+K2*q)/(m+K2);b+=w*(1-p)**2+(n-w)*p*p;s+=w*(1-q)**2+(n-w)*q*q
    return 100*(1-s/b)
Ks=[5,10,20,40,80,160,320,1000]
for m in sorted({x[1] for x in rec}):
    tr=[x for x in rec if x[1]==m and not x[0]];te=[x for x in rec if x[1]==m and x[0]]
    K=max(((a,b) for a in Ks for b in Ks),key=lambda k:sk(tr,*k));print(f'{m:32s} pooled+map K={K} {sk(te,*K):+.1f}%  map only {max((sk(te,1e9,k) for k in Ks)):+.1f}% (best case)')
n=C.Counter()
for r in R:
    for z in 'AD':n[r[z],r['map'],z]+=1
v=list(n.values());print('rounds per team-map-side: median',np.median(v),'p75',np.percentile(v,75),'share<30',np.mean(np.array(v)<30))
print('C9 GC',{k[1:]:x for k,x in n.items() if k[0]=='3429'})
