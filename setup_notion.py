"""
Notion Database Setup Script
Creates all required databases and pages for the LinkedIn lead generation system.
"""
import os
from notion_client import Client
from typing import Dict, Optional
from dotenv import load_dotenv

load_dotenv()


def create_parent_page(client: Client, title: str = "LinkedIn Network") -> Optional[str]:
    """Create a parent page for all databases."""
    try:
        # Get workspace (first workspace)
        response = client.search(filter={"property": "object", "value": "page"})
        
        # Create page in workspace root
        # Note: We need a parent page ID. If user provides one, use it.
        # Otherwise, we'll create it at workspace root (requires integration access)
        
        # For now, we'll create it as a database page that can contain other databases
        # Actually, let's create a simple page first
        parent_id = os.getenv("NOTION_WORKSPACE_PARENT")
        
        if not parent_id:
            print("⚠️ NOTION_WORKSPACE_PARENT not set. Creating standalone databases.")
            return None
        
        page = client.pages.create(
            parent={"page_id": parent_id},
            properties={
                "title": {
                    "title": [
                        {"text": {"content": title}}
                    ]
                }
            }
        )
        
        page_id = page.get("id")
        print(f"✅ Created parent page: {title} (ID: {page_id})")
        return page_id
        
    except Exception as e:
        print(f"⚠️ Could not create parent page: {e}")
        print("   Databases will be created standalone")
        return None


def create_main_network_database(client: Client, parent_id: str) -> Optional[str]:
    """Create main network database."""
    try:
        properties = {
            "Name": {"title": {}},
            "Position": {"rich_text": {}},
            "Company": {"rich_text": {}},
            "Email": {"email": {}},
            "LinkedIn URL": {"url": {}},
            "Source": {
                "select": {
                    "options": [
                        {"name": "connection", "color": "blue"},
                        {"name": "invitation", "color": "green"}
                    ]
                }
            },
            "Segments": {"multi_select": {}},
            "Profile Data": {"rich_text": {}},
            "Outreach Draft": {"rich_text": {}},
            "Last Updated": {"date": {}},
            "Connected On": {"date": {}}
        }
        
        parent = {"page_id": parent_id}
        
        db = client.databases.create(
            parent=parent,
            title=[{"text": {"content": "LinkedIn Network"}}],
            properties=properties
        )
        
        db_id = db.get("id")
        print(f"✅ Created Main Network Database (ID: {db_id})")
        return db_id
        
    except Exception as e:
        print(f"❌ Error creating main network database: {e}")
        return None


def create_segment_database(client: Client, segment_name: str, display_name: str, parent_id: str) -> Optional[str]:
    """Create a segment-specific database."""
    try:
        properties = {
            "Name": {"title": {}},
            "Position": {"rich_text": {}},
            "Company": {"rich_text": {}},
            "Email": {"email": {}},
            "LinkedIn URL": {"url": {}},
            "Source": {
                "select": {
                    "options": [
                        {"name": "connection", "color": "blue"},
                        {"name": "invitation", "color": "green"}
                    ]
                }
            },
            "Profile Data": {"rich_text": {}},
            "Potential Opportunity": {"rich_text": {}},
            "Last Updated": {"date": {}}
        }
        
        parent = {"page_id": parent_id}
        
        db = client.databases.create(
            parent=parent,
            title=[{"text": {"content": display_name}}],
            properties=properties
        )
        
        db_id = db.get("id")
        print(f"✅ Created {display_name} Database (ID: {db_id})")
        return db_id
        
    except Exception as e:
        print(f"❌ Error creating {display_name} database: {e}")
        return None


