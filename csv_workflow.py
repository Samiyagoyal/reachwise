"""
Main CSV Workflow Orchestrator
Processes CSV files, segments contacts, generates outreach messages, and exports to Notion.
"""
import argparse
import os
import sys
from typing import List, Dict, Optional
from datetime import datetime

from csv_processor import process_csv_files
from profile_loader import load_profile_from_file, parse_profile_text
from segmentation import attach_segments
from outreach_generator import generate_outreach_message, load_guidelines
from notion_integration import (
    export_to_notion,
    export_to_main_network_db,
    create_outreach_message_entry,
    create_outreach_page,
    get_notion_client
)


def load_profile(profile_path: str) -> Dict:
    """Load profile from file or text."""
    if os.path.exists(profile_path):
        return load_profile_from_file(profile_path)
    else:
        # Assume it's inline text
        return parse_profile_text(profile_path)


def filter_by_segment(people: List[Dict], segment: str) -> List[Dict]:
    """Filter people by segment."""
    filtered = []
    for person in people:
        if segment in person.get('segments', []):
            filtered.append(person)
    return filtered


def filter_by_tag(people: List[Dict], tag: str) -> List[Dict]:
    """Filter people by tag (if tags are added to person dict)."""
    # For now, tags would need to be added to person dict
    # This is a placeholder for future enhancement
    filtered = []
    for person in people:
        tags = person.get('tags', [])
        if tag in tags:
            filtered.append(person)
    return filtered


def generate_outreach_messages(
    my_profile: Dict,
    contacts: List[Dict],
    guidelines: Optional[str] = None,
    count: Optional[int] = None
) -> List[tuple]:
    """Generate outreach messages for contacts."""
    messages = []
    
    contacts_to_process = contacts[:count] if count else contacts
    
    for contact in contacts_to_process:
        try:
            message = generate_outreach_message(my_profile, contact, guidelines)
            messages.append((contact, message))
        except Exception as e:
            print(f"⚠️ Error generating message for {contact.get('name', 'Unknown')}: {e}")
            continue
    
    return messages


def main_workflow(
    connections_path: str,
    invitations_path: str,
    profile_path: str,
    guidelines_path: Optional[str] = None,
    enrich: bool = False,
    max_enrich: int = 50,
    batch_size: int = 100,
    export_to_notion_flag: bool = False,
    dry_run: bool = False
):
    """Main workflow: process CSV, segment, and export."""
    print("🚀 Starting CSV-based LinkedIn workflow...\n")
    
    # 1. Load data
    print("📑 Step 1: Loading CSV files...")
    people = process_csv_files(connections_path, invitations_path)
    if not people:
        print("❌ No contacts found. Exiting.")
        return []
    
    print(f"✅ Loaded {len(people)} contacts\n")
    
    # 2. Load profile
    print("👤 Step 2: Loading your profile...")
    my_profile = load_profile(profile_path)
    if not my_profile:
        print("⚠️ Could not load profile. Continuing without personalization...")
        my_profile = {}
    else:
        print("✅ Profile loaded\n")
    
    # 3. Optional: Enrich with public scraping
    if enrich:
        print("🌐 Step 3: Enriching profiles (public scraping)...")
        try:
            from public_profile_scraper import enrich_profiles
            import asyncio

            people = asyncio.run(enrich_profiles(
                people,
                max_profiles=max_enrich,
                delay_seconds=10,  # 10 second delay between requests
                headless=True,
                batch_size=batch_size
            ))
            print("✅ Enrichment complete\n")
        except Exception as e:
            print(f"⚠️ Enrichment skipped ({e}). Continuing with CSV + segment…\n")
    
    # 4. Segment
    print("🏷️  Step 4: Segmenting contacts...")
    people = attach_segments(people)
    print(f"✅ Segmented {len(people)} contacts\n")
    
    # 5. Export to Notion
    if export_to_notion_flag:
        print("📤 Step 5: Exporting to Notion...")
        
        # Export to main network database
        if not dry_run:
            export_to_main_network_db(people, dry_run=dry_run)
        
        # Export to segment databases
        export_counts = export_to_notion(people, dry_run=dry_run)
        for segment, count in export_counts.items():
            print(f"  ✅ {segment}: {count} contacts")
        
        # Populate companies database
        from notion_integration import populate_companies_database
        populate_companies_database(people, dry_run=dry_run)
        
        print()
    
    return people


