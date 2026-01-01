"""CLI entrypoint for the Short Form Content Generator.

Usage:
    python -m src.cli generate
    python -m src.cli auth  # Run once to get YouTube refresh token
    python -m src.cli auth --profile gaming  # Get token for specific profile
    
Examples:
    python -m src.cli generate
    python -m src.cli generate --profile gaming
    python -m src.cli generate --skip-upload
"""

import sys
import time
from pathlib import Path
from typing import Optional

import typer

from src.config import load_config, get_youtube_credentials_info
from src.image_generator import generate_image
from src.media_generator import generate_video
from src.ai_content import generate_metadata, describe_image
from src.youtube_uploader import upload_video, upload_thumbnail, run_oauth_flow

app = typer.Typer(
    name="shortform",
    help="Generate short-form video content and upload to YouTube.",
    add_completion=False,
)


@app.command()
def generate(
    privacy: Optional[str] = typer.Option(
        None,
        "--privacy",
        "-p",
        help="Privacy status: public, private, or unlisted",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path (default: auto-generated in output dir)",
    ),
    profile: Optional[str] = typer.Option(
        None,
        "--profile",
        help="YouTube profile name to use (loads YOUTUBE_REFRESH_TOKEN_PROFILE)",
    ),
    skip_upload: bool = typer.Option(
        False,
        "--skip-upload",
        help="Generate video and metadata but don't upload to YouTube",
    ),
):
    """Generate a short-form video using Veo 3.1 and upload to YouTube.
    
    This will:
    1. Generate an image from IMAGE_PROMPT (thumbnail + first frame)
    2. Generate a video using Veo 3.1 with VIDEO_PROMPT
    3. Generate metadata using Gemini
    4. Upload to YouTube with custom thumbnail
    """
    # Load configuration
    try:
        config = load_config(profile_name=profile)
    except SystemExit:
        raise typer.Exit(1)
    
    typer.echo("=" * 60)
    typer.echo("🎬 SHORT FORM CONTENT GENERATOR")
    typer.echo("=" * 60)
    typer.echo(f"\n📝 Video Prompt: {config.video_prompt[:80]}...")
    typer.echo(f"🖼️  Image Prompt: {config.image_prompt[:80]}...")
    if profile:
        typer.echo(f"👤 YouTube Profile: {profile}")
    typer.echo("-" * 60)
    
    # Check for refresh token if uploading (only when uploads are enabled)
    if not skip_upload and config.youtube_upload_enabled and not config.youtube_refresh_token:
        error_msg = "Error: No YouTube refresh token found."
        if profile:
            error_msg += f"\nMake sure YOUTUBE_REFRESH_TOKEN_{profile.upper()} is set in .env"
        else:
            error_msg += "\nRun 'python -m src.cli auth' first."
            
        typer.echo(error_msg, err=True)
        raise typer.Exit(1)
    
    # Use provided privacy or default
    privacy_status = privacy or config.default_privacy_status
    
    # Generate timestamp for file names
    timestamp = int(time.time())
    
    # Determine output paths
    if output is None:
        video_output = config.output_dir / f"video_{timestamp}.mp4"
    else:
        video_output = output
    thumbnail_output = config.output_dir / f"thumbnail_{timestamp}.png"
    
    # Step 1: Generate image (for thumbnail and first frame)
    typer.echo("\n[1/5] Generating image with Gemini...")
    try:
        image_bytes, thumbnail_path = generate_image(
            prompt=config.image_prompt,
            api_key=config.gemini_api_key,
            output_path=thumbnail_output,
        )
        typer.echo(f"  ✅ Image generated and saved")
    except Exception as e:
        typer.echo(f"Error generating image: {e}", err=True)
        raise typer.Exit(1)
    
    # Step 2: Analyze the generated image for accurate metadata
    typer.echo("\n[2/5] Analyzing image content...")
    try:
        image_description = describe_image(
            image_bytes=image_bytes,
            api_key=config.gemini_api_key,
        )
        typer.echo(f"  ✅ Image analyzed")
    except Exception as e:
        typer.echo(f"Warning: Could not analyze image: {e}", err=True)
        image_description = None  # Fall back to prompt-only metadata
    
    # Step 3: Generate video with Veo 3.1
    typer.echo("\n[3/5] Generating video with Veo 3.1...")
    try:
        video_path = generate_video(
            prompt=config.video_prompt,
            api_key=config.gemini_api_key,
            output_path=video_output,
            first_frame_image=image_bytes,
        )
        typer.echo(f"  ✅ Video generated: {video_path}")
    except Exception as e:
        typer.echo(f"Error generating video: {e}", err=True)
        raise typer.Exit(1)
    
    # Step 4: Generate metadata with Gemini
    typer.echo("\n[4/5] Generating title and description with Gemini...")
    try:
        metadata = generate_metadata(
            video_prompt=config.video_prompt,
            api_key=config.gemini_api_key,
            image_prompt=config.image_prompt,
            image_description=image_description,
        )
        typer.echo(f"  Title: {metadata['title']}")
        typer.echo(f"  Tags: {', '.join(metadata['tags'][:5])}...")
    except Exception as e:
        typer.echo(f"Error generating metadata: {e}", err=True)
        raise typer.Exit(1)
    
    # Step 5: Upload to YouTube
    should_skip_upload = skip_upload or not config.youtube_upload_enabled
    
    if should_skip_upload:
        if not config.youtube_upload_enabled:
            typer.echo("\n[5/5] Skipping upload (YOUTUBE_UPLOAD_ENABLED=false)")
        else:
            typer.echo("\n[5/5] Skipping upload (--skip-upload flag)")
        typer.echo("\n📋 Generated Content Summary:")
        typer.echo(f"  Video: {video_path}")
        typer.echo(f"  Thumbnail: {thumbnail_path}")
        typer.echo(f"  Title: {metadata['title']}")
        typer.echo(f"  Description:\n{metadata['description']}")
        typer.echo(f"  Tags: {metadata['tags']}")
    else:
        typer.echo("\n[5/5] Uploading to YouTube...")
        try:
            # Upload video
            video_id = upload_video(
                video_path=video_path,
                title=metadata["title"],
                description=metadata["description"],
                tags=metadata["tags"],
                privacy_status=privacy_status,
                client_id=config.youtube_client_id,
                client_secret=config.youtube_client_secret,
                refresh_token=config.youtube_refresh_token,
            )
            typer.echo(f"  ✅ Video uploaded!")
            typer.echo(f"  Video URL: https://youtube.com/watch?v={video_id}")
            
            # Upload thumbnail
            if thumbnail_path and thumbnail_path.exists():
                typer.echo("  Uploading thumbnail...")
                upload_thumbnail(
                    video_id=video_id,
                    thumbnail_path=thumbnail_path,
                    client_id=config.youtube_client_id,
                    client_secret=config.youtube_client_secret,
                    refresh_token=config.youtube_refresh_token,
                )
            else:
                typer.echo(f"  ⚠️ Thumbnail not found at {thumbnail_path}, skipping thumbnail upload")
            
        except Exception as e:
            typer.echo(f"Error uploading: {e}", err=True)
            raise typer.Exit(1)
    
    typer.echo("\n" + "=" * 60)
    typer.echo("✅ Done!")
    typer.echo("=" * 60)


