"""AI content generation using Google Gemini.

This module handles generating catchy titles, descriptions, and hashtags
for YouTube shorts using the Gemini API.
"""

import json
import re
from typing import TypedDict

import google.generativeai as genai


class VideoMetadata(TypedDict):
    """Type definition for generated video metadata."""
    title: str
    description: str
    tags: list[str]


def generate_metadata(prompt: str, api_key: str) -> VideoMetadata:
    """Generate YouTube-optimized title, description, and hashtags.
    
    Uses Gemini to create engaging, algorithm-friendly metadata based
    on the video prompt.
    
    Args:
        prompt: The original creative prompt for the video.
        api_key: Google Gemini API key.
        
    Returns:
        VideoMetadata: Dictionary with title, description, and tags.
        
    Raises:
        Exception: If API call fails or response cannot be parsed.
    """
    # Configure the Gemini API
    genai.configure(api_key=api_key)
    
    # Use Gemini Pro model
    model = genai.GenerativeModel("gemini-1.5-flash")
    
    # Craft the prompt for metadata generation
    system_prompt = _build_metadata_prompt(prompt)
    
    # Generate content
    response = model.generate_content(system_prompt)
    
    # Parse the response
    return _parse_metadata_response(response.text, prompt)


def _build_metadata_prompt(video_prompt: str) -> str:
    """Build the prompt for Gemini to generate metadata.
    
    Args:
        video_prompt: The original video prompt.
        
    Returns:
        str: Formatted prompt for Gemini.
    """
    return f"""You are a YouTube Shorts expert who creates viral, algorithm-optimized content.

Based on this video concept: "{video_prompt}"

Generate engaging YouTube metadata that will maximize views and engagement. 
The content is for a short-form vertical video (YouTube Shorts).

Respond in this exact JSON format:
{{
    "title": "A catchy, click-worthy title (max 100 characters). Use power words and create curiosity.",
    "description": "An engaging description (2-3 sentences) that includes relevant keywords naturally. Add a call-to-action. End with 5-8 relevant hashtags on their own line.",
    "tags": ["tag1", "tag2", "tag3", "tag4", "tag5", "tag6", "tag7", "tag8", "tag9", "tag10"]
}}

Requirements:
- Title should be attention-grabbing but not clickbait
- Title should use emojis sparingly (0-2 max)
- Description should tell viewers what to expect
- Description must end with hashtags (e.g., #shorts #viral #trending)
- Tags should include a mix of broad and specific terms
- All content should be appropriate for all audiences
- Focus on discoverability and the YouTube algorithm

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
        
        data = json.loads(cleaned)
        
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
        # Return safe fallback values if parsing fails
        return VideoMetadata(
            title=f"Amazing Video: {fallback_prompt[:70]}",
            description=f"{fallback_prompt}\n\nLike and subscribe for more! 🔥\n\n#shorts #viral #trending #fyp",
            tags=["shorts", "viral", "trending", "fyp", "mustwatch"],
        )


def generate_title_only(prompt: str, api_key: str) -> str:
    """Generate just a title for the video.
    
    Convenience function for when you only need the title.
    
    Args:
        prompt: Video concept prompt.
        api_key: Gemini API key.
        
    Returns:
        str: Generated title.
    """
    metadata = generate_metadata(prompt, api_key)
    return metadata["title"]


def generate_hashtags(prompt: str, api_key: str, count: int = 10) -> list[str]:
    """Generate hashtags for the video.
    
    Args:
        prompt: Video concept prompt.
        api_key: Gemini API key.
        count: Number of hashtags to return.
        
    Returns:
        list[str]: List of hashtags (without # prefix).
    """
    metadata = generate_metadata(prompt, api_key)
    return metadata["tags"][:count]

