"""V4 blocked randomized intention-to-treat summaries. Usage: python analysis_v4.py export.zip.
No individual edge weights; missing/unfilled slots retained in bounds, not imputed as observed zeros.
"""
import csv, io, json, math, sys, zipfile, statistics as st
from collections import defaultdict

def analyze(path):
 with zipfile.ZipFile(path) as z:
  data=lambda n:list(csv.DictReader(io.StringIO(z.read(n+'.csv').decode('utf-8'))))
  rooms,members=data('v4_rooms'),data('v4_members');manifest=json.loads(z.read('manifest.json'))
 by=defaultdict(list)
 for m in members:by[m['room_id']].append(m)
 outcomes={}
 for role in ['all','focal','peers']:
  expected={'all':4,'focal':1,'peers':3}[role]
  for metric in ['final_accuracy','first_accuracy','optional_completion','confidence_brier']:
   cells=defaultdict(list);block=defaultdict(dict)
   for r in rooms:
    vals=[]
    for m in by[r['id']]:
     if role=='focal' and m['slot']!='0':continue
     if role=='peers' and m['slot'] not in ['1','2','3']:continue
     if metric=='optional_completion':v=float(m['completed']) if m['completed'] in ['0','1'] else None
     else:
      s=m['first' if metric=='first_accuracy' else 'final'];d=json.loads(s) if s else None
      v=None if d is None else ((d['confidence']/100 - int(d['choice']==manifest['correct_answer']))**2 if metric=='confidence_brier' else float(d['choice']==manifest['correct_answer']))
     if v is not None:vals.append(v)
    n=len(vals);lo=sum(vals)/expected;hi=(sum(vals)+expected-n)/expected
    cell=(int(r['ai']),r['topology']);rec={'lo':lo,'hi':hi,'complete':n==expected,'observed':n,'expected':expected,'mean':sum(vals)/n if n else None};cells[cell].append(rec);block[r['block']][cell]=rec
   keys=[(0,'chain'),(0,'complete'),(1,'chain'),(1,'complete')]
   summary={str(k):{'rooms':len(cells[k]),'observed_slots':sum(x['observed'] for x in cells[k]),'assigned_slots':sum(x['expected'] for x in cells[k]),'lower':st.mean(x['lo'] for x in cells[k]) if cells[k] else None,'upper':st.mean(x['hi'] for x in cells[k]) if cells[k] else None} for k in keys}
   contrasts={}
   for name,coeff in [('AI_chain',[-1,0,1,0]),('AI_complete',[0,-1,0,1]),('AI_x_topology',[1,-1,-1,1]),('AI_average',[-.5,-.5,.5,.5])]:
    bounds=[];points=[]
    for b in block.values():
     if not all(k in b for k in keys):continue
     lower=sum(w*(b[k]['lo'] if w>=0 else b[k]['hi']) for w,k in zip(coeff,keys));upper=sum(w*(b[k]['hi'] if w>=0 else b[k]['lo']) for w,k in zip(coeff,keys));bounds.append((lower,upper))
     if all(b[k]['complete'] for w,k in zip(coeff,keys) if w):points.append(sum(w*b[k]['lo'] for w,k in zip(coeff,keys)))
    contrasts[name]={'blocks':len(bounds),'complete_blocks_for_contrast':len(points),'worst_case_lower':st.mean(x[0] for x in bounds) if bounds else None,'worst_case_upper':st.mean(x[1] for x in bounds) if bounds else None,'complete_block_descriptive_mean':st.mean(points) if points else None,'complete_block_descriptive_se':st.stdev(points)/math.sqrt(len(points)) if len(points)>1 else None}
   outcomes[role+'/'+metric]={'cells':summary,'contrasts':contrasts}
 return {'demo':manifest['demo'],'notes':'Assignment-level room/block contrasts, worst-case bounds on 0–1 outcomes, descriptive complete-block SE is not an inferential guarantee under missingness. No claims on individual edges, mediation, or live LLM behavior. Lower Brier is better. Unfilled slots treated as planned missing slots, not recruited subjects.','outcomes':outcomes}
if __name__=='__main__':print(json.dumps(analyze(sys.argv[1]),indent=2))
