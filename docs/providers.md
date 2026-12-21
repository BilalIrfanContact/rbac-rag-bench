# Provider limits

Account limits can change, so each entry says when and where it was read.

## Google Gemini (free tier, no billing)

Read 2026-12-21 from the AI Studio rate limit page, project "Default Gemini Project".

| Model | Requests a minute | Input tokens a minute | Requests a day |
|---|---:|---:|---:|
| Gemini 3.5 Flash Lite (grader) | 15 | 250,000 | 500 |
| Gemini 3.1 Flash Lite | 15 | 250,000 | 500 |
| Gemini 3.8 Flash, 3.6 Flash | 5 | 250,000 | 20 |
| Gemma 4 26B, 31B | 30 | 16,000 | 14,400 |

At 500 a day, 3,000 gradings take 6 days.

## Groq

Published base limits for `openai/gpt-oss-20b`, read 2026-12-21 from
<https://console.groq.com/docs/rate-limits>: 10 requests and 8,000 tokens a minute, 100 requests
and 200,000 tokens a day. Not yet checked against my own account.

## NVIDIA

Not used: it would not verify my identity in Pakistan.
