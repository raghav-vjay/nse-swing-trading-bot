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
instrument_dataframe.to_csv("NSE_intsruments.csv", index=True)

def get_indicies(instrument_dataframe):
    data = instrument_dataframe
    index = 0
    
    for segment in data["segment"]:
        if segment != "INDICES":
            data = data.drop(index)
            
        index += 1
    data = data.reset_index(drop=True)    
    return data


def get_stocks(instrument_dataframe):
    data = instrument_dataframe
    index = 0
    
    for name in data["name"]:
        if name == "" or data["segment"][index] == "INDICES":
            data = data.drop(index)
        
        index += 1
    data = data.reset_index(drop=True)
    return data





