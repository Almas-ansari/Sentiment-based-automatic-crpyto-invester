#!/usr/bin/env python
# coding: utf-8

# In[144]:


import snscrape.modules.twitter as sntwitter
import pandas as pd



# In[145]:


tweets = sntwitter.TwitterSearchScraper('from:CoinDeskMarkets').get_items()


# In[146]:


for i in tweets:
    tweet = i
    break


# tweets = sntwitter.TwitterSearchScraper('from:Cointelegraph').get_items()

# for tweet in tweets:
#     print(tweet.rawContent)
#     break

# In[147]:


from transformers import pipeline
import yfinance as yf
import numpy as np
import pickle
from keras.models import load_model
from pycoingecko import CoinGeckoAPI
import datetime


# In[149]:


news = tweet.rawContent


# In[150]:


with open('X_scaler.pkl', 'rb') as file:
    X_scaler = pickle.load(file)

with open('y_scaler.pkl', 'rb') as file:
    y_scaler = pickle.load(file)

    
def sent_score(sentiment):
    print('Sentiment : ' ,sentiment)
    if sentiment['label'] == 'POSITIVE':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']


# In[151]:


sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")
sentiment = sentiment_analysis(news)
score = sent_score(sentiment[0])


# In[152]:


ticker = "BTC-USD"
op = yf.Ticker(ticker).info['open']


# In[153]:


cg = CoinGeckoAPI()
curr_price = cg.get_price("bitcoin", "usd")['bitcoin']['usd']


# In[154]:


news_time = tweet.date


# In[155]:


news_timestamp = ' '.join(news_time.strftime('%Y-%m-%d %H:%M:%S %Z%z').split()[:2])


# In[156]:


import requests


# In[157]:


coinapi_key = "58D5FA07-DB38-45E1-94CA-DA61809F6804"
news_time_url = 'T'.join(news_timestamp.split()[:2])
p_url = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_BTC_USD/history?period_id=1MIN&time_start='
f_url = p_url + news_time_url

headers = {'X-CoinAPI-Key' : coinapi_key}
new_price_response = requests.get(f_url, headers=headers)

#Price at time of news
news_price = new_price_response.json()[0]['price_open']


# In[174]:


f= np.array([op,score]).reshape(1,2)

final = X_scaler.transform(f)


model = load_model('same_day_predict_model.h5')
y_ = model.predict(final)
output = y_scaler.inverse_transform(y_)        

final_output = output[0][0]


#Time Difference of news time and current time in hours
curr_time = datetime.datetime.now()

news_time = datetime.datetime.strptime(news_timestamp, '%Y-%m-%d %H:%M:%S')
time_difference = ((curr_time - news_time).total_seconds())/3600

print('Time Elapsed After News (in hours) : ', time_difference)



# Confidence Scor


#print(curr_price, news_price, final_output)

confidence = ((curr_price - news_price) / (final_output - news_price)) * 100

print('Confidence: ',confidence)


# In[168]:


print('News : ',news)


# In[169]:


print('News Time: ', news_timestamp)


# In[170]:


print('Current Time: ',curr_time.strftime('%Y-%m-%d %H:%M:%S %Z%z'))


# In[171]:


print('Predicted Price: ',final_output)


# In[172]:


print('Current Price: ', curr_price)


# In[173]:


print('Price at time of News: ',news_price)


# In[ ]:




