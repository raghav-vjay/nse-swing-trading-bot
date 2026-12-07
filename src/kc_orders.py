from kiteconnect import KiteConnect
import pandas as pd
from kc_historical import instrument_lookup, fetchOHLC
#import logging
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # token files live next to the scripts


# Generate trading session
access_token = open('access_token.txt', 'r').read()
key_secret = open('api_key.txt', 'r').read().split()
kite = KiteConnect(api_key=key_secret[0])
kite.set_access_token(access_token)


def placeMarketOrder(symbol, buy_sell, quantity):
    """Places a regular market order on the NSE"""
    # The format we give most of the parameters in is kite.PARAMETERNAME.YOURCHOICE
    # Refer to the links: https://kite.trade/docs/connect/v3/orders/
    #                     https://kite.trade/docs/pykiteconnect/v4/#kiteconnect.KiteConnect.place_order
    # Or you can refer to the kiteconnect developer forum
    if buy_sell == "buy":
        t_type = kite.TRANSACTION_TYPE_BUY
    elif buy_sell == "sell":
        t_type = kite.TRANSACTION_TYPE_SELL
    order_details = kite.place_order(tradingsymbol=symbol,
                     exchange=kite.EXCHANGE_NSE,
                     transaction_type=t_type,
                     quantity=quantity,
                     order_type=kite.ORDER_TYPE_MARKET,
                     product=kite.PRODUCT_CNC,
                     variety=kite.VARIETY_REGULAR)
    return order_details


def placeLimittOrder(symbol, buy_sell, price, quantity):
    """Places a regular limit order on the NSE"""
    if buy_sell.lower() == "buy":
        t_type = kite.TRANSACTION_TYPE_BUY
    elif buy_sell.lower() == "sell":
        t_type = kite.TRANSACTION_TYPE_SELL
    order_id = kite.place_order(tradingsymbol=symbol,
                     exchange=kite.EXCHANGE_NSE,
                     transaction_type=t_type,
                     quantity=quantity,
                     price=price,
                     order_type=kite.ORDER_TYPE_LIMIT,
                     product=kite.PRODUCT_CNC,
                     variety=kite.VARIETY_REGULAR,)
    return order_id


def JV5_gtts(symbol, quantity, sl_trigger_price, sl_price, target_trigger_price, target_price):
    """Places a target sell price and stoploss in the form of a two-leg GTT on the NSE in accordancd with the JV5 strategy"""
    ltp_input = f"NSE:{symbol}"
    ltp = kite.ltp(ltp_input)
    orders = [
    {
      "exchange": kite.EXCHANGE_NSE,
      "tradingsymbol": symbol,
      "transaction_type": kite.TRANSACTION_TYPE_SELL,
      "quantity": quantity,
      "order_type": kite.ORDER_TYPE_LIMIT,
      "product": kite.PRODUCT_CNC,
      "price": sl_price
    },
    {
      "exchange": kite.EXCHANGE_NSE,
      "tradingsymbol": symbol,
      "transaction_type": kite.TRANSACTION_TYPE_SELL,
      "quantity": quantity,
      "order_type": kite.ORDER_TYPE_LIMIT,
      "product": kite.PRODUCT_CNC,
      "price": target_price
    }
    ]
    trigger_id = kite.place_gtt(trigger_type=kite.GTT_TYPE_OCO,
                                   tradingsymbol=symbol,
                                   exchange=kite.EXCHANGE_NSE,
                                   trigger_values=[sl_trigger_price, target_trigger_price],
                                   last_price=ltp[ltp_input]['last_price'],
                                   orders=orders)
    return trigger_id


def order_status(order_id):
    "Gives the status of an order"
    
    order_id = str(order_id)
    orders = kite.orders()
    orders = pd.DataFrame(orders)
    index = orders[orders['order_id'] == order_id].index[0]
    order_status = orders['status'][index] 
    return order_status

def order_symbol(order_id):
    """Gives the trading symbol of an order"""
    order_id = str(order_id)
    orders = kite.orders()
    orders = pd.DataFrame(orders)
    index = orders[orders['order_id'] == order_id].index[0]
    order_symbol = orders['tradingsymbol'][index] 
    return order_symbol

def order_quantity(order_id):
    """Gives the trading symbol of an order"""
    order_id = str(order_id)
    orders = kite.orders()
    orders = pd.DataFrame(orders)
    index = orders[orders['order_id'] == order_id].index[0]
    order_symbol = orders['quantity'][index] 
    return order_symbol


def placeGTT(symbol, quantity, buy_sell, trigger_price, price):
    """PLaces a single leg GTT on the NSE"""
    if buy_sell == "buy":
        t_type = kite.TRANSACTION_TYPE_BUY
    elif buy_sell == "sell":
        t_type = kite.TRANSACTION_TYPE_SELL
        
    ltp_input = f"NSE:{symbol}"
    ltp = kite.ltp(ltp_input)
    order = [{
      "exchange": kite.EXCHANGE_NSE,
      "tradingsymbol": symbol,
      "transaction_type": t_type,
      "quantity": quantity,
      "order_type": kite.ORDER_TYPE_LIMIT,
      "product": kite.PRODUCT_CNC,
      "price": price
      }]
    
    
    trigger_id = kite.place_gtt(trigger_type=kite.GTT_TYPE_SINGLE,
                                   tradingsymbol=symbol,
                                   exchange=kite.EXCHANGE_NSE,
                                   trigger_values=[trigger_price],
                                   last_price=ltp[ltp_input]['last_price'],
                                   orders=order)
    
    trigger_id = trigger_id['trigger_id']
    
    return trigger_id



def gtt_symbol(trigger_id):
    try:
        data = kite.get_gtt(trigger_id)
        symbol = data['condition']['tradingsymbol']
        return symbol
    
    except Exception as e:
        print(f"Error fetching GTT symbol data: {e}")
        return None


def gtt_quantity(trigger_id):
    try:
        data = kite.get_gtt(trigger_id)
        quantity = data['orders'][0]['quantity']
        return quantity
    
    except Exception as e:
        print(f"Error fetching GTT quantity: {e}")
        return None
    

def gtt_orderstatus(trigger_id):
    try: 
        data = kite.get_gtt(trigger_id)
        if data['orders'][0]['result']:
            order_id = data['orders'][0]['result']['order_result']['order_id']
            
            if order_id != '':
                status = order_status(order_id)
            elif order_id == '':
                status = 'REJECTED'
                
            return status
        
    except Exception as e:
        print(f"Error fetching GTT order status: {e}")
        return None
      