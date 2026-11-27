# Handoff Report — Frontend Asset & Requirements Explorer (Requirement R3)

## 1. Observation

### 1.1 Existing Android App Assets
Direct inspection of `android/app/src/main/res/` and `android/app/src/main/AndroidManifest.xml`:

1. **Adaptive Launcher Icons & Drawables**:
   - `android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml`:
     ```xml
     <adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
         <background android:drawable="@color/ic_launcher_background"/>
         <foreground android:drawable="@mipmap/ic_launcher_foreground"/>
     </adaptive-icon>
     ```
   - `android/app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml`: Identical adaptive icon definition for circular launcher icons.
   - `android/app/src/main/res/values/ic_launcher_background.xml`:
     ```xml
     <resources>
         <color name="ic_launcher_background">#006D77</color>
     </resources>
     ```
   - `android/app/src/main/res/drawable/ic_launcher_background.xml`: 108dp x 108dp vector path filled with `#006D77`.
   - `android/app/src/main/res/drawable-v24/ic_launcher_foreground.xml`: Vector drawable containing:
     - Prescription paper sheet with folded corner: path fill `#FFFFFF`, fold fill `#E2E8F0`, document lines `#CBD5E1`.
     - Prescription capsule: Left half Teal `#006D77` (lines 22-24), Right half Amber `#F59E0B` (lines 26-28), Divider `#1D3557` (lines 30-33).
   - Bitmap Mipmap densities:
     - `mipmap-mdpi`: `ic_launcher.png`, `ic_launcher_foreground.png`, `ic_launcher_round.png` (48x48)
     - `mipmap-hdpi`: `ic_launcher.png`, `ic_launcher_foreground.png`, `ic_launcher_round.png` (72x72)
     - `mipmap-xhdpi`: `ic_launcher.png`, `ic_launcher_foreground.png`, `ic_launcher_round.png` (96x96)
     - `mipmap-xxhdpi`: `ic_launcher.png`, `ic_launcher_foreground.png`, `ic_launcher_round.png` (144x144)
     - `mipmap-xxxhdpi`: `ic_launcher.png`, `ic_launcher_foreground.png`, `ic_launcher_round.png` (192x192)

2. **Splash Screens**:
   - `android/app/src/main/res/drawable/splash.png` (3779 bytes)
   - `android/app/src/main/res/drawable/splash_dark.png` (3529 bytes)
   - Density-specific assets:
     - Landscape: `drawable-land-mdpi`, `drawable-land-hdpi`, `drawable-land-xhdpi`, `drawable-land-xxhdpi`, `drawable-land-xxxhdpi`
     - Landscape Night: `drawable-land-night-mdpi`, `drawable-land-night-hdpi`, `drawable-land-night-xhdpi`, `drawable-land-night-xxhdpi`, `drawable-land-night-xxxhdpi`
     - Portrait: `drawable-port-mdpi`, `drawable-port-hdpi`, `drawable-port-xhdpi`, `drawable-port-xxhdpi`, `drawable-port-xxxhdpi`
     - Portrait Night: `drawable-port-night-mdpi`, `drawable-port-night-hdpi`, `drawable-port-night-xhdpi`, `drawable-port-night-xxhdpi`, `drawable-port-night-xxxhdpi`
     - Night root: `drawable-night/splash.png`

3. **App Identity, Colors & Styles**:
   - `android/app/src/main/res/values/strings.xml`:
     - `app_name`: `دليلي الدوائي` (line 3)
     - `title_activity_main`: `دليلي الدوائي` (line 4)
     - `package_name`: `com.dalili.medicationguide` (line 5)
   - `android/app/src/main/res/values/styles.xml`:
     - StatusBar Color: `#006D77` (line 16)
     - NavigationBar Color: `#FFFFFF` (line 17)
     - Launch Theme: `android:background="@drawable/splash"` (line 24)
   - `android/app/src/main/res/values-night/styles.xml`:
     - StatusBar Color: `#0E1517` (line 4)
     - NavigationBar Color: `#162124` (line 5)
     - Launch Theme: `android:background="@drawable/splash_dark"` (line 10)

