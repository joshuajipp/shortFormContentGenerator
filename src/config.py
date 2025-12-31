"""Configuration loader for the Short Form Content Generator.

Loads environment variables from .env file and validates required settings.
"""

import os
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


@dataclass
class Config:
    """Application configuration loaded from environment variables."""
    
    # Gemini API
    gemini_api_key: str
    
    # YouTube OAuth
    youtube_client_id: str
    youtube_client_secret: str
    youtube_refresh_token: Optional[str]
    
    # Optional settings
    default_privacy_status: str
    output_dir: Path


def load_config() -> Config:
    """Load and validate configuration from environment variables.
    
    Returns:
        Config: Validated configuration object.
        
    Raises:
        SystemExit: If required environment variables are missing.
    """
    # Load .env file from project root
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(env_path)
    
    # Check for required variables
    missing = []
    
    gemini_api_key = os.getenv("GEMINI_API_KEY", "")
    if not gemini_api_key or gemini_api_key == "your_gemini_api_key_here":
        missing.append("GEMINI_API_KEY")
    
    youtube_client_id = os.getenv("YOUTUBE_CLIENT_ID", "")
    if not youtube_client_id or youtube_client_id == "your_youtube_client_id_here":
        missing.append("YOUTUBE_CLIENT_ID")
    
    youtube_client_secret = os.getenv("YOUTUBE_CLIENT_SECRET", "")
    if not youtube_client_secret or youtube_client_secret == "your_youtube_client_secret_here":
        missing.append("YOUTUBE_CLIENT_SECRET")
    
    if missing:
        print("Error: Missing required environment variables:", file=sys.stderr)
        for var in missing:
            print(f"  - {var}", file=sys.stderr)
        print("\nPlease copy .env.example to .env and fill in your values.", file=sys.stderr)
        sys.exit(1)
    
    # Optional variables with defaults
    youtube_refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN") or None
    default_privacy_status = os.getenv("DEFAULT_PRIVACY_STATUS", "unlisted")
    output_dir = Path(os.getenv("OUTPUT_DIR", "./output"))
    
    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)
    
    return Config(
        gemini_api_key=gemini_api_key,
        youtube_client_id=youtube_client_id,
        youtube_client_secret=youtube_client_secret,
        youtube_refresh_token=youtube_refresh_token,
        default_privacy_status=default_privacy_status,
        output_dir=output_dir,
    )


def get_youtube_credentials_info() -> dict:
    """Get YouTube OAuth credentials for building the OAuth flow.
    
    Returns:
        dict: Client configuration for OAuth flow.
    """
    load_dotenv(Path(__file__).parent.parent / ".env")
    
    return {
        "installed": {
            "client_id": os.getenv("YOUTUBE_CLIENT_ID", ""),
            "client_secret": os.getenv("YOUTUBE_CLIENT_SECRET", ""),
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost", "urn:ietf:wg:oauth:2.0:oob"],
        }
    }

