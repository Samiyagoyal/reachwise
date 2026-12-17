"""
Outreach Message Generator
Generates personalized outreach messages based on profile data and guidelines.
"""
import re
from typing import Dict, List, Optional


def find_commonalities(my_profile: Dict, contact: Dict) -> Dict[str, List[str]]:
    """
    Find commonalities between my profile and contact's profile.
    Returns dict with commonality types and details.
    """
    commonalities = {
        'same_school': [],
        'same_company': [],
        'similar_skills': [],
        'same_location': [],
        'industry_overlap': []
    }
    
    if not my_profile:
        return commonalities
    
    # Extract my education
    my_schools = []
    for edu in my_profile.get('education', []):
        school = edu.get('school', '')
        if school:
            my_schools.append(school.lower())
    
    # Extract contact's education (from education field or about/headline)
    contact_text = _get_contact_text(contact)
    
    # Check for same schools (in education, headline, about, or company)
    for school in my_schools:
        # Check in education field (from scraping) - handle both list and string
        contact_education_raw = contact.get('education', '')
        if isinstance(contact_education_raw, list):
            contact_education = ' '.join(str(e) for e in contact_education_raw).lower()
        else:
            contact_education = str(contact_education_raw).lower()
        
        contact_headline = str(contact.get('headline', '')).lower()
        contact_about = str(contact.get('about', '')).lower()
        
        if (school in contact_text.lower() or 
            school in contact_education or 
            school in contact_headline or 
            school in contact_about):
            commonalities['same_school'].append(school)
    
    # Extract my companies
    my_companies = []
    for exp in my_profile.get('experience', []):
        company = exp.get('company', '')
        if company:
            my_companies.append(company.lower())
    
    # Check for same companies
    contact_company = str(contact.get('company', '')).lower()
    for company in my_companies:
        if company in contact_text.lower() or contact_company in company or company in contact_company:
            commonalities['same_company'].append(company)
    
    # Extract my skills
    my_skills = []
    for category in ['product', 'technical', 'analytical']:
        my_skills.extend([s.lower() for s in my_profile.get('skills', {}).get(category, [])])
    
    # Check for similar skills (simple keyword matching)
    contact_skills_text = contact_text.lower()
    for skill in my_skills:
        # Extract skill keyword (before comma or parentheses)
        skill_keyword = skill.split(',')[0].split('(')[0].strip()
        if skill_keyword and len(skill_keyword) > 3:  # Avoid very short matches
            if skill_keyword in contact_skills_text:
                commonalities['similar_skills'].append(skill_keyword)
    
    return commonalities


def _get_contact_text(contact: Dict) -> str:
    """Get all searchable text from contact."""
    # Handle education which might be a list
    education = contact.get('education', '')
    if isinstance(education, list):
        education = ' '.join(str(e) for e in education)
    
    fields = [
        contact.get('name', ''),
        contact.get('job_title', ''),
        contact.get('headline', ''),  # From scraping
        contact.get('company', ''),
        contact.get('about', ''),  # From scraping
        education,  # From scraping (handled above)
        contact.get('location', '')  # From scraping
    ]
    return ' '.join([str(f) for f in fields if f])