4. **Android Permissions & Intent Queries**:
   - `android/app/src/main/AndroidManifest.xml` (lines 40-58):
     ```xml
     <uses-permission android:name="android.permission.INTERNET" />
     <uses-permission android:name="android.permission.CAMERA" />
     <uses-feature android:name="android.hardware.camera" android:required="false" />
     <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" android:maxSdkVersion="32" />
     <uses-permission android:name="android.permission.READ_MEDIA_IMAGES" />

     <queries>
         <intent>
             <action android:name="android.media.action.IMAGE_CAPTURE" />
         </intent>
         <intent>
             <action android:name="android.media.action.GET_CONTENT" />
             <data android:mimeType="image/*" />
         </intent>
         <intent>
             <action android:name="android.intent.action.PICK" />
             <data android:mimeType="image/*" />
         </intent>
     </queries>
     ```
   - RTL Support: `android:supportsRtl="true"` is enabled in the `<application>` tag (line 9).

---

### 1.2 Arabic Fonts in the Repository & Flutter Engine Requirements
1. **Existing Repo Fonts**:
   - Location: `src/assets/fonts/`
   - Files present:
     - `ReadexPro-Regular.woff2` (400)
     - `ReadexPro-Medium.woff2` (500)
     - `ReadexPro-SemiBold.woff2` (600)
     - `ReadexPro-Bold.woff2` (700)
   - Font generation origin: `scripts/generate-readex-fonts.js` lines 164-167:
     ```javascript
     function buildGlyfTable() {
       // Empty glyph data (both .notdef and space have 0 contours)
       return Buffer.alloc(0);
     }
     ```
     These files are synthetic placeholder WOFF2 fonts with 0 glyph contours used for web testing.
2. **Flutter Font Requirements**:
   - Flutter's text layout engine (`Skia` / `Impeller` / `libtxt`) **does NOT support WOFF or WOFF2** formats.
   - Flutter strictly requires **TrueType (`.ttf`)** or **OpenType (`.otf`)** font files.
   - Windows local fonts verified in `C:\Windows\Fonts`:
     - `C:\Windows\Fonts\tahoma.ttf` and `tahomabd.ttf` (standard Arabic TrueType font)
     - `C:\Windows\Fonts\segoeui.ttf` and `segoeuib.ttf`
     - `C:\Windows\Fonts\arial.ttf` and `arialbd.ttf`
   - For bundling a local font (as requested by R3: "bundled local Arabic font (no network download)"):
     - Valid TrueType Arabic font files (such as `Cairo-Regular.ttf` & `Cairo-Bold.ttf`, or `ReadexPro-Regular.ttf` & `ReadexPro-Bold.ttf`) must be placed in `flutter_app/assets/fonts/`.
     - Registered in `pubspec.yaml` under `fonts:`.

---

### 1.3 Backend API Contracts (`/api/analyze` & `/api/prescription`)
Inspection of `src/services/geminiVision.ts`, `worker/src/index.ts`, `worker/wrangler.toml`, and live deployment:

1. **Host & Base URL**:
   - Cloudflare Worker Live Domain: `https://dalili-medication-guide-worker.dalili-medication.workers.dev`
   - In production APK, Flutter calls this HTTPS endpoint directly.

