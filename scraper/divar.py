
import csv
import time
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse, urlunparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_FILE = BASE_DIR / "data" / "raw" / "divar_links.csv"

SEARCH_URL = "https://divar.ir/s/shiraz/buy-apartment/shahrak-mofatteh"

MAX_SCROLLS = 100
MAX_STAGNANT_ROUNDS = 8
SCROLL_WAIT = 2.5


def normalize_url(url):
    parsed = urlparse(url)

    return urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path.rstrip("/"),
        "",
        "",
        ""
    ))


def extract_links(driver):
    elements = driver.find_elements(
        By.CSS_SELECTOR,
        'a[href*="/v/"]'
    )

    links = {}

    for element in elements:
        href = element.get_attribute("href")

        if not href:
            continue

        url = normalize_url(href)
        token = url.rstrip("/").split("/")[-1]

        if not token:
            continue

        links[token] = {
            "id": token,
            "url": url,
            "title": element.text.strip()
        }

    return links


def find_scroll_container(driver):
    """
    پیدا کردن عنصر اسکرول‌پذیری که بیشترین لینک آگهی را دارد.
    کلاس‌های متغیر دیوار را هاردکد نمی‌کنیم.
    """

    return driver.execute_script("""
        const elements = [...document.querySelectorAll("*")];

        const candidates = elements
            .map(el => {
                const style = getComputedStyle(el);

                const scrollable =
                    ["auto", "scroll"].includes(style.overflowY) &&
                    el.scrollHeight > el.clientHeight + 100;

                if (!scrollable) return null;

                const links = el.querySelectorAll('a[href*="/v/"]');

                if (links.length === 0) return null;

                return {
                    element: el,
                    tag: el.tagName,
                    className: String(el.className).slice(0, 120),
                    scrollHeight: el.scrollHeight,
                    clientHeight: el.clientHeight,
                    scrollTop: el.scrollTop,
                    linkCount: links.length
                };
            })
            .filter(Boolean);

        candidates.sort((a, b) => {
            if (b.linkCount !== a.linkCount) {
                return b.linkCount - a.linkCount;
            }
            return b.scrollHeight - a.scrollHeight;
        });

        if (candidates.length === 0) {
            return null;
        }

        return candidates[0].element;
    """)


def scroll_results(driver):
    """
    اسکرول مرحله‌ای در پنل نتایج.
    هر بار عنصر را دوباره پیدا می‌کنیم تا به DOM قدیمی وابسته نباشیم.
    """

    return driver.execute_script("""
        const elements = [...document.querySelectorAll("*")];

        const candidates = elements
            .map(el => {
                const style = getComputedStyle(el);

                if (
                    !["auto", "scroll"].includes(style.overflowY) ||
                    el.scrollHeight <= el.clientHeight + 100
                ) {
                    return null;
                }

                const links = el.querySelectorAll('a[href*="/v/"]');

                if (links.length === 0) return null;

                return {
                    element: el,
                    linkCount: links.length,
                    scrollHeight: el.scrollHeight
                };
            })
            .filter(Boolean);

        candidates.sort((a, b) => {
            if (b.linkCount !== a.linkCount) {
                return b.linkCount - a.linkCount;
            }
            return b.scrollHeight - a.scrollHeight;
        });

        if (candidates.length === 0) {
            return {
                success: false,
                reason: "No scrollable listing container found"
            };
        }

        const el = candidates[0].element;

        const oldTop = el.scrollTop;

        el.scrollTop = Math.min(
            oldTop + el.clientHeight * 0.8,
            el.scrollHeight
        );

        el.dispatchEvent(new Event("scroll", {
            bubbles: true
        }));

        return {
            success: true,
            oldTop: oldTop,
            newTop: el.scrollTop,
            scrollHeight: el.scrollHeight,
            clientHeight: el.clientHeight,
            linkCount: el.querySelectorAll('a[href*="/v/"]').length
        };
    """)


def save_links(links):
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    rows = list(links.values())

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        fieldnames = [
            "id",
            "url",
            "title",
            "scraped_at"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for row in rows:
            writer.writerow({
                **row,
                "scraped_at": datetime.now().isoformat(
                    timespec="seconds"
                )
            })

    print(f"Saved {len(rows)} unique links.")


def main():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(options=options)

    all_links = {}
    stagnant_rounds = 0

    try:
        print("Opening Divar search page...")
        driver.get(SEARCH_URL)

        WebDriverWait(driver, 20).until(
            lambda d: len(
                d.find_elements(
                    By.CSS_SELECTOR,
                    'a[href*="/v/"]'
                )
            ) > 0
        )

        print("Initial listings loaded.")

        container = find_scroll_container(driver)

        if container is None:
            print("WARNING: No listing scroll container found.")
        else:
            print("Listing scroll container detected.")

        all_links.update(extract_links(driver))

        print(f"Initial unique links: {len(all_links)}")

        for step in range(1, MAX_SCROLLS + 1):

            previous_count = len(all_links)

            scroll_info = scroll_results(driver)

            if not scroll_info["success"]:
                print(scroll_info["reason"])
                break

            print(
                f"Scroll position: "
                f"{scroll_info['oldTop']:.0f} -> "
                f"{scroll_info['newTop']:.0f} | "
                f"Height: {scroll_info['scrollHeight']}"
            )

            time.sleep(SCROLL_WAIT)

            current_links = extract_links(driver)
            all_links.update(current_links)

            new_count = len(all_links) - previous_count

            print(
                f"Scroll {step}/{MAX_SCROLLS} | "
                f"Total: {len(all_links)} | "
                f"New: {new_count}"
            )

            if new_count == 0:
                stagnant_rounds += 1
            else:
                stagnant_rounds = 0

            # ذخیره دوره‌ای برای جلوگیری از ازدست‌رفتن داده
            if step % 5 == 0:
                save_links(all_links)

            if stagnant_rounds >= MAX_STAGNANT_ROUNDS:
                print(
                    "\nNo new listings after "
                    f"{MAX_STAGNANT_ROUNDS} rounds."
                )
                break

    except Exception as error:
        print(f"\nError: {error}")

    finally:
        try:
            all_links.update(extract_links(driver))
        except Exception:
            pass

        driver.quit()

    save_links(all_links)

    print("\n" + "=" * 40)
    print(f"Total unique listings: {len(all_links)}")
    print(f"Expected search results: 212")
    print("Scraping finished.")


if __name__ == "__main__":
    main()
