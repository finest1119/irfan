# YouTube Data API quota extension request (draft)

**Where to submit:** the "YouTube API Services – Audit and Quota Extension Form", linked from Google's quota and compliance guide: https://developers.google.com/youtube/data/guides/quota_and_compliance_audits

**Who submits:** Irfan, signed in to the Google account that owns the uploader's Cloud project. Fill the `[…]` fields yourself. Never paste keys or client secrets into the form.

---

## Field answers (copy-paste)

**Google Cloud project number / ID:** [from Cloud Console → project selector]

**API client name:** Private channel uploader (internal tool, not public)

**Who uses the client:** Only the owner. It is a single-operator desktop tool on the owner's own Mac and is not offered to other users. It manages three YouTube channels that the owner controls through Brand Accounts.

**Channels the client acts on:** [channel URL 1 – What Just Happened], [channel URL 2 – Self-Made Engineer], [channel URL 3 – Everyday Decoded]

**What the client does:**
The tool cross-posts our own original short-form videos to our own channels. We produce short explainer videos (3D animation with voiceover, 40–150 seconds) for three Facebook Pages we own. After a video is scheduled on Facebook, the tool uploads the same video once as a YouTube Short to the matching channel. It sets the title, description, tags, the "altered or synthetic content" disclosure and a custom thumbnail, then schedules it as private with publishAt, matching the Facebook time. Once a week it also uploads one longer compilation per channel (8–12 minutes) made from that week's Shorts.

The tool does not read, collect or store any data from other users or channels. It uses only these endpoints: videos.insert, thumbnails.set, videos.list and channels.list (mine=true). OAuth scopes: youtube.upload and youtube.readonly.

**Why the current quota is not enough:**
The default 10,000 units/day allows about 6 uploads per day (videos.insert = 1,600 units each, plus thumbnails.set and read calls). Our production schedule is now up to 13 Shorts per day across the three channels, plus 3 weekly compilations. On 30 Nov 2026 we hit the daily limit and 12 already-scheduled uploads had to wait, so YouTube publish times drifted away from the Facebook schedule.

**Estimated daily usage:**
| Call | Units each | Calls per day | Units |
|---|---|---|---|
| videos.insert (Shorts) | 1,600 | up to 13 | 20,800 |
| videos.insert (weekly compilations, averaged) | 1,600 | ~0.5 | 800 |
| thumbnails.set | 50 | up to 14 | 700 |
| videos.list / channels.list | 1 | ~200 | 200 |
| **Total** | | | **~22,500** |

**Quota requested:** 30,000 units per day. This covers the estimate with headroom for retries after network failures.

**How we limit usage:**
- Each video is uploaded once. A local ledger keyed by the Facebook video ID prevents duplicates.
- Resumable upload sessions are reused after network errors instead of starting a new insert.
- When a quota error occurs, the queue pauses until the Pacific date changes; the tool never retries in a loop.

**Compliance:**
- All content is our own original work. Videos contain realistic AI-generated 3D animation and AI voiceover, and the tool sets the synthetic-content disclosure on every upload.
- OAuth tokens are stored locally on the owner's machine only and are never shared.
- The tool follows the YouTube API Services Terms of Service and Developer Policies.

**Contact email:** [your email; type it yourself in the form]
