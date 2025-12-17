"""
🛫 Flight Data Module
=====================
Flight search module that uses real Amadeus API with fallback to mock data.
This module provides flight search capabilities using the Amadeus API for real flight data.
"""

from datetime import datetime, timedelta
from typing import Optional
import random
import os

# Try to import Amadeus API
try:
    from amadeus_api import search_flights_amadeus, get_airport_code
    AMADEUS_AVAILABLE = True
except ImportError:
    AMADEUS_AVAILABLE = False
    print("⚠️  Amadeus API not available. Using mock data. Install amadeus package and set API keys to use real data.")

# ============================================================================
# AIRPORTS DATABASE
# ============================================================================

AIRPORTS = {
    # Morocco
    "CMN": {"city": "Casablanca", "country": "Morocco", "name": "Mohammed V International"},
    "RAK": {"city": "Marrakech", "country": "Morocco", "name": "Menara Airport"},
    "RBA": {"city": "Rabat", "country": "Morocco", "name": "Rabat-Salé Airport"},
    "FEZ": {"city": "Fes", "country": "Morocco", "name": "Fès-Saïss Airport"},
    "TNG": {"city": "Tangier", "country": "Morocco", "name": "Ibn Battouta Airport"},
    "AGA": {"city": "Agadir", "country": "Morocco", "name": "Al Massira Airport"},
    
    # France
    "CDG": {"city": "Paris", "country": "France", "name": "Charles de Gaulle"},
    "ORY": {"city": "Paris", "country": "France", "name": "Paris-Orly"},
    "NCE": {"city": "Nice", "country": "France", "name": "Nice Côte d'Azur"},
    "LYS": {"city": "Lyon", "country": "France", "name": "Lyon-Saint Exupéry"},
    "MRS": {"city": "Marseille", "country": "France", "name": "Marseille Provence"},
    
    # Spain
    "MAD": {"city": "Madrid", "country": "Spain", "name": "Adolfo Suárez Madrid-Barajas"},
    "BCN": {"city": "Barcelona", "country": "Spain", "name": "Josep Tarradellas Barcelona-El Prat"},
    
    # Belgium
    "BRU": {"city": "Brussels", "country": "Belgium", "name": "Brussels Airport"},
    
    # Netherlands
    "AMS": {"city": "Amsterdam", "country": "Netherlands", "name": "Schiphol Airport"},
    
    # Germany
    "FRA": {"city": "Frankfurt", "country": "Germany", "name": "Frankfurt Airport"},
    "MUC": {"city": "Munich", "country": "Germany", "name": "Munich Airport"},
    
    # UK
    "LHR": {"city": "London", "country": "UK", "name": "Heathrow Airport"},
    "LGW": {"city": "London", "country": "UK", "name": "Gatwick Airport"},
    
    # Italy
    "FCO": {"city": "Rome", "country": "Italy", "name": "Leonardo da Vinci–Fiumicino"},
    "MXP": {"city": "Milan", "country": "Italy", "name": "Milan Malpensa"},
    
    # USA
    "JFK": {"city": "New York", "country": "USA", "name": "John F. Kennedy"},
    "LAX": {"city": "Los Angeles", "country": "USA", "name": "Los Angeles International"},
    
    # Canada
    "YUL": {"city": "Montreal", "country": "Canada", "name": "Montréal-Pierre Elliott Trudeau"},
    "YYZ": {"city": "Toronto", "country": "Canada", "name": "Toronto Pearson"},
    
    # UAE
    "DXB": {"city": "Dubai", "country": "UAE", "name": "Dubai International"},
    
    # Turkey
    "IST": {"city": "Istanbul", "country": "Turkey", "name": "Istanbul Airport"},
}

# ============================================================================
# AIRLINES DATABASE
# ============================================================================

AIRLINES = {
    "AT": {"name": "Royal Air Maroc", "country": "Morocco", "logo": "🇲🇦"},
    "AF": {"name": "Air France", "country": "France", "logo": "🇫🇷"},
    "IB": {"name": "Iberia", "country": "Spain", "logo": "🇪🇸"},
    "BA": {"name": "British Airways", "country": "UK", "logo": "🇬🇧"},
    "LH": {"name": "Lufthansa", "country": "Germany", "logo": "🇩🇪"},
    "KL": {"name": "KLM", "country": "Netherlands", "logo": "🇳🇱"},
    "EK": {"name": "Emirates", "country": "UAE", "logo": "🇦🇪"},
    "TK": {"name": "Turkish Airlines", "country": "Turkey", "logo": "🇹🇷"},
    "RY": {"name": "Ryanair", "country": "Ireland", "logo": "🇮🇪"},
    "U2": {"name": "easyJet", "country": "UK", "logo": "🧡"},
    "AC": {"name": "Air Canada", "country": "Canada", "logo": "🇨🇦"},
}

