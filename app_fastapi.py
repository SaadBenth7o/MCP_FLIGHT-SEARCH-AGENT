"""
✈️ Flight Search Agent - FastAPI Application
============================================
FastAPI server with beautiful HTML/CSS/JS interface.
"""

import os
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional, List
import uvicorn

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Import our agents
try:
    from gemini_agent import GeminiFlightAgent, SimpleFlightAgent, GeminiConfig
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    from gemini_agent import SimpleFlightAgent

from date_parser import get_current_date_info
from flight_data import AIRPORTS, CITY_TO_IATA

# ============================================================================
# CONFIGURATION & VALIDATION
# ============================================================================

MODEL_NAME = "models/gemini-2.5-flash"

def validate_apis():
    """Validate that all required APIs are configured."""
    errors = []
    
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        errors.append("❌ GEMINI_API_KEY is not set")
    elif not GEMINI_AVAILABLE:
        errors.append("❌ google-generativeai package not installed")
    
    amadeus_id = os.getenv("AMADEUS_CLIENT_ID", "").strip()
    amadeus_secret = os.getenv("AMADEUS_CLIENT_SECRET", "").strip()
    
    placeholder_values = [
        "VOTRE_AMADEUS_CLIENT_ID_ICI",
        "VOTRE_AMADEUS_CLIENT_SECRET_ICI",
        "YOUR_AMADEUS_CLIENT_ID_HERE",
        "YOUR_AMADEUS_CLIENT_SECRET_HERE",
        "",
    ]
    
    if not amadeus_id or amadeus_id in placeholder_values:
        errors.append("❌ AMADEUS_CLIENT_ID is not set or is a placeholder")
    
    if not amadeus_secret or amadeus_secret in placeholder_values:
        errors.append("❌ AMADEUS_CLIENT_SECRET is not set or is a placeholder")
    
    if errors:
        print("\n" + "=" * 60)
        print("❌ ERREUR: APIs non configurées")
        print("=" * 60)
        for error in errors:
            print(f"  {error}")
        print("\n" + "=" * 60)
        raise ValueError("APIs non configurées. L'application ne peut pas démarrer sans APIs réelles.")

# Validate APIs before proceeding
validate_apis()

# Initialize agents
simple_agent = SimpleFlightAgent()
gemini_agent = None

# Initialize Gemini agent
USE_GEMINI = True
try:
    gemini_config = GeminiConfig(
        api_key=os.getenv("GEMINI_API_KEY"),
        model=MODEL_NAME
    )
    gemini_agent = GeminiFlightAgent(config=gemini_config)
    print("✅ Gemini agent initialized successfully")
except Exception as e:
    print(f"❌ Failed to initialize Gemini agent: {e}")
    raise ValueError("Cannot start application without Gemini API") from e

# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(title="Flight Search Agent", version="1.0.0")

# Templates directory
templates = Jinja2Templates(directory="templates")

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# ============================================================================
# MODELS
# ============================================================================

class ChatMessage(BaseModel):
    message: str
    history: Optional[List[dict]] = []

class ChatResponse(BaseModel):
    response: str
    success: bool = True
    error: Optional[str] = None

# ============================================================================
# ROUTES
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Serve the main HTML page."""
    date_info = get_current_date_info()
    
    # Format date without extra parenthesis
    date_info_formatted = {
        "today": date_info.get("today", ""),
        "day_name": date_info.get("day_name", "")
    }
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "date_info": date_info_formatted
    })

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(chat_message: ChatMessage):
    """Handle chat messages."""
    if not chat_message.message.strip():
        return ChatResponse(
            response="👋 Bonjour! Comment puis-je vous aider avec votre recherche de vol?",
            success=True
        )
    
    try:
        if USE_GEMINI and gemini_agent:
            response_text = gemini_agent.chat(chat_message.message)
            return ChatResponse(response=response_text, success=True)
        else:
            response_text = simple_agent.chat(chat_message.message)
            return ChatResponse(response=response_text, success=True)
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        return ChatResponse(
            response=f"❌ Erreur lors du traitement de votre demande\n\nDétails: {str(e)}",
            success=False,
            error=str(e)
        )

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "gemini_available": USE_GEMINI and gemini_agent is not None}

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("✈️  Flight Search Agent - FastAPI Server")
    print("=" * 60)
    print(f"🌐 Server starting on http://localhost:8000")
    print("=" * 60 + "\n")
    
    uvicorn.run(
        "app_fastapi:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

