import os
import asyncio
from playwright.async_api import async_playwright, TimeoutError, Error
from dotenv import load_dotenv
import json
from typing import List, Dict

from segmentation import attach_segments

# Load environment variables
load_dotenv()

async def verify_linkedin_session(page) -> bool:
    """Verify if the LinkedIn session is valid."""
    try:
        print("🔍 Verifying LinkedIn session...")
        
        # Navigate directly to feed page with 60s timeout
        try:
            await page.goto(
                'https://www.linkedin.com/feed/',
                timeout=60000,
                wait_until='domcontentloaded'
            )
        except Exception as e:
            # If we get a redirect error, wait a bit and check the final URL
            if 'redirect' in str(e).lower() or 'ERR_TOO_MANY_REDIRECTS' in str(e):
                print("⚠️ Redirect detected, waiting for page to settle...")
                await page.wait_for_timeout(3000)
                current_url = page.url
                print(f"📍 Final URL after redirects: {current_url}")
                
                # If we're on LinkedIn and not login, try to proceed
                if 'linkedin.com' in current_url and 'login' not in current_url.lower():
                    print("✅ On LinkedIn domain - attempting to verify...")
                    # Try to wait for page to load
                    try:
                        await page.wait_for_load_state('domcontentloaded', timeout=10000)
                    except:
                        pass
                else:
                    print("❌ Not logged in — redirected to login or error page")
                    return False
            else:
                raise
        
        # Wait for search input to verify login success
        try:
            await page.wait_for_selector('input[placeholder="Search"]', timeout=10000)
            print("✅ Logged in successfully")
            return True
        except TimeoutError:
            # Check current URL as fallback
            current_url = page.url
            if 'linkedin.com' in current_url and 'login' not in current_url.lower() and 'feed' in current_url:
                print("✅ On feed page - assuming logged in")
                return True
            print("❌ Not logged in — session cookie might be expired or incorrect")
            return False
            
    except Error as e:
        print(f"❌ Error during login verification: {e}")
        return False

async def setup_linkedin_session(browser):
    """Setup LinkedIn session using li_at cookie. Returns page if successful."""
    try:
        # Get cookie value
        cookie_value = os.getenv('LINKEDIN_SESSION_COOKIE')
        if not cookie_value:
            print("❌ LinkedIn session cookie not found in .env file")
            return None

        # Create new context
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
        )
        
        page = await context.new_page()
        
        # Set the cookie
        await context.add_cookies([{
            'name': 'li_at',
            'value': cookie_value,
            'domain': '.linkedin.com',
            'path': '/',
            'secure': True,
            'httpOnly': True
        }])
        
        # Verify the session
        if not await verify_linkedin_session(page):
            return None
            
        return page
            
    except Error as e:
        print(f"❌ Playwright error: {e}")
        return None
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return None

async def enrich_profile_from_profile_page(page, person: Dict, max_profiles: int = 50) -> Dict:
    """
    Enrich a person's profile by visiting their LinkedIn profile page.
    Extracts: headline, about snippet, education section.
    
    WARNING: Use sparingly to avoid rate limiting. Cap at max_profiles per run.
    """
    # Rate limiting: sleep between profile visits
    import asyncio
    await asyncio.sleep(2)  # 2 second delay between visits
    
    try:
        profile_url = person.get('profile_url', '')
        if not profile_url:
            return person
        
        # Navigate to profile page
        await page.goto(profile_url, timeout=30000, wait_until='domcontentloaded')
        await page.wait_for_timeout(2000)  # Wait for content to load
        
        enriched = dict(person)
        
        # Extract headline (the tagline under the name)
        try:
            headline_elem = await page.query_selector('.text-heading-xlarge, .pv-text-details__left-panel h1')
            if headline_elem:
                enriched['headline'] = await headline_elem.inner_text()
        except:
            pass
        
        # Extract "About" section
        try:
            about_section = await page.query_selector('#about ~ .pvs-list__outer-container, .core-section-container__content')
            if about_section:
                about_text = await about_section.inner_text()
                # Limit to first 500 chars to avoid huge text
                enriched['about'] = about_text[:500] if about_text else ''
        except:
            pass
        
        # Extract education section
        try:
            education_section = await page.query_selector('#education ~ .pvs-list__outer-container')
            if education_section:
                education_items = await education_section.query_selector_all('.pvs-list__item')
                education_list = []
                for item in education_items[:5]:  # Limit to top 5 education entries
                    try:
                        edu_text = await item.inner_text()
                        if edu_text:
                            education_list.append(edu_text.strip())
                    except:
                        continue
                enriched['education'] = education_list
        except:
            pass
        
        return enriched
        
    except Exception as e:
        print(f"⚠️ Error enriching profile for {person.get('name', 'Unknown')}: {e}")
        return person  # Return original if enrichment fails