def generate_personal_hook(contact: Dict, commonalities: Dict) -> str:
    """Generate highly personalized hook using specific contact details."""
    first_name = contact.get('first_name', contact.get('name', '').split()[0] if contact.get('name') else '')
    company = contact.get('company', '').strip()
    job_title = contact.get('job_title', '').strip()
    headline = contact.get('headline', '').strip()
    about = contact.get('about', '').strip()
    
    # Priority 1: Same school (most specific)
    if commonalities.get('same_school'):
        school = commonalities['same_school'][0]
        school_display = "Columbia" if 'columbia' in school.lower() else "RV College of Engineering" if ('rv' in school.lower() or 'rvce' in school.lower()) else school.title()
        
        # Add company/role context if available
        if company:
            return f"Hi {first_name}, fellow {school_display} alum here — I noticed you're building product at {company}."
        return f"Hi {first_name}, fellow {school_display} alum here."
    
    # Priority 2: Same company (very specific)
    if commonalities.get('same_company'):
        company_display = commonalities['same_company'][0].title()
        if job_title:
            # Extract role type - make it very specific
            if 'technical' in job_title.lower():
                return f"Hi {first_name}, I see you're a Technical Product Manager at {company_display} — we share that {company_display} connection, and I'm curious about your product approach there."
            elif 'senior' in job_title.lower():
                return f"Hi {first_name}, I noticed you're a Senior PM at {company_display}, and we both have experience there — would love to learn about your product journey."
        return f"Hi {first_name}, I noticed we both have experience at {company_display} — curious about your product work there."
    
    # Priority 3: Specific company + role combination (highly personalized)
    if company and job_title:
        # Extract role specifics - make it company-specific
        role_lower = job_title.lower()
        company_lower = company.lower()
        
        # Fintech companies
        if any(kw in company_lower for kw in ['cred', 'fintech', 'financial', 'lending', 'credit']):
            if 'technical' in role_lower:
                return f"Hi {first_name}, I saw you're a Technical Product Manager at {company} — curious about how you approach product strategy in the fintech/lending space."
            else:
                return f"Hi {first_name}, I noticed you're a Product Manager at {company} — fintech product management is an area I'm particularly interested in exploring."
        
        # Data/Storage companies
        if any(kw in company_lower for kw in ['iron', 'mountain', 'data', 'storage', 'archive']):
            if 'technical' in role_lower:
                return f"Hi {first_name}, I see you're a Technical Product Manager at {company} — the intersection of data management and product strategy is fascinating."
            else:
                return f"Hi {first_name}, I noticed you're a Product Manager at {company} — curious about your product work in the data/storage space."
        
        # Generic but still specific to role
        if 'technical' in role_lower:
            return f"Hi {first_name}, I saw you're a Technical Product Manager at {company} — that balance of technical depth and product strategy is exactly what I'm exploring in my transition."
        elif 'senior' in role_lower:
            return f"Hi {first_name}, I noticed you're a Senior Product Manager at {company} — would love to learn about your product journey and how you've grown in the role."
        elif 'associate' in role_lower or 'apm' in role_lower:
            return f"Hi {first_name}, I see you're an APM at {company} — as someone transitioning into product from engineering, I'd value your perspective on the early PM experience."
        else:
            return f"Hi {first_name}, I noticed you're a Product Manager at {company} — curious about your product focus and what you're building there."
    
    # Priority 4: Company-specific (still personalized)
    if company:
        return f"Hi {first_name}, I saw you're working at {company} — would love to learn about your product work there."
    
    # Priority 5: Role-specific with name
    if job_title:
        return f"Hi {first_name}, I noticed you're a {job_title} — curious about your product journey."
    
    # Fallback with name
    if first_name:
        return f"Hi {first_name},"
    return "Hi there,"


