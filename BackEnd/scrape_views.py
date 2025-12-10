import json
import logging
from multiprocessing import Pool
import sys

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait as wait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.remote_connection import LOGGER
from tqdm import tqdm
from webdriver_manager.chrome import ChromeDriverManager

LOGGER.setLevel(logging.WARNING)

VIEW_COUNT_SELECTOR = 'meta[itemprop="interactionCount"]'

def get_view_count(url: str) -> int:
    options = Options()
    options.add_argument("--headless")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options)

    driver.get(url)
    try:
        wait(driver, 120).until(EC.presence_of_element_located((By.CSS_SELECTOR, VIEW_COUNT_SELECTOR)))
    except TimeoutException:
        print("Timed-out waiting for view count from url:", url)
        return -1

    try:
        view_count = driver.find_element(By.CSS_SELECTOR, VIEW_COUNT_SELECTOR).get_attribute("content")
        count = int(view_count)
        return count
    except Exception as ex:
        print(ex)
        return -1

if __name__ == "__main__":
    # Get inputs
    input_file = sys.argv[1]
    output_file = sys.argv[2]

    with open(input_file, "r") as f:
        input_data = json.load(f)
    # Unzip keys and values into titles and urls
    titles, urls = list(zip(*input_data.items()))

    # Apply scraping function
    with Pool(6) as p:
        view_counts = list(tqdm(
            p.imap(get_view_count, urls),
            total=len(urls)
        ))

    # Zip back titles and view counts and write output
    results = dict(zip(titles, view_counts))
    print(results)
    with open(output_file, "w") as f:
        json.dump(results, f)
