import requests
from transformers import pipeline
from pycoingecko import CoinGeckoAPI
import pickle
import numpy as np
from keras.models import load_model
import datetime
import time
import os
import pandas as pd
import pandas_ta as ta
import threading
import binance
import pandas as pd
from binance.client import Client
from binance.enums import SIDE_BUY, SIDE_SELL, TIME_IN_FORCE_GTC, ORDER_TYPE_MARKET
from dotenv import load_dotenv


def configure():
    load_dotenv()

configure()

binance_api_key = os.getenv('binance_api_key')
binance_api_secret = os.getenv('binance_api_secret')
coinapi_key = os.getenv('coinapi_key')
news_api_key = os.getenv('news_api_key')

client = Client(binance_api_key, binance_api_secret)

##DECLARE LEVERAGE
#new_lvrg = 1
#client.futures_change_leverage(leverage=new_lvrg)

sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english", padding="max_length", truncation=True)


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


##FIBONACCI FUNTIONS

def get_klines_iter(symbol, interval, start, end, limit=5000):
    df = pd.DataFrame()
    startDate = end
    while startDate>start:
        url = 'https://api.binance.com/api/v3/klines?symbol=' + symbol + '&interval=' + interval + '&limit=180'
        if startDate is not None:
            url += '&endTime=' + str(startDate)
        
        df2 = pd.read_json(url)
        df2.columns = ['Opentime', 'Open', 'High', 'Low', 'Close', 'Volume', 'Closetime', 'Quote asset volume', 'Number of trades','Taker by base', 'Taker buy quote', 'Ignore']
        df = pd.concat([df2, df], axis=0, ignore_index=True, keys=None)
        startDate = df.Opentime[0]   
    df.reset_index(drop=True, inplace=True)    
    return df 

def GetHistoricalData(howLong, symbol):
    # Calculate the timestamps for the binance api function
    untilThisDate = datetime.datetime.now()
    sinceThisDate = untilThisDate - datetime.timedelta(days = howLong)
    # Execute the query from binance - timestamps must be converted to strings !
    candle = client.get_historical_klines(symbol, Client.KLINE_INTERVAL_1MINUTE, str(sinceThisDate), str(untilThisDate))

    # Create a dataframe to label all the columns returned by binance so we work with them later.
    df = pd.DataFrame(candle, columns=['dateTime', 'open', 'high', 'low', 'close', 'volume', 'closeTime', 'quoteAssetVolume', 'numberOfTrades', 'takerBuyBaseVol', 'takerBuyQuoteVol', 'ignore'])
    # as timestamp is returned in ms, let us convert this back to proper timestamps.
    df.dateTime = pd.to_datetime(df.dateTime, unit='ms')
    df.set_index('dateTime', inplace=True)

    # Get rid of columns we do not need
    df = df.drop(['closeTime', 'quoteAssetVolume', 'numberOfTrades', 'takerBuyBaseVol','takerBuyQuoteVol', 'ignore'], axis=1)

    return df

def generate_signal(df,l,backcandles, gap, zone_threshold, price_diff_threshold):
    max_price = df.high[l-backcandles:l-gap].max()
    min_price = df.low[l-backcandles:l-gap].min()
    index_max = df.high[l-backcandles:l-gap].idxmax()
    index_min = df.low[l-backcandles:l-gap].idxmin()
    price_diff = max_price - min_price

    if (df.EMASignal[l] == 2 
        and (index_min < index_max) 
        and price_diff>price_diff_threshold): 
        l1 = max_price - 0.62 * price_diff # position entry 0.62
        l2 = max_price - 0.78 * price_diff # SL 0.78
        l3 = max_price - 0. * price_diff # TP
        if abs(df.close[l]-l1) < zone_threshold and df.high[l-gap:l].min()>l1:
            return (2, l2, l3, index_min, index_max)
        else:
            return (0,0,0,0,0)
        
    elif (df.EMASignal[l] == 1 
          and (index_min > index_max) 
          and price_diff>price_diff_threshold): 
        l1 = min_price + 0.62 * price_diff # position entry 0.62
        l2 = min_price + 0.78 * price_diff # SL 0.78
        l3 = min_price + 0. * price_diff # TP
        if abs(df.close[l]-l1) < zone_threshold and df.low[l-gap:l].max()<l1:
            return (1, l2, l3, index_min, index_max)
        else:
            return (0,0,0,0,0)
    
    else:
        return (0,0,0,0,0)