def generate_outreach_workflow(
    connections_path: str,
    invitations_path: str,
    profile_path: str,
    guidelines_path: Optional[str] = None,
    segment: Optional[str] = None,
    tag: Optional[str] = None,
    random: bool = False,
    count: int = 5,
    dry_run: bool = False,
    enrich: bool = False,
    max_enrich: int = 50,
    batch_size: int = 100,
    use_notion: bool = True
):
    """Generate outreach messages on-demand."""
    print("✉️  Generating outreach messages...\n")
    
    # Load data from Notion OR CSV
    if use_notion:
        print("📊 Loading contacts from Notion...")
        from notion_integration import query_contacts_from_notion
        
        if segment:
            # Query from segment database (most efficient - already filtered)
            people = query_contacts_from_notion(segment=segment)
            if not people:
                print(f"⚠️ No contacts found in {segment} database. Falling back to main network database...")
                people = query_contacts_from_notion()
        else:
            # Query from main network database
            people = query_contacts_from_notion()
        
        if not people:
            print("⚠️ No contacts found in Notion. Falling back to CSV files...")
            people = process_csv_files(connections_path, invitations_path)
            if people:
                print(f"✅ Loaded {len(people)} contacts from CSV")
                # Re-segment since CSV data doesn't have segments
                people = attach_segments(people)
        else:
            print(f"✅ Loaded {len(people)} contacts from Notion")
            # Contacts from Notion already have segments, but we can re-validate if needed
            # For now, we'll use the segments from Notion
    else:
        # Fallback to CSV (for backward compatibility or if Notion is unavailable)
        print("📊 Loading contacts from CSV files...")
        people = process_csv_files(connections_path, invitations_path)
        if not people:
            print("❌ No contacts found.")
            return
        # Segment CSV data
        people = attach_segments(people)
    
    if not people:
        print("❌ No contacts found.")
        return
    
    # Optional: Enrich with public scraping (only if requested and not from Notion)
    # Note: If data is from Notion, it should already be enriched, but we can re-enrich if needed
    if enrich and not use_notion:
        print("🌐 Enriching profiles for better segmentation...")
        try:
            from public_profile_scraper import enrich_profiles
            import asyncio

            people = asyncio.run(enrich_profiles(
                people,
                max_profiles=max_enrich,
                delay_seconds=10,
                headless=True,
                batch_size=batch_size
            ))
            print("✅ Enriched profiles\n")
            people = attach_segments(people)
        except Exception as e:
            print(f"⚠️ Enrichment skipped ({e}). Continuing without it…\n")
    
    # Filter (if we queried from a segment database, people are already filtered)
    if segment and use_notion:
        # Already filtered by segment database query - all contacts in this DB belong to this segment
        # Just ensure they have the segment tag for consistency
        for person in people:
            if segment not in person.get('segments', []):
                person.setdefault('segments', []).append(segment)
        filtered = people
        print(f"📊 Found {len(filtered)} contacts in segment: {segment}")
    elif segment:
        # Filter from main network or CSV data
        filtered = filter_by_segment(people, segment)
        print(f"📊 Found {len(filtered)} contacts in segment: {segment}")
    elif tag:
        filtered = filter_by_tag(people, tag)
        print(f"📊 Found {len(filtered)} contacts with tag: {tag}")
    elif random:
        import random
        filtered = random.sample(people, min(count, len(people)))
        print(f"📊 Selected {len(filtered)} random contacts")
    else:
        filtered = people[:count]
        print(f"📊 Using first {len(filtered)} contacts")
    
    if not filtered:
        print("❌ No contacts found matching criteria.")
        return
    
    # Limit to count
    filtered = filtered[:count]
    
    # Load profile and guidelines
    my_profile = load_profile(profile_path)
    guidelines = None
    if guidelines_path:
        guidelines = load_guidelines(guidelines_path)
    
    # Generate messages
    print(f"\n💬 Generating {len(filtered)} outreach messages...")
    message_pairs = generate_outreach_messages(my_profile, filtered, guidelines, count=count)
    
    if not message_pairs:
        print("❌ No messages generated.")
        return
    
    # Export to Notion
    client = get_notion_client()
    if client and not dry_run:
        print("\n📤 Exporting to Notion...")
        
        contacts_list = []
        messages_list = []
        segment_name = segment or tag or "general"
        
        for contact, message in message_pairs:
            contacts_list.append(contact)
            messages_list.append(message)
            
            # Create entry in outreach messages database
            create_outreach_message_entry(client, contact, message, segment_name)
        
        # Create dated page
        create_outreach_page(contacts_list, messages_list, segment_name, dry_run=dry_run)
        
        print(f"✅ Exported {len(message_pairs)} messages to Notion")
    else:
        # Just print messages
        print("\n📝 Generated Messages:\n")
        print("=" * 80)
        for i, (contact, message) in enumerate(message_pairs, 1):
            print(f"\n{i}. {contact.get('name', 'Unknown')}")
            print(f"   {contact.get('company', '')} - {contact.get('job_title', '')}")
            print(f"\n{message}\n")
            print("-" * 80)


