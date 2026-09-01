"""
Multi-Provider News Fetcher Module (NewsAPI, NewsData.io, GNews, WorldNewsAPI & Local Archive)

This module gathers related news coverage across 4 real-time global news APIs:
1. NewsAPI (Global news wire coverage)
2. NewsData.io (International & regional news)
3. GNews.io (Fast real-time news search)
4. WorldNewsAPI.com (Worldwide multilingual news coverage)
5. Local Verified News Dataset (Zero-dependency offline fallback)

By aggregating coverage across all 4 APIs, the system achieves genuine
multi-source cross-verification with automatic failover resilience.
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from urllib.parse import urlparse
import requests
import pandas as pd
from dotenv import load_dotenv

# Automatically load environment variables from .env file
load_dotenv()

# Active default 4 API keys
DEFAULT_NEWS_API_KEY = "6b0350e2801b499cbcecbed4e47b58af"
DEFAULT_NEWSDATA_API_KEY = "pub_6ddcccb1251442399feb9d515407eb0b"
DEFAULT_GNEWS_API_KEY = "2144d15567584bbe3a36a582c25dcee3"
DEFAULT_WORLDNEWS_API_KEY = "9ef63c5d9e87447291614b690dcd1b72"


def get_default_dataset_path() -> Path:
    """
    Locates the default news dataset CSV file relative to this module's directory.

    Output:
        Path: The absolute file path to data/news_dataset.csv.
    """
    current_module_directory = Path(__file__).resolve().parent
    dataset_file_path = current_module_directory.parent / "data" / "news_dataset.csv"
    return dataset_file_path


def fetch_from_news_api(
    query_string: str,
    api_key: str,
    max_results: int = 8
) -> List[Dict[str, Any]]:
    """
    Queries NewsAPI for real-time worldwide coverage.
    """
    if not query_string or not api_key:
        return []

    news_api_url = "https://newsapi.org/v2/everything"
    request_parameters = {
        "q": query_string,
        "language": "en",
        "sortBy": "relevancy",
        "pageSize": min(max_results, 10),
        "apiKey": api_key
    }
    request_headers = {
        "User-Agent": "HeadlineCrossVerificationChecker/1.0 (Python News Client)"
    }

    try:
        response = requests.get(
            news_api_url,
            params=request_parameters,
            headers=request_headers,
            timeout=6
        )
        response_data = response.json()

        if response.status_code != 200 or response_data.get("status") != "ok":
            return []

        raw_articles = response_data.get("articles", [])
        standardized_articles = []

        for item in raw_articles:
            article_title = item.get("title", "")
            if not article_title or "[Removed]" in article_title:
                continue

            article_source_dict = item.get("source", {})
            article_source_name = article_source_dict.get("name", "NewsAPI Source") if isinstance(article_source_dict, dict) else "NewsAPI Source"
            article_description = item.get("description", "") or ""
            article_content = item.get("content", "") or ""
            article_url = item.get("url", "")
            published_timestamp = item.get("publishedAt", "")

            full_snippet = f"{article_description} {article_content}".strip()

            standardized_articles.append({
                "title": article_title,
                "source": article_source_name,
                "url": article_url,
                "text": full_snippet if full_snippet else article_title,
                "published_at": published_timestamp,
                "source_type": "Live NewsAPI"
            })

        return standardized_articles

    except Exception:
        return []


def fetch_from_newsdata_io(
    query_string: str,
    api_key: str,
    max_results: int = 8
) -> List[Dict[str, Any]]:
    """
    Queries NewsData.io for real-time worldwide news articles.
    """
    if not query_string or not api_key:
        return []

    newsdata_url = "https://newsdata.io/api/1/news"
    search_terms = query_string.split()[:4]
    clean_query = " ".join(search_terms)

    request_parameters = {
        "apikey": api_key,
        "q": clean_query,
        "language": "en"
    }

    try:
        response = requests.get(newsdata_url, params=request_parameters, timeout=6)
        response_data = response.json()

        if response.status_code != 200 or response_data.get("status") != "success":
            return []

        raw_results = response_data.get("results", [])
        standardized_articles = []

        for item in raw_results:
            article_title = item.get("title", "")
            if not article_title:
                continue

            source_id = item.get("source_id", "NewsData Source")
            source_name = source_id.capitalize() if isinstance(source_id, str) else "NewsData Source"
            
            article_description = item.get("description", "") or ""
            article_content = item.get("content", "") or ""
            article_url = item.get("link", "")
            published_timestamp = item.get("pubDate", "")

            full_snippet = f"{article_description} {article_content}".strip()

            standardized_articles.append({
                "title": article_title,
                "source": source_name,
                "url": article_url,
                "text": full_snippet if full_snippet else article_title,
                "published_at": published_timestamp,
                "source_type": "Live NewsData.io"
            })

        return standardized_articles[:max_results]

    except Exception:
        return []


def fetch_from_gnews_io(
    query_string: str,
    api_key: str,
    max_results: int = 8
) -> List[Dict[str, Any]]:
    """
    Queries GNews.io for fast real-time breaking news.
    """
    if not query_string or not api_key:
        return []

    gnews_url = "https://gnews.io/api/v4/search"
    search_terms = query_string.split()[:4]
    clean_query = " ".join(search_terms)

    request_parameters = {
        "q": clean_query,
        "token": api_key,
        "lang": "en",
        "max": min(max_results, 8)
    }

    try:
        response = requests.get(gnews_url, params=request_parameters, timeout=6)
        response_data = response.json()

        if response.status_code != 200:
            return []

        raw_articles = response_data.get("articles", [])
        standardized_articles = []

        for item in raw_articles:
            article_title = item.get("title", "")
            if not article_title:
                continue

            article_source_dict = item.get("source", {})
            article_source_name = article_source_dict.get("name", "GNews Source") if isinstance(article_source_dict, dict) else "GNews Source"
            article_description = item.get("description", "") or ""
            article_content = item.get("content", "") or ""
            article_url = item.get("url", "")
            published_timestamp = item.get("publishedAt", "")

            full_snippet = f"{article_description} {article_content}".strip()

            standardized_articles.append({
                "title": article_title,
                "source": article_source_name,
                "url": article_url,
                "text": full_snippet if full_snippet else article_title,
                "published_at": published_timestamp,
                "source_type": "Live GNews.io"
            })

        return standardized_articles

    except Exception:
        return []


def fetch_from_worldnews_api(
    query_string: str,
    api_key: str,
    max_results: int = 8
) -> List[Dict[str, Any]]:
    """
    Queries WorldNewsAPI.com for worldwide multilingual news coverage.
    """
    if not query_string or not api_key:
        return []

    worldnews_url = "https://api.worldnewsapi.com/search-news"
    search_terms = query_string.split()[:4]
    clean_query = " ".join(search_terms)

    request_parameters = {
        "text": clean_query,
        "language": "en",
        "number": min(max_results, 8),
        "api-key": api_key
    }
    request_headers = {
        "x-api-key": api_key
    }

    try:
        response = requests.get(
            worldnews_url,
            params=request_parameters,
            headers=request_headers,
            timeout=6
        )
        response_data = response.json()

        if response.status_code != 200:
            return []

        raw_articles = response_data.get("news", [])
        standardized_articles = []

        for item in raw_articles:
            article_title = item.get("title", "")
            if not article_title:
                continue

            article_url = item.get("url", "")
            # Derive clean publisher domain name from URL if source is not explicitly given
            domain_name = "WorldNews Source"
            if article_url:
                try:
                    parsed_domain = urlparse(article_url).netloc
                    domain_name = parsed_domain.replace("www.", "").capitalize()
                except Exception:
                    domain_name = "WorldNews Source"

            article_text = item.get("text", "") or ""
            article_summary = item.get("summary", "") or ""
            published_timestamp = item.get("publish_date", "")

            full_snippet = f"{article_summary} {article_text}".strip()[:300]

            standardized_articles.append({
                "title": article_title,
                "source": domain_name,
                "url": article_url,
                "text": full_snippet if full_snippet else article_title,
                "published_at": published_timestamp,
                "source_type": "Live WorldNewsAPI.com"
            })

        return standardized_articles

    except Exception:
        return []


def fetch_from_local_dataset(
    search_terms: List[str],
    dataset_path: Optional[Path] = None,
    max_results: int = 10
) -> List[Dict[str, Any]]:
    """
    Searches a local CSV archive of verified news stories when live search is unavailable.
    """
    if dataset_path is None:
        dataset_path = get_default_dataset_path()

    if not dataset_path.exists():
        return []

    try:
        news_dataframe = pd.read_csv(dataset_path)
    except Exception:
        return []

    if news_dataframe.empty or not search_terms:
        sample_rows = news_dataframe.head(max_results)
        articles = []
        for _, row in sample_rows.iterrows():
            articles.append({
                "title": str(row.get("title", "")),
                "source": str(row.get("source", "Local Archive")),
                "url": str(row.get("url", "")),
                "text": str(row.get("text", "")),
                "published_at": str(row.get("published_at", "")),
                "source_type": "Local Dataset (Offline Fallback)"
            })
        return articles

    scored_articles = []
    lower_search_terms = [term.lower() for term in search_terms if len(term) > 2]

    for _, row in news_dataframe.iterrows():
        article_title = str(row.get("title", ""))
        article_text = str(row.get("text", ""))
        combined_content = f"{article_title} {article_text}".lower()

        match_count = 0
        for term in lower_search_terms:
            if term in combined_content:
                if term in article_title.lower():
                    match_count += 3
                else:
                    match_count += 1

        if match_count > 0:
            scored_articles.append({
                "title": article_title,
                "source": str(row.get("source", "Local Archive")),
                "url": str(row.get("url", "")),
                "text": article_text,
                "published_at": str(row.get("published_at", "")),
                "source_type": "Local Dataset (Offline Fallback)",
                "_match_score": match_count
            })

    scored_articles.sort(key=lambda item: item["_match_score"], reverse=True)

    final_results = []
    for article in scored_articles[:max_results]:
        article_copy = dict(article)
        article_copy.pop("_match_score", None)
        final_results.append(article_copy)

    return final_results


def deduplicate_articles(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Removes duplicate or near-identical syndicated articles across multiple news providers.
    """
    seen_titles = set()
    unique_articles = []

    for art in articles:
        title = art.get("title", "").strip().lower()
        clean_snippet = re.sub(r'[^\w\s]', '', title)[:40]
        if clean_snippet and clean_snippet not in seen_titles:
            seen_titles.add(clean_snippet)
            unique_articles.append(art)

    return unique_articles


