# Store-listing workflow

Read the shared project profile and [output guidance](store-output.md). Use actual game references for every art decision. The profile supplies the palette, fonts, characters/vehicles and scenes; no sample game is authoritative.

1. Inspect gameplay and source artwork. Propose an ordered screenshot plan: headline, genuine feature shown, source scene, focal subject and composition. Use the default count from common requirements (eight) unless the brief or platform asks for another. Make the first images communicate the core gameplay. If the user requests plan approval, stop there until approved.
2. Capture requested scenes through the available engine/tool at a suitable source resolution. Stage only permitted presentation changes; restore state afterward. If runtime access is absent, use verified supplied captures or prepare a shot list; label capture work incomplete.
3. When generation is useful and available, attach actual game references. Generate artwork without headline text, fake logos or fake UI. Preserve recognizable models, materials and gameplay. Cut-out hero art or background extensions are optional, not required on every screenshot.
4. Composite editable text and brand assets separately. Choose layout to suit the game: gameplay-led, restrained caption, split composition or a tilted banner when appropriate. Match fonts and colors to the project; check contrast and glyph coverage. Keep essential UI and gameplay visible.
5. Export only the requested platforms, device groups and locales using verified current platform requirements. Start with the requested primary language; additional languages are not automatic. Reflow composition for aspect ratios rather than stretching.
6. Check actual pixel dimensions, alpha, color mode, file size, sequence and unsupported claims. Inspect headlines at thumbnail scale and generate a contact sheet. Deliver source captures, composition sources or reproducible scripts, fonts/references where permitted, and generation prompts beside generated images.

For the default **Up game** set: capture the screenshot list natively at 2208×1242, 2622×1206 and 2732×2048 with the game's UI on; generate three decorated key-art concepts (landscape, square, portrait) from real references; write `upgame.json` and run `scripts/make_upgame.py build` then `check`; show the contact sheet and wait for approval before copying the folder to a shared drive.

Default output is `<project>/StoreListing/` outside engine-imported asset folders. Keep plan.md, source/, platform/locale output folders and contact-sheet.jpg there. Honor repository conventions and preserve previous approved campaigns.
