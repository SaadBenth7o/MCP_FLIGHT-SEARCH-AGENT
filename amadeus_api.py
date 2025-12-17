"""
✈️ Amadeus Flight API Integration
==================================
Real flight search using Amadeus for Developers API.

This module provides functions to search for real flights using the Amadeus API.
Amadeus offers a free tier for developers with limited requests per month.

Get your API keys from: https://developers.amadeus.com/
"""

import os
from typing import Optional, Dict, List
from datetime import datetime, timedelta

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, skip

try:
    from amadeus import Client, ResponseError
    AMADEUS_AVAILABLE = True
except ImportError:
    AMADEUS_AVAILABLE = False


# ============================================================================
# CONFIGURATION
# ============================================================================

class AmadeusConfig:
    """Configuration for Amadeus API."""
    
    def __init__(self):
        self.client_id = os.getenv("AMADEUS_CLIENT_ID")
        self.client_secret = os.getenv("AMADEUS_CLIENT_SECRET")
        self.environment = os.getenv("AMADEUS_ENVIRONMENT", "test")  # 'test' or 'production'
        
        if not self.client_id or not self.client_secret:
            raise ValueError(
                "AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET must be set in environment variables.\n"
                "Get your API keys from: https://developers.amadeus.com/my-apps"
            )
        
        # Initialize Amadeus client
        self.client = Client(
            client_id=self.client_id,
            client_secret=self.client_secret,
            hostname=self.environment  # 'test' or 'production'
        )


# ============================================================================
# AIRPORT CODE LOOKUP
# ============================================================================

def get_airport_code(city_name: str) -> Optional[str]:
    """
    Get IATA airport code from city name.
    This is a simplified lookup - in production, you'd use Amadeus Airport Search API.
    
    Args:
        city_name: City name (e.g., "Casablanca", "Paris")
        
    Returns:
        IATA code or None
    """
    # Basic mapping - you can expand this or use Amadeus Airport Search API
    city_to_iata = {
        # Morocco
        "casablanca": "CMN", "casa": "CMN",
        "marrakech": "RAK", "marrakesh": "RAK",
        "rabat": "RBA",
        "fes": "FEZ", "fès": "FEZ",
        "tanger": "TNG", "tangier": "TNG",
        "agadir": "AGA",
        # France
        "paris": "CDG", "paris cdg": "CDG", "paris orly": "ORY",
        "nice": "NCE",
        "lyon": "LYS",
        "marseille": "MRS",
        # Spain
        "madrid": "MAD",
        "barcelona": "BCN", "barcelone": "BCN",
        # Belgium
        "brussels": "BRU", "bruxelles": "BRU",
        # Netherlands
        "amsterdam": "AMS",
        # Germany
        "frankfurt": "FRA", "francfort": "FRA",
        "munich": "MUC", "munich": "MUC",
        # UK
        "london": "LHR", "londres": "LHR",
        # Italy
        "rome": "FCO", "rome": "FCO",
        "milan": "MXP", "milano": "MXP",
        # USA
        "new york": "JFK", "ny": "JFK",
        "los angeles": "LAX", "la": "LAX",
        # Canada
        "montreal": "YUL", "montréal": "YUL",
        "toronto": "YYZ",
        # UAE
        "dubai": "DXB", "dubaï": "DXB",
        # Turkey
        "istanbul": "IST",
    }
    
    city_lower = city_name.lower().strip()
    
    # Direct match
    if city_lower in city_to_iata:
        return city_to_iata[city_lower]
    
    # Partial match
    for city, code in city_to_iata.items():
        if city in city_lower or city_lower in city:
            return code
    
    # If it's already an IATA code (3 uppercase letters)
    if len(city_name) == 3 and city_name.isupper():
        return city_name
    
    return None


# ============================================================================
# FLIGHT SEARCH
# ============================================================================

