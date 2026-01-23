# FileRadar

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=fff&labelColor=grey&color=yellowgreen)
![Platform](https://img.shields.io/badge/platform-desktop-blue)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](#license)
![GitHub release (latest by date)](https://img.shields.io/github/v/release/WoongyuChoi/FileRadar)

> A lightweight desktop search tool that scans a project folder and lists keyword matches across files — with a double-click snippet preview (IDE-style “Find in Files”).

<figure align="center">
  <img src="https://github.com/user-attachments/assets/03fb0ee0-9015-434d-9772-638b81e4e80b" alt="FileRadar UI" width="80%" />
</figure>

## Overview

**FileRadar** is a PyQt5-based desktop app that searches through a project directory and finds matching lines (e.g., search **"Shiro"** to locate usages across a Spring project). It is designed to be practical and fast to use:

- Folder-wide scan with include/exclude filters
- Case-insensitive search by default
- Optional Regex / Whole-word match
- Non-blocking UI via **QThread**
- Results list with file/line/preview and hit count
- Double-click a result to open a **context snippet** preview
- Export results to CSV and copy selected rows

## Key Features

- **Scope Filtering**
  - Root folder selection (Browse…)
  - Include extensions (comma-separated)
  - Exclude directories (comma-separated)
  - Max file size limit (MB) to avoid scanning huge files

- **Flexible Query Options**
  - Case-insensitive search (default ON)
  - Regex mode
  - Whole-word match
  - Optional dotfile inclusion (files/folders starting with `.`)

- **Results + Snippet Preview**
  - Table view: `File / Line / Preview / Hits`
  - Double-click to open a snippet window with context lines and keyword highlighting

- **Preset Save/Load**
  - Export/import a JSON preset including:
    - UI fields (root path, keyword, filters, options)
    - App defaults (include/ext, exclude dirs, max size, encoding candidates)

- **CSV Export / Copy Selected**
  - Save results as UTF-8 CSV (with BOM for Excel compatibility)
  - Copy selected rows as tab-separated text

## Project Layout

```
file_radar/
  ├─ gui.py                 # UI event handlers + SearchWorker(QThread) + snippet dialog
  ├─ ui_setup.py            # Pure UI layout (widgets only)
  ├─ utils.py               # File walking, matching, snippet extraction, CSV export
  └─ dialog/
      └─ settings_dialog.py # Basic settings modal
```

## Requirements

- Python **3.10+**
- Desktop environment (Windows/macOS/Linux)
- Packages:
  - `PyQt5`
  - `PyInstaller` (for packaging)

## Setup

1. **Install**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run**
   ```bash
   python .\main.py
   ```

## Build Executable (Windows)

Recommended (single EXE, no console window):
```bash
pyinstaller --onefile --windowed --name FileRadar --icon=favicon.ico --clean main.py
```

If you prefer faster startup (folder-based build):
```bash
pyinstaller --onedir --windowed --name FileRadar --icon=favicon.ico --clean main.py
```

> Note: If `favicon.ico` is not in the current working directory, adjust the path or remove `--icon`.

## Usage

1. **Set Root Path**
   - Click **Browse…** to select your project folder.

2. **Set Filters**
   - **Include Extensions** (example default):
     - `java,kt,kts,groovy,scala,xml,yml,yaml,properties,gradle,md,txt,json,sql,js,jsx,ts,tsx,py,sh,bash,zsh,bat,cmd,ps1,html,css,scss,sass,less,env,ini,conf,cfg,toml,proto,graphql,gql`
   - **Exclude Dirs** (example default):
     - `.git, target, build, node_modules, dist, .gradle, .idea, .vscode`
   - **Max File Size (MB)**
     - Set a limit to avoid slow scans due to very large files.

3. **Search**
   - Enter a keyword (e.g., `Shiro`) and click **Search** (or press Enter).
   - Use options if needed: Regex / Whole word / Include dotfiles.

4. **Review Results**
   - Results appear in the table with file path, line number, preview, and hit count.
   - Double-click a row to open a snippet preview (context lines + highlight).

5. **Export / Copy**
   - **Export CSV** to save results.
   - **Copy Selected** to paste rows into documents or spreadsheets quickly.

## Preset Save/Load

- **Save Preset**: exports a JSON file including settings and current UI fields.
- **Load Preset**: restores the saved configuration.

> **Security Note:** Presets may include local paths. If you share presets, review them before sending.

## Troubleshooting

- **Nothing is found**
  - Check the include extensions list (the file types you want may not be included).
  - If the file is a dotfile (e.g., `.env`, `.gitignore`), enable “Include dotfiles”.
  - If using Regex, verify the pattern is valid.

- **Search feels slow**
  - Reduce include extensions to only what you need.
  - Add heavy types only when necessary: `log, csv, tsv, jsonl, ndjson, ipynb`
  - Lower max file size (MB), and/or expand excluded directories.

- **Some files are skipped**
  - Binary-looking files are skipped automatically (simple null-byte check).
  - Very large files may be skipped if they exceed the max size limit.

## License

This project is licensed under the MIT License.  
See the [LICENSE](LICENSE) file for details.