2. **Medicine Box Analysis Endpoint**:
   - **Method & Path**: `POST /api/analyze` (or `POST /`)
   - **Headers**:
     - `Content-Type: application/json; charset=utf-8`
     - `Accept: application/json`
   - **Request Body**:
     ```json
     {
       "image": "<base64_string_without_prefix>",
       "mimeType": "image/jpeg"
     }
     ```
     *Note*: Worker accepts data URL or raw base64 (it splits by `,` if present: `worker/src/index.ts:430`).
     *Payload limit*: 4MB (`worker/src/index.ts:10`). Returns HTTP 413 `PAYLOAD_TOO_LARGE` if exceeded.
   - **Success Response (HTTP 200, `is_clear: true`)**:
     ```json
     {
       "is_clear": true,
       "retake_message": "",
       "confidence": "high", // "high" | "medium" | "low"
       "evidence_text": "Panadol Extra 500mg Paracetamol",
       "medicine_name_ar": "بانادول إكسترا",
       "medicine_name_en": "Panadol Extra",
       "active_ingredient": "باراسيتامول ٥٠٠ مجم + كافيين ٦٥ مجم",
       "uses": [
         "تسكين آلام الصداع والصداع النصفي الشديد",
         "تخفيف آلام المفاصل والعضلات والأسنان",
         "خفض درجات الحرارة المرتفعة ونزلات البرد"
       ],
       "how_and_when": [
         "قرص أو قرصان مع كوب ماء كامل عند اللزوم",
         "يؤخذ بعد الأكل لتجنب اضطراب المعدة"
       ],
       "usage_source": "printed", // "printed" | "common"
       "warnings": [
         "لا تتناول أكثر من ٨ أقراص خلال ٢٤ ساعة",
         "استشر طبيبك أو الصيدلي دائماً للتأكد من الجرعة المناسبة"
       ],
       "audio_summary": "...",
       "error_code": null
     }
     ```
   - **Unclear Image Response (HTTP 200, `is_clear: false`)**:
     ```json
     {
       "is_clear": false,
       "retake_message": "لم نتمكن من التعرف على بيانات الدواء من الصورة. يرجى إعادة التصوير في مكان ذي إضاءة جيدة والتركيز على العلبة.",
       "confidence": "low",
       "evidence_text": "",
       "medicine_name_ar": "",
       "medicine_name_en": "",
       "active_ingredient": "",
       "uses": [],
       "how_and_when": [],
       "usage_source": "common",
       "warnings": [],
       "audio_summary": "",
       "error_code": null
     }
     ```

3. **Prescription Analysis Endpoint**:
   - **Method & Path**: `POST /api/prescription` (or `POST /` with `body.mode === 'prescription'`)
   - **Headers**:
     - `Content-Type: application/json; charset=utf-8`
     - `Accept: application/json`
   - **Request Body**:
     ```json
     {
       "image": "<base64_string_without_prefix>",
       "mimeType": "image/jpeg",
       "mode": "prescription"
     }
     ```
   - **Success Response (HTTP 200, `is_clear: true`)**:
     ```json
     {
       "is_clear": true,
       "retake_message": "",
       "confidence": "high", // "high" | "medium" | "low"
       "evidence_text": "Augmentin 1g 1x2, Panadol 500mg PRN",
       "items": [
         {
           "line_text_as_written": "Augmentin 1g 1 tab q12h",
           "medicine_name_ar": "أوجمنتين ١ جم",
           "medicine_name_en": "Augmentin 1g",
           "active_ingredient": "أموكسيسيلين + حمض الكلافولانيك",
           "confidence": "high", // "high" | "medium" | "low"
           "written_instructions": "قرص كل ١٢ ساعة بعد الأكل لمدة ٧ أيام",
           "short_explanation": "مضاد حيوي واسع المجال لعلاج العدوى البكتيرية"
         },
         {
           "line_text_as_written": "C...fl... 50mg",
           "medicine_name_ar": "كاتافلام ٥٠ مجم (مقترح)",
           "medicine_name_en": "Cataflam 50mg (Suggested)",
           "active_ingredient": "ديكلوفيناك بوتاسيوم",
           "confidence": "low", // "low" for suggested/handwritten reasoning
           "written_instructions": "", // Dosage strictly omitted for suggestions
           "short_explanation": "مسكن ومضاد للالتهاب - احتمال مبني على السياق، راجع الصيدلي"
         }
       ],
       "audio_summary": "...",
       "error_code": null
     }
     ```
   - **Unclear Prescription Response (HTTP 200, `is_clear: false`)**:
     ```json
     {
       "is_clear": false,
       "retake_message": "لم نتمكن من التعرف على بيانات الروشتة من الصورة. يرجى إعادة التصوير في مكان ذي إضاءة جيدة والتركيز على كامل الروشتة.",
       "confidence": "low",
       "evidence_text": "",
       "items": [],
       "audio_summary": "",
       "error_code": null
     }
     ```

