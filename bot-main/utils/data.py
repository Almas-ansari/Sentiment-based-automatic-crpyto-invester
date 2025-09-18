from selenium import webdriver
from bs4 import BeautifulSoup
import string
import datetime
import pytz


def scrape_bitcoin_news():
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')  # Run the browser in headless mode
    options.add_argument('--disable-gpu')  # Disable the GPU acceleration
    driver = webdriver.Chrome(options=options)
    
    url = 'https://cointelegraph.com/tags/bitcoin/amp'
    driver.get(url)


    #response = requests.get(url)

    soup = BeautifulSoup(driver.page_source, 'html.parser')
    driver.quit()


    articles = soup.select('div.post-list__item')
    news_list = []
    tz = pytz.timezone('Etc/GMT+1')
    curr_datetime = datetime.datetime.now(tz)
    curr_date = curr_datetime.date()
    for article in articles:
        title = article.select_one('div.post-list__item-title span')
        if title:
            title = ''.join(filter(lambda x: x in string.printable, title.text))
        article_date = article.select('div.post-list__item-meta-item')[1].find('amp-timeago')['datetime']
        article_d = datetime.datetime.strptime(article_date.split('T')[0], '%Y-%m-%d').date()
        delta = curr_date - article_d
        if delta.days < 1:
            news_list.append({
                'Title': title,
                'Date': article_date.split('T')[0]
            })
    return news_list




def price_scrape():
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')  # Run the browser in headless mode
    options.add_argument('--disable-gpu')  # Disable the GPU acceleration
    driver = webdriver.Chrome(options=options)
    
    url = 'https://finance.yahoo.com/quote/BTC-USD/history/?guccounter=1&guce_referrer=aHR0cHM6Ly93d3cuZ29vZ2xlLmNvbS8&guce_referrer_sig=AQAAAEO6P63s46O60eYUKp2vVQnLAAmVMKR9sG1U6TVM1MPWsXSSZvA7pJ1l0ln6SgQGxNBjiFcWCKSvxTaR3e1Yd6LgwoiNQ20FfBwjJicZBuyBgw8LooL5Mn0Ailx4Aa22Xz-8C5awymBjgvuVeNtB7Mo0oVRwHAmjqqIpckrgLrIl'
    driver.get(url)

    soup = BeautifulSoup(driver.page_source, 'html.parser')
    driver.quit()

    tr = soup.find('tr', class_ = 'BdT Bdc($seperatorColor) Ta(end) Fz(s) Whs(nw)')

    td = tr.find_all('td')

    date = td[0].text
    open = float(td[1].text.replace(',',''))
    high = float(td[2].text.replace(',',''))
    low = float(td[3].text.replace(',',''))
    close = float(td[4].text.replace(',',''))
    adj_close = float(td[5].text.replace(',',''))
    vol = float(td[6].text.replace(',',''))


    price = {
        'Date' : date,
        'Open': open,
        'High': high,
        'Low': low,
        'Close': close,
        'Adj Close': adj_close,
        'Volume': vol
    }

    return [price]