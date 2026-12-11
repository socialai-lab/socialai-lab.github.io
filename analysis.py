"""Descriptive blocked ITT contrasts and worst-case missing-outcome bounds.
Usage: python analysis.py private-export.zip --out report.json
No individual causal scores; no p-values or causal claims without verified assignment/protocol.
"""
import argparse,csv,io,json,zipfile,collections,statistics

def run(path):
 with zipfile.ZipFile(path) as z:
  def read(t):return list(csv.DictReader(io.StringIO(z.read(t+'.csv').decode())))
  rooms,members=read('rooms'),read('members');manifest=json.loads(z.read('manifest.json'))
 byroom=collections.defaultdict(list)
 for m in members:byroom[m['room_id']].append(m)
 # Each room allocated 4 slots (1 focal,3 peers). Empty slots are missing, not failures.
 details=[]
 for r in rooms:
  ms=byroom[r['id']];cell={}
  for role,n in [('all',4),('focal',1),('peer',3)]:
   vals=[int(m['completed']) for m in ms if (role=='all' or m['role']==role) and m['completed'] in ('0','1')]; cell[role]={'observed':len(vals),'slots':n,'low':sum(vals)/n,'high':(sum(vals)+n-len(vals))/n,'observed_rate':sum(vals)/len(vals) if vals else None}
  details.append({'room_id':r['id'],'block':r['block'],'arm':int(r['arm']),'interaction':int(r['interaction']),'phase':r['phase'],'members':len(ms),'completion':cell})
 # All allocated blocks included; bounds describe missing outcomes under [0,1].
 # If recruitment is post-assignment and unfilled slots lack defined participants, interpret as slot-level sensitivity, not participant ITT.
 grouped=collections.defaultdict(list)
 for d in details:grouped[d['block']].append(d)
 contrasts={}
 for role in ('all','focal','peer'):
  def estimate(weights):
   lows=[];highs=[]
   for b in grouped.values():
    if len(b)!=4 or len({(r['arm'],r['interaction']) for r in b})!=4:continue
    lo=hi=0
    for r in b:
     w=weights.get((r['arm'],r['interaction']),0);a=r['completion'][role];lo+=w*(a['low'] if w>=0 else a['high']);hi+=w*(a['high'] if w>=0 else a['low'])
    lows.append(lo);highs.append(hi)
   return {'blocks':len(lows),'lower':statistics.mean(lows) if lows else None,'upper':statistics.mean(highs) if highs else None}
  contrasts[role]={'language_effect_without_interaction':estimate({(1,0):1,(0,0):-1}),'language_effect_with_interaction':estimate({(1,1):1,(0,1):-1}),'interaction_contrast':estimate({(1,1):1,(0,1):-1,(1,0):-1,(0,0):1})}
 return {'demo':manifest.get('demo'),'outcome':'optional task completion: 1 submitted, 0 explicitly declined, otherwise missing','rooms':details,'contrasts':contrasts,'warnings':['Only causal under appropriate randomization, allocation concealment, recruitment, no cross-room spillovers and approved protocol.','Blocks, not repeated logs, are independent units; no sampling uncertainty estimates here.','Unfilled slots are sensitivity bounds over planned slots, not identified participant ITT.','Language versions differ in wording and target; do not claim isolated effect of pure subjectivity.','Do not publish pseudonymous room-level data.']}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('zip');p.add_argument('--out',default='analysis_report.json');a=p.parse_args();result=run(a.zip);open(a.out,'w').write(json.dumps(result,indent=2));print('Wrote',a.out)
