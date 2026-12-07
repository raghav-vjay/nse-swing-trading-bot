from kiteconnect import KiteConnect
from access_token import autologin
from kc_historical import instrument_lookup ,fetchOHLC, fetchOHLC_extended, daily_to_monthly, last_price
from kc_orders import order_status ,JV5_gtts, placeGTT, gtt_quantity, gtt_orderstatus, gtt_symbol
from kc_rsi import calculate_rsi
from sort_instruments import get_stocks, get_indicies
import math
import time
import os
import datetime as dt
import pandas as pd

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # token files live next to the scripts



####################################################################################################################
###################################################### UPDATE ######################################################
####################################################################################################################

amount_per_stock = 10000  # rupees to invest per trade (example value)

# UPDATE THE "market_close" VARIALE IN "JV5" FUNCTION AND IN THE MAIN WHILE LOOP

####################################################################################################################
####################################################################################################################
####################################################################################################################



#Login
autologin()

# Generating and storing access token (valid till the next day 06:00 Indian Time)
request_token = open("request_token.txt", 'r').read()
key_secret = open("api_key.txt", 'r').read().split()
kite = KiteConnect(api_key=key_secret[0])
data = kite.generate_session(request_token, api_secret=key_secret[1])
with open("access_token.txt", 'w') as file:
    file.write(data["access_token"])
    
#time.sleep(15)

# Generate trading session
access_token = open('access_token.txt', 'r').read()
key_secret = open('api_key.txt', 'r').read().split()
kite = KiteConnect(api_key=key_secret[0])
kite.set_access_token(access_token)
 

# Get dump of all NSE instruments
instrument_dump = kite.instruments("NSE")
instrument_dataframe = pd.DataFrame(instrument_dump)
instrument_dataframe.to_csv("NSE_intsruments.csv", index=False)


# Create a list of a symbols
stocks_data = get_stocks(instrument_dataframe)
symbol_list = []
for symbol in stocks_data['tradingsymbol']:
    symbol_list.append(symbol)


def JV5_criteria(symbol, trigger_ids):
    if trigger_ids:
        for trigger_id in trigger_ids:
            if gtt_symbol(trigger_id) == symbol:
                return
            
    try:
        # Stock data
        daily_data = fetchOHLC(symbol, 'day', 50)
        weekly_data = fetchOHLC(symbol, 'week', 150)
        monthly_data = daily_to_monthly(fetchOHLC(symbol, 'day', 500))

        # RSI data
        daily_rsi = calculate_rsi(data=daily_data, length=14)
        weekly_rsi = calculate_rsi(data=weekly_data, length=14)
        monthly_rsi = calculate_rsi(data=monthly_data, length=14)
        
        # Find body-top
        if daily_data['close'].iloc[-2] >= daily_data['open'].iloc[-2]:
            body_top = daily_data['close'].iloc[-2]
        else:
            body_top = daily_data['open'].iloc[-2]
            
        # Check validity criteria
        if (daily_rsi['RSI'].iloc[-1] > 60 and daily_rsi['RSI'].iloc[-2] < 60) or (daily_rsi['RSI'].iloc[-1] > 63 and daily_rsi['RSI'].iloc[-2] < 63) or (daily_rsi['RSI'].iloc[-1] > 65 and daily_rsi['RSI'].iloc[-2] < 65) or (daily_rsi['RSI'].iloc[-1] > 68 and daily_rsi['RSI'].iloc[-2] < 68) or (daily_rsi['RSI'].iloc[-1] > 70 and daily_rsi['RSI'].iloc[-2] < 70):
            if monthly_rsi['RSI'].iloc[-1] > 59:
                if weekly_rsi['RSI'].iloc[-1] > 59:
                    if daily_rsi['RSI'].iloc[-2] < daily_rsi['RSI'].iloc[-3]:
                        if ((body_top - daily_data['low'].iloc[-2]) / body_top) <= 0.03:
                            return True
                                                                                                               
    except Exception as e:
        print(f"Error screening {symbol}: {e}")
        
        
