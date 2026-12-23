"""Simple chronological holdout for synthetic monthly posting counts."""
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

def forecast(df):
    monthly=df.assign(month=pd.to_datetime(df.posting_date).dt.to_period('M').dt.to_timestamp()).groupby('month').size()
    monthly=monthly.asfreq('MS',fill_value=0)
    if len(monthly)<18:
        raise ValueError('At least 18 months are needed for this demonstration.')
    x=pd.DataFrame({'time':range(len(monthly))})
    model=LinearRegression().fit(x.iloc[:-3],monthly.iloc[:-3].to_numpy())
    mae=mean_absolute_error(monthly.iloc[-3:],model.predict(x.iloc[-3:]))
    model.fit(x,monthly.to_numpy())
    future=pd.DataFrame({'time':range(len(monthly),len(monthly)+3)})
    dates=pd.date_range(monthly.index[-1]+pd.offsets.MonthBegin(),periods=3,freq='MS')
    predicted=pd.DataFrame({'month':dates,'postings':model.predict(future).clip(min=0)})
    return monthly.rename('postings').reset_index(),predicted,mae
