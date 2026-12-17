"""
Profile Loader - Parses plain text profile information
"""
import re
from typing import Dict, List, Optional


def parse_profile_text(profile_text: str) -> Dict:
    """
    Parse plain text profile information into structured format.
    
    Expected sections:
    - EDUCATION
    - SKILLS and CERTIFICATIONS
    - PROFESSIONAL EXPERIENCE
    - PROJECTS
    - LEADERSHIP EXPERIENCE
    """
    profile = {
        'education': [],
        'skills': {
            'product': [],
            'technical': [],
            'analytical': []
        },
        'certifications': [],
        'experience': [],
        'projects': [],
        'leadership': [],
        'summary': ''
    }
    
    if not profile_text:
        return profile
    
    # Normalize line breaks
    text = profile_text.replace('\r\n', '\n').replace('\r', '\n')
    
    # Split into sections
    sections = re.split(r'\n(?=[A-Z][A-Z\s]+(?:\n|$))', text)
    
    current_section = None
    current_content = []
    
    for section in sections:
        section = section.strip()
        if not section:
            continue
        
        # Detect section headers
        if re.match(r'^EDUCATION', section, re.IGNORECASE):
            current_section = 'education'
            current_content = []
            # Extract education content (everything after "EDUCATION")
            content = re.sub(r'^EDUCATION\s*', '', section, flags=re.IGNORECASE)
            if content:
                current_content.append(content)
        elif re.match(r'^SKILLS', section, re.IGNORECASE):
            current_section = 'skills'
            current_content = []
            content = re.sub(r'^SKILLS.*?\n', '', section, flags=re.IGNORECASE | re.DOTALL)
            if content:
                current_content.append(content)
        elif re.match(r'^PROFESSIONAL EXPERIENCE', section, re.IGNORECASE):
            current_section = 'experience'
            current_content = []
            content = re.sub(r'^PROFESSIONAL EXPERIENCE\s*', '', section, flags=re.IGNORECASE)
            if content:
                current_content.append(content)
        elif re.match(r'^PROJECTS', section, re.IGNORECASE):
            current_section = 'projects'
            current_content = []
            content = re.sub(r'^PROJECTS\s*', '', section, flags=re.IGNORECASE)
            if content:
                current_content.append(content)
        elif re.match(r'^LEADERSHIP', section, re.IGNORECASE):
            current_section = 'leadership'
            current_content = []
            content = re.sub(r'^LEADERSHIP.*?\n', '', section, flags=re.IGNORECASE | re.DOTALL)
            if content:
                current_content.append(content)
        else:
            # Continue current section
            if current_section:
                current_content.append(section)
        
        # Process accumulated content
        if current_section == 'education' and current_content:
            profile['education'] = parse_education('\n'.join(current_content))
        elif current_section == 'skills' and current_content:
            skills_data = parse_skills('\n'.join(current_content))
            profile['skills'].update(skills_data)
        elif current_section == 'experience' and current_content:
            profile['experience'] = parse_experience('\n'.join(current_content))
        elif current_section == 'projects' and current_content:
            profile['projects'] = parse_projects('\n'.join(current_content))
        elif current_section == 'leadership' and current_content:
            profile['leadership'] = parse_leadership('\n'.join(current_content))
    
    return profile


def parse_education(text: str) -> List[Dict]:
    """Parse education section."""
    education = []
    
    # Split by school (look for patterns like "University - Degree")
    # This is a simple parser - can be enhanced
    lines = text.split('\n')
    current_school = None
    current_degree = None
    current_location = None
    current_dates = None
    current_courses = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Check for date patterns (e.g., "Aug 2025 - Dec 2026")
        date_match = re.search(r'([A-Z][a-z]{2}\s+\d{4})\s*-\s*([A-Z][a-z]{2}\s+\d{4}|Present)', line)
        if date_match:
            current_dates = line
            continue
        
        # Check for location (e.g., "New York, NY")
        location_match = re.search(r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z]{2})', line)
        if location_match:
            current_location = location_match.group(1)
            continue
        
        # Check for "Courses:" keyword
        if line.startswith('Courses:'):
            courses_text = line.replace('Courses:', '').strip()
            current_courses = [c.strip() for c in courses_text.split(',')]
            continue
        
        # Check for school name (usually contains "University", "College", "School")
        if any(word in line for word in ['University', 'College', 'School', 'Institute']):
            # Save previous school if exists
            if current_school:
                education.append({
                    'school': current_school,
                    'degree': current_degree,
                    'location': current_location,
                    'dates': current_dates,
                    'courses': current_courses
                })
            
            # Parse new school line (format: "School - Degree" or just "School")
            parts = line.split(' - ')
            current_school = parts[0].strip()
            current_degree = parts[1].strip() if len(parts) > 1 else ''
            current_location = None
            current_dates = None
            current_courses = []
        else:
            # Might be degree or additional info
            if not current_degree and line:
                current_degree = line
    
    # Add last school
    if current_school:
        education.append({
            'school': current_school,
            'degree': current_degree,
            'location': current_location,
            'dates': current_dates,
            'courses': current_courses
        })
    
    return education


