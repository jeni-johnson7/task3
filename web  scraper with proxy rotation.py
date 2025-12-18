python
import requests
import random
import time
from bs4 import BeautifulSoup
from backoff import expo, on_exception

# ---------------- CONFIG ----------------
PROXIES = [
    "http://user:pass@192.168.1.1:8080",
    "socks5://user:pass@10.0.0.1:9050"
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_4)",
    "Mozilla/5.0 (X11; Linux x86_64)"
]

BLACKLIST = set()
# ---------------------------------------


def get_proxy():
    available = [p for p in PROXIES if p not in BLACKLIST]
    if not available:
        raise Exception("No working proxies left")
    return random.choice(available)


def solve_captcha(_):
    time.sleep(5)
    return "CAPTCHA_SOLVED_TOKEN"


@on_exception(expo, requests.exceptions.RequestException, max_tries=5)
def scrape(url):
    proxy = get_proxy()
    headers = {"User-Agent": random.choice(USER_AGENTS)}

    try:
        r = requests.get(
            url,
            headers=headers,
            proxies={"http": proxy, "https": proxy},
            timeout=10
        )

        if "captcha" in r.text.lower():
            token = solve_captcha(r.content)
            return handle_captcha(url, token, proxy)

        r.raise_for_status()
        return parse_data(r.text)

    except requests.HTTPError as e:
        if e.response.status_code in [403, 429, 503]:
            BLACKLIST.add(proxy)
            time.sleep(2 ** random.randint(1, 5))
        raise


def parse_data(html):
    soup = BeautifulSoup(html, "lxml")
    return {
        "title": soup.select_one("h1.product-title").text.strip()
        if soup.select_one("h1.product-title") else None,
        "price": soup.select_one(".price")["data-value"]
        if soup.select_one(".price") else None
    }


def handle_captcha(url, solution, proxy):
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    payload = {"captcha_solution": solution}

    r = requests.post(
        url,
        headers=headers,
        proxies={"http": proxy, "https": proxy},
        data=payload,
        timeout=10
    )
    r.raise_for_status()
    return parse_data(r.text)


if _name_ == "_main_":
    url = "https://target-ecommerce-site.com/product/123"
    print(scrape(url))