def fetch_related_articles(
    keywords_info: Dict[str, Any],
    max_results: int = 14,
    api_key: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Main 4-provider coordinator: queries NewsAPI, NewsData.io, GNews.io, and WorldNewsAPI.com,
    merging and deduplicating their results with fallback to the local dataset.
    """
    search_query = keywords_info.get("search_query", "")
    topic_words = keywords_info.get("topic_words", [])

    # Keys from environment or defaults
    news_api_key = api_key or os.getenv("NEWS_API_KEY", "").strip() or DEFAULT_NEWS_API_KEY
    newsdata_api_key = os.getenv("NEWSDATA_API_KEY", "").strip() or DEFAULT_NEWSDATA_API_KEY
    gnews_api_key = os.getenv("GNEWS_API_KEY", "").strip() or DEFAULT_GNEWS_API_KEY
    worldnews_api_key = os.getenv("WORLDNEWS_API_KEY", "").strip() or DEFAULT_WORLDNEWS_API_KEY

    aggregated_articles = []

    if search_query:
        # Provider 1: NewsAPI
        if news_api_key:
            aggregated_articles.extend(fetch_from_news_api(search_query, news_api_key, max_results=6))

        # Provider 2: NewsData.io
        if newsdata_api_key:
            aggregated_articles.extend(fetch_from_newsdata_io(search_query, newsdata_api_key, max_results=6))

        # Provider 3: GNews.io
        if gnews_api_key:
            aggregated_articles.extend(fetch_from_gnews_io(search_query, gnews_api_key, max_results=6))

        # Provider 4: WorldNewsAPI.com
        if worldnews_api_key:
            aggregated_articles.extend(fetch_from_worldnews_api(search_query, worldnews_api_key, max_results=6))

    # Deduplicate aggregated live articles
    unique_live_articles = deduplicate_articles(aggregated_articles)

    # Fallback to local dataset if all live providers returned zero results
    if not unique_live_articles:
        unique_live_articles = fetch_from_local_dataset(
            search_terms=topic_words,
            max_results=max_results
        )

    return unique_live_articles[:max_results]
