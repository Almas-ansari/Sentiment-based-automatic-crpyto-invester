import datetime
import pytz

import yfinance as yf
import datetime

from newsapi import NewsApiClient
newz_key = "7debe7c0ff1e47b3a2d555f0a189fa87"

def scrape_bitcoin_news():
    news_list = []

    tz = pytz.timezone('Etc/GMT+1')
    curr_datetime = datetime.datetime.now(tz)

    news_datetime = datetime.datetime.now(tz) - datetime.timedelta(days=1)
    
    curr_date = curr_datetime.date()
    curr_date = str(curr_date)
    
    news_date = news_datetime.date()
    news_date = str(news_date)

    newsapi = NewsApiClient(api_key=newz_key)
    newz = newsapi.get_everything(q='bitcoin',from_param = news_date ,domains = 'cointelegraph.com', language = 'en')

    for article in newz['articles']:
        title = article['title']
        
        news_list.append({
            'Title': title,
            'Date': curr_date
            })
    return news_list




def price_scrape():

    df = yf.Ticker("BTC-USD").history(period = "1D" )
    date = df.index[0].date()
    date_string = date.strftime("%Y-%m-%d")

    price = {
        'Date' : date_string,
        'Open': df['Open'][0],
        'High': df['High'][0],
        'Low': df['Low'][0],
        'Close': df['Close'][0],
        'Adj Close': df['Close'][0],
        'Volume': df['Volume'][0]
    }

    return [price]