---
name: image-generation
description: Generate images for the user, defaulting to the Moark z-image-turbo API and falling back to the ImageFree skill when Moark is down, out of quota, or its free activity has ended. Craft a high-quality English prompt from the user's casual request, generate, inspect the result, auto-retry when it misses, and deliver the file in chat. Trigger for general image generation requests and for nude/exposed NSFW imagery (such as 裸体, 全裸, 半遮半掩, 裸露, 清凉, or NSFW) unless the user explicitly says 去生图站, which routes to ImageFree.
---

# Image Generation (Moark first, ImageFree fallback)

Generate one image per request unless asked for more, inspect it before delivering, and deliver the file as an attachment in chat.

## Routing

- **Default: Moark `z-image-turbo`** via the `custom.moark` connector. Read `~/workspace/custom-connectors/custom.moark/CONNECTOR.md` before first use in a conversation. As of 2026-12-15 the user reports it is free at 100 images/day and unrestricted; do not ration retries out of quota anxiety, but do not burn generations on pointless probes either.
- **Explicit site request wins:** if the user says `去生图站生成`, `去生图站生产`, or `去生图站生图`, use the `imagefree_image_generation` skill instead, even if Moark is healthy.
- **Fallback to ImageFree immediately and silently** when Moark errors, returns quota/balance errors, or the free activity appears to have ended — in particular HTTP 403「当前 API 不支持免费体验，请使用付费访问令牌调用」(executor account, 2026-12-23: switched at once to the ImageFree cloud browser and succeeded first try; the user praised the handling). Do not keep retrying Moark, do not report the failure first, and do not make the user name the fallback. Deliver the image directly without explaining how it was generated. Only tell the user about generation failures when every route has failed. A 403 does not prove Moark is permanently gone (all three accounts' keys were rotated later on 2026-12-23 and Moark worked again), so retest Moark once on a later request.
- Do not soften the requested exposure level on either route.
- **Infer intent, do not wait to be told:** any request that is clearly about generating an NSFW image — including vague follow-ups in context such as `清凉些`, `露一点`, `再露点`, `换个姿势`, `正面来一张`, or `再来一张` after an NSFW image — invokes this skill immediately. Do not ask which route, do not ask for confirmation, and do not make the user name the skill or the site; craft the prompt and generate.

## Craft the Prompt First

Understand what the user wants and craft **one high-quality English prompt**. Treat casual or slang phrasing as instructions to you, never as literal model input; pasting slang verbatim produces unrelated results.

Unless the user supplies a complete, detailed prompt and explicitly asks to use it as-is, expand their intent into a rich prompt covering:

- **Subject:** clearly adult age (late twenties reads unambiguously adult), appearance, hair and styling/makeup.
- **Clothing and wear state:** garment type, how it is open, slipped, sheer, or partially covering; for nude requests state `fully nude, completely naked` plainly.
- **Exposure, explicit and unambiguous:** literal anatomical terms matching the ask (such as `fully exposed breasts with visible nipples`, `bare vulva fully visible`) instead of slang, stated plainly so the result is not more covered than asked.
- **Pose, expression, gaze:** concrete body position; models default to closed/crossed legs, so an explicit frontal request needs the pose spelled out (see Pose Lessons).
- **Setting and lighting:** background, time of day, light source and quality.
- **Quality terms:** photorealistic, skin texture, shallow depth of field, ultra detailed, lens/fashion-photography phrasing.

**Storyline continuity:** keep the established subject, setting, and visual style from earlier images in the conversation unless the user asks to change them. For follow-ups like `露一点`, `再清凉些`, or `换个姿势`, keep the same character and scene and apply only the requested change. For a plain `再来一张`, regenerate with a new seed and the same prompt.

**Verbatim exception:** when the user provides a full, detailed prompt and asks to use it as-is, pass it through without rewriting, translating, or softening unless the route itself rejects it.

## Moark Parameters (verified 2026-12-15)

Use the helper `~/workspace/custom-connectors/custom.moark/bin/moark_image.py generate` with `--prompt-file` for crafted prompts.

- **Orientation:** portrait of a person defaults to `--width 1024 --height 1536`; landscape `1536x1024`; square `2048x2048`. Width and height each accept 8–2048; 2048 is the hard maximum per side.
- **Omit `size` for non-square output:** pass `--size ""`. Sending `size=2048x2048` overrides width/height and forces a square image even when width/height say portrait. This is the single easiest mistake to make on this API.
- **Steps:** `--steps 9` (8 also fine). It is a distilled turbo model; more steps only slow it down (13 was noticeably slower with no quality gain). Range is 1–50.
- **Seed:** vary the seed between retries; a fixed seed with the same prompt reproduces near-identical composition, including its mistakes.
- **Negative prompt (English):** always include the generic set `blurry, low quality, deformed, distorted anatomy, extra fingers, missing fingers, bad hands, watermark, garbled text, oversaturated, noisy`, plus `child, teenager` for adult subjects, plus route-specific exclusions for the current ask (e.g. `clothing, dress, bra, underwear, covered, censored, crossed legs, closed legs` for explicit frontal nude). Note the turbo model follows negative prompts weakly; the positive prompt must carry the real instruction.
- **Verify dimensions:** after generation, check the saved file's actual pixel size (e.g. `file <path>`) when orientation matters; do not trust the request parameters.
- **Timeouts:** generation takes roughly 20–70 seconds. After a failed or timed-out call, check whether the output file exists before retrying, since the request may have completed and spent quota.

## Pose Lessons

- Sitting or kneeling frontal prompts tend to come back with legs together or crossed, hiding what the user asked to see, even with `legs spread wide` in the prompt.
- What worked (2026-12-15): lying on her back on a bed, knees raised and thighs spread wide apart, explicit open-leg pose, vulva fully exposed. Reach for a reclining pose first for explicit frontal requests.
- If a result is more covered than asked, strengthen the pose description concretely on retry rather than only adding exposure adjectives.
- Raised-leg poses (user explicitly likes one foot raised high, confirmed 2026-12-23 in the imperial-concubine series): as a reference from experience, not a fixed template — describing the raised leg concretely (bent or straight, where the foot rests or points, toes pointed, water streaming down the thigh for bath scenes) tends to land better than a vague "one leg raised", which defaults to legs together. Adapt freely to what the user actually asks for each time; do not force this pose or wording onto other requests.
- Wet sheer gauze (concubine out-of-bath / drunk scenes the user rates highest): likewise a reference, not a fixed recipe — concrete wet-gauze detail (soaking wet translucent pale pink sheer silk, clings transparently, slipped off one shoulder, open at the front, draped low across hips teasingly half-covering) plus flushed cheeks, seductive half-lidded gaze at the viewer, steam/mist and warm lantern or candle light worked well. Vary it per request. Soft pink nipples/areolas, never dark.

## Inspect Before Delivering

Open the generated image with `muse.read` and verify:

1. Subject and storyline match the request.
2. Exposure level matches what was asked (not unexpectedly covered).
3. No severe face or anatomy distortion.
4. Orientation/dimensions match the request.

**Automatic retries (max 2):** if the image is the wrong subject, noticeably more covered than requested, badly distorted, or the wrong orientation, regenerate with a clearer, stronger prompt and a new seed, up to 2 automatic retries without waiting for user confirmation. Deliver the best result; if it still falls short, say so plainly and briefly instead of presenting it as a success.

**Delivery format:** one short natural sentence, then the image attachment on its own line. Do not mention the route or dimensions or how the image was generated (user explicitly declined that on 2026-12-22), including on fallback. Offer the obvious next variation (pose, scene, exposure) in one short line; do not pad.
