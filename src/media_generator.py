"""Video generation using Veo 3.1.

This module generates videos using Google's Veo 3.1 model via the Gemini API.
Based on: https://ai.google.dev/gemini-api/docs/video
"""

import base64
import time
from pathlib import Path
from typing import Optional, Union

from google import genai
from google.genai import types


def _detect_mime_type(image_bytes: bytes) -> str:
    """Detect the MIME type of an image from its bytes."""
    # Check magic bytes for common image formats
    if image_bytes[:8] == b'\x89PNG\r\n\x1a\n':
        return "image/png"
    elif image_bytes[:2] == b'\xff\xd8':
        return "image/jpeg"
    elif image_bytes[:6] in (b'GIF87a', b'GIF89a'):
        return "image/gif"
    elif image_bytes[:4] == b'RIFF' and image_bytes[8:12] == b'WEBP':
        return "image/webp"
    else:
        # Default to PNG
        return "image/png"


def generate_video(
    prompt: str,
    api_key: str,
    output_path: Union[str, Path],
    first_frame_image: Optional[bytes] = None,
) -> Path:
    """Generate a video using Veo 3.1.
    
    Args:
        prompt: The video generation prompt.
        api_key: Google Gemini API key.
        output_path: Where to save the generated video.
        first_frame_image: Optional image bytes to use as the first frame.
        
    Returns:
        Path: The path to the generated video file.
        
    Raises:
        Exception: If video generation fails.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    client = genai.Client(api_key=api_key)
    
    print(f"\n🎬 Generating video with Veo 3.1...")
    print(f"  Prompt: {prompt[:100]}...")
    print(f"  Aspect ratio: 9:16 (vertical for YouTube Shorts)")
    
    # Config for vertical video (YouTube Shorts)
    video_config = types.GenerateVideosConfig(
        aspect_ratio="9:16",  # Vertical for YouTube Shorts
    )
    
    # Build the request based on whether we have a first frame image
    if first_frame_image:
        print("  Using provided image as first frame")
        # Detect mime type
        mime_type = _detect_mime_type(first_frame_image)
        print(f"  Image MIME type: {mime_type}")
        
        # Image-to-video generation - pass image with mime_type
        operation = client.models.generate_videos(
            model="veo-3.1-generate-preview",
            prompt=prompt,
            image=types.Image(
                image_bytes=first_frame_image,
                mime_type=mime_type,
            ),
            config=video_config,
        )
    else:
        # Text-to-video generation
        operation = client.models.generate_videos(
            model="veo-3.1-generate-preview",
            prompt=prompt,
            config=video_config,
        )
    
    # Poll the operation status until the video is ready
    # Veo can take 11 seconds to 6 minutes
    print("  ⏳ Waiting for video generation (this may take 1-6 minutes)...")
    poll_count = 0
    while not operation.done:
        poll_count += 1
        elapsed = poll_count * 10
        print(f"    Still generating... ({elapsed}s elapsed)")
        time.sleep(10)
        operation = client.operations.get(operation)
    
    # Check for errors
    if hasattr(operation, 'error') and operation.error:
        raise Exception(f"Video generation failed: {operation.error}")
    
    # Download the generated video
    print("  📥 Downloading generated video...")
    generated_video = operation.response.generated_videos[0]
    client.files.download(file=generated_video.video)
    
    # Save the video
    generated_video.video.save(str(output_path))
    print(f"  ✅ Video saved to: {output_path}")
    
    return output_path


def generate_video_text_only(
    prompt: str,
    api_key: str,
    output_path: Union[str, Path],
) -> Path:
    """Generate a video from text prompt only (no first frame image).
    
    Convenience wrapper for text-to-video generation.
    
    Args:
        prompt: The video generation prompt.
        api_key: Google Gemini API key.
        output_path: Where to save the generated video.
        
    Returns:
        Path: The path to the generated video file.
    """
    return generate_video(
        prompt=prompt,
        api_key=api_key,
        output_path=output_path,
        first_frame_image=None,
    )


def generate_video_with_image(
    prompt: str,
    api_key: str,
    output_path: Union[str, Path],
    first_frame_image: bytes,
) -> Path:
    """Generate a video using an image as the first frame.
    
    Convenience wrapper for image-to-video generation.
    
    Args:
        prompt: The video generation prompt.
        api_key: Google Gemini API key.
        output_path: Where to save the generated video.
        first_frame_image: Image bytes to use as the first frame.
        
    Returns:
        Path: The path to the generated video file.
    """
    return generate_video(
        prompt=prompt,
        api_key=api_key,
        output_path=output_path,
        first_frame_image=first_frame_image,
    )