# ============================================================================
# CITY NAME TO IATA CODE MAPPING
# ============================================================================

CITY_TO_IATA = {
    # French names
    "casablanca": "CMN",
    "marrakech": "RAK",
    "rabat": "RBA",
    "fes": "FEZ",
    "fès": "FEZ",
    "tanger": "TNG",
    "tangier": "TNG",
    "agadir": "AGA",
    "paris": "CDG",
    "nice": "NCE",
    "lyon": "LYS",
    "marseille": "MRS",
    "madrid": "MAD",
    "barcelone": "BCN",
    "barcelona": "BCN",
    "bruxelles": "BRU",
    "brussels": "BRU",
    "amsterdam": "AMS",
    "francfort": "FRA",
    "frankfurt": "FRA",
    "munich": "MUC",
    "londres": "LHR",
    "london": "LHR",
    "rome": "FCO",
    "milan": "MXP",
    "new york": "JFK",
    "los angeles": "LAX",
    "montreal": "YUL",
    "montréal": "YUL",
    "toronto": "YYZ",
    "dubai": "DXB",
    "dubaï": "DXB",
    "istanbul": "IST",
}

# ============================================================================
# ROUTE DATABASE (with base prices and flight times)
# ============================================================================

ROUTES = {
    # From Casablanca
    ("CMN", "CDG"): {"base_price": 180, "duration_min": 180, "airlines": ["AT", "AF"]},
    ("CMN", "ORY"): {"base_price": 160, "duration_min": 175, "airlines": ["AT", "RY"]},
    ("CMN", "MAD"): {"base_price": 120, "duration_min": 90, "airlines": ["AT", "IB", "RY"]},
    ("CMN", "BCN"): {"base_price": 130, "duration_min": 100, "airlines": ["AT", "RY", "U2"]},
    ("CMN", "BRU"): {"base_price": 200, "duration_min": 210, "airlines": ["AT", "RY"]},
    ("CMN", "AMS"): {"base_price": 220, "duration_min": 220, "airlines": ["AT", "KL"]},
    ("CMN", "FRA"): {"base_price": 240, "duration_min": 230, "airlines": ["AT", "LH"]},
    ("CMN", "LHR"): {"base_price": 250, "duration_min": 210, "airlines": ["AT", "BA"]},
    ("CMN", "FCO"): {"base_price": 200, "duration_min": 180, "airlines": ["AT"]},
    ("CMN", "DXB"): {"base_price": 450, "duration_min": 480, "airlines": ["AT", "EK"]},
    ("CMN", "IST"): {"base_price": 280, "duration_min": 300, "airlines": ["AT", "TK"]},
    ("CMN", "YUL"): {"base_price": 550, "duration_min": 540, "airlines": ["AT", "AC"]},
    ("CMN", "JFK"): {"base_price": 500, "duration_min": 510, "airlines": ["AT"]},
    
    # From Marrakech
    ("RAK", "CDG"): {"base_price": 150, "duration_min": 195, "airlines": ["AT", "AF", "RY"]},
    ("RAK", "ORY"): {"base_price": 140, "duration_min": 190, "airlines": ["AT", "U2"]},
    ("RAK", "LHR"): {"base_price": 180, "duration_min": 225, "airlines": ["AT", "BA", "RY"]},
    ("RAK", "BRU"): {"base_price": 170, "duration_min": 225, "airlines": ["RY"]},
    ("RAK", "MAD"): {"base_price": 100, "duration_min": 105, "airlines": ["IB", "RY"]},
    
    # From Rabat
    ("RBA", "CDG"): {"base_price": 190, "duration_min": 185, "airlines": ["AT", "AF"]},
    ("RBA", "BRU"): {"base_price": 210, "duration_min": 215, "airlines": ["AT"]},
    
    # From Fes
    ("FEZ", "CDG"): {"base_price": 160, "duration_min": 190, "airlines": ["AT", "RY"]},
    ("FEZ", "BCN"): {"base_price": 110, "duration_min": 110, "airlines": ["RY"]},
    
    # From Tangier
    ("TNG", "MAD"): {"base_price": 80, "duration_min": 75, "airlines": ["IB", "RY"]},
    ("TNG", "BCN"): {"base_price": 90, "duration_min": 90, "airlines": ["RY"]},
    
    # From Agadir
    ("AGA", "CDG"): {"base_price": 170, "duration_min": 210, "airlines": ["AT", "RY"]},
    ("AGA", "BRU"): {"base_price": 180, "duration_min": 240, "airlines": ["RY"]},
}

# Add reverse routes automatically
REVERSE_ROUTES = {}
for (origin, dest), data in ROUTES.items():
    REVERSE_ROUTES[(dest, origin)] = data.copy()