def trader(curr_balance, news_url, coin_name, coin_news_price, coin_thresh, coin_binance, binance_qty_precision, binance_price_precision):
    profit = 0
    enter_price = 0
    currency_held = 0
    confidence = 0
    in_type = None
    news_time_url = None
    
    price_url = 'https://api.binance.com/api/v3/ticker/price?symbol=' + coin_binance
    
    ##VARIABLES TO HOLD NEWS INFORMATION
    news_data = None
    news = None
    news_timstamp = None
    
    #Current Price
    cg = CoinGeckoAPI()
    x = 0

    curr_price = float(requests.get(price_url).json()['price'])
    coin_thresh = round((curr_price/100) * coin_thresh, binance_price_precision)
    while True:
        
        enter_time = None #For exiting trade in 3hours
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
                    print(coin_name.upper(), "NEWS : ",news)
                    news_timestamp = curr_news_timestamp
                    break

            ##CIPPING NEWS IF NEWS TOO LONG
            try:
                if len(news.split()) >= 512:
                    news = ' '.join(news.split()[:500])
            except:
                print(coin_name.upper(), 'No news found')
                time.sleep(300)
                continue

            #News Sentiment
            sentiment = sentiment_analysis(news)
            score = sent_score(sentiment[0])

            #Current Price
            ##COIN_CHANGE
            curr_price = float(requests.get(price_url).json()['price'])
            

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

                
            if abs(curr_price-pred_price) < coin_thresh:
                log += 'Price diffrence is less ie : {}'.format(coin_thresh)
                print(log)
                
                ##COIN_CHANGE
                file_path = 'log/{}/'.format(coin_name.upper()) + time_str.split()[0] + ' log.txt'
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                    

                file_path = 'log/common_log/' + time_str.split()[0] + ' log.txt'
                log = coin_name.upper() +': ' +  log
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                #Wait for 5 minutes
                time.sleep(300)
                continue
            
            elif confidence <= 0:
                log += '{} Current News is not reliable; news time: {}'.format(coin_name.upper(), news_timestamp)
                print(log)
                
                ##COIN_CHANGE
                file_path = 'log/{}/'.format(coin_name.upper()) + time_str.split()[0] + ' log.txt'
                with open(file_path,'a') as file:
                    file.write(log+'\n')

                
                file_path = 'log/common_log/' + time_str.split()[0] + ' log.txt'
                log = coin_name.upper() +': ' +  log
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                    
                #Wait for 5 minutes
                time.sleep(300)
                continue
            
            df = GetHistoricalData(1,coin_binance)
            df=df[df['volume']!=0]
            df = df.astype(float)
            df['RSI'] = ta.rsi(df.close, length=12)
            df['EMA'] = ta.ema(df.close, length=60)
            EMAsignal = [0]*len(df)
            backcandles = 15

            for row in range(backcandles, len(df)):
                upt = 1
                dnt = 1
                for i in range(row-backcandles, row+1):
                    if max(df.open[i], df.close[i])>=df.EMA[i]:
                        dnt=0
                    if min(df.open[i], df.close[i])<=df.EMA[i]:
                        upt=0
                if upt==1 and dnt==1:
                    EMAsignal[row]=3
                elif upt==1:
                    EMAsignal[row]=2
                elif dnt==1:
                    EMAsignal[row]=1
            df['EMASignal'] = EMAsignal
            gap_candles = 30
            backcandles = 120
            zone_threshold = 0.03
            price_diff_threshold = (curr_price/100) * 5 
            fibonacci = generate_signal(df, len(df)-1, backcandles, gap_candles, zone_threshold, price_diff_threshold)
            
            if fibonacci[0] == 0:
                log += '{} Fibonacci did not detect dependable trend'.format(coin_name.upper())
                print(log)

                ##COIN_CHANGE
                file_path = 'log/{}/'.format(coin_name.upper()) + time_str.split()[0] + ' log.txt'
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                file_path = 'log/common_log/' + time_str.split()[0] + ' log.txt'
                log = coin_name.upper() +': ' +  log
                with open(file_path,'a') as file:
                    file.write(log+'\n')
                
                time.sleep(300)
                continue
            else:
                #fibo_in_type description: 1 == short signal, 2 == long signal
                fibo_in_type = fibonacci[0]
                fibo_stoploss = fibonacci[1]
                fibo_target_price = fibonacci[2]
                pred_price = (pred_price + fibo_target_price)/2
                break
                
        while True:
            #Current Price
            ##COIN_CHANGE
            curr_price = float(requests.get(price_url).json()['price'])
            
            #Log declaration
            log = ''
            curr_time = datetime.datetime.now()
            time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")

            log += time_str + ' '
            
            
            ## Conditions for short buying
            if curr_balance >0 and pred_price < curr_price and fibo_in_type == 1:
                profit = curr_price - pred_price
                profit = profit - (profit * 0.1)
                enter_price = curr_price

                currency_held = curr_balance / enter_price
                stop_price = fibo_stoploss

                 ##CODE TO PLACE ORDER
                client.futures_create_order(
                    symbol = coin_binance,
                    side = 'SELL',
                    type = 'MARKET', 
                    # timeInForce = 'GTC', #GOD TILL CANCEL
                    # stopPrice = round(stop_price, binance_price_precision),
                    # price = round(curr_price, binance_price_precision),
                    quantity = round(currency_held, binance_qty_precision)
                    )
                ##CODE FOR STOP LOSS
                client.futures_create_order(
                    symbol = coin_binance,
                    side = 'BUY',
                    type = 'STOP', 
                    # timeInForce = 'GTC', #GOD TILL CANCEL
                    stopPrice = round(stop_price, binance_price_precision),
                    price = round(curr_price, binance_price_precision),
                    quantity = round(currency_held, binance_qty_precision)
                    )
                ##CODE FOR TAKE Profit
                client.futures_create_order(
                    symbol = coin_binance,
                    side = 'BUY',
                    type = 'TAKE_PROFIT', 
                    # timeInForce = 'GTC', #GOD TILL CANCEL
                    stopPrice = round(pred_price, binance_price_precision),
                    price = round(curr_price, binance_price_precision),
                    quantity = round(currency_held, binance_qty_precision)
                    )
                
                enter_time = datetime.datetime.now()
                enter_time_str = enter_time.strftime("%Y-%m-%d %H:%M:%S")
                log += 'Entry:- {}; Short; Amount: ${:.4f}; Entry_price: ${:.2f}; Stoploos: 10%; Expected_price: ${:.2f}'.format(enter_time_str,curr_balance,curr_price, curr_price - profit) 

                curr_balance = 0
                in_type = 0

            ## Conditions for Long buying
            elif curr_balance >0 and pred_price >= curr_price and fibo_in_type == 2:


                profit = pred_price - curr_price
                profit = profit - (profit * 0.1)
                enter_price = curr_price

                currency_held = curr_balance / enter_price
                stop_price = fibo_stoploss

                ##CODE TO PLACE ORDER                
                client.futures_create_order(
                    symbol = coin_binance,
                    side = 'BUY',
                    type = 'MARKET', 
                    # timeInForce = 'GTC', #GOD TILL CANCEL
                    # stopPrice = round(stop_price, binance_price_precision),
                    # price = round(curr_price, binance_price_precision),
                    quantity = round(currency_held, binance_qty_precision)
                    )
                
                ##CODE FOR STOP LOSS
                client.futures_create_order(
                    symbol = coin_binance,
                    side = 'SELL',
                    type = 'STOP', 
                    # timeInForce = 'GTC', #GOD TILL CANCEL
                    stopPrice = round(stop_price, binance_price_precision),
                    price = round(curr_price, binance_price_precision),
                    quantity = round(currency_held, binance_qty_precision)
                    )
                ##CODE FOR TAKE Profit
                client.futures_create_order(
                    symbol = coin_binance,
                    side = 'SELL',
                    type = 'TAKE_PROFIT', 
                    # timeInForce = 'GTC', #GOD TILL CANCEL
                    stopPrice = round(pred_price, binance_price_precision),
                    price = round(curr_price, binance_price_precision),
                    quantity = round(currency_held, binance_qty_precision)
                    )

                
                enter_time = datetime.datetime.now()
                enter_time_str = enter_time.strftime("%Y-%m-%d %H:%M:%S")
                log += 'Entry:- {}; Long; Amount: ${:.4f}; Entry_price: ${:.2f}; Stoploos: 10%; Expected_price: ${:.2f}'.format(enter_time_str,curr_balance,curr_price, curr_price + profit) 

                
                curr_balance = 0
                in_type = 1


            else:

                # stoploss = 10% or 0.1

                ## Conditions for Short Selling
                if in_type == 0:
                    
                    exit_time = datetime.datetime.now()
                    exit_time_str = exit_time.strftime("%Y-%m-%d %H:%M:%S")
                    time_difference = exit_time - enter_time
                    hours_difference = time_difference.total_seconds() / 3600
                    
                    if hours_difference >= 3:
                        client.futures_create_order(
                            symbol = coin_binance,
                            side = 'BUY',
                            quantity = round(currency_held, binance_qty_precision),
                            type = 'MARKET'
                            )
                        
                        if curr_price >= enter_price:
                            p = (enter_price* currency_held) - (currency_held*curr_price)
                            total_profit += p
                            curr_balance = (currency_held * enter_price) + p
                            log += "Exit: {}; Short; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time_str,curr_balance, curr_price,enter_price, -p, (-p)/(currency_held * enter_price),total_profit)
                        
                        else:
                            p = (enter_price * currency_held) - (currency_held * curr_price)
                            total_profit += p
                            curr_balance = (currency_held * enter_price) + p
                            log += "Exit: {}; Short; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Profit: ${}({}%); Total Profit: ${}".format(exit_time_str,curr_balance, curr_price,enter_price, p, (p)/(currency_held * enter_price),total_profit)

                            
                    ## STOP LOSS CONDITION
                    elif curr_price >= fibo_stoploss:
                        p = (enter_price* currency_held) - (currency_held*curr_price)
                        total_profit += p
                        curr_balance = (currency_held * enter_price) + p

                        log += "Exit: {}; Short; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time_str,curr_balance, curr_price,enter_price, -p, (-p)/(currency_held * enter_price),total_profit)


                    ## PROFIT CONDITION
                    elif curr_price <= enter_price - profit:                        
                        p = (enter_price * currency_held) - (currency_held * curr_price)
                        total_profit += p
                        curr_balance = (currency_held * enter_price) + p

                        client.futures_create_order(
                            symbol = coin_binance,
                            side = 'BUY',
                            quantity = round(currency_held, binance_qty_precision),
                            type = 'MARKET'
                            )

                        log += "Exit: {}; Short; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Profit: ${}({}%); Total Profit: ${}".format(exit_time_str,curr_balance, curr_price,enter_price, p, (p)/(currency_held * enter_price),total_profit)
                        

                    else:
                        log+= 'Current Price: ${:.4f}'.format(curr_price)



                ## Conditions for Long Selling
                elif in_type == 1:
                    
                    exit_time = datetime.datetime.now()
                    exit_time_str = exit_time.strftime("%Y-%m-%d %H:%M:%S")
                    time_difference = exit_time - enter_time
                    hours_difference = time_difference.total_seconds() / 3600
                    
                    if hours_difference >= 3:
                        client.futures_create_order(
                            symbol = coin_binance,
                            side = 'BUY',
                            quantity = round(currency_held, binance_qty_precision),
                            type = 'MARKET'
                            )
                        
                        if curr_price <= enter_price:
                            p = (curr_price *currency_held) - (currency_held * enter_price)
                            total_profit += p
                            curr_balance = (currency_held * enter_price) + p
                            sell_price = enter_price - (enter_price * 0.1) # Replace with your predicted sell price
                            log += "Exit: {}; Long; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time_str,curr_balance, curr_price, enter_price, -p, (-p)/(currency_held * enter_price),total_profit)
    
                        else:
                            p = (curr_price * currency_held) - (currency_held * enter_price)
                            total_profit += p
                            curr_balance = (currency_held * enter_price) + p
                            sell_price = enter_price - (enter_price * 0.1) # Replace with your predicted sell price
                            log += "Exit: {}; Long; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Profit: ${}({}%); Total Profit; ${}".format(exit_time_str,curr_balance, curr_price, enter_price, p, (p)/(currency_held * enter_price),total_profit)
    
                    
                    ## STOP LOSS CONDITION
                    if curr_price <= fibo_stoploss:                        
                        p = (curr_price *currency_held) - (currency_held * enter_price)
                        total_profit += p
                        curr_balance = (currency_held * enter_price) + p
                        sell_price = enter_price - (enter_price * 0.1) # Replace with your predicted sell price
                        log += "Exit: {}; Long; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Loss: ${}({}%); Total Profit: ${}".format(exit_time_str,curr_balance, curr_price, enter_price, -p, (-p)/(currency_held * enter_price),total_profit)
                        

                    ## PROFIT CONDITION
                    elif curr_price >= enter_price + profit:
                        p = (curr_price * currency_held) - (currency_held * enter_price)
                        total_profit += p
                        curr_balance = (currency_held * enter_price) + p        
                        client.futures_create_order(
                            symbol = coin_binance,
                            side = 'SELL',
                            quantity = round(currency_held, binance_qty_precision),
                            type = 'MARKET'
                            )
                        
                        log += "Exit: {}; Long; Amount: ${:.4f}; Current Price: ${:.2f}; Enter Price: ${:.2f}; Profit: ${}({}%); Total Profit; ${}".format(exit_time_str,curr_balance, curr_price, enter_price, p, (p)/(currency_held * enter_price),total_profit)
                        

                    else:
                        log+= 'Current Price: ${:.4f}'.format(curr_price)

      
            print(log)
            ##COIN_CHANGE
            file_path = 'log/{}/'.format(coin_name.upper()) + time_str.split()[0] + ' log.txt'
            with open(file_path,'a') as file:
                file.write(log+'\n')

            file_path = 'log/common_log/' + time_str.split()[0] + ' log.txt'
            log = coin_name.upper() +': ' +  log
            with open(file_path,'a') as file:
                file.write(log+'\n')
            
            time.sleep(150)
    
    return curr_balance