4. **Error Structures & Status Codes (`worker/src/index.ts:491-674`)**:
   - `400 Bad Request`: `{"is_clear": false, "retake_message": "...", "error": "BAD_REQUEST", "error_code": "BAD_REQUEST"}`
   - `403 Location Restricted`: `{"is_clear": false, "retake_message": "خدمة التحليل الذكي غير متاحة في هذا النطاق الجغرافي حالياً.", "error": "UPSTREAM_LOCATION_RESTRICTED", "error_code": "UPSTREAM_LOCATION_RESTRICTED", "upstream_status": 403}`
   - `413 Payload Too Large`: `{"is_clear": false, "retake_message": "حجم الصورة كبير جداً (يتجاوز 4 ميجابايت)...", "error": "PAYLOAD_TOO_LARGE", "error_code": "PAYLOAD_TOO_LARGE"}`
   - `429 Rate Limit Exceeded`: `{"is_clear": false, "retake_message": "تم تجاوز حد الاستخدام المسموح...", "error": "RATE_LIMIT_EXCEEDED", "error_code": "RATE_LIMIT_EXCEEDED"}` (Header: `Retry-After: 60`)
   - `500 Server Config / Upstream Error`: `{"is_clear": false, "retake_message": "...", "error": "UPSTREAM_API_ERROR", "error_code": "UPSTREAM_API_ERROR", "upstream_status": 500, "detail": "..."}`
   - `503 Upstream Overloaded`: `{"is_clear": false, "retake_message": "خدمة الذكاء الاصطناعي تحت ضغط مؤقت. يرجى الانتظار بضع ثوانٍ...", "error": "UPSTREAM_OVERLOADED", "error_code": "UPSTREAM_OVERLOADED", "upstream_status": 503}`
   - `504 Upstream Timeout`: `{"is_clear": false, "retake_message": "استغرقت عملية التحليل وقتاً أطول من المتوقع في الخادم (25 ثانية)...", "error": "UPSTREAM_TIMEOUT", "error_code": "UPSTREAM_TIMEOUT", "upstream_status": 504}`

---

### 1.4 Flutter Toolchain Location
- Directory on drive `C:\`: `C:\flutter_windows_3.47.9-stable\flutter\`
- Executable: `C:\flutter_windows_3.47.9-stable\flutter\bin\flutter.bat`

---

## 2. Logic Chain

```
[Observation 1.1: Res directory has full mipmap, drawable, styles, strings]
                     │
                     ▼