ROUTES.update(REVERSE_ROUTES)


def normalize_location(location: str) -> Optional[str]:
    """
    Convert a city name or IATA code to a standardized IATA code.
    
    Args:
        location: City name or IATA code (e.g., "Casablanca", "CMN", "casa")
        
    Returns:
        IATA code or None if not found
    """
    location = location.strip().upper()
    
    # Already an IATA code?
    if location in AIRPORTS:
        return location
    
    # Try lowercase city lookup
    location_lower = location.lower()
    if location_lower in CITY_TO_IATA:
        return CITY_TO_IATA[location_lower]
    
    # Fuzzy match - check if any city name contains the input
    for city, iata in CITY_TO_IATA.items():
        if location_lower in city or city in location_lower:
            return iata
    
    return None


def generate_flight_times(date: str, route_data: dict, num_flights: int = 3) -> list:
    """
    Generate realistic departure times for a given date.
    
    Args:
        date: Date in YYYY-MM-DD format
        route_data: Route information including duration
        num_flights: Number of flights to generate
        
    Returns:
        List of (departure_time, arrival_time) tuples as ISO strings
    """
    base_date = datetime.strptime(date, "%Y-%m-%d")
    duration = timedelta(minutes=route_data["duration_min"])
    
    # Common departure hours
    departure_hours = [6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 20, 21]
    selected_hours = random.sample(departure_hours, min(num_flights, len(departure_hours)))
    selected_hours.sort()
    
    times = []
    for hour in selected_hours:
        minute = random.choice([0, 15, 30, 45])
        departure = base_date.replace(hour=hour, minute=minute)
        arrival = departure + duration
        times.append((
            departure.strftime("%Y-%m-%dT%H:%M:%S"),
            arrival.strftime("%Y-%m-%dT%H:%M:%S")
        ))
    
    return times


def calculate_price(base_price: float, date: str, airline: str) -> float:
    """
    Calculate dynamic price based on date, demand, and airline.
    
    Args:
        base_price: Base route price
        date: Travel date
        airline: Airline code
        
    Returns:
        Final price in EUR
    """
    flight_date = datetime.strptime(date, "%Y-%m-%d")
    today = datetime.now()
    days_until = (flight_date - today).days
    
    # Price multipliers
    multiplier = 1.0
    
    # Last-minute booking (expensive)
    if days_until <= 3:
        multiplier *= 1.8
    elif days_until <= 7:
        multiplier *= 1.4
    elif days_until <= 14:
        multiplier *= 1.2
    elif days_until > 60:
        multiplier *= 0.85  # Early bird discount
    
    # Weekend flights more expensive
    if flight_date.weekday() >= 4:  # Friday, Saturday, Sunday
        multiplier *= 1.15
    
    # Low-cost carriers
    if airline in ["RY", "U2"]:
        multiplier *= 0.7
    # Premium carriers
    elif airline in ["EK", "BA", "LH"]:
        multiplier *= 1.3
    
    # Add some randomness
    multiplier *= random.uniform(0.95, 1.05)
    
    return round(base_price * multiplier, 2)


def search_flights(origin: str, destination: str, date: str) -> dict:
    """
    Search for flights between two locations on a given date.
    
    This function REQUIRES the Amadeus API to be configured.
    NO FALLBACK to mock data - this is a real application.
    
    Args:
        origin: Origin city or IATA code
        destination: Destination city or IATA code
        date: Date in YYYY-MM-DD format
        
    Returns:
        Dictionary containing flight results or error
        
    Raises:
        ValueError: If Amadeus API is not configured
    """
    # Check if Amadeus is available
    if not AMADEUS_AVAILABLE:
        raise ValueError(
            "❌ Amadeus SDK not installed. Install with: pip install amadeus\n"
            "This application requires REAL flight data and does not support mock data."
        )
    
    # Check if API keys are configured
    amadeus_id = os.getenv("AMADEUS_CLIENT_ID")
    amadeus_secret = os.getenv("AMADEUS_CLIENT_SECRET")
    
    if not amadeus_id or not amadeus_secret:
        raise ValueError(
            "❌ AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET must be set in environment variables.\n"
            "Get your API keys from: https://developers.amadeus.com/my-apps\n"
            "Create a .env file with your credentials or set them as environment variables.\n"
            "This application requires REAL flight data and does not support mock data."
        )
    
    # Use Amadeus API - this is the ONLY way to get flight data
    try:
        result = search_flights_amadeus(origin, destination, date)
        return result
    except Exception as e:
        # Return error instead of falling back to mock data
        return {
            "success": False,
            "error": f"Amadeus API error: {str(e)}",
            "message": "Unable to retrieve real flight data. Please check your API configuration."
        }


