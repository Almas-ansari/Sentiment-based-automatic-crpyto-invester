from pybit.unified_trading import HTTP

key = 'EN9sMUdKiICXQ1Dqxv'
secret = 'PZ6tTA9IFTHZgzagd81R2tMe33kFnBFdRpHz'

session = HTTP(api_key=key,
               api_secret=secret)


# Long Trade
response = session.place_order(
    category = 'linear',
    symbol = 'BTC',
    orderType = 'Market',
    side = 'Buy',
    qty = 1,
    takeProfit = 0.5707,
    stopLoss = 0.5000
)



###########################################################MATICUSDT