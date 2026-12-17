# Konvert — Offline PDF Suite, Image Compressor & Private File Converter

<p align="center">
  <img src="readme_icon.png" width="140" alt="Konvert Logo">
</p>

<p align="center">
  <a href="https://github.com/TUSHAR91316/Konvert-Website/releases/latest">
    <img src="https://img.shields.io/badge/Download-Android_APK-10b981?style=for-the-badge&logo=android&logoColor=white" alt="Download Android APK">
  </a>
  <a href="https://konvert-website.vercel.app/">
    <img src="https://img.shields.io/badge/Official-Website-2563EB?style=for-the-badge&logo=vercel&logoColor=white" alt="Official Website">
  </a>
  <a href="https://www.amazon.in/PrivateByte-Labs-Konvert/dp/B0GDRZLHZ7/">
    <img src="https://img.shields.io/badge/Get_it_on-Amazon_Appstore-FF9900?style=for-the-badge&logo=amazon&logoColor=white" alt="Available on Amazon Appstore">
  </a>
</p>

<p align="center">
  <a href="https://github.com/TUSHAR91316/Konvert-Website/releases">
    <img src="https://img.shields.io/github/v/release/TUSHAR91316/Konvert-Website?color=10b981&label=Release&style=flat-square" alt="Latest Release">
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-Proprietary-red?style=flat-square" alt="Proprietary License">
  </a>
</p>

Konvert turns photos into PDFs, trims file sizes, and edits pages directly on Android with no ads or accounts. Need Word, Excel, or PowerPoint exports? Connect the app to your own container instead of uploading to a public site.

---

## What Works Offline (Zero Setup)

- **Images to PDF**: Combine `JPG`, `PNG`, `WEBP`, `HEIC`, and `BMP` into A4 or Letter PDFs (portrait or landscape) on-device.
- **Image Compression**: Compress by quality percentage (e.g. `80%`) or set a target file size ceiling (e.g. `500 KB`) while preserving `PNG`/`WEBP`/`HEIC`/`JPG` formats.
- **PDF Merge, Split & Organize**: Merge multiple PDFs, extract page ranges (`1-3, 5`) into one PDF or one file per page, drag-reorder, rotate, and delete pages.
- **Watermark & Page Numbers**: Stamp diagonal text (`CONFIDENTIAL`, `DRAFT`, or custom text) and `Page 1 of 9` numbering.
- **Searchable Local History & Themes**: Filter saved files by name or category (`All`, `PDF`, `Images`, `Documents`), and switch between **Classic** and **Signal** UI themes.

---

## Optional Self-Hosted Mode (Office Docs & Lossless PDFs)

For `DOC`, `DOCX`, `XLS`, `XLSX`, `PPT`, `PPTX`, `ODT`, `RTF`, and `HTML` — or lossless vector PDF tools — connect the app to your own container:

- **Pre-Built Docker Image**: Pull `ghcr.io/tushar91316/konvert-backend:latest` with no local build step.
- **Instant File Cleanup**: Uploaded files are deleted right after the response finishes streaming.
- **VirusTotal Pre-Scan**: Optional SHA-256 hash check and malware scan (up to 32 MB) before conversion.
- **Connection Test & Live Telemetry**: Built-in 5-step diagnostics (`Settings → Backend → Test Connection`) plus live server CPU, RAM, disk, and latency metrics.

---

## Konvert vs. Typical Web Converters

| | Konvert | Typical Web Converter |
|---|---|---|
| **Images & PDF Tools** | Runs offline on your phone | Uploads every file to a remote server |
| **Office Documents** | Self-hosted Docker container, wiped after transfer | Stored on unknown third-party servers |
| **Ads & Paywalls** | None | Popups, captchas, and daily file limits |
| **Malware Check** | Optional VirusTotal pre-scan | None |
| **History** | Stored locally in SQLite on-device | Lost when you close the tab |

---

## Self-Hosting Quickstart (2 Minutes)

1. Download **`backend.zip`** from the [Latest Release](https://github.com/TUSHAR91316/Konvert-Website/releases/latest) and extract it.
2. Rename `.env.example` to `.env` and add your free static Ngrok credentials from [dashboard.ngrok.com](https://dashboard.ngrok.com/):
   ```env
   NGROK_AUTHTOKEN=your_ngrok_auth_token
   NGROK_DOMAIN=your-static-domain.ngrok-free.app
   ```
3. Start the pre-built stack:
   ```bash
   docker compose up -d
   ```
4. Open **Konvert → Settings → Backend**, paste `https://your-static-domain.ngrok-free.app`, and run **Test Connection**.

For standalone Docker or troubleshooting, see [SELF_HOSTING_101.md](SELF_HOSTING_101.md).

---

## Screenshots

> Add mobile screenshots (`dashboard.png`, `pdf_tools.png`, `compress.png`, `signal_ui.png`) to `screenshots/` and uncomment below once captured from your device.
>
> ```html
> <p align="center">
>   <img src="screenshots/dashboard.png" width="22%" alt="Dashboard">
>   <img src="screenshots/pdf_tools.png" width="22%" alt="PDF Tools">
>   <img src="screenshots/compress.png" width="22%" alt="Compression Studio">
>   <img src="screenshots/signal_ui.png" width="22%" alt="Signal UI">
> </p>
> ```

---

## License

Konvert-Website is **closed-source, proprietary software** governed by the **[Proprietary License (All Rights Reserved)](LICENSE)**. Personal, non-commercial use is permitted; copying, modifying, redistributing, or selling the software is prohibited without written permission from the copyright holder.

### Third-Party Open-Source Notices
While this project is proprietary, the website and bundled backend configuration rely on the following open-source projects, each governed by its own license:

| Component | License | Usage |
|---|---|---|
| **React / React DOM / React Router** | MIT | Web interface and client routing |
| **Vite / Lucide React / jsPDF** | MIT / ISC | Build tooling, UI icons, and browser PDF tools |
| **FastAPI** | MIT | Self-hosted Python REST API backend |
| **Uvicorn / pypdf / psutil** | BSD-3-Clause | ASGI server, PDF operations, and telemetry |
| **LibreOffice (Headless)** | MPL-2.0 | Containerized document conversion runtime |
