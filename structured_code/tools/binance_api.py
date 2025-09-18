from binance.client import Client
from binance.enums import SIDE_BUY, SIDE_SELL, TIME_IN_FORCE_GTC

api_key = 'oAeYW3jto5EsCIFcobk4VsJJlne5pOnCoqCUuCSBuU0rR8qO50lhHL8psKATYfff'
api_secret = '9bmpKVVlXU5U4pmtZG4Kjm3MUL5afT0SbihLTKNAx6KBouVp7QYeVGVU1x9xjjl5'

client = Client(api_key, api_secret)

symbol = "MATIC/USDT"  # Replace "COIN" with the symbol of the coin you want to trade
quantity = curr_balance/curr_price        # The quantity of the coin you want to buy
price = 0.0           # The price at which you want to buy the coin (set to 0 for market order)
order = client.create_order(
    symbol=symbol,
    side=SIDE_BUY,
    type='LIMIT',
    timeInForce=TIME_IN_FORCE_GTC,
    quantity=quantity,
    price=str(price)
)


sell_price = expected_price # Replace with your predicted sell price
sell_order = client.create_order(
    symbol=symbol,
    side=SIDE_SELL,
    type='LIMIT',
    timeInForce=TIME_IN_FORCE_GTC,
    quantity=quantity,
    price=str(sell_price)
)


symbol = "MATICUSDT"  # Replace with the desired trading pair
quantity = 0.001  # Replace with the desired quantity to short
order_type = ORDER_TYPE_MARKET  # Use MARKET for a market order, or specify other order types
side = SIDE_SELL  # Use SIDE_SELL to open a short position
order = client.create_order(symbol=symbol, quantity=quantity, side=side, type=order_type)
ticker = client.get_ticker(symbol=symbol)
current_price = float(ticker['lastPrice'])

# Close the short position when the desired price is reached
if current_price <= desired_price:
    side = SIDE_BUY  # Use SIDE_BUY to close a short position
    order = client.create_order(symbol=symbol, quantity=quantity, side=side, type=order_type)
