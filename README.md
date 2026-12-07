# NSE Swing-Trading Bot

**A Python bot that trades Indian stocks on its own: it logs in to a Zerodha account, scans the National Stock Exchange for a momentum setup, places the buy, and protects every position with a stop-loss and a profit target.**

I built this when I was 16–17, before starting university. I had taught myself Python a little earlier and was already interested in the stock market, so I wanted to see whether I could turn a set of trading rules into something that runs unattended. It placed real orders through Zerodha's Kite Connect API. Looking back, there's plenty I'd write differently (see the end of this page), but it's the project where I learned to work with a real, money-moving API.

`Python` · `Kite Connect API` · `pandas` · `Selenium` · `TOTP 2FA` · `technical indicators` · `automation`

![How the bot trades](docs/strategy.png)

## What it does

1. **Logs in by itself.** A headless-capable Chrome session fills in the Zerodha login form, generates the two-factor code from a TOTP secret, and exchanges the result for a day-long API session.
2. **Finds candidates.** Either scans every stock listed on the NSE, or takes a shortlist from a Chartink screener.
3. **Checks the setup** on daily, weekly and monthly charts using the RSI (Relative Strength Index).
4. **Places a conditional buy** (a GTT, *good till triggered* order) a little above the setup candle, so it only buys if the breakout actually happens.
5. **Protects the trade.** As soon as a buy fills, it places a two-leg OCO order: a stop-loss and a profit target, where whichever triggers first cancels the other.
6. **Cleans up at the close.** It keeps looping until the market closes (15:30 in India, 12:00 South African time, where I ran it), then deletes any buy orders that never triggered.

## The trading rules

The strategy is internally called **JV5**. For every stock, the bot asks:

| Check | Rule |
|---|---|
| Momentum is turning up today | Daily RSI(14) has just crossed above 60, 63, 65, 68 or 70 |
| The bigger trend is strong | Weekly RSI > 59 **and** monthly RSI > 59 |
| Yesterday was a pause | Yesterday's daily RSI was lower than the day before |
| Yesterday's candle was tight | From the top of its body to its low is at most 3 % |

If all four pass, it sets up the trade:

| Order | Price |
|---|---|
| Buy trigger | Top of yesterday's candle body × 1.04 |
| Quantity | Budget per trade ÷ buy price, rounded down |
| Stop-loss | Yesterday's low × 0.97 |
| Target | Buy price × 1.05 |

The Chartink version uses the screener for the first filter and a different exit: stop 0.5 % below yesterday's low, target 9 % above yesterday's body top.

## How it fits together

```mermaid
flowchart LR
    A[access_token.py<br/>auto-login + TOTP] --> B[Kite session]
    B --> C[sort_instruments.py<br/>all NSE stocks]
    D[chartink_data.py<br/>screener shortlist] -.Chartink version.-> E
    C --> E[Strategy loop<br/>jv5_market_scan.py / jv5_chartink_scan.py]
    F[kc_historical.py<br/>daily · weekly · monthly candles] --> G[kc_rsi.py<br/>RSI 14]
    G --> E
    E -->|setup found| H[kc_orders.py<br/>buy GTT]
    H -->|filled| I[kc_orders.py<br/>stop-loss + target OCO]
    E -->|market close| J[delete unfilled buys]
```

| File | Job |
|---|---|
| [`src/jv5_market_scan.py`](src/jv5_market_scan.py) | Main bot: scans every NSE stock |
| [`src/jv5_chartink_scan.py`](src/jv5_chartink_scan.py) | Variant that trades a Chartink screener's results |
| [`src/access_token.py`](src/access_token.py) | Automated login with Selenium and TOTP two-factor codes |
| [`src/kc_historical.py`](src/kc_historical.py) | Candle data, splitting long histories into the chunk sizes the API allows, daily → monthly conversion |
| [`src/kc_rsi.py`](src/kc_rsi.py) | RSI calculation |
| [`src/kc_orders.py`](src/kc_orders.py) | Market, limit, single-leg GTT and two-leg OCO orders, plus status lookups |
| [`src/sort_instruments.py`](src/sort_instruments.py) | Splits the NSE instrument list into stocks and indices |
| [`src/chartink_data.py`](src/chartink_data.py) | Scrapes every page of a Chartink screener's results table |
| [`src/kc_streaming.py`](src/kc_streaming.py) | Live price ticks over WebSocket (an experiment, not used by the bot) |

