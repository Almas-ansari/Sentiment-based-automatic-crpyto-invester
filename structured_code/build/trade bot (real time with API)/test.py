from dotenv import load_dotenv
import os
import requests
from pybit.unified_trading import HTTP
#from transformers import pipeline
import binance
from binance.client import Client
from binance.enums import SIDE_BUY, SIDE_SELL, TIME_IN_FORCE_GTC, ORDER_TYPE_MARKET
from datetime import datetime

#sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english",padding="max_length", truncation=True)

def configure():
    load_dotenv()

configure()
news_api_key = os.getenv('news_api_key')

bitcoin_url = 'https://newsdata.io/api/1/news?apikey=' + news_api_key + '&q=bitcoin%20and%20crypto&language=en&category=business,politics,technology,top,world'

response = requests.get(bitcoin_url)
news_data = response.json()
news = news_data['results'][0]['description']
#sentiment = sentiment_analysis(news)
print(news)
#datetime_obj1 = datetime(2023, 10, 11, 10, 0, 0)  # Replace with your first datetime object
#datetime_obj2 = datetime(2023, 10, 11, 15, 30, 0)  # Replace with your second datetime object
#
## Calculate the time difference
#time_difference = datetime_obj2 - datetime_obj1
#
## Extract the hours component from the timedelta object
#hours_difference = time_difference.total_seconds() / 3600
#
#print(type(hours_difference))

#bybit_trade_key = os.getenv('bybit_trade_key')
#bybit_trade_secret = os.getenv('bybit_trade_secret')
#
#session = HTTP(api_key=bybit_trade_key,api_secret=bybit_trade_secret)

#response = session.place_order(
#    category = 'inverse',
#    symbol = 'MATICUSDT',
#    orderType = 'Market',
#    side = 'Sell',
#    qty = 12,
#    takeProfit = 0.49,
#    stopLoss = 0.52 
#    )

#print(session.get_instruments_info(category = 'inverse', symbol="LTCUSDT"))
#print(session.get_instruments_info(category = 'linear',  symbol="LTCUSDT"))
#


#import requests
#
#url = "https://api.binance.com/api/v3/ticker/price?symbol=ETHUSDT"
#data = requests.get(url).json()
#print(float(data['price']))
#binance_api_key = os.getenv('binance_api_key')
#binance_api_secret = os.getenv('binance_api_secret')
#
#client = Client(binance_api_key, binance_api_secret)
#info = client.get_exchange_info()
##print(info)
#
#for i in info['symbols']:
#    if i['symbol'] in ['ETHUSDT']:
#        print(i, '\n---------------------------------------------------------------------\n')

#bybit_trade_key = os.getenv('bybit_trade_key')
#bybit_trade_secret = os.getenv('bybit_trade_secret')
#
#session = HTTP(api_key=bybit_trade_key,api_secret=bybit_trade_secret)
#
#import datetime as dt
#start = int(dt.datetime(2023, 10, 13).timestamp()* 1000)
#response = session.get_mark_price_kline(category = 'linear',  symbol="BTCUSDT", interval=1, limit = 1).get('result')['list'][0][-1]
#
##response = requests.get('https://api.bybit.com/spot/v3/public/quote/ticker/price?symbol=BTCUSDT')
#print(float(response))