def create_outreach_messages_database(client: Client, parent_id: str) -> Optional[str]:
    """Create outreach messages tracking database."""
    try:
        properties = {
            "Contact Name": {"title": {}},
            "Segment": {
                "select": {
                    "options": [
                        {"name": "pm_apm", "color": "blue"},
                        {"name": "university_recruiter", "color": "green"},
                        {"name": "columbia_alumni", "color": "purple"},
                        {"name": "rv_connection", "color": "orange"},
                        {"name": "ceo_founder", "color": "red"},
                        {"name": "engineer", "color": "yellow"},
                        {"name": "designer", "color": "pink"},
                        {"name": "general", "color": "gray"}
                    ]
                }
            },
            "Outreach Message": {"rich_text": {}},
            "Generated Date": {"date": {}},
            "Message Status": {
                "select": {
                    "options": [
                        {"name": "Draft", "color": "gray"},
                        {"name": "Sent", "color": "blue"},
                        {"name": "Responded", "color": "green"},
                        {"name": "No Response", "color": "red"}
                    ]
                }
            },
            "Date Sent": {"date": {}},
            "Response Date": {"date": {}},
            "Follow-up Date": {"date": {}},
            "Follow-up Count": {"number": {}},
            "Notes": {"rich_text": {}},
            "Tags": {"multi_select": {}},
            "LinkedIn URL": {"url": {}}
        }
        
        parent = {"page_id": parent_id}
        
        db = client.databases.create(
            parent=parent,
            title=[{"text": {"content": "Outreach Messages"}}],
            properties=properties
        )
        
        db_id = db.get("id")
        print(f"✅ Created Outreach Messages Database (ID: {db_id})")
        return db_id
        
    except Exception as e:
        print(f"❌ Error creating outreach messages database: {e}")
        return None


def create_outreach_pages_parent(client: Client, parent_id: Optional[str] = None) -> Optional[str]:
    """Create a parent page for dated outreach message pages."""
    try:
        parent = {"page_id": parent_id} if parent_id else {"type": "workspace", "workspace": True}
        
        page = client.pages.create(
            parent=parent,
            properties={
                "title": {
                    "title": [
                        {"text": {"content": "Outreach Message Pages"}}
                    ]
                }
            }
        )
        
        page_id = page.get("id")
        print(f"✅ Created Outreach Pages Parent (ID: {page_id})")
        return page_id
        
    except Exception as e:
        print(f"⚠️ Could not create outreach pages parent: {e}")
        return None


def create_companies_database(client: Client, parent_id: str) -> Optional[str]:
    """Create Companies Overview database."""
    try:
        properties = {
            "Company Name": {"title": {}},
            "Connection Count": {"number": {}},
            "Top Roles": {"multi_select": {}},
            "People": {"rich_text": {}},
            "Last Updated": {"date": {}}
        }
        
        parent = {"page_id": parent_id}
        
        db = client.databases.create(
            parent=parent,
            title=[{"text": {"content": "Companies Overview"}}],
            properties=properties
        )
        
        db_id = db.get("id")
        print(f"✅ Created Companies Overview Database (ID: {db_id})")
        return db_id
        
    except Exception as e:
        print(f"❌ Error creating companies database: {e}")
        return None


def check_database_exists(client: Client, db_id: str) -> bool:
    """Check if a database exists by trying to retrieve it."""
    try:
        client.databases.retrieve(database_id=db_id)
        return True
    except:
        return False


def load_existing_db_ids() -> Dict[str, str]:
    """Load existing database IDs from .env file."""
    env_file = ".env"
    db_ids = {}
    
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # Map .env keys to internal keys
                    if key == "NOTION_DB_MAIN_NETWORK":
                        db_ids["MAIN_NETWORK"] = value
                    elif key == "NOTION_DB_OUTREACH_MESSAGES":
                        db_ids["OUTREACH_MESSAGES"] = value
                    elif key == "NOTION_DB_COMPANIES":
                        db_ids["COMPANIES"] = value
                    elif key == "NOTION_OUTREACH_PAGES_PARENT":
                        db_ids["OUTREACH_PAGES_PARENT"] = value
                    elif key.startswith("NOTION_DB_"):
                        # Segment databases
                        segment_key = key.replace("NOTION_DB_", "").lower()
                        # Map back to internal format
                        segment_mapping = {
                            "pms": "PM_APM",
                            "uni_recruiters": "UNIVERSITY_RECRUITER",
                            "ceos": "CEO_FOUNDER",
                            "engineers": "ENGINEER",
                            "designers": "DESIGNER",
                            "columbia_alumni": "COLUMBIA_ALUMNI",
                            "columbia_professors": "COLUMBIA_PROFESSOR",
                            "columbia_mem": "COLUMBIA_MEM_STUDENT",
                            "rv_connections": "RV_CONNECTION"
                        }
                        if segment_key in segment_mapping:
                            db_ids[segment_mapping[segment_key]] = value
    
    return db_ids


