from paths import DATA_DIR, CACHE
import io,zstandard,orjson,pickle,glob,os,sys,datetime as D
from multiprocessing import Pool
W=[b'"player-killed-player"',b'"player-used-ability"',b'"team-won-round"',b'"team-!won-round"',b'"grid-ended-feed"',b'"player-completed-plantBomb"',b'"player-completed-defuseBomb"',b'"player-completed-explodeBomb"',b'"round-ended-freezetime"',b'"series-!started-game"',b'"grid-started-feed"',b'selfkilled-player"',b'teamkilled-player"',b'"player-pickedUp-item"']
ts=lambda s:D.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
def pos(st):
    p=(st.get('game') or {}).get('position'); return (p['x'],p['y']) if p else None
def seq(x):
    """(game id, round number) that an event belongs to, from its own state."""
    g=((x.get('seriesState')or{}).get('games')or[{}])[-1];s=(g.get('segments')or[{}])[-1]
    return g.get('id'),s.get('sequenceNumber')
def run(p):
    sid=os.path.basename(p).split('_')[1]; o=CACHE/f'{sid}.pkl'
    if os.path.exists(o): return sid,0,None
    R={};cur=None;drop=set();sess=0;err=0;n=0;ended=False;wins={}
    try:
      for l in io.BufferedReader(zstandard.open(p,'rb'),1<<22):
        n+=len(l)
        if not any(w in l for w in W): continue
        e=orjson.loads(l);t=ts(e['occurredAt'])
        for x in e['events']:
            ty=x['type']
            if ty=='grid-started-feed': sess+=1;cur=None;ended=False;wins={}
            elif ty=='grid-ended-feed': ended=True
            elif ty=='series-!started-game': drop.add(x['target']['id'])
            elif ty=='round-ended-freezetime':
                g=x['seriesState']['games'][-1];s=g['segments'][-1]
                pl={}
                for tm in g['teams']:
                    for q in tm['players']:
                        pl[q['id']]=dict(team=tm['id'],side=tm['side'],name=q['name'],agent=(q.get('character')or{}).get('id'),lv=q.get('loadoutValue',0),money=q.get('money',0),armor=q.get('currentArmor',0),items=[i['id'] for i in (q.get('inventory')or{}).get('items',[])],ab={a['id']:a.get('charges') for a in q.get('abilities',[])},ult=q.get('ultimatePoints'),pos=(q['position']['x'],q['position']['y']) if q.get('position') else None)
                cur=dict(sid=sid,sess=sess,gid=g['id'],map=g['map']['name'],patch=(g.get('titleVersion')or{}).get('name'),rnd=s['sequenceNumber'],t0=t,pl=pl,teams={tm['id']:(tm['name'],tm['side'],tm['score']) for tm in g['teams']},kills=[],casts=[],pick=[],plant=None,defuse=None,boom=None,win=None,wt=None)
                R[(sess,g['id'],s['sequenceNumber'])]=cur
                # A round awarded without play is won before its freeze time ends.
                cur['win'],cur['wt']=wins.get((g['id'],s['sequenceNumber']),(None,None))
            elif ty in('team-won-round','team-!won-round'):
                k=seq(x)
                if None in k: raise ValueError(f'{ty} without a round number')
                w=(x['actor']['id'],(x['actor']['state'].get('round')or{}).get('winType')) if ty=='team-won-round' else (None,None)
                wins[k]=w;r=R.get((sess,*k))
                if r: r['win'],r['wt']=w
            elif cur is None: continue
            elif ty.endswith('killed-player'):
                a,b=x['actor'],x['target'];wk=(a.get('stateDelta',{}).get('round')or{}).get('weaponKills')or{}
                cur['kills'].append((t-cur['t0'],a['id'],b['id'],pos(a.get('state',{})),pos(b['state']),next(iter(wk),None),ty))
            elif ty=='player-used-ability':
                cur['casts'].append((t-cur['t0'],x['actor']['id'],x['target']['id'],pos(x['actor']['state']),x['id']))
            elif ty=='player-pickedUp-item': cur['pick'].append((t-cur['t0'],x['actor']['id'],x['target']['id']))
            elif ty=='player-completed-plantBomb': cur['plant']=(t-cur['t0'],x['actor']['id'],pos(x['actor']['state']))
            elif ty=='player-completed-defuseBomb': cur['defuse']=t-cur['t0']
            elif ty=='player-completed-explodeBomb': cur['boom']=t-cur['t0']
      if not ended: raise ValueError('feed stops before grid-ended-feed (truncated file?)')
    except Exception as ex: return sid,n,repr(ex)  # nothing saved, so the next run retries it
    tmp=o.with_suffix('.tmp')
    with open(tmp,'wb') as f: pickle.dump([r for k,r in R.items() if r['gid'] not in drop],f)
    os.replace(tmp,o)
    return sid,n,None
if __name__=='__main__':
    fs=sorted(glob.glob(str(DATA_DIR/'val'/'events_*')),key=os.path.getsize,reverse=True)
    if len(sys.argv)>1: fs=fs[:int(sys.argv[1])]
    import time;T=time.time();tot=0;failed=[]
    with Pool(os.cpu_count()) as P:
        for i,(s,n,e) in enumerate(P.imap_unordered(run,fs)):
            tot+=n
            if e: failed.append(s);print('FAILED',s,e,flush=True)
            if i%100==0: print(i,round(tot/1e9,1),'GB',round(time.time()-T),'s',flush=True)
    print('done',tot/1e9,time.time()-T)
    if failed: raise SystemExit(f'{len(failed)} file(s) failed and were not saved: {", ".join(sorted(failed))}. Run again to retry them.')
