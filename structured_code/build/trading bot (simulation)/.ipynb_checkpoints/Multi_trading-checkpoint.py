#!/usr/bin/env python
# coding: utf-8

# In[1]:


import requests
from transformers import pipeline
from pycoingecko import CoinGeckoAPI
import pickle
import numpy as np
from keras.models import load_model
import datetime
import time
import threading


# In[2]:


sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")


# In[3]:


def sent_score(sentiment):
    print('Sentiment : ' ,sentiment)
    if sentiment['label'] == 'POSITIVE':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']


# In[4]:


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


# In[5]:


def trader(curr_balance, news_url, coin_cg, coin_name, coin_news_price,coin_thresh):
    coinapi_key = "58D5FA07-DB38-45E1-94CA-DA61809F6804"
    
    profit = 0
    enter_price = 0
    currency_held = 0
    confidence = 0
    in_type = None
    news_time_url = None
    
    
    ##VARIABLES TO HOLD NEWS INFORMATION
    news_data = None
    news = None
    news_timstamp = None
    
    #Current Price
    cg = CoinGeckoAPI()
    
    x = 0
    while True:
        total_profit = 0
        #x+=1
        
        while True:
            
            #News
            ##COIN_CHANGE
            response = requests.get(news_url).json()

            curr_news_data = None
            curr_news = None
            curr_news_timestamp = None

            for i in range(len(response['results'])):
                #print(response)

                try:
                    curr_news_data = response['results'][i]
                    curr_news = curr_news_data['description']
                    curr_news_timestamp = curr_news_data['pubDate']

                except:
                    pass

                if curr_news != None and curr_news_timestamp != None:
                    if curr_news == news:
                        break
                    news_data = curr_news_data
                    news = curr_news
                    print("NEWS : ",news)
                    news_timestamp = curr_news_timestamp
                    break

            ##CIPPING NEWS IF NEWS TOO LONG
            if len(news.split()) > 512:
                news = ' '.join(news.split()[:500])

            #News Sentiment
            sentiment = sentiment_analysis(news)
            score = sent_score(sentiment[0])

            #Current Price
            ##COIN_CHANGE
            curr_price = cg.get_price(coin_cg, "usd")[coin_cg]['usd']

            #Predicting Price
            ##COIN_CHANGE
            X_scaler,y_scaler,model = loader(coin_name)

            f= np.array([curr_price,score]).reshape(1,2)
            final = X_scaler.transform(f)
            y_ = model.predict(final)
            output = y_scaler.inverse_transform(y_)        
            pred_price = output[0][0]

            ##COIN CHANGE
            print('{} Predicted Price: ${:.5f}'.format(coin_name.upper(),pred_price))
            print('{} Current Price: ${:.5f}'.format(coin_name.upper(),curr_price))


            #News time price
            if news_time_url != 'T'.join(news_timestamp.split()):
                news_time_url = 'T'.join(news_timestamp.split())

                ##COIN_CHANGE
                p_url = coin_news_price  
                f_url = p_url + news_time_url

                headers = {'X-CoinAPI-Key' : coinapi_key}
                news_price_response = requests.get(f_url, headers=headers)

                try:
                    news_price = news_price_response.json()[0]['price_open']
                    news_time = datetime.datetime.strptime(news_timestamp, '%Y-%m-%d %H:%M:%S')

                except:
                    news_price = curr_price

            

            #Log declaration
            log = ''
            curr_time = datetime.datetime.now()
            time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

            log += time_str + ' '


            #Time Difference of news time and current time in hours
            curr_time = datetime.datetime.now()
            #time_difference = ((curr_time - news_time).total_seconds())/3600


            #Confidence Score
            confidence = ((curr_price - news_price) / (pred_price - news_price)) * 100

            ##COIN_CHANGE
            print('{} Confidence: {:.3f}'.format(coin_name.upper(),confidence))


            if confidence <= 0:
                log += 'Current News is not reliable; news time: {}'.format(news_timestamp)
                print(log)
                
                ##COIN_CHANGE
                file_path = 'log/{}/'.format(coin_name) + time_str.split()[0] + ' log.txt'
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                    
                #Wait for 5 minutes
                time.sleep(300)
                
            if abs(curr_price-pred_price) <= coin_thresh:
                log += 'Price diffrence is less ie : {}'.format(abs(coin_thresh))
                print(log)
                
                ##COIN_CHANGE
                file_path = 'log/{}/'.format(coin_name) + time_str.split()[0] + ' log.txt'
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                    
                #Wait for 5 minutes
                time.sleep(300)
                
            else:
                break
                
                
        while True:
            #Current Price
            ##COIN_CHANGE
            curr_price = cg.get_price(coin_cg, "usd")[coin_cg]['usd']
            
            #Log declaration
            log = ''
            curr_time = datetime.datetime.now()
            time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

            log += time_str + ' '
            
            
            ## Conditions for short buying
            if confidence > 0 and curr_balance >0 and pred_price < curr_price:
                enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                profit = curr_price - pred_price
                profit = profit - (profit * 0.1)
                enter_price = curr_price

                log += 'Entry:- {}; Short; Amount: ${:.4f}; Entry_price: ${:.2f}; Stoploos: 10%; Expected_price: ${:.2f}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

                currency_held = curr_balance / enter_price
                curr_balance = 0
                in_type = 0

            ## Conditions for Long buying
            elif confidence >0 and curr_balance >0 and pred_price > curr_price:

                enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                profit = pred_price - curr_price
                profit = profit - (profit * 0.1)
                enter_price = curr_price

                log += 'Entry:- {}; Long; Amount: ${:.4f}; Entry_price: ${:.2f}; Stoploos: 10%; Expected_price: ${:.2f}'.format(enter_time,curr_balance,curr_price, curr_price + profit) 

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
                        
                        total_profit += (enter_price - curr_price)
                        log += "Exit: {}; Short; Amount: ${:.4f}; Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price, curr_price - enter_price, (curr_price - enter_price)/100,total_profit)


                    elif curr_price <= enter_price - profit:

                        curr_balance = currency_held * curr_price
                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        total_profit += (enter_price - curr_price)
                        log += "Exit: {}; Short; Amount: ${:.4f}; Price: ${:.2f}; Profit: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price, enter_price - curr_price, (enter_price - curr_price)/100,total_profit)
                        
                    #elif confidence < 10:
                    #    curr_balance = currency_held * curr_price
                    #    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    #    if curr_price < enter_price:
                    #        log += "Exit: {}; Short; Amount: ${:.4f}; Price: ${:.2f}; Profit: ${}({}%)".format(exit_time,curr_balance, curr_price, abs(curr_price - enter_price), abs(curr_price - enter_price)/100)

                    #    else:
                    #        log += "Exit: {}; Short; Amount: ${:.4f}; Price: ${:.2f}; Loss: ${}({}%)".format(exit_time,curr_balance, curr_price,abs(enter_price - curr_price), abs(enter_price - curr_price)/100)

                    else:
                        log+= 'Current Price: ${:.4f}'.format(curr_price)



                ## Conditions for Long Selling
                elif in_type == 1:
                    if curr_price <= enter_price - (enter_price * 0.1):

                        curr_balance = currency_held * curr_price
                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        total_profit += (curr_price - enter_price)
                        log += "Exit: {}; Long; Amount: ${:.4f}; Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price,enter_price - curr_price, (enter_price - curr_price)/100,total_profit)
                        

                    elif curr_price >= enter_price + profit:

                        curr_balance = currency_held * curr_price
                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        total_profit += (curr_price - enter_price)
                        log += "Exit: {}; Long; Amount: ${:.4f}; Price: ${:.2f}; Profit: ${}({}%); Total Profit; ${}".format(exit_time,curr_balance, curr_price, curr_price - enter_price, (curr_price - enter_price)/100,total_profit)
                        
                        
                    #elif confidence < 10:
                    #    curr_balance = currency_held * curr_price
                    #    exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    #    if curr_price > enter_price:
                    #        log += "Exit: {}; Long; Amount: ${:.4f}; Price: ${:.2f}; Profit: ${}({}%)".format(exit_time,curr_balance, curr_price, abs(curr_price - enter_price), abs(curr_price - enter_price)/100)

                    #    else:
                    #        log += "Exit: {}; Long; Amount: ${:.4f}; Price: ${:.2f}; Loss: ${}({}%)".format(exit_time,curr_balance, curr_price,abs(enter_price - curr_price), abs(enter_price - curr_price)/100)

                    else:
                        log+= 'Current Price: ${:.4f}'.format(curr_price)

      
            print(log)
            ##COIN_CHANGE
            file_path = 'log/{}/'.format(coin_name) + time_str.split()[0] + ' log.txt'
            with open(file_path,'a') as file:
                file.write(log+'\n')
            
            time.sleep(150)
    
    return curr_balance