def setup_all_databases(api_key: str, parent_page_id: str):
    """Create all required Notion databases, checking for existing ones first."""
    client = Client(auth=api_key)
    
    print("🚀 Setting up Notion databases...\n")
    print(f"📄 Using parent page ID: {parent_page_id}\n")
    
    if not parent_page_id:
        print("❌ Parent page ID is required to create databases.")
        print("\nPlease provide a Notion page ID where you want the databases created.")
        print("You can get the page ID from the page URL:")
        print("  https://www.notion.so/Your-Page-Title-XXXXXXXXXXXXX")
        print("                                    ^^^^^^^^^^^^^^^^")
        print("                                    This is the page ID")
        return {}
    
    # Load existing database IDs from .env
    print("🔍 Checking for existing databases...")
    existing_db_ids = load_existing_db_ids()
    db_ids = {}
    
    # Verify existing databases still exist
    for key, db_id in existing_db_ids.items():
        if db_id and check_database_exists(client, db_id):
            db_ids[key] = db_id
            print(f"   ✅ Found existing: {key}")
        else:
            print(f"   ⚠️  {key} not found or invalid, will create new")
    
    # Segment databases to create
    segments = {
        "pm_apm": ("PM_APM", "PMs & APMs"),
        "university_recruiter": ("UNIVERSITY_RECRUITER", "University Recruiters"),
        "ceo_founder": ("CEO_FOUNDER", "CEOs & Founders"),
        "engineer": ("ENGINEER", "Engineers"),
        "designer": ("DESIGNER", "Designers"),
        "columbia_alumni": ("COLUMBIA_ALUMNI", "Columbia Alumni"),
        "columbia_professor": ("COLUMBIA_PROFESSOR", "Columbia Professors"),
        "columbia_mem_student": ("COLUMBIA_MEM_STUDENT", "Columbia MEM Students"),
        "rv_connection": ("RV_CONNECTION", "RV Connections")
    }
    
    # Create main network database if it doesn't exist
    if "MAIN_NETWORK" not in db_ids:
        print("\n📊 Creating Main Network Database...")
        main_db_id = create_main_network_database(client, parent_page_id)
        if main_db_id:
            db_ids["MAIN_NETWORK"] = main_db_id
    else:
        print("\n📊 Main Network Database already exists, skipping...")
    
    # Create segment databases if they don't exist
    print("\n📊 Checking Segment Databases...")
    for segment, (key, display_name) in segments.items():
        if key not in db_ids:
            print(f"   Creating {display_name}...")
            db_id = create_segment_database(client, segment, display_name, parent_page_id)
            if db_id:
                db_ids[key] = db_id
        else:
            print(f"   ✅ {display_name} already exists, skipping...")
    
    # Create outreach messages database if it doesn't exist
    if "OUTREACH_MESSAGES" not in db_ids:
        print("\n📊 Creating Outreach Messages Database...")
        outreach_db_id = create_outreach_messages_database(client, parent_page_id)
        if outreach_db_id:
            db_ids["OUTREACH_MESSAGES"] = outreach_db_id
    else:
        print("\n📊 Outreach Messages Database already exists, skipping...")
    
    # Create companies overview database if it doesn't exist
    if "COMPANIES" not in db_ids:
        print("\n📊 Creating Companies Overview Database...")
        companies_db_id = create_companies_database(client, parent_page_id)
        if companies_db_id:
            db_ids["COMPANIES"] = companies_db_id
    else:
        print("\n📊 Companies Overview Database already exists, skipping...")
    
    # Create outreach pages parent if it doesn't exist
    if "OUTREACH_PAGES_PARENT" not in db_ids:
        print("\n📄 Creating Outreach Pages Parent...")
        outreach_parent_id = create_outreach_pages_parent(client, parent_page_id)
        if outreach_parent_id:
            db_ids["OUTREACH_PAGES_PARENT"] = outreach_parent_id
    else:
        print("\n📄 Outreach Pages Parent already exists, skipping...")
    
    # Save to .env file
    print("\n💾 Saving database IDs to .env file...")
    save_to_env(db_ids)
    
    print("\n✅ Setup complete!")
    print("\n📋 Database IDs saved to .env file")
    print("   You can now use the workflow with these databases.")
    
    return db_ids


