# LinkedIn → Notion Networking Workflow

A comprehensive Python tool that automates LinkedIn connection scraping, intelligent segmentation, and export to Notion databases for networking lead management.

## Live demo

**https://reachwise-production.up.railway.app**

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

Setup: set `NOTION_API_KEY` and `NOTION_DB_OUTREACH_MESSAGES` in `.env` and share the Outreach Messages database with your Notion integration (Can edit). Add `OPENAI_API_KEY` to let an LLM pick contacts from your prompt; without it, prompts use keyword and segment matching. See [REACHWISE.md](REACHWISE.md) for running the web app locally.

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
2. Open Developer Tools (F12 or right-click → Inspect)
3. Go to **Application** (Chrome) or **Storage** (Firefox) → **Cookies** → `www.linkedin.com`
4. Find the cookie named `li_at`
5. Copy its **entire value** (it's a long string)

**Important**: The `li_at` cookie expires periodically. You'll need to refresh it when you get login errors.

### 3. Get Your Notion API Key

1. Go to https://www.notion.so/my-integrations
2. Click **"+ New integration"**
3. Give it a name (e.g., "LinkedIn Scraper")
4. Select your workspace
5. Click **"Submit"** and copy the **Internal Integration Token**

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
- Columbia Alumni
- Columbia Professors
- Columbia MEM Students

To get a database ID:
1. Open the database in Notion
2. Look at the URL: `https://www.notion.so/workspace/DATABASE_ID?v=...`
3. The database ID is the long string before the `?` (remove any hyphens from the URL)

### 5. Configure Environment Variables

Create a `.env` file in the root directory:

```env
# LinkedIn
LINKEDIN_SESSION_COOKIE=your_li_at_cookie_value_here

# Notion
NOTION_API_KEY=secret_your_notion_integration_token_here

# Notion Database IDs (one per segment)
NOTION_DB_CEOS=your_database_id_here
NOTION_DB_PMS=your_database_id_here
NOTION_DB_UNI_RECRUITERS=your_database_id_here
NOTION_DB_ENGINEERS=your_database_id_here
NOTION_DB_DESIGNERS=your_database_id_here
NOTION_DB_COLUMBIA_ALUMNI=your_database_id_here
NOTION_DB_COLUMBIA_PROFESSORS=your_database_id_here
NOTION_DB_COLUMBIA_MEM=your_database_id_here
```

**Security Note**: Never commit your `.env` file to version control. It's already in `.gitignore`.

## Usage

### Basic Workflow

The main entry point is `workflow.py`:

```bash
# Export 10 university recruiters to Notion
python workflow.py --segment university_recruiter --max-leads 10

# Preview what would be exported (dry run)
python workflow.py --segment pm_apm --dry-run

# Export all Columbia alumni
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
- `columbia_alumni` - Columbia University alumni
- `columbia_professor` - Columbia professors/lecturers
- `columbia_mem_student` - Columbia MEM students

### Command-Line Options

```
--segment SEGMENT    Target segment to filter (e.g., university_recruiter)
--max-leads N        Maximum number of leads to export (default: all)
--dry-run           Preview exports without creating Notion pages
--enrich            Enrich profiles by visiting individual pages (slower, extracts headline/about/education)
--max-enrich N      Maximum profiles to enrich when using --enrich (default: 50)
```

### Legacy Script

You can still use the original scraper:

```bash
python linkedin_scraper.py
```

This will scrape connections and save to `connections.json` with segmentation applied.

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
- **Columbia Affiliation**: Education and headline text matching
- **Company**: Normalized company name

A person can belong to multiple segments.

### 4. Lead Scoring
Generates networking opportunity suggestions:
- University Recruiters → "Ask about recruiting pipeline"
- PMs/APMs → "Coffee chat about PM role"
- Columbia Alumni → "Connect about Columbia alumni network"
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
