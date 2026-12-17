"""Notion API client for exporting LinkedIn connections."""
import os
from typing import Dict, Optional, List, Tuple
from notion_client import Client
from dotenv import load_dotenv

load_dotenv()


# Segment to Notion database ID mapping
SEGMENT_TO_DB_ID = {
    "ceo_founder": os.getenv("NOTION_DB_CEOS"),
    "pm_apm": os.getenv("NOTION_DB_PMS"),
    "university_recruiter": os.getenv("NOTION_DB_UNI_RECRUITERS"),
    "engineer": os.getenv("NOTION_DB_ENGINEERS"),
    "designer": os.getenv("NOTION_DB_DESIGNERS"),
    "columbia_alumni": os.getenv("NOTION_DB_COLUMBIA_ALUMNI"),
    "columbia_professor": os.getenv("NOTION_DB_COLUMBIA_PROFESSORS"),
    "columbia_mem_student": os.getenv("NOTION_DB_COLUMBIA_MEM"),
    "rv_connection": os.getenv("NOTION_DB_RV_CONNECTIONS"),
}

# Main network database
MAIN_NETWORK_DB_ID = os.getenv("NOTION_DB_MAIN_NETWORK")

# Outreach messages tracking database
OUTREACH_MESSAGES_DB_ID = os.getenv("NOTION_DB_OUTREACH_MESSAGES")

# Companies Overview database
COMPANIES_DB_ID = os.getenv("NOTION_DB_COMPANIES")

# Company segments will use a pattern like company:companyname
# For now, we'll skip company-specific databases unless needed


def get_notion_client() -> Optional[Client]:
    """Initialize and return Notion client."""
    api_key = os.getenv("NOTION_API_KEY")
    if not api_key:
        print("❌ NOTION_API_KEY not found in .env file")
        return None
    return Client(auth=api_key)


def create_page_in_db(client: Client, db_id: str, person: Dict) -> bool:
    """Create a page in a Notion database for a person."""
    try:
        from datetime import datetime
        
        # First, get the database schema to check which properties exist
        try:
            db = client.databases.retrieve(database_id=db_id)
            db_properties = db.get("properties", {})
        except Exception as e:
            print(f"⚠️ Could not retrieve database schema: {e}")
            return False
        
        # Map person fields to Notion properties (only if property exists)
        properties = {}
        
        # Name (required - title property)
        if "Name" in db_properties:
            properties["Name"] = {
                "title": [
                    {
                        "text": {
                            "content": person.get("name", "Unknown")
                        }
                    }
                ]
            }
        
        # Position
        if "Position" in db_properties:
            properties["Position"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": person.get("job_title", "")
                        }
                    }
                ]
            }
        
        # Company
        if "Company" in db_properties:
            properties["Company"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": person.get("company", "")
                        }
                    }
                ]
            }
        
        # LinkedIn URL
        if "LinkedIn URL" in db_properties:
            properties["LinkedIn URL"] = {
                "url": person.get("profile_url", "")
            }
        
        # Source
        if "Source" in db_properties:
            properties["Source"] = {
                "select": {
                    "name": person.get("source", "connection")
                }
            }
        
        # Segments (only if property exists)
        if "Segments" in db_properties:
            segments = person.get("segments", [])
            if segments:
                properties["Segments"] = {
                    "multi_select": [
                        {"name": segment} for segment in segments
                    ]
                }
        
        # Last Updated
        if "Last Updated" in db_properties:
            properties["Last Updated"] = {
                "date": {
                    "start": datetime.now().isoformat()
                }
            }
        
        # Connected On (only if property exists)
        if "Connected On" in db_properties:
            connected_on = person.get("connected_on")
            if connected_on:
                properties["Connected On"] = {
                    "date": {
                        "start": connected_on
                    }
                }
        
        # Email (only if property exists and email is available)
        email = person.get("email", "").strip()
        if email and "Email" in db_properties:
            properties["Email"] = {
                "email": email
            }
        
        # Profile Data (only if property exists)
        if "Profile Data" in db_properties:
            profile_data_parts = []
            headline = person.get("headline", "").strip()
            about = person.get("about", "").strip()
            education = person.get("education", "")
            if isinstance(education, list):
                education = ", ".join(education) if education else ""
            education = str(education).strip() if education else ""
            location = person.get("location", "").strip()
            
            if headline:
                profile_data_parts.append(f"Headline: {headline}")
            if about:
                profile_data_parts.append(f"About: {about[:500]}")  # Limit length
            if education:
                profile_data_parts.append(f"Education: {education}")
            if location:
                # Clean location (remove extra info)
                loc_clean = location.split("  Contact Info")[0] if "Contact Info" in location else location
                profile_data_parts.append(f"Location: {loc_clean}")
            
            if profile_data_parts:
                properties["Profile Data"] = {
                    "rich_text": [
                        {
                            "text": {
                                "content": "\n".join(profile_data_parts)
                            }
                        }
                    ]
                }
        
        # Potential Opportunity (only if property exists)
        if "Potential Opportunity" in db_properties:
            opportunity = person.get("potential_opportunity", "").strip()
            if opportunity:
                properties["Potential Opportunity"] = {
                    "rich_text": [
                        {
                            "text": {
                                "content": opportunity
                            }
                        }
                    ]
                }
        
        # Create the page
        response = client.pages.create(
            parent={"database_id": db_id},
            properties=properties
        )
        return response.get("id")
        
    except Exception as e:
        print(f"⚠️ Error creating Notion page for {person.get('name', 'Unknown')}: {e}")
        return None


