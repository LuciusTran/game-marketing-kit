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

Suggested structure:

```text
StoreListing/
  plan.md
  source/
  google-play/phone/en/01.png
  app-store/<requested-device>/<locale>/01.png
  contact-sheet.jpg
```

Only create requested branches. Keep output-specific icon/feature graphic files in their platform folder. File names and counts follow the campaign plan, not this example.
