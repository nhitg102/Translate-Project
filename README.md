<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="src/ui/assets/logos/logo_white.png">
  <source media="(prefers-color-scheme: light)" srcset="src/ui/assets/logos/logo_black.png">
  <img alt="TNT Translate logo" src="src/ui/assets/logos/logo_black.png" width="260">
</picture>

# TNT Translate

### English–Vietnamese Desktop Translation, OCR & Document Processing

A Windows desktop translation application built with **Python**, **PySide6**, and **Microsoft Translator**, featuring text, image, and document translation in one interface.

**Windows 10/11 (64-bit)** · **Python 3.11** · **PySide6** · **Azure AI Translator**

[Quick Start](#quick-start) · [Features](#features) · [Architecture](#project-structure) · [Development](#development) · [Limitations](#current-limitations)

</div>

---

## Overview

TNT Translate is a desktop application focused on translating between **English and Vietnamese**. It combines cloud-based text translation with local optical character recognition (OCR), document processing, and a PySide6 user interface.

The project includes a **one-click launcher** that can prepare Python 3.11 and the required virtual environments automatically using [uv](https://docs.astral.sh/uv/). A preinstalled Python interpreter is **not required** when using the launcher, although the initial setup requires an internet connection.

> **Project status:** Active development. The core modules and desktop UI are implemented, but a fully packaged Windows installer and complete end-to-end validation on Windows are still pending. Continuous real-time screen translation is **not included** in the current scope.

## Features

| Area | Capabilities |
| --- | --- |
| **Text translation** | English ↔ Vietnamese translation powered by Microsoft Translator. |
| **Image translation** | Extract text from images with RapidOCR (English) or VietOCR (Vietnamese), then translate it. |
| **OCR model management** | Preload both OCR workers in the background and reuse them for image translation and single-region screen capture. |
| **Document translation** | Process `.txt`, `.docx`, and `.pdf` files; use OCR for scanned PDF pages when needed. |
| **Translation history** | Store supported text/image/screen translation results locally using SQLite. |
| **Favorites** | Save frequently used translation entries independently from the regular history list. |
| **Caching** | Combine an in-memory LRU cache with persistent SQLite caching to reduce repeated API requests. |
| **Screen region translation** | Press a configurable global hotkey, select a screen region, and view the translated result in a popup. |
| **Settings** | Configure the preferred language direction and the screen-capture hotkey. |
| **One-click startup** | Download/manage Python through `uv`, install dependencies, and create a desktop shortcut on first setup. |

### Document output formats

| Input | Output | Notes |
| --- | --- | --- |
| `.txt` | `.txt` | Plain-text translation. |
| `.docx` | `.docx` | Attempts to retain document structure; complex formatting should be reviewed. |
| `.pdf` | `.docx` | Extracts selectable text and can OCR scanned pages. **The original PDF layout is not recreated.** |

**Document translations are exported to a user-selected location and are intentionally not added to History or Favorites.**

## Quick Start

### Prerequisites

- Windows **10 or 11**, 64-bit.
- An internet connection for first-time setup, model downloads when applicable, and Microsoft Translator API requests.
- An **Azure AI Translator** resource with a valid API key and region.
- Sufficient disk space for the Python environments, PySide6, PyTorch, and OCR models (plan for several gigabytes during installation).

You do **not** need to install Python or VS Code before using the one-click launcher.

### 1. Get the project

Clone the repository or download and extract its source code. To avoid Windows path-length issues during dependency installation, use a short directory such as `C:\TP`.

### 2. Configure Microsoft Translator

In the project root, create `.env` from the provided template:

```powershell
Copy-Item .env.example .env
notepad .env
```

Set your Azure credentials in `.env`:

```dotenv
TRANSLATION_PROVIDER=microsoft
SOURCE_LANGUAGE=en
TARGET_LANGUAGE=vi
MICROSOFT_TRANSLATOR_KEY=YOUR_AZURE_TRANSLATOR_KEY
MICROSOFT_TRANSLATOR_REGION=eastasia
MICROSOFT_TRANSLATOR_ENDPOINT=https://api.cognitive.microsofttranslator.com
```

Replace the example key and region with the values from **your own Azure resource**. Do not commit or share `.env`.

### 3. Start TNT Translate

Double-click **`TNT Translate.vbs`** in the project root.

On the first launch, the setup process will:

1. Download the `uv` executable when needed.
2. Obtain a compatible Python 3.11 interpreter if none is available.
3. Create the `.venv` and `.venv-vietocr` environments.
4. Install the main application dependencies and the CPU-based VietOCR/PyTorch dependencies.
5. Verify required imports, create a desktop shortcut, and launch the application.

Subsequent launches reuse the installed environments unless the dependency requirements change. The launcher does not reinstall everything on every start.

If Windows blocks `.vbs`, run **`Launch-Translate.cmd`** instead to start the same workflow with a visible console.

For launcher details and recovery instructions, see [`docs/LAUNCHER_UV.md`](docs/LAUNCHER_UV.md).

## Using the Application

1. **Text:** Choose English → Vietnamese or Vietnamese → English, enter text, and translate.
2. **Image:** Select an image, choose the source language, and let the corresponding OCR model extract text before translation.
3. **Document:** Open a `.txt`, `.docx`, or `.pdf` file, translate it, and use **Save** to export the result.
4. **History & Favorites:** Revisit saved translations and mark useful entries as favorites.
5. **Screen region:** Use the configured hotkey (default: `Ctrl+Shift+T`), select a region, and read the translation popup. This is **one-shot capture**, not continuous real-time translation.

OCR models are loaded asynchronously. The first recognition request may take longer if its model is still initializing. Scanned documents and images containing many text lines may also require more processing time.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Desktop UI | Python, PySide6, Qt Designer `.ui` files, Qt Style Sheets |
| Translation | Microsoft Translator REST API, Requests |
| English OCR | RapidOCR, ONNX Runtime |
| Vietnamese OCR | RapidOCR text detection, VietOCR, PyTorch CPU |
| Documents | python-docx, pypdf, PyMuPDF |
| Storage & caching | SQLite, in-memory LRU cache |
| Screen capture | MSS, Windows global hotkeys |
| Setup | `uv`, PowerShell, Windows Script Host |
| Testing | Python `unittest` |

## Project Structure

```text
Translate-Project/
├── src/
│   ├── main.py                 # Application entry point
│   ├── config.py               # Environment-based configuration
│   ├── translator/             # Translation provider integration
│   ├── core/                   # Translation orchestration
│   ├── cache/                  # In-memory cache
│   ├── storage/                # SQLite cache, history, and favorites
│   ├── ocr/                    # English and Vietnamese OCR engines
│   ├── services/               # OCR and translation pipelines/workers
│   ├── document/               # Document processing and scanned PDF OCR
│   ├── capture/                # Screen capture helpers
│   └── ui/                     # PySide6 views, controllers, and assets
├── tests/                      # Automated and manual tests
├── scripts/
│   ├── benchmarks/             # Performance measurements
│   └── diagnostics/            # Developer diagnostics
├── requirements/               # Dependencies organized by component
├── tools/launcher/             # uv installer, runner, and shortcut tools
├── docs/                       # Setup, launcher, and project guides
├── data/                       # Local SQLite data (not committed)
├── .env.example                # Safe configuration template
├── requirements.txt            # Main application requirements
├── requirements-vietocr.txt    # Separate Vietnamese OCR requirements
├── TNT Translate.vbs           # One-click startup
├── Launch-Translate.cmd        # Console-based startup
└── Repair-Environment.cmd      # Repair/reinstall required packages
```

The application uses **two Python virtual environments**:

- **`.venv`** — desktop UI, translation, document processing, and RapidOCR.
- **`.venv-vietocr`** — Vietnamese OCR and its PyTorch dependencies.

Both are generated locally and must not be committed to version control.

For a more detailed layout, see [`docs/CAU_TRUC_DU_AN.md`](docs/CAU_TRUC_DU_AN.md).

## Development

### Run from PowerShell

After completing the launcher setup, open PowerShell in the project root:

```powershell
.\.venv\Scripts\python.exe -m src.main
```

### Run automated tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Some UI tests require a working Qt/Windows environment and may be skipped elsewhere. Automated unit tests do not replace manual validation of OCR models, the Azure API, global hotkeys, and file exports.

### Repair a local installation

Close the app, then double-click:

```text
Repair-Environment.cmd
```

This reruns environment setup without intentionally deleting your existing virtual environments or local translation data. See [`docs/SETUP.md`](docs/SETUP.md) for manual installation alternatives.

## Configuration and Data Safety

- Keep **`MICROSOFT_TRANSLATOR_KEY`** in your local `.env` file. **Never put API keys in source code or Git commits.**
- Local translation cache, History, and Favorites are stored in `data/translator.db`. The database and its SQLite `-wal`/`-shm` companion files are excluded from Git.
- Translation requests are sent to **Microsoft Translator** over the network. Do not assume entered text remains entirely on the local machine.
- The OCR engines run locally once their dependencies and model files are available; any initial model downloads require connectivity.
- **Do not distribute a public desktop build containing a private Azure subscription key.** A protected backend or per-user credentials are needed for a production release.

## Troubleshooting

| Issue | What to try |
| --- | --- |
| App does not start from the icon | Run `Launch-Translate.cmd` to see setup or startup errors. Check `.launcher/logs/startup-error.log` for hidden-launch failures. |
| Missing Azure credentials / HTTP 401 | Check `MICROSOFT_TRANSLATOR_KEY`, `MICROSOFT_TRANSLATOR_REGION`, and your Azure resource configuration in `.env`. |
| Dependency installation fails | Run `Repair-Environment.cmd`; confirm an internet connection and enough free disk space. |
| Windows path-length error | Move the project to a shorter directory such as `C:\TP` and repair the affected environment. |
| Vietnamese OCR starts slowly | Allow the background model preload to finish. The first OCR operation can still be slower than later requests. |
| Global hotkey does not activate | Try another shortcut in Settings; Windows or another application may already be using the selected combination. |
| Scanned PDF output looks different | PDF translation exports to `.docx` and does not promise pixel-perfect reproduction of the source layout. |

## Current Limitations

- **Continuous real-time screen translation is postponed.** The current screen feature translates a manually selected region once per trigger.
- The project currently targets **Windows**; the global hotkey integration is Windows-specific.
- The `uv` launcher prepares the environment online; it is **not** an offline, self-contained Windows installer.
- Large OCR workloads may still be CPU-intensive. Preloading avoids repeated model initialization, not the recognition cost itself.
- PDF exports do not preserve the exact original layout; complex Word formatting may require manual review.
- A fully packaged `.exe` installer, release signing, and broader end-to-end Windows verification remain future work.

## Contributing

Contributions, bug reports, and test cases are welcome within the development team. Please work on a feature branch, include relevant tests where possible, and submit a pull request rather than pushing directly to a protected branch. Never include `.env`, local SQLite databases, virtual environments, or model caches in commits.

## License

**No license file is included in the current project snapshot.** Do not assume that public repository access grants permission to reuse, redistribute, or modify the code. The project maintainers should select and add a license before public distribution.