def notion_page_url(page_id: str) -> str:
    """Build a browser URL for a standalone Notion page from its API id."""
    if not page_id:
        return ""
    slug = page_id.replace("-", "")
    return f"https://www.notion.so/{slug}"


def notion_database_row_url(
    page_id: str,
    database_id: Optional[str] = None,
    database_view_url: Optional[str] = None,
) -> str:
    """
    Open a database row in table context (?p= row peek), not as an orphan page.
    Set NOTION_OUTREACH_MESSAGES_VIEW_URL in .env to your Outreach Messages table URL.
    """
    if not page_id:
        return ""
    page_slug = page_id.replace("-", "")
    view_url = database_view_url or os.getenv("NOTION_OUTREACH_MESSAGES_VIEW_URL", "").strip()
    if view_url:
        base = view_url.split("?")[0].rstrip("/")
        return f"{base}?p={page_slug}"
    db_id = database_id or OUTREACH_MESSAGES_DB_ID
    if db_id:
        db_slug = db_id.replace("-", "")
        return f"https://www.notion.so/{db_slug}?p={page_slug}"
    return notion_page_url(page_id)


def notion_outreach_message_url(page_id: str) -> str:
    """URL to view an outreach draft row inside the Outreach Messages table."""
    return notion_database_row_url(page_id, OUTREACH_MESSAGES_DB_ID)


_outreach_database_url_cache: Optional[str] = None


def get_outreach_messages_database_url(client: Optional[Client] = None) -> str:
    """Browser URL for the Outreach Messages table (from API or .env)."""
    global _outreach_database_url_cache
    if _outreach_database_url_cache:
        return _outreach_database_url_cache

    view_url = os.getenv("NOTION_OUTREACH_MESSAGES_VIEW_URL", "").strip()
    if view_url:
        _outreach_database_url_cache = view_url.split("?")[0].rstrip("/")
        return _outreach_database_url_cache

    if not OUTREACH_MESSAGES_DB_ID:
        return ""

    client = client or get_notion_client()
    if not client:
        return ""

    try:
        db = client.databases.retrieve(database_id=OUTREACH_MESSAGES_DB_ID)
        _outreach_database_url_cache = (db.get("url") or "").rstrip("/")
        if _outreach_database_url_cache:
            return _outreach_database_url_cache
    except Exception as e:
        print(f"⚠️ Could not load Outreach Messages database URL: {e}")

    _outreach_database_url_cache = (
        f"https://www.notion.so/{OUTREACH_MESSAGES_DB_ID.replace('-', '')}"
    )
    return _outreach_database_url_cache


def _page_is_in_outreach_database(client: Client, page_id: str) -> bool:
    try:
        page = client.pages.retrieve(page_id=page_id)
        parent = page.get("parent", {})
        return parent.get("database_id") == OUTREACH_MESSAGES_DB_ID
    except Exception:
        return False


def resolve_outreach_message_for_contact(
    contact: Dict,
    stored_page_id: Optional[str] = None,
) -> Tuple[Optional[str], Optional[str]]:
    """
    Resolve view URL and canonical Outreach Messages row id.

    Always prefers a row in the Outreach Messages database (by LinkedIn URL).
    Ignores stale ids that point at LinkedIn Network or other tables.

    Returns (table_row_view_url, outreach_row_page_id).
    """
    client = get_notion_client()
    if not client or not OUTREACH_MESSAGES_DB_ID:
        return None, None

    profile_url = contact.get("profile_url", "")
    page_id = find_outreach_message_by_linkedin_url(client, profile_url)

    if not page_id and stored_page_id and _page_is_in_outreach_database(client, stored_page_id):
        page_id = stored_page_id

    db_url = get_outreach_messages_database_url(client)
    if not page_id:
        return db_url or None, None

    view_url = notion_database_row_url(
        page_id,
        OUTREACH_MESSAGES_DB_ID,
        database_view_url=db_url,
    )
    return view_url, page_id


def _normalize_linkedin_url(url: str) -> str:
    return (url or "").strip().rstrip("/")


def _linkedin_url_from_page(page: Dict) -> str:
    props = page.get("properties", {})
    linkedin_prop = props.get("LinkedIn URL", {})
    if linkedin_prop.get("type") == "url":
        return _normalize_linkedin_url(linkedin_prop.get("url", ""))
    return ""


