## Takes Price dataframe and return dataframe with some modifications

import pandas as pd
from datetime import datetime, timedelta


def price_prep(price):
    #price = pd.DataFrame([price.split(',')],columns = ['Date','Open','High','Low','Close','Adj Close','Volume'])

    price['Date'] = pd.to_datetime(price['Date'],dayfirst=True)


    numeric_columns = ['Open','High','Low','Close','Adj Close','Volume']
    
    price[numeric_columns] = price[numeric_columns].astype(float)

    price['Change'] = price['Open'] - price['Close']
    price['Date'] = pd.to_datetime(price['Date'])
    
    return price