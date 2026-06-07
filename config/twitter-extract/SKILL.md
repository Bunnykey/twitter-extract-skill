---
name: twitter-extract
description: Extract Twitter/X post data into clean markdown files. Use this skill whenever the user shares a Twitter or X link (twitter.com, x.com, fxtwitter.com, vxtwitter.com, fixupx.com) and wants the content extracted, saved, archived, or converted to markdown. Also trigger when the user pastes tweet URLs and asks to "grab", "save", "extract", "archive", "pull", or "get" the content. Handles both regular tweets and X Articles (long-form posts). Works with single or multiple links in one request.
---

# Twitter/X Post Extraction Skill

Extract tweet content into clean, readable markdown using the fxtwitter API (no API key needed).

## Supported Content Types

The script handles two distinct content types from the fxtwitter API:

1. **Regular tweets** — Text, media (photos/videos/GIFs), polls, quote tweets
2. **X Articles** — Long-form posts with structured content (title, cover image, headers, body paragraphs with inline styles)

The script auto-detects which type a post is based on the presence of the `article` field in the API response.

## When a user shares tweet links

Run the extraction script:

```bash
python3 <skill-path>/scripts/extract.py [URLs...] --output <output-path>.md
```

The script accepts any mix of twitter.com, x.com, fxtwitter.com, vxtwitter.com, or fixupx.com URLs. It auto-normalizes them to the fxtwitter API endpoint.

Present the resulting .md file to the user.

## Optional TweetClaw source discovery

When the user asks to discover relevant X/Twitter posts before extraction, use TweetClaw through OpenClaw as the upstream source-discovery step:

```bash
openclaw plugins install npm:@xquik/tweetclaw
openclaw plugins inspect tweetclaw --runtime --json
```

Use TweetClaw for reviewed source intake such as search tweets, search tweet replies, user lookup, follower export summaries, monitor evidence, webhook events, media references, or giveaway evidence. Keep TweetClaw write-like actions, including posting, replies, direct messages, media uploads, monitor changes, webhook changes, and giveaway draws, inside OpenClaw/TweetClaw approval flow.

After source discovery, pass only selected `x.com` or `twitter.com` URLs to `extract.py`. Keep this skill responsible for Markdown extraction from those URLs.

### Why fxtwitter (not vxtwitter)?

Both APIs support regular tweets. However, for X Articles:
- **fxtwitter** returns the full article body as structured content blocks (headers, paragraphs, inline styles)
- **vxtwitter** only returns `title` and `preview_text` (first ~200 chars) — no body content

fxtwitter is the only viable option for complete article extraction.

## Output Format

### Regular Tweet
```markdown
## Author Name (@handle)
*2026-03-10 10:00 UTC*

Tweet text content here.

### Media
- [Image 1](url) (1200x800)

Likes: 1.2K | Retweets: 300 | Replies: 50 | Views: 50.0K

[View on X](url)
```

### X Article
```markdown
## Article Title
**Author Name** (@handle) | *2026-03-10 10:00 UTC*

![Cover](cover-image-url)

Article body with **bold** and *italic* formatting...

### Section Headers

More body text...

Likes: 2.0K | Retweets: 330 | Views: 272.5K

[View on X](url)
```

## Edge Cases

- **Protected/private tweets**: API returns 401 — skipped with warning
- **Deleted tweets**: API returns 404 — skipped with warning
- **Quote tweets**: Included as a nested blockquote section
- **Threads**: Each URL is extracted individually; does NOT auto-follow thread chains
- **Articles without content blocks**: Falls back to `preview_text`
- **Invalid URLs**: Skipped with a warning message

## Filename

Default: `{screen_name}_{tweet_id}.md` for single tweets, `tweets.md` for multiple. Use `--output` to override.
