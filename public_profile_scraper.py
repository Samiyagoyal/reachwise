"""
Public Profile Scraper - Safely scrape public LinkedIn profiles
No login required, slow and respectful scraping.
"""
import asyncio
import random
import json
import os
from typing import Dict, List, Optional
from playwright.async_api import async_playwright, TimeoutError, Error
import time

# File to store enriched profile data
ENRICHED_DATA_FILE = "enriched_profiles.json"

def load_enriched_data():
    """Load previously enriched profiles from cache."""
    if os.path.exists(ENRICHED_DATA_FILE):
        try:
            with open(ENRICHED_DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_enriched_data(enriched_dict):
    """Save enriched profiles to cache file."""
    with open(ENRICHED_DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(enriched_dict, f, indent=2, ensure_ascii=False)

def merge_enriched_data(people: List[Dict], enriched_cache: Dict) -> List[Dict]:
    """Merge cached enriched data into people list."""
    for person in people:
        profile_url = person.get('profile_url', '')
        if profile_url in enriched_cache:
            cached = enriched_cache[profile_url]
            person['headline'] = cached.get('headline', person.get('headline', ''))
            person['about'] = cached.get('about', person.get('about', ''))
            person['education'] = cached.get('education', person.get('education', ''))
            person['location'] = cached.get('location', person.get('location', ''))
    return people


async def scrape_public_profile(page, profile_url: str) -> Dict:
    """
    Scrape a public LinkedIn profile (no login required).
    Returns enriched data or empty dict if failed.
    """
    enriched = {
        'headline': '',
        'about': '',
        'education': '',
        'skills': '',
        'location': ''
    }
    
    if not profile_url or 'linkedin.com/in/' not in profile_url:
        return enriched
    
    try:
        # Navigate to profile
        await page.goto(profile_url, timeout=30000, wait_until='domcontentloaded')
        await page.wait_for_timeout(2000)  # Wait for page to load
        
        # Check if we're blocked or redirected to login
        current_url = page.url
        if 'login' in current_url.lower() or 'challenge' in current_url.lower():
            print(f"  ⚠️ Profile requires login: {profile_url}")
            return enriched
        
        # Wait a bit more for dynamic content
        await page.wait_for_timeout(3000)
        
        # Try to detect if profile is actually visible (check for name element)
        name_visible = False
        name_selectors = [
            '.text-heading-xlarge',
            'h1',
            '.pv-text-details__left-panel h1',
            '.ph5 h1'
        ]
        for selector in name_selectors:
            try:
                name_elem = await page.query_selector(selector)
                if name_elem:
                    name_text = await name_elem.inner_text()
                    if name_text and len(name_text.strip()) > 0:
                        name_visible = True
                        break
            except:
                continue
        
        if not name_visible:
            print(f"  ⚠️ Profile appears private or not accessible: {profile_url}")
            return enriched
        
        # Extract headline (usually visible on public profiles)
        try:
            # Try multiple selectors for headline
            headline_selectors = [
                '.text-heading-xlarge',
                '.pv-text-details__left-panel h1',
                'h1.text-heading-xlarge',
                '.ph5 h1'
            ]
            
            for selector in headline_selectors:
                try:
                    headline_elem = await page.query_selector(selector)
                    if headline_elem:
                        headline_text = await headline_elem.inner_text()
                        if headline_text and len(headline_text.strip()) > 0:
                            enriched['headline'] = headline_text.strip()
                            break
                except:
                    continue
        except Exception as e:
            pass
        
        # Extract about section (if public)
        try:
            about_selectors = [
                '#about ~ .pvs-list__outer-container',
                '.core-section-container__content',
                '#about + *',
                '.pv-about-section .pv-about__summary-text'
            ]
            
            for selector in about_selectors:
                try:
                    about_elem = await page.query_selector(selector)
                    if about_elem:
                        about_text = await about_elem.inner_text()
                        if about_text:
                            # Limit to first 500 chars
                            enriched['about'] = about_text.strip()[:500]
                            break
                except:
                    continue
        except Exception as e:
            pass
        
        # Extract education (if public)
        try:
            # Scroll to education section
            await page.evaluate('window.scrollTo(0, document.body.scrollHeight * 0.3)')
            await page.wait_for_timeout(1000)
            
            education_selectors = [
                '#education ~ .pvs-list__outer-container',
                '.education-section',
                '[data-section="education"]'
            ]
            
            for selector in education_selectors:
                try:
                    edu_elem = await page.query_selector(selector)
                    if edu_elem:
                        edu_text = await edu_elem.inner_text()
                        if edu_text:
                            # Extract school names and degrees
                            enriched['education'] = edu_text.strip()[:300]
                            break
                except:
                    continue
        except Exception as e:
            pass
        
        # Extract location (usually visible)
        try:
            location_selectors = [
                '.text-body-small.inline.t-black--light.break-words',
                '.pv-text-details__left-panel .text-body-small',
                '.top-card-layout__first-subline'
            ]
            
            for selector in location_selectors:
                try:
                    loc_elem = await page.query_selector(selector)
                    if loc_elem:
                        loc_text = await loc_elem.inner_text()
                        if loc_text and ('•' in loc_text or ',' in loc_text):
                            enriched['location'] = loc_text.strip()
                            break
                except:
                    continue
        except Exception as e:
            pass
        
        return enriched
        
    except TimeoutError:
        print(f"  ⚠️ Timeout scraping: {profile_url}")
        return enriched
    except Error as e:
        if '429' in str(e) or 'rate limit' in str(e).lower():
            print(f"  ⚠️ Rate limited - will pause")
            raise  # Re-raise to trigger backoff
        print(f"  ⚠️ Error scraping {profile_url}: {str(e)[:50]}")
        return enriched
    except Exception as e:
        print(f"  ⚠️ Unexpected error: {str(e)[:50]}")
        return enriched


async def enrich_profiles(
    people: List[Dict],
    max_profiles: int = 50,
    delay_seconds: int = 10,
    headless: bool = True,
    batch_size: int = 100
) -> List[Dict]:
    """
    Enrich profiles by scraping public LinkedIn pages.
    Processes in batches and saves progress.
    
    Args:
        people: List of person dictionaries with profile_url
        max_profiles: Maximum number of profiles to scrape (total)
        delay_seconds: Delay between requests (default 10 seconds)
        headless: Run browser in headless mode
        batch_size: Size of each batch (default 100)
    
    Returns:
        List of enriched person dictionaries
    """
    print(f"🌐 Starting public profile scraping...")
    
    # Load existing enriched data
    enriched_cache = load_enriched_data()
    print(f"📦 Loaded {len(enriched_cache)} previously enriched profiles from cache")
    
    # Merge cached data into people list first
    people = merge_enriched_data(people, enriched_cache)
    
    # Filter people with valid profile URLs that haven't been enriched
    people_with_urls = [
        p for p in people 
        if p.get('profile_url') and 'linkedin.com/in/' in p.get('profile_url', '')
    ]
    
    # Filter out already enriched profiles
    people_to_enrich = [
        p for p in people_with_urls[:max_profiles]
        if p.get('profile_url') not in enriched_cache
    ]
    
    if not people_to_enrich:
        print(f"✅ All {max_profiles} profiles already enriched (using cache)")
        return people
    
    # Calculate batches
    batch_size = batch_size or 100
    total_batches = (len(people_to_enrich) + batch_size - 1) // batch_size
    
    print(f"   Total to enrich: {len(people_to_enrich)} profiles")
    print(f"   Batch size: {batch_size}")
    print(f"   Total batches: {total_batches}")
    print(f"   Delay between requests: {delay_seconds} seconds")
    print(f"   Estimated time: ~{len(people_to_enrich) * delay_seconds / 60:.1f} minutes\n")
    
    enriched_people = []
    failed_count = 0
    rate_limited = False
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=headless,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080}
        )
        
        page = await context.new_page()
        
        # Process in batches
        for batch_num in range(total_batches):
            batch_start = batch_num * batch_size
            batch_end = min(batch_start + batch_size, len(people_to_enrich))
            batch = people_to_enrich[batch_start:batch_end]
            
            print(f"\n📦 BATCH {batch_num + 1}/{total_batches} (profiles {batch_start+1} to {batch_end})")
            print("=" * 70)
            
            for i, person in enumerate(batch, 1):
                profile_url = person.get('profile_url', '')
                name = person.get('name', 'Unknown')
                
                print(f"[{i}/{len(batch)}] Scraping {name}...")
                
                try:
                    enriched_data = await scrape_public_profile(page, profile_url)
                    
                    # Merge enriched data
                    person_copy = dict(person)
                    person_copy['headline'] = enriched_data.get('headline', person.get('headline', ''))
                    person_copy['about'] = enriched_data.get('about', person.get('about', ''))
                    person_copy['education'] = enriched_data.get('education', person.get('education', ''))
                    person_copy['location'] = enriched_data.get('location', person.get('location', ''))
                    
                    if enriched_data.get('headline') or enriched_data.get('about'):
                        print(f"  ✅ Enriched: {enriched_data.get('headline', '')[:50]}...")
                    else:
                        print(f"  ⚠️ No public data found (profile may be private)")
                        failed_count += 1
                    
                    enriched_people.append(person_copy)
                    
                    # Save to cache
                    enriched_cache[profile_url] = {
                        'headline': person_copy.get('headline', ''),
                        'about': person_copy.get('about', ''),
                        'education': person_copy.get('education', ''),
                        'location': person_copy.get('location', '')
                    }
                    
                    # Rate limiting: wait between requests
                    if i < len(batch):
                        wait_time = delay_seconds + random.uniform(0, 3)
                        await page.wait_for_timeout(int(wait_time * 1000))
                
                except Error as e:
                    if '429' in str(e) or 'rate limit' in str(e).lower():
                        print(f"  ⚠️ Rate limited! Pausing for 60 seconds...")
                        await page.wait_for_timeout(60000)
                        rate_limited = True
                        i -= 1  # Retry this profile
                        continue
                    else:
                        print(f"  ❌ Failed: {str(e)[:50]}")
                        enriched_people.append(person)
                        failed_count += 1
                
                except Exception as e:
                    print(f"  ❌ Error: {str(e)[:50]}")
                    enriched_people.append(person)
                    failed_count += 1
            
            # Save progress after each batch
            save_enriched_data(enriched_cache)
            print(f"\n💾 Progress saved after batch {batch_num + 1}/{total_batches}")
            print(f"   Total enriched so far: {len(enriched_cache)} profiles")
        
        await browser.close()
    
    # Merge all enriched data back into full people list
    final_people = merge_enriched_data(people, enriched_cache)
    
    print(f"\n✅ Scraping complete!")
    print(f"   Newly enriched: {len(people_to_enrich) - failed_count} profiles")
    print(f"   Failed/Private: {failed_count} profiles")
    print(f"   Total in cache: {len(enriched_cache)} profiles")
    if rate_limited:
        print(f"   ⚠️ Encountered rate limiting (handled with backoff)")
    
    return final_people


if __name__ == "__main__":
    # Test with a sample profile
    test_people = [
        {
            'name': 'Test User',
            'profile_url': 'https://www.linkedin.com/in/test',
            'company': 'Test Company'
        }
    ]
    
    result = asyncio.run(enrich_profiles(test_people, max_profiles=1, delay_seconds=5))
    print(result)

