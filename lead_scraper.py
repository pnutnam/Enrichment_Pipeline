import logging
import time
import re
import json
from collections import Counter
from urllib.parse import urlparse
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from instagram_scraper.driver_utils import get_driver

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def find_leads(city: str, state: str, keyword: str):
    """
    Searches for businesses on Google Maps and extracts lead information.
    
    Args:
        city (str): City name.
        state (str): State abbreviation or name.
        keyword (str): Industry or keyword (required).
        
    Returns:
        list: A list of dictionaries containing lead data.
    """
    if not keyword:
        raise ValueError("Keyword is required.")
        
    search_query = f"{keyword} in {city}, {state}".strip().replace(" ,", ",")
    logger.info(f"Searching for: {search_query}")
    
    driver = get_driver()
    results_data = []
    
    try:
        driver.get("https://www.google.com/maps")
        
        # Handle cookie consent if needed (omitted for now as usually not needed in headless/US)
        
        # Search
        wait = WebDriverWait(driver, 20)
        search_box = wait.until(EC.presence_of_element_located((By.ID, "searchboxinput")))
        search_box.clear()
        search_box.send_keys(search_query)
        search_box.send_keys(Keys.ENTER)
        
        # Wait for results to load
        # Look for the feed of results
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='feed']")))
        except:
            logger.warning("No results feed found. Might be a single result or no results.")
            # TODO: Handle single result case
            
        # Scroll to load some results
        feed = driver.find_element(By.CSS_SELECTOR, "div[role='feed']")
        for _ in range(3): # Scroll a bit to get ~10-20 results
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", feed)
            time.sleep(2)
            
        # Get list items
        # The selectors for result items can vary. Usually a[href*='/maps/place/'] inside the feed.
        # We collect URLs first to avoid stale elements.
        link_elements = feed.find_elements(By.CSS_SELECTOR, "a[href*='/maps/place/']")
        urls = []
        for el in link_elements:
            href = el.get_attribute("href")
            if href and href not in urls:
                urls.append(href)
        
        # Limit to top 5-10 for this implementation to be fast
        urls = urls[:5] 
        logger.info(f"Found {len(urls)} listings. Processing...")
        
        for url in urls:
            try:
                logger.info(f"Processing: {url}")
                driver.get(url)
                
                # Basic Data Container
                data = {
                    "first_name": None,
                    "last_name": None,
                    "email": None,
                    "role": None,
                    "company": None,
                    "website": None,
                    "metadata": {
                        "url": url,
                        "address": None,
                        "phone": None,
                        "rating": None,
                        "review_count": None,
                        "reviews_analyzed": 0,
                        "mentioned_names_stats": {}
                    }
                }
                
                # Extract Name
                try:
                    data["company"] = wait.until(EC.presence_of_element_located((By.TAG_NAME, "h1"))).text
                except:
                    pass
                    
                # Extract Website
                try:
                    # Look for the website button (usually has 'authority' in item-id or specific icon)
                    website_btn = driver.find_element(By.CSS_SELECTOR, "a[data-item-id='authority']")
                    data["website"] = website_btn.get_attribute("href")
                except:
                    pass
                    
                # Extract Reviews & Analyze for Names
                # Click Reviews Tab
                try:
                    reviews_tab = driver.find_element(By.CSS_SELECTOR, "button[role='tab'][aria-label*='Reviews']")
                    reviews_tab.click()
                    time.sleep(2)
                    
                    # Scroll reviews
                    # Find the reviews container. It's usually the last div with tabindex=-1 in the main role
                    # This selector is tricky and changes. 
                    # A robust way is to find the container that has review elements.
                    reviews_container = driver.find_element(By.XPATH, "//div[@role='main']//div[@tabindex='-1']")
                    
                    for _ in range(3):
                        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", reviews_container)
                        time.sleep(1)
                        
                    # Expand "See more"
                    more_btns = driver.find_elements(By.CSS_SELECTOR, "button[aria-label*='See more']")
                    for btn in more_btns:
                        try:
                            driver.execute_script("arguments[0].click();", btn)
                        except:
                            pass
                            
                    # Get Review Text
                    review_elements = driver.find_elements(By.CSS_SELECTOR, "div[data-review-id]")
                    all_text = []
                    for review_el in review_elements:
                        try:
                            text_el = review_el.find_element(By.CSS_SELECTOR, "span[class*='wiI7pd']")
                            all_text.append(text_el.text)
                        except:
                            pass
                            
                    data["metadata"]["reviews_analyzed"] = len(all_text)
                    
                    # Analyze Names
                    name_counts = Counter()
                    role_map = {} # name -> role found near it
                    
                    # Regex for Proper Names (First Last)
                    # Exclude common words and place names
                    exclude_list = {
                        'The', 'Great', 'Good', 'Best', 'Very', 'Highly', 'Thank', 'Thanks', 
                        'Customer', 'Service', 'Food', 'Place', 'Time', 'Staff', 'Google', 
                        'Review', 'Owner', 'Manager', 'San', 'Francisco', 'Los', 'Angeles', 
                        'New', 'York', 'Marketing', 'Agency', 'Digital', 'Media', 'Consulting',
                        'Business', 'Services', 'Company', 'Inc', 'Llc', 'Group', 'Solutions',
                        'Global', 'International', 'National', 'American', 'United', 'State',
                        'City', 'County', 'Area', 'Bay', 'Valley', 'North', 'South', 'East', 'West',
                        'Street', 'Avenue', 'Road', 'Blvd', 'Drive', 'Lane', 'Court', 'Plaza',
                        'Square', 'Center', 'Park', 'Garden', 'View', 'Point', 'Hill', 'Heights',
                        'Team', 'Crew', 'Family', 'Friends', 'Community', 'Support', 'Help',
                        'Contact', 'Info', 'Email', 'Phone', 'Call', 'Text', 'Message', 'Chat',
                        'Website', 'Link', 'Click', 'Here', 'More', 'Read', 'See', 'View',
                        'Open', 'Close', 'Hours', 'Day', 'Week', 'Month', 'Year', 'Today',
                        'Tomorrow', 'Yesterday', 'Now', 'Later', 'Soon', 'Always', 'Never',
                        'Love', 'Like', 'Hate', 'Dislike', 'Enjoy', 'Recommend', 'Suggest',
                        'Professional', 'Expert', 'Specialist', 'Master', 'Guru', 'Ninja',
                        'Rockstar', 'Super', 'Awesome', 'Amazing', 'Wonderful', 'Fantastic',
                        'Excellent', 'Perfect', 'Beautiful', 'Lovely', 'Nice', 'Cool', 'Fun',
                        'Happy', 'Sad', 'Angry', 'Upset', 'Disappointed', 'Frustrated',
                        'Challenger', 'Brand', 'Strategy', 'Creative', 'Design', 'Development',
                        'Choosing', 'Definitely', 'Before', 'After', 'During', 'Since', 'Because',
                        'However', 'Although', 'Though', 'While', 'Until', 'Unless', 'Except',
                        'Without', 'Within', 'Between', 'Among', 'Across', 'Through', 'Throughout',
                        'Against', 'Above', 'Below', 'Under', 'Over', 'Into', 'Onto', 'Upon',
                        'About', 'Around', 'Behind', 'Beside', 'Beyond', 'Inside', 'Outside',
                        'Near', 'Next', 'Past', 'Toward', 'Towards', 'Underneath', 'Unlike',
                        'Versus', 'Via', 'With', 'Within', 'Without', 'According', 'Because',
                        'Considering', 'Concerning', 'Regarding', 'Respecting', 'Pending',
                        'Following', 'Including', 'Excluding', 'Given', 'Provided', 'Assuming',
                        'Supposing', 'Admitting', 'Allowing', 'Barring', 'Counting', 'Failing',
                        'Lacking', 'Wanting', 'Wishing', 'Hoping', 'Expecting', 'Intending',
                        'Planning', 'Trying', 'Attempting', 'Striving', 'Seeking', 'Looking',
                        'Searching', 'Finding', 'Discovering', 'Learning', 'Knowing', 'Understanding',
                        'Thinking', 'Believing', 'Feeling', 'Sensing', 'Seeing', 'Hearing',
                        'Smelling', 'Tasting', 'Touching', 'Holding', 'Keeping', 'Having',
                        'Getting', 'Making', 'Doing', 'Going', 'Coming', 'Taking', 'Giving',
                        'Bringing', 'Sending', 'Receiving', 'Buying', 'Selling', 'Paying',
                        'Spending', 'Costing', 'Saving', 'Losing', 'Winning', 'Earning',
                        'Working', 'Playing', 'Running', 'Walking', 'Driving', 'Flying',
                        'Riding', 'Sailing', 'Swimming', 'Eating', 'Drinking', 'Sleeping',
                        'Waking', 'Talking', 'Speaking', 'Saying', 'Telling', 'Asking',
                        'Answering', 'Replying', 'Responding', 'Writing', 'Reading',
                        'Marketing', 'Agency', 'Consulting', 'Services', 'Solutions',
                        'Enterprises', 'Ventures', 'Partners', 'Associates', 'Group',
                        'Team', 'Crew', 'Staff', 'Employees', 'Workers', 'Members',
                        'Internet', 'Web', 'Online', 'Digital', 'Media', 'Global'
                    }
                    # Stricter pattern: 
                    # 1. First char upper, rest lower. 
                    # 2. Two words. 
                    # 3. No weird chars.
                    name_pattern = re.compile(r'\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b')
                    
                    for text in all_text:
                        matches = name_pattern.findall(text)
                        for name in matches:
                            parts = name.split()
                            # Check if any part is in exclude list
                            if any(p in exclude_list for p in parts):
                                continue
                                
                            # Check if name is similar to company name
                            if data["company"] and name.lower() in data["company"].lower():
                                continue
                                
                            # Extra heuristic: Common verbs/adverbs at start often indicate not a name
                            # e.g. "Highly Recommend", "Great Service" (already in exclude), but "Choosing Jives"
                            # We added 'Choosing' to exclude list.
                            
                            name_counts[name] += 1
                                
                            # Try to find role near name
                            # Simple heuristic: look for role keywords in the same sentence or nearby
                            role_keywords = [
                                'owner', 'manager', 'ceo', 'founder', 'director', 'dentist', 'doctor', 
                                'stylist', 'mechanic', 'chef', 'president', 'partner', 'principal',
                                'consultant', 'specialist', 'coordinator', 'agent', 'broker', 'lead',
                                'head', 'chief', 'executive', 'admin', 'administrator'
                            ]
                            lower_text = text.lower()
                            lower_name = name.lower()
                            if lower_name in lower_text:
                                # Check context
                                for role in role_keywords:
                                    if role in lower_text:
                                        # If role is close to name (simple check: same review)
                                        # We could be more precise with distance
                                        if name not in role_map:
                                            role_map[name] = role
                    
                    data["metadata"]["mentioned_names_stats"] = dict(name_counts)
                    
                    if name_counts:
                        most_common_name = name_counts.most_common(1)[0][0]
                        parts = most_common_name.split()
                        data["first_name"] = parts[0]
                        data["last_name"] = " ".join(parts[1:])
                        data["role"] = role_map.get(most_common_name, "Mentioned in Reviews")
                        
                except Exception as e:
                    logger.warning(f"Error processing reviews for {url}: {e}")

                results_data.append(data)
                
            except Exception as e:
                logger.error(f"Error processing listing {url}: {e}")
                
        # Phase 2: Visit Websites for Emails
        for item in results_data:
            if item["website"]:
                try:
                    logger.info(f"Visiting website: {item['website']}")
                    driver.get(item["website"])
                    time.sleep(3) # Wait for load
                    
                    page_source = driver.page_source
                    
                    # Simple Email Regex
                    email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
                    emails = set(email_pattern.findall(page_source))
                    
                    # Filter junk
                    valid_emails = []
                    for email in emails:
                        lower = email.lower()
                        if not any(x in lower for x in ['.png', '.jpg', '.gif', 'sentry', 'example.com', 'wix.com']):
                            valid_emails.append(email)
                            
                    if valid_emails:
                        item["email"] = ", ".join(valid_emails)
                        
                except Exception as e:
                    logger.warning(f"Error scraping website {item['website']}: {e}")
                    
    finally:
        driver.quit()
        
    return results_data

if __name__ == "__main__":
    # Test run
    import sys
    if len(sys.argv) > 3:
        city, state, keyword = sys.argv[1], sys.argv[2], sys.argv[3]
        results = find_leads(city, state, keyword)
        print(json.dumps(results, indent=2))
    else:
        print("Usage: python lead_scraper.py <city> <state> <keyword>")
