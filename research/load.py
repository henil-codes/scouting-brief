from paths import DATA_DIR, CACHE
import pickle,glob,csv,collections as C
val={(r['series_id'],r['game_id']):r for r in csv.DictReader(open(DATA_DIR/'meta'/'games.csv',encoding='utf-8')) if r['title']=='val'}
ev={r['series_id']:r for r in csv.DictReader(open(DATA_DIR/'val'/'series.csv',encoding='utf-8'))}
# Bench players appear in the round state too, so a round can list 11 or 12 people.
active={(r['series_id'],r['game_id'],r['player_id']) for r in csv.DictReader(open(DATA_DIR/'meta'/'rosters.csv',encoding='utf-8')) if r['title']=='val' and r['participation_status']=='active'}
def rounds():
    out=[]
    for f in sorted(CACHE.glob('*.pkl')):
        for r in pickle.load(open(f,'rb')):
            m=val.get((r['sid'],r['gid']))
            if not m or m['session_valid']!='True' or not r['win']: continue
            r['pl']={p:q for p,q in r['pl'].items() if (r['sid'],r['gid'],p) in active}
            if len(r['pl'])!=10: continue
            r['date']=m['started_at'];r['event']=ev[r['sid']]['event']
            s={v[1]:k for k,v in r['teams'].items()}
            if set(s)!={'attacker','defender'}: continue
            r['A'],r['D']=s['attacker'],s['defender'];out.append(r)
    out.sort(key=lambda r:(r['date'],r['gid'],r['rnd']))
    # Void rounds (no winner) use up a number in the feed, so renumber; the feed's own
    # number stays in 'feed_rnd'. Pistol rounds are the first round and the first one
    # after the sides swap. That is not always round 13.
    n=C.Counter();first={};swapped=set()
    for r in out:
        g=r['sid'],r['gid'];n[g]+=1;r['feed_rnd'],r['rnd']=r['rnd'],n[g]
        swap=g not in swapped and first.setdefault(g,r['A'])!=r['A']
        if swap: swapped.add(g)
        r['pistol']=n[g]==1 or swap
    return out
