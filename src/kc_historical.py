from kiteconnect import KiteConnect
#import logging
import os
import datetime as dt
import pandas as pd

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


def instrument_lookup(instrument_dataframe, symbol):
    """"Looks up instrument token for a given script from instrument dump"""
    try:
        return int(instrument_dataframe[instrument_dataframe.tradingsymbol==symbol].instrument_token.values[0])
    except:
        return -1
   
    
def fetchOHLC(ticker, interval, duration):
    """extracts historical data and output in the form of a data frame
    TICKER: Symbol (string)
    INTERVAL: Candle duration (string)
             (minute/3minute/5minute/10minute/15minute/30minute/60minute/day)
    DURATION: How many days of data from today and back (int)"""
    instrument = instrument_lookup(instrument_dataframe, ticker)
    data = pd.DataFrame(kite.historical_data(instrument, dt.date.today()-dt.timedelta(duration), dt.date.today(), interval))
    #data.set_index("date", inplace=True)
    return data


def fetchOHLC_extended(ticker, inception_date, interval):
    """extracts historical data from inception_date to today and output in the form of a data frame
    INCEPTION_DATE: DD-MM-YYYY (string)"""
    limitations = {
        "minute": 60,
        "3minute": 100,
        "5minute": 100,
        "10minute": 100,
        "15minute": 200,
        "30minute": 200,
        "60minute": 400,
        "day": 2000,
        }
    instrument = instrument_lookup(instrument_dataframe, ticker)
    from_date = dt.datetime.strptime(inception_date, '%d-%m-%Y')
    to_date = dt.date.today()
    data = pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume'])
    while True:
        if from_date.date() >= (dt.date.today() - dt.timedelta(limitations[interval])):
            data = data.append(pd.DataFrame(kite.historical_data(instrument, from_date, dt.date.today(), interval)), ignore_index=True)
            break
        else:
            to_date = from_date + dt.timedelta(limitations[interval])
            data = data.append(pd.DataFrame(kite.historical_data(instrument, from_date, to_date, interval)), ignore_index=True)
            from_date = to_date
    data.set_index("date", inplace=True)
    return data


def daily_to_monthly(data):
    """
    Convert daily interval data to monthly interval data.

    :param data: DataFrame containing daily interval data with columns: 'date', 'open', 'high', 'low', 'close', 'volume'.
                 The 'date' column should be of datetime type or convertible to datetime.
    :return: DataFrame with monthly interval data.
    """
    # Ensure the 'date' column is of datetime type
    if not pd.api.types.is_datetime64_any_dtype(data['date']):
        data['date'] = pd.to_datetime(data['date'])
    
    # Store the last date in the original data
    last_date = data['date'].max()
    
    # Set the 'date' column as the index
    data.set_index('date', inplace=True)
    
    # Resample the data to monthly interval
    monthly_data = data.resample('ME').agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    })
    
    # Drop months where there is no data (e.g., first or last month of the data range)
    monthly_data.dropna(how='any', inplace=True)
    
    # Reset index to get 'date' column back
    monthly_data.reset_index(inplace=True)
    
    # Ensure the last row has the same date as the last date in the original data
    if not monthly_data.empty:
        monthly_data.iloc[-1, monthly_data.columns.get_loc('date')] = last_date
    
    return monthly_data

def last_price(symbol):
    symbol = "HDFCBANK"
    ltp_input = f"NSE:{symbol}"
    ltp = kite.ltp(ltp_input)
    last_price = ltp[ltp_input]['last_price']
    return last_price



