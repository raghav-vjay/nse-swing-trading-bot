from kiteconnect import KiteConnect
from kiteconnect import KiteTicker
from kc_historical import instrument_lookup, fetchOHLC
import pandas as pd
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # token files live next to the scripts


# Generate trading session
access_token = open('access_token.txt', 'r').read()
key_secret = open('api_key.txt', 'r').read().split()
kite = KiteConnect(api_key=key_secret[0])
kite.set_access_token(access_token)


# Get dump of all NSE instruments
instrument_dump = kite.instruments("NSE")
instrument_dataframe = pd.DataFrame(instrument_dump)
instrument_dataframe.to_csv("NSE_intsruments.csv", index=False)


def token_lookup(instrument_dataframe, symbol_list):
    """Looks up the instrument token from the instrument dataframe for a list of symbols and return it as a list"""
    token_list = []
    for symbol in symbol_list:
        token_list.append(int(instrument_dataframe[instrument_dataframe.tradingsymbol==symbol].instrument_token.values[0]))
    return token_list


############################################# UPDATE TOKEN LIST #############################################
tickers = ["HDFCBANK", "INFY", "RELIANCE"]
#############################################################################################################


# Create KiteTicker object
kws = KiteTicker(key_secret[0], kite.access_token)
tokens = token_lookup(instrument_dataframe, tickers)


def on_ticks(ws, ticks):
    # Callback to recieve ticks
    print(ticks)
    
def on_connect(ws, response):
    # Callback on successful connect
    # Subscribe to a list of instrument tokens
    ws.subscribe(tokens)
    ws.set_mode(ws.MODE_FULL, tokens) # Modes: FULL/QUOTE/LTP
    #ws.set_mode(ws.MODE_FULL, [tokens[0]]) # For a specific set of tokens from the tokens list
    # Refer to https://kite.trade/docs/connect/v3/websocket/
    
def on_close(ws, code, reason):
    # On connection close stop the main loop
    # Reconnection will not happen after executing 'ws.stop()'
    ws.stop()

    
kws.on_ticks = on_ticks
kws.on_connect = on_connect
kws.connect() 


