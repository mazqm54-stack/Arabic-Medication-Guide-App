# Dalili Medication Guide — Full Project Review Report (Stage 1)

**Review Date:** 2026-11-27  
**Mode:** Read-Only Audit (zero code, build, deploy, or KV/D1 changes made)  
**Scope:** Cloudflare Worker, D1/KV, Admin Dashboard, Flutter App (`0.0.4+4`), Gemini Prompts & Schemas, Security & Privacy, Quotas, Test Suites, and Cleanup Candidates.

---

## 1. Current State Verification

| Area | Claim / Expected | Status | Verified Proof & Measurements |
| :--- | :--- | :--- | :--- |
| **Live Worker Version** | `e04806dd-6282-4f3e-b44d-e0f42e4fd677` (rollback `5677aa2a-992b-48c9-be76-a4ad99c5cc20`) | **VERIFIED** | `wrangler deployments list` shows latest deployment `e04806dd-6282-4f3e-b44d-e0f42e4fd677` (`2026-11-16T17:47:11.431Z`) and previous `5677aa2a-992b-48c9-be76-a4ad99c5cc20` (`2026-11-15T15:32:21.276Z`). |
| **Deployed vs Local Worker Code** | Same code as `worker/src/` | **VERIFIED (by bundle size & timestamp)** | `wrangler deploy --dry-run` outputs **`547.67 KiB / gzip: 118.99 KiB`** (exact match to deployment `e04806dd` upload size). `worker/src/index.ts` (`19:10:33` +02:00) and `libyan_matcher.ts` (`19:06:31` +02:00) predate deployment (`17:47:11Z` = `19:47:11` +02:00). Note: `wrangler versions view` failed CLI fetch, so source diffing against Cloudflare's remote bundle wasn't possible directly. |
| **Git Status & Commits** | Clean / committed | **VERIFIED (UNCOMMITTED CHANGES)** | Last commit: `a935f79` (`merge: combine remote main into local main`). **Uncommitted modified files:** `worker/src/index.ts`, `worker/src/libyan_matcher.ts`, `tests/worker.libyan_matcher.test.ts`, `tests/worker.test.ts`, `.gitignore`, plus `.agents/teamwork/*`. **Untracked:** `.env.example`, `run_telegram_tool.bat`, `telegram_tool/`. |
| **App Version** | `0.0.4+4` | **VERIFIED** | [`flutter_app/pubspec.yaml:4`](file:///c:/Users/PC/Documents/antigravity/fervent-mendel/flutter_app/pubspec.yaml#L4) specifies `version: 0.0.4+4`. Note: fallback `_appVersion` in [`home_screen.dart:81`](file:///c:/Users/PC/Documents/antigravity/fervent-mendel/flutter_app/lib/screens/home_screen.dart#L81) is still hardcoded as `'0.0.3'` if `PackageInfo` fails. |
| **Live KV Values (`/api/status`)** | `latest_version`, `min_version`, `update_url` | **VERIFIED [MEASURED]** | KV keys: `latest_version`, `min_version`, `maintenance`, `maintenance_message`, `update_message`, `update_url`. Live `GET /api/status` returned HTTP `200`: `maintenance: false`, `latest_version: "0.0.4"`, `min_version: "0.0.1"`, `update_url: "https://github.com/mazqm54-stack/Arabic-Medication-Guide-App/releases/download/v0.0.4/dalili-0.0.4-arm64.apk"`. |
| **APK Download URL** | Points to real APK | **VERIFIED [MEASURED]** | HTTP `HEAD` (with redirects) returned **`200`**, `Content-Type: application/vnd.android.package-archive`, `Content-Length: 18759564` bytes (~17.89 MiB). |
| **End-to-End Update Flow in Code** | Banner & force update | **VERIFIED (with caveat)** | `HomeScreen._checkAppStatus` (`home_screen.dart:93-122`) reads `PackageInfo`, calls `/api/status`, compares via `AppStatus.compareVersions`, shows banner (`latest > current`) or blocks via `_buildForceUpdateScreen` (`min > current`), and launches external browser via `url_launcher` (`_launchUpdateUrl`). **Caveat:** Update only checks on app cold start (`initState`), and `launchUrl` relies on the user completing download & APK sideload in browser/Android package installer. |

---

## 2. Master Table of Findings

| ID | Area | Severity | Verified | Evidence | What Is Wrong | Proposed Fix | Risk of Fix | Deploy / Build |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **F01** | Security / Admin | **CRITICAL** | **VERIFIED** | `worker/wrangler.toml:15`, `worker/src/index.ts:515,542`, `worker/src/admin_html.ts:30,184` | `ADMIN_KEY = "dalili-admin-2026"` is committed in plaintext in `wrangler.toml` (and hardcoded as fallback in `index.ts`). Login uses `GET /admin?key=...`, leaking the key in browser history, URLs, and logs. | Move `ADMIN_KEY` to `wrangler secret put ADMIN_KEY`, remove hardcoded fallback and `wrangler.toml` `[vars]` entry, switch `/admin` login to `POST` or cookie/header auth. | Low (requires setting secret once in Cloudflare). | **Worker deploy** + secret |
| **F02** | Worker / Matcher | **CRITICAL** | **VERIFIED** | `worker/src/index.ts:1315-1316`, `worker/src/libyan_matcher.ts:335-344`, `telegram_tool/raw_benchmark_responses_v2.json` | Non-matched items with length $\ge 4$ get a spurious first-match brand with Levenshtein dist $\le 2$ (ignoring first letter!) stuffed into `suggested_medicines` — even on `status: "confirmed"` items! Measured **6 confirmed items** in `v2` received wrong drugs (`XABAN` on `Cavan`, `Exelon` on `Xilon`, `Aldomet` on `Altimet`, `Axid` on `Apis gel`). | Never populate `suggested_medicines` from `candidateHint` on `confirmed` items; restrict hints to `status !== 'confirmed'` AND require `dist === 1` + same first letter + min length 6 (or drop matcher hints completely). | Very Low | **Worker deploy** |
| **F03** | Flutter / Clinical UX | **CRITICAL** | **VERIFIED** | `flutter_app/lib/widgets/prescription_card.dart:85-293, 405-420, 620-784`, `models/prescription.dart:85-87` | `PrescriptionMedicineCard` completely hides `written_instructions`, `warning_note`, `suggested_medicines`, and `line_text_as_written`. Worse: `MedicineDetailsSheet` replaces the doctor's `written_instructions` with generic AI `whenToTake`, and if empty, injects hardcoded oral-pill advice (`"تناول الدواء مع كوب كامل من الماء"`, `lines 409, 419`) even for creams, drops, or injections! | Display `written_instructions` (confirmed only), `warning_note`, `visible_letters`, and `suggested_medicines` cleanly on `PrescriptionMedicineCard` / `MedicineDetailsSheet`. Remove hardcoded `"full glass of water"` fallback; preserve doctor directions separately from general drug info. | Low (UI layout updates + widget test updates). | **New App build** |
| **F04** | Prompts / Accuracy | **HIGH** | **VERIFIED** | `worker/src/index.ts:66-109, 111-123, 159-219`, `raw_benchmark_responses_v2.json` | 1) Prompt insists on `"real medicine"`, causing non-drug valid lines (`aptamil 3 milk`, cosmetics, sunscreens) to be skipped or misread as drug forms (`Lucil sachet`, `Apis gel`). 2) No rule for Arabic-written drugs (`8.jpg`, `27.jpg`). 3) Wastes tokens requiring `short_explanation=""` and `audio_summary=""`. 4) `MEDICINE_DETAILS_SYSTEM_PROMPT:122` instructs LLM to fabricate `"Verified database details for ..."`. | Apply the improved prompts and stripped schemas in Section 5 below (after user approval and A/B test). | Medium (prompt behavior should be benchmarked on 60 images). | **Worker deploy** |
| **F05** | Flutter / UX | **HIGH** | **VERIFIED** | `flutter_app/lib/screens/home_screen.dart:1037`, `api_service.dart:91` | 1) Error screen `'إعادة المحاولة'` (`Retry`) opens `_openCaptureSheet` instead of retrying the failed API request with the already-captured compressed image. 2) `analyzePrescriptionDeep()` and `isHard` (`hard: true`) are completely unwired in Flutter UI — users cannot trigger Deep Mode for hard prescriptions. | Cache the last `ProcessedImage` in `_HomeScreenState` so Retry re-submits directly; wire an optional "تدقيق عميق (Deep Analysis)" button when `result.isHard == true`. | Low | **New App build** |
| **F06** | Flutter / Dark Mode | **HIGH** | **VERIFIED** | `medicine_box_card.dart:165-493`, `home_screen.dart:787-807,884-904,985-1035`, `feedback_widget.dart:51-166`, `loading_indicator.dart:137`, `retake_guidance_card.dart:62,162` | Dark theme sets Card background to `#1E1E1E`, but `MedicineBoxCard`, `HomeScreen` idle/error cards, `FeedbackWidget`, `ArabicLoadingIndicator`, and `RetakeGuidanceCard` hardcode dark navy `#1D3557` (`AppTheme.textPrimary`) and light surfaces (`Colors.white`, `#F8FAFC`), making text unreadable in Dark Mode! | Replace hardcoded `AppTheme.textPrimary`, `textSecondary`, `Colors.white`, and `backgroundLight` with `Theme.of(context).colorScheme` / `isDark` branches. | Low | **New App build** |
| **F07** | Worker / Admin | **HIGH** | **VERIFIED** | `worker/src/admin_html.ts:67-78`, `worker/src/index.ts:572` | 1) `renderFailuresTable` has escaped `\${entries.map(...)}` inside a JS template literal, breaking the SSR "Today" failure table whenever failures > 0. 2) Raw `err?.message` is injected unescaped into HTML at `index.ts:572` (reflected error HTML injection). 3) `admin_html.ts:288` still says `"خُفضت ثقتها درجة واحدة تلقائياً"` (stale LNF claim). | Remove the backslashes in `renderFailuresTable`, HTML-escape dynamic error/code strings, update LNF description text. | Very Low | **Worker deploy** |
| **F08** | Worker / Deep Mode | **HIGH** | **VERIFIED** | `worker/src/index.ts:776-820, 1436-1490` | 1) Deep mode increments `deep_limit` KV counter **before** calling Gemini (`line 816`), consuming a user's daily quota even on `503`/`504`/`429` failures. 2) Multi-pass merge combines items purely by **array index** `att.items[idx]`, corrupting mismatched lines and discarding extra items found in pass 2/3. | Increment `deep_limit` only after a valid Gemini response; match items across passes by normalized name / line similarity instead of raw array index, and retain newly discovered lines. | Medium | **Worker deploy** |
| **F09** | Worker / Rate Limit & Quota | **HIGH** | **VERIFIED** | `worker/wrangler.toml:28-34`, `worker/src/index.ts:224,454-476,597`, `stats.ts:325-326` | 1) Wrangler emits `Unexpected fields found in top-level field: "ratelimits"`, meaning `[[ratelimits]]` may be unconfigured/disabled and falls back to per-isolate memory (`fallbackRateLimitMap`). 2) `/api/status` executes **6 sequential KV reads** on every app launch without Edge caching. 3) `/api/feedback` has no rate limiting. 4) CORS `Access-Control-Allow-Headers` omits `X-Device-Id` and `X-Admin-Key`. 5) Admin quota bar counts requests (not actual Gemini calls, which can be 3–9x higher) and excludes test runs. | Consolidate KV status into 1 JSON key + `caches.default` TTL; fix wrangler rate-limit binding or KV/DO rate limit; add `X-Device-Id, X-Admin-Key` to CORS headers; log `gemini_calls_count` in D1. | Low-Medium | **Worker deploy** |
| **F10** | Worker / Timeouts | **MEDIUM** | **VERIFIED** | `worker/src/index.ts:959-963, 1560-1564` | 1) If `executeGeminiCall` hits an `AbortError`/`TimeoutError` on attempt 1 (at 18s), `catch` rethrows immediately without using remaining budget/retries. 2) Timeout response hardcodes `"25 ثانية"` (`detail: "timed out after 25 seconds"`) even though `executeGeminiCall` aborts at 18s and box budget is 20s. | Retry once on timeout if `remainingBudget >= 8000`; align timeout wording with actual dynamic budget. | Low | **Worker deploy** |
| **F11** | Worker / Matcher & Normalizer | **MEDIUM** | **VERIFIED** | `worker/src/index.ts:356, 1282, 1322`, `libyan_matcher.ts:123-132` | 1) `isMalformedName` marks any cleaned name `< 3` letters (`D3`, `Fe`, `Zn`) as `unclear` + `low`. 2) `normalizePrescriptionItems` clears `written_instructions` for `suggested`, NOT `unclear` (4 non-confirmed items in v1 kept instructions). 3) Exact LNF match (`index.ts:1282`) skips filling `active_ingredient` if Gemini already supplied a wrong one. | Allow alphanumeric vitamin/mineral codes or restrict `isMalformed` to empty/punctuation-only; clear `written_instructions` for both `suggested` and `unclear`; overwrite `active_ingredient` on exact LNF match. | Low | **Worker deploy** |
| **F12** | Worker / Input Validation & Logging | **MEDIUM** | **VERIFIED** | `worker/src/index.ts:708,726,741,760,841,858,883` | 1) Unauthenticated `POST` callers can override `body.test_thinking_level` and `body.test_media_resolution`. 2) `mimeType` is unvalidated (accepts arbitrary strings) and base64 payload format isn't checked. 3) Early failures (`BAD_REQUEST`, `PAYLOAD_TOO_LARGE`, `SERVER_CONFIGURATION_ERROR`) omit `errorCode` in `logAndReturn`, showing as `'UNKNOWN'` in `/admin`. | Gate `test_*` overrides behind `ADMIN_KEY` or remove; allowlist `image/jpeg`, `image/png`, `image/webp`; pass explicit `errorCode` to all `logAndReturn` calls. | Very Low | **Worker deploy** |
| **F13** | Flutter / Play Policy & Manifest | **MEDIUM** | **VERIFIED** | `flutter_app/android/app/src/main/AndroidManifest.xml:8-9` | Declares `READ_MEDIA_IMAGES` and `READ_EXTERNAL_STORAGE`. `image_picker` 1.1.2 uses the Android Photo Picker (`ACTION_PICK_IMAGES`) on Android 13+, which requires **no** gallery permission; Google Play rejects apps declaring `READ_MEDIA_IMAGES` unnecessarily. | Remove `READ_MEDIA_IMAGES` and `READ_EXTERNAL_STORAGE` (test gallery picking on Android 10–14). | Low | **New App build** |
| **F14** | Flutter / Client Resources & Persistence | **MEDIUM** | **VERIFIED** | `prescription_card.dart:327`, `feedback_widget.dart:35`, `device_service.dart:51-73`, `home_screen.dart:484-500, 923` | 1) `MedicineDetailsSheet` and `FeedbackWidget` instantiate `ApiService()` without calling `dispose()`, leaking `http.Client`. 2) `DeviceService` falls back to `systemTemp` (wiped by Android) instead of `SharedPreferences`. 3) `_loadFromHistory` calls `fromJson` unguarded. 4) `home_screen.dart:923` still mentions `"بطاقة برتقالية تحذيرية"`. 5) `medicine_box_card.dart:126` prints `"علبة دواء مؤكدة"` even on `low` confidence. | Dispose owned `ApiService` or pass shared instance; store `device_id` in `SharedPreferences`; wrap `_loadFromHistory` in `try/catch`; update stale text in `home_screen.dart:923` and `medicine_box_card.dart:126`. | Very Low | **New App build** |
| **F15** | Security / Git Hygiene | **MEDIUM** | **VERIFIED** | `.gitignore`, `git log --all --name-only`, `telegram_tool/` | 1) `.gitignore` does **not** ignore `telegram_tool/raw_benchmark_responses*.json` (containing raw outputs from real patient prescriptions) or `telegram_tool/__pycache__/`. 2) `dalili-0.0.3-arm64.apk` remains in Git commit history. 3) Stray root file `=` (wrangler help output) and uncommitted workspace files exist. | Add `telegram_tool/raw_benchmark_responses*.json`, `telegram_tool/__pycache__/`, and `telegram_tool/*.csv` to `.gitignore`; delete stray `=` file; commit clean changes. | Very Low | Repo only |
| **F16** | Tests | **MEDIUM** | **VERIFIED** | Vitest JSON (`33` fails across `8` files), `tests/` grep | 33 Vitest assertions fail due to outdated milestone checks (`NO_CANDIDATE_TEXT`, old prompt regexes, old LNF confidence boost, Lite `thinkingConfig`, truncated JSON test). Zero tests exist for `/api/status`, `/api/feedback`, `/api/stats`, `/admin`, `deep_limit`, Flutter dark mode cards, or error retry. | Update/remove obsolete M1/M2 challenge assertions and add unit tests for `/api/status`, `/api/feedback`, `/admin` SSR, `deep_limit`, and Flutter dark mode/details sheet. | Very Low | Repo tests only |

