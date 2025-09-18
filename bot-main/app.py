from flask import Flask, render_template, request, redirect, url_for, session
import pandas as pd
from utils.news_prep import news_prep
from utils.price_prep import price_prep
from utils.merge import merge
from utils.to_array import data_to_array
from utils.predict import predict
from keras.models import load_model
import schedule
import time

#from utils.test import get_time

from utils.data import scrape_bitcoin_news
from utils.data import price_scrape



app = Flask(__name__)

MODEL_PATH = 'models/model2.h5'

@app.after_request
def add_header(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


@app.route('/', methods=['GET','POST'])
def index():
    if request.method == 'GET' or request.method == 'POST':
        #Success
        news = scrape_bitcoin_news()
        price = price_scrape()

        news = pd.DataFrame(news)
        price = pd.DataFrame(price)

        f_news = news_prep(news)
        f_price = price_prep(price)

        final_data = merge(f_news,f_price)
        X,y = data_to_array(final_data)
        
        model = load_model(MODEL_PATH)
        predicted = predict(model,X,y)
        
        final_output = str(predicted[0][0])

        '''
        user_input1 = request.form['user_news']
        news = pd.DataFrame([user_input1.split(',')],columns = ['Title','Date'])

        user_input2 = request.form['user_price']
        '''

        return render_template('index.html', output=final_output)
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


