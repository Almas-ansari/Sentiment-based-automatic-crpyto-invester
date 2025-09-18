This repo contains all the files and notebooks that were developed to reach a functional crypto trading bot. Each folder is a different stage of the project.

Currency Detection - Code regarding how to extract currenct name from news usning BARD AI
Difference - Prototype models to predict percent change in crypto prices using LSTM model on news as well as using ANN models on sentiment of news
 the Data scraped and used, is present in the directory as well

ETH - Various techniques are tested to predict price of Ethereum. The techniques are a combination of multiple news from different sources and using different sentiment models to get sentiment of those news articles.

News Scrape - This folder contains the scrapy spyder files used to scrape news data from Cointelegraph.com

Trade Bot (Main) - Most of the prototype models developed are in this directory. This dir also contains all the data used for this project. 
    Individual model and data of each cryptocurrency can be found in "Prototype Models Folder"

Trade Bot ( other currencies) - Sentiment are generated for data in this folder

Trade Bot (prototype 2) - Linear Regression model was developed in this folder to check it's accuracy against other models.

Trading Api - This is the API for trading website where crypto trades are executed in real time.