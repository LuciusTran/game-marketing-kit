# Store output guidance

Treat dimensions and policy limits as platform requirements to verify at production time. The original archive's dated rules are not maintained standards. Do not assume identical rules for icons, screenshots, feature graphics and video, or for Apple and Google.

Before final export, check official documentation or the user's current console specification for the requested platform/device. Record source URL and verification date in the campaign plan. If current requirements cannot be checked, export agreed drafts and identify compliance as unverified; do not claim upload readiness.

Official sources:
- Google Play preview assets: https://support.google.com/googleplay/android-developer/answer/9866151
- Google Play icons: https://developer.android.com/distribute/google-play/resources/icon-design-specifications
- Google Play metadata: https://support.google.com/googleplay/android-developer/answer/9898842
- Apple screenshots: https://developer.apple.com/help/app-store-connect/reference/screenshot-specifications
- Apple review guidelines: https://developer.apple.com/app-store/review/guidelines/
- Apple app icons: https://developer.apple.com/design/human-interface-guidelines/app-icons

Record for each requested output: pixel width/height, orientation, format, alpha allowance, file-size cap, count, locale and naming. Never add iOS, iPad or translated versions without a request. Verify claims, third-party rights and relevant content restrictions against actual requirements. Use genuine app screenshots; generation may enhance presentation without fabricating functionality.

## Studio "Up game" set (default image delivery)

Unless the brief names another layout, deliver images in the studio's **Up game** folder. Names, folders and pixel
sizes are fixed; build and verify them with `scripts/make_upgame.py` (`build upgame.json`, then `check "<folder>"`).

```text
Up game/
  Icon_512x512.png                         512×512, opaque (the real app icon, flattened)
  Banner_1024x500.png                      1024×500, key art + real logo
  Banner_1024x500_v2.png                   1024×500, a second composition
  <Game_Name>_Logo_Transparent.png         the game's own logo, trimmed, RGBA (the only file with alpha)
  Screenshot/
    2208x1242/01-<slug>.png … 09-<slug>.png
    2622x1206/  (same file names)
    2732x2048/  (same file names)
  Ads/
    GG_ADS/        1200x1200_GG_ADS_<n>.png  1200x1500_GG_ADS_<n>.png  1200x628_GG_ADS_<n>.png
    Mintgeral_ADS/ 1200x627_Mintgeral_ADS_<n>.png  512x512_Mintgeral_ADS_<n>.png  720x1280_Mintgeral_ADS_<n>.png
```

- `<Game_Name>` is the display name with every run of non-alphanumerics replaced by `_` (`Ragdoll Eras: Stickmen Battle` → `Ragdoll_Eras_Stickmen_Battle`). `Mintgeral_ADS` is the studio's folder spelling; keep it.
- **Screenshots** are genuine in-game captures *with the game's UI*, rendered natively at each size (a capture resolution
  option in the adapter, never an upscale). Use about nine, numbered by store order, slugs in lower-case kebab case, the
  same names in all three folders. Cover, in this order: 2–3 of the biggest/most spectacular battle or core-loop moments,
  a skill/ability moment, the setup or deploy screen, the victory/result screen, the collection or upgrade screen, a
  progression map/road, and the home screen. Pick the best moment, framing and zoom; hide HP bars or other clutter only
  when that is a game setting or authorized staging. No captions are added to these screenshots.
- **Ads and banners** are decorated key art (n = 3 concepts by default, each exported in all six ad sizes). Generate the art
  with the available image tool (for example Codex image generation), attaching the app icon, the game's own promo
  artwork and real gameplay frames so characters, team colors and style match the game; more decoration and drama than
  the game screens is the point. Ask for no text, logo, numbers or UI in the art and a calm top area. Generate each
  concept in landscape (1536×1024), square and portrait so every ad size is a crop, not a stretch; the script composites
  the real logo on top. Save the prompt and the generated sources beside the spec.
- Show the user a contact sheet of the set and wait for approval before uploading to a shared or network folder.

Suggested structure for platform-specific listings:

```text
StoreListing/
  plan.md
  source/
  google-play/phone/en/01.png
  app-store/<requested-device>/<locale>/01.png
  contact-sheet.jpg
```

Only create requested branches. Keep output-specific icon/feature graphic files in their platform folder. File names and counts follow the campaign plan, not this example.
