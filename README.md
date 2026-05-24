# Playwright SUNAT CPE Downloader

[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/playwright-v1.58.0-emerald.svg)](https://playwright.dev/python/)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](https://opensource.org/licenses/MIT)

A high-performance, multi-threaded desktop application designed to capture authentication sessions from Peru's tax agency (**SUNAT**) portal and orchestrate concurrent bulk downloads of **CPE (Comprobantes de Pago Electrónicos)** XML receipt ZIPs.

Built with **CustomTkinter** for a premium modern Slate/Indigo dark user interface, **Playwright** for automated session interception, and python's **ThreadPoolExecutor** for concurrent network operations.

---

## 🌟 Key Features

*   🔒 **Automated Session Capture**: Automatically launches a headless or visible Chromium instance using Playwright, signs in with RUC/User/Password credentials, and intercepts the secure REST API `Authorization` header and cookies in real-time.
*   ⚡ **High-Speed Concurrent Downloads**: Leverages a robust multithreaded architecture to download XML zip archives concurrently. Download speeds are configurable via thread control.
*   🎨 **Premium Dark Mode GUI**: A responsive dark interface crafted using CustomTkinter, featuring real-time download logs, active progress metrics, page-by-page progress bars, and custom dialog configurations.
*   💾 **Resilient Error Logging & Reporting**: Safely generates structured CSV download reports on completion and includes auto-resumption capabilities (allowing you to restart downloading from the last stopped page).
*   ⚙️ **Environment Isolation**: Supports `.env` pre-loading for development and execution parameters.

---

## 🛠️ Architecture & Tech Stack

```mermaid
graph TD
    A[CustomTkinter GUI] -->|Input Credentials| B(Playwright Scraper)
    B -->|Launch Browser| C[SUNAT Portal]
    C -->|Intercept Authorization Token & Cookies| D[Auth Interceptor]
    D -->|Extract Session Data| E[Thread Manager]
    E -->|Distribute Pages| F[ThreadPoolExecutor]
    F -->|Concurrent HTTP Requests| G[SUNAT REST API]
    G -->|Save ZIP Files| H[Local Storage]
    F -->|Write Report| I[download_report.csv]
```

*   **Core Logic**: Python 3.8+
*   **Authentication Interceptor**: Playwright (Python Sync API)
*   **Concurrence Model**: `concurrent.futures.ThreadPoolExecutor`
*   **UI Engine**: CustomTkinter (Tkinter Wrapper)
*   **HTTP Engine**: Requests (with `urllib3` retry strategies)

---

## 🚀 Getting Started

### Prerequisites

Ensure you have Python 3.8+ installed on your computer.

### 1. Clone the Repository
```bash
git clone https://github.com/LuisUmina/playwright-sunat-cpe-downloader.git
cd playwright-sunat-cpe-downloader
```

### 2. Set Up a Virtual Environment
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Install Playwright Browsers
Initialize Playwright dependencies and the required Chromium channel:
```bash
playwright install chromium
```

### 5. Configure Credentials
Copy the example environment file and fill in your parameters:
```bash
cp .env.example .env
```
Open `.env` and fill in your SUNAT details:
```env
SUNAT_RUC="your_ruc"
SUNAT_USER="your_sol_user"
SUNAT_PASSWORD="your_sol_password"
```

---

## 💻 Running the Application

### GUI Mode (Recommended)
Launch the desktop interface to configure parameters visually:
```bash
python app.py
```

### CLI Mode (Scripted)
Run the script directly from the command line (reads configurations strictly from the `.env` file):
```bash
python main.py
```

---

## 📦 Compiling to Standalone Executable (`.exe`)

The project contains a pre-configured build script to package the application into a single executable file for Windows using PyInstaller:

```cmd
build_exe.bat
```
The compiled binary will be placed inside the `dist/` directory as `Playwright_SUNAT_CPE_Downloader.exe`.

---

## 📊 Output Format
Downloaded ZIP files will be saved in the directory specified in your settings (`downloads_sunat/` by default), structured page-by-page. A `download_report.csv` file is automatically maintained with the following fields:

| Column | Description |
|---|---|
| `execution_date` | Timestamp when the item was processed |
| `start_date` / `end_date` | Date range of the query |
| `page` / `page_item` | Page index and element index |
| `xml_id` | Unique invoice identifier (`RUC-CPE-SERIE-NUM`) |
| `status` | `DOWNLOADED`, `ALREADY_EXISTS`, `ERROR`, or `SESSION_EXPIRED` |
| `message` | Error trace or success message |

---

*Disclaimer: This project is meant for educational and portfolio demonstration purposes. Ensure compliance with SUNAT terms of service when running automation tools.*
