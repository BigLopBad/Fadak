
import csv
import re
import time
from pathlib import Path
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, WebDriverException


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"

INPUT_FILE = RAW_DIR / "divar_links.csv"

# حالت آزمایشی: فایل‌های قبلی دست‌نخورده باقی می‌مانند.
TEST_MODE = False
TEST_LIMIT = 10

if TEST_MODE:
    OUTPUT_FILE = RAW_DIR / "divar_listings_test.csv"
    FAILED_FILE = RAW_DIR / "divar_failed_test.csv"
else:
    OUTPUT_FILE = RAW_DIR / "divar_listings.csv"
    FAILED_FILE = RAW_DIR / "divar_failed.csv"


# لینک‌هایی که قبلاً استخراج موفق داشته‌اند.
PRIORITY_IDS = [
    "ga4jVrT3",
    "gaVmFIpj",
    "ga1P-wEh",
]

WAIT_SECONDS = 18
MAX_ATTEMPTS = 2
PAGE_DELAY = 3
CHECKPOINT_EVERY = 10


# =========================================================
# CSV
# =========================================================

LISTING_FIELDS = [
    "source",
    "url",
    "title",
    "location",
    "area",
    "year_built",
    "rooms",
    "floor",
    "total_price_toman",
    "price_per_meter_toman",
    "raw_text",
]

FAILED_FIELDS = [
    "url",
    "current_url",
    "title",
    "status",
    "reason",
    "attempts",
    "body_length",
    "has_area",
    "has_total_price",
    "has_price_per_meter",
    "has_toman",
    "scraped_at",
]


def save_csv(path, rows, fieldnames):
    """ذخیره امن CSV، حتی اگر هیچ رکوردی وجود نداشته باشد."""

    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = path.with_suffix(path.suffix + ".tmp")

    with temp_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)

    temp_path.replace(path)


# =========================================================
# TEXT NORMALIZATION
# =========================================================

PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def normalize_digits(text):
    text = str(text)

    for i, digit in enumerate(PERSIAN_DIGITS):
        text = text.replace(digit, str(i))

    for i, digit in enumerate(ARABIC_DIGITS):
        text = text.replace(digit, str(i))

    return text


def extract_number(pattern, text):
    match = re.search(pattern, text)

    if not match:
        return None

    value = (
        match.group(1)
        .replace(",", "")
        .replace("٬", "")
        .replace(" ", "")
    )

    try:
        return int(value)
    except ValueError:
        return None


def get_listing_id(url):
    match = re.search(r"/v/([^/?]+)", url)
    return match.group(1) if match else None


# =========================================================
# LISTING PARSER
# =========================================================

def parse_listing(text, url, title):
    text = normalize_digits(text)

    property_match = re.search(
        r"متراژ\s*ساخت\s*اتاق\s*(\d{2,4})\s+(\d{4})\s+(\d+)",
        text
    )

    area = None
    year = None
    rooms = None

    if property_match:
        area = int(property_match.group(1))
        year = int(property_match.group(2))
        rooms = int(property_match.group(3))

    total_price = extract_number(
        r"قیمت کل\s*([\d,٬]+)\s*تومان",
        text
    )

    price_per_meter = extract_number(
        r"قیمت هر متر\s*([\d,٬]+)\s*تومان",
        text
    )

    floor_match = re.search(
        r"طبقه\s*(\d+|همکف|زیرهمکف)",
        text
    )

    floor = floor_match.group(1) if floor_match else None

    location_match = re.search(
        r"\d+\s*(?:روز|هفته|ماه) پیش در (شیراز[^\n]*)",
        text
    )

    location = (
        location_match.group(1).strip()
        if location_match else None
    )

    clean_title = title.split(" در شیراز - ")[0].strip()

    return {
        "source": "divar",
        "url": url,
        "title": clean_title,
        "location": location,
        "area": area,
        "year_built": year,
        "rooms": rooms,
        "floor": floor,
        "total_price_toman": total_price,
        "price_per_meter_toman": price_per_meter,
        "raw_text": text,
    }


# =========================================================
# PAGE INSPECTION
# =========================================================

REMOVED_PHRASES = [
    "آگهی مورد نظر پیدا نشد",
    "این آگهی حذف شده است",
    "آگهی حذف شده است",
    "آگهی دیگر در دسترس نیست",
    "صفحه مورد نظر یافت نشد",
    "چنین آگهی وجود ندارد",
]

ACCESS_LIMIT_PHRASES = [
    "دسترسی شما محدود شده",
    "تعداد درخواست‌های شما بیش از حد مجاز",
    "captcha",
    "robot",
]


