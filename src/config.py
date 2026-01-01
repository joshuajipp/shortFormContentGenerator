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
    
    # Content generation prompts
    video_prompt: str  # Prompt for Veo video generation
    image_prompt: str  # Prompt for thumbnail/first-frame image generation
    
    # YouTube OAuth
    youtube_client_id: str
    youtube_client_secret: str
    youtube_refresh_token: Optional[str]
    youtube_upload_enabled: bool  # Feature flag to enable/disable uploads
    
    # Optional settings
    default_privacy_status: str
    output_dir: Path


def load_config(profile_name: Optional[str] = None) -> Config:
    """Load and validate configuration from environment variables.
    
    Args:
        profile_name: Optional profile name to load specific refresh token for.
                     (e.g., 'gaming' -> YOUTUBE_REFRESH_TOKEN_GAMING)
    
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
    
    video_prompt = os.getenv("VIDEO_PROMPT", "")
    if not video_prompt:
        missing.append("VIDEO_PROMPT")
    
    image_prompt = os.getenv("IMAGE_PROMPT", "")
    if not image_prompt:
        missing.append("IMAGE_PROMPT")
    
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
    
    # Get refresh token based on profile
    youtube_refresh_token = None
    
    if profile_name:
        # Try to find specific profile token first
        env_var_name = f"YOUTUBE_REFRESH_TOKEN_{profile_name.upper()}"
        youtube_refresh_token = os.getenv(env_var_name)
        if not youtube_refresh_token:
            print(f"Warning: Profile specific token {env_var_name} not found.", file=sys.stderr)
            print(f"Falling back to default YOUTUBE_REFRESH_TOKEN.", file=sys.stderr)
            youtube_refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN")
    else:
        # Default behavior
        youtube_refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN")
        
    # Optional variables with defaults
    youtube_upload_enabled = os.getenv("YOUTUBE_UPLOAD_ENABLED", "true").lower() in ("true", "1", "yes")
    default_privacy_status = os.getenv("DEFAULT_PRIVACY_STATUS", "unlisted")
    output_dir = Path(os.getenv("OUTPUT_DIR", "./output"))
    
    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)
    
    return Config(
        gemini_api_key=gemini_api_key,
        video_prompt=video_prompt,
        image_prompt=image_prompt,
        youtube_client_id=youtube_client_id,
        youtube_client_secret=youtube_client_secret,
        youtube_refresh_token=youtube_refresh_token,
        youtube_upload_enabled=youtube_upload_enabled,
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
