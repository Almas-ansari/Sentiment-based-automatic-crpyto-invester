## Merge the 2 dataframes of news and price

import pandas as pd

def merge(news, price):
    data= pd.merge(price,news,on = 'Date')
    
    def apply_conditions(row):
        return row['Avg_positive_score'] if row['Avg_positive_score'] > row['Avg_negative_score'] else -1*row['Avg_negative_score']

    data['sent_score'] = data.apply(apply_conditions,axis = 1)
    final_data = data[[ 'Open', 'High', 'Low', 'Close','Volume', 'Change', 'sent_score']]
    
    final_data = final_data.fillna(0)
    return final_data