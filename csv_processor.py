"""
CSV Processor for LinkedIn Connections and Invitations
Parses LinkedIn CSV exports and normalizes the data.
"""
import csv
import os
from typing import List, Dict, Optional
from datetime import datetime


def parse_date(date_str: str) -> Optional[str]:
    """Parse LinkedIn date format to standardized format."""
    if not date_str or date_str.strip() == '':
        return None
    
    try:
        # LinkedIn format: "10 Jun 2025" or "6/11/25, 3:57 AM"
        if '/' in date_str:
            # Format: "6/11/25, 3:57 AM"
            parts = date_str.split(',')
            date_part = parts[0].strip()
            month, day, year = date_part.split('/')
            if len(year) == 2:
                year = '20' + year
            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        else:
            # Format: "10 Jun 2025"
            dt = datetime.strptime(date_str.strip(), "%d %b %Y")
            return dt.strftime("%Y-%m-%d")
    except:
        return date_str  # Return as-is if parsing fails


def normalize_company(company: str) -> str:
    """Normalize company names."""
    if not company:
        return ""
    # Remove extra whitespace
    return ' '.join(company.split())


def normalize_name(name: str) -> str:
    """Normalize names."""
    if not name:
        return ""
    return ' '.join(name.split())


def parse_connections_csv(file_path: str) -> List[Dict]:
    """Parse LinkedIn Connections CSV file."""
    connections = []
    
    if not os.path.exists(file_path):
        print(f"⚠️ Connections file not found: {file_path}")
        return connections
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            # Skip notes at the beginning
            lines = f.readlines()
            start_idx = 0
            for i, line in enumerate(lines):
                if line.startswith('First Name,Last Name'):
                    start_idx = i
                    break
            
            f.seek(0)
            reader = csv.DictReader(lines[start_idx:])
            
            for row in reader:
                # Skip empty rows
                if not row.get('First Name') and not row.get('Last Name'):
                    continue
                
                first_name = normalize_name(row.get('First Name', ''))
                last_name = normalize_name(row.get('Last Name', ''))
                full_name = f"{first_name} {last_name}".strip()
                
                if not full_name:
                    continue
                
                profile_url = row.get('URL', '').strip()
                email = row.get('Email Address', '').strip()
                company = normalize_company(row.get('Company', ''))
                position = row.get('Position', '').strip()
                connected_on = parse_date(row.get('Connected On', ''))
                
                person = {
                    'name': full_name,
                    'first_name': first_name,
                    'last_name': last_name,
                    'profile_url': profile_url,
                    'email': email,
                    'company': company,
                    'job_title': position,
                    'connected_on': connected_on,
                    'source': 'connection',
                    'connection_status': 'connected',
                    'headline': '',
                    'about': '',
                    'education': '',
                    'potential_opportunity': '',
                    'segments': []
                }
                
                connections.append(person)
        
        print(f"✅ Parsed {len(connections)} connections from {file_path}")
        return connections
        
    except Exception as e:
        print(f"❌ Error parsing connections CSV: {e}")
        return []


def parse_invitations_csv(file_path: str) -> List[Dict]:
    """Parse LinkedIn Invitations CSV file."""
    invitations = []
    
    if not os.path.exists(file_path):
        print(f"⚠️ Invitations file not found: {file_path}")
        return invitations
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                direction = row.get('Direction', '').strip().upper()
                
                # For OUTGOING: "To" is the person we invited
                # For INCOMING: "From" is the person who invited us
                if direction == 'OUTGOING':
                    name = row.get('To', '').strip()
                    profile_url = row.get('inviteeProfileUrl', '').strip()
                elif direction == 'INCOMING':
                    name = row.get('From', '').strip()
                    profile_url = row.get('inviterProfileUrl', '').strip()
                else:
                    continue
                
                if not name:
                    continue
                
                # Parse name (might have emojis or special chars)
                name_parts = name.split()
                first_name = name_parts[0] if name_parts else ''
                last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ''
                full_name = name.strip()
                
                sent_at = parse_date(row.get('Sent At', ''))
                message = row.get('Message', '').strip()
                
                person = {
                    'name': full_name,
                    'first_name': first_name,
                    'last_name': last_name,
                    'profile_url': profile_url,
                    'email': '',  # Invitations CSV doesn't have email
                    'company': '',  # Will be populated from profile scraping if needed
                    'job_title': '',  # Will be populated from profile scraping if needed
                    'connected_on': sent_at,
                    'source': 'invitation',
                    'connection_status': 'invitation',
                    'invitation_direction': direction.lower(),
                    'invitation_message': message,
                    'headline': '',
                    'about': '',
                    'education': '',
                    'potential_opportunity': '',
                    'segments': []
                }
                
                invitations.append(person)
        
        print(f"✅ Parsed {len(invitations)} invitations from {file_path}")
        return invitations
        
    except Exception as e:
        print(f"❌ Error parsing invitations CSV: {e}")
        return []


def merge_connections_and_invitations(connections: List[Dict], invitations: List[Dict]) -> List[Dict]:
    """Merge connections and invitations, deduplicating by profile URL."""
    merged = {}
    
    # Add connections first
    for person in connections:
        profile_url = person.get('profile_url', '').strip()
        if profile_url:
            merged[profile_url] = person
        else:
            # If no URL, use name as key (less reliable)
            name_key = person.get('name', '').lower()
            if name_key and name_key not in merged:
                merged[name_key] = person
    
    # Add invitations, but don't overwrite connections
    for person in invitations:
        profile_url = person.get('profile_url', '').strip()
        if profile_url and profile_url not in merged:
            merged[profile_url] = person
        elif not profile_url:
            # If no URL, check by name
            name_key = person.get('name', '').lower()
            if name_key and name_key not in merged:
                merged[name_key] = person
    
    result = list(merged.values())
    print(f"✅ Merged to {len(result)} unique contacts ({len(connections)} connections + {len(invitations)} invitations)")
    return result


def process_csv_files(connections_path: str, invitations_path: str) -> List[Dict]:
    """Main function to process both CSV files."""
    print("📑 Processing CSV files...")
    
    connections = parse_connections_csv(connections_path)
    invitations = parse_invitations_csv(invitations_path)
    
    merged = merge_connections_and_invitations(connections, invitations)
    
    return merged


if __name__ == "__main__":
    # Test the processor
    connections_path = "Connections.csv"
    invitations_path = "Invitations.csv"
    
    people = process_csv_files(connections_path, invitations_path)
    print(f"\n📊 Total unique contacts: {len(people)}")
    print(f"\nSample contact:")
    if people:
        import json
        print(json.dumps(people[0], indent=2))



