from flask import Flask, render_template, request
import requests
import schedule
import time
from transformers import pipeline
import yfinance as yf
import numpy as np
import joblib

app = Flask(__name__)

MODEL_PATH = 'models/LR_model.pkl'

url = 'https://newsdata.io/api/1/news?apikey=pub_24442606e63489a00ba76db089aa54e61ceb3&q=bitcoin%20and%20crypto&language=en&category=business,politics,technology,top,world '
ticker = "BTC-USD"

def sent_score(sentiment):
    print(sentiment)
    if sentiment['label'] == 'positive':
        return sentiment['score']
    
    else:
        return -1 * sentiment['score']
    


@app.route('/', methods=['GET','POST'])
def index():
    if request.method == 'GET' or request.method == 'POST':
        #Success

        response = requests.get(url)

        news = response.json()['results'][0]['description']
        sentiment_analysis = pipeline("sentiment-analysis",model="siebert/sentiment-roberta-large-english")
        sentiment = sentiment_analysis(news)
        score = sent_score(sentiment[0])

        price = yf.Ticker(ticker).info['open']

        scaler = joblib.load('LR_scaler.pkl')

        f= np.array([price,score]).reshape(1,2)

        final = scaler.transform(f)


        
        model = joblib.load(MODEL_PATH)
        
        
        final_output = str(model.predict(final))

        '''
        user_input1 = request.form['user_news']
        news = pd.DataFrame([user_input1.split(',')],columns = ['Title','Date'])

        user_input2 = request.form['user_price']
        '''

        return render_template('index.html', output=final_output, news = news, price = str(price))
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