[Logic Step 1: Assets can be directly migrated to flutter_app/android/app/src/main/res/]
  - Adaptive launcher icons preserve brand identity (#006D77 + pill capsule)
  - Splash drawables hook into Android launch theme
  - AndroidManifest.xml gets required permissions & RTL support
                     │
                     ▼
[Observation 1.2: Repo has only synthetic WOFF2 fonts; Flutter requires TTF/OTF]
                     │
                     ▼
[Logic Step 2: Bundle a genuine TrueType Arabic font (.ttf) in flutter_app/assets/fonts/]
  - Registered in pubspec.yaml with weights 400 (Regular) and 700 (Bold)
  - Applied as default fontFamily in Material 3 ThemeData
                     │
                     ▼
[Observation 1.3: Worker API is JSON over HTTP POST with Base64 payload < 4MB]
                     │
                     ▼
[Logic Step 3: Implement Flutter HTTP API Client & Image Processing Service]
  - Pick via camera or gallery
  - Compress client-side (imageQuality: 80, max dimension: 1600px) -> file size ~200-400KB
  - Convert to base64, submit to /api/analyze or /api/prescription
  - Parse structured JSON response or friendly Arabic error states
                     │
                     ▼
[Observation 1.1 & Original Request R3: Fresh Material 3, NOT replicating old React UI]
                     │
                     ▼
[Logic Step 4: Architect minimal Phase 1 Flutter UI]
  - Screen 1: Home View with TabBar / Bottom Navigation for 2 modes (علبة دواء / روشتة)
  - Prominent central circular camera FAB for instant capture
  - Screen 2: Results View displaying Medicine Box Cards or Prescription Cards
    * Confirmed cards: Clean teal/white cards with dosage & explanation
    * Suggested/unclear cards: Prominent Amber/Orange warning cards (#FEF3C7, orange border, warning icon)
  - Screen 3: Arabic Loading & Error/Retake Guidance Views (3 tips: lighting, framing, steady hands)
  - Exclude voice/read-aloud, history, saved lists, settings, font size toggles
```

---

## 3. Caveats

1. **Font Source**:
   - The repository currently contains only synthetic WOFF2 fonts. For the Flutter app to render Arabic text properly with the custom font, genuine `.ttf` files (e.g. `ReadexPro-Regular.ttf` & `ReadexPro-Bold.ttf`, or `Cairo-Regular.ttf` & `Cairo-Bold.ttf`) must be placed in `flutter_app/assets/fonts/`. If internet access is unavailable during build, copying standard Arabic TrueType fonts from `C:\Windows\Fonts\` (e.g. `tahoma.ttf` / `arial.ttf`) or generating a valid TTF is fully supported.
2. **Backend Requirement R2 Dependency**:
   - Requirement R2 updates the Cloudflare Worker prompt to return suggested medicines for unclear handwriting with confidence ratings. The Flutter UI model for prescription items must accommodate both confirmed items (confidence `high`/`medium`) and suggested/unclear items (confidence `low` or explicit suggestion markers).
3. **Flutter SDK Path**:
   - The Flutter SDK is currently at `C:\flutter_windows_3.47.9-stable\flutter`. Requirement R1 will map/link or add it to PATH at `C:\flutter`.

---

## 4. Conclusion & Complete Phase 1 Flutter UI Specifications

### 4.1 Asset Migration Plan
When the implementer initializes `flutter_app/`, the following assets must be copied from `android/app/src/main/res/` to `flutter_app/android/app/src/main/res/`:
1. `mipmap-*/` (all densities: `mipmap-hdpi`, `mipmap-mdpi`, `mipmap-xhdpi`, `mipmap-xxhdpi`, `mipmap-xxxhdpi`, `mipmap-anydpi-v26`) containing `ic_launcher.png`, `ic_launcher_round.png`, `ic_launcher_foreground.png`, and `ic_launcher.xml`.
2. `drawable/` and `drawable-v24/`:
   - `drawable/ic_launcher_background.xml`
   - `drawable-v24/ic_launcher_foreground.xml`
   - `drawable/splash.png` and `drawable/splash_dark.png`
   - All `drawable-{land,port}-*` splash density folders.
3. `values/`:
   - `values/ic_launcher_background.xml` (`#006D77`)
   - `values/strings.xml` (`app_name`: "دليلي الدوائي")
   - `values/styles.xml` and `values-night/styles.xml` (setting statusBarColor to `#006D77` and launch background to `@drawable/splash`).

### 4.2 Android Manifest Configuration
In `flutter_app/android/app/src/main/AndroidManifest.xml`:
- In `<application>`:
  - `android:label="دليلي الدوائي"`
  - `android:icon="@mipmap/ic_launcher"`
  - `android:roundIcon="@mipmap/ic_launcher_round"`
  - `android:supportsRtl="true"`
- Required Permissions (under `<manifest>`):
  ```xml
  <uses-permission android:name="android.permission.INTERNET" />
  <uses-permission android:name="android.permission.CAMERA" />
  <uses-feature android:name="android.hardware.camera" android:required="false" />
  <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" android:maxSdkVersion="32" />
  <uses-permission android:name="android.permission.READ_MEDIA_IMAGES" />

  <queries>
      <intent>
          <action android:name="android.media.action.IMAGE_CAPTURE" />
      </intent>
      <intent>
          <action android:name="android.media.action.GET_CONTENT" />
          <data android:mimeType="image/*" />
      </intent>
      <intent>
          <action android:name="android.intent.action.PICK" />
          <data android:mimeType="image/*" />
      </intent>
  </queries>
  ```

### 4.3 Flutter Theme & Typography (`app_theme.dart`)
- **Theme**: Material 3 enabled (`useMaterial3: true`).
- **Color Palette**:
  - Primary Brand Teal: `const Color(0xFF006D77)`
  - Primary Container: `const Color(0xFFE0F2F1)`
  - Secondary Teal/Accent: `const Color(0xFF83C5BE)`
  - Surface Light: `const Color(0xFFF8F9FA)`
  - Warning Amber Surface: `const Color(0xFFFEF3C7)` (for unclear/suggested prescriptions)
  - Warning Amber Border/Icon: `const Color(0xFFD97706)` / `const Color(0xFFF59E0B)`
  - Warning Text: `const Color(0xFF92400E)`
  - Text Primary: `const Color(0xFF1D3557)`
- **Font**:
  - `fontFamily: 'ReadexPro'` (or `'Cairo'`), declared in `pubspec.yaml`.
  - Fallback: System fonts.
- **RTL Setup**:
  ```dart
  MaterialApp(
    title: 'دليلي الدوائي',
    locale: const Locale('ar', 'SA'),
    supportedLocales: const [Locale('ar', 'SA'), Locale('ar')],
    localizationsDelegates: const [
      GlobalMaterialLocalizations.delegate,
      GlobalWidgetsLocalizations.delegate,
      GlobalCupertinoLocalizations.delegate,
    ],
    theme: AppTheme.lightTheme,
    home: const HomeScreen(),
  )
  ```

### 4.4 Navigation & Layout Architecture
- **Single Activity / Scaffold Architecture**:
  - `BottomAppBar` with `floatingActionButtonLocation: FloatingActionButtonLocation.centerDocked`.
  - **Tabs**:
    - Right (RTL Tab 1): **علبة دواء** (Medicine Box mode) — icon `Icons.medication_outlined`.
    - Left (RTL Tab 2): **روشتة طبية** (Prescription mode) — icon `Icons.receipt_long_outlined`.
  - **Center Floating Action Button**:
    - Circular, large (72x72dp touch target).
    - Background: `Color(0xFF006D77)`, Icon: `Icons.photo_camera` (32dp, white).
    - Elevation: 4, subtle shadow.
    - Behavior: Directly opens camera capture (with optional long-press or bottom sheet choice for Gallery).
  - **Quick Capture Action Sheet / Dialog**:
    - Button 1: `التقاط صورة بالكاميرا` (`Icons.camera_alt_outlined`)
    - Button 2: `اختيار صورة من المعرض` (`Icons.photo_library_outlined`)

### 4.5 Image Capture & Compression Service (`image_service.dart`)
- Dependencies: `image_picker: ^1.1.2`, `http: ^1.2.2`.
- Client-side compression applied automatically on capture:
  ```dart
  final ImagePicker picker = ImagePicker();
  final XFile? photo = await picker.pickImage(
    source: source, // ImageSource.camera or ImageSource.gallery
    maxWidth: 1600,
    maxHeight: 1600,
    imageQuality: 80, // High visual fidelity, payload ~250KB (< 4MB limit)
  );
  if (photo != null) {
    final Uint8List bytes = await photo.readAsBytes();
    final String base64Image = base64Encode(bytes);
    // Submit to API
  }
  ```

### 4.6 Cards Specifications

#### 4.6.1 Medicine Box Cards (`medicine_box_view.dart`)
1. **Header Card**:
   - Arabic Trade Name (`medicine_name_ar`) in large bold font (22sp).
   - English Name (`medicine_name_en`) in subtitle font (16sp, LTR).
   - Active Ingredient (`active_ingredient`) chip.
   - Confidence Badge: `واضح` (Green chip if `high`) or `متوسط` (Amber chip if `medium`).
2. **Uses Card (`دواعي الاستعمال`)**:
   - Icon: `Icons.healing_outlined` in teal container.
   - Bulleted list of simple Arabic sentences from `uses`.
3. **Usage & Timing Card (`طريقة وموعد الاستخدام`)**:
   - Icon: `Icons.schedule_outlined`.
   - Usage source badge: `مكتوب على العلبة` (Green) or `الاستخدام الشائع` (Blue).
   - List of items from `how_and_when`.
   - Muted disclaimer: *"هذا الاستخدام الشائع، اتبع تعليمات الطبيب أو الصيدلي دائماً."*
4. **Safety & Warnings Card (`تنبيهات هامة`)**:
   - Icon: `Icons.warning_amber_rounded` in amber container.
   - List of items from `warnings`.
   - Final line: *"استشر طبيبك أو الصيدلي دائماً عند وجود أي استفسار."*

#### 4.6.2 Prescription Cards (`prescription_view.dart`)
1. **Top Advisory Banner**:
   - Teal background container: *"تنبيه: راجع أسماء الأدوية مع الصيدلي قبل الاستخدام"*.
2. **Medicine Item Cards**:
   - **For Confirmed Medicines (`confidence == 'high'` or `'medium'`)**:
     - Background: Clean white card, subtle border.
     - Arabic Name + English Name.
     - Dosage & Instructions: `written_instructions` as written by doctor.
     - Short Explanation: `short_explanation` (e.g. "مضاد حيوي لعلاج الالتهابات").
     - Badge: `مؤكد` (Green/Teal chip).
   - **For Unclear / Suggested Medicines (`confidence == 'low'` or suggested item)**:
     - **Prominent Amber/Orange Warning Card**:
       - Background: `Color(0xFFFEF3C7)` (Soft Amber 50).
       - Border: `Color(0xFFF59E0B)` (Amber 500), 1.5dp width.
       - Icon: `Icons.warning_amber_rounded` in orange.
       - Heading: `دواء غير واضح - مقترح بحذر` or `غير واضح، اسأل الصيدلي`.
       - Extracted handwriting / visible letters: `النص كما كُتب: ...` (monospace font).
       - Inferred possibility / suggestion: `الاحتمال المقترح: ... (ثقة منخفضة)`.
       - **Strict Safety Rule**: No dosage displayed.
       - Mandatory warning label: *"تحذير: هذا الدواء غير مؤكد ومبني على التخمين الذكي. لا تتناوله دون استشارة الصيدلي أولاً."*

### 4.7 Loading & Error/Guidance States
1. **Loading State**:
   - Smooth `CircularProgressIndicator` (Teal `#006D77`).
   - Dynamic message:
     - For box: `جاري قراءة علبة الدواء بالذكاء الاصطناعي...`
     - For prescription: `جاري تحليل خط الطبيب والروشتة بعناية...`
   - Subtext: `يرجى الانتظار بضع ثوانٍ`.
2. **Unclear Photo Card (`الصورة غير واضحة بما يكفي`)**:
   - Amber card with 3 concrete tips:
     1. `💡 الإضاءة: التأكد من وجود إضاءة كافية فوق الدواء دون ظلال.`
     2. `📐 الإطار: إظهار كامل العلبة أو الروشتة في منتصف الشاشة.`
     3. `📱 الثبات: تثبيت اليدين جيداً لمنع اهتزاز الصورة أثناء الالتقاط.`
   - Primary action button: `إعادة التصوير الآن` (opens camera).
3. **Network / Server Error Card**:
   - Friendly message from server (`retake_message` or localized message).
   - Action buttons:
     - `إعادة المحاولة` (retries API call with cached photo).
     - `التقاط صورة جديدة` (clears and opens camera).

### 4.8 Out-of-Scope Exclusions Checklist
The implementer must strictly NOT include:
- ❌ Audio / TTS / Read-aloud summary toolbar.
- ❌ Local database / recent scans history list.
- ❌ Saved medicine cabinet / lists.
- ❌ Settings modal / theme picker / server URL config screen.
- ❌ Font size toggles (A+ / A- buttons).

---

## 5. Verification Method

### 5.1 Verification Commands
1. **Inspect Asset Copies**:
   ```powershell
   Get-ChildItem -Path "c:\Users\PC\Documents\antigravity\fervent-mendel\android\app\src\main\res\mipmap-*" -Filter "ic_launcher*"
   Get-ChildItem -Path "c:\Users\PC\Documents\antigravity\fervent-mendel\android\app\src\main\res\drawable*" -Filter "splash*"
   ```
2. **Verify Worker Endpoint Health**:
   ```powershell
   curl.exe -s https://dalili-medication-guide-worker.dalili-medication.workers.dev/health
   # Expected output: {"status":"ok","service":"dalili-medication-guide-worker",...}
   ```
3. **Verify Prescription Benchmark / Live Verification**:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\test-prescription.ps1
   ```
4. **Verify Flutter Toolchain & Project Creation (Once R1 is performed)**:
   ```powershell
   C:\flutter_windows_3.47.9-stable\flutter\bin\flutter.bat doctor
   cd flutter_app
   C:\flutter_windows_3.47.9-stable\flutter\bin\flutter.bat analyze
   ```

### 5.2 Invalidation Conditions
- Any introduction of out-of-scope features (audio player, history lists, settings modal).
- Replicating the old React UI instead of building a fresh Material 3 interface.
- Using `.woff` or `.woff2` files in Flutter `pubspec.yaml` (will fail at asset packaging).
- Missing `<uses-permission android:name="android.permission.CAMERA" />` or storage permissions in `AndroidManifest.xml`.
- Presenting suggested handwritten medicines without the orange warning card and pharmacist advisory.
