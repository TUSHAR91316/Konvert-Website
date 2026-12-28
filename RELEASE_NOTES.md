# 🚀 Konvert Release Notes & Changelog

All notable changes, new capabilities, architectural improvements, and bug fixes for every public release of **Konvert** are documented in this file.

---

## 📌 Version 1.7.3 (Current Release)

Six new PDF tools, plus a round of fixes: files end up where the app says, photos keep their quality, and images you convert to PDF never leave your phone.

> ⚠️ **Install this version by hand.** In 1.7.2 and earlier, **Install Update** may not open Android's installer. Download `app-release.apk` below and open it over your current app; your settings and history are kept. Later updates can use the button again.

### ✨ New PDF Tools
Find them under **Tools**. All but PDF → Images need your server, **updated to this version**.
- **PDF → Office**: turn a PDF into **Word, Excel, Text or RTF**. Word and RTF files keep the look of the page, but tables arrive as loose text. Use Excel for tables: it reads the ones with visible lines, one sheet each.
- **PDF → Images**: save every page as **PNG or JPG**, on your phone.
- **Compress PDF**: shrinks the pictures inside a PDF while text stays sharp. Choose **Balanced** or **Smallest**.
- **Protect PDF**: adds a password (AES-256). A forgotten password can't be recovered.
- **Unlock PDF**: removes a password you know, or limits on printing and copying.
- **Searchable PDF**: adds text you can search and copy to scanned pages, without changing how they look. It reads printed text in the Latin alphabet, and works best in English.
- **ODS and CSV** files can now be converted to PDF.

### 🔒 Privacy & Security
- **Images stay on your phone**: converting one image to PDF used to try your server first. Image → PDF now always runs on the device, and always follows the page size and orientation you choose.
- **Self-hosted servers are better protected**: requests over the upload limit are refused before they are written to disk, and the setup guides now include an API key. **If your server has no `KONVERT_API_KEY`, please set one**: your tunnel address is public.
- **Clearer wording**: the app no longer says that signing in syncs your history. History is stored only on your device.

### 🐛 Bug Fixes
- **Compress**: results are now saved to your output folder and added to your Library, instead of staying in a temporary folder that Android can clear. A second result no longer overwrites the first.
- **Batch Convert and Compress keep full resolution**: photos were quietly scaled down to about 1920×1080.
- **Target file size**: Konvert now also reduces the image dimensions to reach your limit (needed for PNG), and tells you when a limit can't be reached.
- **Several documents at once**: every selected document is converted, not just the first. If one fails, the rest still convert and the screen names the one that failed.
- **In-app updates**: added the permission Android needs to open the installer, with an **Open Web** button if it can't open.
- **Page numbers on cropped PDFs**: numbers and watermarks are placed inside the visible page. *(Server update needed.)*
- **Many photos to one PDF**: JPEG photos use far less memory.
- **Split PDF**: a very large page number no longer freezes the app.
- **Convert**: a web page sent back by a proxy or login screen is no longer saved as a PDF, and files can't be removed while converting.
- **Sign-up**: your full name is now saved to your account.

### 🛠️ For Self-Hosters
- **Update your backend** for the new PDF tools: `docker compose pull && docker compose up -d`. If the app says "Your server is too old for this tool", this is the fix.
- Set `KONVERT_API_KEY` in `.env`, then enter the same key in the app under **Settings → Backend**.

### ✅ Testing
- **392 app tests** and **75 backend tests** pass.

---

## 📌 Version 1.7.2

### ✨ New: Image → Text (OCR)
- **Tools → Image → Text**: pick a photo, screenshot or scan and tap **Extract text**. Konvert reads the printed text with Google ML Kit **on your phone**: the image is never uploaded and it works offline.
- The text appears in a selectable box with a word count. **Copy** puts it on the clipboard; **Save as .txt** saves it to your output folder and adds it to your history.
- Reads Latin-alphabet languages (English, Spanish, French, German, Portuguese and more). Available on Android and iPhone.

### ✨ New: Batch Convert
- **Tools → Batch Convert**: pick as many JPG, PNG, WEBP or HEIC images as you like and convert them all to **JPG, PNG or WEBP** in one go, with a quality slider for JPG and WEBP.
- Shows progress as it goes ("Converting 3 of 10…"). Files keep their names (`IMG_2041.heic` → `IMG_2041.jpg`) and never overwrite an existing file. If one image can't be read, the rest still convert and the screen lists which ones failed and why.
- Every converted image is added to your history.