def search_flights_amadeus(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: Optional[str] = None,
    adults: int = 1,
    max_results: int = 10
) -> Dict:
    """
    Search for flights using Amadeus API.
    
    Args:
        origin: Origin city name or IATA code
        destination: Destination city name or IATA code
        departure_date: Departure date in YYYY-MM-DD format
        return_date: Optional return date for round trip (YYYY-MM-DD)
        adults: Number of adult passengers (default: 1)
        max_results: Maximum number of results to return (default: 10)
        
    Returns:
        Dictionary with flight results or error
    """
    if not AMADEUS_AVAILABLE:
        return {
            "success": False,
            "error": "Amadeus SDK not installed. Install with: pip install amadeus",
            "fallback": "Using mock data instead"
        }
    
    try:
        # Initialize Amadeus client
        config = AmadeusConfig()
        client = config.client
        
        # Get airport codes
        origin_code = get_airport_code(origin)
        dest_code = get_airport_code(destination)
        
        if not origin_code:
            return {
                "success": False,
                "error": f"Could not find airport code for origin: '{origin}'",
                "suggestion": "Please provide a valid city name or IATA code (e.g., 'Casablanca' or 'CMN')"
            }
        
        if not dest_code:
            return {
                "success": False,
                "error": f"Could not find airport code for destination: '{destination}'",
                "suggestion": "Please provide a valid city name or IATA code (e.g., 'Paris' or 'CDG')"
            }
        
        # Validate date format
        try:
            datetime.strptime(departure_date, "%Y-%m-%d")
        except ValueError:
            return {
                "success": False,
                "error": f"Invalid date format: '{departure_date}'. Use YYYY-MM-DD format."
            }
        
        # Search for flights using Amadeus Flight Offers Search API
        if return_date:
            # Round trip
            response = client.shopping.flight_offers_search.get(
                originLocationCode=origin_code,
                destinationLocationCode=dest_code,
                departureDate=departure_date,
                returnDate=return_date,
                adults=adults,
                max=max_results
            )
        else:
            # One way
            response = client.shopping.flight_offers_search.get(
                originLocationCode=origin_code,
                destinationLocationCode=dest_code,
                departureDate=departure_date,
                adults=adults,
                max=max_results
            )
        
        # Parse response
        if response.status_code == 200:
            data = response.data
            
            if not data or len(data) == 0:
                return {
                    "success": False,
                    "error": f"No flights found from {origin_code} to {dest_code} on {departure_date}",
                    "origin": origin_code,
                    "destination": dest_code,
                    "date": departure_date
                }
            
            # Format flights
            flights = []
            for offer in data[:max_results]:
                flight = _parse_amadeus_offer(offer, origin_code, dest_code)
                if flight:
                    flights.append(flight)
            
            if not flights:
                return {
                    "success": False,
                    "error": "No valid flights found in the response",
                    "raw_response": str(data)[:500]  # First 500 chars for debugging
                }
            
            # Sort by price
            flights.sort(key=lambda x: x.get("price", float('inf')))
            
            return {
                "success": True,
                "query": {
                    "origin": origin,
                    "origin_code": origin_code,
                    "destination": destination,
                    "destination_code": dest_code,
                    "date": departure_date,
                    "return_date": return_date
                },
                "flights_count": len(flights),
                "flights": flights,
                "cheapest_price": flights[0]["price"] if flights else None,
                "currency": flights[0].get("currency", "EUR") if flights else "EUR",
                "source": "amadeus"
            }
        else:
            return {
                "success": False,
                "error": f"Amadeus API error: {response.status_code}",
                "details": response.body if hasattr(response, 'body') else "Unknown error"
            }
            
    except ResponseError as e:
        return {
            "success": False,
            "error": f"Amadeus API error: {e.description}",
            "code": e.code,
            "details": str(e)
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}",
            "type": type(e).__name__
        }


