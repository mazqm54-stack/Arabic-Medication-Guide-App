# Original User Request

## Approved Task Prompt — 2026-11-07T16:36:07Z

Rebuild the Arabic medication guide Android app "دليلي الدوائي" (My Medication Guide) in Flutter, delivering a minimal Phase 1 app (camera/gallery photo capture, medicine box analysis, prescription analysis with smart handwriting reasoning), reusing the existing Cloudflare Worker backend and app identity assets, setting up the local Flutter SDK, and compiling a debug APK. Use all available skills whenever they help.

Working directory: c:\Users\PC\Documents\antigravity\fervent-mendel
Integrity mode: development

## Requirements

### R1. Flutter Toolchain Setup
Configure the unzipped Flutter SDK at `C:\flutter`:
- Add Flutter to the system PATH.
- Run `flutter doctor` and resolve all Android SDK dependencies and license requirements.
- Document any manual steps clearly if user intervention is required.

### R2. Cloudflare Worker Prescription Prompt Enhancement & Deployment
Update the existing prescription prompt in the Cloudflare Worker (`worker/src/index.ts`) without creating new endpoints:
- Read all legible medicines first.
- For unclear handwritten medicines: extract visible letters and use confirmed medicines in the prescription as clinical context to deduce the condition (e.g. infection, hypertension, diabetes, pain).
- Suggest up to two potential medicines matching visible letters and condition context.
- Mark suggestions clearly as "possible, not confirmed" with confidence ratings (high / medium / low).
- Never provide dosages for suggested medicines, and instruct the user to consult a pharmacist.
- Return "unclear" if no plausible match exists, never presenting guesses as confirmed medicines.
- Deploy the updated worker to Cloudflare and verify the live endpoint using `test-prescription.ps1`.

### R3. Flutter Application (Phase 1)
Create a new Flutter project in `c:\Users\PC\Documents\antigravity\fervent-mendel\flutter_app\` implementing ONLY Phase 1:
- Fresh, modern Material 3 design from scratch with minimal interface text: do NOT replicate the old React/Capacitor UI.
- Native Arabic RTL layout, bundled local Arabic font (no network download), primary teal color `#006D77`.
- Bottom navigation bar with a prominent central circular camera button.
- Configure all necessary Android permissions correctly in `AndroidManifest.xml` (camera, gallery/media storage access, and internet access).
- Camera and gallery image capture and selection, compressing images before upload to save data and bandwidth.
- Medicine box reading: submit image to `/api/analyze` and display results in clean structured cards.
- Prescription reading: submit image to `/api/prescription` and display each medicine in its own card. Suggested/unclear medicines must be highlighted in orange with a warning label to distinguish them from confirmed medicines.
- Clear loading and error states; if a photo is unclear, display friendly Arabic guidance prompting retakes with better lighting.
- Reuse existing Android app icon and splash screen assets from `android/app/src/main/res/`.
- Strictly exclude non-Phase-1 features (voice/read-aloud, history, saved medicine lists, settings, font size toggles).

### R4. Debug APK Build and Delivery
Compile a working debug Android APK (`flutter build apk --debug`) and provide clear, step-by-step instructions for installing and running it on an Android device.

## Acceptance Criteria

### Toolchain & Environment
- [ ] `flutter doctor` runs cleanly with Android toolchain configured and licenses accepted.
- [ ] Flutter executable at `C:\flutter` is accessible via PATH.

### Worker Backend
- [ ] `worker/src/index.ts` contains the updated prescription prompt enforcing contextual reasoning, up to two suggestions, confidence ratings, and dosage omissions for suggestions.
- [ ] Prescription analysis endpoint distinguishes confirmed medicines from suggested ones.
- [ ] Updated Cloudflare Worker is deployed to Cloudflare and live endpoints pass verification via `test-prescription.ps1`.

### Flutter Application
- [ ] Flutter project is created in `flutter_app/`.
- [ ] `AndroidManifest.xml` configures camera, media/storage, and internet permissions.
- [ ] UI presents a fresh Material 3 design with minimal text, Arabic RTL layout, bundled local Arabic font, `#006D77` teal theme, custom app icon, and splash screen, without replicating the legacy React/Capacitor layout.
- [ ] Camera and gallery pickers capture/select images, applying client-side image compression before upload.
- [ ] Submitting a medicine box photo to `/api/analyze` renders response data in cards.
- [ ] Submitting a prescription photo to `/api/prescription` displays confirmed medicines and highlights suggested medicines in orange with warning indicators.
- [ ] Loading indicators and friendly Arabic error/retake messages are displayed when image quality is inadequate.
- [ ] Voice/read-aloud, history, saved lists, and settings are omitted.

### Deliverables
- [ ] Debug APK is successfully built (`flutter build apk --debug`).
- [ ] Clear step-by-step instructions for installing the APK on an Android device are documented.

## Verification Resources
- Existing test scripts (`test-prescription.ps1`) and sample assets in the repository can be used for initial testing; user will provide additional sample test images later.

## Follow-up — 2026-11-07T20:23:27Z

User requested: "اكمل العمل" (Continue the work). A server restart occurred; please resume execution immediately across active milestones (M1 toolchain setup/remediation and M3 Flutter app development in flutter_app/). Please check current status and continue work toward completing Phase 1 and generating the debug APK.


## Follow-up — 2026-11-08T02:21:31Z

User requested: "اكمل مشروع" (Continue the project). The quota reset period has passed and the server has restarted. Please resume execution immediately: check current progress on Milestone 3 review / Milestone 4 implementation (connecting camera, image compression, API calls, and result cards) and Milestone 5 (building the debug APK). Proceed with the workflow.

## Follow-up — 2026-11-08T14:02:24Z

User requested: "اكمل" (Continue). A server restart occurred; please resume execution immediately: check current status of Milestone 5 gate review / Victory Audit, and deliver the final project completion handoff.