### ⚡ Faster
- **Home screen and history**: the history is indexed by date, and the home screen loads only your three newest conversions instead of the whole list. "Remove missing" checks files in parallel.
- **Watermarks on long PDFs**: your server now builds the watermark once per PDF and reuses it for every page of the same size.
- **Server status checks**: lighter and quicker; the server's detailed status no longer holds up other requests while it measures CPU load.

### 🐛 Bug Fixes
- **Word, Excel, PowerPoint and text files failed to convert on the server**: the LibreOffice command used an option LibreOffice 25.2 rejects, so every office conversion through the server failed. **Self-hosters: update your backend** (`docker compose pull && docker compose up -d`).

### 📦 Download Size
- The APK is now **90.9 MB** (was 63.9 MB). Almost all of the difference is Google's text-recognition engine, which ships inside the app so Image → Text works offline and never uploads your images.

### 🛠️ For Self-Hosters
- `backend/docker-compose.yml` now pulls the pre-built image `ghcr.io/tushar91316/konvert-backend:latest` instead of building it on your machine (use `build: .` again for local development).

### ✅ Testing
- **368 app tests** (up from 341): **95.9%** line coverage. New tests cover Image → Text, Batch Convert and both new services.
- **50 backend tests** pass.

---

## 📌 Version 1.7.1

### ✨ New: PDF Page Splitter
- **Tools → PDF TOOLS → Split PDF**: pick a PDF, enter pages like `1-3, 5` (or leave empty for all), and choose **One PDF** or **Separate files**.
- **Lossless on your backend** via the new `POST /split-pdf` endpoint (separate files arrive as a ZIP and are unpacked into a `split_<time>` folder). **Works offline** too: pages are rendered on-device (text not selectable, like the offline merge).
- Page ranges are checked as you type; out-of-range pages, encrypted PDFs and corrupt files get clear error dialogs. Each output file is added to the Library.
- Self-hosters: update the backend container to get `/split-pdf`; `MAX_SPLIT_FILES` (default 500) caps how many separate files one request may produce.

### ✨ New: Organize PDF (Rotate, Reorder, Remove)
- **Tools → PDF TOOLS → Organize PDF** shows a thumbnail of every page. Drag the handle to reorder, tap ↻ to rotate a page 90° clockwise (or **Rotate all**), tap 🗑 to remove it, and **Reset** to start over.
- **Lossless on your backend** via `POST /organize-pdf` (pages are copied, not re-rendered). **Works offline**: pages are rendered on-device (text not selectable).

### ✨ New: Watermark & Page Numbers
- **Tools → PDF TOOLS → Watermark PDF**: add a diagonal text watermark (type your own or tap CONFIDENTIAL / DRAFT / COPY / SAMPLE) and/or page numbers as "Page 1 of 9", "1 / 9" or "1", centred or on the right.
- **Vector text on your backend** via `POST /stamp-pdf`; **works offline** by rendering the pages on-device and drawing the text on top.
- Watermarks use the built-in Helvetica font, so Latin letters, digits and punctuation are supported (up to 60 characters); other scripts are flagged as you type instead of producing missing glyphs.

### ✨ New: Connection Test
- **Settings → Backend → TEST CONNECTION** checks the URL and key as typed (before you save) in five steps: the address itself (https, `localhost` on a phone, `10.0.2.2` off the emulator), whether the server answers `/health` (ngrok error codes such as `ERR_NGROK_3200` are recognized), the API key, server CPU/RAM/disk, and CORS headers.
- Every warning or failure comes with a specific fix, e.g. "start the server with `docker compose up -d`" or "the key must match `KONVERT_API_KEY` exactly".

### ✨ New: Library Search & Category Filtering
- Both the **Library** screen and **Files** tab now include a filename search bar (multi-term, case-insensitive) and category filter chips (**All**, **PDF**, **Images**, **Documents**).

### ✨ New: Signal UI & Remember Me
- **Signal UI**: Added an optional **Signal** interface alongside **Classic** Precision Slate, switchable in **Settings → Appearance** (`UiRoot`).
- **Remember Me**: Added a saved "Remember me" choice on the sign-in screen.

### ✨ Maximize Quality now does something
- The **Maximize Quality** switch on the Convert screen was display-only. **On** (default): images are embedded at full resolution and offline merges render at 220 DPI. **Off**: images are downscaled to 1600 px JPEGs for much smaller PDFs, and offline merges render at 150 DPI.