def generate_self_context(my_profile: Dict, contact: Dict) -> str:
    """Generate specific self-context tailored to the contact."""
    if not my_profile:
        return "I'm focused on product management and exploring career opportunities in the field."
    
    company = contact.get('company', '').strip()
    job_title = contact.get('job_title', '').strip()
    
    # Mention current role with context
    # Note: Profile parser may have swapped company/role, so check both
    current_role = None
    current_company = None
    for exp in my_profile.get('experience', []):
        dates = str(exp.get('dates', '') or '')
        if 'present' in dates.lower():
            # Check both fields - parser may have swapped them
            role_field = exp.get('role', '')
            company_field = exp.get('company', '')
            
            # If company field looks like a role (e.g., "Product Consultant"), swap them
            if 'consultant' in company_field.lower() or 'engineer' in company_field.lower() or 'manager' in company_field.lower():
                current_role = company_field
                # Look for actual company in role field or use a default
                if 'louis vuitton' in role_field.lower() or 'columbia' in role_field.lower():
                    # Extract company from combined string
                    if ' and ' in role_field:
                        parts = role_field.split(' and ')
                        for part in parts:
                            if 'louis' in part.lower() or 'vuitton' in part.lower():
                                current_company = part.strip()
                                break
                        if not current_company:
                            current_company = "Louis Vuitton"
                    else:
                        current_company = "Louis Vuitton"  # Default based on profile
                else:
                    current_company = role_field if role_field and not any(x in role_field.lower() for x in ['columbia', 'university']) else "Louis Vuitton"
            else:
                current_role = role_field if role_field else company_field
                current_company = company_field if company_field and not any(x in company_field.lower() for x in ['consultant', 'engineer', 'manager']) else None
                
                # Handle combined company strings
                if current_company and ' and ' in current_company:
                    if 'louis vuitton' in current_company.lower():
                        parts = current_company.split(' and ')
                        for part in parts:
                            if 'louis' in part.lower() or 'vuitton' in part.lower():
                                current_company = part.strip()
                                break
                        if not current_company:
                            current_company = "Louis Vuitton"
                    else:
                        current_company = current_company.split(' and ')[-1].strip()
            
            # Final fallback
            if not current_company or 'columbia university' in str(current_company).lower():
                current_company = "Louis Vuitton"
            if not current_role:
                current_role = "Product Consultant"
            break
    
    # If contact is at a similar company or in similar space, mention it
    if current_company and company:
        # Check if companies are in similar industries
        fintech_keywords = ['cred', 'fintech', 'financial', 'banking', 'payment', 'lending']
        company_lower = company.lower()
        
        # Fintech connection
        if any(kw in company_lower for kw in fintech_keywords):
            return f"I'm currently a {current_role or 'Product Consultant'} at {current_company} working on data-driven optimization, and I'm particularly interested in fintech product management — your experience at {company} would be valuable to learn from."
        
        # Data/tech connection
        if any(kw in company_lower for kw in ['iron', 'mountain', 'data', 'storage']):
            return f"I'm currently a {current_role or 'Product Consultant'} at {current_company}, transitioning from software engineering (Lam Research) to product management — your Technical PM role at {company} aligns with my background."
    
    if current_role and current_company:
        # Make it specific to their context
        if 'technical' in job_title.lower():
            return f"I'm currently a {current_role.lower()} at {current_company}, with a background in software engineering (Lam Research) and now focusing on product strategy."
        # Company-specific context
        company_lower = company.lower() if company else ""
        if any(kw in company_lower for kw in ['cred', 'fintech', 'financial']):
            return f"I'm currently a {current_role.lower()} at {current_company} working on data-driven optimization, and I'm exploring fintech product management — your experience at {company} would be valuable."
        return f"I'm currently a {current_role.lower()} at {current_company}, exploring product management opportunities."
    
    # Check education - make it specific
    for edu in my_profile.get('education', []):
        school = edu.get('school', '') or ''
        if 'columbia' in school.lower():
            degree = edu.get('degree', '')
            if degree:
                # Tailor to their role
                if 'technical' in job_title.lower():
                    return f"I'm a {degree.lower()} student at Columbia, transitioning from software engineering (Lam Research) to product management."
                return f"I'm a {degree.lower()} student at Columbia, focused on product management and operations, with experience building products from scratch (founded SocieTree)."
    
    return "I'm focused on product management and exploring career opportunities in the field."


def _relevance_from_queue_note(contact: Dict) -> Optional[str]:
    """Build relevance sentence from user's queue note (outreach intent)."""
    note = (contact.get("queue_note") or "").strip()
    if not note:
        return None
    note = note.rstrip(".")
    company = contact.get("company", "").strip()
    if company and company.lower() not in note.lower():
        return f"{note} — would value your perspective given your work at {company}."
    if not note.endswith("."):
        note += "."
    return note


