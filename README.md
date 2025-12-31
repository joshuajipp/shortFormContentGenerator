# Short Form Content Generator

A Python CLI application that generates short-form videos and uploads them to YouTube with AI-generated titles, descriptions, and hashtags.

## Features

- **Video Generation**: Placeholder video generator (designed to be swapped with Google Veo/Vertex AI later)
- **AI Metadata**: Uses Google Gemini to generate catchy, algorithm-optimized titles, descriptions, and hashtags
- **YouTube Upload**: Automated upload to YouTube using OAuth 2.0 refresh tokens
- **CLI Interface**: Easy-to-use command-line interface with Typer

## Setup

### 1. Create Virtual Environment and Install Dependencies

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

**Note:** Always activate the virtual environment before running commands:
```bash
source venv/bin/activate
```

### 2. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` and add:
- **GEMINI_API_KEY**: Get from [Google AI Studio](https://aistudio.google.com/app/apikey)
- **YOUTUBE_CLIENT_ID** & **YOUTUBE_CLIENT_SECRET**: Create OAuth 2.0 credentials at [Google Cloud Console](https://console.cloud.google.com/apis/credentials) (Application type: Desktop app)

### 3. Authorize YouTube Upload

Run the auth command once to get your refresh token:

```bash
python -m src.cli auth
```

This opens a browser window for authorization. After completing the flow, copy the displayed refresh token to your `.env` file:

```
YOUTUBE_REFRESH_TOKEN=your_refresh_token_here
```

## Usage

### Generate and Upload a Video

```bash
python -m src.cli generate "A cat playing piano in a cozy room"
```

### Options

```bash
# Set privacy status (public, private, unlisted)
python -m src.cli generate "Epic sunset over mountains" --privacy public

# Set video duration (for placeholder generator)
python -m src.cli generate "Cool prompt" --duration 10

# Specify output file
python -m src.cli generate "My video" --output ./my_video.mp4

# Generate without uploading
python -m src.cli generate "Test prompt" --skip-upload
```

### Get Help

```bash
python -m src.cli --help
python -m src.cli generate --help
```

## Project Structure

```
├── .env.example        # Environment variable template
├── .gitignore          # Git ignore rules
├── requirements.txt    # Python dependencies
├── README.md           # This file
└── src/
    ├── __init__.py
    ├── cli.py              # CLI entrypoint
    ├── config.py           # Configuration loader
    ├── media_generator.py  # Placeholder video generator
    ├── ai_content.py       # Gemini metadata generation
    └── youtube_uploader.py # YouTube upload logic
```

## Cron Scheduling

To run on a schedule, add a cron job. Example for daily at 9 AM:

```bash
# Edit crontab
crontab -e

# Add line (adjust paths as needed):
0 9 * * * cd /path/to/project && source venv/bin/activate && python -m src.cli generate "Daily inspiration video"
```

## Swapping the Video Generator

The placeholder video generator in `src/media_generator.py` is designed to be easily replaced. To use a real video generation API:

1. Keep the function signature: `generate_placeholder_video(prompt, output_path, duration, ...)`
2. Replace the internals with your API calls (e.g., Vertex AI Veo)
3. Return the path to the generated video file

## License

MIT