## A few pieces of the code

**Two-factor login without a human.** The TOTP secret generates the same six-digit code an authenticator app would:

```python
totp = driver.find_element(By.XPATH, ".../form/div[1]/input")
totp.send_keys(TOTP(key_secret[4]).now())
driver.find_element(By.XPATH, ".../form/div[2]/button").click()
request_token = driver.current_url.split('request_token=')[1][:32]
```

**Stop-loss and target as one order.** Kite's two-leg GTT is an OCO (one cancels the other): when either price is hit, the other leg is cancelled automatically.

```python
trigger_id = kite.place_gtt(trigger_type=kite.GTT_TYPE_OCO,
                            tradingsymbol=symbol,
                            exchange=kite.EXCHANGE_NSE,
                            trigger_values=[sl_trigger_price, target_trigger_price],
                            last_price=ltp[ltp_input]['last_price'],
                            orders=orders)   # one sell order per leg
```

**Working around API limits.** Kite only returns a limited number of days per request (60 days of 1-minute candles, 2000 of daily ones), so long histories are fetched in chunks and stitched together (simplified):

```python
limitations = {"minute": 60, "5minute": 100, "15minute": 200, "60minute": 400, "day": 2000, ...}
while True:
    if from_date.date() >= dt.date.today() - dt.timedelta(limitations[interval]):
        data = data.append(fetch(from_date, dt.date.today()))   # last chunk
        break
    to_date = from_date + dt.timedelta(limitations[interval])
    data = data.append(fetch(from_date, to_date))
    from_date = to_date
```

## Running it

You need a Zerodha account with a Kite Connect developer app, and Chrome installed.

```bash
pip install -r requirements.txt
cd src
cp api_key.example.txt api_key.txt   # then fill in your own details
python jv5_market_scan.py
```

`api_key.txt` holds five values separated by spaces: API key, API secret, Zerodha user ID, password and TOTP secret. It and the token files the bot writes are in `.gitignore`, so they never get committed. Set your own budget in `amount_per_stock` at the top of each strategy file.

> ⚠️ **This places real orders with real money.** It's here as a record of a learning project, not as investment advice or a tested trading system.

## Looking back: what I'd do differently

Reading this code again now that I'm studying ICT at KTH, these are the things I'd change:

- **Log in once, not in every file.** Each module logs in and downloads the full instrument list when it's imported, so one run repeats the same API calls several times. A single client object passed around would fix that.
- **Don't change a list while looping over it.** `place_JV5_gtts` removes items from `trigger_ids` inside a `for` loop over the same list, which can skip entries.
- **Keep secrets out of plain-text files.** Storing the password and TOTP secret on disk was convenient but risky; environment variables or a secrets manager would be better.
- **Use the real exchange time zone.** The close time is hard-coded as 12:00 in South African time, so the bot only works correctly from one time zone.
- **Test the rules before trading them.** There's no backtest and no unit tests. Today I'd separate the pure strategy logic from the API calls and test it on historical data first.
- **Double-check the details.** `last_price()` ignores its argument and always asks for one hard-coded stock, the Chartink variant sets its limit price at 80 % of the trigger, and `DataFrame.append` no longer exists in pandas 2.

## Skills this project shows

| Skill | Where to look |
|---|---|
| **Working with a real financial API** | Sessions, instruments, historical data and orders through Kite Connect |
| **Browser automation** | Selenium login and screener scraping, including pagination |
| **Security basics** | TOTP-based two-factor authentication, keeping credentials out of the repository |
| **Data handling** | pandas for candles, resampling daily data into months, RSI with `ta` |
| **Automation and error handling** | A loop that runs all session, recovers from per-stock errors and shuts itself down |
| **Self-review** | The list above: knowing what's wrong with my own earlier code |

---
*Raghav Vijay · BSc Information and Communication Technology, KTH · [github.com/raghav-vjay](https://github.com/raghav-vjay)*
