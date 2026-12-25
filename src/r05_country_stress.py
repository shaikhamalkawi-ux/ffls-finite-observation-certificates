"""Frozen leave-country-out absolute-W stress test, not normalized transfer.
No target outcomes used in fit or normalization. File/device labels and resistance regimes differ.
"""
from r05_external import read_optimal,transfer,ROOT,csvfile
from collections import Counter
from statistics import median
def main():
    opt,*_=read_optimal();out=[]
    for train,test in [('Spain','Finland'),('Finland','Spain')]:
        g=[sum((v['groups'][i] for v in opt.values() if v['country']==train),[]) for i in range(2)]
        for key,v in opt.items():
            if v['country']!=test:continue
            for row in transfer(g,sum(v['groups'],[])):
                out.append({'train_country':train,'test_country':test,'test_file':key,'module_label':v['module'],'training_n':sum(map(len,g)),**row})
    csvfile(ROOT/'results'/'r05_country_stress.csv',out)
    for (train,test) in [('Spain','Finland'),('Finland','Spain')]:
        for model in ['modal','ols','minimax_free','minimax_nonnegative']:
            rr=[r for r in out if r['train_country']==train and r['model']==model]
            print(train,test,model,len(rr),sum(r['n'] for r in rr),'file median MAE',median(r['mae'] for r in rr),'range',min(r['mae'] for r in rr),max(r['mae'] for r in rr),'negative',sum(r['negative_predictions'] for r in rr),flush=True)
if __name__=='__main__':main()