---

## 3. Detailed Worker & Stats/Admin Audit (Scope A)

* **Worker Error Handling & JSON Repair:** `safeRepairJsonText` (`index.ts:239-316`) and `cleanAndParseJsonText` (`318-336`) properly handle markdown code blocks, stray prefix text, unclosed strings, trailing commas, and unclosed brackets. Note: if a JSON truncation occurs inside a key name (e.g. `{"medicine_nam`), `repaired` closes the string without a `: null` value and fails `JSON.parse`, returning `null` safely (`INVALID_JSON`).
* **Stats & D1 Accuracy (`stats.ts`):**
  * `ensureLnfColumns()` (`stats.ts:58-67`) caches a module-level boolean `lnfColumnsEnsured` and runs 6 `ALTER TABLE` statements once per isolate cold start. In production D1, these columns should be moved to a proper migration file (`0004_...sql`).
  * `fetchApiStats` (`stats.ts:358-364`) queries all-time feedback while naming the variable `todayFeed` (`line 333`).
  * Early 400/413/500 errors (`index.ts:708, 726, 741, 760`) omit `errorCode`, inflating `'UNKNOWN'` in `/admin`.
  * `dailyGeminiLimit: 500` is hardcoded (`stats.ts:325`) and the dashboard quota bar tracks `today.totalRequests` (excluding `test_%` / `bench_%` and ignoring 3x–9x retries), not actual Gemini API calls.
