from selenium import webdriver
from selenium.webdriver.common.by import By
import pandas as pd
from io import StringIO
import time


def fetch_chartink_data(screener_url):
    service = webdriver.chrome.service.Service('./chromedriver')
    service.start()
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    driver = webdriver.Chrome(options=options)
    
    # Navigate to the URL
    driver.get(screener_url)

    # Wait for the page to load completely
    time.sleep(5)  # Adjust sleep time as needed
    
    # Get the page source
    page_source = driver.page_source

    # Convert the page source to a StringIO object
    page_source_io = StringIO(page_source)
    
    # Read the HTML tables
    tables = pd.read_html(page_source_io)

    # Check if the tables list is not empty and get the second table
    if tables:
        screener_data = tables[1]
    
    while True:
        next_button = driver.find_element(By.XPATH, "//a[@data-dt-idx='next' and @role='link']")
        
        if next_button.get_attribute("aria-disabled") == "true":
            #print("No more pages left.")
            break

        next_button.click()
        time.sleep(3)

        page_source = driver.page_source
        page_source_io = StringIO(page_source)
        
        # Read the HTML tables
        tables_extended = pd.read_html(page_source_io)
    
        # Check if the tables list is not empty and get the second table
        if tables:
            screener_data_extented = tables_extended[1]
            
        # Extend the Screener data
        screener_data = pd.concat([screener_data, screener_data_extented], ignore_index=True)
        
    #Close the WebDriver
    driver.quit()
        
    symbols = []

    for symbol in screener_data['Symbol']:
        symbols.append(symbol)

    
    return symbols
 
# screener_url = "https://chartink.com/screener/your-screener"
# data = fetch_chartink_data(screener_url)
