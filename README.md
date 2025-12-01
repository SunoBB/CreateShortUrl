# Short Link URL

A minimal Flask application that converts a long URL into a short, shareable link backed by a local SQLite database.

## Features
- Normalises and validates submitted `http`/`https` URLs before shortening
- Generates deterministic base62 short codes and stores mappings in SQLite
- Redirects visitors from the short code to the original destination
- Displays the most recent shortened URLs for quick access

## Getting Started
1. Create and activate a virtual environment (recommended):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the development server:
   ```bash
   flask --app app run --reload
   ```
4. Open `http://127.0.0.1:5000` in your browser to shorten links.

The application stores data in `data/urls.db`. The directory is created on first run.

## Development Notes
- Update the CSS or templates in `templates/` to adjust the UI.
- The helper functions for encoding and persistence live in `shortener.py` and `database.py`.
- For deployment, configure a production-ready server (e.g. `gunicorn`) and move the `app.py` entry point into a package as needed.

## Secret Short Codes
- Short codes are derived from an HMAC-SHA256 digest using a secret key.
- Provide your own key via the `SHORTENER_SECRET_KEY` environment variable, or let the app create `data/secret.key` on first run.
- Back up the secret if you need to regenerate codes; a different key will produce unrelated codes.

## Logging
- Logging is handled by Loguru; configuration lives in `logger.py`.
- Logs are written to `logs/` with daily rotation and also streamed to stdout.
- Enable verbose output by exporting `DEBUG=true` before starting the app.

## Environment Configuration
- Edit `.env` to control runtime values like `DEBUG`, `FLASK_APP`, and `SHORTENER_SECRET_KEY`.
- Leave `SHORTENER_SECRET_KEY` empty to let the app generate and rotate a managed key in `data/secret.key`.
- Export additional variables as needed before launching Flask; they are loaded automatically from `.env`.
# CreateShortUrl
# CreateShortUrl
