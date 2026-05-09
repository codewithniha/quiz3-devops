from flask import Flask, request, jsonify
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import re

app = Flask(__name__)

REG_NO = "FA23-BAI-042"
NEWS_SOURCE = "https://islamabadpost.com.pk"

def get_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    service = Service("/usr/bin/chromedriver")
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def summarize(text, max_sentences=4):
    sentences = re.split(r'(?<=[.!?]) +', text.strip())
    return ' '.join(sentences[:max_sentences])

@app.route('/get', methods=['GET'])
def get_news():
    keyword = request.args.get('keyword', '')
    if not keyword:
        return jsonify({'error': 'keyword parameter is required'}), 400

    driver = get_driver()
    url = ""
    summary = ""

    try:
        # Islamabad Post uses WordPress standard search
        search_url = f"https://islamabadpost.com.pk/?s={keyword}"
        driver.get(search_url)
        time.sleep(3)

        # Find first article link — WordPress posts have slug-style URLs
        all_links = driver.find_elements(By.TAG_NAME, "a")
        first_link = None
        for link in all_links:
            href = link.get_attribute("href") or ""
            # Article URLs look like: islamabadpost.com.pk/some-article-title/
            # Exclude category, tag, page, and admin URLs
            if (
                "islamabadpost.com.pk/" in href
                and href.count("/") >= 4
                and not any(x in href for x in [
                    "/category/", "/tag/", "/page/", "/wp-", 
                    "/cdn-cgi/", "/#", "/contact", "/privacy",
                    "/?s=", "/author/"
                ])
            ):
                first_link = href
                break

        url = first_link or search_url

        # Visit article page
        driver.get(url)
        time.sleep(2)

        # WordPress article body selectors
        body_text = ""
        for selector in [
            "div.entry-content",       # standard WordPress
            "div.post-content",
            "div.article-content",
            "div.td-post-content",     # TD theme used by many Pakistani news sites
            "div.tdb-block-inner",
            "article p",
            "p"
        ]:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            if elements:
                body_text = ' '.join([e.text for e in elements if e.text.strip()])
                if len(body_text) > 100:
                    break

        summary = summarize(body_text) if body_text else f"Article about {keyword} from Islamabad Post."

    except Exception as e:
        summary = f"Error fetching article: {str(e)}"
    finally:
        driver.quit()

    return jsonify({
        "registration": REG_NO,
        "newssource": NEWS_SOURCE,
        "keyword": keyword,
        "url": url,
        "summary": summary
    })
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=7000)