bitcoin_cg = 'bitcoin'
bitcoin_name = 'bitcoin'
bitcoin_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_BTC_USD/history?period_id=1MIN&time_start='
bitcoin_url = 'https://newsdata.io/api/1/news?apikey=' + news_api_key + '&q=bitcoin%20and%20crypto&language=en&category=business,politics,technology,top,world'
bitcoin_thresh=0.07
bitcoin_binance = "BTCUSDT"
bitcoin_binance_qty_precision = 5
bitcoin_binance_price_precision = 2

polygon_cg = 'matic-network'
polygon_name = 'polygon'
polygon_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_MATIC_USD/history?period_id=1MIN&time_start='
polygon_url = "https://newsdata.io/api/1/news?apikey=" + news_api_key + "&q=polygon-coin&language=en&category=business,technology,top,world"
polygon_thresh = 0.3
polygon_binance = "MATICUSDT"
polygon_binance_qty_precision = 1
polygon_binance_price_precision = 4

xrp_cg = 'ripple'
xrp_name = 'xrp'
xrp_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_XRP_USD/history?period_id=1MIN&time_start='
xrp_url = "https://newsdata.io/api/1/news?apikey=" + news_api_key + "&q=xrp-coin&language=en&category=business,politics,technology,top,world "
xrp_thresh=0.3
xrp_binance = 'XRPUSDT'
xrp_binance_qty_precision = 0
xrp_binance_price_precision = 4

