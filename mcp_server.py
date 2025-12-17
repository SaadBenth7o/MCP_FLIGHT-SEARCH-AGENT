"""
✈️ MCP Flight Server
====================
Model Context Protocol server exposing flight search capabilities.
This server can be used with any MCP-compatible client (Cursor, Claude Desktop, etc.)

Tools exposed:
- search_flights: Search for flights between two cities on a specific date
- parse_date: Convert natural language dates to ISO format
- get_current_date: Get the current date information

Run with: python mcp_server.py
"""

import asyncio
import json
from typing import Any
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Import our modules
from flight_data import search_flights, AIRPORTS, CITY_TO_IATA
from date_parser import parse_date_with_context, get_current_date_info

# Initialize MCP Server
app = Server("flight-search-server")


# ============================================================================
# TOOL DEFINITIONS
# ============================================================================

@app.list_tools()
async def list_tools() -> list[Tool]:
    """
    List all available tools for the MCP client.
    """
    return [
        Tool(
            name="search_flights",
            description="""Search for available flights between two cities on a specific date.
            
Use this tool when the user asks about:
- Flight availability
- Flight prices
- Travel options between cities
- Booking flights

IMPORTANT: The date MUST be in ISO format (YYYY-MM-DD). If the user gives a relative date 
like "tomorrow" or "next week", you must first convert it to a proper date using your 
knowledge of the current date, or use the parse_date tool.

Examples:
- "Find flights from Casablanca to Paris tomorrow" → use search_flights with date converted to YYYY-MM-DD
- "I want to fly from Marrakech to London on January 15" → use search_flights with date "2025-01-15"
""",
            inputSchema={
                "type": "object",
                "properties": {
                    "origin": {
                        "type": "string",
                        "description": "Departure city name or IATA airport code. Examples: 'Casablanca', 'CMN', 'Paris', 'CDG'"
                    },
                    "destination": {
                        "type": "string",
                        "description": "Arrival city name or IATA airport code. Examples: 'Paris', 'CDG', 'London', 'LHR'"
                    },
                    "date": {
                        "type": "string",
                        "description": "Travel date in ISO format YYYY-MM-DD. Example: '2025-12-15'"
                    }
                },
                "required": ["origin", "destination", "date"]
            }
        ),
        Tool(
            name="parse_date",
            description="""Convert a natural language date expression to ISO format (YYYY-MM-DD).

Use this tool BEFORE calling search_flights if the user gives a relative or natural date like:
- "demain" (tomorrow)
- "après-demain" (day after tomorrow)
- "la semaine prochaine" (next week)
- "le 15 janvier" (January 15)
- "next Monday"
- "in 3 days"

The tool will return the proper YYYY-MM-DD date based on the current date.
""",
            inputSchema={
                "type": "object",
                "properties": {
                    "date_expression": {
                        "type": "string",
                        "description": "The natural language date expression to parse. Examples: 'demain', 'next week', '15 janvier', 'in 5 days'"
                    }
                },
                "required": ["date_expression"]
            }
        ),
        Tool(
            name="get_current_date",
            description="""Get the current date and related date information.

Use this tool to:
- Know what today's date is
- Calculate relative dates accurately
- Provide context for the user about the current date

Returns today's date, tomorrow, next week, and other useful date references.
""",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="list_airports",
            description="""List available airports and cities for flight search.

Use this tool when:
- The user asks what destinations are available
- You need to verify a city/airport name
- The user is unsure about airport codes

Returns a list of supported cities and their IATA codes.
""",
            inputSchema={
                "type": "object",
                "properties": {
                    "country": {
                        "type": "string",
                        "description": "Optional: Filter airports by country. Example: 'Morocco', 'France'"
                    }
                },
                "required": []
            }
        )
    ]


# ============================================================================
# TOOL IMPLEMENTATIONS
# ============================================================================

@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """
    Handle tool calls from the MCP client.
    """
    
    if name == "search_flights":
        origin = arguments.get("origin", "")
        destination = arguments.get("destination", "")
        date = arguments.get("date", "")
        
        # Call our flight search function
        result = search_flights(origin, destination, date)
        
        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2, ensure_ascii=False)
        )]
    
    elif name == "parse_date":
        date_expression = arguments.get("date_expression", "")
        
        # Parse the date
        result = parse_date_with_context(date_expression)
        
        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2, ensure_ascii=False)
        )]
    
    elif name == "get_current_date":
        result = get_current_date_info()
        
        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2, ensure_ascii=False)
        )]
    
    elif name == "list_airports":
        country_filter = arguments.get("country", "").lower()
        
        airports_list = []
        for code, info in AIRPORTS.items():
            if not country_filter or info["country"].lower() == country_filter:
                airports_list.append({
                    "code": code,
                    "city": info["city"],
                    "country": info["country"],
                    "name": info["name"]
                })
        
        # Sort by country then city
        airports_list.sort(key=lambda x: (x["country"], x["city"]))
        
        result = {
            "airports_count": len(airports_list),
            "airports": airports_list
        }
        
        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2, ensure_ascii=False)
        )]
    
    else:
        return [TextContent(
            type="text",
            text=json.dumps({
                "error": f"Unknown tool: {name}",
                "available_tools": ["search_flights", "parse_date", "get_current_date", "list_airports"]
            })
        )]


# ============================================================================
# SERVER STARTUP
# ============================================================================

async def main():
    """
    Main entry point for the MCP server.
    Runs the server using stdio transport.
    """
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    print("🛫 Starting MCP Flight Server...")
    print("   Tools: search_flights, parse_date, get_current_date, list_airports")
    print("   Transport: stdio")
    print()
    asyncio.run(main())

