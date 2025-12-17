"""
🤖 Gemini Flight Agent
======================
Agent that uses Google Gemini API with tool calling capabilities
to search for flights and answer travel-related questions.

This module acts as a bridge between:
- The user's natural language queries
- Gemini LLM for understanding and reasoning
- Flight search tools for actual data

Architecture:
User Query → Gemini → Tool Decision → Execute Tool → Gemini → Final Response
"""

import json
import os
from datetime import datetime
from typing import Optional
from dataclasses import dataclass

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, skip

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Import our tools directly
from flight_data import search_flights, AIRPORTS, CITY_TO_IATA
from date_parser import parse_date_with_context, get_current_date_info


# ============================================================================
# CONFIGURATION
# ============================================================================

@dataclass
class GeminiConfig:
    """Configuration for Gemini API connection."""
    api_key: Optional[str] = None
    model: str = "models/gemini-2.5-flash"  # Fast and efficient model (latest stable)
    temperature: float = 0.7
    timeout: float = 30.0


# Default config - will be loaded from environment
DEFAULT_CONFIG = GeminiConfig()


# ============================================================================
# SYSTEM PROMPT
# ============================================================================

TRAVEL_AGENT_SYSTEM_PROMPT = """Tu es un assistant de voyage intelligent spécialisé dans la recherche de vols. 

📅 DATE ACTUELLE: {current_date} ({day_of_week})

🎯 TON RÔLE:
Tu aides les utilisateurs à trouver des vols entre différentes villes. Tu dois:
1. Comprendre la demande de l'utilisateur (origine, destination, date)
2. Convertir les dates relatives en dates exactes (YYYY-MM-DD)
3. Chercher les vols disponibles
4. Présenter les résultats de manière claire et attrayante

📋 RÈGLES IMPORTANTES:
- Quand l'utilisateur donne une date relative ("demain", "la semaine prochaine", "le 15 janvier"), tu DOIS la convertir en format ISO YYYY-MM-DD
- "Demain" = {tomorrow}
- "Aujourd'hui" = {current_date}
- Pour les jours de la semaine, calcule la prochaine occurrence
- NE JAMAIS inventer de vols si tu n'as pas les données
- Toujours confirmer les paramètres avant la recherche

🛫 VILLES DISPONIBLES:
Maroc: Casablanca (CMN), Marrakech (RAK), Rabat (RBA), Fès (FEZ), Tanger (TNG), Agadir (AGA)
France: Paris (CDG/ORY), Nice (NCE), Lyon (LYS), Marseille (MRS)
Espagne: Madrid (MAD), Barcelona (BCN)
Autres: Bruxelles (BRU), Amsterdam (AMS), Londres (LHR), Dubaï (DXB), Istanbul (IST), Montréal (YUL)

💬 STYLE DE RÉPONSE:
- Sois amical et professionnel
- Utilise des emojis pour rendre la réponse plus visuelle
- Présente les vols sous forme de liste claire avec:
  • Compagnie et numéro de vol
  • Horaires de départ et d'arrivée
  • Durée
  • Prix
- Propose la meilleure option et des alternatives

🔧 QUAND UTILISER LES OUTILS:
- SEARCH_FLIGHTS: Quand l'utilisateur veut chercher des vols
- Tu recevras un JSON avec les résultats que tu dois interpréter et présenter joliment

Si la question ne concerne pas les vols, réponds avec tes connaissances générales sur les voyages.
"""


# ============================================================================
# TOOLS DEFINITION (for Gemini function calling)
# ============================================================================

TOOLS = [
    {
        "name": "search_flights",
        "description": "Search for available flights between two cities on a specific date. Returns a list of flights with prices, times, and airlines.",
        "parameters": {
            "type": "object",
            "properties": {
                "origin": {
                    "type": "string",
                    "description": "Departure city name or airport code (e.g., 'Casablanca', 'CMN', 'Paris')"
                },
                "destination": {
                    "type": "string",
                    "description": "Arrival city name or airport code (e.g., 'Paris', 'CDG', 'London')"
                },
                "date": {
                    "type": "string",
                    "description": "Travel date in YYYY-MM-DD format (e.g., '2025-12-15'). Convert relative dates like 'tomorrow' to this format."
                }
            },
            "required": ["origin", "destination", "date"]
        }
    }
]


