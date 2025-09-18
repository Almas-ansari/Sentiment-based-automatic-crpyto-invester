from pycoingecko import CoinGeckoAPI
import requests
from keras.models import load_model
from bardapi import Bard
import nltk
import re
from nltk.corpus import stopwords
from nltk.stem.porter import PorterStemmer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.preprocessing.text import one_hot


token = 'aAgftihZawNxRYodT10XsuiaZnsdchYg5cvl7TmaOKxxngVuNraKA99S3qanzOsiCpBPug.'
bard = Bard(token=token)
model_path = 'LSTM_model.h5'

def text_pre(news):
    ps = PorterStemmer()
    corpus = []

    news = re.sub('[^a-zA-Z]', ' ', news)
    news = news.lower()
    news = news.split()
    news = [ps.stem(word) for word in news if not word in stopwords.words('english')]
    news = ' '.join(news)
    corpus.append(review)

    onehot_repr=[one_hot(word,voc_size)for word in corpus]
    embedded_docs=pad_sequences(onehot_repr,padding='pre',maxlen=sent_length)
    return embedded_docs




def predict_diff(news_url):

    news = None
    response =  requests.get(news_url).json()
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

    query = news + '\n\nWhich cryptocurrency is this article talking about? Only return name of the currencies in form of python list.'

    response = bard.get_answer(query)
    result = response['content']
    t1 = result.find('python\n[')
    t2 = result.find('"]', t1)
    coins_list = eval(result[t1+7:t2+2])
    coins_list


    # A dictionary consisting of coin names as key and symbol of that coin on CoinGecko APi needs to be created in order to fetch current price of coin
    curr_price = cg.get_price({"coin_symbol"}, "usd")[{"coin_symbol"}]['usd']

    input_data = news_pre(news)

    model = load_model(model_path)
    predicted_price_change = model.predict(input_data)

    return predicted_price_change