* **Admin Dashboard (`admin_html.ts`):**
  * **Broken SSR Failures Table:** At `admin_html.ts:67-78`, `\${entries.map(...)}` is escaped inside the outer template string, rendering broken literal JS syntax on initial page load whenever failures > 0.
  * **Auth & XSS:** Key passed in `?key=` query string; error string unescaped at `index.ts:572`; raw `errorCode` unescaped at `admin_html.ts:424`.
* **Security & Logging:** `sanitizeMessage` (`index.ts:375-386`) cleanly redacts `?key=`, `AIza...`, Bearer tokens, and base64 image payloads before console logging or returning `detail`. `test_*` device prefixes are properly excluded from `/admin` analytics via `NOT LIKE 'test_%' AND NOT LIKE 'bench_%'`.

---

## 4. Detailed Flutter App Audit (Scope B)

* **Build & Static Analysis [MEASURED]:** `flutter analyze` returned **0 issues** (`84.5s`). `flutter test` passed **113 / 113 tests**.
* **Timeout Consistency [VERIFIED]:**
  * Box & Details: Flutter `35s` (`api_service.dart:41`) > Worker `20s` (`index.ts:648`).
  * Normal Prescription: Flutter `35s` (`api_service.dart:85`) > Worker `24s`.
  * Deep Prescription: Flutter `60s` (`api_service.dart:107`) > Worker `45s`.
  * Status & Feedback: Flutter `10s`.
