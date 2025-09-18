import scrapy
import string
import datetime
import pytz

class CryptoSpider(scrapy.Spider):
    name = 'crypto_news'
    #name = 'bitcoin_news'
    #start_urls = ['https://cointelegraph.com/tags/bitcoin/amp']
    start_urls = ['https://cointelegraph.com/tags/ethereum/amp']

    def parse(self,response):

        for article in response.css('div.post-list__item'):
            title = article.css('div.post-list__item-title span::text').get()
            title = ''.join(filter(lambda x: x in string.printable, title))

            article_datetime = article.css('div.post-list__item-meta-item')[1].css('amp-timeago::attr(datetime)').get()
            article_date = article_datetime.split('T')[0]
            article_d = datetime.datetime.strptime(article_date, '%Y-%m-%d').date()

            tz = pytz.timezone('Etc/GMT+1')
            
            curr_datetime = datetime.datetime.now(tz)
            curr_date = curr_datetime.date()

            delta = curr_date - article_d
            diff = int(delta.days/365.2425)

            yield {
                'Title' :  title,
                'Date' : article_datetime
            }
        
        pages = response.css('div.navigation__item')
        next_page = pages[1].css('a::attr(href)').get()

        if next_page is not None and diff < 5:
            yield response.follow(next_page, callback = self.parse)