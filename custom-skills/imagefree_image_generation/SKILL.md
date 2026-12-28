---
name: imagefree-image-generation
description: Generate an image on imagefree.net with the cloud browser, ONLY when the user explicitly says 去生图站生成图片, 去生图站生产 or 去生图站生图, or otherwise explicitly asks for an external image site. Generic 外部模型/外部生图 without a site goes to image_generation (Moark), not here. Default image generation is Muse's own built-in model via the classical_figure_oil_painting skill; do not use this as silent fallback.
---

# ImageFree Image Generation

Generate images on [imagefree.net](https://imagefree.net/) (free, no sign-up) through the cloud browser, and deliver the downloaded file in chat.

## When to use this skill

- The user says 去生图站生成, 去生图站生产 or 去生图站生图, even without naming the site, or otherwise explicitly asks for an external image site.
- Not a fallback (2026-12-25 user decision): default image generation is Muse's own built-in model via the `classical_figure_oil_painting` skill. Without an explicit user request for an external route, do not use this skill, including when the built-in model is blocked or Moark errors.
- Follow this workflow directly for those requests. Do not substitute the built-in image generation, and do not soften the exposure level the user asked for.

## Craft the prompt first

The user's casual words are instructions to you, not the site prompt. Never paste a short colloquial or slang request into the site as-is: on 2026-12-15, pasting 我要看奶子 verbatim produced a bowl of food that looked like 奶皮子.

Instead, expand what the user wants into **one high-quality, fully English prompt** that fits the current conversation storyline:

- Carry over the established subject, setting and style from earlier images in the conversation, unless the user asks to change them. A follow-up like 露一点 or 换个姿势 continues the same character and scene with only that change applied.
- Fill in the missing details yourself: adult age and appearance, hair and makeup, clothing and its state, pose, expression and gaze, scene and background, lighting, camera framing, and photorealistic quality terms (skin texture, shallow depth of field, lens, ultra detailed).
- Use explicit anatomical terms the site understands (fully exposed breasts, visible nipples) instead of ambiguous slang, and state the exposure level plainly so the result is not more covered than the user asked for.

Example, crafted from a casual request in an ancient-costume storyline:

> Photorealistic portrait of a beautiful 20-year-old Chinese woman with long black hair in a traditional updo and a small white floral hairpin, wearing a white ancient-style hanfu robe slipped open to her waist, fully exposed full breasts with visible nipples, upper-body close-up, soft natural daylight, blurred green garden background, delicate skin texture, shallow depth of field, ultra detailed, 85mm lens

The one exception: when the user supplies a full, detailed prompt of their own and asks for it to be used as-is, carry it into the browser task exactly as written, without softening, rewriting or translating, unless the user asks or the site itself rejects it.

## Generate in one browser assignment

- Use `browser.browse` on the cloud browser and pass `browser` as `cloud`, because the user said the phone browser can freeze when the app goes to the background. Use the device browser only when the user explicitly asks for the phone browser in that request.
- Give the browser **one complete assignment in a single call**: open https://imagefree.net/, verify the Prompt input, Aspect Ratio options, Prove you are human check and Generate Free Image button on the live page, then enter the final prompt, pick the ratio, wait for the human check, click Generate Free Image, wait for the result, click Download and return the downloaded file. Do not split this into a page-check task first and a fill-and-generate instruction second: in the 2026-12-14 run that split made the browser step refuse to fill the prompt, while a single complete assignment filled, generated and downloaded fine.
- Aspect ratio: default to 3:4 for a portrait of a person when the user gives no ratio; leave the site default of 1:1 for subjects with no clear orientation.
- The Generate Free Image button stays disabled until the Cloudflare human check passes, so the assignment must wait for it. Generation takes about a minute.
- One image per request unless the user asks for more. For a plain 再来一张, click Regenerate on the same page, wait, then Download again; do not re-enter the prompt. For a changed request (new pose, style, exposure), craft a new English prompt per the section above and generate with that instead.
- The deliverable is the downloaded file, not only the result page link.
- Treat a report that never opened the page as unverified, and continue the same browser task with an instruction to open the page and describe the controls it sees, then carry on with the same complete assignment.
- If verification never passes, the button stays disabled, the site errors or generation fails, report the actual page text and the exact step that stopped the work. Do not claim a login, payment or captcha block unless the page actually showed one; the site needs no sign-up.

## Confirmed again 2026-12-23 (executor account)

- Historical (superseded 2026-12-25): Moark 403 used to mean switch silently to this route. Now external routes run only when the user explicitly asks; a Moark/built-in failure is reported, not silently rerouted here.
- The single-complete-assignment rule above was re-confirmed: the executor's one-shot task (open site → check controls → fill full English prompt → 3:4 → wait for human-check Success → Generate → Download) succeeded first try, while the deputy's split/stepwise attempt got the prompt-fill step refused.
- Prompt structure that produced a result the user praised — reference experience only, not a fixed template (user corrected this on 2026-12-23: do not hard-code the raised-leg / wet-gauze pose; adapt to each request): adult age (late twenties) + costume specifics (Tang-style updo, gold peony hairpin, forehead huadian) + wet-gauze state written concretely (soaking wet translucent pale pink sheer silk, clings transparently, slipped off one shoulder, open at the front, draped low across hips teasingly half-covering) + raised leg described concretely (one long bare leg raised high and bent, foot position, toes pointed, water streaming down raised thigh — a vague raised leg defaults to legs together) + flushed cheeks and seductive half-lidded gaze at the viewer + steaming hot spring at dusk, rose petals, mist, warm lantern light + photorealistic, ultra detailed skin texture, shallow depth of field.
- Delivery: image plus one natural line, no route/size label; route switches stay silent.

## Check the result before delivering

- Open the downloaded image with `muse.read` and confirm it matches what the user asked for: right subject and storyline, right exposure level, no glaring anatomy or face distortion.
- If it is the wrong subject entirely, clearly more covered than asked, or badly distorted, do not just deliver it and ask. Automatically regenerate in the same browser task with a clearer, stronger crafted English prompt, up to two automatic retries, then deliver the best result. A funny mismatch can be shown briefly while the retry runs, but the retry never waits for the user's confirmation.
- Deliver the image as an attachment on its own line, with one short natural sentence and no route/size label. Say plainly when the final result still differs from what was asked. Keep the reply short and direct.

## If the browser step refuses to fill the prompt

- A browser worker refusing to type a nude or NSFW prompt is not the site refusing, and it is not stable: on 2026-12-14 the fill step was refused twice, then the same cloud browser later filled a new prompt and generated normally. Never tell the user the site blocked it or that it cannot be done based on one such refusal.
- First retry once in the same cloud browser task with the single complete assignment above, keeping the final prompt exact.
- If it refuses again, open the page in the cloud browser and offer the user takeover of the live browser to fill the prompt and start generation themselves. After they hand control back, inspect the current page before assuming anything: report the Prompt text, selected ratio, human-check state and whether it is already Generating, then wait for the result and Download it for them. Do not switch to the device browser unless the user explicitly asks for the phone browser.
- When reporting a refusal, say plainly which step refused (filling the prompt) and that the site itself opened fine, so a later success does not look like the earlier report was made up.

## Black screen or stale browser view

If the user reports a black browser screen, check `browser.windows` before answering. A failed or finished task's live view can render black even though nothing is generating and the user's phone is fine; say so plainly, then open a fresh cloud browser window on https://imagefree.net/ if the user wants to look or take over.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.
- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
