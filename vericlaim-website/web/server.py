"""
Headline Cross-Verification Web Server & REST API

This lightweight web server serves the modern frontend website and exposes a JSON
REST API for running the cross-verification pipeline directly from the browser.
It uses Python's standard library http.server, requiring zero additional dependencies.

Usage:
    python web/server.py
    (Opens on http://localhost:8000)
"""

import sys
import os
import json
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

# Add parent directory to path so modules can be imported
parent_directory = Path(__file__).resolve().parent.parent
if str(parent_directory) not in sys.path:
    sys.path.insert(0, str(parent_directory))

from dotenv import load_dotenv
load_dotenv()

# Active default 4-Provider API keys for real-time news cross-verification
DEFAULT_NEWS_API_KEY = "6b0350e2801b499cbcecbed4e47b58af"
DEFAULT_NEWSDATA_API_KEY = "pub_6ddcccb1251442399feb9d515407eb0b"
DEFAULT_GNEWS_API_KEY = "2144d15567584bbe3a36a582c25dcee3"
DEFAULT_WORLDNEWS_API_KEY = "9ef63c5d9e87447291614b690dcd1b72"

from modules.keyword_extractor import extract_keywords
from modules.news_fetcher import fetch_related_articles, get_default_dataset_path
from modules.similarity_engine import compute_similarity
from modules.fact_checker import check_fact_conflicts
from modules.scorer import compute_corroboration_score


class HeadlineCheckerAPIHandler(SimpleHTTPRequestHandler):
    """HTTP request handler providing static file serving and JSON API endpoints."""

    def __init__(self, *args, **kwargs):
        # Serve static web assets from the 'web' folder
        web_folder = Path(__file__).resolve().parent
        super().__init__(*args, directory=str(web_folder), **kwargs)

    def _send_json_response(self, data: dict, status_code: int = 200):
        """Sends a formatted JSON response with CORS headers."""
        response_bytes = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response_bytes)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(response_bytes)

    def do_OPTIONS(self):
        """Handle CORS pre-flight requests."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        """Handle GET requests for static files and data API endpoints."""
        parsed_url = urlparse(self.path)

        if parsed_url.path == "/api/health":
            self._send_json_response({
                "status": "healthy",
                "service": "Headline Cross-Verification API",
                "real_time_news_api": "active"
            })
            return

        if parsed_url.path == "/api/dataset":
            # Return list of articles from local dataset
            csv_path = get_default_dataset_path()
            if csv_path.exists():
                import pandas as pd
                dataset_df = pd.read_csv(csv_path)
                articles_list = dataset_df.to_dict(orient="records")
                self._send_json_response({"total": len(articles_list), "articles": articles_list})
            else:
                self._send_json_response({"total": 0, "articles": []})
            return

        # Default to standard static file serving (index.html, css, js)
        super().do_GET()

    def do_POST(self):
        """Handle POST requests for real-time headline verification."""
        parsed_url = urlparse(self.path)

        if parsed_url.path == "/api/verify":
            content_length = int(self.headers.get("Content-Length", 0))
            request_body = self.rfile.read(content_length).decode("utf-8")

            try:
                payload = json.loads(request_body) if request_body else {}
                headline_text = payload.get("headline", "").strip()
                
                # Use request key, or environment key, or default key
                effective_api_key = (
                    payload.get("api_key", "").strip() or
                    os.getenv("NEWS_API_KEY", "").strip() or
                    DEFAULT_NEWS_API_KEY
                )

                if not headline_text:
                    self._send_json_response({"error": "Headline text cannot be empty"}, status_code=400)
                    return

                # Execute real-time verification pipeline
                keywords_data = extract_keywords(headline_text)
                candidate_articles = fetch_related_articles(
                    keywords_data,
                    max_results=10,
                    api_key=effective_api_key
                )
                similarity_results = compute_similarity(headline_text, candidate_articles)
                fact_check_result = check_fact_conflicts(headline_text, similarity_results)
                scoring_summary = compute_corroboration_score(similarity_results, fact_check_result)

                response_payload = {
                    "headline": headline_text,
                    "score": scoring_summary.get("score", 0),
                    "category": scoring_summary.get("category", "Unverified"),
                    "explanation": scoring_summary.get("explanation", ""),
                    "distinct_sources": scoring_summary.get("distinct_sources", []),
                    "component_breakdown": scoring_summary.get("component_breakdown", {}),
                    "keywords": keywords_data,
                    "fact_check": fact_check_result,
                    "articles": similarity_results,
                    "news_api_mode": "Live Real-Time News (NewsAPI.org)" if candidate_articles and candidate_articles[0].get("source_type") == "Live NewsAPI" else "Local Dataset Fallback"
                }

                self._send_json_response(response_payload)

            except Exception as execution_error:
                self._send_json_response({"error": str(execution_error)}, status_code=500)
            return

        self.send_error(404, "Endpoint not found")


def start_server(port: int = 8000):
    """Starts the HTTP server on specified port."""
    server_address = ("", port)
    httpd = HTTPServer(server_address, HeadlineCheckerAPIHandler)
    print("=" * 70)
    print("  HEADLINE CROSS-VERIFICATION REAL-TIME WEB SERVER & REST API")
    print(f"  * Website URL: http://localhost:{port}")
    print(f"  * Live Real-Time NewsAPI: Active (Key: {DEFAULT_NEWS_API_KEY[:6]}...{DEFAULT_NEWS_API_KEY[-4:]})")
    print(f"  * API Endpoint: http://localhost:{port}/api/verify")
    print("=" * 70)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        httpd.server_close()


if __name__ == "__main__":
    port_arg = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8000
    start_server(port_arg)