def find_main_network_page_by_linkedin_url(
    client: Client,
    profile_url: str,
    db_id: Optional[str] = None,
) -> Optional[str]:
    """Return Notion page id for a contact in the main network DB, if found."""
    database_id = db_id or MAIN_NETWORK_DB_ID
    if not database_id:
        return None

    target = _normalize_linkedin_url(profile_url)
    if not target:
        return None

    try:
        results = client.databases.query(database_id=database_id, page_size=100)
        while True:
            for page in results.get("results", []):
                if _linkedin_url_from_page(page) == target:
                    return page.get("id")
            if not results.get("has_more"):
                break
            results = client.databases.query(
                database_id=database_id,
                page_size=100,
                start_cursor=results.get("next_cursor"),
            )
    except Exception as e:
        print(f"⚠️ Error finding Notion page for {profile_url}: {e}")
    return None


def ensure_outreach_draft_property(
    client: Client,
    db_id: Optional[str] = None,
    property_name: str = "Outreach Draft",
) -> bool:
    """Add Outreach Draft rich_text column to main network DB if missing."""
    database_id = db_id or MAIN_NETWORK_DB_ID
    if not database_id:
        return False
    try:
        db = client.databases.retrieve(database_id=database_id)
        if property_name in db.get("properties", {}):
            return True
        client.databases.update(
            database_id=database_id,
            properties={property_name: {"rich_text": {}}},
        )
        print(f"✅ Added '{property_name}' to main network database")
        return True
    except Exception as e:
        print(f"⚠️ Could not add '{property_name}' to database: {e}")
        return False


def write_outreach_draft_as_blocks(
    client: Client,
    page_id: str,
    message: str,
) -> bool:
    """Append outreach draft to the page body (no DB schema required)."""
    if not page_id or not message:
        return False
    try:
        from datetime import datetime

        date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        # Replace prior draft section: delete children then append (simple append for v1)
        chunks = [message[i : i + 1900] for i in range(0, len(message), 1900)]
        children = [
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [
                        {"type": "text", "text": {"content": f"ReachWise outreach draft ({date_str})"}}
                    ]
                },
            },
        ]
        for chunk in chunks:
            children.append(
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": chunk}}]
                    },
                }
            )
        client.blocks.children.append(block_id=page_id, children=children)
        return True
    except Exception as e:
        print(f"⚠️ Error writing outreach draft blocks to Notion: {e}")
        return False


def write_outreach_draft_to_page(
    client: Client,
    page_id: str,
    message: str,
    property_name: str = "Outreach Draft",
) -> bool:
    """Write outreach draft text to a contact's Notion page property."""
    if not page_id or not message:
        return False

    try:
        page = client.pages.retrieve(page_id=page_id)
        props = page.get("properties", {})
        draft_prop = property_name if property_name in props else None
        if not draft_prop and "Potential Opportunity" in props:
            draft_prop = "Potential Opportunity"
        if not draft_prop:
            return write_outreach_draft_as_blocks(client, page_id, message)

        content = message[:2000]
        client.pages.update(
            page_id=page_id,
            properties={
                draft_prop: {
                    "rich_text": [{"text": {"content": content}}]
                }
            },
        )
        return True
    except Exception as e:
        print(f"⚠️ Error writing outreach draft to Notion: {e}")
        return False


OUTREACH_SEGMENT_OPTIONS = {
    "pm_apm",
    "university_recruiter",
    "columbia_alumni",
    "rv_connection",
    "ceo_founder",
    "engineer",
    "designer",
    "columbia_professor",
    "columbia_mem_student",
    "general",
}


def _rich_text_property(text: str) -> Dict:
    """Build Notion rich_text property (chunks of 2000 chars)."""
    chunks = []
    for i in range(0, len(text or ""), 2000):
        chunks.append({"text": {"content": text[i : i + 2000]}})
    if not chunks:
        chunks.append({"text": {"content": ""}})
    return {"rich_text": chunks}


def _primary_segment_for_contact(contact: Dict) -> str:
    for seg in contact.get("segments", []):
        if seg in OUTREACH_SEGMENT_OPTIONS:
            return seg
    return "general"


def find_outreach_message_by_linkedin_url(
    client: Client,
    profile_url: str,
    db_id: Optional[str] = None,
) -> Optional[str]:
    """
    Return one Outreach Messages row id for this LinkedIn URL (reuses existing row).
    If duplicates exist, returns the most recently edited row.
    """
    matches = _find_all_outreach_messages_by_linkedin_url(client, profile_url, db_id)
    if not matches:
        return None
    if len(matches) == 1:
        return matches[0]["id"]
    matches.sort(key=lambda p: p.get("last_edited_time", ""), reverse=True)
    print(
        f"⚠️ Found {len(matches)} Outreach Messages rows for same contact; "
        "reusing the latest. Delete extras in Notion if needed."
    )
    return matches[0]["id"]


