#!/usr/bin/env python3
"""
Twitter/X post extractor using fxtwitter API.
Fetches tweet data and outputs clean markdown.
"""

import sys
import json
import re
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path


def normalize_url(url: str) -> tuple[str, str] | None:
    """
    Extract screen_name and tweet_id from various Twitter/X URL formats.
    Returns (screen_name, tweet_id) or None if invalid.
    """
    url = url.strip().rstrip("/")
    # Remove query params and fragments
    url = re.split(r"[?#]", url)[0]

    patterns = [
        # Standard: twitter.com/user/status/id, x.com/user/status/id
        # Also: fxtwitter.com, vxtwitter.com, fixupx.com
        r"(?:https?://)?(?:www\.)?(?:twitter\.com|x\.com|fxtwitter\.com|vxtwitter\.com|fixupx\.com|nitter\.\w+)/(\w+)/status/(\d+)",
        # API format: api.fxtwitter.com/user/status/id
        r"(?:https?://)?api\.fxtwitter\.com/(\w+)/status/(\d+)",
    ]

    for pattern in patterns:
        match = re.match(pattern, url)
        if match:
            return match.group(1), match.group(2)

    return None


def fetch_tweet(screen_name: str, tweet_id: str) -> dict | None:
    """Fetch tweet data from fxtwitter API."""
    api_url = f"https://api.fxtwitter.com/{screen_name}/status/{tweet_id}"

    try:
        req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        if data.get("code") == 200 and "tweet" in data:
            return data["tweet"]
        else:
            print(f"⚠️  API error for {tweet_id}: {data.get('message', 'Unknown')}", file=sys.stderr)
            return None

    except urllib.error.HTTPError as e:
        status_messages = {
            401: "Tweet is from a protected account",
            404: "Tweet not found (may be deleted)",
            500: "Twitter API failure",
        }
        msg = status_messages.get(e.code, f"HTTP {e.code}")
        print(f"⚠️  {msg}: {screen_name}/status/{tweet_id}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"⚠️  Failed to fetch {tweet_id}: {e}", file=sys.stderr)
        return None


def format_number(n: int | None) -> str:
    """Format large numbers with K/M suffixes."""
    if n is None:
        return "N/A"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def format_date(date_str: str) -> str:
    """Convert Twitter date string to readable format."""
    try:
        dt = datetime.strptime(date_str, "%a %b %d %H:%M:%S %z %Y")
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except (ValueError, TypeError):
        return date_str or "Unknown"


def article_to_markdown(article: dict) -> str:
    """Convert an X Article's content blocks to markdown body text."""
    blocks = article.get("content", {}).get("blocks", [])
    if not blocks:
        # Fallback to preview_text if no content blocks
        preview = article.get("preview_text", "")
        return preview if preview else ""

    parts = []
    for block in blocks:
        btype = block.get("type", "unstyled")
        text = block.get("text", "")

        if not text:
            parts.append("")
            continue

        # Apply inline styles (bold, italic)
        styled_text = _apply_inline_styles(text, block.get("inlineStyleRanges", []))

        if btype == "header-one":
            parts.append(f"## {styled_text}")
        elif btype == "header-two":
            parts.append(f"### {styled_text}")
        elif btype == "header-three":
            parts.append(f"#### {styled_text}")
        elif btype == "blockquote":
            for line in styled_text.split("\n"):
                parts.append(f"> {line}")
        elif btype == "unordered-list-item":
            parts.append(f"- {styled_text}")
        elif btype == "ordered-list-item":
            parts.append(f"1. {styled_text}")
        else:
            # unstyled = regular paragraph
            parts.append(styled_text)

        # Add blank line after headers and paragraphs (not list items)
        if btype not in ("unordered-list-item", "ordered-list-item"):
            parts.append("")

    return "\n".join(parts).strip()


def _apply_inline_styles(text: str, style_ranges: list) -> str:
    """Apply bold/italic markdown to text based on inlineStyleRanges."""
    if not style_ranges:
        return text

    # Sort by offset descending so we can insert markers without shifting indices
    sorted_ranges = sorted(style_ranges, key=lambda s: s.get("offset", 0), reverse=True)

    result = list(text)
    for style in sorted_ranges:
        offset = style.get("offset", 0)
        length = style.get("length", 0)
        stype = style.get("style", "")

        if stype == "Bold":
            marker = "**"
        elif stype == "Italic":
            marker = "*"
        else:
            continue

        end = offset + length
        if end <= len(result):
            result.insert(end, marker)
        if offset <= len(result):
            result.insert(offset, marker)

    return "".join(result)


def tweet_to_markdown(tweet: dict) -> str:
    """Convert a tweet dict to markdown string."""
    lines = []

    author = tweet.get("author", {})
    name = author.get("name", "Unknown")
    handle = author.get("screen_name", "unknown")
    date = format_date(tweet.get("created_at", ""))
    text = tweet.get("text", "").strip()
    url = tweet.get("url", "")
    article = tweet.get("article")

    # Detect content type
    is_article = article is not None and article.get("title")

    if is_article:
        # --- Article format ---
        title = article.get("title", "").strip()
        lines.append(f"## {title}")
        lines.append(f"**{name}** (@{handle}) | *{date}*")
        lines.append("")

        # Cover image
        cover = article.get("cover_media", {})
        cover_info = cover.get("media_info", {})
        cover_url = cover_info.get("original_img_url", "")
        if cover_url:
            lines.append(f"![Cover]({cover_url})")
            lines.append("")

        # Article body
        body = article_to_markdown(article)
        if body:
            lines.append(body)
            lines.append("")

    else:
        # --- Regular tweet format ---
        lines.append(f"## {name} (@{handle})")
        lines.append(f"*{date}*")
        lines.append("")

        if text:
            lines.append(text)
            lines.append("")

    # Media (applies to both articles and tweets)
    media = tweet.get("media", {})
    photos = media.get("photos", [])
    videos = media.get("videos", [])
    external = media.get("external")

    if photos or videos or external:
        lines.append("### Media")
        for i, photo in enumerate(photos, 1):
            photo_url = photo.get("url", "")
            w = photo.get("width", "?")
            h = photo.get("height", "?")
            lines.append(f"- [Image {i}]({photo_url}) ({w}x{h})")

        for i, video in enumerate(videos, 1):
            video_url = video.get("url", "")
            duration = video.get("duration", 0)
            vtype = video.get("type", "video")
            label = "GIF" if vtype == "gif" else "Video"
            dur_str = f" ({duration:.1f}s)" if duration else ""
            lines.append(f"- [{label} {i}]({video_url}){dur_str}")

        if external:
            ext_url = external.get("url", "")
            lines.append(f"- [External media]({ext_url})")

        lines.append("")

    # Quote tweet
    quote = tweet.get("quote")
    if quote:
        q_author = quote.get("author", {})
        q_name = q_author.get("name", "Unknown")
        q_handle = q_author.get("screen_name", "unknown")
        q_text = quote.get("text", "").strip()
        q_url = quote.get("url", "")

        lines.append("### Quoted Tweet")
        lines.append(f"> **{q_name}** (@{q_handle})")
        if q_text:
            for q_line in q_text.split("\n"):
                lines.append(f"> {q_line}")
        if q_url:
            lines.append(f"> [View original]({q_url})")
        lines.append("")

    # Poll
    poll = tweet.get("poll")
    if poll:
        choices = poll.get("choices", [])
        total = poll.get("total_votes", 0)
        lines.append("### Poll")
        for choice in choices:
            label = choice.get("label", "")
            count = choice.get("count", 0)
            pct = choice.get("percentage", 0)
            lines.append(f"- {label}: {pct}% ({format_number(count)} votes)")
        lines.append(f"- **Total votes**: {format_number(total)}")
        lines.append("")

    # Stats
    likes = tweet.get("likes")
    retweets = tweet.get("retweets")
    replies = tweet.get("replies")
    bookmarks = tweet.get("bookmarks")
    views = tweet.get("views")

    stats_parts = []
    if likes is not None:
        stats_parts.append(f"Likes: {format_number(likes)}")
    if retweets is not None:
        stats_parts.append(f"Retweets: {format_number(retweets)}")
    if replies is not None:
        stats_parts.append(f"Replies: {format_number(replies)}")
    if bookmarks is not None:
        stats_parts.append(f"Bookmarks: {format_number(bookmarks)}")
    if views is not None:
        stats_parts.append(f"Views: {format_number(views)}")

    if stats_parts:
        lines.append(" | ".join(stats_parts))
        lines.append("")

    # Source link
    if url:
        lines.append(f"[View on X]({url})")
        lines.append("")

    return "\n".join(lines)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Extract tweets to markdown")
    parser.add_argument("urls", nargs="+", help="Twitter/X URLs to extract")
    parser.add_argument("-o", "--output", default=None, help="Output .md file path")
    args = parser.parse_args()

    results = []
    failed = []

    for url in args.urls:
        parsed = normalize_url(url)
        if not parsed:
            print(f"⚠️  Invalid URL skipped: {url}", file=sys.stderr)
            failed.append(url)
            continue

        screen_name, tweet_id = parsed
        tweet = fetch_tweet(screen_name, tweet_id)
        if tweet:
            results.append(tweet)
        else:
            failed.append(url)

    if not results:
        print("❌ No tweets could be fetched.", file=sys.stderr)
        sys.exit(1)

    # Build markdown
    md_parts = []
    md_parts.append(f"# Extracted Tweets ({len(results)} tweet{'s' if len(results) != 1 else ''})")
    md_parts.append(f"*Extracted on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*")
    md_parts.append("")

    for i, tweet in enumerate(results):
        if i > 0:
            md_parts.append("---")
            md_parts.append("")
        md_parts.append(tweet_to_markdown(tweet))

    if failed:
        md_parts.append("---")
        md_parts.append("")
        md_parts.append("### ⚠️ Failed to extract")
        for f in failed:
            md_parts.append(f"- {f}")
        md_parts.append("")

    markdown = "\n".join(md_parts)

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        if len(results) == 1:
            t = results[0]
            handle = t.get("author", {}).get("screen_name", "tweet")
            tid = t.get("id", "unknown")
            output_path = Path(f"{handle}_{tid}.md")
        else:
            output_path = Path("tweets.md")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    print(f"✅ Saved {len(results)} tweet(s) to {output_path}")

    if failed:
        print(f"⚠️  {len(failed)} URL(s) failed", file=sys.stderr)


if __name__ == "__main__":
    main()