# ============================================================================
# TOOL EXECUTION
# ============================================================================

def execute_tool(tool_name: str, arguments: dict) -> dict:
    """
    Execute a tool with the given arguments.
    
    Args:
        tool_name: Name of the tool to execute
        arguments: Dictionary of arguments for the tool
        
    Returns:
        Tool execution result as dictionary
    """
    if tool_name == "search_flights":
        origin = arguments.get("origin", "")
        destination = arguments.get("destination", "")
        date = arguments.get("date", "")
        
        # Try to parse the date if it's not in ISO format
        if date and not date.count("-") == 2:
            parsed = parse_date_with_context(date)
            if parsed.get("success"):
                date = parsed["parsed_date"]
        
        return search_flights(origin, destination, date)
    
    elif tool_name == "parse_date":
        date_expression = arguments.get("date_expression", "")
        return parse_date_with_context(date_expression)
    
    elif tool_name == "get_current_date":
        return get_current_date_info()
    
    else:
        return {"error": f"Unknown tool: {tool_name}"}


# ============================================================================
# GEMINI CLIENT
# ============================================================================

class GeminiFlightAgent:
    """
    Flight search agent powered by Google Gemini API.
    """
    
    def __init__(self, config: Optional[GeminiConfig] = None):
        """Initialize the agent with optional configuration."""
        self.config = config or DEFAULT_CONFIG
        
        # Load API key from environment if not provided
        if not self.config.api_key:
            self.config.api_key = os.getenv("GEMINI_API_KEY")
        
        if not self.config.api_key:
            raise ValueError(
                "GEMINI_API_KEY not found. Please set it in your environment variables or pass it in the config.\n"
                "Get your API key from: https://makersuite.google.com/app/apikey"
            )
        
        if not GEMINI_AVAILABLE:
            raise ImportError(
                "google-generativeai package not installed. Install it with: pip install google-generativeai"
            )
        
        # Configure Gemini
        genai.configure(api_key=self.config.api_key)
        
        # Initialize model (we'll use a simplified approach without function calling for now)
        # Function calling with Gemini requires more complex setup
        self.model = genai.GenerativeModel(
            model_name=self.config.model
        )
        
        self.conversation_history = []
        
    def _get_system_prompt(self) -> str:
        """Generate the system prompt with current date information."""
        date_info = get_current_date_info()
        return TRAVEL_AGENT_SYSTEM_PROMPT.format(
            current_date=date_info["today"],
            day_of_week=date_info["day_of_week"],
            tomorrow=date_info["tomorrow"]
        )
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
    
    def chat(self, user_message: str) -> str:
        """
        Process a user message and return the agent's response.
        
        This method uses a simplified approach:
        1. Parses the user message to extract flight parameters
        2. Calls the flight search tool directly if parameters are found
        3. Uses Gemini to format the response nicely
        4. Falls back to direct Gemini response if no flight search is needed
        
        Args:
            user_message: The user's question or request
            
        Returns:
            The agent's response as a string
        """
        try:
            # Try to extract flight search parameters from the message
            # This is a simplified approach - in production, you'd use Gemini's function calling
            import re
            
            # Check if this looks like a flight search query
            flight_keywords = ["vol", "flight", "fly", "voyage", "travel", "aller", "go to"]
            is_flight_query = any(keyword in user_message.lower() for keyword in flight_keywords)
            
            if is_flight_query:
                # Try to extract cities and date using simple patterns
                # Then call the tool directly
                from date_parser import parse_date_with_context
                
                # Extract potential cities (simplified - Gemini would do this better)
                # For now, we'll let Gemini handle it or use the simple agent logic
                # But we'll use Gemini to format the response
                
                # Use Gemini to understand the query and format response
                system_prompt = self._get_system_prompt()
                prompt = f"""{system_prompt}

User: {user_message}

Please help the user search for flights. If you can identify:
- Origin city
- Destination city  
- Date (convert relative dates to YYYY-MM-DD format)

Then I will search for flights and you can format the results nicely.

If you cannot identify all parameters, ask the user for clarification.
"""
                
                response = self.model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=self.config.temperature
                    )
                )
                
                # Check if Gemini's response indicates it will search (but hasn't yet)
                response_text = response.text.lower()
                will_search_indicators = [
                    "je vais lancer", "je vais chercher", "je vais rechercher",
                    "lancer la recherche", "chercher des vols", "rechercher des vols",
                    "patienter", "un instant"
                ]
                
                # Check if we should try to search flights
                # For now, use the simple agent to extract parameters
                simple_agent = SimpleFlightAgent()
                origin, destination, date = simple_agent._extract_flight_params(user_message)
                
                # If Gemini says it will search OR we have parameters, actually search
                should_search = (origin and destination and date) or any(indicator in response_text for indicator in will_search_indicators)
                
                if should_search and (origin and destination and date):
                    # We have all parameters, search flights
                    tool_result = execute_tool("search_flights", {
                        "origin": origin,
                        "destination": destination,
                        "date": date
                    })
                    
                    # Use Gemini to format the results nicely
                    format_prompt = f"""The user asked: {user_message}

I found these flights:
{json.dumps(tool_result, indent=2, ensure_ascii=False)}

Please format this information in a friendly, clear way in French. Include:
- A summary of the search
- List of flights with prices, times, and airlines
- Recommendations
Use emojis to make it visually appealing."""
                    
                    formatted_response = self.model.generate_content(
                        format_prompt,
                        generation_config=genai.types.GenerationConfig(
                            temperature=self.config.temperature
                        )
                    )
                    
                    final_text = formatted_response.text
                elif should_search and not (origin and destination and date):
                    # Gemini wants to search but we're missing parameters
                    # Try to extract from the conversation history
                    full_context = " ".join(self.conversation_history[-4:] + [user_message])
                    origin, destination, date = simple_agent._extract_flight_params(full_context)
                    
                    if origin and destination and date:
                        # Now we have parameters, search
                        tool_result = execute_tool("search_flights", {
                            "origin": origin,
                            "destination": destination,
                            "date": date
                        })
                        
                        format_prompt = f"""The user asked: {user_message}

I found these flights:
{json.dumps(tool_result, indent=2, ensure_ascii=False)}

Please format this information in a friendly, clear way in French. Include:
- A summary of the search
- List of flights with prices, times, and airlines
- Recommendations
Use emojis to make it visually appealing."""
                        
                        formatted_response = self.model.generate_content(
                            format_prompt,
                            generation_config=genai.types.GenerationConfig(
                                temperature=self.config.temperature
                            )
                        )
                        
                        final_text = formatted_response.text
                    else:
                        # Still missing parameters, use Gemini's response
                        final_text = response.text
                else:
                    # Use Gemini's response directly
                    final_text = response.text
            else:
                # Not a flight query, use Gemini directly
                system_prompt = self._get_system_prompt()
                prompt = f"""{system_prompt}

User: {user_message}

Assistant:"""
                
                response = self.model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=self.config.temperature
                    )
                )
                
                final_text = response.text
            
            # Update conversation history
            self.conversation_history.append(user_message)
            self.conversation_history.append(final_text)
            
            # Keep history manageable
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
            
            return final_text
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            return f"""❌ **Erreur lors du traitement de votre demande**

Détails: {str(e)}

Vérifiez que:
1. Votre clé API Gemini est correcte (GEMINI_API_KEY)
2. Vous avez une connexion Internet
3. Le modèle Gemini est disponible

Pour obtenir une clé API: https://makersuite.google.com/app/apikey

Détails techniques:
{error_details[:500]}"""