def main():
    parser = argparse.ArgumentParser(description="CSV-based LinkedIn lead generation workflow")
    
    # Main workflow arguments
    parser.add_argument("--connections", type=str, help="Path to Connections.csv")
    parser.add_argument("--invitations", type=str, help="Path to Invitations.csv")
    parser.add_argument("--profile", type=str, help="Path to profile text file")
    parser.add_argument("--guidelines", type=str, help="Path to outreach guidelines file")
    
    # Options
    parser.add_argument("--enrich", action="store_true", help="Enable public profile scraping")
    parser.add_argument("--max-enrich", type=int, default=50, help="Max profiles to enrich")
    parser.add_argument("--batch-size", type=int, default=100, help="Batch size for enrichment (default: 100)")
    parser.add_argument("--export-to-notion", action="store_true", help="Export to Notion databases")
    parser.add_argument("--dry-run", action="store_true", help="Preview without exporting")
    
    # Outreach generation
    parser.add_argument("--generate-outreach", action="store_true", help="Generate outreach messages")
    parser.add_argument("--segment", type=str, help="Filter by segment (e.g., pm_apm)")
    parser.add_argument("--tag", type=str, help="Filter by tag")
    parser.add_argument("--random", action="store_true", help="Select random contacts")
    parser.add_argument("--count", type=int, default=5, help="Number of messages to generate")
    parser.add_argument("--enrich-outreach", action="store_true", help="Enrich profiles before generating outreach (slower but more accurate)")
    
    args = parser.parse_args()
    
    # Default paths
    connections_path = args.connections or "Connections.csv"
    invitations_path = args.invitations or "Invitations.csv"
    profile_path = args.profile or "my_profile.txt"
    guidelines_path = args.guidelines or "outreach_guidelines.txt"
    
    if args.generate_outreach:
        # Generate outreach workflow
        generate_outreach_workflow(
            connections_path=connections_path,
            invitations_path=invitations_path,
            profile_path=profile_path,
            guidelines_path=guidelines_path,
            segment=args.segment,
            tag=args.tag,
            random=args.random,
            count=args.count,
            dry_run=args.dry_run,
            enrich=args.enrich_outreach,
            max_enrich=args.max_enrich if args.enrich_outreach else 0,
            batch_size=args.batch_size
        )
    else:
        # Main workflow
        main_workflow(
            connections_path=connections_path,
            invitations_path=invitations_path,
            profile_path=profile_path,
            guidelines_path=guidelines_path,
            enrich=args.enrich,
            max_enrich=args.max_enrich,
            batch_size=args.batch_size,
            export_to_notion_flag=args.export_to_notion,
            dry_run=args.dry_run
        )


if __name__ == "__main__":
    main()

