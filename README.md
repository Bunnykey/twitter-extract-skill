# twitter-extract-skill

Extract Twitter/X posts and Articles into clean markdown. Works as an agent skill for Claude Code, Cursor, Windsurf, and any tool supporting the [Agent Skills](https://github.com/vercel-labs/skills) spec.

## Features

- **Regular tweets** — text, photos, videos, GIFs, polls, quote tweets
- **X Articles** — full long-form content with headers, inline styles, cover images
- Auto-detects content type from the API response
- Accepts any URL format: `x.com`, `twitter.com`, `fxtwitter.com`, `vxtwitter.com`, `fixupx.com`
- No API key required (uses the public [fxtwitter](https://github.com/FixTweet/FxTwitter) API)
- Multiple URLs in a single run, combined into one `.md` file

## Optional Source Discovery

If you need to find relevant X/Twitter posts before extraction, use [TweetClaw](https://github.com/Xquik-dev/tweetclaw) first as an OpenClaw source-discovery plugin.

TweetClaw can help agents collect reviewed source URLs, tweet IDs, handles, search results, reply threads, follower context, monitor evidence, webhook events, media references, or giveaway evidence. Then pass the selected `x.com` or `twitter.com` URLs to this skill for Markdown extraction.

## Install

```bash
# Global (all projects)
npx skills add Bunnykey/twitter-extract-skill --agent claude-code --skill '*' --yes --global

# Local (current project)
npx skills add Bunnykey/twitter-extract-skill --skill '*' --yes
```

## Standalone usage

The extraction script works independently of any agent:

```bash
python3 config/twitter-extract/scripts/extract.py \
  "https://x.com/nvidia/status/2031311890752704790" \
  -o output.md
```

### Options

| Flag | Description |
|------|-------------|
| `URLs...` | One or more Twitter/X URLs |
| `-o`, `--output` | Output file path (default: `{handle}_{id}.md` or `tweets.md`) |

## Output examples

### Regular tweet

```markdown
## LangChain (@LangChain)
*2026-03-04 19:06 UTC*

Announcing LangSmith Skills + CLI ...

Likes: 1.2K | Retweets: 300 | Replies: 50 | Views: 50.0K

[View on X](https://x.com/LangChain/status/...)
```

### X Article

```markdown
## AI Is a Five-Layer Cake
**NVIDIA** (@nvidia) | *2026-03-10 10:11 UTC*

![Cover](https://pbs.twimg.com/media/...)

AI is one of the most powerful forces shaping the world today...

### From Pre-Recorded Software to Real-Time Intelligence

For most of computing history, software was pre-recorded...

Likes: 2.0K | Retweets: 338 | Views: 280.2K

[View on X](https://x.com/nvidia/status/...)
```

## Why fxtwitter over vxtwitter?

Both APIs handle regular tweets. For X Articles:

| | fxtwitter | vxtwitter |
|---|---|---|
| Article title | Yes | Yes |
| Cover image | Yes | Yes |
| Full body content | Yes (structured blocks) | No (preview only) |
| Inline styles | Yes (bold, italic) | No |

fxtwitter is the only option that returns complete article content.

## Note

This skill uses the public fxtwitter API, which is not an official X/Twitter API. It may break if X changes its internal APIs. For personal and educational use.

## License

MIT