def place_JV5_gtts(trigger_ids):
    for trigger in trigger_ids:
        try:
            
            if (gtt_orderstatus(trigger) == "REJECTED") or (gtt_orderstatus(trigger) == "CANCELLED"):
                trigger_ids.remove(trigger)
            
            if gtt_orderstatus(trigger) == "COMPLETE":
                gtt_symbol_data = gtt_symbol(trigger)
                
                # Fetch data
                gtt_daily_data = fetchOHLC(gtt_symbol_data, 'day', 50)
                
                # Find the top of the previous day candle body
                if gtt_daily_data['close'].iloc[-2] >= gtt_daily_data['open'].iloc[-2]:
                    body_top = float(gtt_daily_data['close'].iloc[-2])
                else:
                    body_top = float(gtt_daily_data['open'].iloc[-2])
                
                # Set all prices
                sl_price = round((float(gtt_daily_data['low'].iloc[-2])) * 0.97, 1)
                sl_trigger_price = sl_price 
                
                target_price = round(body_top * 1.04 * 1.05, 1)
                target_trigger_price = target_price 
                
                # Get quantity
                sell_quantity = gtt_quantity(trigger)
                
                # Place GTT
                JV5_gtts(gtt_symbol_data, sell_quantity, sl_trigger_price, sl_price, target_trigger_price, target_price)
                
                # Update list
                trigger_ids.remove(trigger)
                
                # To notify that sell GTT's are placed
                print(f"Sell GTT's placed on {gtt_symbol_data}")
                
                
        except Exception as e:
            print(f"Error placing sell GTT's for {gtt_symbol_data}: {e}")
                
            
    return trigger_ids
    


def JV5(trigger_ids):
    
    for symbol in symbol_list:

        # Get the current time (SA time)
        now = dt.datetime.now()
        now = now.strftime("%H:%M:%S")
        time_now = dt.datetime.strptime(now, "%H:%M:%S").time()
        
        # Get the market close time (SA time)
        market_close = "12:00:00"
        market_close = dt.datetime.strptime(market_close, "%H:%M:%S").time()
        
        # To notify when one loop has run
        if symbol == symbol_list[-1]:
            print(f"LOOP IS EXECUTED  {now}")
        
        # To shut the programme on time
        if time_now >= market_close:
            print("Programme shut down: Market Close")
            break
        
        try:
            if JV5_criteria(symbol=symbol, trigger_ids=trigger_ids) is True:
                
                # Fetch data
                daily_data = fetchOHLC(symbol, 'day', 50)
                
                # Find the top of the previous day candle body
                if daily_data['close'].iloc[-2] >= daily_data['open'].iloc[-2]:
                    body_top = daily_data['close'].iloc[-2]
                else:
                    body_top = daily_data['open'].iloc[-2]
                
                # Set buying price and quantity
                price = round(body_top * 1.04, 1)
                trigger_price = price
                buy_quantity = math.floor(amount_per_stock / price)
                
                trigger_id = placeGTT(symbol, buy_quantity, "buy", trigger_price, price)
                trigger_ids.append(trigger_id)
                
                # To notify that order GTT is placed
                print(f"Order GTT placed on {symbol}")
                
            
            # To check and place sell GTT's
            if trigger_ids:
                trigger_ids = place_JV5_gtts(trigger_ids=trigger_ids)
        
          
              
        except Exception as e:
            print(f"Error placing order GTT for {symbol}: {e}")
          
            
    return trigger_ids
    
        

trigger_ids = []
           
while True:
    trigger_ids = JV5(trigger_ids)
    
    # Get the current time (SA time)
    now = dt.datetime.now()
    time_now = now.strftime("%H:%M:%S")
    time_now = dt.datetime.strptime(time_now, "%H:%M:%S").time()
    
    # Get the market close time (SA time)
    market_close = "12:00:00"
    market_close = dt.datetime.strptime(market_close, "%H:%M:%S").time()
    
    # To shut the programme on time
    if time_now >= market_close:
        break
 
    
for trigger_id in trigger_ids:
    try:
        kite.delete_gtt(trigger_id)
        symbol = gtt_symbol(trigger_id)
        print(f"Deleted the order GTT on {symbol}")
        
    except Exception as e:
        print(f"Error deleting order GTT for {symbol}: {e}")
    