async def extract_connection_info(connection) -> Dict:
    """Extract information from a single connection element."""
    try:
        # Get the profile link and name
        profile_link = await connection.wait_for_selector(
            'a.ember-view.mn-connection-card__link',
            timeout=5000
        )
        profile_url = await profile_link.get_attribute('href')
        profile_url = f"https://www.linkedin.com{profile_url}"
        
        name = await profile_link.inner_text()
        
        # Get occupation details
        occupation_element = await connection.query_selector('.mn-connection-card__occupation')
        occupation_text = await occupation_element.inner_text() if occupation_element else ''
        
        # Split occupation text into title and company if possible
        occupation_parts = occupation_text.split(' at ', 1)
        job_title = occupation_parts[0].strip()
        company = occupation_parts[1].strip() if len(occupation_parts) > 1 else ''
        
        return {
            'name': name,
            'job_title': job_title,
            'company': company,
            'profile_url': profile_url,
            'connection_status': 'connected',
            'source': 'connection',
            'email': '',  # Will be populated if found during enrichment
            'potential_opportunity': '',  # Will be populated during segmentation
            'segments': []  # Will be populated during segmentation
        }
    except TimeoutError:
        print("⚠️ Timeout while extracting connection info")
        return None
    except Exception as e:
        print(f"⚠️ Error extracting connection info: {e}")
        return None

async def fetch_connections(page) -> List[Dict]:
    """Fetch all connections from the connections page."""
    print("📑 Fetching connections...")
    connections_data = []
    processed_urls = set()
    
    # Navigate to connections page if not already there
    if 'connections' not in page.url:
        print("📍 Navigating to connections page...")
        try:
            await page.goto(
                'https://www.linkedin.com/mynetwork/invite-connect/connections/',
                timeout=60000,
                wait_until='domcontentloaded'
            )
            await page.wait_for_timeout(3000)  # Wait for page to load
            
            # Wait for connection cards with multiple selector attempts
            selectors = ['.mn-connection-card', '.reusable-search__result-container', '.entity-result']
            found = False
            for selector in selectors:
                try:
                    await page.wait_for_selector(selector, timeout=10000)
                    print(f"✅ Found connections using selector: {selector}")
                    found = True
                    break
                except TimeoutError:
                    continue
            
            if not found:
                print("⚠️ No connection cards found - page might still be loading")
                await page.wait_for_timeout(5000)  # Wait a bit more
        except Exception as e:
            print(f"⚠️ Error navigating to connections page: {e}")
            print(f"   Current URL: {page.url}")
    
    # Scroll and load connections (up to 10 scrolls or until no new items)
    max_scrolls = 10
    no_new_items_count = 0
    
    for i in range(max_scrolls):
        previous_count = len(connections_data)
        
        # Scroll to bottom
        await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
        await page.wait_for_timeout(2000)
        
        # Get all connection cards with multiple selector attempts
        connections = await page.query_selector_all('.mn-connection-card')
        if not connections:
            # Try alternative selectors
            connections = await page.query_selector_all('.reusable-search__result-container, .entity-result')
        
        if not connections:
            print("⚠️ No connection cards found on this scroll")
            continue
        
        print(f"   Found {len(connections)} connection cards")
        
        # Process new connections
        for connection in connections:
            try:
                # Get URL to check for duplicates
                url_elem = await connection.query_selector('a.ember-view.mn-connection-card__link')
                if not url_elem:
                    continue
                    
                url = await url_elem.get_attribute('href')
                if url in processed_urls:
                    continue
                    
                connection_info = await extract_connection_info(connection)
                if connection_info:
                    connections_data.append(connection_info)
                    processed_urls.add(url)
            except Exception as e:
                print(f"⚠️ Error processing connection: {e}")
                continue
        
        current_count = len(connections_data)
        print(f"✅ Processed {current_count} connections so far...")
        
        # Check if we got new items
        if current_count == previous_count:
            no_new_items_count += 1
            if no_new_items_count >= 2:  # Stop if no new items for 2 consecutive scrolls
                print("📑 No more new connections found")
                break
        else:
            no_new_items_count = 0
    
    return connections_data


