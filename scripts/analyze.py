"""Descriptive, block/room-level ITT contrasts; no fabricated individual effects."""
import json,sys,statistics as st

def analyze(files):
    cells={};seen=set()
    for f in files:
        d=json.load(open(f));rooms={r['id']:r for r in d['rooms']}
        for rid,r in rooms.items():
            if rid in seen:continue
            seen.add(rid); k=(r['study'],r['topology'],bool(r['treatment']))
            for role in ('all','focal','peer'):
                ms=[m for m in d['members'] if m['room']==rid and (role=='all' or (m['slot']==0 if role=='focal' else m['slot'] is not None and m['slot']!=0))]
                expected={'all':4,'focal':1,'peer':3}[role]
                for outcome in ('final','optional'):
                    vals=[]
                    for m in ms:
                        v=m[outcome]
                        if v is None:continue
                        vals.append(float(v) if outcome=='optional' else float(v['choice']=='B') if r['study']=='hybrid' else v['score']/100)
                    # Empty/unfilled rooms kept as unknown, not zero observations.
                    cells.setdefault(k+(role,outcome),[]).append((sum(vals)/len(vals) if vals else None,sum(vals)/expected,(sum(vals)+expected-len(vals))/expected,len(vals),expected))
    summary={}
    for k,rows in cells.items():
        available=[a[0] for a in rows if a[0] is not None];summary[k]={'rooms':len(rows),'observed':sum(a[3] for a in rows),'planned':sum(a[4] for a in rows),'observed_room_mean':st.mean(available) if available else None,'lower':st.mean(a[1] for a in rows),'upper':st.mean(a[2] for a in rows)}
    effects={}
    for k,b in summary.items():
        if k[2]:continue
        a=summary.get(k[:2]+(True,)+k[3:]);
        if a:effects['/'.join(map(str,k[:2]+k[3:]))]={'lower':a['lower']-b['upper'],'upper':a['upper']-b['lower'],'observed_difference':None if None in (a['observed_room_mean'],b['observed_room_mean']) else a['observed_room_mean']-b['observed_room_mean']}
    return {'note':'Unit = randomized room; bounds include unfilled planned slots, descriptive only. No confidence intervals or identified mediation. Requires prespecified allocation and ethics.','cells':{'/'.join(map(str,k)):v for k,v in summary.items()},'contrasts':effects}
if __name__=='__main__': print(json.dumps(analyze(sys.argv[1:]),indent=2))