def parse_skills(text: str) -> Dict:
    """Parse skills section."""
    skills = {
        'product': [],
        'technical': [],
        'analytical': [],
        'certifications': []
    }
    
    current_category = None
    
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        
        # Check for category headers
        if 'Product:' in line:
            current_category = 'product'
            skills_text = line.replace('Product:', '').strip()
            skills[current_category] = [s.strip() for s in skills_text.split(',') if s.strip()]
        elif 'Technical:' in line:
            current_category = 'technical'
            skills_text = line.replace('Technical:', '').strip()
            skills[current_category] = [s.strip() for s in skills_text.split(',') if s.strip()]
        elif 'Analytical:' in line:
            current_category = 'analytical'
            skills_text = line.replace('Analytical:', '').strip()
            skills[current_category] = [s.strip() for s in skills_text.split(',') if s.strip()]
        elif 'Certifications:' in line:
            current_category = 'certifications'
            certs_text = line.replace('Certifications:', '').strip()
            skills[current_category] = [c.strip() for c in certs_text.split(',') if c.strip()]
        elif current_category and line:
            # Continue current category
            skills[current_category].extend([s.strip() for s in line.split(',') if s.strip()])
    
    return skills


def parse_experience(text: str) -> List[Dict]:
    """Parse professional experience section."""
    experiences = []
    
    # Split by company/role (look for patterns)
    # Format: "Company Location\nRole Date\n• Bullet points"
    lines = text.split('\n')
    current_exp = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Check if line starts with bullet
        if line.startswith('•') or line.startswith('-'):
            if current_exp:
                if 'bullets' not in current_exp:
                    current_exp['bullets'] = []
                current_exp['bullets'].append(line[1:].strip())
            continue
        
        # Check for date pattern (e.g., "Aug 2025 - Present")
        date_match = re.search(r'([A-Z][a-z]{2}\s+\d{4})\s*-\s*([A-Z][a-z]{2}\s+\d{4}|Present)', line)
        if date_match:
            if current_exp:
                current_exp['dates'] = line
            continue
        
        # Check for location (e.g., "New York, NY")
        location_match = re.search(r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z]{2})', line)
        if location_match:
            if current_exp:
                current_exp['location'] = location_match.group(1)
            continue
        
        # Likely a company/role line
        # Save previous experience
        if current_exp and current_exp.get('company'):
            experiences.append(current_exp)
        
        # Parse new experience
        parts = line.split('  ')  # Double space often separates company and role
        if len(parts) >= 2:
            current_exp = {
                'company': parts[0].strip(),
                'role': parts[1].strip() if len(parts) > 1 else '',
                'location': None,
                'dates': None,
                'bullets': []
            }
        else:
            # Might be just company name
            current_exp = {
                'company': line,
                'role': '',
                'location': None,
                'dates': None,
                'bullets': []
            }
    
    # Add last experience
    if current_exp and current_exp.get('company'):
        experiences.append(current_exp)
    
    return experiences


def parse_projects(text: str) -> List[Dict]:
    """Parse projects section."""
    projects = []
    
    # Simple parsing - each project starts with a name
    lines = text.split('\n')
    current_project = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        if line.startswith('•') or line.startswith('-'):
            if current_project:
                if 'description' not in current_project:
                    current_project['description'] = []
                current_project['description'].append(line[1:].strip())
            continue
        
        # New project (usually a name)
        if current_project:
            projects.append(current_project)
        
        current_project = {
            'name': line,
            'description': []
        }
    
    if current_project:
        projects.append(current_project)
    
    return projects


def parse_leadership(text: str) -> List[Dict]:
    """Parse leadership experience section."""
    leadership = []
    
    # Similar to experience parsing
    lines = text.split('\n')
    current_role = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        if line.startswith('•') or line.startswith('-'):
            if current_role:
                if 'description' not in current_role:
                    current_role['description'] = []
                current_role['description'].append(line[1:].strip())
            continue
        
        # New role
        if current_role:
            leadership.append(current_role)
        
        # Parse role line (format: "Organization Location\nRole Date")
        parts = line.split('  ')
        current_role = {
            'organization': parts[0].strip() if parts else line,
            'role': parts[1].strip() if len(parts) > 1 else '',
            'description': []
        }
    
    if current_role:
        leadership.append(current_role)
    
    return leadership


def load_profile_from_file(file_path: str) -> Dict:
    """Load profile from a text file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            profile_text = f.read()
        return parse_profile_text(profile_text)
    except Exception as e:
        print(f"❌ Error loading profile file: {e}")
        return {}


if __name__ == "__main__":
    # Test with sample profile
    sample = """EDUCATION
Columbia University - MS in Management Science and Engineering Courses: Optimization, Operations Consulting, Probability, Service Operations Management RV College Of Engineering - B.E in Electronics and Instrumentation - GPA: 9.05/10 Courses: Product Design Technology, Engineering Economy, Data Structures and Algorithms SKILLS and CERTIFICATIONS
New York, NY
Aug 2025 - Dec 2026
Bengaluru, India
Aug 2019 - Jul 2023
Product: KPI Management, Product Roadmapping, User Journey Mapping"""
    
    profile = parse_profile_text(sample)
    import json
    print(json.dumps(profile, indent=2))



