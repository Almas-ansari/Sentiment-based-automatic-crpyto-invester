from flask import Flask, render_template, request
import requests
import schedule
import time
from transformers import pipeline
import yfinance as yf
import numpy as np
import pickle
from keras.models import load_model
from pycoingecko import CoinGeckoAPI
import datetime


app = Flask(__name__)

with open('X_scaler.pkl', 'rb') as file:
    X_scaler = pickle.load(file)

with open('y_scaler.pkl', 'rb') as file:
    y_scaler = pickle.load(file)

url = 'https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=bitcoin%20and%20crypto&language=en&category=business,politics,technology,top,world '
ticker = "BTC-USD"

def sent_score(sentiment):
    print('Sentiment : ' ,sentiment)
    if sentiment['label'] == 'POSITIVE':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']
    


@app.route('/', methods=['GET','POST'])
def index():
    if request.method == 'GET' or request.method == 'POST':
        #Success

        response = requests.get(url)

        for i in range(0,100):
            news = response.json()['results'][i]['description']
            news_timestamp = response.json()['results'][i]['pubDate']
            if news!= None:
                break
                
                
        sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")
        sentiment = sentiment_analysis(news)
        score = sent_score(sentiment[0])

        op = yf.Ticker(ticker).info['open']
        #high = yf.Ticker(ticker).info['dayHigh']
        #low = yf.Ticker(ticker).info['dayLow']
        #volume = yf.Ticker(ticker).info['volume']
        
        cg = CoinGeckoAPI()
        curr_price = cg.get_price("bitcoin", "usd")['bitcoin']['usd']
        
        #To get price at news_timestamp
        coinapi_key = "58D5FA07-DB38-45E1-94CA-DA61809F6804"
        news_time_url = 'T'.join(news_timestamp.split())
        p_url = 'https://rest.coinapi.io/v1/ohlcv/BITSTAMP_SPOT_BTC_USD/history?period_id=1MIN&time_start='
        f_url = p_url + news_time_url
        
        headers = {'X-CoinAPI-Key' : coinapi_key}
        new_price_response = requests.get(f_url, headers=headers)
        
        #Price at time of news
        news_price = new_price_response.json()[0]['price_open']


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
        
        print('Time Difference in hours : ', time_difference)


        # Confidence Score

        #print(curr_price, news_price, final_output)
        confidence = ((curr_price - news_price) / (final_output - news_price)) * 100
        print('Confidence: ',confidence)

        '''
        user_input1 = request.form['user_news']
        news = pd.DataFrame([user_input1.split(',')],columns = ['Title','Date'])

        user_input2 = request.form['user_price']
        '''

        return render_template('index.html', output=str(final_output), news = news, price = str( op))
    return render_template('index.html')

def schedule_prediction():
    # Schedule the prediction function
    schedule.every(10).minutes.do(index)

if __name__ == '__main__':
    # Start the Flask application
    app.run(debug = True)

    schedule_prediction()
    # Schedule loop to execute the prediction function
    while True:
        schedule.run_pending()
        time.sleep(1)