def generate_relevance_bridge(contact: Dict, commonalities: Dict, segments: List[str]) -> str:
    """Generate highly specific relevance bridge using contact details."""
    from_note = _relevance_from_queue_note(contact)
    if from_note:
        words = from_note.split()
        if len(words) > 35:
            return " ".join(words[:35]).rstrip(",—") + "."
        return from_note

    company = contact.get('company', '').strip()
    job_title = contact.get('job_title', '').strip()
    headline = contact.get('headline', '').strip()
    
    # Use commonalities first (most specific)
    if commonalities.get('same_school'):
        school = commonalities['same_school'][0]
        if 'columbia' in school.lower():
            if company:
                return f"Given our Columbia connection and your product work at {company}, I'd love to learn about your path from engineering/analytics to product."
            return "I'd love to connect with fellow Columbia alumni in product and operations."
        elif 'rv' in school.lower() or 'rvce' in school.lower():
            if company:
                return f"Fellow RVCE alum here — curious about your product journey at {company} and how you transitioned into product management."
            return "I'd love to connect with fellow RVCE alumni and learn about your product journey."
    
    if commonalities.get('same_company'):
        company_display = commonalities['same_company'][0].title()
        if job_title:
            return f"Since we both have experience at {company_display}, I'd be interested in learning about your product approach there, especially as a {job_title}."
        return f"I'd be interested in learning about your experience at {company_display} and insights on product strategy there."
    
    # Company-specific bridges (highly personalized)
    if company:
        company_lower = company.lower()
        
        # Fintech/Financial services - make it very specific
        if any(kw in company_lower for kw in ['cred', 'fintech', 'financial', 'banking', 'payment', 'lending']):
            if 'technical' in job_title.lower():
                return f"Your work as a Technical PM at {company} in fintech is particularly interesting — I'm curious about how you balance technical depth with product strategy in that space."
            # Make it specific to CredAble (lending/fintech)
            if 'cred' in company_lower or 'able' in company_lower:
                return f"Your product work at {company} in the lending/fintech space is exactly what I'm exploring — curious about how you approach product strategy for financial products."
            return f"I'm particularly interested in fintech product management — would love to learn about your experience building products at {company}."
        
        # Tech/SaaS companies
        if any(kw in company_lower for kw in ['iron', 'mountain', 'data', 'cloud', 'saas']):
            if 'technical' in job_title.lower():
                return f"Your role as a Technical Product Manager at {company} aligns with my background in software engineering — curious about how you bridge technical and product domains."
            return f"Would love to learn about your product approach at {company}, especially how you think about technical product decisions."
        
        # Generic company-specific
        if 'technical' in job_title.lower():
            return f"Your role as a Technical PM at {company} is exactly the kind of intersection I'm exploring — would value your perspective on balancing technical depth with product strategy."
        elif 'senior' in job_title.lower():
            return f"Would love to learn about your product journey at {company}, especially how you've grown into a senior PM role."
        else:
            return f"Curious about your product work at {company} and would value your perspective on building products there."
    
    # Role-specific (still personalized)
    if 'technical' in job_title.lower():
        return "Your background as a Technical Product Manager aligns with my transition from software engineering — would love to learn about your path."
    elif 'senior' in job_title.lower():
        return "Would love to learn about your journey to becoming a Senior PM and the product challenges you're tackling."
    elif 'associate' in job_title.lower() or 'apm' in job_title.lower():
        return "As someone transitioning into product, I'd value your perspective on the APM experience and early product management."
    
    # Segment-based (less specific but still personalized)
    if 'pm_apm' in segments:
        return "I'm exploring product management roles and would value your perspective on the PM journey."
    
    # Generic fallback
    return "I'd love to connect and learn from your product experience."


def generate_low_pressure_close() -> str:
    """Generate low-pressure close (fourth sentence)."""
    return "Would be great to stay connected."


def generate_outreach_message(
    my_profile: Dict,
    contact: Dict,
    guidelines: Optional[str] = None
) -> str:
    """
    Generate a highly personalized outreach message that can only be sent to this specific person.
    
    Structure:
    1. Personal Hook (1 sentence) - MUST reference something unique to this person
    2. Light Self-Context (1 sentence) - Tailored to their context
    3. Relevance Bridge (1 sentence) - Specific connection point
    4. Low-Pressure Close (1 sentence)
    
    Max 70 words, 3-4 sentences.
    """
    # Find commonalities
    commonalities = find_commonalities(my_profile, contact)

    queue_note = (contact.get("queue_note") or "").strip()
    if queue_note and guidelines:
        guidelines = f"{guidelines}\n\nOutreach intent for this person: {queue_note}"
    elif queue_note:
        guidelines = f"Outreach intent for this person: {queue_note}"

    # Generate each part with maximum personalization
    hook = generate_personal_hook(contact, commonalities)
    self_context = generate_self_context(my_profile, contact)
    relevance = generate_relevance_bridge(contact, commonalities, contact.get('segments', []))
    close = generate_low_pressure_close()
    
    # Combine
    message = f"{hook}\n\n{self_context}\n\n{relevance}\n\n{close}"
    
    # Ensure word count is under 70 - smart trimming
    words = message.split()
    if len(words) > 70:
        # Split into components
        lines = [line.strip() for line in message.split('\n') if line.strip()]
        hook = lines[0] if len(lines) > 0 else ""
        self_context = lines[1] if len(lines) > 1 else ""
        relevance = lines[2] if len(lines) > 2 else ""
        close = lines[3] if len(lines) > 3 else "Would be great to stay connected."
        
        # Count words in each component
        hook_words = len(hook.split())
        self_context_words = len(self_context.split())
        close_words = len(close.split())
        used_words = hook_words + self_context_words + close_words
        
        # Calculate remaining words for relevance
        remaining_words = 70 - used_words - 2  # -2 for safety margin
        
        if remaining_words > 10:
            # Trim relevance to fit
            relevance_words = relevance.split()
            if len(relevance_words) > remaining_words:
                relevance = ' '.join(relevance_words[:remaining_words])
                # Ensure it ends properly
                if not relevance.endswith('.') and not relevance.endswith('!'):
                    relevance += '.'
        else:
            # If no room, make relevance very short but still personalized
            company = contact.get('company', '').strip()
            if company:
                relevance = f"Would love to learn about your product work at {company}."
            else:
                relevance = "Would love to connect."
        
        message = f"{hook}\n\n{self_context}\n\n{relevance}\n\n{close}"
    
    # Format: one sentence per line/paragraph
    lines = [line.strip() for line in message.split('\n') if line.strip()]
    message = '\n\n'.join(lines)
    
    return message


def load_guidelines(file_path: str) -> Optional[str]:
    """Load outreach guidelines from file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        print(f"⚠️ Could not load guidelines: {e}")
        return None


if __name__ == "__main__":
    # Test
    my_profile = {
        'education': [
            {'school': 'Columbia University', 'degree': 'MS in Management Science and Engineering'},
            {'school': 'RV College of Engineering', 'degree': 'B.E in Electronics and Instrumentation'}
        ],
        'experience': [
            {'company': 'Lam Research', 'role': 'Software Development Engineer', 'dates': 'Jul 2023 - Jul 2025'}
        ],
        'skills': {
            'product': ['Product Management', 'KPI Management'],
            'technical': ['Python', 'C++']
        }
    }
    
    contact = {
        'name': 'John Doe',
        'first_name': 'John',
        'job_title': 'Product Manager',
        'company': 'Google',
        'segments': ['pm_apm'],
        'education': 'Columbia University'
    }
    
    message = generate_outreach_message(my_profile, contact)
    print(message)

