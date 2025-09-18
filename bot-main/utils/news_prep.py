### Take the news Dataframe and returns Dataframe with sentiment and scores


import pandas as pd
from transformers import pipeline
import numpy as np



def news_prep(news):
    news['Date'] = pd.to_datetime(news['Date'],dayfirst=True)
    sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")
    news['sentiment']=[sentiment_analysis(i) for i in news['Title']]
    news = news.reset_index(drop = True)
    
    news['sentiment_type'] = news['sentiment'].apply(lambda x: x[0]['label'].lower())
    news['score'] = news['sentiment'].apply(lambda x: x[0]['score'])
    
    grouped_news = news.groupby(['Date', 'sentiment_type']).agg(
        avg_score=('score', 'mean'),
        count_instances=('sentiment_type', 'count')
    ).reset_index()
    
    pivot_df1 = grouped_news.pivot(index='Date', columns='sentiment_type', values='avg_score').reset_index()
    pivot_df1 = pivot_df1.rename(columns = {'Date' : 'Date', 
                                            'negative':'Avg_negative_score',
                                            'positive':'Avg_positive_score'
                                           }
                                )
    
    pivot_df2 = grouped_news.pivot(index='Date', columns='sentiment_type', values='count_instances').reset_index()
    pivot_df2 = pivot_df2.rename(columns = {'Date' : 'Date', 
                                            'negative':'Negative_count',
                                            'positive':'Positive_count'
                                           }
                                )
    
    final_news = pd.merge(pivot_df1,pivot_df2, on = 'Date')
    
    missing_columns = set(['Date', 'Avg_negative_score', 'Avg_positive_score', 'Negative_count','Positive_count']) - set(final_news.columns)
    for column in missing_columns:
        final_news[column] = 0

    final_news = final_news.fillna(0)
    #final_news.columns=['Date', 'Avg_negative_score', 'Avg_positive_score', 'Negative_count','Positive_count']
    
    return final_news