def get_body_text(driver):
    try:
        return driver.find_element(
            By.TAG_NAME, "body"
        ).text.strip()
    except Exception:
        return ""


def has_page_signal(driver):
    """
    منتظر نشانه‌های واقعی صفحه می‌مانیم.
    صرفاً خالی نبودن body کافی نیست.
    """

    text = get_body_text(driver).lower()

    signals = [
        "متراژ",
        "قیمت کل",
        "قیمت هر متر",
        "تومان",
        "آگهی مورد نظر پیدا نشد",
        "این آگهی حذف شده است",
        "دسترسی شما محدود شده",
    ]

    return any(signal in text for signal in signals)


def inspect_page(driver, original_url):
    title = driver.title or ""
    current_url = driver.current_url or ""
    text = get_body_text(driver)

    normalized_text = normalize_digits(text).lower()

    diagnostics = {
        "url": original_url,
        "current_url": current_url,
        "title": title,
        "body_length": len(text),
        "has_area": "متراژ" in text,
        "has_total_price": "قیمت کل" in text,
        "has_price_per_meter": "قیمت هر متر" in text,
        "has_toman": "تومان" in text,
    }

    # شواهد صریح حذف آگهی
    if any(
        phrase.lower() in normalized_text
        for phrase in REMOVED_PHRASES
    ):
        return "not_found_or_removed", "Explicit removal message", diagnostics

    # محدودیت دسترسی یا CAPTCHA
    if any(
        phrase.lower() in normalized_text
        for phrase in ACCESS_LIMIT_PHRASES
    ):
        return "unknown", "Possible access restriction or CAPTCHA", diagnostics

    # ریدایرکت به صفحه‌ای غیر از آگهی
    if "/v/" not in current_url:
        return "redirected", "URL redirected away from listing", diagnostics

    # صفحه هنوز محتوای کافی ندارد
    if not text or len(text) < 80:
        return "not_loaded_or_timeout", "Page body is empty or too short", diagnostics

    # عنوان عمومی دیوار همراه با نبود نشانه‌های آگهی
    listing_signals = [
        "متراژ",
        "قیمت کل",
        "قیمت هر متر",
        "ساخت",
        "اتاق",
        "تومان",
    ]

    signal_count = sum(
        signal in text
        for signal in listing_signals
    )

    if signal_count == 0:
        return "not_loaded_or_timeout", "No listing content signals found", diagnostics

    # وجود نشانه‌های آگهی، اما نبود متراژ
    if "متراژ" not in text:
        return "missing_fields", "Listing-like page without area field", diagnostics

    return "valid", "Listing content detected", diagnostics


# =========================================================
# TEST SELECTION
# =========================================================

def select_test_links(links):
    """
    سه آگهی شناخته‌شده قبلی در اولویت قرار می‌گیرند.
    سپس لینک‌های دیگر تا سقف ۱۰ مورد اضافه می‌شوند.
    """

    if not TEST_MODE:
        return links

    priority_rows = []
    other_rows = []

    for row in links:
        listing_id = get_listing_id(row["url"].strip())

        if listing_id in PRIORITY_IDS:
            priority_rows.append(row)
        else:
            other_rows.append(row)

    selected = priority_rows + other_rows

    return selected[:TEST_LIMIT]


