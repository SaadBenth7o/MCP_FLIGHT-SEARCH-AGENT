"""
📅 Date Parser Module
=====================
Intelligent date parsing for natural language expressions.
Converts expressions like "demain", "next week", "le 15 janvier" to ISO format (YYYY-MM-DD).
"""

from datetime import datetime, timedelta
from typing import Optional
import re

# Current date reference
def get_today() -> datetime:
    """Get current date."""
    return datetime.now()


# French day names
FRENCH_DAYS = {
    "lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3,
    "vendredi": 4, "samedi": 5, "dimanche": 6
}

# English day names
ENGLISH_DAYS = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6
}

# French month names
FRENCH_MONTHS = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4,
    "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
    "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12
}

# English month names
ENGLISH_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12
}

ALL_MONTHS = {**FRENCH_MONTHS, **ENGLISH_MONTHS}
ALL_DAYS = {**FRENCH_DAYS, **ENGLISH_DAYS}


def parse_relative_date(text: str) -> Optional[str]:
    """
    Parse relative date expressions in French and English.
    
    Args:
        text: Natural language date expression
        
    Returns:
        Date in YYYY-MM-DD format or None if not parseable
    """
    text = text.lower().strip()
    today = get_today()
    
    # Aujourd'hui / Today
    if text in ["aujourd'hui", "aujourdhui", "today", "ce jour"]:
        return today.strftime("%Y-%m-%d")
    
    # Demain / Tomorrow
    if text in ["demain", "tomorrow"]:
        return (today + timedelta(days=1)).strftime("%Y-%m-%d")
    
    # Après-demain / Day after tomorrow
    if text in ["après-demain", "apres-demain", "après demain", "apres demain", 
                "day after tomorrow", "the day after tomorrow"]:
        return (today + timedelta(days=2)).strftime("%Y-%m-%d")
    
    # Dans X jours / In X days
    in_days_pattern = re.match(r"(?:dans|in)\s+(\d+)\s+(?:jours?|days?)", text)
    if in_days_pattern:
        days = int(in_days_pattern.group(1))
        return (today + timedelta(days=days)).strftime("%Y-%m-%d")
    
    # La semaine prochaine / Next week
    if text in ["la semaine prochaine", "semaine prochaine", "next week"]:
        return (today + timedelta(weeks=1)).strftime("%Y-%m-%d")
    
    # Le mois prochain / Next month
    if text in ["le mois prochain", "mois prochain", "next month"]:
        next_month = today.month + 1
        year = today.year
        if next_month > 12:
            next_month = 1
            year += 1
        return datetime(year, next_month, min(today.day, 28)).strftime("%Y-%m-%d")
    
    # Dans X semaines / In X weeks
    in_weeks_pattern = re.match(r"(?:dans|in)\s+(\d+)\s+(?:semaines?|weeks?)", text)
    if in_weeks_pattern:
        weeks = int(in_weeks_pattern.group(1))
        return (today + timedelta(weeks=weeks)).strftime("%Y-%m-%d")
    
    # Ce weekend / This weekend
    if text in ["ce weekend", "ce week-end", "this weekend"]:
        days_until_saturday = (5 - today.weekday()) % 7
        if days_until_saturday == 0 and today.weekday() == 5:
            return today.strftime("%Y-%m-%d")  # Already Saturday
        return (today + timedelta(days=days_until_saturday)).strftime("%Y-%m-%d")
    
    # Prochain + jour de la semaine (ex: "prochain lundi", "next Monday")
    for day_name, day_num in ALL_DAYS.items():
        if f"prochain {day_name}" in text or f"next {day_name}" in text or text == day_name:
            days_ahead = day_num - today.weekday()
            if days_ahead <= 0:  # Target day already happened this week
                days_ahead += 7
            return (today + timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    
    # Jour spécifique sans l'année : "le 15 janvier", "15 janvier", "january 15"
    # Pattern: le? DD month or month DD
    date_month_pattern = re.match(
        r"(?:le\s+)?(\d{1,2})\s+(" + "|".join(ALL_MONTHS.keys()) + r")",
        text
    )
    if date_month_pattern:
        day = int(date_month_pattern.group(1))
        month = ALL_MONTHS[date_month_pattern.group(2)]
        year = today.year
        # If the date has passed this year, assume next year
        target_date = datetime(year, month, day)
        if target_date < today:
            year += 1
        return datetime(year, month, day).strftime("%Y-%m-%d")
    
    # English pattern: "January 15" or "Jan 15"
    month_date_pattern = re.match(
        r"(" + "|".join(ALL_MONTHS.keys()) + r")\s+(\d{1,2})",
        text
    )
    if month_date_pattern:
        month = ALL_MONTHS[month_date_pattern.group(1)]
        day = int(month_date_pattern.group(2))
        year = today.year
        target_date = datetime(year, month, day)
        if target_date < today:
            year += 1
        return datetime(year, month, day).strftime("%Y-%m-%d")
    
    # Full date with year: "15/01/2025", "2025-01-15", "15-01-2025"
    # ISO format
    iso_pattern = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if iso_pattern:
        return f"{iso_pattern.group(1)}-{int(iso_pattern.group(2)):02d}-{int(iso_pattern.group(3)):02d}"
    
    # DD/MM/YYYY or DD-MM-YYYY
    dmy_pattern = re.match(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text)
    if dmy_pattern:
        day = int(dmy_pattern.group(1))
        month = int(dmy_pattern.group(2))
        year = int(dmy_pattern.group(3))
        return f"{year}-{month:02d}-{day:02d}"
    
    # MM/DD/YYYY (American format) - less common, only if month <= 12 and day > 12
    mdy_pattern = re.match(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text)
    if mdy_pattern:
        first = int(mdy_pattern.group(1))
        second = int(mdy_pattern.group(2))
        year = int(mdy_pattern.group(3))
        if first <= 12 and second > 12:  # Likely MM/DD/YYYY
            return f"{year}-{first:02d}-{second:02d}"
    
    return None


def parse_date_with_context(text: str, context: str = "") -> dict:
    """
    Parse a date expression with context and return detailed result.
    
    Args:
        text: The date expression to parse
        context: Optional context about the expression
        
    Returns:
        Dictionary with parsed date info
    """
    today = get_today()
    parsed = parse_relative_date(text)
    
    if parsed:
        parsed_date = datetime.strptime(parsed, "%Y-%m-%d")
        days_from_today = (parsed_date - today).days
        
        return {
            "success": True,
            "original": text,
            "parsed_date": parsed,
            "day_of_week": parsed_date.strftime("%A"),
            "formatted": parsed_date.strftime("%d %B %Y"),
            "days_from_today": days_from_today,
            "is_past": days_from_today < 0,
            "is_today": days_from_today == 0,
            "is_tomorrow": days_from_today == 1
        }
    else:
        return {
            "success": False,
            "original": text,
            "error": f"Could not parse date from: '{text}'",
            "suggestion": "Please use a format like 'demain', '15 janvier', '2025-01-15', or 'next Monday'",
            "current_date": today.strftime("%Y-%m-%d")
        }


def get_current_date_info() -> dict:
    """
    Get information about the current date.
    Useful for the LLM to understand the current context.
    """
    today = get_today()
    
    return {
        "today": today.strftime("%Y-%m-%d"),
        "day_of_week": today.strftime("%A"),
        "formatted": today.strftime("%d %B %Y"),
        "tomorrow": (today + timedelta(days=1)).strftime("%Y-%m-%d"),
        "next_week": (today + timedelta(weeks=1)).strftime("%Y-%m-%d"),
        "next_month": (today.replace(month=today.month % 12 + 1) if today.month < 12 
                      else today.replace(year=today.year + 1, month=1)).strftime("%Y-%m-%d")
    }


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    print("📅 Testing Date Parser Module\n")
    print(f"Today is: {get_today().strftime('%Y-%m-%d (%A)')}\n")
    
    test_expressions = [
        "aujourd'hui",
        "today",
        "demain",
        "tomorrow",
        "après-demain",
        "dans 3 jours",
        "in 5 days",
        "la semaine prochaine",
        "next week",
        "dans 2 semaines",
        "ce weekend",
        "prochain lundi",
        "next friday",
        "15 janvier",
        "le 20 décembre",
        "january 5",
        "2025-12-25",
        "25/12/2025",
        "invalid date text"
    ]
    
    for expr in test_expressions:
        result = parse_date_with_context(expr)
        if result["success"]:
            print(f"✅ '{expr}' → {result['parsed_date']} ({result['day_of_week']})")
        else:
            print(f"❌ '{expr}' → Could not parse")