def _find_all_outreach_messages_by_linkedin_url(
    client: Client,
    profile_url: str,
    db_id: Optional[str] = None,
) -> List[Dict]:
    database_id = db_id or OUTREACH_MESSAGES_DB_ID
    if not database_id:
        return []

    target = _normalize_linkedin_url(profile_url)
    if not target:
        return []

    found: List[Dict] = []
    try:
        results = client.databases.query(database_id=database_id, page_size=100)
        while True:
            for page in results.get("results", []):
                props = page.get("properties", {})
                url_prop = props.get("LinkedIn URL", {})
                if url_prop.get("type") == "url":
                    if _normalize_linkedin_url(url_prop.get("url", "")) == target:
                        found.append(page)
            if not results.get("has_more"):
                break
            results = client.databases.query(
                database_id=database_id,
                page_size=100,
                start_cursor=results.get("next_cursor"),
            )
    except Exception as e:
        print(f"⚠️ Error finding outreach message for {profile_url}: {e}")
    return found


def _outreach_message_properties(contact: Dict, message: str, segment: str) -> Dict:
    from datetime import datetime

    properties = {
        "Contact Name": {
            "title": [{"text": {"content": contact.get("name", "Unknown")}}]
        },
        "Segment": {"select": {"name": segment}},
        "Outreach Message": _rich_text_property(message),
        "Generated Date": {"date": {"start": datetime.now().isoformat()}},
        "Message Status": {"select": {"name": "Draft"}},
        "Follow-up Count": {"number": 0},
    }
    if contact.get("profile_url"):
        properties["LinkedIn URL"] = {"url": contact.get("profile_url", "")}
    return properties


def upsert_outreach_message_entry(
    client: Client,
    contact: Dict,
    message: str,
    segment: Optional[str] = None,
) -> Optional[str]:
    """Create or update a row in the Outreach Messages Notion database."""
    if not OUTREACH_MESSAGES_DB_ID:
        return None

    segment = segment or _primary_segment_for_contact(contact)
    if segment not in OUTREACH_SEGMENT_OPTIONS:
        segment = "general"

    profile_url = contact.get("profile_url", "")
    existing_id = find_outreach_message_by_linkedin_url(client, profile_url)

    try:
        properties = _outreach_message_properties(contact, message, segment)
        if existing_id:
            client.pages.update(page_id=existing_id, properties=properties)
            return existing_id
        response = client.pages.create(
            parent={"database_id": OUTREACH_MESSAGES_DB_ID},
            properties=properties,
        )
        return response.get("id")
    except Exception as e:
        print(f"⚠️ Error upserting outreach message entry: {e}")
        return None


def save_outreach_draft_for_contact(
    contact: Dict,
    message: str,
) -> Tuple[Optional[str], Optional[str]]:
    """
    Save draft to the Outreach Messages Notion table. Return (page_id, error_message).
    Draft text is not stored locally.
    """
    client = get_notion_client()
    if not client:
        return None, "NOTION_API_KEY is missing or invalid."
    if not OUTREACH_MESSAGES_DB_ID:
        return None, "NOTION_DB_OUTREACH_MESSAGES is not set in .env."

    page_id = upsert_outreach_message_entry(client, contact, message)
    if not page_id:
        return None, (
            "Could not save to the Outreach Messages table. "
            "Share that database with your Notion integration (Can edit)."
        )
    if not _page_is_in_outreach_database(client, page_id):
        return None, "Draft was not created in the Outreach Messages table."
    return page_id, None


def export_to_notion(people: list[Dict], target_segment: Optional[str] = None, dry_run: bool = False) -> Dict[str, int]:
    """Export people to Notion databases based on their segments."""
    client = get_notion_client()
    if not client:
        return {}
    
    if dry_run:
        print("🔍 DRY RUN MODE - No data will be exported to Notion")
    
    # Track exports per segment
    export_counts = {}
    exported_profiles = set()  # Track profile URLs to avoid duplicates within batch
    
    # Pre-fetch existing entries from all segment databases to avoid duplicates
    existing_entries = {}  # Key: (db_id, profile_url), Value: True
    print("🔍 Checking for existing entries in segment databases...")
    
    for segment, db_id in SEGMENT_TO_DB_ID.items():
        if not db_id:
            continue
        
        try:
            results = client.databases.query(
                database_id=db_id,
                page_size=100
            )
            
            # Extract existing URLs
            segment_count = 0
            for page in results.get("results", []):
                props = page.get("properties", {})
                linkedin_url_prop = props.get("LinkedIn URL", {})
                if linkedin_url_prop.get("type") == "url":
                    url = linkedin_url_prop.get("url", "")
                    if url:
                        existing_entries[(db_id, url)] = True
                        segment_count += 1
            
            # Handle pagination
            while results.get("has_more"):
                results = client.databases.query(
                    database_id=db_id,
                    page_size=100,
                    start_cursor=results.get("next_cursor")
                )
                for page in results.get("results", []):
                    props = page.get("properties", {})
                    linkedin_url_prop = props.get("LinkedIn URL", {})
                    if linkedin_url_prop.get("type") == "url":
                        url = linkedin_url_prop.get("url", "")
                        if url:
                            existing_entries[(db_id, url)] = True
                            segment_count += 1
            
            if segment_count > 0:
                print(f"   Found {segment_count} existing entries in {segment} database")
        except Exception as e:
            print(f"⚠️  Could not check existing entries in {segment} database: {e}")
    
    # Export to segment databases
    skipped_count = 0
    for person in people:
        segments = person.get("segments", [])
        profile_url = person.get("profile_url", "").strip()
        
        # Filter by target segment if specified
        if target_segment:
            if target_segment not in segments:
                continue
        
        # Export to each segment database
        for segment in segments:
            # Skip company segments for now (can be added later)
            if segment.startswith("company:"):
                continue
            
            db_id = SEGMENT_TO_DB_ID.get(segment)
            if not db_id:
                print(f"⚠️ No Notion database ID configured for segment: {segment}")
                continue
            
            # Check if this entry already exists in the database
            if profile_url and (db_id, profile_url) in existing_entries:
                skipped_count += 1
                continue
            
            # Create unique key for deduplication within batch (segment + profile URL)
            dedup_key = f"{segment}:{profile_url}"
            if dedup_key in exported_profiles:
                continue
            
            if not dry_run:
                page_id = create_page_in_db(client, db_id, person)
                if page_id:
                    exported_profiles.add(dedup_key)
                    # Mark as existing to avoid duplicates in same batch
                    if profile_url:
                        existing_entries[(db_id, profile_url)] = True
                    export_counts[segment] = export_counts.get(segment, 0) + 1
            else:
                # In dry run, just count what would be exported
                exported_profiles.add(dedup_key)
                export_counts[segment] = export_counts.get(segment, 0) + 1
                print(f"  Would export {person.get('name')} to {segment} database")
    
    if skipped_count > 0:
        print(f"   Skipped {skipped_count} existing entries in segment databases (duplicates)")
    
    return export_counts