# =========================================================
# MAIN SCRAPER
# =========================================================

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:
        links = list(csv.DictReader(file))

    links = [
        row for row in links
        if row.get("url", "").strip()
    ]

    links = select_test_links(links)

    print("=" * 55)
    print("DIVAR DETAILS SCRAPER")
    print(f"Mode: {'TEST' if TEST_MODE else 'FULL'}")
    print(f"Links to process: {len(links)}")
    print("=" * 55)

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(options=options)

    results = []
    failed = []

    try:
        for index, row in enumerate(links, start=1):
            url = row["url"].strip()

            print(f"\n[{index}/{len(links)}] {url}")

            final_status = "unknown"
            final_reason = ""
            final_diagnostics = {}
            successful_text = ""
            successful_title = ""
            successful_url = ""
            attempts_used = 0

            for attempt in range(1, MAX_ATTEMPTS + 1):
                attempts_used = attempt

                try:
                    driver.get(url)

                    try:
                        WebDriverWait(
                            driver,
                            WAIT_SECONDS
                        ).until(has_page_signal)

                    except TimeoutException:
                        # پس از timeout هم صفحه را بررسی می‌کنیم.
                        # شاید اطلاعات ناقص اما قابل استفاده بارگذاری شده باشد.
                        pass

                    status, reason, diagnostics = inspect_page(
                        driver,
                        url
                    )

                    final_status = status
                    final_reason = reason
                    final_diagnostics = diagnostics

                    successful_text = get_body_text(driver)
                    successful_title = driver.title or ""
                    successful_url = driver.current_url or ""

                    # فقط خطاهای احتمالی بارگذاری دوباره امتحان می‌شوند.
                    if status != "not_loaded_or_timeout":
                        break

                    if attempt < MAX_ATTEMPTS:
                        print(
                            f"  Attempt {attempt}: content not ready. Retrying..."
                        )
                        time.sleep(3)

                except WebDriverException as error:
                    final_status = "not_loaded_or_timeout"
                    final_reason = f"WebDriver error: {error}"

                    if attempt < MAX_ATTEMPTS:
                        print(f"  WebDriver error. Retrying...")
                        time.sleep(4)

                    try:
                        final_diagnostics = {
                            "url": url,
                            "current_url": driver.current_url,
                            "title": driver.title,
                            "body_length": len(get_body_text(driver)),
                            "has_area": False,
                            "has_total_price": False,
                            "has_price_per_meter": False,
                            "has_toman": False,
                        }
                    except Exception:
                        final_diagnostics = {
                            "url": url,
                            "current_url": "",
                            "title": "",
                            "body_length": 0,
                            "has_area": False,
                            "has_total_price": False,
                            "has_price_per_meter": False,
                            "has_toman": False,
                        }

            # =============================================
            # SAVE VALID LISTING
            # =============================================

            if final_status == "valid":
                listing = parse_listing(
                    successful_text,
                    url,
                    successful_title
                )

                # متراژ برای این پروژه یک فیلد ضروری است.
                # اگر parser نتواند آن را استخراج کند، رکورد را
                # وارد دیتاست اصلی نمی‌کنیم.
                if listing["area"] is not None:
                    results.append(listing)

                    print(
                        f"VALID | Area: {listing['area']} | "
                        f"Rooms: {listing['rooms']} | "
                        f"Price: {listing['total_price_toman']}"
                    )

                else:
                    final_status = "missing_fields"
                    final_reason = "Area label exists but parser could not extract it"

            # =============================================
            # SAVE FAILED / DIAGNOSTIC RECORD
            # =============================================

            if final_status != "valid":
                failed.append({
                    "url": url,
                    "current_url": final_diagnostics.get("current_url", successful_url),
                    "title": final_diagnostics.get("title", successful_title),
                    "status": final_status,
                    "reason": final_reason,
                    "attempts": attempts_used,
                    "body_length": final_diagnostics.get("body_length", 0),
                    "has_area": final_diagnostics.get("has_area", False),
                    "has_total_price": final_diagnostics.get("has_total_price", False),
                    "has_price_per_meter": final_diagnostics.get("has_price_per_meter", False),
                    "has_toman": final_diagnostics.get("has_toman", False),
                    "scraped_at": datetime.now().isoformat(timespec="seconds"),
                })

                print(
                    f"{final_status.upper()} | {final_reason}"
                )

            # =============================================
            # CHECKPOINT
            # =============================================

            if index % CHECKPOINT_EVERY == 0 or index == len(links):
                save_csv(
                    OUTPUT_FILE,
                    results,
                    LISTING_FIELDS
                )

                save_csv(
                    FAILED_FILE,
                    failed,
                    FAILED_FIELDS
                )

                print("\n" + "-" * 45)
                print(
                    f"CHECKPOINT | "
                    f"{len(results)} valid | "
                    f"{len(failed)} diagnostic records"
                )
                print("-" * 45)

            time.sleep(PAGE_DELAY)

    finally:
        driver.quit()

        # ذخیره نهایی حتی اگر تعداد لینک‌ها کمتر از ۱۰ باشد.
        save_csv(
            OUTPUT_FILE,
            results,
            LISTING_FIELDS
        )

        save_csv(
            FAILED_FILE,
            failed,
            FAILED_FIELDS
        )

    # =====================================================
    # SUMMARY
    # =====================================================

    print("\n" + "=" * 55)
    print("SCRAPING FINISHED")
    print(f"Processed: {len(links)}")
    print(f"Valid listings: {len(results)}")
    print(f"Diagnostic records: {len(failed)}")
    print(f"Listings file: {OUTPUT_FILE}")
    print(f"Diagnostics file: {FAILED_FILE}")

    status_counts = {}

    for row in failed:
        status = row["status"]
        status_counts[status] = status_counts.get(status, 0) + 1

    print("\nFailure classification:")

    for status, count in status_counts.items():
        print(f"  {status}: {count}")

    print("=" * 55)


if __name__ == "__main__":
    main()