@app.command()
def auth(
    profile: Optional[str] = typer.Option(
        None,
        "--profile",
        help="Name to save this profile as (e.g. 'gaming' -> YOUTUBE_REFRESH_TOKEN_GAMING)",
    ),
):
    """Run OAuth flow to get YouTube refresh token.
    
    This command will open a browser window for you to authorize the app.
    You can select different Brand Accounts/Channels during the flow.
    """
    typer.echo("Starting YouTube OAuth flow...")
    typer.echo("A browser window will open for authorization.\n")
    typer.echo("TIP: If you have multiple channels, select the Brand Account you want to use when prompted by Google.\n")
    
    try:
        creds_info = get_youtube_credentials_info()
        
        if not creds_info["installed"]["client_id"]:
            typer.echo(
                "Error: YOUTUBE_CLIENT_ID not set in .env file.",
                err=True,
            )
            raise typer.Exit(1)
        
        refresh_token = run_oauth_flow(creds_info)
        
        env_var_name = "YOUTUBE_REFRESH_TOKEN"
        if profile:
            env_var_name = f"YOUTUBE_REFRESH_TOKEN_{profile.upper()}"
        
        typer.echo("\n" + "=" * 50)
        typer.echo(f"SUCCESS! Copy this refresh token to your .env file as {env_var_name}:")
        typer.echo("=" * 50)
        typer.echo(f"\n{env_var_name}={refresh_token}")
        typer.echo("\n" + "=" * 50)
        
    except Exception as e:
        typer.echo(f"Error during OAuth flow: {e}", err=True)
        raise typer.Exit(1)


def main():
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()