def export_to_main_network_db(people: list[Dict], dry_run: bool = False) -> int:
    """Export all contacts to main network database."""
    client = get_notion_client()
    if not client:
        return 0
    
    if not MAIN_NETWORK_DB_ID:
        print("⚠️ NOTION_DB_MAIN_NETWORK not configured")
        return 0
    
    if dry_run:
        print(f"🔍 DRY RUN: Would export {len(people)} contacts to main network database")
        return len(people)
    
    # Get existing profile URLs to avoid duplicates
    print("🔍 Checking for existing entries to avoid duplicates...")
    existing_urls = set()
    try:
        # Query database for existing LinkedIn URLs
        results = client.databases.query(
            database_id=MAIN_NETWORK_DB_ID,
            page_size=100
        )
        
        # Extract existing URLs
        for page in results.get("results", []):
            props = page.get("properties", {})
            linkedin_url_prop = props.get("LinkedIn URL", {})
            if linkedin_url_prop.get("type") == "url":
                url = linkedin_url_prop.get("url", "")
                if url:
                    existing_urls.add(url)
        
        # Handle pagination if there are more than 100 results
        while results.get("has_more"):
            results = client.databases.query(
                database_id=MAIN_NETWORK_DB_ID,
                page_size=100,
                start_cursor=results.get("next_cursor")
            )
            for page in results.get("results", []):
                props = page.get("properties", {})
                linkedin_url_prop = props.get("LinkedIn URL", {})
                if linkedin_url_prop.get("type") == "url":
                    url = linkedin_url_prop.get("url", "")
                    if url:
                        existing_urls.add(url)
        
        print(f"   Found {len(existing_urls)} existing entries in database")
    except Exception as e:
        print(f"⚠️  Could not check existing entries: {e}")
        print("   Proceeding without deduplication check...")
    
    # Export only new contacts
    count = 0
    skipped = 0
    for person in people:
        profile_url = person.get("profile_url", "").strip()
        if profile_url and profile_url in existing_urls:
            skipped += 1
            continue
        
        if create_page_in_db(client, MAIN_NETWORK_DB_ID, person):
            count += 1  # noqa: page id unused here
            # Add to existing set to avoid duplicates in same batch
            if profile_url:
                existing_urls.add(profile_url)
    
    print(f"✅ Exported {count} new contacts to main network database")
    if skipped > 0:
        print(f"   Skipped {skipped} existing contacts (duplicates)")
    return count


def create_outreach_message_entry(
    client: Client,
    contact: Dict,
    message: str,
    segment: str
) -> Optional[str]:
    """Create or update an entry in the Outreach Messages database."""
    return upsert_outreach_message_entry(client, contact, message, segment)


