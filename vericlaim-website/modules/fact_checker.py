"""
Fact-Conflict & Consistency Checker Module

This module checks whether specific quantitative facts (such as numbers, monetary values,
percentages, and dates) in the user's headline actually agree with or contradict
the facts reported in matching news coverage.

Why this matters: A headline might share 90% of its words with real news articles,
but falsely exaggerate a number (e.g. claiming '$50 billion' instead of '$5 billion').
This module catches those critical discrepancies.
"""

import re
from typing import Dict, List, Any
from modules.keyword_extractor import extract_numbers_and_units, extract_dates_and_timeframes


def parse_numeric_value(token: str) -> float:
    """
    Extracts a raw numeric float value from a text string, normalizing units like million/billion.

    Input:
        token (str): String containing a number (e.g. '$5 billion', '25%', '1000').

    Output:
        float: Normalized numeric value for comparison, or -1.0 if not parseable.
    """
    clean_token = token.lower().replace(",", "").replace("$", "").strip()

    # Find the core number digits
    number_match = re.search(r'(\d+(?:\.\d+)?)', clean_token)
    if not number_match:
        return -1.0

    base_number = float(number_match.group(1))

    # Apply magnitude multiplier if present
    if "trillion" in clean_token:
        return base_number * 1_000_000_000_000
    elif "billion" in clean_token or clean_token.endswith("b"):
        return base_number * 1_000_000_000
    elif "million" in clean_token or clean_token.endswith("m"):
        return base_number * 1_000_000
    elif "thousand" in clean_token or clean_token.endswith("k"):
        return base_number * 1_000

    return base_number


def check_fact_conflicts(headline: str, articles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compares facts in the headline against facts in top matching news articles.

    Think of this like an auditor cross-checking the receipts: it verifies whether
    the exact numbers and dates cited in the claim match the independent reports.

    Input:
        headline (str): The claim submitted by the user.
        articles (List[Dict[str, Any]]): List of news articles (with similarity scores attached).

    Output:
        Dict[str, Any]: Comprehensive fact check report containing:
            - 'conflicts_found' (bool): True if contradictory numbers or dates were detected.
            - 'agreements_found' (bool): True if matching facts were confirmed in coverage.
            - 'details' (List[str]): Plain-English explanations of agreements or discrepancies.
            - 'headline_numbers' (List[str]): Numerical claims extracted from headline.
            - 'headline_dates' (List[str]): Date claims extracted from headline.
            - 'conflict_count' (int): Total number of conflicting facts detected.
            - 'agreement_count' (int): Total number of corroborating facts verified.
    """
    # Extract numbers and dates from the user headline
    headline_numbers = extract_numbers_and_units(headline)
    headline_dates = extract_dates_and_timeframes(headline)

    finding_details: List[str] = []
    has_conflicts = False
    has_agreements = False
    conflict_count = 0
    agreement_count = 0

    # If the headline contains no specific numbers or dates, there are no quantitative facts to conflict
    if not headline_numbers and not headline_dates:
        finding_details.append(
            "The headline makes qualitative claims without specific numbers or dates to cross-verify."
        )
        return {
            "conflicts_found": False,
            "agreements_found": False,
            "details": finding_details,
            "headline_numbers": [],
            "headline_dates": [],
            "conflict_count": 0,
            "agreement_count": 0
        }

    # Filter to articles that have reasonable topic similarity (similarity_score >= 0.10)
    relevant_articles = [
        article for article in articles
        if article.get("similarity_score", 0.0) >= 0.10
    ]

    if not relevant_articles:
        finding_details.append(
            "No closely matching news coverage found to cross-reference these specific facts against."
        )
        return {
            "conflicts_found": False,
            "agreements_found": False,
            "details": finding_details,
            "headline_numbers": headline_numbers,
            "headline_dates": headline_dates,
            "conflict_count": 0,
            "agreement_count": 0
        }

    # Cross-check numerical figures against top matching articles
    for headline_num_str in headline_numbers:
        headline_val = parse_numeric_value(headline_num_str)
        matched_in_any_source = False
        conflicting_in_source = False

        for article in relevant_articles[:5]:
            article_content = f"{article.get('title', '')} {article.get('text', '')}"
            article_numbers = extract_numbers_and_units(article_content)

            # Check if identical number string or equivalent parsed magnitude appears
            if headline_num_str.lower() in article_content.lower():
                matched_in_any_source = True
                agreement_count += 1
                finding_details.append(
                    f"Verified fact: '{headline_num_str}' is directly corroborated by {article.get('source', 'independent news')}."
                )
                break

            # Look for conflicting numerical figures in the same context
            for art_num_str in article_numbers:
                art_val = parse_numeric_value(art_num_str)
                # If both are valid numbers and differ significantly (greater than 15% difference)
                if headline_val > 0 and art_val > 0:
                    discrepancy_ratio = abs(headline_val - art_val) / max(headline_val, art_val)
                    if 0.15 < discrepancy_ratio < 1000:
                        conflicting_in_source = True
                        conflict_count += 1
                        finding_details.append(
                            f"Discrepancy detected: Headline claims '{headline_num_str}', but {article.get('source', 'news sources')} reported '{art_num_str}'."
                        )
                        break
            if conflicting_in_source:
                break

        if matched_in_any_source:
            has_agreements = True
        elif conflicting_in_source:
            has_conflicts = True

    # Cross-check dates and years against matching articles
    for headline_date_str in headline_dates:
        matched_date = False
        for article in relevant_articles[:5]:
            article_content = f"{article.get('title', '')} {article.get('text', '')}"
            if headline_date_str.lower() in article_content.lower():
                matched_date = True
                agreement_count += 1
                finding_details.append(
                    f"Verified timeframe: '{headline_date_str}' matches coverage in {article.get('source', 'reporting sources')}."
                )
                break

        if matched_date:
            has_agreements = True

    # If neither conflict nor exact match was triggered but relevant articles exist
    if not has_conflicts and not has_agreements:
        finding_details.append(
            "Relevant coverage found on the overall topic, though specific numerical figures could not be independently confirmed or denied."
        )

    return {
        "conflicts_found": has_conflicts,
        "agreements_found": has_agreements,
        "details": finding_details,
        "headline_numbers": headline_numbers,
        "headline_dates": headline_dates,
        "conflict_count": conflict_count,
        "agreement_count": agreement_count
    }
