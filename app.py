from __future__ import annotations

from flask import Flask, redirect, render_template, request, url_for

from logger import logger
from database import init_db
from shortener import get_or_create_short_code, list_recent_urls, resolve_code

app = Flask(__name__)

# Ensure the SQLite database and tables exist on startup.
init_db()


@app.route("/", methods=["GET", "POST"])
def index():
    short_url = None
    error = None

    if request.method == "POST":
        original_url = request.form.get("original_url", "")
        logger.debug("Received shorten request for {url}", url=original_url)
        try:
            code = get_or_create_short_code(original_url)
            logger.info(
                "Generated short code {code} for submitted URL {url}",
                code=code,
                url=original_url,
            )
            short_url = url_for("follow_code", code=code, _external=True)
        except ValueError as exc:
            error = str(exc)
            logger.warning(
                "Failed to shorten URL {url}: {error}",
                url=original_url or "<empty>",
                error=str(exc),
            )

    recent_urls = list_recent_urls()
    return render_template(
        "index.html",
        short_url=short_url,
        error=error,
        recent_urls=recent_urls,
    )


@app.route("/<code>")
def follow_code(code: str):
    original_url = resolve_code(code)
    if not original_url:
        logger.warning("No destination found for code {code}", code=code)
        return render_template(
            "404.html",
            code=code,
        ), 404
    logger.info("Redirecting code {code} to {url}", code=code, url=original_url)
    return redirect(original_url)


if __name__ == "__main__":
    app.run(debug=True)
