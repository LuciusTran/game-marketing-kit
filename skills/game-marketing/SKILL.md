---
name: game-marketing
description: Create game marketing images, gameplay videos (trailers and CPI/UA ad test videos), or both from a project path or link. Infer the brief from the actual game and handle discovery, capture, production and delivery.
---

# Game marketing

Accept a project path or URL plus the requested output: `images`, `video` or `both` (the request may be written in any language). Read [common requirements](references/common.md) first. The user need not supply a detailed brief or fill templates.

- Images: read [store workflow](references/store-workflow.md) and [output guidance](references/store-output.md).
- Video: read [video workflow](references/video-workflow.md) and only the relevant technical references it links. For CPI/UA ad creatives (hook rate, "video CPI", ad batches) also read [CPI videos](references/cpi-video.md); a request for CPI videos and a trailer produces both kinds with their different rules.
- Both: use one project profile and produce both branches.

Apply the defaults in common requirements when the user has not specified details. Create the plan and proceed to authorized production; do not introduce a plan-approval pause. Respect any explicit review stop or earlier approved project choices. Use the available tools of Claude Code or Codex; never assume a tool name, plugin, image generator or engine connection exists.

When finished, copy deliverables to the shared delivery folder if one is configured ([common requirements](references/common.md#delivery-folder)). Short invocation examples for users: [input and prompts](references/input-and-prompts.md).

Scripts run from this skill folder (use `python3`), not the project or the references folder. For direct image/video entrypoints, install the complete kit with the sibling skills.
