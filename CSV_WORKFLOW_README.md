# CSV-Based LinkedIn Lead Generation System

A zero-risk LinkedIn automation system that processes your LinkedIn CSV exports, segments contacts, generates personalized outreach messages, and exports to Notion - all without requiring LinkedIn login.

## Features

✅ **No LinkedIn Account Risk** - Uses only CSV exports and optional public profile scraping  
✅ **Comprehensive Segmentation** - Automatically categorizes contacts (PMs, Recruiters, Columbia Alumni, RV Connections, etc.)  
✅ **Personalized Outreach** - Generates context-aware messages using your profile and guidelines  
✅ **Notion Integration** - Exports to organized databases with follow-up tracking  
✅ **On-Demand Messages** - Generate outreach messages by segment, tag, or random selection  

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Prepare Your Files

1. **CSV Files**: Export from LinkedIn
   - `Connections.csv` - Your LinkedIn connections
   - `Invitations.csv` - Incoming and outgoing invitations
   - Place both files in the project root

2. **Profile File**: `my_profile.txt`
   - Already created with your profile information
   - Update if needed

3. **Guidelines File**: `outreach_guidelines.txt`
   - Already created with your outreach guidelines
   - Update if needed

### 3. Configure Notion (Optional)

Add to your `.env` file:

```bash
# Notion API Key
NOTION_API_KEY=your_notion_api_key

# Main Network Database
NOTION_DB_MAIN_NETWORK=your_main_db_id

# Segment Databases
NOTION_DB_PMS=your_pms_db_id
NOTION_DB_UNI_RECRUITERS=your_recruiters_db_id
NOTION_DB_COLUMBIA_ALUMNI=your_columbia_alumni_db_id
NOTION_DB_RV_CONNECTIONS=your_rv_connections_db_id
# ... add more as needed

# Outreach Messages Database
NOTION_DB_OUTREACH_MESSAGES=your_outreach_messages_db_id

# Parent page for outreach message pages
NOTION_OUTREACH_PAGES_PARENT=your_parent_page_id
```

## Usage

### Initial Setup: Process and Export to Notion

```bash
# Process CSV files, segment contacts, and export to Notion
python csv_workflow.py \
  --connections Connections.csv \
  --invitations Invitations.csv \
  --profile my_profile.txt \
  --guidelines outreach_guidelines.txt \
  --export-to-notion

# Preview without exporting (dry run)
python csv_workflow.py --export-to-notion --dry-run
```

### Generate Outreach Messages

```bash
# Generate messages for 5 PMs
python csv_workflow.py --generate-outreach --segment pm_apm --count 5

# Generate messages for 10 university recruiters
python csv_workflow.py --generate-outreach --segment university_recruiter --count 10

# Generate messages for Columbia alumni
python csv_workflow.py --generate-outreach --segment columbia_alumni --count 15

# Generate messages for RV connections
python csv_workflow.py --generate-outreach --segment rv_connection --count 10

# Generate random messages
python csv_workflow.py --generate-outreach --random --count 10

# Preview without exporting to Notion
python csv_workflow.py --generate-outreach --segment pm_apm --count 5 --dry-run
```

## Available Segments

- `pm_apm` - Product Managers and Associate Product Managers
- `university_recruiter` - University/Campus Recruiters
- `ceo_founder` - CEOs and Founders
- `engineer` - Software Engineers
- `designer` - Product/UX Designers
- `columbia_alumni` - Columbia University alumni
- `columbia_professor` - Columbia professors
- `columbia_mem_student` - Columbia MEM students
- `rv_connection` - RV College of Engineering connections
- `company:companyname` - Company-based segments

## Output

### Console Output
- Processed contact counts
- Segmentation results
- Generated outreach messages (in dry-run mode)

### Notion Export
- **Main Network Database**: All contacts with full details
- **Segment Databases**: Filtered views by segment
- **Outreach Messages Database**: All generated messages with tracking
- **Dated Outreach Pages**: Easy-to-copy message pages

## Outreach Message Format

Messages follow your guidelines:
- **Personal Hook**: Specific detail about the contact
- **Self-Context**: Brief introduction
- **Relevance Bridge**: Why the connection makes sense
- **Low-Pressure Close**: Simple connection request

Maximum 70 words, 3-4 sentences, mobile-friendly format.

## Safety Features

✅ **No LinkedIn Login** - Zero account risk  
✅ **Public Scraping Only** - Optional, slow, respectful (8-12 second delays)  
✅ **Error Handling** - Gracefully handles missing data  
✅ **Deduplication** - Prevents duplicate exports  

## Troubleshooting

### CSV Files Not Found
- Ensure `Connections.csv` and `Invitations.csv` are in the project root
- Check file names match exactly (case-sensitive)

### Profile Not Loading
- Check `my_profile.txt` exists and has correct format
- Verify sections are properly formatted

### Notion Export Fails
- Verify `.env` file has correct database IDs
- Check Notion API key is valid
- Ensure databases exist and have correct properties

### No Messages Generated
- Check that contacts have the specified segment
- Verify profile data is loaded correctly
- Check for errors in console output

## Next Steps

1. **Set up Notion databases** using the template structure
2. **Run initial export** to populate databases
3. **Generate outreach messages** for your target segments
4. **Track follow-ups** in the Outreach Messages database

## Files Structure

```
linkedin_scraper/
├── csv_processor.py          # CSV parsing
├── profile_loader.py          # Profile data loading
├── segmentation.py            # Contact segmentation
├── outreach_generator.py       # Message generation
├── csv_workflow.py            # Main orchestrator
├── notion_integration.py      # Notion export
├── my_profile.txt             # Your profile data
├── outreach_guidelines.txt    # Message guidelines
├── Connections.csv            # LinkedIn connections export
├── Invitations.csv            # LinkedIn invitations export
└── .env                       # Configuration (create this)
```

## Support

For issues or questions, check:
- CSV file format matches LinkedIn export format
- Profile file follows the expected structure
- Notion database properties match the code expectations



