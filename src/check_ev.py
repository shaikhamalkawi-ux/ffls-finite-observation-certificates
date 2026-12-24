"""Read-back check: all 52,352 identity and 18,987 cross-label pairs at lambda=1."""
import numpy as np
import pandas as pd
from ev_replay import ROOT,source,get_groups,SCALES,mat
from fractions import Fraction
from itertools import combinations
d,X=source(ROOT/'data'/'Session_data.xlsx')
rows=pd.read_csv(ROOT/'results'/'ev_weeks.csv')
counts={}
for target in ['identity','decision']:
  checks=0; coord=0
  for date,g in d.groupby('week'):
    ids=g.index.to_numpy();i,j=np.triu_indices(len(ids),1)
    if target=='decision':
      y=g['Controlled session (0=False, 1=True)'].to_numpy();m=y[i]!=y[j];i,j=i[m],j[m]
    if not len(i):continue
    lo=X[ids]-SCALES;hi=X[ids]+SCALES
    A=(hi[i]<lo[j])|(hi[j]<lo[i]) # independent interval endpoint test
    n=A.sum(axis=1);checks+=len(n);coord+=A.size
    for r in (1,2,3):
      u=rows[(rows.target==target)&(rows['lambda']=='1')&(rows.r==r)&(rows.week==str(date.date()))]
      assert len(u)==1 and u.pairs.item()==len(n)
      assert u.full_pairs_certified.item()==int((n>=r).sum())
      assert u.full_week_certified.item()==int((n>=r).all())
  counts[target]=(checks,coord)
print('Verified pair identities and direct interval coordinates:',counts)
assert counts=={'identity':(52352,261760),'decision':(18987,94935)}