async def fetch_following(page) -> List[Dict]:
    """Fetch people you follow from LinkedIn."""
    print("📑 Fetching people you follow...")
    following_data = []
    processed_urls = set()
    
    try:
        # Navigate to following page
        await page.goto(
            'https://www.linkedin.com/mynetwork/invite-connect/connections/?connectionType=following',
            timeout=60000,
            wait_until='domcontentloaded'
        )
        
        # Wait for content to load
        await page.wait_for_timeout(3000)
        
        # Try to find following cards (may use similar selectors)
        # LinkedIn may use different selectors for following vs connections
        following_cards = await page.query_selector_all('.mn-connection-card, .reusable-search__result-container')
        
        if not following_cards:
            print("⚠️ No following cards found - may need to adjust selectors")
            return []
        
        # Scroll and load following
        max_scrolls = 5
        for i in range(max_scrolls):
            # Scroll to bottom
            await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await page.wait_for_timeout(2000)
            
            # Get all following cards
            following_cards = await page.query_selector_all('.mn-connection-card, .reusable-search__result-container')
            
            # Process new following
            for card in following_cards:
                try:
                    # Try to extract similar info
                    link_elem = await card.query_selector('a[href*="/in/"]')
                    if not link_elem:
                        continue
                    
                    url = await link_elem.get_attribute('href')
                    if not url or url in processed_urls:
                        continue
                    
                    # Extract name
                    name_elem = await card.query_selector('.mn-connection-card__link, .entity-result__title-text a')
                    if not name_elem:
                        continue
                    
                    name = await name_elem.inner_text()
                    
                    # Extract occupation
                    occupation_elem = await card.query_selector('.mn-connection-card__occupation, .entity-result__primary-subtitle')
                    occupation_text = await occupation_elem.inner_text() if occupation_elem else ''
                    
                    occupation_parts = occupation_text.split(' at ', 1)
                    job_title = occupation_parts[0].strip()
                    company = occupation_parts[1].strip() if len(occupation_parts) > 1 else ''
                    
                    profile_url = f"https://www.linkedin.com{url}" if not url.startswith('http') else url
                    
                    following_info = {
                        'name': name,
                        'job_title': job_title,
                        'company': company,
                        'profile_url': profile_url,
                        'connection_status': 'following',
                        'source': 'following',
                        'email': '',
                        'potential_opportunity': '',
                        'segments': []
                    }
                    
                    following_data.append(following_info)
                    processed_urls.add(url)
                except Exception as e:
                    print(f"⚠️ Error processing following: {e}")
                    continue
            
            print(f"✅ Processed {len(following_data)} following so far...")
        
    except Exception as e:
        print(f"⚠️ Error fetching following: {e}")
        # Return empty list if following page is not accessible
    
    return following_data


async def scrape_connections(enrich_profiles: bool = False, max_enrich: int = 50) -> List[Dict]:
    """
    Main function to scrape LinkedIn connections.
    
    Args:
        enrich_profiles: If True, visit individual profile pages for deeper data (headline, about, education)
        max_enrich: Maximum number of profiles to enrich (rate limiting safety)
    """
    async with async_playwright() as p:
        # Launch browser with visual debugging enabled
        browser = await p.chromium.launch(
            headless=False  # Enable visual debugging
        )
        
        try:
            # Setup LinkedIn session
            page = await setup_linkedin_session(browser)
            if not page:
                return []
            
            # Fetch connections and following
            connections_data = await fetch_connections(page)
            following_data = await fetch_following(page)
            
            # Combine and normalize
            all_people = connections_data + following_data
            
            # Optional: Enrich profiles with deeper data
            if enrich_profiles:
                print(f"🔍 Enriching up to {max_enrich} profiles with additional data...")
                enriched_count = 0
                for i, person in enumerate(all_people):
                    if enriched_count >= max_enrich:
                        print(f"⚠️ Reached enrichment limit of {max_enrich} profiles")
                        break
                    all_people[i] = await enrich_profile_from_profile_page(page, person, max_enrich)
                    enriched_count += 1
                    if (i + 1) % 10 == 0:
                        print(f"  Enriched {i + 1}/{min(len(all_people), max_enrich)} profiles...")
            
            # Attach segmentation data
            all_people_with_segments = attach_segments(all_people)

            # Save the data to a JSON file
            with open('connections.json', 'w', encoding='utf-8') as f:
                json.dump(all_people_with_segments, f, indent=2, ensure_ascii=False)
            
            print(f"🎉 Successfully scraped {len(connections_data)} connections and {len(following_data)} following")
            return all_people_with_segments
            
        except Exception as e:
            print(f"❌ Error during scraping: {e}")
            return []
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(scrape_connections()) 