def _parse_amadeus_offer(offer: Dict, origin_code: str, dest_code: str) -> Optional[Dict]:
    """
    Parse an Amadeus flight offer into our standard format.
    
    Args:
        offer: Amadeus flight offer dictionary
        origin_code: Origin airport code
        dest_code: Destination airport code
        
    Returns:
        Formatted flight dictionary or None if invalid
    """
    try:
        # Extract itinerary
        itineraries = offer.get("itineraries", [])
        if not itineraries:
            return None
        
        itinerary = itineraries[0]
        segments = itinerary.get("segments", [])
        if not segments:
            return None
        
        # Get first and last segments
        first_segment = segments[0]
        last_segment = segments[-1]
        
        # Extract pricing
        price_info = offer.get("price", {})
        total_price = price_info.get("total", "0")
        currency = price_info.get("currency", "EUR")
        
        # Extract airline info
        carrier_code = first_segment.get("carrierCode", "")
        flight_number = first_segment.get("number", "")
        
        # Calculate duration
        duration = itinerary.get("duration", "")
        
        # Format times
        departure_time = first_segment.get("departure", {}).get("at", "")
        arrival_time = last_segment.get("arrival", {}).get("at", "")
        
        # Parse duration (format: "PT2H30M")
        duration_minutes = _parse_duration(duration)
        duration_formatted = _format_duration(duration_minutes)
        
        return {
            "airline": carrier_code,  # You might want to map this to airline name
            "airline_code": carrier_code,
            "airline_logo": "✈️",  # Default emoji
            "flight_number": f"{carrier_code}{flight_number}",
            "departure": {
                "airport": origin_code,
                "airport_name": origin_code,  # Could be enhanced with airport name lookup
                "city": origin_code,
                "time": departure_time
            },
            "arrival": {
                "airport": dest_code,
                "airport_name": dest_code,
                "city": dest_code,
                "time": arrival_time
            },
            "duration_minutes": duration_minutes,
            "duration_formatted": duration_formatted,
            "price": float(total_price),
            "currency": currency,
            "class": "Economy",  # Could be extracted from offer
            "seats_available": None,  # Not always available in Amadeus response
            "number_of_stops": len(segments) - 1,
            "amadeus_offer_id": offer.get("id")
        }
    except Exception as e:
        print(f"Error parsing Amadeus offer: {e}")
        return None


def _parse_duration(duration_str: str) -> int:
    """
    Parse ISO 8601 duration string (e.g., "PT2H30M") to minutes.
    
    Args:
        duration_str: ISO 8601 duration string
        
    Returns:
        Duration in minutes
    """
    if not duration_str or not duration_str.startswith("PT"):
        return 0
    
    hours = 0
    minutes = 0
    
    # Extract hours
    if "H" in duration_str:
        hours_part = duration_str.split("H")[0].replace("PT", "")
        hours = int(hours_part) if hours_part.isdigit() else 0
    
    # Extract minutes
    if "M" in duration_str:
        minutes_part = duration_str.split("M")[0].split("H")[-1]
        minutes = int(minutes_part) if minutes_part.isdigit() else 0
    
    return hours * 60 + minutes


def _format_duration(minutes: int) -> str:
    """
    Format duration in minutes to human-readable string.
    
    Args:
        minutes: Duration in minutes
        
    Returns:
        Formatted string (e.g., "2h 30min")
    """
    hours = minutes // 60
    mins = minutes % 60
    
    if hours > 0 and mins > 0:
        return f"{hours}h {mins}min"
    elif hours > 0:
        return f"{hours}h"
    else:
        return f"{mins}min"


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    print("✈️ Testing Amadeus Flight API Integration\n")
    print("=" * 50)
    
    # Test airport code lookup
    print("\n📌 Testing Airport Code Lookup:\n")
    test_cities = ["Casablanca", "Paris", "CMN", "London", "InvalidCity"]
    for city in test_cities:
        code = get_airport_code(city)
        print(f"  {city} → {code if code else 'Not found'}")
    
    # Test flight search (requires API keys)
    print("\n📌 Testing Flight Search:\n")
    print("Note: This requires AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET environment variables")
    
    try:
        result = search_flights_amadeus(
            origin="Casablanca",
            destination="Paris",
            departure_date="2025-12-15"
        )
        
        if result.get("success"):
            print(f"✅ Found {result['flights_count']} flights")
            print(f"   Cheapest: {result['cheapest_price']} {result['currency']}")
            if result['flights']:
                flight = result['flights'][0]
                print(f"   Example: {flight['airline']} {flight['flight_number']}")
                print(f"   Departure: {flight['departure']['time']}")
                print(f"   Arrival: {flight['arrival']['time']}")
                print(f"   Price: {flight['price']} {flight['currency']}")
        else:
            print(f"❌ Error: {result.get('error')}")
    except Exception as e:
        print(f"❌ Test failed: {e}")

