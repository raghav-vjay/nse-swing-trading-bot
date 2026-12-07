from kiteconnect import KiteConnect
from kc_historical import instrument_lookup, fetchOHLC
import pandas as pd
#import datetime as dt
#import numpy as np
import ta
#import logging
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


def calculate_rsi(data, length=14):
    """
    Calculate RSI (Relative Strength Index) for given data.

    Parameters:
    - data: pandas DataFrame with columns 'date', 'open', 'high', 'low', 'close', 'volume'
    - length: RSI window period (default is 14)

    Returns:
    - rsi: pandas Series with RSI values
    """
    data['RSI'] = ta.momentum.rsi(data['close'], window=length)

    return data





