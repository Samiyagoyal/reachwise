# LinkedIn → Notion Networking Workflow

A comprehensive Python tool that automates LinkedIn connection scraping, intelligent segmentation, and export to Notion databases for networking lead management.

## ReachWise web UI

ReachWise is the web UI on top of this pipeline: import your LinkedIn CSVs, browse your segmented network, build an outreach queue, and generate personalized messages saved to Notion.

## Personalized messages (stored in Notion)

Ask ReachWise to write outreach for the people you pick. Drafts are saved as rows in your **Outreach Messages** Notion database — not stored locally.

1. **Import your network** — on the Import page, upload `Connections.csv` (and optionally `Invitations.csv`). Contacts are segmented automatically (PMs, CEOs/Founders, Columbia alumni, etc.).
2. **Tell it who to reach out to** — on the **Outreach queue** page, type a prompt such as:
   - `3 Columbia PMs at Google`
   - `5 founders in fintech`
   - `university recruiters at consulting firms`

   Matching contacts are added to the queue. Your prompt is saved as each row's **queue note**, which steers the tone and angle of the message. You can also add people manually or edit a row's note.
3. **Generate** — click Generate on a queued contact. The message is personalized using their role, company, and segment, your profile, the queue note, and `outreach_guidelines.txt`.
4. **Review in Notion** — the draft is written to the **Outreach Messages** database (one row per contact; regenerating updates the same row). Use **View in Outreach Messages** to open it, edit it, and send it yourself on LinkedIn.
5. **Track it** — mark messages sent or replied to; follow-ups come due after 7 days by default.

## Features

- **Automated LinkedIn Scraping**: Uses Playwright to scrape your connections and people you follow
- **Intelligent Segmentation**: Automatically categorizes contacts into segments like:
  - CEOs/Founders
  - Product Managers (PM/APM)
  - University Recruiters
  - Engineers, Designers
  - Columbia Alumni, Professors, MEM Students
  - Company-based segments
- **Notion Integration**: Exports segmented leads to separate Notion databases
- **Lead Scoring**: Generates networking opportunity suggestions for each contact
- **CLI Workflow**: Easy-to-use command-line interface for targeted lead generation

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Get Your LinkedIn Session Cookie

1. Log into LinkedIn in your browser (preferably in an incognito/private window)
2. Open Developer Tools 
3. Go to **Application** (Chrome) or **Storage** (Firefox) → **Cookies** → `www.linkedin.com`
4. Find the cookie named `li_at`
5. Copy its **entire value** (it's a long string)

### 3. Get Your Notion API Key

1. Go to https://www.notion.so/my-integrations
2. Click **"+ New integration"**
3. Select your workspace
4. Click **"Submit"** and copy the **Internal Integration Token**

### 4. Create Notion Databases

For each segment you want to track, create a Notion database with these properties:

- **Name** (Title) - The person's name
- **Position** (Rich Text) - Job title
- **Company** (Rich Text) - Company name
- **Email** (Email) - Email address (optional)
- **LinkedIn URL** (URL) - Profile URL
- **Potential networking opportunity** (Rich Text) - Suggested outreach message
- **Source** (Select) - "connection" or "following"

**Required Databases** (based on segments):
- CEOs/Founders
- PMs/APMs
- University Recruiters
- Engineers
- Designers
- Alumni
- Professors
- MEM Students

## Usage

### Basic Workflow

The main entry point is `workflow.py`:

```bash
# Export 10 university recruiters to Notion
python workflow.py --segment university_recruiter --max-leads 10

# Preview what would be exported (dry run)
python workflow.py --segment pm_apm --dry-run

# Export all university alumni
python workflow.py --segment columbia_alumni

# Export all people (no filtering)
python workflow.py
```

### Available Segments

- `ceo_founder` - CEOs, Founders, Co-founders
- `pm_apm` - Product Managers, APMs, Product Owners
- `university_recruiter` - University/Campus Recruiters
- `engineer` - Software Engineers, Engineering Managers
- `designer` - Product Designers, UX/UI Designers
- `alumni` - University alumni
- `professor` - Professors/lecturers
- `mem_student` - MEM students

## How It Works

### 1. Login & Verification
- Uses your `li_at` cookie to authenticate
- Verifies login by checking for LinkedIn feed elements
- Handles timeouts and redirects gracefully

### 2. Data Collection
- **Connections**: Scrapes all your LinkedIn connections
- **Following**: Scrapes people you follow
- Automatically scrolls to load more results
- Deduplicates based on profile URLs
- **Optional Enrichment**: Can visit individual profile pages to extract:
  - Headline (tagline)
  - About section
  - Education history
  - Rate-limited and configurable (use `--enrich` flag)

### 3. Segmentation
Each person is analyzed and assigned to segments based on:
- **Role**: Job title keywords (CEO, PM, Recruiter, etc.)
- **Affiliation**: Education and headline text matching
- **Company**: Normalized company name

A person can belong to multiple segments.

### 4. Lead Scoring
Generates networking opportunity suggestions:
- University Recruiters → "Ask about recruiting pipeline"
- PMs/APMs → "Coffee chat about PM role"
- Alumni → "Connect about alumni network"
- And more...

### 5. Notion Export
- Creates a page in the appropriate database for each segment
- Maps all fields to Notion properties
- Prevents duplicates within the same run
- Provides export summary

## Project Structure

```
linkedin_scraper/
├── linkedin_scraper.py    # Core scraping functions
├── segmentation.py        # Segmentation logic
├── opportunity.py         # Lead scoring/opportunity notes
├── notion_integration.py # Notion API integration
├── workflow.py            # Main workflow orchestrator & CLI
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── .env                  # Environment variables (not in repo)
```

## Contributing

This is a personal networking tool. Feel free to fork and adapt for your own use!

## License

Use at your own risk. Please respect LinkedIn's Terms of Service and Notion's API limits.
