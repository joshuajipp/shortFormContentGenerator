"""Placeholder video generator module.

This module creates a simple placeholder video with text overlay.
It's designed to be easily swapped with a real video generation API 
(like Google's Veo/Vertex AI) later.
"""

import tempfile
from pathlib import Path
from typing import Union

from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, concatenate_videoclips, ColorClip, CompositeVideoClip
import numpy as np


def generate_placeholder_video(
    prompt: str,
    output_path: Union[str, Path],
    duration: int = 5,
    width: int = 1080,
    height: int = 1920,  # Portrait for shorts
    fps: int = 30,
) -> Path:
    """Generate a placeholder video with the prompt displayed as text.
    
    This is a stub implementation that creates a simple video with
    gradient background and text. Replace this function's internals
    with actual video generation API calls (e.g., Vertex AI Veo).
    
    Args:
        prompt: The creative prompt (displayed on video as placeholder).
        output_path: Where to save the generated video.
        duration: Video duration in seconds.
        width: Video width in pixels.
        height: Video height in pixels.
        fps: Frames per second.
        
    Returns:
        Path: The path to the generated video file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Create gradient background frame
    frame = _create_gradient_frame(width, height, prompt)
    
    # Create video clip from the frame
    clip = ImageClip(frame).set_duration(duration)
    
    # Add a subtle zoom effect for visual interest
    clip = clip.resize(lambda t: 1 + 0.02 * t)  # Slow zoom in
    
    # Ensure final size matches target
    clip = clip.resize((width, height))
    
    # Write video file
    clip.write_videofile(
        str(output_path),
        fps=fps,
        codec="libx264",
        audio=False,
        logger=None,  # Suppress moviepy output
    )
    
    clip.close()
    
    return output_path


def _create_gradient_frame(width: int, height: int, text: str) -> np.ndarray:
    """Create a frame with gradient background and centered text.
    
    Args:
        width: Frame width.
        height: Frame height.
        text: Text to display on the frame.
        
    Returns:
        numpy array representing the frame (RGB).
    """
    # Create gradient background (dark purple to dark blue)
    img = Image.new("RGB", (width, height))
    pixels = img.load()
    
    # Gradient colors
    top_color = (45, 20, 80)      # Dark purple
    bottom_color = (20, 40, 80)   # Dark blue
    
    for y in range(height):
        ratio = y / height
        r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
        g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
        b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)
        for x in range(width):
            pixels[x, y] = (r, g, b)
    
    # Add text overlay
    draw = ImageDraw.Draw(img)
    
    # Try to use a nice font, fall back to default
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 48)
    except (OSError, IOError):
        try:
            font = ImageFont.truetype("arial.ttf", 48)
        except (OSError, IOError):
            font = ImageFont.load_default()
    
    # Wrap text to fit width
    wrapped_text = _wrap_text(text, font, width - 100, draw)
    
    # Calculate text position (centered)
    bbox = draw.multiline_textbbox((0, 0), wrapped_text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    x = (width - text_width) // 2
    y = (height - text_height) // 2
    
    # Draw text with shadow for better visibility
    shadow_offset = 3
    draw.multiline_text(
        (x + shadow_offset, y + shadow_offset),
        wrapped_text,
        font=font,
        fill=(0, 0, 0, 128),
        align="center",
    )
    draw.multiline_text(
        (x, y),
        wrapped_text,
        font=font,
        fill=(255, 255, 255),
        align="center",
    )
    
    # Add "PLACEHOLDER" watermark at bottom
    try:
        small_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24)
    except (OSError, IOError):
        small_font = font
    
    watermark = "PLACEHOLDER VIDEO"
    wm_bbox = draw.textbbox((0, 0), watermark, font=small_font)
    wm_width = wm_bbox[2] - wm_bbox[0]
    draw.text(
        ((width - wm_width) // 2, height - 80),
        watermark,
        font=small_font,
        fill=(255, 255, 255, 100),
    )
    
    return np.array(img)


def _wrap_text(text: str, font, max_width: int, draw: ImageDraw.Draw) -> str:
    """Wrap text to fit within a maximum width.
    
    Args:
        text: Text to wrap.
        font: PIL font object.
        max_width: Maximum width in pixels.
        draw: ImageDraw object for measuring text.
        
    Returns:
        Wrapped text with newlines.
    """
    words = text.split()
    lines = []
    current_line = []
    
    for word in words:
        test_line = " ".join(current_line + [word])
        bbox = draw.textbbox((0, 0), test_line, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(" ".join(current_line))
            current_line = [word]
    
    if current_line:
        lines.append(" ".join(current_line))
    
    return "\n".join(lines)

