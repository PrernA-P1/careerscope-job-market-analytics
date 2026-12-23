from analysis.job_analysis import summarize

def inr(value):
    if value is None:
        return 'Not available'
    import pandas as pd
    if pd.isna(value):
        return 'Not available'
    n = str(round(float(value)))
    if len(n)>3:
        head, tail = n[:-3], n[-3:]
        parts=[]
        while head:
            parts.insert(0,head[-2:])
            head=head[:-2]
        n=','.join(parts+[tail])
    return '₹'+n
