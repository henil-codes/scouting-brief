from paths import DATA_DIR, CACHE
import pickle,glob,csv
val={(r['series_id'],r['game_id']):r for r in csv.DictReader(open(DATA_DIR/'meta'/'games.csv',encoding='utf-8')) if r['title']=='val'}
ev={r['series_id']:r for r in csv.DictReader(open(DATA_DIR/'val'/'series.csv',encoding='utf-8'))}
def rounds():
    out=[]
    for f in sorted(CACHE.glob('*.pkl')):
        for r in pickle.load(open(f,'rb')):
            m=val.get((r['sid'],r['gid']))
            if not m or m['session_valid']!='True' or not r['win'] or len(r['pl'])!=10: continue
            r['date']=m['started_at'];r['event']=ev[r['sid']]['event']
            s={v[1]:k for k,v in r['teams'].items()}
            if set(s)!={'attacker','defender'}: continue
            r['A'],r['D']=s['attacker'],s['defender'];out.append(r)
    out.sort(key=lambda r:(r['date'],r['gid'],r['rnd']));return out