* **Image Compression & Memory (`image_service.dart`):** Multi-pass adaptive JPEG compression (`2048px@92` picker $\to$ `1600px@80` $\to$ `1200px@65` $\to$ `960px@50`, max 1MB binary / ~1.33MB base64) stays comfortably below the Worker's 4MB limit. However, if native compression throws, `rawBytes` fallback has no 4MB guard before upload.
* **History Storage (`history_service.dart`, `history_screen.dart`):** Enforces FIFO cap of 50 items cleanly in `SharedPreferences`. Corrupt individual JSON strings are skipped in `getHistory()` (`line 35`), though `_loadFromHistory()` in `home_screen.dart:484` lacks a `try/catch` around `fromJson`, and `PrescriptionAnalysis.fromJson` (`prescription.dart:144`) casts list elements unsafely (`e as Map<String, dynamic>`).
* **UI Bugs & Text Defects:**
  * Retry button (`home_screen.dart:1037`) does not retry the failed call—it restarts image capture.
  * `AppScreenState.compressing` is never entered.
  * Dark mode breaks readability on `MedicineBoxCard`, `HomeScreen` cards, `FeedbackWidget`, `ArabicLoadingIndicator`, and `RetakeGuidanceCard`.
  * Stale text: `home_screen.dart:923` references removed orange warning cards; `home_screen.dart:81` defaults to `'0.0.3'`; `medicine_box_card.dart:126` displays `'علبة دواء مؤكدة'` regardless of low confidence.
  * **Clinical UX gap:** `PrescriptionMedicineCard` hides `written_instructions`, `warning_note`, and `suggested_medicines`, and `MedicineDetailsSheet` overwrites doctor instructions with generic AI timings and unsafe oral-tablet defaults (`"مع كوب كامل من الماء"`).

---

## 5. Prompts & Schemas Deep Analysis (Scope C)

### 5.1 Prompt-by-Prompt Evaluation

1. **`PRESCRIPTION_SYSTEM_PROMPT` (`worker/src/index.ts:66-109`):**
   * **What works well:** Clear top-to-bottom scanning method; explicit cancellation rule for crossed-out lines; form-as-hard-constraint rule; strict separation of `confirmed` vs `suggested` vs `unclear`; clear examples; forbids guessing when totally illegible.
   * **Noise / Wasted Tokens:** Rule `"short_explanation: always '' for every item. audio_summary: always ''"` (`line 99`) forces Gemini to generate unused keys required by `PRESCRIPTION_RESPONSE_SCHEMA`, wasting tokens and increasing truncation risk.
   * **Accuracy Gaps & Evidence (from `raw_benchmark_responses.json`, `_v2.json`, and `dalili-review.csv` — 0 new requests sent):**
     * **10+ Concrete Measured Examples:**
       1. **`4.jpg` (Skipped non-drug product + form violation):** Key `aptamil 3 milk` was **completely skipped** in both v1 and v2 because the prompt repeatedly asks for `"real medicine"`. Also key `Apis gola` became `Atrovent` (v1) and `Apis gel` (`spuffs` + `gel` contradiction, plus spurious hint `Axid`) in v2.
       2. **`20.jpg` (Inconsistent handling of baby milk):** Key `any milk AR formula` was **skipped** in v1 (`1` item returned) and only found in v2 (`2` items returned).
       3. **`17.jpg` (Cosmetics / Sunscreens forced into drug forms):** Key `Lucille sunscreen spf50` became `Lucil sachet` (v1) and `Lucil` (v2); `Bioderma face wash` was misread as `Bodena facial wash` (v1) and `Brokera facial wash` (v2).
       4. **`9.jpg` (Non-drug nasal saline wash):** Key `sinomarin hypertonic nasal spray` was misread as `Bino nasal spray` (v1) / `Binosin nasal spray` (v2).
       5. **`8.jpg` (Arabic-written medicine dropped):** In v1, Gemini read Arabic line `سالبوتامول`; in v2, it **completely skipped** the Arabic line (`1` item returned instead of `2`) because rule 4 states `"usually... written in English letters"`.
       6. **`27.jpg` (Arabic-written cream misread):** Key Arabic cream (`اليكاتونه`) became `Elica` (`suggested`, v1) and `Gest 40` (`suggested`, v2), while `الداكتون` appeared in v2.
       7. **`11.jpg` (Severe form mismatch + over-confident hallucination):** `Stelora sachet 5` became `Stelara` (an IV/SC biologic `أوستيكينوماب`!) in v1 and `Stelone 5 mg` in v2.
       8. **`19.jpg` (Doctor abbreviations expanded prematurely):** `Vent` and `Aug` were read into `medicine_name_en` as `"Ventolin"` and `"Augmentin"` (v1) / `"Azrolid"` (v2) even though `visible_letters` only had `"Vent"` / `"Aug"`.
       9. **`52.jpg` (IV Solutions & hallucination):** `NaCl 0.9%` and `Ringer lactate` appeared in v1, while v2 hallucinated `Tebramil Advanced` [high] on line 1 before `NaCl 0.9%` and `Ringer Lactate`. Also `"Normal saline"` vs `"NaCl 0.9%"` lacked synonym normalization.
       10. **`6.jpg` & `59.jpg` (All-or-nothing `is_clear=false` / empty items):** `6.jpg` returned `is_clear: false, items: []` in v1, yet returned `2` `suggested` items (`Mucosol`, `Otrivin`) in v2. Conversely `59.jpg` returned `Liberex` in v1, yet returned `is_clear: true, items: []` in v2!
       11. **`2.jpg` & `41.jpg` (Skipped / merged lines):** In `2.jpg`, `ferrous sulphate` was misread as `Femion` (v1) / `Ferrous Explate` (v2). In `41.jpg`, `Become mama` became `Becom Forte` (v1) and truncated `Becom` from `Becom mana Tab 1+1` (v2).
       12. **`14.jpg` & `47.jpg` (Missed lines & misreads):** `14.jpg` skipped `Caregyn supp` in both runs (`Cataflam` dropped in v2 too). `47.jpg` turned `metoclopram` into `Metoclopramide [high]` (v1) and `Meloxicam [medium]` (v2), skipping `Vit d` and `Fermix` in both.
     * **Missing / Weakly Covered Cases:** Non-drug prescription items (baby milk, sunscreen, shampoo, vitamins, cosmetics); Arabic-written names; IV fluids (`NS`, `N/S`, `D5W`, `RL`, `Ringer`); duplicate items on separate lines vs same item repeated; short doctor abbreviations (`Aug`, `Vent`, `Azro`); keeping `medicine_name_en` faithfully limited when only an abbreviation is written vs guessing a brand.

2. **`PHARMACIST_SYSTEM_PROMPT` (`worker/src/index.ts:52-64`):**
   * **Noise / Outdated Text:** Says `"for elderly Arabic-speaking users"` and `"suitable for elderly people"` twice (`lines 52, 62`).
   * **Medical Safety Risk:** Rule 6 (`line 60`) says `"how_and_when must NEVER be empty and must not just say follow the doctor..."`, forcing the model to invent general usage frequency/meal timing even for high-risk, pediatric, oncology, or IV/hospital-only ampoules where dosing depends strictly on the prescriber!
   * **Schema Mismatch:** `GEMINI_RESPONSE_SCHEMA` defines `how_to_use` and `when_to_take`, which this prompt never asks for, while `audio_summary` is required even though the Flutter app never plays or shows audio.

