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
YOUTUBE_UPLOAD_SCOPE = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",  # Required for thumbnail upload
]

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


def upload_thumbnail(
    video_id: str,
    thumbnail_path: Path,
    client_id: str,
    client_secret: str,
    refresh_token: str,
) -> bool:
    """Upload a custom thumbnail for a video.
    
    Note: Custom thumbnails require the channel to be verified.
    
    Args:
        video_id: The YouTube video ID.
        thumbnail_path: Path to the thumbnail image file.
        client_id: YouTube OAuth client ID.
        client_secret: YouTube OAuth client secret.
        refresh_token: OAuth refresh token.
        
    Returns:
        bool: True if thumbnail was uploaded successfully.
        
    Raises:
        HttpError: If the upload fails.
        FileNotFoundError: If the thumbnail file doesn't exist.
    """
    thumbnail_path = Path(thumbnail_path)
    if not thumbnail_path.exists():
        raise FileNotFoundError(f"Thumbnail file not found: {thumbnail_path}")
    
    # Convert PNG to JPEG for better YouTube compatibility
    upload_path = thumbnail_path
    if thumbnail_path.suffix.lower() == ".png":
        try:
            from PIL import Image
            jpeg_path = thumbnail_path.with_suffix(".jpg")
            
            # Open PNG and convert to RGB (JPEG doesn't support alpha)
            img = Image.open(thumbnail_path)
            if img.mode in ('RGBA', 'LA', 'P'):
                # Create white background for transparency
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Save as JPEG with high quality
            img.save(jpeg_path, 'JPEG', quality=95)
            upload_path = jpeg_path
            print(f"  Converted PNG to JPEG for better compatibility")
        except ImportError:
            print(f"  Note: PIL not available, uploading PNG directly")
        except Exception as e:
            print(f"  Note: Could not convert to JPEG ({e}), uploading PNG")
    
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
    
    # Determine mime type based on file extension
    ext = upload_path.suffix.lower()
    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
    }
    mime_type = mime_types.get(ext, "image/jpeg")
    
    # Create media upload for thumbnail
    media = MediaFileUpload(
        str(upload_path),
        mimetype=mime_type,
        resumable=False,
    )
    
    try:
        # Upload the thumbnail
        response = youtube.thumbnails().set(
            videoId=video_id,
            media_body=media,
        ).execute()
        
        print(f"  ✅ Thumbnail uploaded for video {video_id}")
        if response.get('items'):
            print(f"  Thumbnail URL: {response['items'][0].get('default', {}).get('url', 'N/A')}")
        return True
        
    except HttpError as e:
        error_content = e.content.decode() if hasattr(e, 'content') else str(e)
        if e.resp.status == 403:
            print(f"  ⚠️ Thumbnail upload failed (403 Forbidden)")
            print(f"  This usually means:")
            print(f"    - Your channel is not verified for custom thumbnails")
            print(f"    - Or the video is still processing")
            print(f"  Error details: {error_content}")
        else:
            print(f"  ⚠️ Thumbnail upload failed (HTTP {e.resp.status})")
            print(f"  Error details: {error_content}")
        return False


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