def create_outreach_page(
    contacts: list[Dict],
    messages: list[str],
    segment: str,
    dry_run: bool = False
) -> Optional[str]:
    """Create a dated Notion page with outreach messages."""
    client = get_notion_client()
    if not client:
        return None
    
    from datetime import datetime
    
    # Create page title
    date_str = datetime.now().strftime("%Y-%m-%d")
    page_title = f"{segment.replace('_', ' ').title()} Outreach - {date_str}"
    
    if dry_run:
        print(f"🔍 DRY RUN: Would create page '{page_title}' with {len(contacts)} messages")
        return None
    
    try:
        # Build page content
        content_blocks = []
        
        # Add header
        content_blocks.append({
            "object": "block",
            "type": "heading_1",
            "heading_1": {
                "rich_text": [{"type": "text", "text": {"content": page_title}}]
            }
        })
        
        # Add each contact and message
        for i, (contact, message) in enumerate(zip(contacts, messages)):
            # Contact name as heading
            content_blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"type": "text", "text": {"content": f"{i+1}. {contact.get('name', 'Unknown')}"}}]
                }
            })
            
            # Company and role
            company_role = f"{contact.get('company', '')} - {contact.get('job_title', '')}"
            if company_role.strip() != '-':
                content_blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": company_role}}]
                    }
                })
            
            # Message
            content_blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": message}}]
                }
            })
            
            # Divider
            if i < len(contacts) - 1:
                content_blocks.append({
                    "object": "block",
                    "type": "divider",
                    "divider": {}
                })
        
        # Create the page (you'll need a parent page ID for this)
        # For now, we'll just create it in the outreach messages database as a page
        parent_page_id = os.getenv("NOTION_OUTREACH_PAGES_PARENT")
        if not parent_page_id:
            print("⚠️ NOTION_OUTREACH_PAGES_PARENT not configured - skipping page creation")
            return None
        
        response = client.pages.create(
            parent={"page_id": parent_page_id},
            properties={
                "title": {
                    "title": [
                        {"text": {"content": page_title}}
                    ]
                }
            },
            children=content_blocks
        )
        
        print(f"✅ Created outreach page: {page_title}")
        return response.get("id")
        
    except Exception as e:
        print(f"⚠️ Error creating outreach page: {e}")
        return None


def normalize_company_name(company: str) -> str:
    """Normalize company name for consistent grouping."""
    if not company:
        return ""
    
    # Remove common suffixes/prefixes
    normalized = company.strip()
    
    # Handle common variations
    variations = {
        "inc.": "Inc",
        "inc": "Inc",
        "llc.": "LLC",
        "llc": "LLC",
        "ltd.": "Ltd",
        "ltd": "Ltd",
        "corp.": "Corp",
        "corp": "Corp",
    }
    
    for old, new in variations.items():
        if normalized.lower().endswith(old):
            normalized = normalized[:-len(old)].strip() + " " + new
    
    return normalized.strip()


