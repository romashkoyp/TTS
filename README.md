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

#### Example Voice Presets:
- **Russian (RU)**: `ru-RU-DmitryNeural` (Male), `ru-RU-SvetlanaNeural` (Female)
- **English (US/UK)**: `en-US-AvaNeural` (Female), `en-US-AndrewNeural` (Male), `en-GB-RyanNeural` (Male)
- **Finnish (FI)**: `fi-FI-HarriNeural` (Male), `fi-FI-NooraNeural` (Female)

To list all available voices and languages across all locales, execute:
```bash
edge-tts --list-voices
```

---

## Schematic Workflow

```mermaid
flowchart TD
    subgraph Step1["1. Setup & User Prompt"]
        A1["Run audiobook.py"] --> A2["Check edge-tts PyPI version"]
        A2 --> A3["Prompt User: Book Title & Author"]
        A3 --> A4["Sanitize Output Filename"]
    end

    subgraph Step2["2. Text Ingestion & Smart Chunking"]
        B1["Read Source File (book.txt)"] --> B2["Split Paragraphs (double newlines)"]
        B2 --> B3["Split Sentences (. ! ? … followed by caps)"]
        B3 --> B4["Handle Oversized Sentences (clause/word fallbacks)"]
        B4 --> B5["Group into Chunks (max ~1,200 words)"]
    end

    subgraph Step3["3. Resume Check & Parallel TTS"]
        C1["Scan _temp_chunks/ Directory"] --> C2{"Valid Chunk? (>= 1 KB)"}
        C2 -->|Yes| C3["Skip (Already Done)"]
        C2 -->|No| C4["Queue for TTS Generation"]
        C4 --> C5["ThreadPoolExecutor (20 Workers)"]
        C5 --> C6["Async edge-tts API Request"]
        C6 -->|Failure| C7{"Retries < 3?"}
        C7 -->|Yes| C8["Exponential Backoff Sleep"] --> C6
        C7 -->|No| C9["Abort & Report Failed Chunks"]
        C6 -->|Success| C10["Update CLI Progress Bar"]
    end

    subgraph Step4["4. Merging & Metadata Tagging"]
        D1["Build Sorted _filelist.txt"] --> D2["FFmpeg Concat Demuxer (-c copy)"]
        D2 --> D3["Embed ID3 Tags (title=... artist=...)"]
        D3 --> D4["Generate Final MP3 File"]
    end

    subgraph Step5["5. Cleanup"]
        E1["Verify Final MP3"] --> E2["Delete _temp_chunks/ Folder"]
        E2 --> E3["Audiobook Ready"]
    end

    Step1 --> Step2
    Step2 --> Step3
    Step3 --> Step4
    Step4 --> Step5
```

---

## Installation

### Prerequisites
1. **Python 3.8+**
2. **FFmpeg** installed and accessible in your system `PATH`.
   - **Windows** (via Winget): `winget install FFmpeg`
   - **macOS** (via Homebrew): `brew install ffmpeg`
   - **Linux** (Ubuntu/Debian): `sudo apt install ffmpeg`

### Install Dependencies
Install the required Python packages using `pip`:

```bash
pip install edge-tts requests
```

---

## Usage

1. **Prepare Input File**:
   Place your source text in `book.txt` within the project directory.

2. **Run the Script**:
   ```bash
   python audiobook.py
   ```

3. **Enter Metadata**:
   When prompted, enter the book title and author:
   ```text
   Book name:   My Audiobook
   Author:      John Doe
   ```

4. **Result**:
   The finalized file `My Audiobook - John Doe.mp3` will be created in the current directory.