def _search_flights_mock(origin: str, destination: str, date: str) -> dict:
    """
    Search for flights using mock data (fallback).
    
    This is the original mock implementation kept for fallback purposes.
    """
    # Normalize locations
    origin_iata = normalize_location(origin)
    dest_iata = normalize_location(destination)
    
    # Validate origin
    if not origin_iata:
        return {
            "success": False,
            "error": f"Unknown origin: '{origin}'. Please use a valid city name or IATA code.",
            "suggestions": list(CITY_TO_IATA.keys())[:10],
            "source": "mock"
        }
    
    # Validate destination
    if not dest_iata:
        return {
            "success": False,
            "error": f"Unknown destination: '{destination}'. Please use a valid city name or IATA code.",
            "suggestions": list(CITY_TO_IATA.keys())[:10],
            "source": "mock"
        }
    
    # Check if route exists
    route_key = (origin_iata, dest_iata)
    if route_key not in ROUTES:
        return {
            "success": False,
            "error": f"No direct flights found from {AIRPORTS[origin_iata]['city']} to {AIRPORTS[dest_iata]['city']}.",
            "origin": AIRPORTS[origin_iata],
            "destination": AIRPORTS[dest_iata],
            "available_destinations_from_origin": [
                AIRPORTS[dest]["city"] 
                for (orig, dest) in ROUTES.keys() 
                if orig == origin_iata
            ][:10],
            "source": "mock"
        }
    
    # Validate date
    try:
        flight_date = datetime.strptime(date, "%Y-%m-%d")
        if flight_date.date() < datetime.now().date():
            return {
                "success": False,
                "error": f"Date {date} is in the past. Please provide a future date.",
                "source": "mock"
            }
    except ValueError:
        return {
            "success": False,
            "error": f"Invalid date format: '{date}'. Please use YYYY-MM-DD format.",
            "source": "mock"
        }
    
    # Generate flights
    route_data = ROUTES[route_key]
    flight_times = generate_flight_times(date, route_data, num_flights=random.randint(3, 6))
    
    flights = []
    for departure_time, arrival_time in flight_times:
        airline_code = random.choice(route_data["airlines"])
        airline_info = AIRLINES[airline_code]
        
        flight = {
            "airline": airline_info["name"],
            "airline_code": airline_code,
            "airline_logo": airline_info["logo"],
            "flight_number": f"{airline_code}{random.randint(100, 999)}",
            "departure": {
                "airport": origin_iata,
                "airport_name": AIRPORTS[origin_iata]["name"],
                "city": AIRPORTS[origin_iata]["city"],
                "time": departure_time
            },
            "arrival": {
                "airport": dest_iata,
                "airport_name": AIRPORTS[dest_iata]["name"],
                "city": AIRPORTS[dest_iata]["city"],
                "time": arrival_time
            },
            "duration_minutes": route_data["duration_min"],
            "duration_formatted": f"{route_data['duration_min'] // 60}h {route_data['duration_min'] % 60}min",
            "price": calculate_price(route_data["base_price"], date, airline_code),
            "currency": "EUR",
            "class": "Economy",
            "seats_available": random.randint(1, 50)
        }
        flights.append(flight)
    
    # Sort by price
    flights.sort(key=lambda x: x["price"])
    
    return {
        "success": True,
        "query": {
            "origin": AIRPORTS[origin_iata]["city"],
            "origin_code": origin_iata,
            "destination": AIRPORTS[dest_iata]["city"],
            "destination_code": dest_iata,
            "date": date
        },
        "flights_count": len(flights),
        "flights": flights,
        "cheapest_price": min(f["price"] for f in flights),
        "currency": "EUR",
        "source": "mock"
    }


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    # Test the search function
    print("🛫 Testing Flight Search Module\n")
    
    # Test 1: Valid route
    result = search_flights("Casablanca", "Paris", "2025-12-15")
    print(f"Test 1 - Casablanca → Paris:")
    print(f"  Success: {result['success']}")
    if result['success']:
        print(f"  Found {result['flights_count']} flights")
        print(f"  Cheapest: {result['cheapest_price']} EUR")
        for f in result['flights'][:2]:
            print(f"    - {f['airline']} {f['flight_number']}: {f['price']} EUR at {f['departure']['time']}")
    print()
    
    # Test 2: Unknown city
    result = search_flights("Nowhere", "Paris", "2025-12-15")
    print(f"Test 2 - Unknown origin:")
    print(f"  Success: {result['success']}")
    print(f"  Error: {result.get('error', 'N/A')}")
    print()
    
    # Test 3: No route
    result = search_flights("Agadir", "Tokyo", "2025-12-15")
    print(f"Test 3 - No direct route:")
    print(f"  Success: {result['success']}")
    print(f"  Error: {result.get('error', 'N/A')}")