def populate_companies_database(people: list[Dict], dry_run: bool = False) -> int:
    """Populate Companies Overview database from contacts."""
    client = get_notion_client()
    if not client:
        return 0
    
    if not COMPANIES_DB_ID:
        print("⚠️ NOTION_DB_COMPANIES not configured - skipping companies database")
        return 0
    
    if dry_run:
        # Count unique companies
        companies = {}
        for person in people:
            company = person.get("company", "").strip()
            if company:
                normalized = normalize_company_name(company)
                companies[normalized] = companies.get(normalized, 0) + 1
        print(f"🔍 DRY RUN: Would create/update {len(companies)} companies")
        return len(companies)
    
    # Group contacts by company
    companies_data = {}
    for person in people:
        company = person.get("company", "").strip()
        if not company:
            continue
        
        normalized = normalize_company_name(company)
        if normalized not in companies_data:
            companies_data[normalized] = {
                "name": normalized,
                "count": 0,
                "roles": set(),
                "contacts": []
            }
        
        companies_data[normalized]["count"] += 1
        companies_data[normalized]["contacts"].append(person)
        
        # Collect roles
        job_title = person.get("job_title", "").strip()
        if job_title:
            companies_data[normalized]["roles"].add(job_title)
    
    print(f"📊 Found {len(companies_data)} unique companies")
    
    # Get existing companies from database
    existing_companies = {}
    try:
        results = client.databases.query(
            database_id=COMPANIES_DB_ID,
            page_size=100
        )
        
        for page in results.get("results", []):
            props = page.get("properties", {})
            name_prop = props.get("Company Name", {})
            if name_prop.get("type") == "title":
                title_array = name_prop.get("title", [])
                if title_array:
                    company_name = title_array[0].get("plain_text", "")
                    existing_companies[company_name] = page.get("id")
        
        # Handle pagination
        while results.get("has_more"):
            results = client.databases.query(
                database_id=COMPANIES_DB_ID,
                page_size=100,
                start_cursor=results.get("next_cursor")
            )
            for page in results.get("results", []):
                props = page.get("properties", {})
                name_prop = props.get("Company Name", {})
                if name_prop.get("type") == "title":
                    title_array = name_prop.get("title", [])
                    if title_array:
                        company_name = title_array[0].get("plain_text", "")
                        existing_companies[company_name] = page.get("id")
    except Exception as e:
        print(f"⚠️ Could not fetch existing companies: {e}")
    
    # Get database schema to check which properties exist
    try:
        db = client.databases.retrieve(database_id=COMPANIES_DB_ID)
        db_properties = db.get("properties", {})
    except Exception as e:
        print(f"⚠️ Could not retrieve Companies database schema: {e}")
        db_properties = {}
    
    # Create or update companies
    from datetime import datetime
    created = 0
    updated = 0
    
    for company_name, data in companies_data.items():
        # Get top 5 most common roles
        role_counts = {}
        for contact in data["contacts"]:
            role = contact.get("job_title", "").strip()
            if role:
                role_counts[role] = role_counts.get(role, 0) + 1
        
        top_roles = sorted(role_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        # Clean role names - remove commas and limit length for Notion multi-select
        top_roles_list = []
        for role, _ in top_roles:
            # Remove commas and clean up
            cleaned_role = role.replace(",", " |").strip()
            # Limit length (Notion has limits)
            if len(cleaned_role) > 100:
                cleaned_role = cleaned_role[:97] + "..."
            if cleaned_role:
                top_roles_list.append(cleaned_role)
        
        # Build People field: Name - Role format
        people_list = []
        for contact in data["contacts"]:
            name = contact.get("name", "").strip()
            role = contact.get("job_title", "").strip()
            if name:
                if role:
                    people_list.append(f"{name} - {role}")
                else:
                    people_list.append(name)
        
        # Limit to reasonable length (Notion rich_text has limits)
        people_text = ", ".join(people_list)
        if len(people_text) > 2000:  # Notion limit is around 2000 chars
            people_text = people_text[:1997] + "..."
        
        properties = {
            "Company Name": {
                "title": [
                    {
                        "text": {
                            "content": company_name
                        }
                    }
                ]
            },
            "Connection Count": {
                "number": data["count"]
            },
            "Top Roles": {
                "multi_select": [
                    {"name": role} for role in top_roles_list[:5]
                ]
            },
            "Last Updated": {
                "date": {
                    "start": datetime.now().isoformat()
                }
            }
        }
        
        # Only add People property if it exists in the database and is the correct type
        if "People" in db_properties and people_text:
            people_prop = db_properties.get("People", {})
            prop_type = people_prop.get("type", "")
            
            if prop_type == "rich_text":
                properties["People"] = {
                    "rich_text": [
                        {
                            "text": {
                                "content": people_text
                            }
                        }
                    ]
                }
            elif prop_type == "select":
                # If it's a select field, we can't populate multiple people
                # Skip it and warn the user
                print(f"⚠️ Skipping 'People' for {company_name}: Property is 'select' type, but needs to be 'rich_text' for multiple people")
            else:
                print(f"⚠️ Skipping 'People' for {company_name}: Property type '{prop_type}' not supported (needs 'rich_text')")
        
        if company_name in existing_companies:
            # Update existing
            try:
                client.pages.update(
                    page_id=existing_companies[company_name],
                    properties=properties
                )
                updated += 1
            except Exception as e:
                print(f"⚠️ Error updating company {company_name}: {e}")
        else:
            # Create new
            try:
                client.pages.create(
                    parent={"database_id": COMPANIES_DB_ID},
                    properties=properties
                )
                created += 1
            except Exception as e:
                print(f"⚠️ Error creating company {company_name}: {e}")
    
    print(f"✅ Companies Overview: {created} created, {updated} updated")
    return created + updated


def _extract_rich_text(prop: Dict) -> str:
    """Extract text from rich_text property."""
    if prop.get("type") == "rich_text":
        rich_text_array = prop.get("rich_text", [])
        if rich_text_array:
            return rich_text_array[0].get("plain_text", "")
    return ""


def _extract_email(prop: Dict) -> str:
    """Extract email from email property."""
    if prop.get("type") == "email":
        return prop.get("email", "")
    return ""


def _extract_url(prop: Dict) -> str:
    """Extract URL from url property."""
    if prop.get("type") == "url":
        return prop.get("url", "")
    return ""


def _parse_profile_data(profile_data: str) -> tuple:
    """Parse Profile Data field to extract headline, about, education, location."""
    headline = ""
    about = ""
    education = []
    location = ""
    
    if not profile_data:
        return headline, about, education, location
    
    # Profile data format: "Headline: ...\nAbout: ...\nEducation: ...\nLocation: ..."
    lines = profile_data.split("\n")
    
    for line in lines:
        line = line.strip()
        if line.startswith("Headline:"):
            headline = line.replace("Headline:", "").strip()
        elif line.startswith("About:"):
            about = line.replace("About:", "").strip()
        elif line.startswith("Education:"):
            edu_text = line.replace("Education:", "").strip()
            if edu_text:
                # Education might be comma-separated or a single string
                if "," in edu_text:
                    education = [e.strip() for e in edu_text.split(",")]
                else:
                    education = [edu_text]
        elif line.startswith("Location:"):
            location = line.replace("Location:", "").strip()
    
    return headline, about, education, location


def _notion_page_to_contact(page: Dict) -> Optional[Dict]:
    """Convert a Notion page to a contact dictionary."""
    try:
        props = page.get("properties", {})
        
        # Extract name
        name_prop = props.get("Name", {})
        name = ""
        if name_prop.get("type") == "title":
            title_array = name_prop.get("title", [])
            if title_array:
                name = title_array[0].get("plain_text", "")
        
        if not name:
            return None  # Skip entries without names
        
        # Extract other fields
        position = _extract_rich_text(props.get("Position", {}))
        company = _extract_rich_text(props.get("Company", {}))
        email = _extract_email(props.get("Email", {}))
        linkedin_url = _extract_url(props.get("LinkedIn URL", {}))
        profile_data = _extract_rich_text(props.get("Profile Data", {}))
        
        # Parse profile data to extract headline, about, education, location
        headline, about, education, location = _parse_profile_data(profile_data)
        
        # Extract segments
        segments = []
        segments_prop = props.get("Segments", {})
        if segments_prop.get("type") == "multi_select":
            segments = [opt.get("name") for opt in segments_prop.get("multi_select", [])]
        
        # Extract connected on date
        connected_on = None
        connected_prop = props.get("Connected On", {})
        if connected_prop.get("type") == "date":
            date_obj = connected_prop.get("date")
            if date_obj:
                connected_on = date_obj.get("start")
        
        # Extract source
        source = "connection"
        source_prop = props.get("Source", {})
        if source_prop.get("type") == "select":
            source_select = source_prop.get("select")
            if source_select:
                source = source_select.get("name", "connection")
        
        # Split name into first/last
        name_parts = name.split(" ", 1)
        first_name = name_parts[0] if name_parts else ""
        last_name = name_parts[1] if len(name_parts) > 1 else ""
        
        return {
            "name": name,
            "first_name": first_name,
            "last_name": last_name,
            "job_title": position,
            "company": company,
            "email": email,
            "profile_url": linkedin_url,
            "headline": headline,
            "about": about,
            "education": education,
            "location": location,
            "segments": segments,
            "connected_on": connected_on,
            "source": source,
            "potential_opportunity": _extract_rich_text(props.get("Potential Opportunity", {}))
        }
    except Exception as e:
        print(f"⚠️ Error converting Notion page: {e}")
        return None


def query_contacts_from_notion(
    segment: Optional[str] = None,
    limit: Optional[int] = None
) -> List[Dict]:
    """
    Query contacts from Notion databases instead of CSV files.
    
    Args:
        segment: If provided, query from specific segment database (e.g., 'pm_apm', 'columbia_alumni')
        limit: Maximum number of contacts to return
    
    Returns:
        List of contact dictionaries with all Notion data
    """
    client = get_notion_client()
    if not client:
        return []
    
    contacts = []
    
    if segment:
        # Query from specific segment database
        db_id = SEGMENT_TO_DB_ID.get(segment)
        if not db_id:
            print(f"⚠️ No database found for segment: {segment}")
            return []
        
        print(f"📊 Querying {segment} database...")
        results = client.databases.query(
            database_id=db_id,
            page_size=min(limit or 100, 100)  # Notion max is 100 per page
        )
        
        # Convert Notion pages to contact dicts
        for page in results.get("results", []):
            contact = _notion_page_to_contact(page)
            if contact:
                contacts.append(contact)
        
        # Handle pagination if needed
        while results.get("has_more") and (not limit or len(contacts) < limit):
            results = client.databases.query(
                database_id=db_id,
                page_size=100,
                start_cursor=results.get("next_cursor")
            )
            for page in results.get("results", []):
                if limit and len(contacts) >= limit:
                    break
                contact = _notion_page_to_contact(page)
                if contact:
                    contacts.append(contact)
    else:
        # Query from main network database
        if not MAIN_NETWORK_DB_ID:
            print("⚠️ Main network database not configured")
            return []
        
        print(f"📊 Querying main network database...")
        results = client.databases.query(
            database_id=MAIN_NETWORK_DB_ID,
            page_size=min(limit or 100, 100)
        )
        
        for page in results.get("results", []):
            contact = _notion_page_to_contact(page)
            if contact:
                contacts.append(contact)
        
        # Handle pagination
        while results.get("has_more") and (not limit or len(contacts) < limit):
            results = client.databases.query(
                database_id=MAIN_NETWORK_DB_ID,
                page_size=100,
                start_cursor=results.get("next_cursor")
            )
            for page in results.get("results", []):
                if limit and len(contacts) >= limit:
                    break
                contact = _notion_page_to_contact(page)
                if contact:
                    contacts.append(contact)
    
    return contacts[:limit] if limit else contacts


__all__ = [
    "get_notion_client",
    "create_page_in_db",
    "export_to_notion",
    "export_to_main_network_db",
    "create_outreach_message_entry",
    "create_outreach_page",
    "populate_companies_database",
    "normalize_company_name",
    "query_contacts_from_notion",
    "notion_page_url",
    "notion_database_row_url",
    "notion_outreach_message_url",
    "get_outreach_messages_database_url",
    "resolve_outreach_message_for_contact",
    "find_main_network_page_by_linkedin_url",
    "write_outreach_draft_to_page",
    "ensure_outreach_draft_property",
    "write_outreach_draft_as_blocks",
    "find_outreach_message_by_linkedin_url",
    "upsert_outreach_message_entry",
    "save_outreach_draft_for_contact",
    "SEGMENT_TO_DB_ID",
    "MAIN_NETWORK_DB_ID",
    "OUTREACH_MESSAGES_DB_ID",
    "COMPANIES_DB_ID"
]