bnb_cg = 'binancecoin'
bnb_name = 'bnb'
bnb_news_p = 'https://rest.coinapi.io/v1/ohlcv/BINANCE_SPOT_BNB_USDC/history?period_id=1MIN&time_start='
bnb_url = "https://newsdata.io/api/1/news?apikey=" + news_api_key + "&q=bnb&language=en&category=business,politics,technology,top,world"
bnb_thresh=0.1
bnb_binance = 'BNBUSDT'
bnb_binance_qty_precision = 2
bnb_binance_price_precision = 3


eth_cg = 'ethereum'
eth_name = 'eth'
eth_news_p= 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_ETH_USD/history?period_id=1MIN&time_start='
eth_url = "https://newsdata.io/api/1/news?apikey=" + news_api_key + "&q=ethereum&language=en&category=business,politics,technology,top,world "
eth_thresh=0.09
eth_binance = 'ETHUSDT'
eth_binance_qty_precision = 3
eth_binance_price_precision = 2


sol_cg = 'solana'
sol_name = 'sol'
sol_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_SOL_USD/history?period_id=1MIN&time_start='
sol_url = "https://newsdata.io/api/1/news?apikey=" + news_api_key + "&q=solana-coin&language=en&category=business,technology "
sol_thresh = 0.15
sol_binance = 'SOLUSDT'
sol_binance_qty_precision = 0
sol_binance_price_precision = 3


