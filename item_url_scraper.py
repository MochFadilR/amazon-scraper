from parsel import Selector
import csv
import os
from concurrent.futures import ThreadPoolExecutor
import undetected_chromedriver as uc
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from datetime import date

d = date.today().strftime('%Y%m%d')

OUTPUT_DIR = f'amazon_output_{d}'
os.makedirs(OUTPUT_DIR, exist_ok=True)


def driver_setup():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = uc.Chrome(
        driver_executable_path="/usr/local/bin/chromedriver",
        options=options
    )
    return driver


def write_to_csv(cat_name, rows):
    """Write rows to CSV, create with header if file doesn't exist yet."""
    filepath = os.path.join(OUTPUT_DIR, f'amazon_item_urls_{cat_name}.csv')
    file_exists = os.path.isfile(filepath)

    with open(filepath, 'a', newline='', encoding='utf8', errors='ignore') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['url', 'asin', 'category'])
        writer.writerows(rows)


def get_details(start_url, driver, cat_name):
    """
    Scrape all pages for a given category URL using a while loop (no recursion).
    Deduplicates ASINs within the same run.
    """
    url = start_url
    seen_asins = set()

    while url:
        try:
            driver.get(url)
        except Exception as e:
            print(f"[{cat_name}] Failed to load URL: {url} | Error: {e}")
            break

        response = Selector(driver.page_source)
        divs = response.xpath(
            '//div[@class="s-main-slot s-result-list s-search-results sg-row"]'
            '/div[@data-component-type="s-search-result"]'
        )

        rows = []
        for div in divs:
            href = div.xpath('.//span[@data-component-type="s-product-image"]/a/@href').get()
            asin = div.xpath('.//@data-asin').get()

            if not href or not asin:
                continue

            if asin in seen_asins:
                continue
            seen_asins.add(asin)

            item_url = "https://www.amazon.com.au" + href
            rows.append([item_url, asin, cat_name])
            print(f"[{cat_name}] {asin} | {item_url}")

        if rows:
            write_to_csv(cat_name, rows)

        # Get next page URL — if not found, stop loop
        try:
            next_page_element = driver.find_element(
                By.XPATH,
                '//*[@class="s-pagination-strip"]/ul/li/span/a[contains(@class, "s-pagination-next")]'
            )
            url = next_page_element.get_attribute('href')
        except Exception:
            print(f"[{cat_name}] No more pages or pagination not found.")
            break


def get_items(url_list, driver):
    """Process a chunk of category URLs sequentially using a single driver."""
    for item in url_list:
        url = item[0]
        cat_name = item[1]
        print(f"\n>>> Starting category: {cat_name}")
        get_details(url, driver, cat_name)


def split_chunks(lst, n):
    """Split list into n roughly equal chunks (round-robin style to avoid missing items)."""
    chunks = [[] for _ in range(n)]
    for i, item in enumerate(lst):
        chunks[i % n].append(item)
    return chunks


# ─── URL List ────────────────────────────────────────────────────────────────

