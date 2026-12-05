# Groq free-tier limits and demo pacing

Checked: 5 December 2026

## Published Free Plan limits

Limits are per model and apply to the whole Groq organization, not per API key or per user. Whichever threshold is reached first stops further calls and Groq returns HTTP 429.

| Model | Role | RPM | RPD | TPM | TPD | Audio limits |
|---|---|---:|---:|---:|---:|---|
| `openai/gpt-oss-20b` | Text extraction | 30 | 1,000 | 8,000 | 200,000 | Not applicable |
| `whisper-large-v3` | Voice transcription | 20 | 2,000 | Not token-rated | Not token-rated | 7,200 audio sec/hour; 28,800 audio sec/day |
| `qwen/qwen3.8-27b` | Handwriting / vision | 30 | 1,000 | 8,000 | 200,000 | Not applicable |

Groq calls its public table a high-level summary and says the organization's exact limits are authoritative on the GroqCloud Limits page. Separate input/output token caps can also apply to some organizations inside the combined TPM figure.

## What a judging run uses

Our normal pipeline makes:

- 1 GPT-OSS call for each text message.
- 1 Whisper call plus 1 GPT-OSS call for a voice note.
- 1 Qwen call plus 1 GPT-OSS call for a photo.
- 1 extra GPT-OSS repair call only when the first extraction is not valid JSON.

For an approximately 10-message judging sequence containing 8 text messages, 1 voice note and 1 photo, the expected load is therefore about:

- GPT-OSS: 10 calls, plus at most a small number of repair calls.
- Whisper: 1 call and only the voice note's duration in audio seconds.
- Qwen: 1 vision call.

That is far below the request and daily limits. A short voice note is negligible against 7,200 audio seconds per hour and 28,800 per day.

## Could the demo hit a limit?

**Not under normal sequential pacing.** The only realistic pressure point is the 8,000 TPM cap for GPT-OSS or Qwen if many calls are compressed into the same minute or a call/repair becomes unusually token-heavy. Ten extraction calls fired almost simultaneously could approach that token cap even though 10 calls is well below 30 RPM. One photo is only one Qwen request, so request rate is not a concern; avoid repeated photo retries in the same minute.

## Safe pacing for the venue

1. Send one customer message at a time and wait for its result before sending the next.
2. Keep roughly 5 seconds between ordinary text messages; use about 10 seconds around the voice note and photo. Natural speaking/demo pauses already provide more than this.
3. Do not run the website, CLI and a rehearsal in parallel against the same Groq organization during judging; all keys share one organization allowance.
4. Avoid a full burst rehearsal in the minute immediately before the judged run. If a burst is necessary, leave a clear minute before starting.
5. If Groq returns 429, stop and honour the response's `retry-after` / reset headers rather than retrying immediately. Do not spend the demo repeatedly resubmitting the same voice note or photo.
6. Daily volume is not a practical concern for one judging sequence: roughly 10 GPT-OSS calls versus 1,000 RPD and, at normal extraction sizes, only a small fraction of 200,000 TPD.

## Sources

Primary:

- Groq, Rate Limits: https://console.groq.com/docs/rate-limits
- Groq, Speech to Text, including the 25 MB free-tier audio file limit: https://console.groq.com/docs/speech-to-text
- Groq, Supported Models: https://console.groq.com/docs/models

The same Free Plan values were independently read from Groq's rate-limits page on 30 November 2026 by Maxim AI and on 4 December 2026 in StartupPerks' Groq Free Plan record:

- https://www.maximem.ai/blog/groq-api-pricing-2026
- https://startupperks.co/programs/groq-free-plan
