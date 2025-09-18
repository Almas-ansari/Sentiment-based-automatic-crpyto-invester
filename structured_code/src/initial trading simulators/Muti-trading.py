#!/usr/bin/env python
# coding: utf-8

# In[18]:


import requests
from transformers import pipeline
from pycoingecko import CoinGeckoAPI
import pickle
import numpy as np
from keras.models import load_model
import datetime
import time
import os
import threading


# ## Helper Functions

# In[2]:


sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")


# In[47]:


def sent_score(sentiment):
    print('Sentiment : ' ,sentiment)
    if sentiment['label'] == 'POSITIVE':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']


# In[48]:


coinapi_key = "58D5FA07-DB38-45E1-94CA-DA61809F6804"
news_url = 'https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=cryptocurrency%20and%20crypto&language=en&category=business,politics,technology,top,world '


# In[49]:


bitcoin_ticker = "BTC-USD"
bitcoin_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_BTC_USD/history?period_id=1MIN&time_start='
bitcoin_url = 'https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=bitcoin%20and%20crypto&language=en&category=business,politics,technology,top,world '


# In[50]:


bnb_ticker = "BNB-USD"
bnb_news_p = 'https://rest.coinapi.io/v1/ohlcv/BINANCE_SPOT_BNB_USDC/history?period_id=1MIN&time_start='
bnb_url = "https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=bnb&language=en&category=business,politics,technology,top,world "


# In[51]:


eth_ticker = "ETH-USD"
eth_news_p= 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_ETH_USD/history?period_id=1MIN&time_start='
eth_url = "https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=ethereum&language=en&category=business,politics,technology,top,world "


# In[52]:


xrp_ticker = "XRP-USD"
xrp_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_XRP_USD/history?period_id=1MIN&time_start='
xrp_url = "https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=xrp-coin&language=en&category=business,politics,technology,top,world "


# In[53]:


def loader(coin_name):
    X_path = 'scalers/{}/X_scaler.pkl'.format(coin_name)
    y_path = 'scalers/{}/y_scaler.pkl'.format(coin_name)
    model_path = 'models/{}/same_day_predict_model.h5'.format(coin_name)
    
    with open(X_path, 'rb') as file:
        X_scaler = pickle.load(file)

    with open(y_path, 'rb') as file:
        y_scaler = pickle.load(file)
        
    model = load_model(model_path)
    
    return X_scaler, y_scaler, model


# ## Bitcoin Trade Function

# In[63]:


def bitcoin_trade(curr_balance):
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
        
        
        #News
        ##COIN_CHANGE
        response = requests.get(bitcoin_url)
        for i in range(0,100):
            news = response.json()['results'][i]['description']
            news_timestamp = response.json()['results'][i]['pubDate']
            if news!= None:
                break

        #News Sentiment
        sentiment = sentiment_analysis(news)
        score = sent_score(sentiment[0])

        #Current Price
        ##COIN_CHANGE
        curr_price = cg.get_price("bitcoin", "usd")['bitcoin']['usd']

        #Predicting Price
        ##COIN_CHANGE
        X_scaler,y_scaler,model = loader('bitcoin')
        
        f= np.array([curr_price,score]).reshape(1,2)
        final = X_scaler.transform(f)
        y_ = model.predict(final)
        output = y_scaler.inverse_transform(y_)        
        pred_price = int(output[0][0])
        print('Bitcoin Predicted Price:', pred_price)


        #News time price
        if news_time_url != 'T'.join(news_timestamp.split()):
            news_time_url = 'T'.join(news_timestamp.split())
            ##COIN_CHANGE
            p_url = bitcoin_news_p  
            f_url = p_url + news_time_url

            headers = {'X-CoinAPI-Key' : coinapi_key}
            new_price_response = requests.get(f_url, headers=headers)
            news_price = new_price_response.json()[0]['price_open']

        news_time = datetime.datetime.strptime(news_timestamp, '%Y-%m-%d %H:%M:%S')
        
        #Log declaration
        log = ''
        curr_time = datetime.datetime.now()
        time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

        log += time_str + ' '
        
    
        #Time Difference of news time and current time in hours
        curr_time = datetime.datetime.now()
        time_difference = ((curr_time - news_time).total_seconds())/3600
    
    
        #Confidence Score
        confidence = ((curr_price - news_price) / (pred_price - news_price)) * 100
        ##COIN_CHANGE
        print('Bitcoin Confidence: ',confidence)
    
    
        if confidence < 0 and curr_balance >0:
            log += 'Current News is not reliable, news time is ' + news_timestamp
            
        ## Conditions for short buying
        elif confidence > 0 and curr_balance >0 and pred_price < curr_price:
            enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            profit = curr_price - pred_price
            profit = profit - (profit * 0.1)
            enter_price = curr_price

            log += 'Entry:- {}; Short; Amount: ${}; Entry_price: ${}; Stoploos: 10%; Expected_price: {}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

            currency_held = curr_balance / enter_price
            curr_balance = 0
            in_type = 0
        
        ## Conditions for Long buying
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
            elif in_type == 1:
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
                        
                        
            else:
                log+= str(curr_price)

      
        print(log)
        ##COIN_CHANGE
        file_path = 'log/bitcoin_log/' + time_str.split()[0] + ' log.txt'
        with open(file_path,'a') as file:
            file.write(log+'\n')
            
        time.sleep(45)
    
    return curr_balance


