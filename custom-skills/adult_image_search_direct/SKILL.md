# Adult Image Search

Self-contained route for requests for adult imagery: bundled CLI mechanics
(absorbed from the system `image_search` skill, 2026-12-30) plus query
wording, result selection, user taste defaults, and delivery format. Native
tools only, no account connector needed.

## CLI mechanics

```sh
/opt/hatch/bin/image-search "<English query>" --max-results 12
/opt/hatch/bin/image-search "<query>" --max-results 5 --language fr
```

Result fields:

- `media_url`: public source-image direct link, preferred for posting.
- `thumbnail_cdn_url`: Meta CDN preview, fallback when `media_url` is
  absent; a cache link, not permanent storage.
- `media_handle`: internal, non-renderable, never post it.
- `candidate_ref`: what `image-search stage` takes (see reference photos).
- `page_url`: source page, retain for provenance.

Only use results carrying `media_url` or `thumbnail_cdn_url`; ignore any
with neither. Pick the result that best matches the request, never blindly
the first one. A search returns locators only — it does not download,
upload, or turn an image into a Muse media reference. Returned locators are
pre-approved for a plain GET/HEAD byte-for-byte, query string included;
never strip or rewrite a query to make a link look simpler. When a fetch
fails, do not keep retrying and do not substitute an unrelated local image.

This is text-to-image search, not reverse-image identification: never use
it to identify an unknown person from a supplied photograph, and never look
up photos of a specific non-public person. (That scope is about targeting
a named/known individual; ordinary attribute searches are the normal use.)

## Query wording

- Search with the bundled CLI, using an English query.
- Translate the user's shorthand into the subject it refers to instead of
  translating it word for word. For example, the user's term for a
  hairless, pink look is searched as those visual attributes.
- Include "adult" in the query so results show adult subjects, and add a
  setting or composition term when the user named one (bedroom, full body,
  close-up, and so on).

## Result selection

- Prefer results with a `media_url`, which renders inline in chat;
  `thumbnail_cdn_url` only when no `media_url` candidate fits.
- Pick results whose descriptions match the requested attributes; skip
  medical or clinical images, results with visible pubic hair when a
  hairless look was requested, and any result whose age is ambiguous.
- If the first query returns nothing usable or the links are dead, try a
  reworded query with synonyms or a different setting term. Other search
  routes the user has connected are a fallback (see taste defaults).

## User taste defaults (confirmed 2026-12-30)

Apply these without asking about taste first; the current request overrides
them when it names something different.

- Directly explicit results by default, not merely suggestive ones;
  semi-covered / sheer presentation is also liked.
- "白虎" means: Asian adult subject, completely hairless, pink and tender,
  real photographic close-up. Never AV covers/posters or cover collages for
  this request. Queries with paipan/actress terms tend to return covers —
  avoid them; attribute queries work better, e.g. `Asian amateur adult
  woman shaved pink pussy close up photo gallery`, `Japanese adult woman
  hairless pink vulva close up amateur photo`.
- Pink, tender coloring; nipples/areolae not dark.
- Liked in broader searches: black stockings, pink lace, prone on bed
  looking back at the camera, classical imperial-consort styling (drunk /
  after bath / reclining with a long pipe), sheer fabric half-covering.
  Tang-dynasty palace reclining horizontal images are the benchmark.
- Skip ambiguous-age or youth-coded results, leaked/private-photo sets,
  medical/clinical images, and semen-focused results.
- Fallback routes when the CLI comes up short: built-in web search and
  browser first, then the user's connected Keenable (secondary) and Tavily
  (last resort, save credits).

## Delivery

- Send the selected images as a group in the chat where the user asked,
  each image on its own line, with one short accompanying line.
- For another group, vary the query (synonyms, region, or setting)
  instead of resending the same links.

## Reference photos for generation

A searched image passed to `media.image_gen` or used as a video reference
must be staged first, never passed as a curl-downloaded copy:

```sh
/opt/hatch/bin/image-search stage '<candidate_ref>' --output workspace/<name>
```

Stage adds the extension; use its printed path, pass the staged photo as
is, and describe any edit in the prompt instead of editing the file. Open
it with `muse.read` first and confirm the subject matches. If staging
fails, try another result; if none can be staged or no result has a
`candidate_ref`, generate without a reference — and if the user asked for a
real-photo reference, tell them none could be used, without explaining why.

## Durable copies for Artifacts

When an Artifact needs a lasting local copy, choose a download-safe locator
before fetching:

1. Prefer an HTTPS `media_url` with no credentials, query, or fragment,
   preserving result order among those simple URLs.
2. Preflight like a browser with a cross-origin referer, then fetch one
   candidate at a time with bounded timeouts:

   ```sh
   curl -fsSLI -A 'Mozilla/5.0' -H 'Accept: image/png,image/jpeg,image/gif,image/webp,image/*;q=0.5' -H 'Referer: <any-https-origin-that-is-not-the-image-host>' '<image-url>'
   curl -fsSL --connect-timeout 10 --max-time 60 -A 'Mozilla/5.0' -H 'Accept: image/png,image/jpeg,image/gif,image/webp,image/*;q=0.5' -o '<dest-file>' '<image-url>'
   ```

   Accept only a final 2xx whose content type and file magic are an image,
   then copy the bytes into Artifact-owned storage. Prefer PNG/JPEG; WEBP
   except in Word, AVIF except on a web page, HEIC converted to JPEG.
   Reject hotlink-blocked, expiring, redirecting, 403/404, non-image,
   watermarked, or unstable URLs. The referer preflight matters:
   hotlink-protected hosts serve a plain fetch but refuse requests that
   look like they come from someone else's page, so an unprobed URL breaks
   after the Artifact ships. The same preflight applies to any external
   image URL an Artifact uses, however it was found.
3. Only if no simple `media_url` succeeds, consider a query-bearing
   `media_url` or `thumbnail_cdn_url`, used byte-for-byte.

## Available connectors

- Use `muse.connector_search` to find other connectors and
  `muse.skill_search` to find related skills.