3. **`MEDICINE_DETAILS_SYSTEM_PROMPT` (`worker/src/index.ts:111-123`):**
   * **Noise / Outdated Text:** Says `"for elderly Arabic-speaking users"` (`line 111`); asks for `audio_summary` (`line 121`, unused in Flutter); redundantly asks for `how_to_use`, `when_to_take`, AND `how_and_when` (`lines 116-118`).
   * **Critical Truthfulness / Safety Risk:** Rule 9 (`line 122`) instructs Gemini: `Set is_clear=true, confidence='high', evidence_text='Verified database details for ' + medicine_name`. This forces the LLM to **falsely claim `"Verified database details"`** even though no database was queried, AND forces `is_clear=true, confidence='high'` even if `medicine_name` is a mangled OCR fragment (`"Adecur"`, `"Brokera"`, `"Xy"`), risking hallucinated medical usage for a misread drug!

4. **Schemas (`GEMINI_RESPONSE_SCHEMA` & `PRESCRIPTION_RESPONSE_SCHEMA`):**
   * Both require `audio_summary` (unused in app).
   * `PRESCRIPTION_RESPONSE_SCHEMA` requires `short_explanation` on every item (explicitly forced to `""` in prompt, completely unused in UI).
   * `GEMINI_RESPONSE_SCHEMA` leaves `how_to_use` and `when_to_take` optional while `MEDICINE_DETAILS_SYSTEM_PROMPT` prioritizes them.

5. **Deep Retry Candidate Hints Prompt (`index.ts:890`):**
   * Instructs: `"Cross-reference the doctor's handwriting strokes and overall prescription diagnosis with these registered medications"`, contradicting `PRESCRIPTION_SYSTEM_PROMPT:87` (`"A name that fits the diagnosis is not confirmation that the doctor wrote it"`), and `findClosestCandidates` can feed weak partial-prefix candidates without form constraints.

### 5.2 Exact Proposed Prompt Improvements (NOT Applied)

#### Proposed `PRESCRIPTION_SYSTEM_PROMPT`:
> You read photos of handwritten and printed doctor prescriptions (روشتة طبية) from Libya and the Arab world. Your ONLY job is to transcribe and read every prescribed item accurately. A wrong name stated with confidence is much worse than saying "suggested" or "unclear". Return JSON only, matching the schema, with no markdown and no extra text.
>
> SCOPE — WHAT TO INCLUDE
> 1. Separate page parts: ignore clinic/hospital headers, dates, doctor names, patient names, and standalone diagnosis text.
> 2. Read ALL prescribed product lines from top to bottom (up to 12 items), INCLUDING non-drug items doctors routinely prescribe: vitamins, supplements, baby milk/formula, shampoos, sunscreens, skin washes, creams, and IV fluids (Normal Saline / NaCl 0.9%, Ringer Lactate, Dextrose).
> 3. Skip lines that are crossed out, scribbled over, or struck through.
> 4. Keep duplicate lines only if they have distinct strengths/forms; otherwise merge identical repeated lines.
> 5. FRAGMENTS & DIRECTIONS OVERFLOW: A line containing ONLY dosage, frequency, or duration (e.g., "cp x 3m 1", "1x3", "2 c.c x 3", "for 5 days") without a product name belongs to the previous item—append it to that item's written_instructions; NEVER create a separate item for directions.
>
> NAMES, ARABIC LINES & ABBREVIATIONS
> - Preserve what is written: if a name is written in English, put it in medicine_name_en (standard spelling only when clearly legible); if written ONLY in Arabic (e.g. "سالبوتامول", "اليكاتونه"), put the Arabic text in medicine_name_ar and transliterate/translate to medicine_name_en ONLY if certain, otherwise leave medicine_name_en="" with status="suggested".
> - Never silently expand short abbreviations (e.g. "Aug", "Vent", "NS", "RL") as high-confidence full brands unless more letters are visible; keep the written abbreviation/visible letters honest and mark expanded candidates in suggested_medicines with status="suggested", confidence="low".
> - Copy directions verbatim into written_instructions (never interpret or complete). Forms: Tab/Tabs/cp, Cap, Syp/Susp, Inj/Amp/Vial, Cr/Oint/Gel, Supp, Drops/Gtt, Sol, Inh, Sach, Eff, IV fluid.
>
> FORM IS A HARD CONSTRAINT
> If a form is written (cream, gel, syrup, drops, inj, amp, vial, inhaler, sachet, IV), any medicine you name MUST exist in that form. Never turn a topical cream/gola/spray into an oral tablet or inhaler.
>
> CONFIDENCE (based ONLY on handwriting legibility)
> - high: every important letter of the name is clearly legible.
> - medium: most letters are legible with minor ambiguity.
> - low: important letters are unclear or only a short abbreviation is visible.
> Never raise confidence above medium based on diagnosis or neighboring items.
>
> PARTLY LEGIBLE & UNCLEAR LINES
> - Partly legible: put only the clearly read text or closest conservative reading in medicine_name_en with confidence="low", status="suggested", is_confirmed=false, put ONLY actually visible letters in visible_letters, give up to 2 plausible candidates (matching both visible letters and form) in suggested_medicines, written_instructions="", warning_note="محتمل، غير مؤكد - اسأل الصيدلي للتأكد من الدواء والجرعة الصحيحة".
> - Completely illegible (no letters legible): medicine_name_en="", status="unclear", confidence="low", is_confirmed=false, visible_letters="...", suggested_medicines=[], written_instructions="", warning_note="غير واضح، اسأل الصيدلي".
> - Readable lines: status="confirmed", is_confirmed=true, confidence="high" or "medium", copy directions into written_instructions ("" if none).
> - If the page is NOT a prescription or is completely unreadable (too dark/blurry/cropped), set is_clear=false, items=[], and write a brief Arabic retake_message. Never return is_clear=true with items=[].

*What each change fixes:* Explicitly restores baby milk/cosmetics/sunscreens/IV fluids (fixes `4.jpg`, `17.jpg`, `20.jpg`, `52.jpg`), handles Arabic-written items (`8.jpg`, `27.jpg`), prevents premature expansion of abbreviations (`19.jpg`), prevents `is_clear=true` with `items=[]` (`59.jpg`), and removes `audio_summary` / `short_explanation` token waste (together with removing them from `PRESCRIPTION_RESPONSE_SCHEMA`).

