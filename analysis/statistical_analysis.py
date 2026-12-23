def salary_stats(df):
    s = ((df.min_salary+df.max_salary)/2).dropna()
    if s.empty:
        return {}, df.iloc[0:0]
    q1,q3=s.quantile([.25,.75])
    low, high = q1-1.5*(q3-q1), q3+1.5*(q3-q1)
    return dict(mean=s.mean(), median=s.median(), std=s.std(), low=low, high=high), df.loc[s[(s<low)|(s>high)].index]
