"""CLI entrypoint for the Short Form Content Generator.

Usage:
    python -m src.cli generate "Your creative prompt here"
    python -m src.cli auth  # Run once to get YouTube refresh token
    
Examples:
    python -m src.cli generate "A cat playing piano in a cozy room"
    python -m src.cli generate "Epic sunset over mountains" --privacy public
"""

import sys
from pathlib import Path
from typing import Optional

import typer

from src.config import load_config, get_youtube_credentials_info
from src.media_generator import generate_placeholder_video
from src.ai_content import generate_metadata
from src.youtube_uploader import upload_video, run_oauth_flow

app = typer.Typer(
    name="shortform",
    help="Generate short-form video content and upload to YouTube.",
    add_completion=False,
)


@app.command()
def generate(
    prompt: str = typer.Argument(..., help="Creative prompt for video generation"),
    privacy: Optional[str] = typer.Option(
        None,
        "--privacy",
        "-p",
        help="Privacy status: public, private, or unlisted",
    ),
    duration: int = typer.Option(
        5,
        "--duration",
        "-d",
        help="Video duration in seconds (placeholder generator)",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path (default: auto-generated in output dir)",
    ),
    skip_upload: bool = typer.Option(
        False,
        "--skip-upload",
        help="Generate video and metadata but don't upload to YouTube",
    ),
):
    """Generate a short-form video from a prompt and upload to YouTube.
    
    This command will:
    1. Generate a placeholder video (swap with real video API later)
    2. Call Gemini to create a catchy title, description, and hashtags
    3. Upload the video to YouTube with the generated metadata
    """
    typer.echo(f"Starting generation for prompt: {prompt}")
    typer.echo("-" * 50)
    
    # Load configuration
    try:
        config = load_config()
    except SystemExit:
        raise typer.Exit(1)
    
    # Check for refresh token if uploading
    if not skip_upload and not config.youtube_refresh_token:
        typer.echo(
            "Error: No YouTube refresh token found. Run 'python -m src.cli auth' first.",
            err=True,
        )
        raise typer.Exit(1)
    
    # Use provided privacy or default
    privacy_status = privacy or config.default_privacy_status
    
    # Determine output path
    if output is None:
        import time
        timestamp = int(time.time())
        output = config.output_dir / f"video_{timestamp}.mp4"
    
    # Step 1: Generate placeholder video
    typer.echo("\n[1/3] Generating placeholder video...")
    try:
        video_path = generate_placeholder_video(
            prompt=prompt,
            output_path=output,
            duration=duration,
        )
        typer.echo(f"  Video saved to: {video_path}")
    except Exception as e:
        typer.echo(f"Error generating video: {e}", err=True)
        raise typer.Exit(1)
    
    # Step 2: Generate metadata with Gemini
    typer.echo("\n[2/3] Generating title and description with Gemini...")
    try:
        metadata = generate_metadata(
            prompt=prompt,
            api_key=config.gemini_api_key,
        )
        typer.echo(f"  Title: {metadata['title']}")
        typer.echo(f"  Tags: {', '.join(metadata['tags'][:5])}...")
    except Exception as e:
        typer.echo(f"Error generating metadata: {e}", err=True)
        raise typer.Exit(1)
    
    # Step 3: Upload to YouTube
    if skip_upload:
        typer.echo("\n[3/3] Skipping upload (--skip-upload flag)")
        typer.echo("\nGenerated metadata:")
        typer.echo(f"  Title: {metadata['title']}")
        typer.echo(f"  Description:\n{metadata['description']}")
        typer.echo(f"  Tags: {metadata['tags']}")
    else:
        typer.echo("\n[3/3] Uploading to YouTube...")
        try:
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
            typer.echo(f"  Upload successful!")
            typer.echo(f"  Video URL: https://youtube.com/watch?v={video_id}")
        except Exception as e:
            typer.echo(f"Error uploading video: {e}", err=True)
            raise typer.Exit(1)
    
    typer.echo("\n" + "-" * 50)
    typer.echo("Done!")


@app.command()
def auth():
    """Run OAuth flow to get YouTube refresh token.
    
    This command will open a browser window for you to authorize the app.
    After authorization, copy the refresh token to your .env file.
    """
    typer.echo("Starting YouTube OAuth flow...")
    typer.echo("A browser window will open for authorization.\n")
    
    try:
        creds_info = get_youtube_credentials_info()
        
        if not creds_info["installed"]["client_id"]:
            typer.echo(
                "Error: YOUTUBE_CLIENT_ID not set in .env file.",
                err=True,
            )
            raise typer.Exit(1)
        
        refresh_token = run_oauth_flow(creds_info)
        
        typer.echo("\n" + "=" * 50)
        typer.echo("SUCCESS! Copy this refresh token to your .env file:")
        typer.echo("=" * 50)
        typer.echo(f"\nYOUTUBE_REFRESH_TOKEN={refresh_token}")
        typer.echo("\n" + "=" * 50)
        
    except Exception as e:
        typer.echo(f"Error during OAuth flow: {e}", err=True)
        raise typer.Exit(1)


def main():
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()