#### Proposed `PHARMACIST_SYSTEM_PROMPT` & `MEDICINE_DETAILS_SYSTEM_PROMPT`:
* **Box Prompt:** Replace `"elderly Arabic-speaking users"` with `"Arabic-speaking users"`. In Rule 6, allow `"استشر الطبيب أو الصيدلي لتحديد الجرعة وطريقة الاستخدام المناسبة"` when packaging has no printed instructions AND the drug is a prescription-only injection/specialist/high-risk drug, instead of forcing guessed meal/frequency timings. Remove `audio_summary` from schema once app stops referencing it.
* **Details Prompt:** Remove `"elderly"` framing; remove `audio_summary` and redundant `how_and_when` duplication; **remove Rule 9's false `"Verified database details"` claim** — instruct the model: *"If the input medicine name is unrecognized, ambiguous, or appears to be an incomplete/misspelled fragment, set `is_clear=false` and explain in `retake_message` that the name needs pharmacist verification instead of guessing."*

---

## 6. Prompts vs Code Consistency (Scope D)

| Rule / Field | Prompt Instruction | Worker / App Code Behavior | Consistency Status |
| :--- | :--- | :--- | :--- |
| **`suggested_medicines`** | Up to 2 plausible candidates ONLY for `suggested` lines (`line 90`); empty for `unclear`/`confirmed`. | `worker/src/index.ts:1315-1316` inserts `match.candidateHint` (`dist <= 2`) into `suggested_medicines` even on **`confirmed`** items (`6` confirmed items polluted in `v2`). Flutter `PrescriptionMedicineCard` doesn't render `suggested_medicines` when `medicineNameEn`/`Ar` is non-empty! | **CONTRADICTION** |
| **`written_instructions`** | Suggested and unclear lines MUST have `""` (`line 92`); readable lines copy directions (`line 95`). | `normalizePrescriptionItems` (`index.ts:356`) clears instructions ONLY for `suggested`, NOT `unclear` (`4` non-confirmed items kept instructions in `v1`). Flutter `PrescriptionMedicineCard` NEVER displays `written_instructions` on the card, and `MedicineDetailsSheet` replaces it with generic `/details` `when_to_take`. | **CONTRADICTION** |
| **`warning_note`** | Explicit Arabic warnings for `suggested` and `unclear` (`lines 90-91`). | Worker normalizes it (`index.ts:366-370`), **Flutter completely ignores `warningNote` in UI** (`prescription_card.dart` never references `warningNote`). | **IGNORED IN APP** |
| **`short_explanation` / `audio_summary`** | Prompt forces both to `""` (`line 99`). | Schema STILL marks both `required` (`lines 205, 217`), and Flutter parses them in models (`prescription.dart`, `medicine_box.dart`) without ever displaying/playing them. | **DEAD WEIGHT** |
| **`isMalformed` / Short names** | Legible names are `confirmed` (`line 95`). | `libyan_matcher.ts:126` & `index.ts:1322` force any English name `< 3` letters (not in 7-item whitelist, e.g. `D3`, `Fe`, `Zn`) to `status='unclear'`, `confidence='low'`. | **OVERRIDE** |
| **Deep mode (`hard` / `deep`)** | Prompt rule 87 forbids using diagnosis to raise confidence above `medium`. | Worker retry user prompt (`index.ts:890`) tells Gemini to cross-reference diagnosis + directory candidates; Worker returns `hard: true`, **Flutter ignores `hard` and never calls `analyzePrescriptionDeep`**. | **DEAD / UNWIRED** |

---

## 7. Security & Privacy (Scope E)