# ## Etherium Trader

# In[64]:


def eth_trade(curr_balance):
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
        
        
        #News
        ##COIN_CHANGE
        response = requests.get(eth_url)
        for i in range(0,100):
            news = response.json()['results'][i]['description']
            news_timestamp = response.json()['results'][i]['pubDate']
            if news!= None:
                break

        #News Sentiment
        sentiment = sentiment_analysis(news)
        score = sent_score(sentiment[0])

        #Current Price
        ##COIN_CHANGE
        curr_price = cg.get_price("ethereum", "usd")['ethereum']['usd']

        #Predicting Price
        ##COIN_CHANGE
        X_scaler,y_scaler,model = loader('eth')
        
        f= np.array([curr_price,score]).reshape(1,2)
        final = X_scaler.transform(f)
        y_ = model.predict(final)
        output = y_scaler.inverse_transform(y_)        
        pred_price = int(output[0][0])
        print('Etherium Predicted Price:', pred_price)


        #News time price
        if news_time_url != 'T'.join(news_timestamp.split()):
            news_time_url = 'T'.join(news_timestamp.split())
            ##COIN_CHANGE
            p_url = eth_news_p
            f_url = p_url + news_time_url

            headers = {'X-CoinAPI-Key' : coinapi_key}
            new_price_response = requests.get(f_url, headers=headers)
            news_price = new_price_response.json()[0]['price_open']

        news_time = datetime.datetime.strptime(news_timestamp, '%Y-%m-%d %H:%M:%S')
        
        #Log declaration
        log = ''
        curr_time = datetime.datetime.now()
        time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

        log += time_str + ' '
        
    
        #Time Difference of news time and current time in hours
        curr_time = datetime.datetime.now()
        time_difference = ((curr_time - news_time).total_seconds())/3600
    
    
        #Confidence Score
        confidence = ((curr_price - news_price) / (pred_price - news_price)) * 100
        print('Etherium Confidence: ',confidence)
    
    
        if confidence < 0 and curr_balance >0:
            log += 'Current News is not reliable, news time is ' + news_timestamp
            
        ## Conditions for short buying
        elif confidence > 0 and curr_balance >0 and pred_price < curr_price:
            enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            profit = curr_price - pred_price
            profit = profit - (profit * 0.1)
            enter_price = curr_price

            log += 'Entry:- {}; Short; Amount: ${}; Entry_price: ${}; Stoploos: 10%; Expected_price: {}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

            currency_held = curr_balance / enter_price
            curr_balance = 0
            in_type = 0
        
        ## Conditions for Long buying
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
            elif in_type == 1:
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
            
            else:
                log+= str(curr_price)

      
        print(log)
        ##COIN_CHANGE
        file_path = 'log/eth_log/' + time_str.split()[0] + ' log.txt'
        with open(file_path,'a') as file:
            file.write(log+'\n')
            
        time.sleep(45)
    
    return curr_balance


# ## BNB Trader

# In[65]:


def bnb_trade(curr_balance):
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
        
        
        #News
        ##COIN_CHANGE
        response = requests.get(bnb_url)
        for i in range(0,100):
            news = response.json()['results'][i]['description']
            news_timestamp = response.json()['results'][i]['pubDate']
            if news!= None:
                break

        #News Sentiment
        sentiment = sentiment_analysis(news)
        score = sent_score(sentiment[0])

        #Current Price
        ##COIN_CHANGE
        curr_price = cg.get_price("binancecoin", "usd")['binancecoin']['usd']

        #Predicting Price
        ##COIN_CHANGE
        X_scaler,y_scaler,model = loader('bnb')
        
        f= np.array([curr_price,score]).reshape(1,2)
        final = X_scaler.transform(f)
        y_ = model.predict(final)
        output = y_scaler.inverse_transform(y_)        
        pred_price = int(output[0][0])
        
        ##COIN_CHANGE
        print('BNB Predicted Price:', pred_price)


        #News time price
        if news_time_url != 'T'.join(news_timestamp.split()):
            news_time_url = 'T'.join(news_timestamp.split())
            ##COIN_CHANGE
            p_url = bnb_news_p
            f_url = p_url + news_time_url

            headers = {'X-CoinAPI-Key' : coinapi_key}
            new_price_response = requests.get(f_url, headers=headers)
            news_price = new_price_response.json()[0]['price_open']

        news_time = datetime.datetime.strptime(news_timestamp, '%Y-%m-%d %H:%M:%S')
        
        #Log declaration
        log = ''
        curr_time = datetime.datetime.now()
        time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

        log += time_str + ' '
        
    
        #Time Difference of news time and current time in hours
        curr_time = datetime.datetime.now()
        time_difference = ((curr_time - news_time).total_seconds())/3600
    
    
        #Confidence Score
        confidence = ((curr_price - news_price) / (pred_price - news_price)) * 100
        ##COIN_CHANGE
        print('BNB Confidence: ',confidence)
    
    
        if confidence < 0 and curr_balance >0:
            log += 'Current News is not reliable, news time is ' + news_timestamp
            
        ## Conditions for short buying
        elif confidence > 0 and curr_balance >0 and pred_price < curr_price:
            enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            profit = curr_price - pred_price
            profit = profit - (profit * 0.1)
            enter_price = curr_price

            log += 'Entry:- {}; Short; Amount: ${}; Entry_price: ${}; Stoploos: 10%; Expected_price: {}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

            currency_held = curr_balance / enter_price
            curr_balance = 0
            in_type = 0
        
        ## Conditions for Long buying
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
            elif in_type == 1:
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
            
            else:
                log+= str(curr_price)

      
        print(log)
        ##COIN_CHANGE
        file_path = 'log/bnb_log/' + time_str.split()[0] + ' log.txt'
        with open(file_path,'a') as file:
            file.write(log+'\n')
            
        time.sleep(45)
    
    return curr_balance


