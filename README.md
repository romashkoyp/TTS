# Audiobook Generator

A fast, lightweight Python CLI tool that converts a text file into a tagged MP3 audiobook using Microsoft Edge TTS.

## Description

`audiobook.py` takes a raw text file (`book.txt`), intelligently splits it at sentence and paragraph boundaries, and generates audio chunks in parallel using Microsoft Edge's neural text-to-speech engine. Intermediate chunks are merged into a single MP3 file with embedded ID3 metadata (Title and Artist) using FFmpeg, after which temporary files are automatically cleaned up.

### Key Features

- **High-Quality Neural Voice**: Powered by `edge-tts` with support for multi-language voices.
- **Parallel Chunk Generation**: Uses multi-threading for fast audio synthesis.
- **Smart Text Chunking**: Respects paragraph breaks and sentence boundaries without clipping words.
- **Fault-Tolerant & Resumable**: Automatic chunk retries and ability to resume interrupted builds.
- **Metadata Tagging**: Automatically adds Title and Artist ID3 metadata tags via FFmpeg.

### Voice & Language Configuration

The TTS voice and language can be configured by updating the `VOICE` variable near the top of `audiobook.py`:

```python
# audiobook.py (Line 32)
VOICE = "ru-RU-DmitryNeural"
```

#### Example Voice Presets

- **Russian (RU)**: `ru-RU-DmitryNeural` (Male), `ru-RU-SvetlanaNeural` (Female)
- **English (US/UK)**: `en-US-AvaNeural` (Female), `en-US-AndrewNeural` (Male), `en-GB-RyanNeural` (Male)
- **Finnish (FI)**: `fi-FI-HarriNeural` (Male), `fi-FI-NooraNeural` (Female)

To list all available voices and languages across all locales, execute:

```cmd
edge-tts --list-voices
```

---

## Schematic Workflow

```text
================================================================================
                           AUDIOBOOK GENERATOR WORKFLOW
================================================================================

1. Setup & Initialization
   ├── Check Python dependencies (edge-tts version check via PyPI)
   ├── Prompt user for Book Title and Author name
   └── Sanitize inputs to create valid output filename (e.g., "Title - Author.mp3")

2. Text Ingestion & Smart Chunking
   ├── Read source text file ('book.txt') using UTF-8 encoding
   ├── Split text into paragraphs (double newlines)
   ├── Split into sentences (. ! ? … followed by capital letters/quotes)
   ├── Handle oversized sentences (fall back to clauses ;, or word boundaries)
   └── Group sentences into logical chunks (max ~1,120 words per chunk)

3. Parallel TTS Generation (Microsoft Edge Engine)
   ├── Scan intermediate folder ('_temp_chunks/') for valid existing files
   │   ├── Resumes interrupted runs by skipping completed chunks (>= 1 KB)
   │   └── Queues missing/corrupted chunks for synthesis
   ├── Dispatch parallel worker threads (ThreadPoolExecutor up to 50 workers)
   ├── Call async 'edge-tts' API for each chunk (e.g., voice 'ru-RU-DmitryNeural')
   └── Automatic retries with exponential backoff (up to 3 attempts per chunk)

4. FFmpeg Merging & Tagging
   ├── Generate ordered '_filelist.txt' of all generated chunk MP3s
   ├── Stream-copy concat demuxer ('ffmpeg -f concat -c copy') for fast lossless merge
   └── Embed ID3 v2 metadata tags ('title' and 'artist') directly into target MP3

5. Verification & Cleanup
   ├── Verify final merged MP3 size and integrity
   └── Clean up temporary file list / intermediate chunks
```

---

## Windows Setup & Installation Guide

### 1. Install Prerequisites

#### A. Install Python 3.8+

Ensure Python 3.8 or newer is installed on your Windows 11 system.

- **Via Windows Package Manager (winget)**:
  Open **Windows Terminal** (PowerShell or Command Prompt) and run:

  ```powershell
  winget install Python.Python.3.12
  ```

- **Via Microsoft Store or Official Installer**:
  Download Python from [python.org](https://www.python.org/downloads/) and ensure **"Add python.exe to PATH"** is checked during setup.

#### B. Install FFmpeg

FFmpeg is required to concatenate audio chunks and write ID3 metadata tags into the final MP3.

- **Via Winget (Recommended)**:

  ```powershell
  winget install FFmpeg
  ```

  *Note: Restart your terminal window after installation to update environment variables.*
- **Verify FFmpeg Installation**:

  ```powershell
  ffmpeg -version
  ```

---

### 2. Set Up Project Environment

1. **Open Windows Terminal / PowerShell** and navigate to your project directory:

   ```powershell
   cd C:\path\to\TTS
   ```

2. **Create and Activate Virtual Environment** (Recommended):

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   *(If PowerShell displays a script execution error, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once).*

3. **Install Dependencies**:

   ```powershell
   pip install edge-tts requests
   ```

---

## Windows Usage Instructions

### Step 1: Prepare Input Text File

Save your audiobook source text in `book.txt` within the project root directory.
> **Important for Windows Users**: Save `book.txt` using **UTF-8 encoding** (in Notepad: *File -> Save As -> Encoding: UTF-8*) to prevent encoding errors with non-ASCII text.

### Step 2: Run Audiobook Generator

In PowerShell or Command Prompt (with environment activated):

```powershell
python audiobook.py
```

### Step 3: Enter Book Metadata

When prompted, input the book name and author:

```text
==================================================
  Audiobook Generator
==================================================
Checking edge-tts version...
Installed edge-tts version: 6.1.12
Latest edge-tts version:    6.1.12
  -> You have the latest version installed.
--------------------------------------------------

  Book name:   My Audiobook Title
  Author:      Author Name
```

### Step 4: Output & Verification

The tool processes the chunks and merges them into `My Audiobook Title - Author Name.mp3` in the current directory:

```text
[1/4] Reading text...
      12,500 words loaded.
[2/4] Splitting into chunks...
      12 chunks created.

[3/4] Generating audio (12 chunks, 12 workers)...
  [██████████████████████████████] 12/12 | 00:15  Done
      Generation time: 00:15

[4/4] Merging into My Audiobook Title - Author Name.mp3...
      Saved: My Audiobook Title - Author Name.mp3 (18.4 MB)
      Metadata: title="My Audiobook Title", artist="Author Name"

==================================================
  Audiobook ready!
==================================================
```

---

## Troubleshooting & Windows Tips

- **PowerShell Execution Policy Error**:
  If script execution is disabled when running `.\venv\Scripts\Activate.ps1`, open PowerShell and run:

  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```

- **`ffmpeg` is not recognized as an internal or external command**:
  Close and reopen Windows Terminal to refresh system environment variables after `winget install FFmpeg`.
- **Resuming Interrupted Builds**:
  If synthesis is stopped, re-running `python audiobook.py` automatically skips already-generated valid chunks saved in `_temp_chunks/`.