# In[6]:


bitcoin_cg = 'bitcoin'
bitcoin_name = 'bitcoin'
bitcoin_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_BTC_USD/history?period_id=1MIN&time_start='
bitcoin_url = 'https://newsdata.io/api/1/news?apikey=pub_262195d9f79ee8ece0d3ed9a982c94114c205&q=bitcoin%20and%20crypto&language=en&category=business,politics,technology,top,world '
bitcoin_thresh=10

# In[7]:


bnb_cg = 'binancecoin'
bnb_name = 'bnb'
bnb_news_p = 'https://rest.coinapi.io/v1/ohlcv/BINANCE_SPOT_BNB_USDC/history?period_id=1MIN&time_start='
bnb_url = "https://newsdata.io/api/1/news?apikey=pub_262195d9f79ee8ece0d3ed9a982c94114c205&q=bnb&language=en&category=business,politics,technology,top,world "
binance_thresh=0.01

# In[8]:


eth_cg = 'ethereum'
eth_name = 'eth'
eth_news_p= 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_ETH_USD/history?period_id=1MIN&time_start='
eth_url = "https://newsdata.io/api/1/news?apikey=pub_262195d9f79ee8ece0d3ed9a982c94114c205&q=ethereum&language=en&category=business,politics,technology,top,world "
eth_thresh=5

