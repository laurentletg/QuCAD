"""Analyze trusted FDA QuCAD stats.p output. Requires pandas, numpy, matplotlib."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def analyze(path, out):
    # Pickle can execute code: only open files from trusted sources.
    stats = pd.read_pickle(path)
    df = stats['wpatients'].copy()
    cols = ['fifo','preresume','delta','is_diseased','is_positive','is_interrupting','trial_id','patient_id']
    assert not df[cols].isna().any().any(), 'Missing values'
    assert not df.duplicated(['trial_id','patient_id']).any(), 'Duplicate case IDs'
    assert np.allclose(df.delta, df.preresume-df.fifo), 'Unexpected delta definition'
    for c in ['is_diseased','is_positive','is_interrupting']:
        assert pd.api.types.is_bool_dtype(df[c]), f'{c} must be Boolean'
    d = df.is_diseased
    p = df.is_positive
    eligible = ~df.is_interrupting
    df['is_tp'] = eligible & d & p
    df['is_tn'] = eligible & ~d & ~p
    df['is_fp'] = eligible & ~d & p
    df['is_fn'] = eligible & d & ~p
    df['group'] = np.select([df.is_tp,df.is_fn,df.is_fp,df.is_tn], ['TP','FN','FP','TN'], default='Interrupting')
    assert df[['is_tp','is_fn','is_fp','is_tn']].sum(axis=1).eq(eligible.astype(int)).all()
    def summarize(x):
        return pd.Series({'n':len(x),'mean_fifo':x.fifo.mean(),'mean_ai':x.preresume.mean(),
            'median_fifo':x.fifo.median(),'median_ai':x.preresume.median(),
            'p95_fifo':x.fifo.quantile(.95),'p95_ai':x.preresume.quantile(.95),
            'mean_delta':x.delta.mean(),'median_delta':x.delta.median(),
            'p05_delta':x.delta.quantile(.05),'p95_delta':x.delta.quantile(.95),
            'pct_delayed':100*(x.delta>1e-8).mean(),
            'pct_delay_gt15':100*(x.delta>15).mean(),'pct_delay_gt30':100*(x.delta>30).mean()})
    groups = {g:df[df.group.eq(g)] for g in ['TP','FN','FP','TN','Interrupting']}
    groups.update({'Diseased':df[eligible & d], 'Non-diseased':df[eligible & ~d], 'All':df})
    summary = pd.DataFrame({g:summarize(x) for g,x in groups.items() if len(x)}).T
    tp,fn,fp,tn = (len(groups[g]) for g in ['TP','FN','FP','TN'])
    def ratio(a,b): return a/b if b else np.nan
    burden = pd.Series({'sensitivity':ratio(tp,tp+fn),'specificity':ratio(tn,tn+fp),
        'ppv':ratio(tp,tp+fp),'npv':ratio(tn,tn+fn), 'fp_per_100_eligible':100*ratio(fp,tp+fn+fp+tn),
        'fp_fraction_of_flags':ratio(fp,tp+fp),'fp_per_tp':ratio(fp,tp)})
    trial = pd.DataFrame([{'trial_id':t,'group':g,**summarize(x).to_dict()} for (t,g),x in df.groupby(['trial_id','group'])])
    out.mkdir(parents=True,exist_ok=True)
    df.to_csv(out/'patients.csv',index=False)
    summary.to_csv(out/'summary.csv')
    burden.to_csv(out/'classification_metrics.csv',header=['value'])
    trial.to_csv(out/'trial_summary.csv',index=False)
    print('Parameters:',stats['params'])
    print(summary.round(2).to_string()); print(burden.round(4))
    plot = summary.reindex(['TP','FN','FP','TN'])[['mean_fifo','mean_ai']].rename(columns={'mean_fifo':'Without AI','mean_ai':'With AI'})
    ax=plot.plot.bar(rot=0); ax.set_ylabel('Mean waiting time (min)'); ax.set_xlabel('AI classification'); ax.figure.tight_layout(); ax.figure.savefig(out/'mean_wait.png',dpi=180); plt.close(ax.figure)
    if fn:
        x=np.sort(groups['FN'].delta.to_numpy()); fig,ax=plt.subplots(); ax.step(x,np.arange(1,len(x)+1)/len(x),where='post'); ax.axvline(0,linestyle='--'); ax.set(xlabel='Additional waiting time (min)',ylabel='Empirical cumulative probability',title='False-negative paired delay'); fig.tight_layout(); fig.savefig(out/'fn_delay_ecdf.png',dpi=180); plt.close(fig)
    return df,summary,burden,trial

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pickle',nargs='?',default='stats.p',type=Path)
    parser.add_argument('--out',type=Path,default=Path('qucad_analysis'))
    args=parser.parse_args(); analyze(args.pickle,args.out)
