import requests
from transformers import pipeline
from pycoingecko import CoinGeckoAPI
import pickle
import numpy as np
from keras.models import load_model
import datetime
import time

from binance.client import Client
from binance.enums import SIDE_BUY, SIDE_SELL, TIME_IN_FORCE_GTC

api_key = 'oAeYW3jto5EsCIFcobk4VsJJlne5pOnCoqCUuCSBuU0rR8qO50lhHL8psKATYfff'  #this is test net key, put your own key 
api_secret = '9bmpKVVlXU5U4pmtZG4Kjm3MUL5afT0SbihLTKNAx6KBouVp7QYeVGVU1x9xjjl5'

client = Client(api_key, api_secret)


sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")



def sent_score(sentiment):
    print('Sentiment : ' ,sentiment)
    if sentiment['label'] == 'POSITIVE':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']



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
            coin_thresh = (curr_price * coin_thresh)/100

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

                
                file_path = 'log/common_log/' + time_str.split()[0] + ' log.txt'
                log = coin_name.upper() +': ' +  log
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                    
                #Wait for 5 minutes
                time.sleep(300)
                continue
                
            elif abs(curr_price-pred_price) <= coin_thresh:
                log += 'Price diffrence is less ie : {}'.format(coin_thresh)
                print(log)
                
                ##COIN_CHANGE
                file_path = 'log/{}/'.format(coin_name) + time_str.split()[0] + ' log.txt'
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                    

                file_path = 'log/common_log/' + time_str.split()[0] + ' log.txt'
                log = coin_name.upper() +': ' +  log
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                #Wait for 5 minutes
                time.sleep(300)
                continue
                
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
            if curr_balance >0 and pred_price < curr_price:
                enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                profit = curr_price - pred_price
                profit = profit - (profit * 0.1)
                enter_price = curr_price

                currency_held = curr_balance / enter_price
                stop_price = enter_price + (enter_price * 0.1)

                ##CODE TO PLACE ORDER
                symbol = "MATICUSDT"  # Replace with the desired trading pair
                quantity = currency_held  # Replace with the desired quantity to short
                order_type = ORDER_TYPE_MARKET  # Use MARKET for a market order, or specify other order types
                side = SIDE_SELL  # Use SIDE_SELL to open a short position
                order = client.create_order(symbol=symbol, quantity=quantity, side=side, type=order_type)

                log += 'Entry:- {}; Short; Amount: ${:.4f}; Entry_price: ${:.2f}; Stoploos: 10%; Expected_price: ${:.2f}'.format(enter_time,curr_balance,curr_price, curr_price - profit) 

                curr_balance = 0
                in_type = 0

            ## Conditions for Long buying
            elif curr_balance >0 and pred_price >= curr_price:

                enter_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                profit = pred_price - curr_price
                profit = profit - (profit * 0.1)
                enter_price = curr_price

                currency_held = curr_balance / enter_price
                stop_price = enter_price - (enter_price * 0.1)

                ##CODE TO PLACE ORDER
                symbol = "MATIC/USDT"  # Replace "COIN" with the symbol of the coin you want to trade
                quantity = curr_balance/curr_price        # The quantity of the coin you want to buy
                price = 0.0           # The price at which you want to buy the coin (set to 0 for market order)
                order = client.create_order(
                    symbol=symbol,
                    side=SIDE_BUY,
                    type='LIMIT',
                    timeInForce=TIME_IN_FORCE_GTC,
                    quantity=quantity,
                    price=str(price)
                )


                log += 'Entry:- {}; Long; Amount: ${:.4f}; Entry_price: ${:.2f}; Stoploos: 10%; Expected_price: ${:.2f}'.format(enter_time,curr_balance,curr_price, curr_price + profit) 

                
                curr_balance = 0
                in_type = 1


            else:

                # stoploss = 10% or 0.1

                ## Conditions for Short Selling
                if in_type == 0:
                    if curr_price >= enter_price + (enter_price * 0.1):

                        
                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        p = (enter_price* currency_held) - (currency_held*curr_price)
                        total_profit += p
                        curr_balance = (currency_held * enter_price) + p

                        symbol = "MATICUSDT"
                        side = SIDE_BUY  # Use SIDE_BUY to close a short position
                        order_type = ORDER_TYPE_MARKET
                        order = client.create_order(symbol=symbol, quantity=currency_held, side=side, type=order_type)

                        log += "Exit: {}; Short; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price,enter_price, -p, (-p)/(currency_held * enter_price),total_profit)


                    elif curr_price <= enter_price - profit:

                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        p = (enter_price * currency_held) - (currency_held * curr_price)
                        total_profit += p
                        curr_balance = (currency_held * enter_price) + p

                        symbol = "MATICUSDT"
                        side = SIDE_BUY  # Use SIDE_BUY to close a short position
                        order_type = ORDER_TYPE_MARKET
                        order = client.create_order(symbol=symbol, quantity=currency_held, side=side, type=order_type)

                        log += "Exit: {}; Short; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Profit: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price,enter_price, p, (p)/(currency_held * enter_price),total_profit)
                        

                    else:
                        log+= 'Current Price: ${:.4f}'.format(curr_price)



                ## Conditions for Long Selling
                elif in_type == 1:
                    if curr_price <= enter_price - (enter_price * 0.1):

                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        p = (curr_price *currency_held) - (currency_held * enter_price)
                        total_profit += p
                        curr_balance = (currency_held * enter_price) + p

                        sell_price = enter_price - (enter_price * 0.1) # Replace with your predicted sell price
                        sell_order = client.create_order(
                            symbol=symbol,
                            side=SIDE_SELL,
                            type='LIMIT',
                            timeInForce=TIME_IN_FORCE_GTC,
                            quantity=quantity,
                            price=str(sell_price)
                        )

                        log += "Exit: {}; Long; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time,curr_balance, curr_price, enter_price, -p, (-p)/(currency_held * enter_price),total_profit)
                        

                    elif curr_price >= enter_price + profit:

                        exit_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        p = (curr_price * currency_held) - (currency_held * enter_price)
                        total_profit += p
                        curr_balance = (currency_held * enter_price) + p

                        sell_price = enter_price - (enter_price * 0.1) # Replace with your predicted sell price
                        sell_order = client.create_order(
                            symbol=symbol,
                            side=SIDE_SELL,
                            type='LIMIT',
                            timeInForce=TIME_IN_FORCE_GTC,
                            quantity=quantity,
                            price=str(sell_price)
                        )
                        
                        log += "Exit: {}; Long; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Profit: ${}({}%); Total Profit; ${}".format(exit_time,curr_balance, curr_price, enter_price, p, (p)/(currency_held * enter_price),total_profit)
                        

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




polygon_cg = 'matic-network'
polygon_name = 'polygon'
polygon_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_MATIC_USD/history?period_id=1MIN&time_start='
polygon_url = "https://newsdata.io/api/1/news?apikey=pub_262195d9f79ee8ece0d3ed9a982c94114c205&q=matic-coin&language=en&category=business,technology "
polygon_thresh = 0.3


amount = 100


trader(amount, polygon_url, polygon_cg, polygon_name, polygon_news_p, polygon_thresh)