# In[9]:


xrp_cg = 'ripple'
xrp_name = 'xrp'
xrp_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_XRP_USD/history?period_id=1MIN&time_start='
xrp_url = "https://newsdata.io/api/1/news?apikey=pub_262195d9f79ee8ece0d3ed9a982c94114c205&q=xrp-coin&language=en&category=business,politics,technology,top,world "
xrp_thresh=0.01



sol_cg = 'solana'
sol_name = 'sol'
sol_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_SOL_USD/history?period_id=1MIN&time_start='
sol_url = "https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=solana-coin&language=en&category=business,technology "
sol_thresh = 5



polygon_cg = 'matic-network'
polygon_name = 'polygon'
polygon_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_MATIC_USD/history?period_id=1MIN&time_start='
polygon_url = "https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=matic-coin&language=en&category=business,technology "
polygon_thresh = 0.02
# In[10]:


amount = 100


# In[11]:


thread1 = threading.Thread(target=trader, args = (amount, bitcoin_url, bitcoin_cg, bitcoin_name, bitcoin_news_p,binance_thresh))
thread2 = threading.Thread(target=trader, args = (amount, eth_url, eth_cg, eth_name, eth_news_p,eth_thresh))
thread3 = threading.Thread(target=trader, args = (amount, bnb_url, bnb_cg, bnb_name, bnb_news_p,binance_thresh))
thread4 = threading.Thread(target=trader, args = (amount, xrp_url, xrp_cg, xrp_name, xrp_news_p,xrp_thresh))
thread5 = threading.Thread(target=trader, args = (amount, sol_url, sol_cg, sol_name, sol_news_p,sol_thresh))
thread6 = threading.Thread(target=trader, args = (amount, polygon_url, polygon_cg, polygon_name, polygon_news_p, polygon_thresh))


# In[ ]:


thread1.start()
thread2.start()
thread3.start()
thread4.start()
thread5.start()
thread6.start()

thread1.join()
thread2.join()
thread3.join()
thread4.join()
thread5.join()
thread6.join()


# In[ ]:




