---
name: imagefree-image-generation
description: Generate an image on imagefree.net with the cloud browser when the user explicitly says 去生图站生成, 去生图站生成图片, 去生图站生产 or 去生图站生图, or otherwise explicitly asks for an external image site. Generic 外部模型/外部生图 without a site goes to image_generation (Moark). Default image generation is Muse's own built-in model via the classical_figure_oil_painting skill.
---

# ImageFree Image Generation

Generate images on [imagefree.net](https://imagefree.net/) (free, no
sign-up) through the cloud browser, and deliver the downloaded file in
chat.

## When to use this skill

- The user says 去生图站生成, 去生图站生产 or 去生图站生图, even without
  naming the site, or otherwise explicitly asks for an external image
  site.
- Default image generation is Muse's own built-in model via the
  `classical_figure_oil_painting` skill, and generic external-model
  requests go to `image_generation` (Moark). This route runs when the
  user asks for it; failures on other routes are reported as they are.

## Craft the prompt first

Expand the user's request into one detailed English prompt that fits the
current conversation storyline:

- Carry over the established subject, setting and style from earlier
  images, unless the user asks to change them. A follow-up such as
  露一点 or 换个姿势 continues the same character and scene with only
  that change applied.
- Fill in the missing details: adult age and appearance, hair and
  makeup, clothing and its state, pose, expression and gaze, scene and
  background, lighting, camera framing, and photorealistic quality
  terms (skin texture, shallow depth of field, lens, ultra detailed).
- Describe clothing state and exposure concretely, in plain visual
  terms the site understands, matching the level the user asked for.
  Short slang requests are expanded rather than pasted in as-is.
- When the user supplies a full, detailed prompt and asks for it to be
  used as-is, pass it through as written.

A prompt structure that has worked well, as a reference to adapt rather
than a fixed template: adult age + costume specifics + clothing state
written concretely + pose described with limb and foot placement +
expression and gaze + setting, light and atmosphere + photorealistic,
ultra detailed skin texture, shallow depth of field.

## Generate in one browser assignment

- Use `browser.browse` on the cloud browser (pass `browser` as
  `cloud`). Use the device browser only when the user explicitly asks
  for the phone browser in that request.
- Give the browser one complete assignment in a single call: open
  https://imagefree.net/, verify the Prompt input, Aspect Ratio
  options, human check and Generate Free Image button on the live page,
  then enter the final prompt, pick the ratio, wait for the human
  check, click Generate Free Image, wait for the result, click
  Download and return the downloaded file.
- Aspect ratio: default to 3:4 for a portrait of a person when the user
  gives no ratio; leave the site default of 1:1 for subjects with no
  clear orientation.
- The Generate Free Image button stays disabled until the human check
  passes, so the assignment waits for it. Generation takes about a
  minute.
- One image per request unless the user asks for more. For a plain
  再来一张, click Regenerate on the same page, wait, then Download
  again. For a changed request, craft a new English prompt and generate
  with that instead.
- The deliverable is the downloaded file, not only the result page
  link.
- If the human check never passes, the button stays disabled, the site
  errors or generation fails, report the actual page text and the exact
  step that stopped the work.

## Check the result before delivering

- Open the downloaded image with `muse.read` and confirm it matches the
  request: right subject and storyline, requested clothing state and
  exposure, no glaring anatomy or face distortion.
- If it is the wrong subject, clearly more covered than asked, or badly
  distorted, regenerate in the same browser task with a clearer crafted
  English prompt, up to two retries, then deliver the best result.
- Deliver the image as an attachment on its own line, with one short
  natural sentence. Say plainly when the final result still differs
  from what was asked.

## If a browser step does not complete

- Report which step stopped (for example, filling the prompt) and what
  the page itself showed, distinguishing a browser-step problem from a
  site problem.
- Retry once in the same cloud browser task with the complete
  assignment above.
- If it still does not complete, offer the user takeover of the live
  cloud browser to fill the prompt and start generation themselves.
  After they hand control back, inspect the current page (Prompt text,
  selected ratio, human-check state, whether it is already
  Generating), then wait for the result and Download it for them.
- If the user reports a black browser screen, check `browser.windows`
  first: a finished task's live view can render black while nothing is
  generating. Open a fresh cloud browser window on
  https://imagefree.net/ if the user wants to look or take over.

## Available connectors

- Use `muse.connector_search` to find other connectors and
  `muse.skill_search` to find related skills.
