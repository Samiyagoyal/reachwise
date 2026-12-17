"""Main workflow orchestrator for LinkedIn → Notion networking pipeline."""
import asyncio
import argparse
from typing import List, Dict, Optional
from linkedin_scraper import (
    setup_linkedin_session,
    fetch_connections,
    fetch_following,
    enrich_profile_from_profile_page
)
from segmentation import attach_segments
from notion_integration import export_to_notion
from playwright.async_api import async_playwright


async def run_workflow(
    target_segment: Optional[str] = None,
    max_leads: Optional[int] = None,
    dry_run: bool = False,
    enrich_profiles: bool = False,
    max_enrich: int = 50
) -> List[Dict]:
    """
    Main workflow: login → scrape → segment → filter → export.
    
    Args:
        target_segment: Filter to specific segment (e.g., 'university_recruiter')
        max_leads: Limit number of leads exported (None = all)
        dry_run: If True, don't actually export to Notion
    """
    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch(headless=False)
        
        try:
            # Setup LinkedIn session
            print("🔐 Setting up LinkedIn session...")
            page = await setup_linkedin_session(browser)
            if not page:
                print("❌ Failed to set up LinkedIn session")
                return []
            
            # Fetch connections and following
            print("📥 Loading connections and following...")
            connections = await fetch_connections(page)
            following = await fetch_following(page)
            
            # Combine and normalize
            all_people = connections + following
            print(f"✅ Loaded {len(connections)} connections and {len(following)} following")
            
            # Optional: Enrich profiles with deeper data (headline, about, education)
            if enrich_profiles:
                print(f"🔍 Enriching up to {max_enrich} profiles with additional data...")
                print("⚠️  WARNING: Profile enrichment increases scraping time and rate limit risk")
                enriched_count = 0
                for i, person in enumerate(all_people):
                    if enriched_count >= max_enrich:
                        print(f"⚠️ Reached enrichment limit of {max_enrich} profiles")
                        break
                    all_people[i] = await enrich_profile_from_profile_page(page, person, max_enrich)
                    enriched_count += 1
                    if (i + 1) % 10 == 0:
                        print(f"  Enriched {i + 1}/{min(len(all_people), max_enrich)} profiles...")
            
            # Apply segmentation
            print("🏷️  Applying segmentation...")
            all_people_with_segments = attach_segments(all_people)
            
            # Filter by target segment if specified
            if target_segment:
                print(f"🎯 Filtering for segment: {target_segment}")
                filtered_people = [
                    p for p in all_people_with_segments
                    if target_segment in p.get("segments", [])
                ]
                print(f"✅ Found {len(filtered_people)} people in segment '{target_segment}'")
            else:
                filtered_people = all_people_with_segments
            
            # Limit to max_leads if specified
            if max_leads and len(filtered_people) > max_leads:
                print(f"📊 Limiting to top {max_leads} leads")
                filtered_people = filtered_people[:max_leads]
            
            # Export to Notion
            if filtered_people:
                print(f"📤 Exporting {len(filtered_people)} people to Notion...")
                export_counts = export_to_notion(filtered_people, target_segment, dry_run)
                
                if dry_run:
                    print("🔍 DRY RUN SUMMARY:")
                else:
                    print("✅ EXPORT SUMMARY:")
                
                for segment, count in export_counts.items():
                    print(f"  {segment}: {count} people")
            else:
                print("⚠️ No people found matching criteria")
            
            return filtered_people
            
        except Exception as e:
            print(f"❌ Error in workflow: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            await browser.close()


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="LinkedIn → Notion Networking Workflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Export 10 university recruiters
  python workflow.py --segment university_recruiter --max-leads 10
  
  # Dry run for PMs
  python workflow.py --segment pm_apm --dry-run
  
  # Export all Columbia alumni
  python workflow.py --segment columbia_alumni
        """
    )
    
    parser.add_argument(
        "--segment",
        type=str,
        help="Target segment to filter (e.g., university_recruiter, pm_apm, columbia_alumni)"
    )
    
    parser.add_argument(
        "--max-leads",
        type=int,
        help="Maximum number of leads to export (default: all)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be exported without actually creating Notion pages"
    )
    
    parser.add_argument(
        "--enrich",
        action="store_true",
        help="Enrich profiles by visiting individual profile pages (slower, more data)"
    )
    
    parser.add_argument(
        "--max-enrich",
        type=int,
        default=50,
        help="Maximum number of profiles to enrich (default: 50, use with --enrich)"
    )
    
    args = parser.parse_args()
    
    # Run the workflow
    results = asyncio.run(run_workflow(
        target_segment=args.segment,
        max_leads=args.max_leads,
        dry_run=args.dry_run,
        enrich_profiles=args.enrich,
        max_enrich=args.max_enrich
    ))
    
    print(f"\n🎉 Workflow completed! Processed {len(results)} people.")


if __name__ == "__main__":
    main()

