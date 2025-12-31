"""YouTube video uploader using OAuth 2.0.

This module handles authentication and uploading videos to YouTube
using the YouTube Data API v3.
"""

import http.client
import httplib2
import random
import time
from pathlib import Path
from typing import Optional

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload


# YouTube API scopes
YOUTUBE_UPLOAD_SCOPE = ["https://www.googleapis.com/auth/youtube.upload"]

# Retry configuration for resumable uploads
MAX_RETRIES = 10
RETRIABLE_EXCEPTIONS = (httplib2.HttpLib2Error, IOError, http.client.NotConnected,
                        http.client.IncompleteRead, http.client.ImproperConnectionState,
                        http.client.CannotSendRequest, http.client.CannotSendHeader,
                        http.client.ResponseNotReady, http.client.BadStatusLine)
RETRIABLE_STATUS_CODES = [500, 502, 503, 504]


def run_oauth_flow(client_config: dict) -> str:
    """Run the OAuth flow to get a refresh token.
    
    Opens a browser window for the user to authorize the app.
    
    Args:
        client_config: OAuth client configuration dictionary.
        
    Returns:
        str: The refresh token to save for future use.
    """
    flow = InstalledAppFlow.from_client_config(
        client_config,
        scopes=YOUTUBE_UPLOAD_SCOPE,
    )
    
    # Run the local server flow
    credentials = flow.run_local_server(
        port=8080,
        prompt="consent",
        access_type="offline",
    )
    
    return credentials.refresh_token


def upload_video(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    privacy_status: str,
    client_id: str,
    client_secret: str,
    refresh_token: str,
    category_id: str = "22",  # People & Blogs
    made_for_kids: bool = False,
) -> str:
    """Upload a video to YouTube.
    
    Uses the stored refresh token to authenticate without user interaction.
    
    Args:
        video_path: Path to the video file to upload.
        title: Video title.
        description: Video description.
        tags: List of tags for the video.
        privacy_status: One of 'public', 'private', or 'unlisted'.
        client_id: YouTube OAuth client ID.
        client_secret: YouTube OAuth client secret.
        refresh_token: OAuth refresh token from initial auth flow.
        category_id: YouTube category ID (default: People & Blogs).
        made_for_kids: Whether the video is made for kids.
        
    Returns:
        str: The YouTube video ID of the uploaded video.
        
    Raises:
        HttpError: If the upload fails.
        FileNotFoundError: If the video file doesn't exist.
    """
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    
    # Build credentials from refresh token
    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=YOUTUBE_UPLOAD_SCOPE,
    )
    
    # Build the YouTube API client
    youtube = build("youtube", "v3", credentials=credentials)
    
    # Prepare video metadata
    body = {
        "snippet": {
            "title": title[:100],  # YouTube title limit
            "description": description[:5000],  # YouTube description limit
            "tags": tags[:500],  # Tag limit
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": made_for_kids,
        },
    }
    
    # Create the media upload object
    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        resumable=True,
        chunksize=1024 * 1024,  # 1MB chunks
    )
    
    # Execute the upload with retry logic
    request = youtube.videos().insert(
        part=",".join(body.keys()),
        body=body,
        media_body=media,
    )
    
    return _resumable_upload(request)


def _resumable_upload(request) -> str:
    """Execute a resumable upload with retry logic.
    
    Args:
        request: The YouTube API insert request.
        
    Returns:
        str: The video ID of the uploaded video.
        
    Raises:
        HttpError: If all retries are exhausted.
    """
    response = None
    error = None
    retry = 0
    
    while response is None:
        try:
            status, response = request.next_chunk()
            if response is not None:
                if "id" in response:
                    return response["id"]
                else:
                    raise HttpError(
                        resp=None,
                        content=f"Upload failed with unexpected response: {response}",
                    )
        except HttpError as e:
            if e.resp.status in RETRIABLE_STATUS_CODES:
                error = f"A retriable HTTP error {e.resp.status} occurred:\n{e.content}"
            else:
                raise
        except RETRIABLE_EXCEPTIONS as e:
            error = f"A retriable error occurred: {e}"
        
        if error is not None:
            retry += 1
            if retry > MAX_RETRIES:
                raise HttpError(
                    resp=None,
                    content=f"Maximum retries exceeded. Last error: {error}",
                )
            
            max_sleep = 2 ** retry
            sleep_seconds = random.random() * max_sleep
            print(f"Sleeping {sleep_seconds:.1f} seconds and then retrying...")
            time.sleep(sleep_seconds)
            error = None
    
    return response.get("id", "unknown")


def get_upload_status(
    video_id: str,
    client_id: str,
    client_secret: str,
    refresh_token: str,
) -> dict:
    """Get the processing status of an uploaded video.
    
    Args:
        video_id: The YouTube video ID.
        client_id: YouTube OAuth client ID.
        client_secret: YouTube OAuth client secret.
        refresh_token: OAuth refresh token.
        
    Returns:
        dict: Video status information.
    """
    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=YOUTUBE_UPLOAD_SCOPE,
    )
    
    youtube = build("youtube", "v3", credentials=credentials)
    
    response = youtube.videos().list(
        part="status,processingDetails",
        id=video_id,
    ).execute()
    
    if response.get("items"):
        return response["items"][0]
    return {}