# ## XRP Trader

# In[66]:


def xrp_trade(curr_balance):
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
        
        
        #News
        ##COIN_CHANGE
        response = requests.get(xrp_url)
        for i in range(0,100):
            news = response.json()['results'][i]['description']
            news_timestamp = response.json()['results'][i]['pubDate']
            if news!= None:
                break

        #News Sentiment
        sentiment = sentiment_analysis(news)
        score = sent_score(sentiment[0])

        #Current Price
        ##COIN_CHANGE
        curr_price = cg.get_price("ripple", "usd")['ripple']['usd']

        #Predicting Price
        ##COIN_CHANGE
        X_scaler,y_scaler,model = loader('xrp')
        
        f= np.array([curr_price,score]).reshape(1,2)
        final = X_scaler.transform(f)
        y_ = model.predict(final)
        output = y_scaler.inverse_transform(y_)        
        pred_price = int(output[0][0])
        
        ##COIN_CHANGE
        print('XRP Predicted Price:', pred_price)


        #News time price
        if news_time_url != 'T'.join(news_timestamp.split()):
            news_time_url = 'T'.join(news_timestamp.split())
            ##COIN_CHANGE
            p_url = xrp_news_p
            f_url = p_url + news_time_url

            headers = {'X-CoinAPI-Key' : coinapi_key}
            new_price_response = requests.get(f_url, headers=headers)
            news_price = new_price_response.json()[0]['price_open']

        news_time = datetime.datetime.strptime(news_timestamp, '%Y-%m-%d %H:%M:%S')
        
        #Log declaration
        log = ''
        curr_time = datetime.datetime.now()
        time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

        log += time_str + ' '
        
    
        #Time Difference of news time and current time in hours
        curr_time = datetime.datetime.now()
        time_difference = ((curr_time - news_time).total_seconds())/3600
    
    
        #Confidence Score
        confidence = ((curr_price - news_price) / (pred_price - news_price)) * 100
        ##COIN_CHANGE
        print('XRP Confidence: ',confidence)
    
    
        if confidence < 0 and curr_balance >0:
            log += 'Current News is not reliable, news time is ' + news_timestamp
            
        ## Conditions for short buying
        elif confidence > 0 and curr_balance >0 and pred_price < curr_price:
            enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            profit = curr_price - pred_price
            profit = profit - (profit * 0.1)
            enter_price = curr_price

            log += 'Entry:- {}; Short; Amount: ${}; Entry_price: ${}; Stoploos: 10%; Expected_price: {}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

            currency_held = curr_balance / enter_price
            curr_balance = 0
            in_type = 0
        
        ## Conditions for Long buying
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
            elif in_type == 1:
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
            
            else:
                log+= str(curr_price)

      
        print(log)
        ##COIN_CHANGE
        file_path = 'log/xrp_log/' + time_str.split()[0] + ' log.txt'
        with open(file_path,'a') as file:
            file.write(log+'\n')
            
        time.sleep(45)
    
    return curr_balance


# In[58]:


amount = 100


# In[61]:


thread1 = threading.Thread(target=bitcoin_trade, args = (amount,))
thread2 = threading.Thread(target=eth_trade, args = (amount,))
thread3 = threading.Thread(target=bnb_trade, args = (amount,))
thread4 = threading.Thread(target=xrp_trade, args = (amount,))


# In[62]:


thread1.start()
thread2.start()
thread3.start()
thread4.start()

thread1.join()
thread2.join()
thread3.join()
thread4.join()


# In[ ]:





# In[ ]:





# In[ ]:




