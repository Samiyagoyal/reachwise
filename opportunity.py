"""Lead scoring and opportunity note generation."""
from typing import Dict, List


def derive_opportunity_note(person: Dict, segments: List[str]) -> str:
    """Generate a templated networking opportunity note based on segments."""
    if not segments:
        return ""
    
    # Priority-based opportunity suggestions
    if "university_recruiter" in segments:
        return "Ask about recruiting pipeline and early talent programs"
    
    if "pm_apm" in segments:
        return "Coffee chat about PM role and product management career path"
    
    if "columbia_mem_student" in segments:
        return "Ask about Columbia MEM experience and career transition"
    
    if "columbia_alumni" in segments:
        return "Connect about Columbia alumni network and shared experience"
    
    if "columbia_professor" in segments:
        return "Reach out about academic insights and potential collaboration"
    
    if "ceo_founder" in segments:
        return "Explore potential collaboration or mentorship opportunity"
    
    if "engineer" in segments:
        return "Technical discussion about engineering practices and career"
    
    if "designer" in segments:
        return "Connect about design practices and creative collaboration"
    
    # Company-based opportunity
    company_segments = [s for s in segments if s.startswith("company:")]
    if company_segments:
        company = person.get("company", "")
        if company:
            return f"Network with {company} professional for industry insights"
    
    return "General networking opportunity"


__all__ = ["derive_opportunity_note"]



