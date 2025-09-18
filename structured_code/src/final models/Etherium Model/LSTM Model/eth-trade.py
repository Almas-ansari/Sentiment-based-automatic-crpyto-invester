import requests
from transformers import pipeline
from pycoingecko import CoinGeckoAPI
import pickle
import numpy as np
import pandas as pd
from keras.models import load_model
import datetime
import time
from newsapi import NewsApiClient
from concurrent import futures


sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")

def sent_score(sentiment):
    print('Sentiment : ' ,sentiment)
    if sentiment['label'] == 'POSITIVE':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']


def loader():
    X_path = 'X_scaler.pkl'
    y_path = 'y_scaler.pkl'
    model_path = 'models/LSTM-ETH.h5'
    
    with open(X_path, 'rb') as file:
        X_scaler = pickle.load(file)

    with open(y_path, 'rb') as file:
        y_scaler = pickle.load(file)
        
    model = load_model(model_path)
    
    return X_scaler, y_scaler, model



def trader(curr_balance, coin_thresh):

    coinapi_key = "58D5FA07-DB38-45E1-94CA-DA61809F6804"
    newz_key = "7debe7c0ff1e47b3a2d555f0a189fa87"
    
    profit = 0
    enter_price = 0
    currency_held = 0
    confidence = 0
    in_type = None
    news_time_url = None


    coin_name = 'ethereum'
    coin_cg = 'ethereum'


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

        from_date = datetime.datetime.now() - datetime.timedelta(days=7)
        from_date = from_date.strftime("%Y-%m-%d")
        from_date
            
        to_date = datetime.datetime.now() - datetime.timedelta(days=1)
        to_date = to_date.strftime("%Y-%m-%d")
        to_date

        newsapi = NewsApiClient(api_key=newz_key)

        newz = newsapi.get_everything(q='ethereum',from_param = from_date,to = to_date ,domains = 'cointelegraph.com', language = 'en')

        data = pd.DataFrame(columns = ['Date', 'News'])

        date_list = []
        news_list = []
        for i in newz['articles']:
            date_list.append(i['publishedAt'].split('T')[0])
            news_list.append(i['description'])

        data['Date'] = date_list
        data['News'] = news_list
        data['Date'] = pd.to_datetime(data['Date'])


        sentiment = []
        num=0
        total = len(data)
        workers = 4
                
        with futures.ThreadPoolExecutor(max_workers = workers) as executor:
            future_results = [executor.submit(sentiment_analysis, text) for text in data['News']]
            for future in futures.as_completed(future_results):
                result = future.result()
                sentiment.append(result)


        data['sentiment'] = sentiment
        data['sentiment_type'] = data['sentiment'].apply(lambda x: x[0]['label'].lower())
        data['score'] = data['sentiment'].apply(lambda x: x[0]['score'])

        grouped_data = data.groupby(['Date', 'sentiment_type']).agg(
            avg_score=('score', 'mean'),
            count_instances=('sentiment_type', 'count')
        ).reset_index()
        pivot_df1 = grouped_data.pivot(index='Date', columns='sentiment_type', values='avg_score').reset_index()
        pivot_df1 = pivot_df1.rename(columns = {'Date' : 'Date', 
                                                'negative':'avg_negative_score',
                                                'positive':'avg_positive_score'
                                            }
                                    )
        pivot_df2 = grouped_data.pivot(index='Date', columns='sentiment_type', values='count_instances').reset_index()
        pivot_df2 = pivot_df2.rename(columns = {'Date' : 'Date', 
                                                'negative':'negative_count',
                                                'positive':'positive_count'
                                            }
                                    )
        final_review_data = pd.merge(pivot_df1,pivot_df2, on = 'Date')

        def apply_conditions(row):
            return row['avg_positive_score'] if row['avg_positive_score'] > row['avg_negative_score'] else -1*row['avg_negative_score']
            
        final_review_data['sent_score'] = final_review_data.apply(apply_conditions,axis = 1)

        url = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_ETH_USD/history?period_id=1DAY&time_start={}T00:00:00'.format(from_date)
        headers = {'X-CoinAPI-Key' : coinapi_key}
        response = requests.get(url, headers=headers)

        price_data = pd.DataFrame(columns = ['Date', 'Open', 'High', 'Low', 'Close'])
        p_open = []
        p_high = []
        p_low = []
        p_close = []
        p_date = []
        for i in response.json():
            p_date.append(i['time_period_start'].split('T')[0])
            p_open.append(i['price_open'])
            p_close.append(i['price_close'])
            p_high.append(i['price_high'])
            p_low.append(i['price_low'])


        price_data['Date'] = p_date
        price_data['Date'] = pd.to_datetime(price_data['Date'])
        price_data['High'] = p_high
        price_data['Low'] = p_low
        price_data['Close'] = p_close
        price_data['Open'] = p_open

        final_data = price_data.merge(final_review_data, on= 'Date')
        final_data = final_data[[ 'Open', 'High', 'Low', 'Close', 'sent_score']]
        final_data = final_data.fillna(0)
        X = final_data[['Open', 'High', 'Low', 'sent_score']].values

        X_scaler, y_scaler, model = loader()

        X_final = X_scaler.transform(X)
        X_final = X_final.reshape(1,7,4)
        y_ = model.predict(X_final)
        y_ = y_scaler.inverse_transform(y_)      
        pred_price = y_[0][0]


        curr_price = cg.get_price(coin_cg, "usd")[coin_cg]['usd']

        ##COIN CHANGE
        print('{} Predicted Price: ${:.5f}'.format(coin_name.upper(),pred_price))
        print('{} Current Price: ${:.5f}'.format(coin_name.upper(),curr_price))


                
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
            if curr_balance >0 and pred_price < curr_price:
                enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                profit = curr_price - pred_price
                profit = profit - (profit * 0.2)
                enter_price = curr_price

                log += 'Entry:- {}; Short; Amount: ${:.4f}; Entry_price: ${:.2f}; Stoploos: 10%; Expected_price: ${:.2f}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

                currency_held = curr_balance / enter_price
                curr_balance = 0
                in_type = 0

            ## Conditions for Long buying
            elif curr_balance >0 and pred_price >= curr_price:

                enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                profit = pred_price - curr_price
                profit = profit - (profit * 0.2)
                enter_price = curr_price

                log += 'Entry:- {}; Long; Amount: ${:.4f}; Entry_price: ${:.2f}; Stoploos: 10%; Expected_price: ${:.2f}'.format(enter_time,curr_balance,curr_price, curr_price + profit) 

                currency_held = curr_balance / enter_price
                curr_balance = 0
                in_type = 1


            else:

                # stoploss = 10% or 0.1

                ## Conditions for Short Selling
                if in_type == 0:
                    if curr_price >= enter_price + (enter_price * 0.01):

                        curr_balance = currency_held * curr_price
                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        total_profit += (enter_price - curr_price)
                        log += "Exit: {}; Short; Amount: ${:.4f}; Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price, curr_price - enter_price, (curr_price - enter_price)/100,total_profit)


                    elif curr_price <= enter_price - profit:

                        curr_balance = currency_held * curr_price
                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        total_profit += (enter_price - curr_price)
                        log += "Exit: {}; Short; Amount: ${:.4f}; Price: ${:.2f}; Profit: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price, enter_price - curr_price, (enter_price - curr_price)/100,total_profit)
                        

                    else:
                        log+= 'Current Price: ${:.4f}'.format(curr_price)



                ## Conditions for Long Selling
                elif in_type == 1:
                    if curr_price <= enter_price - (enter_price * 0.01):

                        curr_balance = currency_held * curr_price
                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        total_profit += (curr_price - enter_price)
                        log += "Exit: {}; Long; Amount: ${:.4f}; Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price,enter_price - curr_price, (enter_price - curr_price)/100,total_profit)
                        

                    elif curr_price >= enter_price + profit:

                        curr_balance = currency_held * curr_price
                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        total_profit += (curr_price - enter_price)
                        log += "Exit: {}; Long; Amount: ${:.4f}; Price: ${:.2f}; Profit: ${}({}%); Total Profit; ${}".format(exit_time,curr_balance, curr_price, curr_price - enter_price, (curr_price - enter_price)/100,total_profit)
                        
                        
                    else:
                        log+= 'Current Price: ${:.4f}'.format(curr_price)

      
            print(log)
            ##COIN_CHANGE
            file_path = 'log/{}/'.format(coin_name) + time_str.split()[0] + ' log.txt'
            with open(file_path,'a') as file:
                file.write(log+'\n')

            file_path = 'log/common_log/' + time_str.split()[0] + ' log.txt'
            log = coin_name.upper() +': ' +  log
            with open(file_path,'a') as file:
                file.write(log+'\n')
            
            time.sleep(150)
    
    return curr_balance

trader(100, 20)