# ============================================================================
# SIMPLE FALLBACK AGENT (No Gemini required)
# ============================================================================

class SimpleFlightAgent:
    """
    A simpler agent that uses pattern matching instead of LLM.
    Useful for testing without Gemini API.
    """
    
    def __init__(self):
        self.date_info = get_current_date_info()
    
    def _extract_flight_params(self, message: str) -> tuple:
        """Extract origin, destination, and date from a message using patterns."""
        import re
        
        message_lower = message.lower()
        
        # Try to find cities
        origin = None
        destination = None
        
        for city, code in CITY_TO_IATA.items():
            if city in message_lower:
                if origin is None:
                    # Check if it's marked as origin
                    if any(word in message_lower.split(city)[0] for word in ["de", "from", "depuis", "départ"]):
                        origin = code
                    elif destination is None:
                        origin = code
                elif destination is None:
                    destination = code
        
        # Try to find date
        date = None
        if "demain" in message_lower or "tomorrow" in message_lower:
            date = self.date_info["tomorrow"]
        elif "aujourd'hui" in message_lower or "today" in message_lower:
            date = self.date_info["today"]
        else:
            # Try ISO format
            iso_match = re.search(r'(\d{4}-\d{2}-\d{2})', message)
            if iso_match:
                date = iso_match.group(1)
        
        return origin, destination, date
    
    def chat(self, message: str) -> str:
        """Process a message and return a response."""
        origin, destination, date = self._extract_flight_params(message)
        
        if not all([origin, destination, date]):
            missing = []
            if not origin:
                missing.append("ville de départ")
            if not destination:
                missing.append("ville d'arrivée")
            if not date:
                missing.append("date")
            
            return f"""🛫 Je comprends que vous cherchez un vol!

Pour effectuer la recherche, j'ai besoin de:
{chr(10).join(f'  ❓ {m}' for m in missing)}

Exemple: "Je veux un vol de Casablanca à Paris demain"

📅 Date actuelle: {self.date_info['today']}"""
        
        # Search flights
        result = search_flights(origin, destination, date)
        
        if not result.get("success"):
            return f"""❌ **Problème avec la recherche**

{result.get('error', 'Erreur inconnue')}

Destinations disponibles depuis votre ville:
{', '.join(result.get('available_destinations_from_origin', ['Aucune'])[:5])}"""
        
        # Format successful response
        flights = result["flights"]
        query = result["query"]
        
        response = f"""✈️ **Vols trouvés: {query['origin']} → {query['destination']}**
📅 Date: {query['date']}
💰 Prix le plus bas: {result['cheapest_price']} EUR

"""
        
        for i, flight in enumerate(flights[:5], 1):
            response += f"""**{i}. {flight['airline']} {flight['flight_number']}** {flight['airline_logo']}
   🕐 Départ: {flight['departure']['time'][11:16]} → Arrivée: {flight['arrival']['time'][11:16]}
   ⏱️ Durée: {flight['duration_formatted']}
   💶 Prix: **{flight['price']} EUR**
   💺 Places disponibles: {flight['seats_available']}

"""
        
        response += "\n💡 *Les prix peuvent varier. Réservez tôt pour les meilleurs tarifs!*"
        
        return response


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    print("🤖 Testing Gemini Flight Agent\n")
    print("=" * 50)
    
    # Test with SimpleFlightAgent first
    print("\n📌 Testing SimpleFlightAgent (no Gemini required):\n")
    simple_agent = SimpleFlightAgent()
    
    test_queries = [
        "Je veux un vol de Casablanca à Paris demain",
        "Flights from Marrakech to London",  # Missing date
        "Vol pour Bruxelles le 2025-12-20",  # Missing origin
    ]
    
    for query in test_queries:
        print(f"User: {query}")
        print(f"Agent:\n{simple_agent.chat(query)}")
        print("-" * 50)
    
    # Test with Gemini if available
    print("\n📌 Testing GeminiFlightAgent:\n")
    
    try:
        agent = GeminiFlightAgent()
        
        queries = [
            "Je veux un vol de Casablanca à Paris demain matin",
            "Quels vols sont disponibles de Marrakech à Londres pour le 20 décembre?",
        ]
        
        for query in queries:
            print(f"User: {query}")
            response = agent.chat(query)
            print(f"Agent:\n{response}")
            print("-" * 50)
    except Exception as e:
        print(f"Gemini test skipped: {e}")