def save_to_env(db_ids: Dict[str, str]):
    """Save database IDs to .env file, preserving existing values."""
    env_file = ".env"
    
    # Read existing .env
    env_vars = {}
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    
    # Update/add database IDs (only update if we have new values)
    if "MAIN_NETWORK" in db_ids:
        env_vars["NOTION_DB_MAIN_NETWORK"] = db_ids["MAIN_NETWORK"]
    
    # Segment databases - map internal keys to .env keys
    segment_mapping = {
        "PM_APM": "NOTION_DB_PMS",
        "UNIVERSITY_RECRUITER": "NOTION_DB_UNI_RECRUITERS",
        "CEO_FOUNDER": "NOTION_DB_CEOS",
        "ENGINEER": "NOTION_DB_ENGINEERS",
        "DESIGNER": "NOTION_DB_DESIGNERS",
        "COLUMBIA_ALUMNI": "NOTION_DB_COLUMBIA_ALUMNI",
        "COLUMBIA_PROFESSOR": "NOTION_DB_COLUMBIA_PROFESSORS",
        "COLUMBIA_MEM_STUDENT": "NOTION_DB_COLUMBIA_MEM",
        "RV_CONNECTION": "NOTION_DB_RV_CONNECTIONS"
    }
    
    for internal_key, env_key in segment_mapping.items():
        if internal_key in db_ids:
            env_vars[env_key] = db_ids[internal_key]
    
    if "OUTREACH_MESSAGES" in db_ids:
        env_vars["NOTION_DB_OUTREACH_MESSAGES"] = db_ids["OUTREACH_MESSAGES"]
    
    if "COMPANIES" in db_ids:
        env_vars["NOTION_DB_COMPANIES"] = db_ids["COMPANIES"]
    
    if "OUTREACH_PAGES_PARENT" in db_ids:
        env_vars["NOTION_OUTREACH_PAGES_PARENT"] = db_ids["OUTREACH_PAGES_PARENT"]
    
    # Write back to .env
    with open(env_file, 'w') as f:
        f.write("# Notion Configuration\n")
        f.write(f"NOTION_API_KEY={os.getenv('NOTION_API_KEY', '')}\n\n")
        f.write("# Database IDs\n")
        for key, value in sorted(env_vars.items()):
            if key.startswith("NOTION_"):
                f.write(f"{key}={value}\n")
        
        # Write other env vars
        f.write("\n# Other Configuration\n")
        for key, value in env_vars.items():
            if not key.startswith("NOTION_"):
                f.write(f"{key}={value}\n")


if __name__ == "__main__":
    import sys
    
    api_key = os.getenv("NOTION_API_KEY")
    if not api_key:
        print("❌ NOTION_API_KEY not found in .env file")
        print("\nPlease add your Notion API key to .env file:")
        print("NOTION_API_KEY=your_api_key_here")
        sys.exit(1)
    
    # Get parent page ID from env or command line
    parent_page_id = os.getenv("NOTION_PARENT_PAGE_ID")
    
    if not parent_page_id:
        print("❌ NOTION_PARENT_PAGE_ID not found")
        print("\nTo create databases, you need to provide a parent page ID.")
        print("\nSteps:")
        print("1. Create a page in your Notion workspace (or use an existing one)")
        print("2. Share the page with your Notion integration")
        print("3. Get the page ID from the URL:")
        print("   https://www.notion.so/Your-Page-Title-XXXXXXXXXXXXX")
        print("                                     ^^^^^^^^^^^^^^^^")
        print("                                     This is the page ID")
        print("\n4. Add to .env file:")
        print("   NOTION_PARENT_PAGE_ID=your_page_id_here")
        print("\nOr run with:")
        print("   NOTION_PARENT_PAGE_ID=your_page_id python setup_notion.py")
        sys.exit(1)
    
    setup_all_databases(api_key, parent_page_id)

