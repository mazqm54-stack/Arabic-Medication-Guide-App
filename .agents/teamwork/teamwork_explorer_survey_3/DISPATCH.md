# DISPATCH — Frontend Asset & Requirements Explorer

**Task**: Investigate App Assets, Identity, and Phase 1 UI Requirements for Requirement R3.
**Working Directory**: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\teamwork_explorer_survey_3\
**Original Request**: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\ORIGINAL_REQUEST.md

Investigate:
1. Existing Android assets in `android/app/src/main/res/` (adaptive launcher icons `mipmap-*/ic_launcher*`, splash screens `drawable-*/splash*`, notification icons, colors/styles).
2. Existing Arabic fonts in the repo (e.g. `src/assets/fonts/` or anywhere else, e.g. Readex Pro, Cairo, or similar TTF/WOFF2/OTF fonts) and what format Flutter requires (TTF/OTF).
3. How the existing web/capacitor app calls `/api/analyze` and `/api/prescription`: payloads (base64 or multipart/form-data), headers, response parsing, and error structures.
4. Minimal Phase 1 Flutter UI requirements from R3:
   - Fresh Material 3 design (NOT replicating old React UI).
   - Arabic RTL layout, primary teal `#006D77`.
   - Bottom navigation bar with prominent central circular camera button.
   - Android permissions in `AndroidManifest.xml` (camera, media/storage, internet).
   - Camera and gallery pickers with client-side image compression.
   - Medicine box cards vs prescription cards (confirmed vs orange warning cards for suggested/unclear).
   - Arabic loading and retry/guidance states.
   - Exclusion of out-of-scope features (voice, history, saved lists, settings, font toggles).
5. Output a detailed report to `handoff.md` in your working directory.

## 2026-11-07T16:44:14Z
From: 0f9c5932-3040-456f-a55f-9b5d9b4fcd84
Content: You are a Frontend Asset & Requirements Explorer working on Requirement R3 of the Arabic medication guide rebuild project.
Working directory: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\teamwork_explorer_survey_3\
Original request path: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\ORIGINAL_REQUEST.md
Please read ORIGINAL_REQUEST.md and your DISPATCH.md at c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\teamwork_explorer_survey_3\DISPATCH.md.
Investigate:
1. Existing Android assets in `android/app/src/main/res/` (adaptive launcher icons `mipmap-*/ic_launcher*`, splash screens `drawable-*/splash*`, notification icons, colors/styles).
2. Existing Arabic fonts in the repo (e.g. `src/assets/fonts/` or anywhere else, e.g. Readex Pro, Cairo, or similar TTF/WOFF2/OTF fonts) and what format Flutter requires (TTF/OTF).
3. How the existing web/capacitor app calls `/api/analyze` and `/api/prescription`: payloads (base64 or multipart/form-data), headers, response parsing, and error structures.
4. Minimal Phase 1 Flutter UI requirements from R3:
   - Fresh Material 3 design (NOT replicating old React UI).
   - Arabic RTL layout, primary teal `#006D77`.
   - Bottom navigation bar with prominent central circular camera button.
   - Android permissions in `AndroidManifest.xml` (camera, media/storage, internet).
   - Camera and gallery pickers with client-side image compression.
   - Medicine box cards vs prescription cards (confirmed vs orange warning cards for suggested/unclear).
   - Arabic loading and retry/guidance states.
   - Exclusion of out-of-scope features (voice, history, saved lists, settings, font toggles).
5. Write a comprehensive report to `handoff.md` in your working directory and notify with send_message.