url_list = [
    # ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_3_1_1_1?node=5130763051', 'men clothing'],
    # ['https://www.amazon.com.au/b/ref=s9_acss_bw_cg_MHPNOV20_2f1_w?node=5130960051&pf_rd_m=ANEGB3WVEVKZB&pf_rd_s=merchandised-search-2&pf_rd_r=PQ1B7WX56015DXZ0BF9A&pf_rd_t=101&pf_rd_p=28f27109-95a2-432c-9ceb-f4d6b53e3a87&pf_rd_i=5130734051', 'men short'],
    # ['https://www.amazon.com.au/b/ref=s9_acss_bw_cg_MHPNOV20_2e1_w?node=5130967051&pf_rd_m=ANEGB3WVEVKZB&pf_rd_s=merchandised-search-2&pf_rd_r=PQ1B7WX56015DXZ0BF9A&pf_rd_t=101&pf_rd_p=28f27109-95a2-432c-9ceb-f4d6b53e3a87&pf_rd_i=5130734051', 'men underwear'],
    ['https://www.amazon.com.au/b/ref=s9_acss_bw_cg_MHPNOV20_3c1_w?node=5130733051&ref=s9_acss_bw_cg_MHPNOV20_3d1_m&pf_rd_m=ANEGB3WVEVKZB&pf_rd_s=merchandised-search-2&pf_rd_r=PQ1B7WX56015DXZ0BF9A&pf_rd_t=101&pf_rd_p=28f27109-95a2-432c-9ceb-f4d6b53e3a87&pf_rd_i=5130734051', 'luggage and travel'],
    # ['https://www.amazon.com.au/b/ref=s9_bw_cg_074ATF_8a1_w?node=5130954051&pf_rd_m=ANEGB3WVEVKZB&pf_rd_s=merchandised-search-12&pf_rd_r=X5KYBMXKMQGVYV6MKHC8&pf_rd_t=101&pf_rd_p=baacdf6c-057a-400a-a7e1-6901913ed4e3&pf_rd_i=4851856051', 'men jeans'],
    ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_3_3_1_1s?node=5130762051', 'men accessories'],
    # ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_2_1_1_1?node=5130782051', 'women clothing'],
    # ['https://www.amazon.com.au/s?i=fashion-womens&rh=n%3A5130785051&s=popularity-rank&fs=true&ref=lp_5130785051_sar', 'women shoes'],
    ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_2_3_1_1?node=5130781051', 'women accessories'],
    # ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_4_1_1_1?node=5131088051', 'women sport'],
    # ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_4_2_1_1?node=5130951051', 'men sport'],
    ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_4_3_2_1?node=5043920051', 'sport accessories'],
    # ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_5_2_1_1?node=5130749051', 'girls clothing'],
    # ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_5_4_1_1?node=5130743051', 'boys clothing'],
    # ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_5_6_1_1?node=6414050051', 'baby clothing'],
    ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_6_1_1_1?node=5130758051', 'travel luggage'],
    ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_6_1_2_1?node=5130754051', 'travel accessories'],
    ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_6_2_1_1?node=5130755051', 'backpack'],
    ['https://www.amazon.com.au/b/ref=sv_sl_mm_CD_6_2_3_1?node=5130754051', 'accessories bag'],
    ['https://www.amazon.com.au/s?i=electronics&bbn=4851799051&rh=n%3A4885080051&s=popularity-rank&fs=true&ref=lp_4885080051_sar', 'phone'],
    ['https://www.amazon.com.au/b/?ie=UTF8&node=4885131051&ref_=sv_elec_5', 'tv'],
    ['https://www.amazon.com.au/Hi-Fi-Home-Audio/b/?ie=UTF8&node=4885078051&ref_=sv_elec_6', 'audio'],
    ['https://www.amazon.com.au/s?i=videogames&rh=n%3A4852675051&s=popularity-rank&fs=true&ref=lp_4852675051_sar', 'video games'],
    ['https://www.amazon.com.au/Automotive-Parts/b/?ie=UTF8&node=4957986051&ref_=sv_auto_3', 'car parts'],
    ['https://www.amazon.com.au/Automotive-Accessories/b/?ie=UTF8&node=4957984051&ref_=sv_auto_4', 'car accessories'],
    ['https://www.amazon.com.au/Automotive-Tools/b/?ie=UTF8&node=4957994051&ref_=sv_auto_5', 'tools and equipment'],
    ['https://www.amazon.com.au/Car-Vehicle-Electronics/b/?ie=UTF8&node=4885076051&ref_=sv_auto_6', 'car electronics'],
    ['https://www.amazon.com.au/Automotive-Tyres/b/?ie=UTF8&node=4957996051&ref_=sv_auto_7', 'tyres and wheels'],
    ['https://www.amazon.com.au/s?k=Motorbike+Accessories+%26+Parts&i=automotive&rh=n%3A4957989051&ref=sr_pg_1', 'motorbike accessories'],
    ['https://www.amazon.com.au/Automotive-Care/b/?ie=UTF8&node=4957985051&ref_=sv_auto_9', 'car care'],
    ['https://www.amazon.com.au/b/?ie=UTF8&node=5707512051', 'gardening'],
    ['https://www.amazon.com.au/s?rh=n%3A5150071051&fs=true&ref=lp_5150071051_sar', 'makeup'],
    ['https://www.amazon.com.au/s?rh=n%3A5150075051&fs=true&ref=lp_5150075051_sar', 'makeup tools'],
    ['https://www.amazon.com.au/s?rh=n%3A5150073051&fs=true&ref=lp_5150073051_sar', 'skin care'],
    ['https://www.amazon.com.au/s?rh=n%3A5150067051&fs=true&ref=lp_5150067051_sar', 'bath and body'],
    ['https://www.amazon.com.au/s?rh=n%3A5150070051&fs=true&ref=lp_5150070051_sar', 'hair care'],
    ['https://www.amazon.com.au/s?rh=n%3A5150069051&fs=true&ref=lp_5150069051_sar', 'fragrance'],
    ['https://www.amazon.com.au/s?rh=n%3A5150072051&fs=true&ref=lp_5150072051_sar', 'nail care'],
    ['https://www.amazon.com.au/s?rh=n%3A5307617051&fs=true&ref=lp_5307617051_sar', 'mens grooming'],
    ['https://www.amazon.com.au/s?rh=n%3A4851917051&fs=true&ref=lp_4851917051_sar', 'health and household'],
    ['https://www.amazon.com.au/Home-D%C3%A9cor-Products/b/?ie=UTF8&node=4975211051&ref_=sv_home_6', 'home decor'],
    ['https://www.amazon.com.au/Small-Kitchen-Appliances/b/?ie=UTF8&node=5016615051&ref_=sv_home_7', 'small kitchen appliances'],
    ['https://www.amazon.com.au/Home-Storage-Organisation/b/?ie=UTF8&node=4975214051&ref_=sv_home_8', 'storage'],
    ['https://www.amazon.com.au/s?i=lighting&rh=n%3A4852207051&s=popularity-rank&fs=true&ref=lp_4852207051_sar', 'lighting'],
    ['https://www.amazon.com.au/s?i=home-improvement&rh=n%3A4852033051&s=popularity-rank&fs=true&ref=lp_4852033051_sar', 'home improvement'],
    ['https://www.amazon.com.au/Power-Tools-Hand-Tools/b/?ie=UTF8&node=5159226051&ref_=sv_diy_3', 'power and hand tools'],
    ['https://www.amazon.com.au/Electrical-Equipment/b/?ie=UTF8&node=5159220051&ref_=sv_diy_4', 'electrical'],
    ['https://www.amazon.com.au/Hardware/b/?ie=UTF8&node=5159222051&ref_=sv_diy_6', 'hardware'],
    ['https://www.amazon.com.au/Safety-Security/b/?ie=UTF8&node=5159228051&ref_=sv_diy_7', 'safety and security'],
    ['https://www.amazon.com.au/Kitchen-Tools-Gadgets/b/?ie=UTF8&node=5016613051&ref_=sv_kit_4', 'kitchen gadgets'],
    ['https://www.amazon.com.au/Kitchen-Storage-Organisation/b/?ie=UTF8&node=5016612051&ref_=sv_kit_5', 'kitchen storage'],
    ['https://www.amazon.com.au/Coffee-Tea-Espresso/b/?ie=UTF8&node=5016608051&ref_=sv_kit_6', 'drinks and coffee'],
    ['https://www.amazon.com.au/Cookware/b/?ie=UTF8&node=5016609051&ref_=sv_kit_7', 'cookware'],
    ['https://www.amazon.com.au/Bakeware/b/?ie=UTF8&node=5016607051&ref_=sv_kit_8', 'bakeware'],
    ['https://www.amazon.com.au/b/?ie=UTF8&node=5379065051&ref_=sv_kit_9', 'cleaning supplies'],
    ['https://www.amazon.com.au/s?rh=n%3A5555308051&s=popularity-rank&fs=true&ref=lp_5555308051_sar', 'wine and beer'],
    ['https://www.amazon.com.au/Beds-Furniture/b/?ie=UTF8&node=5581860051&ref_=sv_pets_6', 'dogs'],
    ['https://www.amazon.com.au/Electronics-Gadgets/b/?ie=UTF8&node=5043975051&ref_=sv_spt_5', 'sports tech'],
    ['https://www.amazon.com.au/Golf-Equipment/b/?ie=UTF8&node=5043952051&ref_=sv_spt_6', 'golf'],
    ['https://www.amazon.com.au/Running-Equipment/b/?ie=UTF8&node=5043966051&ref_=sv_spt_7', 'running'],
    ['https://www.amazon.com.au/Cycling-Equipment/b/?ie=UTF8&node=5043937051&ref_=sv_spt_8', 'cycling'],
    # ['https://www.amazon.com.au/Sports-Outdoor-Apparel/b/?ie=UTF8&node=5043972051&ref_=sv_spt_9', 'sport clothes'],
    ['https://www.amazon.com.au/Sports-Footwear/b/?ie=UTF8&node=5043948051&ref_=sv_spt_10', 'sports shoes'],
    ['https://www.amazon.com.au/Office-Electronics/b/?ie=UTF8&node=4915578051&ref_=sv_off_3', 'office electronics'],
    ['https://www.amazon.com.au/Desk-Accessories-Storage-Products/b/?ie=UTF8&node=4915629051&ref_=sv_off_4', 'office organisation'],
    ['https://www.amazon.com.au/Office-Supplies/b/?ie=UTF8&node=4915580051&ref_=sv_off_5', 'office supplies'],
    ['https://www.amazon.com.au/Office-Paper-Products/b/?ie=UTF8&node=4915579051&ref_=sv_off_6', 'paper products'],
    ['https://www.amazon.com.au/Pens-Pencils-Writing-Supplies/b/?ie=UTF8&node=4915581051&ref_=sv_off_7', 'pens and writing'],
    ['https://www.amazon.com.au/Printers-Accessories/b/?ie=UTF8&node=4913314051&ref_=sv_off_8', 'printers and ink'],
    ['https://www.amazon.com.au/School-Educational-Supplies/b/?ie=UTF8&node=4915582051&ref_=sv_off_9', 'school supplies'],
    ['https://www.amazon.com.au/Arts-Crafts-Supplies/b/?ie=UTF8&node=5030677051&ref_=sv_toys_3', 'arts and crafts'],
    ['https://www.amazon.com.au/Building-Construction-Toys/b/?ie=UTF8&node=5030679051&ref_=sv_toys_4', 'building toys'],
    ['https://www.amazon.com.au/Sport-Outdoor-Toys/b/?ie=UTF8&node=5030698051&ref_=sv_toys_5', 'outdoor play'],
    ['https://www.amazon.com.au/Learning-Education-Toys/b/?ie=UTF8&node=5030688051&ref_=sv_toys_6', 'learning games'],
    ['https://www.amazon.com.au/Board-Games/b/?ie=UTF8&node=5030765051&ref_=sv_toys_7', 'board games'],
]

# ─── Deduplicate URL list by URL ──────────────────────────────────────────────
seen_urls = set()
deduped_url_list = []
for item in url_list:
    if item[0] not in seen_urls:
        seen_urls.add(item[0])
        deduped_url_list.append(item)

print(f"Total categories after dedup: {len(deduped_url_list)}")

# ─── Run ──────────────────────────────────────────────────────────────────────

NUM_THREADS = 2

chunks = split_chunks(deduped_url_list, NUM_THREADS)
drivers = [driver_setup() for _ in range(NUM_THREADS)]

try:
    with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
        executor.map(get_items, chunks, drivers)
finally:
    for driver in drivers:
        try:
            driver.quit()
        except Exception:
            pass

print(f"\nDone. Output saved to: {OUTPUT_DIR}/")