#!/usr/bin/env python
# coding: utf-8

# In[1]:


import requests
from transformers import pipeline
import yfinance as yf
from pycoingecko import CoinGeckoAPI
import pickle
import numpy as np
from keras.models import load_model
import datetime
import time


# In[2]:


ticker = "BTC-USD"
coinapi_key = "58D5FA07-DB38-45E1-94CA-DA61809F6804"
url = 'https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=bitcoin%20and%20crypto&language=en&category=business,politics,technology,top,world '


# In[3]:


def sent_score(sentiment):
    print('Sentiment : ' ,sentiment)
    if sentiment['label'] == 'POSITIVE':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']


# In[4]:


with open('X_scaler.pkl', 'rb') as file:
    X_scaler = pickle.load(file)

with open('y_scaler.pkl', 'rb') as file:
    y_scaler = pickle.load(file)


# In[5]:


sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")
model = load_model('same_day_predict_model.h5')


# In[9]:


def trading_strategy(curr_balance = None):
    profit = 0
    enter_price = 0
    currency_held = 0
    confidence = 0
    in_type = None
    news_time_url = None
    
    #Current Price
    cg = CoinGeckoAPI()
    
    
    x = 0
    while True:
        #x+=1
        
        
        #Getting News
        response = requests.get(url)

        for i in range(0,100):
            news = response.json()['results'][i]['description']
            news_timestamp = response.json()['results'][i]['pubDate']
            if news!= None:
                break

        #Getting News Sentiment
        sentiment = sentiment_analysis(news)
        score = sent_score(sentiment[0])

        op = yf.Ticker(ticker).info['open']

        #Getting Predicted Price
        f= np.array([op,score]).reshape(1,2)
        final = X_scaler.transform(f)
        y_ = model.predict(final)
        output = y_scaler.inverse_transform(y_)        
        pred_price = int(output[0][0])
        print('Predicted Price:', pred_price)


        #News time price
        if news_time_url != 'T'.join(news_timestamp.split()):
            news_time_url = 'T'.join(news_timestamp.split())
            p_url = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_BTC_USD/history?period_id=1MIN&time_start='
            f_url = p_url + news_time_url

            headers = {'X-CoinAPI-Key' : coinapi_key}
            new_price_response = requests.get(f_url, headers=headers)
            news_price = new_price_response.json()[0]['price_open']

        news_time = datetime.datetime.strptime(news_timestamp, '%Y-%m-%d %H:%M:%S')
        
        log = ''
        curr_time = datetime.datetime.now()
        time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

        log += time_str + ' '
        
        curr_price = cg.get_price("bitcoin", "usd")['bitcoin']['usd']
        
    
        #Time Difference of news time and current time in hours
        curr_time = datetime.datetime.now()
        time_difference = ((curr_time - news_time).total_seconds())/3600
    
    
        #Confidence Score
        confidence = ((curr_price - news_price) / (pred_price - news_price)) * 100
        print('Confidence: ',confidence)
    
    
        if confidence < 0 and curr_balance >0:
            log += 'Current News is not reliable, news time is ' + news_timestamp
            
        ## Conditions for short selling
        elif confidence > 0 and curr_balance >0 and pred_price < curr_price:
            enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            profit = curr_price - pred_price
            profit = profit - (profit * 0.1)
            enter_price = curr_price

            log += 'Entry:- {}; Short; Amount: ${}; Entry_price: ${}; Stoploos: 10%; Expected_price: {}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

            currency_held = curr_balance / enter_price
            curr_balance = 0
            in_type = 0
        
        ## Conditions for Long Selling
        elif confidence >0 and curr_balance >0 and pred_price > curr_price:
            
            enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            profit = pred_price - curr_price
            profit = profit - (profit * 0.1)
            enter_price = curr_price

            log += 'Entry:- {}; Long; Amount: ${}; Entry_price: ${}; Stoploos: 10%; Expected_price: {}'.format(enter_time,curr_balance,curr_price, curr_price + profit) 

            currency_held = curr_balance / enter_price
            curr_balance = 0
            in_type = 1
    
        
        else:

            # stoploss = 10% or 0.1
            
            ## Conditions for Short Selling
            if in_type == 0:
                if curr_price >= enter_price + (enter_price * 0.1):

                    curr_balance = currency_held * curr_price
                    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    log += "Exit: {}; Short; Amount: ${}; Price: ${}; Loss: {}({}%)".format(exit_time,curr_balance, curr_price, curr_price - enter_price, (curr_price - enter_price)/100)


                elif curr_price <= enter_price - profit:

                    curr_balance = currency_held * curr_price
                    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    log += "Exit: {}; Short; Amount: ${}; Price: ${}; Profit: {}({}%)".format(exit_time,curr_balance, curr_price, enter_price - curr_price, (enter_price - curr_price)/100)

                elif confidence < 10:
                    curr_balance = currency_held * curr_price
                    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    if curr_price < enter_price:
                        log += "Exit: {}; Short; Amount: ${}; Price: ${}; Profit: {}({}%)".format(exit_time,curr_balance, curr_price, abs(curr_price - enter_price), abs(curr_price - enter_price)/100)

                    else:
                        log += "Exit: {}; Short; Amount: ${}; Price: ${}; Loss: {}({}%)".format(exit_time,curr_balance, curr_price,abs(enter_price - curr_price), abs(enter_price - curr_price)/100)

           
            
            
            ## Conditions for Long Selling
            if in_type == 1:
                if curr_price <= enter_price - (enter_price * 0.1):

                    curr_balance = currency_held * curr_price
                    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    log += "Exit: {}; Long; Amount: ${}; Price: ${}; Loss: {}({}%)".format(exit_time,curr_balance, curr_price,enter_price - curr_price, (enter_price - curr_price)/100)


                elif curr_price >= enter_price + profit:

                    curr_balance = currency_held * curr_price
                    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    log += "Exit: {}; Long; Amount: ${}; Price: ${}; Profit: {}({}%)".format(exit_time,curr_balance, curr_price, curr_price - enter_price, (curr_price - enter_price)/100)

                elif confidence < 10:
                    curr_balance = currency_held * curr_price
                    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    if curr_price > enter_price:
                        log += "Exit: {}; Long; Amount: ${}; Price: ${}; Profit: {}({}%)".format(exit_time,curr_balance, curr_price, abs(curr_price - enter_price), abs(curr_price - enter_price)/100)

                    else:
                        log += "Exit: {}; Long; Amount: ${}; Price: ${}; Loss: {}({}%)".format(exit_time,curr_balance, curr_price,abs(enter_price - curr_price), abs(enter_price - curr_price)/100)

      
        print(log)
        file_path = 'confidence_log/' + time_str.split()[0] + ' log.txt'
        with open(file_path,'a') as file:
            file.write(log+'\n')
            
        time.sleep(30)
    
    return curr_balance


# In[10]:


curr_balance = 100
trading_strategy(curr_balance)


# In[ ]:




