#!/usr/bin/env python
# coding: utf-8

# ### Libraries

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
import os


# ### Constants

# In[8]:


coinapi_key = "58D5FA07-DB38-45E1-94CA-DA61809F6804"
news_url = 'https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=cryptocurrency%20and%20crypto&language=en&category=business,politics,technology,top,world '


# In[13]:


bitcoin_ticker = "BTC-USD"
bitcoin_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_BTC_USD/history?period_id=1MIN&time_start='
#bitcoin_url = 'https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=bitcoin%20and%20crypto&language=en&category=business,politics,technology,top,world '


# In[14]:


bnb_ticker = "BNB-USD"
bnb_news_p = 'https://rest.coinapi.io/v1/ohlcv/BINANCE_SPOT_BNB_USDC/history?period_id=1MIN&time_start='
#bnb_url = "https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=bnb&language=en&category=business,politics,technology,top,world "


# In[15]:


eth_ticker = "ETH-USD"
eth_news_p= 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_ETH_USD/history?period_id=1MIN&time_start='
#eth_url = "https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=ethereum&language=en&category=business,politics,technology,top,world "


# In[16]:


xrp_ticker = "XRP-USD"
xrp_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_XRP_USD/history?period_id=1MIN&time_start='
#xrp_url = "https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=xrp-coin&language=en&category=business,politics,technology,top,world "


# ### Helper Functions

# In[17]:


def sent_score(sentiment):
    print('Sentiment : ' ,sentiment)
    if sentiment['label'] == 'POSITIVE':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']


# In[19]:


sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")


# In[31]:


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


# ### Trade Function

# In[44]:


def trading_strategy(curr_balance = None):
    profit = 0
    enter_price = 0
    currency_held = 0
    confidence = 0
    in_type = None
    
    #Current Price
    cg = CoinGeckoAPI()

        
    #Getting News
    response = requests.get(news_url)

    for i in range(0,100):
        news = response.json()['results'][i]['description']
        news_timestamp = response.json()['results'][i]['pubDate']
        if news!= None:
            break
    
    #Getting News Sentiment
    sentiment = sentiment_analysis(news)
    score = sent_score(sentiment[0])
    news_time = datetime.datetime.strptime(news_timestamp, '%Y-%m-%d %H:%M:%S')
    
    ##opening prices
    #bitcoin_op = yf.Ticker(bitcoin_ticker).info['open']
    #bnb_op = yf.Ticker(bnb_ticker).info['open']
    #eth_op = yf.Ticker(eth_ticker).info['open']
    #xrp_op = yf.Ticker(xrp_ticker).info['open']
    
    #open_prices = [bitcoin_op, bnb_op, eth_op, xrp_op]
    ## Predicting price of all currencies
    pred_prices = []
    coins = ['bitcoin','bnb','eth','xrp']
    
    ## For news time prices
    news_time_text = 'T'.join(news_timestamp.split())
    news_time_prices = []
    coin_api_urls = [bitcoin_news_p, bnb_news_p, eth_news_p, xrp_news_p]
    headers = {'X-CoinAPI-Key' : coinapi_key}
    
    
    confidences = []
    coingecko_coin = ['bitcoin', 'binancecoin','ethereum','ripple']
    
    for i in range(4):
        curr_price = cg.get_price(coingecko_coin[i], "usd")[coingecko_coin[i]]['usd']
        op = curr_price
        coin = coins[i]
        f = np.array([op,score]).reshape(1,2)
        X_scaler,y_scaler,model = loader(coin)
        final = X_scaler.transform(f)
        y_ = model.predict(final)
        output = y_scaler.inverse_transform(y_)[0][0]
        pred_price = output
        pred_prices.append(output)
        
        #News Price
        news_price_url = coin_api_urls[i] + news_time_text
        new_price_response = requests.get(news_price_url , headers=headers)
        news_price = new_price_response.json()[0]['price_open']
        news_time_prices.append(news_price)
        
        
        #Confidence
        curr_time = datetime.datetime.now()
        #time_difference = ((curr_time - news_time).total_seconds())/3600
        confidence = ((curr_price - news_price) / (pred_price - news_price)) * 100
        print('{} {} Current Price: {:.2f} ; Predicted Price : {:.2f}; Confidence : {:.2f}'.format(i+1,coins[i].upper(),curr_price,output,confidence))
        confidences.append(confidence)
              
    coin_id = int(input(print('Which Coin to Invest: '))) - 1
    
    pred_price = pred_prices[coin_id]
    
    x = 0
    while True:
        #x+=1
        
        log = ''
        curr_time = datetime.datetime.now()
        time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

        log += time_str + ' '
        
        curr_price = cg.get_price(coingecko_coin[coin_id], "usd")[coingecko_coin[coin_id]]['usd']
        
    
        ##Time Difference of news time and current time in hours
        curr_time = datetime.datetime.now()
        time_difference = ((curr_time - news_time).total_seconds())/3600
    
    
        ##Confidence Score
        confidence = ((curr_price - news_time_prices[coin_id]) / (pred_prices[coin_id] - news_time_prices[coin_id])) * 100
        print('Confidence: ',confidence)
        
        diff = pred_price - curr_price
    
    
        #if confidence < 0 and curr_balance >0:
        #    log += 'Current News is not reliable, news time is ' + news_timestamp
            
        
        ## Conditions for Short Selling
        if curr_balance >0 and pred_price < curr_price:
            enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            profit = curr_price - pred_price
            profit = profit - (profit * 0.1)
            enter_price = curr_price

            log += 'Entry:- {}; Short; Amount: ${}; Entry_price: ${}; Stoploos: 10%; Expected_price: {}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

            currency_held = curr_balance / enter_price
            curr_balance = 0
            in_type = 0
        
        ## Conditions for long selling
        elif curr_balance >0 and pred_price > curr_price:
            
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
            
            ## Conditions for short selling
            if in_type == 0:
                if curr_price >= enter_price + (enter_price * 0.1):

                    curr_balance = currency_held * curr_price
                    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    log += "Exit: {}; Short; Amount: ${}; Price: ${}; Loss: {}({}%)".format(exit_time,curr_balance, curr_price, curr_price - enter_price, (curr_price - enter_price)/100)


                elif curr_price <= enter_price - profit:

                    curr_balance = currency_held * curr_price
                    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    log += "Exit: {}; Short; Amount: ${}; Price: ${}; Profit: {}({}%)".format(exit_time,curr_balance, curr_price, enter_price - curr_price, (enter_price - curr_price)/100)

            
            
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
                    
                else:
                    log+=str(curr_price)

            
            #log += "\nCurrent balance: ${} ; Currency Held: {} ; Enter Price: ${} ; Current Price: ${}, Expected_price: ${}.".format(curr_balance, currency_held, enter_price, curr_price, enter_price + profit)

        
        print(log)
        
        file_path = 'simple_log/' + time_str.split()[0] + ' log.txt'

        with open(file_path,'a') as file:
            file.write(log+'\n')
            
        time.sleep(30)
    
    return curr_balance


# In[43]:


curr_balance = 100
trading_strategy(curr_balance)

# Main loop for continuous trading

curr_balance = 100
enter_price = None
currency_held = None 
hope_price = None
i=0
while i<5 :
    try:
        # Call your trading strategy function
        tr
        print(log)
        with open('log.txt','a') as file:
            file.write(log+'\n')
            
        # Delay between trades (optional)
        time.sleep(30)  # Wait for 5 minutes before executing the next trade
        
        i+=1
        

    except Exception as e:
        print(f"An error occurred: {e}")
        break
        # Handle errors and exceptions as needed
# In[ ]:




