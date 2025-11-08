"""Сбор выдачи Циан через Selenium в несколько браузеров.

Поиск отдаёт ограниченное число страниц, поэтому запрос дробится на узкие ценовые диапазоны.
Скрипт, которым собран датасет, не сохранился. Модуль повторяет его схему и на полном объёме не запускался.
"""

from __future__ import annotations

import json
import logging
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

from .parse import Listing, parse_page

log = logging.getLogger(__name__)

SEARCH_URL = "https://www.cian.ru/cat.php?deal_type=rent&offer_type=flat&region=1&engine_version=2&type=4"


def price_ranges() -> list[tuple[int | None, int | None]]:
    """Там, где объявлений много (40-200 тыс. ₽), шаг всего 1000 ₽."""
    bounds = [*range(5_000, 40_001, 5_000), *range(41_000, 200_001, 1_000), *range(220_000, 500_001, 20_000)]
    ranges, prev = [], None
    for upper in bounds:
        ranges.append((prev, upper))
        prev = upper
    ranges.append((prev, None))
    return ranges


def search_url(min_price: int | None, max_price: int | None, page: int) -> str:
    url = SEARCH_URL
    if min_price:
        url += f"&minprice={min_price}"
    if max_price:
        url += f"&maxprice={max_price}"
    if page > 1:
        url += f"&p={page}"
    return url


def make_driver(headless: bool = True):
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1400,1000")
    return webdriver.Chrome(options=options)


class JsonlSink:
    """Пишет новые объявления в JSONL. После сбоя можно продолжить с того же места."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = Lock()
        self.seen: set[int] = set()
        if path.exists():
            self.seen = {json.loads(line)["id"] for line in path.read_text().splitlines() if line}

    def write(self, listings: list[Listing]) -> int:
        new = 0
        with self.lock, self.path.open("a") as f:
            for x in listings:
                if x.id in self.seen:
                    continue
                self.seen.add(x.id)
                f.write(json.dumps(x.to_dict(), ensure_ascii=False) + "\n")
                new += 1
        return new


def collect_range(bounds, sink: JsonlSink, max_pages: int = 54, headless: bool = True) -> int:
    """Обходит один ценовой диапазон, пока появляются новые объявления."""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait

    lo, hi = bounds
    driver = make_driver(headless)
    total = 0
    try:
        for page in range(1, max_pages + 1):
            driver.get(search_url(lo, hi, page))
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "article[data-name='CardComponent']"))
                )
            except Exception:
                log.info("Диапазон %s-%s: на странице %d карточек нет", lo, hi, page)
                break
            new = sink.write(parse_page(driver.page_source))
            total += new
            if new == 0:  # за последней страницей Циан повторяет её же
                break
            time.sleep(random.uniform(1.5, 3.5))
    finally:
        driver.quit()
    log.info("Диапазон %s-%s: +%d объявлений", lo, hi, total)
    return total


def collect(out: Path, workers: int = 4, headless: bool = True) -> int:
    sink = JsonlSink(out)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(collect_range, r, sink, headless=headless) for r in price_ranges()]
        done = sum(f.result() for f in as_completed(futures))
    log.info("Итого новых объявлений: %d, всего в файле: %d", done, len(sink.seen))
    return done
