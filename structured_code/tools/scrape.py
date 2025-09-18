# Code to scrape cryptopanic website for news of past 5 years :- Failed to do so
from playwright.sync_api import sync_playwright
import time
from rich import print
import json

def scroll_me():
    def check_json(response):
        if "posts" in response.url:
            print({"url": response.url, "body": response.body()})


    with sync_playwright() as p:
        browser = p.chromium.launch(headless = False)
        page = browser.new_page()
        page.set_viewport_size(
            {"width":720, "height":1080}
        )
        page.on("response", lambda response: print(response.url))
        page.goto('https://cryptopanic.com/news/ethereum/?filter=important')
        page.wait_for_load_state("networkidle")
        #scroll
        for x in range(1,5):
            width = page.evaluate('document.body.clientWidth')
            height = page.evaluate('document.body.clientHeight')

            # Move the cursor to the center of the page.
            page.mouse.move(width / 2 - 100, height / 2)
            page.mouse.wheel(width / 2 - 100, 50000)
            temp = page.query_selector('.news-row news-row-link')
            print(temp)
            print("Scrolling key press" , x)
            time.sleep(4)
        print(response.body())
        browser.close()


def main():
    scroll_me()

if __name__ == "__main__":
    main()