### This repo contains all the files and notebooks that were developed to reach a functional crypto trading bot.

## Build
**The final trade bots developed are located in this directory, two sub-directories exists :**
- **"trading bot (simulation)"** contains source code for only simulating real time trades.
- **"trade bot (real time with API)"** contains source code for executing actual trades.

## Docs
This directory contains reports created for this project.

## Src
All the prototype models and simulators are stored here

- **"data"** contains all the data used for training models, price data of each coin in "price data" sub-directory and news data in "news data" sub-directory. 
- **"difference prediction (% change)"** contains models that can predict change in price percent based on news and news sentiment.
- **"difference prediction (price change)"** contains models which predict direct change in price based on news sentiment.
- **"final models"** contains all the finalized models which are integrated in the final trade bot
- **"flask deployed"** cointains source code for deploying a single model on flask api, which will continuously predict closing price of that currency.
- **"initial models"** contains models which were developed in the initial phase of the project
- **"initial trading simulators"** are initial trading simulators based on different trading stratergies.
- **"prototype nodels on ethereum"** contains several prototype models for ethereum specifically.

## Test
This contains the results of trading simulations done.
A record of all trades made by the bot are kept here

## Tools
tools such as web scrapers and api source codes are kept here that were used to extract data for training purpose or to get data from API to simulate real time trades.