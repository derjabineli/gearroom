from patchright.sync_api import sync_playwright
import pandas as pd
import json
import os
import re
from collections import deque

def get_fender_products(playwright):
    user_data_dir = os.path.join(os.getcwd(), "user_data")
    browser = playwright.chromium.launch_persistent_context(
        user_data_dir=user_data_dir,
        channel="chrome",
        headless=False,
        no_viewport=True,
    )

    product_queue = deque()
    scraped_links = set()
    scraped_count = 0

    page = browser.new_page()

    page.goto("https://www.fender.com/collections/electric-basses/?page=3")

    # Only select visible product links
    products = page.locator('a[data-product-name]:visible')

    # Get the count of visible products and print it
    product_count = products.count()
    print(f"Found {product_count} visible products to scrape")

    for p in products.element_handles():
        link = "https://www.fender.com"+p.get_attribute("href")
        product_queue.append(link)

    while product_queue:
        product_link = product_queue.pop()
        
        # Skip if we've already scraped this link
        if product_link in scraped_links:
            continue
            
        scraped_links.add(product_link)
        
        # Get variant links from this product
        variant_links = scrape_product_and_find_variants(page, product_link)
        
        # Add variant links to the queue if they haven't been scraped
        if variant_links:
            for variant_link in variant_links:
                if variant_link not in scraped_links:
                    product_queue.append(variant_link)
        
        scraped_count += 1

    browser.close()

def scrape_product_and_find_variants(page, link):
    page.goto(link)
        
    model_locator = page.locator("div.product-model-number")
    if model_locator.count() <= 0:
        return

    model_number_text = page.query_selector("div.product-model-number").inner_text().replace("\n", "").strip()
    # Clean to digits only (e.g., "Model #: 0990638003" -> "0990638003")
    model_number = re.sub(r"\D+", "", model_number_text)
    price = page.query_selector("span.price-item").inner_text().replace("\n", "").strip()
    title = page.query_selector("h1.product-title").inner_text().strip()

    # Skip items without a model number
    if not model_number:
        print(f"Missing model number. Title='{title}' Link={link}")
        return

    guitar = {}
    guitar_specs = {}
    sections = page.locator("div.product-specs-section:visible")
    sec_count = sections.count()
    for i in range(sec_count):
        section = sections.nth(i)
        spec_heading = section.locator("h3.product-specs-section-header").inner_text().strip()
        if spec_heading not in guitar_specs:
            guitar_specs[spec_heading] = {}
        
        properties = section.locator("div.product-specs-props")
        prop_count = properties.count()
        for j in range(prop_count):
            prop = properties.nth(j)
            prop_name = prop.locator("h4.product-specs-heading").inner_text().strip()
            prop_val = prop.locator("p.product-specs-content").inner_text().strip()
            
            guitar_specs[spec_heading][prop_name] = prop_val


    guitar["ModelNumber"] = model_number
    guitar["Price"] = price
    guitar["Title"] = title
    guitar["Specs"] = guitar_specs
    guitar["Link"] = link

    # Ensure data directory exists next to this script
    script_dir = os.path.dirname(__file__)
    data_dir = os.path.join(script_dir, "data/fender_basses")
    os.makedirs(data_dir, exist_ok=True)

    # Use cleaned model number as filename
    file_name = f"{model_number}.json"
    file_path = os.path.join(data_dir, file_name)

    with open(file_path, "w") as f:
        json.dump(guitar, f, indent=2)

    print(f"Scraping variants for {link}")

    color_field_set = page.locator("fieldset.product-form__input--swatch:visible")
    print(f"Found {color_field_set.count()} color field sets")
    
    if color_field_set.count() == 0:
        print("No color field sets found")
        return list(variants)
    
    # Get the first fieldset
    first_fieldset = color_field_set.first
    color_options = first_fieldset.locator("label:visible")
    print(f"Found {color_options.count()} color options")
    variants = set()
    
    # Get the current URL first (this is the base variant)
    current_url = page.url
    variants.add(current_url)
    
    for i in range(color_options.count()):
        color_option = color_options.nth(i)
        print(f"Clicking color option {i}: {color_option}")
        
        try:
            # Click the label
            color_option.click()
            
            # Wait for any potential navigation with a shorter timeout
            try:
                page.wait_for_load_state('networkidle', timeout=5000)
            except:
                # If networkidle times out, just wait for domcontentloaded
                page.wait_for_load_state('domcontentloaded', timeout=3000)
            
            new_url = page.url
            print(f"New URL after click: {new_url}")
            
            # Add the new URL to the set (sets automatically handle duplicates)
            variants.add(new_url)
            
            # Navigate back to the original product page for the next iteration

            
        except Exception as e:
            print(f"Error clicking color option {i}: {e}")
            continue
    
    print(f"Found {len(variants)} unique variants")
    return list(variants)


with sync_playwright() as playwright:
    get_fender_products(playwright)