### 🐛 Bug Fixes
- **Image compression**: PNG, WebP and HEIC images no longer crash (debug) or get saved as JPEG data with the wrong extension (release); the output keeps its format. Target-size compression no longer throws away a good result when a later step fails.
- **Offline PDF merge**: merged pages are now the original page size; they were about twice as large because raster pixels were used as PDF points.
- **Page setup**: the Page Size (A4 / Letter) and Orientation choices now apply to Images → PDF; they were ignored before.
- **Theme toggle**: the first tap on the dashboard theme button now works when the app follows the system theme, and the Settings switch shows the theme actually on screen.
- **Library & dashboard**: refresh automatically after a conversion; "View All →" now opens the Library.
- **Settings**: shows the real platform instead of always "Android"; Auto-Scan can only be turned on once a VirusTotal key is saved.
- **Windows**: file names in uploads, history and status messages are correct on Windows paths.
- **Stability**: leaving the Convert or Compress screen mid-task no longer triggers "setState after dispose"; a single PDF gets a clear "select at least two" message; corrupt history timestamps no longer break the Library; Google sign-out failures no longer block signing out; a Google lightweight-auth failure at startup is now handled.
- **Layout**: fixed overflows in the update dialog title, dashboard status card, featured tool badge and sign-in/sign-up link rows on narrow screens or large text.

### 🛠️ Toolchain & Build Optimization
- Android Gradle Plugin **9.5.1**, Gradle **9.9.0**, Kotlin **2.4.21**, Java **21**.
- Production release APK now uses **R8 minification & resource shrinking** (`isMinifyEnabled`, `isShrinkResources`) plus **Dart `--obfuscate`**, with unused bundled images and `iconsx_plus` fonts removed (**93.1 MB → 60.9 MB** universal APK).
- CI: Flutter **3.47.9**, Java **21**, Python **3.14** (Docker image on Python **3.15-slim**), current major versions of the GitHub Actions used; CI enforces **80%** line coverage.
- Updated dependencies (`file_picker` 13.3.2, `material_ui` 1.10.0, `firebase_core` 5.1.0, `firebase_auth` 7.0.1, `cloud_firestore` 7.1.0, `pypdf` 7.0.0, `python-multipart` 0.0.33).

### ✅ Testing
- **341 app tests** (up from 30), covering every screen, service, Signal UI, and library filtering: **96.1%** line coverage.
- **50 backend tests** (`backend/test_main.py`, pytest + FastAPI TestClient), run in backend CI.

---

## 📌 Version 1.7.0
*Full Package Upgrade, Live Telemetry, In-App Direct Installer & Hybrid PDF Merge*

### 🌟 Core Highlights
This release upgrades every direct dependency to its latest available version, modernizes Google Sign-In to the new v7 API (Android Credential Manager), bumps the Android build toolchain to Java 17 / Gradle 8.14 / AGP 8.11.1, introduces real-time system hardware telemetry, and adds seamless in-app direct APK updates.

---

### 🚀 Features & Backend Changes

1. 📊 **Real-Time System Hardware Telemetry**
   - **Backend Telemetry Endpoint**: Added `psutil` hardware inspection (`GET /health/details`) reporting real-time CPU %, RAM consumption (used/total MB), and free disk space (GB).
   - **Interactive Status Modal**: Tapping the "SYSTEM STATUS" Bento card opens a real-time telemetry bottom sheet with animated progress bars, live latency ping (ms), and an instant reconnect button.

2. 📲 **In-App Direct Release Downloader & Native Installer**
   - **In-App Streaming**: Replaced external browser redirects with a built-in streaming downloader (`Dio().download`) displaying real-time download progress (`0%` → `100%`).
   - **One-Tap System Installation**: Tapping "Install Update" downloads the `.apk` directly and triggers the native Android package installer prompt via `open_file` — zero manual web browsing or file manager searching required.

3. 🧩 **Lossless Hybrid Multi-PDF Merging**
   - **Automatic Offline Fallback**: Multi-PDF merges process losslessly on the self-hosted backend (`/merge-pdfs`) when connected, and automatically fall back to **100% offline** on-device merging via the `pdf` & `printing` Dart packages when offline.

4. ⚡ **Asynchronous Non-Blocking Document Processing**
   - **Async Subprocess Execution**: Replaced blocking calls with `asyncio.create_subprocess_exec()` in backend LibreOffice handlers so heavy document processing never blocks server health checks or telemetry requests.
   - **Startup Dialog Safety**: Wrapped update checks in `addPostFrameCallback` to avoid cold-launch UI rendering race conditions.