* **Secrets in Git & Public Places:** Verified via `git ls-files` and `git log --all --name-only` — **`.env`, `*.session`, `*.jks`, `key.properties`, `raw_benchmark_responses*.json` are NOT tracked in Git and NOT in commit history.** (Only `init-env.ps1` and `src/vite-env.d.ts` matched `"env"`). **HOWEVER:**
  1. `ADMIN_KEY = "dalili-admin-2026"` IS committed in plaintext in [`worker/wrangler.toml:15`](file:///c:/Users/PC/Documents/antigravity/fervent-mendel/worker/wrangler.toml#L15) and [`worker/src/index.ts:515,542`](file:///c:/Users/PC/Documents/antigravity/fervent-mendel/worker/src/index.ts#L515), AND passed in GET URL query strings (`/admin?key=...`).
  2. `dalili-0.0.3-arm64.apk` was committed in git history earlier (still in history objects, though `*.apk` is now in `.gitignore`).
* **`.gitignore` Gaps:** `telegram_tool/raw_benchmark_responses.json`, `telegram_tool/raw_benchmark_responses_v2.json`, and `telegram_tool/__pycache__/` are **NOT** covered by `.gitignore` and show up as untracked (`?? telegram_tool/`). Because those JSON files contain raw OCR outputs from real patient prescriptions, they must be added to `.gitignore` immediately.
* **Desktop & OneDrive Audit (Names Checked Only):**
  * `C:\Users\PC\Desktop` contains: `dalili-0.0.3-arm64.apk`, `dalili-0.0.4-arm64.apk`, `dalili-prescription-prompt.txt` (12,002 bytes), `dalili-review.csv` (106 disagreement rows — prescription drug names, no images/patient names).
  * `C:\Users\PC\OneDrive\Desktop` contains shortcuts (`Antigravity.lnk`, `Telegram.lnk`, etc.), wallpaper PNG, and two study folders (`مجلد جديد` [6 PDFs: `lec 1.pdf`..`Lec 6`], `مجلد جديد (2)` [3 wireless PDFs]). `dalili-telegram-set` is **no longer present** in `C:\Users\PC\OneDrive\Desktop` or `C:\Users\PC\Desktop`.
  * `C:\Users\PC\OneDrive` root contains `Document.docx` and `مقترح اسئلة ( عضوية 3).docx`. No `.env`, keystore, session, or prescription images found in Desktop or OneDrive-synced Desktop folders.
* **Device ID Abuse:** `deviceId` comes directly from client `X-Device-Id` header or `body.device_id` without authentication (`index.ts:651`). Any attacker can rotate random `X-Device-Id` strings to bypass the 5/day Deep Mode limit (`index.ts:778`) or forge `test_*` IDs to hide abuse from `/admin` metrics (`stats.ts:154`).
* **D1 Privacy [VERIFIED]:** `migrations/0001_initial.sql`, `0002`, `0003` and `stats.ts:94,132` confirm D1 stores ONLY `device_id`, `type`, `status`, `response_time_ms`, `is_gemini_429`, counts (`medicines_count`, `unclear_count`, `lnf_*`), `error_code`, `is_deep`, `is_hard`, `rating`, and `created_at`. **Zero images, zero medicine names, and zero patient/personal data are stored in D1.**

---

## 8. Cost & Free Quota Analysis (Scope F)

| Path / Resource | Worst-Case Calls per Action | Free Tier Limit (Cloudflare / Gemini) | Burn Risk & Bottleneck |
| :--- | :--- | :--- | :--- |
| **Normal Prescription (`/api/prescription`)** | **1** Gemini call (up to **3** on 503/500 transient retries) | Gemini RPM/RPD depends on tier; Worker 100k req/day | Moderate (3x amplification during Gemini 503 spikes). |
| **Deep Prescription (`deep: true`)** | Up to **9** Gemini calls (**3** logical passes $\times$ **3** HTTP retries on 503/500) + **1** KV read + **1** KV write | KV free tier: **1,000 writes/day**, 100k reads/day; Gemini RPD | **HIGH**: 1 deep scan can burn 9 Gemini calls (and currently burns 1 KV write even if Gemini 503s). |
| **Medicine Details (`/details`)** | **1** Gemini call (up to **3** on 503/500) per unique tapped drug (cached per session in `ApiService._detailsCache`) | Shared Gemini RPD | Low-Moderate (in-memory cache prevents repeat taps within session, but not persisted across restarts). |
| **Status Check (`/api/status`)** | **6 sequential KV reads** per app launch | KV free tier: **100,000 reads/day** ($\approx 16,666$ app opens/day!) | **HIGH KV read waste**: 6 KV reads instead of 1 JSON key + Worker Cache API (`caches.default`). |
| **D1 Analytics & Feedback** | **1** D1 write per scan + **1** D1 write per feedback + **8** D1 queries per `/admin` load | D1 free tier: **100,000 row writes/day**, 5M row reads/day | Low, EXCEPT `/api/feedback` has **no rate limit** and could be spammed. |

---

## 9. Test Suite Status & Coverage Gaps (Scope G)

* **Worker TypeScript (`tsc --noEmit`):** **0 errors** (`VERIFIED`).
* **Flutter Analyze (`flutter analyze`):** **No issues found** (`VERIFIED`, 84.5s).
* **Flutter Tests (`flutter test`):** **113 passed, 0 failed** (`VERIFIED`).
* **Vitest Full Suite (`npx vitest run`):** **1,236 passed, 33 failed** across **55 test files** (`47` files passed, `8` failed) (`VERIFIED [MEASURED]`):
  * Core suites passing: `tests/worker.test.ts` (**28/28**), `tests/worker.libyan_matcher.test.ts` (**12/12**), `tests/worker.prescription_retry.test.ts`, `tests/secretScan.test.ts`.
  * Outdated failing files (`33` failures total): `worker.challenge.test.ts` (2), `worker.challenge1.test.ts` (3), `worker.challenge2.test.ts` (4), `worker.challenge2_m1.test.ts` (5), `worker.m2_boundary_stress.test.ts` (3), `worker.prescription_adversarial.test.ts` (1), `worker.prescription_enhancement.test.ts` (8), `tests/e2e/tier1_features/worker_prescription_phase1.test.ts` (7). All check obsolete prompt strings, old `NO_CANDIDATE_TEXT` code (now `EMPTY_RESPONSE`), old Lite `thinkingConfig` omissions, old LNF confidence boosts, or non-repaired JSON expectations.
* **Untested Important Behaviors:**
  * **Worker:** `/api/status` (KV reads/defaults), `/api/feedback`, `/api/stats`, `/admin` auth & HTML rendering (`renderFailuresTable`), `deep_limit` KV cap (`>= 5`), CORS `OPTIONS` with custom headers, Deep Mode multi-pass merge with mismatched line counts.
  * **Flutter:** Dark mode widget tests for `MedicineBoxCard`, `HomeScreen` idle/error cards, and `FeedbackWidget`; `HistoryScreen` load/delete/corrupt-item resilience in `HomeScreen._loadFromHistory`; error Retry button; update banner `launchUrl` behavior.

---

## 10. Cleanup Candidates (Scope H — List Only, Nothing Removed)

| Candidate | Evidence Unused | Risk of Removal |
| :--- | :--- | :--- |
| **Old React/Capacitor/PWA app (`src/`, `public/`, `api/analyze.ts`, `index.html`, `capacitor.config.ts`, `tailwind.config.js`, `postcss.config.js`, `vite.config.ts`, `tsconfig.json`, `vercel.json`, `package.json` frontend deps, `dist/`)** | Active app is native Flutter (`flutter_app/`, `0.0.4+4`); `src/` contains old React components including `AudioToolbar.tsx`, `speechController.ts`, `FontSizeToggle.tsx`, `SettingsModal.tsx`, `myMedicinesStorage.ts`. | **Medium-High**: **Root Vitest suite imports `src/` and `tests/secretScan.test.ts` fails if `src/` is empty/deleted** (`expect(srcFiles.length).toBeGreaterThan(0)`). Must update root `tests/` / `vitest.config.ts` to target `worker/` only before removing `src/`. |
| **Unused Audio & Explanation Fields (`audioSummary`, `shortExplanation`)** | Prompt explicitly sets `""`; zero Flutter widgets render `audioSummary` or `shortExplanation`. | **Low** if removed from Flutter models, prompts, and schemas in a coordinated batch (keep optional in model `fromJson` for old `HistoryItem` backward compatibility). |
| **Unused Flutter Assets (`flutter_app/assets/icons/app_icon.png`, `splash.png`, `splash_dark.png`)** | Grep across `flutter_app/lib/` found **0 references** to `assets/icons/`. Note `app_icon.png` is only `642` bytes. | **Low** (verify Android mipmap/drawable native icons don't depend on `flutter_app/assets/icons/` before deleting). |
| **Old APKs & Root Helper Scripts (`dalili-0.0.3-arm64.apk`, `dalili-app*.apk`, `test-key.*`, `test-prescription.*`, `verify-apk.ps1`, `sign-release.*`, `scripts/*`, stray `=` file)** | Leftovers from v0.0.1–v0.0.3 Capacitor & manual builds; `=` is a redirected `wrangler d1 execute --help` snippet. | **Very Low** (note: keep `sign-release.ps1`/`verify-signature.ps1` only if still used in Stage 2 APK verification, or migrate to Flutter docs). |
| **Old `telegram_tool/` one-off inspection scripts (`inspect_*.py`, `check_*.py`, `simulate_matcher.py`, `compute_raw_conf.py`)** | Ad-hoc read-only scripts from prior single-question analyses; superseded by `run_benchmark_v2.py` & `compare_runs.py`. | **Very Low**. |

---

## 11. Things Checked That Are Fine vs. Things Not Checkable

### Things Verified as Fine
* **Gemini API Key Safety:** `GEMINI_API_KEY` is stored as a Worker Secret (never in repo, Flutter app, or client bundle), and `sanitizeMessage` (`worker/src/index.ts:375-386`) redacts keys, Bearer tokens, and base64 strings from errors and logs.
* **LNF Decoupling Core Rules (1, 2, 4):** Matcher (`worker/src/libyan_matcher.ts`) never alters confidence (`confidenceAdjustment: 'keep'`), only enriches exact matches, and passes all 12 unit tests in `tests/worker.libyan_matcher.test.ts`.
* **D1 Privacy:** Confirmed zero images, medicine names, or PII are written to D1.
* **Flutter Image Compression & Payload Limits:** Multi-pass JPEG compression targets `< 1 MB` (`image_service.dart:39`), well under Worker's `4 MB` base64 limit (`index.ts:22`).
* **Flutter Timeouts vs Worker Budgets:** Client timeouts (`35s` normal / `60s` deep) safely exceed Worker budgets (`20s` box / `24s` normal / `45s` deep).
* **History FIFOs & Deletion:** `HistoryService` reliably sorts newest-first, enforces 50-item cap, supports single delete and clear-all, and passes `history_and_theme_v4_test.dart`.
* **Update URL & Version Comparator:** `AppStatus.compareVersions` handles semver + build suffixes cleanly (`0.0.4+4` vs `0.0.4` / `0.0.1`), and live `update_url` serves HTTP `200` for the 17.89 MB signed arm64 APK.

### Things I Could Not Check (with Reasons)
1. **Remote Cloudflare Worker Source Byte-Diff:** `wrangler versions view e04806dd-6282-4f3e-b44d-e0f42e4fd677` failed in Wrangler CLI (`X [ERROR] fetch failed`). Verified via bundle size (`547.67 KiB`) and file timestamps instead.
2. **Live D1 Row Counts & Live `RATE_LIMITER` Runtime Behavior:** Did not query production D1 or send burst requests to `/api/prescription` to respect the strict read-only / no-live-requests review constraints.
3. **Device-Specific Android Camera/Gallery Runtime & APK Signature Verification (`v0.0.4`):** No physical/emulator Android device was booted, and `dalili-0.0.4-arm64.apk` on Desktop wasn't run through `apksigner`/`aapt` in this read-only audit (left for Stage 2 build verification).
4. **Original Prescription Image Visual Inspection:** `dalili-telegram-set` photos are no longer present in `Desktop` / `OneDrive\Desktop`, so prompt error examples were cross-checked from `dalili-review.csv` + `raw_benchmark_responses.json` + `raw_benchmark_responses_v2.json`.

---

## 12. Recommended Order of Fixes (Small Safe Batches)

1. **Batch 1 — Security, Git Hygiene & Critical Worker Bugfixes (Low Risk, High Impact, Worker Deploy):**
   * Rotate `ADMIN_KEY` via `wrangler secret put ADMIN_KEY`, remove hardcoded `dalili-admin-2026` from `wrangler.toml` & `index.ts`, switch `/admin` login to `POST`, escape HTML errors (`F01`, `F07`).
   * Fix `admin_html.ts:67-78` broken SSR failures table + stale LNF text (`F07`).
   * Remove `dist <= 2` spurious `suggested_medicines` hints on `confirmed` items (`F02`), clear `written_instructions` on `unclear`, fix `isMalformed` `< 3` chars for short valid tokens like `D3`/`Zn` (`F11`), and fix CORS `Access-Control-Allow-Headers` (`F09`).
   * Update `.gitignore` for `telegram_tool/raw_benchmark_responses*.json` and delete stray `=` (`F15`).
   * *Verification:* `cd worker && npx tsc --noEmit`, `npx vitest run tests/worker.test.ts tests/worker.libyan_matcher.test.ts` + new unit tests for `/admin`, `/api/status`, `/api/feedback`.

2. **Batch 2 — Prompt & Schema Refinement + Benchmark Measurement (Worker Deploy):**
   * Apply approved prompt updates (baby milk/cosmetics/IV fluids, Arabic lines, honest abbreviations, fix `MEDICINE_DETAILS_SYSTEM_PROMPT` `"Verified database details"`, remove `"elderly only"`, drop dead `audio_summary`/`short_explanation` from schemas) (`F04`).
   * Fix Deep Mode (`F08`): consume `deep_limit` only on success, fix index-based merge, optimize `/api/status` KV reads (`F09`), fix timeout retry & message (`F10`), restrict `test_*` overrides (`F12`).
   * *Verification:* `tsc`, Worker unit tests, deploy with rollback ID, then re-run 60-image benchmark (once user provides/points to image folder, 6s interval, stop on 429) for before/after `[MEASURED]` comparison.

3. **Batch 3 — Flutter App Clinical UX, Dark Mode & Retry Fixes (`0.0.5+5`, New APK Build):**
   * Display `written_instructions`, `warning_note`, and `suggested_medicines` on prescription cards/details; remove unsafe `"full glass of water"` fallback; fix `ApiService` leak (`F03`, `F14`).
   * Fix Dark Mode colors across `MedicineBoxCard`, `HomeScreen`, `FeedbackWidget`, `ArabicLoadingIndicator`, `RetakeGuidanceCard` (`F06`).
   * Wire true Retry (resubmit cached image) and optional Deep Mode trigger on `isHard == true` (`F05`).
   * Fix `DeviceService` persistence (`SharedPreferences`), unguarded `_loadFromHistory`, stale `"بطاقة برتقالية"` & `'0.0.3'` texts, and remove unneeded `READ_MEDIA_IMAGES` manifest permission (`F13`, `F14`).
   * *Verification:* `flutter analyze`, `flutter test` (including new Dark Mode + Retry + Details tests), build `0.0.5+5`, verify with `apksigner` & `aapt`, copy arm64 APK to Desktop.

4. **Batch 4 — Test Suite Modernization & Repo Cleanup (Zero Production Risk):**
   * Update/prune the 33 obsolete React/M1/M2 challenge tests and remove unused legacy React/Capacitor files (`src/`, `public/`, `api/`, old APKs) once Worker & Flutter test coverage is complete (`F16`).

---

## 13. Honest Overall Opinion

1. **Biggest Risk to Reading Accuracy:** Right now, the combination of **`PRESCRIPTION_SYSTEM_PROMPT` ignoring non-drug products & Arabic-written items**, **overly eager abbreviation expansion**, and **the matcher injecting random Levenshtein distance $\le 2$ brand names (`XABAN`, `Exelon`, `Axid`) into `suggested_medicines` on already-confirmed items** causes the most avoidable medical reading errors.
2. **Biggest Risk to Stability & Quota:** **Exposed `ADMIN_KEY` (`dalili-admin-2026`) in Git**, **unverified `[[ratelimits]]` warning** leaving `/api/feedback` and `/api/status` unprotected (plus 6 KV reads per status check), and **Deep Mode's 9-call worst-case amplification** (coupled with consuming KV quota even on Gemini 503 failures).
3. **Biggest Risk to User Experience:** In the Flutter app, **patients tapping a prescription item cannot see their doctor's `written_instructions` or `warning_note`**, and can instead be shown **hardcoded oral-tablet advice (`"full glass of water"`)** or **unreadable dark-navy text in Dark Mode**, while hitting **Retry on an error forces them to retake the photo from scratch**. Fixing Batch 1 + Batch 3 will immediately make the live product significantly safer and cleaner even before further prompt tuning.
