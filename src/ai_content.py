"""AI content generation using Google Gemini.

This module handles generating catchy titles, descriptions, and hashtags
for YouTube shorts using the Gemini API.
"""

import json
import re
from typing import Optional, TypedDict

from google import genai
from google.genai import types


class VideoMetadata(TypedDict):
    """Type definition for generated video metadata."""
    title: str
    description: str
    tags: list[str]


def describe_image(image_bytes: bytes, api_key: str) -> str:
    """Have Gemini describe what's actually in the generated image.
    
    This provides accurate context for metadata generation by analyzing
    the actual generated image rather than guessing from prompts.
    
    Args:
        image_bytes: The raw bytes of the generated image.
        api_key: Google Gemini API key.
        
    Returns:
        str: A detailed description of the image content.
        
    Raises:
        Exception: If image analysis fails.
    """
    client = genai.Client(api_key=api_key)
    
    print("\n🔍 Analyzing generated image with Gemini...")
    
    # Build the content with text prompt and image
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            "Describe this image in detail for a YouTube Shorts video. "
            "What's happening? Who/what is the subject? What actions are taking place? "
            "What's the mood/tone? What makes it interesting or funny? "
            "Be specific and vivid in your description.",
            types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
        ],
    )
    
    description = response.text
    
    # DEBUG: Print the image analysis
    print("=" * 60)
    print("🖼️  IMAGE ANALYSIS:")
    print("=" * 60)
    print(description)
    print("=" * 60 + "\n")
    
    return description


def generate_metadata(
    video_prompt: str,
    api_key: str,
    image_prompt: Optional[str] = None,
    image_description: Optional[str] = None,
) -> VideoMetadata:
    """Generate YouTube-optimized title, description, and hashtags.
    
    Uses Gemini to create engaging, algorithm-friendly metadata based
    on the video/image prompts and the AI-analyzed image description.
    
    Args:
        video_prompt: The prompt used for Veo video generation.
        api_key: Google Gemini API key.
        image_prompt: Optional prompt used for the thumbnail/first frame image.
        image_description: Optional AI-generated description of the actual image content.
        
    Returns:
        VideoMetadata: Dictionary with title, description, and tags.
        
    Raises:
        Exception: If API call fails or response cannot be parsed.
    """
    # Create client with API key
    client = genai.Client(api_key=api_key)
    
    # Craft the prompt for metadata generation
    system_prompt = _build_metadata_prompt(video_prompt, image_prompt, image_description)
    
    # Generate content using Gemini 2.5 Flash (latest text model)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=system_prompt,
    )
    
    # DEBUG: Print raw AI response for metadata
    print("\n" + "=" * 60)
    print("🤖 GEMINI RESPONSE (Metadata Generation):")
    print("=" * 60)
    print(response.text)
    print("=" * 60 + "\n")
    
    # Parse the response
    return _parse_metadata_response(response.text, video_prompt)


def _build_metadata_prompt(
    video_prompt: str,
    image_prompt: Optional[str] = None,
    image_description: Optional[str] = None,
) -> str:
    """Build the prompt for Gemini to generate metadata.
    
    Args:
        video_prompt: The prompt used for video generation.
        image_prompt: Optional prompt used for the thumbnail/first frame.
        image_description: Optional AI-analyzed description of the actual generated image.
        
    Returns:
        str: Formatted prompt for Gemini.
    """
    # Build context about what the video contains
    context = ""
    
    # Most important: the actual image analysis (if available)
    if image_description:
        context += f"""ACTUAL IMAGE CONTENT (AI Analysis):
{image_description}

"""
    
    # Include prompts for additional context
    context += f"""VIDEO GENERATION PROMPT: "{video_prompt}"
"""
    if image_prompt:
        context += f"""IMAGE PROMPT: "{image_prompt}"
"""
    
    return f"""You are a YouTube Shorts expert who creates viral, algorithm-optimized content.

An AI video was generated. Here's what we know about it:
{context}

Your task: Based on the ACTUAL IMAGE CONTENT description above (this is what the video really shows), generate engaging YouTube metadata that accurately describes the content and will maximize views.

The video is an 8-second short-form vertical video (YouTube Shorts) with AI-generated audio.

Respond in this exact JSON format:
{{
    "title": "A catchy, click-worthy title (max 100 characters). Describe what viewers will SEE.",
    "description": "An engaging description (2-3 sentences) that describes what happens in the video. Include relevant keywords naturally. Add a call-to-action. End with 5-8 relevant hashtags on their own line.",
    "tags": ["tag1", "tag2", "tag3", "tag4", "tag5", "tag6", "tag7", "tag8", "tag9", "tag10"]
}}

Requirements:
- Title MUST reflect the ACTUAL IMAGE CONTENT, not just the prompts
- Title should use emojis sparingly (0-2 max)
- Description should describe what viewers will actually see based on the image analysis
- Description must end with hashtags (e.g., #shorts #viral #trending #ai #aiart)
- Tags should include: content-specific terms, AI-related tags, and trending tags
- Include tags like "ai generated", "ai video", "veo" for discoverability
- All content should be appropriate for all audiences

Return ONLY the JSON, no other text."""


def _parse_metadata_response(response_text: str, fallback_prompt: str) -> VideoMetadata:
    """Parse Gemini's response into structured metadata.
    
    Args:
        response_text: Raw response from Gemini.
        fallback_prompt: Original prompt to use for fallback values.
        
    Returns:
        VideoMetadata: Parsed metadata dictionary.
    """
    # Try to extract JSON from the response
    try:
        # Remove markdown code blocks if present
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            # Remove opening fence
            cleaned = re.sub(r"^```(?:json)?\n?", "", cleaned)
            # Remove closing fence
            cleaned = re.sub(r"\n?```$", "", cleaned)
        
        # Fix newlines inside JSON string values (common issue with LLM output)
        cleaned = cleaned.strip()
        
        # Try to parse JSON, with fallback to fix common issues
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            # Try fixing unescaped newlines in string values
            # This regex finds content between quotes and escapes newlines
            fixed = re.sub(
                r'(?<=": ")([^"]*?)(?=")',
                lambda m: m.group(1).replace('\n', '\\n'),
                cleaned,
                flags=re.DOTALL
            )
            data = json.loads(fixed)
        
        # Validate and sanitize
        title = str(data.get("title", ""))[:100]
        description = str(data.get("description", ""))
        tags = data.get("tags", [])
        
        # Ensure tags is a list of strings
        if isinstance(tags, list):
            tags = [str(t) for t in tags[:15]]  # Limit to 15 tags
        else:
            tags = []
        
        # Fallback if empty
        if not title:
            title = f"Check This Out! {fallback_prompt[:50]}"
        if not description:
            description = f"{fallback_prompt}\n\n#shorts #viral"
        if not tags:
            tags = ["shorts", "viral", "trending", "fyp"]
        
        return VideoMetadata(
            title=title,
            description=description,
            tags=tags,
        )
        
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        # Print error for debugging
        print(f"  ⚠️  JSON parsing failed: {e}")
        # Return safe fallback values if parsing fails
        return VideoMetadata(
            title=f"Amazing Video: {fallback_prompt[:70]}",
            description=f"{fallback_prompt}\n\nLike and subscribe for more! 🔥\n\n#shorts #viral #trending #fyp",
            tags=["shorts", "viral", "trending", "fyp", "mustwatch"],
        )
