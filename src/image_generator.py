"""Image generation using Gemini 2.5 Flash Image.

This module generates images that serve as:
1. YouTube video thumbnails
2. First frame for Veo video generation
"""

import base64
from pathlib import Path
from typing import Optional

from google import genai
from google.genai import types


def generate_image(
    prompt: str,
    api_key: str,
    output_path: Optional[Path] = None,
    vertical: bool = True,
) -> tuple[bytes, Optional[Path]]:
    """Generate an image using Gemini 2.5 Flash Image.
    
    Args:
        prompt: The image generation prompt.
        api_key: Google Gemini API key.
        output_path: Optional path to save the image.
        vertical: If True, generate vertical 9:16 image for YouTube Shorts.
        
    Returns:
        Tuple of (image_bytes, saved_path or None).
        
    Raises:
        Exception: If image generation fails.
    """
    client = genai.Client(api_key=api_key)
    
    # Prepend aspect ratio instruction for vertical images (YouTube Shorts)
    if vertical:
        full_prompt = f"Create a vertical portrait image (9:16 aspect ratio, 1080x1920 pixels). {prompt}"
        print(f"\n🎨 Generating vertical 9:16 image...")
    else:
        full_prompt = prompt
        print(f"\n🎨 Generating image...")
    
    print(f"  Prompt: {prompt}...")
    
    # Generate image using Gemini 2.5 Flash Image (latest image generation model)
    response = client.models.generate_content(
        model="gemini-3-pro-image-preview",
        contents=full_prompt,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
        ),
    )
    
    # Extract image data from response
    image_data = None
    for part in response.candidates[0].content.parts:
        if part.inline_data and part.inline_data.mime_type.startswith("image/"):
            image_data = part.inline_data.data
            break
    
    if not image_data:
        raise Exception("No image was generated in the response")
    
    # Decode if base64 encoded
    if isinstance(image_data, str):
        image_bytes = base64.b64decode(image_data)
    else:
        image_bytes = image_data
    
    # Save to file if path provided
    saved_path = None
    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(image_bytes)
        saved_path = output_path
        print(f"  ✅ Image saved to: {saved_path}")
    
    return image_bytes, saved_path


def generate_thumbnail(
    prompt: str,
    api_key: str,
    output_dir: Path,
    filename: str = "thumbnail.png",
    vertical: bool = True,
) -> Path:
    """Generate a thumbnail image and save it.
    
    Convenience function for generating YouTube thumbnails.
    
    Args:
        prompt: The image generation prompt.
        api_key: Google Gemini API key.
        output_dir: Directory to save the thumbnail.
        filename: Name for the thumbnail file.
        vertical: If True, generate vertical 9:16 image for YouTube Shorts.
        
    Returns:
        Path to the saved thumbnail.
    """
    output_path = output_dir / filename
    _, saved_path = generate_image(prompt, api_key, output_path, vertical=vertical)
    return saved_path