5. 🛠️ **Theme & Storage Persistence**
   - **Theme Mode Persistence**: Persisted `ThemeMode` (`light`/`dark`) in `FlutterSecureStorage` across both the Settings toggle and the top navigation quick-toggle, surviving app restarts.
   - **Dynamic Storage Paths**: Implemented `path_provider` directory resolution and dynamic folder pickers for full Android Scoped Storage compliance.
   - **Emulator Loopback Detection**: Configured `ConfigService` to auto-detect Android emulators (`10.0.2.2:8080`) while preserving `localhost` and Ngrok static domain configurations for physical devices.
   - **Centralized API Constants**: Centralized all endpoint routes, network timeouts, and file size thresholds in `ApiConstants`.

---

### 📦 Major Package Upgrades

| Package | Previous | Now | Purpose |
|---|---|---|---|
| `google_sign_in` | 6.2.2 | **7.2.0** | Migrated to Android Credential Manager API |
| `permission_handler` | 12.0.3 | **13.0.1** | Android 14 granular media permissions |
| `firebase_core` | 4.12.1 | **4.14.0** | Core Firebase SDK modernization |
| `firebase_auth` | 6.5.6 | **6.6.0** | Authentication session stability |
| `cloud_firestore` | 6.7.1 | **6.9.0** | Cloud database sync performance |
| `google_fonts` | 6.3.3 | **8.2.1** | Inter font family typography updates |
| `file_picker` | 10.x | **12.1.1** | Document & image picker (v12 API) |
| `flutter_secure_storage` | 10.3.1 | **11.0.0** | Hardware-backed secure storage with Windows 4.2.2 support |
| `open_file` | 3.x | **4.0.0** | Native Android installer invocation |
| `pdf` | 3.12.0 | **3.13.0** | Offline document rendering & PDF creation |
| `printing` | 5.14.3 | **5.15.0** | Direct rasterization & print engine |
| `dio` | 5.10.0 | **5.11.0** | Streaming HTTP client with Ngrok bypass headers |
| `sqflite` | 2.4.2+1 | **2.4.3** | Local SQLite history database |
| `flutter_image_compress` | 2.5.0 | **2.5.1** | Native image compression algorithms |
| `package_info_plus` | 9.0.1 | **10.2.1** | Updated app metadata platform interface |

---

### 🛡️ Build Toolchain & Deprecation Fixes
- **Gradle** upgraded from 8.11.1 → **8.14**.
- **Java 17 Compatibility**: Upgraded Java source & target compatibility to `JavaVersion.VERSION_17` and `jvmTarget = "17"` in `build.gradle.kts`.
- **Android Gradle Plugin (AGP)** set to **8.11.1**.
- **Kotlin** upgraded to **2.2.20**.
- **compileSdk** set to **37** (required for `permission_handler` v13 / Android 14+).

---

## 📌 Version 1.6.4
*Precision Slate UI, Stability & Error Handling*

* 🎨 **Precision Slate UI**: Slate design system with 1px card outlines, 8-point grid alignment, and Slate-inspired colors.
* 🎨 **Dynamic Accent Colors**: Interactive accent color swatches (Indigo, Blue, Emerald, Red) persisting in secure storage.
* 🧭 **4-Tab Navigation**: Clean bottom navigation (Dashboard, Library, Tools, Settings) with categorized Toolbox.
* 🔢 **Numeric Error Codes**: Structured numeric error codes (`4001`, `5001`, `5002`) with clear explanations and troubleshooting tips.
* 🐛 **Zero Storage Leaks**: Automatic cleanup of temporary `/tmp/outputs/` files upon conversion completion or failure.
* 🐛 **Streamed Large File Transfers**: Replaced in-memory RAM buffering with streaming downloads for 100MB+ files.

---

## 📌 Version 1.6.3
*UI Overhaul — Obsidian Design System*

* 🌌 **Obsidian Theme**: Deep dark backgrounds with electric violet accents and Inter typography.
* 📱 **Bottom Navigation Bar**: Animated bottom navigation with active dot indicators.
* 🔍 **Grouped Library**: Conversion history organized by Today, Yesterday, Last Week, and Older.

---

## 📌 Version 1.6.2
*In-App Notifier & Self-Hosting Integration*

* 🔔 **In-App Update Notifier**: Automatic GitHub release checking.
* 💾 **SQLite Migration**: Local SQLite database for conversion logs.
* 🐳 **Self-Hosting Guide**: Integrated in-app guide for Docker and Ngrok setups.

---

## 📌 Version 1.6.1
*Initial Hybrid Release*

* Initial release of the hybrid on-device + self-hosted Docker conversion architecture with Google Sign-In and local image tools.