ada_cg = 'cardano'
ada_name = 'ada'
ada_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_ADA_USD/history?period_id=1MIN&time_start='
ada_url = "https://newsdata.io/api/1/news?apikey=" + news_api_key + "&q=cardano-coin&language=en&category=business,technology "
ada_thresh = 0.05
ada_binance = 'ADAUSDT'
ada_binance_qty_precision = 0
ada_binance_price_precision = 4


ltc_cg = 'litecoin'
ltc_name = 'ltc'
ltc_news_p = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_LTC_USD/history?period_id=1MIN&time_start='
ltc_url = "https://newsdata.io/api/1/news?apikey=" + news_api_key + "&q=litecoin&language=en&category=business,technology "
ltc_thresh = 0.15
ltc_binance = 'LTCUSDT'
ltc_binance_qty_precision = 3
ltc_binance_price_precision = 2



amount = 100


thread1 = threading.Thread(target=trader, args = (amount, bitcoin_url, bitcoin_name, bitcoin_news_p, bitcoin_thresh, bitcoin_binance, bitcoin_binance_qty_precision, bitcoin_binance_price_precision))
thread2 = threading.Thread(target=trader, args = (amount, polygon_url, polygon_name, polygon_news_p, polygon_thresh, polygon_binance, polygon_binance_qty_precision, polygon_binance_price_precision))
thread3 = threading.Thread(target=trader, args = (amount, xrp_url, xrp_name, xrp_news_p, xrp_thresh, xrp_binance, xrp_binance_qty_precision, xrp_binance_price_precision))
thread4 = threading.Thread(target=trader, args = (amount, eth_url, eth_name, eth_news_p, eth_thresh,  eth_binance, eth_binance_qty_precision, eth_binance_price_precision))
thread5 = threading.Thread(target=trader, args = (amount, bnb_url, bnb_name, bnb_news_p, bnb_thresh,  bnb_binance, bnb_binance_qty_precision, bnb_binance_price_precision))
thread6 = threading.Thread(target=trader, args = (amount, sol_url, sol_name, sol_news_p, sol_thresh,  sol_binance, sol_binance_qty_precision, sol_binance_price_precision))
thread7 = threading.Thread(target=trader, args = (amount, ada_url, ada_name, ada_news_p, ada_thresh,  ada_binance, ada_binance_qty_precision, ada_binance_price_precision))
thread8 = threading.Thread(target=trader, args = (amount, ltc_url, ltc_name, ltc_news_p, ltc_thresh,  ltc_binance, ltc_binance_qty_precision, ltc_binance_price_precision))
 


thread1.start()
thread2.start()
thread3.start()
thread4.start()
thread5.start()
thread6.start()
thread7.start()
thread8.start()

#thread1.join()
#thread2.join()
#thread3.join()
#thread4.join()
#thread5.join()
#thread6.join()
#thread7.join()
#thread8.join()