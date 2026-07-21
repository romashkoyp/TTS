# https://github.com/rany2/edge-tts/
# Check edge-tts installed version: python -m pip show edge-tts
# Check edge-tts versions: python -m pip index versions edge-tts
# Delete edge-tts: python -m pip uninstall edge-tts
# Install specific version: python -m pip install edge-tts==VERSION

import re
import os
import sys
import asyncio
import time
import threading
import concurrent.futures
import edge_tts

# Settings
SOURCE_FILE = 'book.txt'
VOICE = "ru-RU-DmitryNeural" #ru-RU-SvetlanaNeural ru-RU-DmitryNeural fi-FI-HarriNeural fi-FI-NooraNeural en-GB-RyanNeural
WORDS_PER_MINUTE = 150
MAX_WORDS_PER_FILE = WORDS_PER_MINUTE * 8
WORKERS = 20
MAX_RETRIES = 3
MIN_FILE_SIZE = 1024  # bytes — valid MP3 is at least ~1KB

# Read text from the file
def read_text_from_file(text_file) -> str:
    try:
        with open(text_file, 'r', encoding='utf-8') as file:
            print(f'{text_file} successfully opened.')
            return file.read()
    except Exception as e:
        print(f"Error opening '{text_file}': {e}")
        sys.exit(1)

def split_text_into_chunks(text, max_words=MAX_WORDS_PER_FILE) -> list[str]:
    """Split text into chunks of ~max_words, never cutting mid-sentence.

    Split hierarchy (preferred → fallback):
      1. Paragraph breaks (double newlines)
      2. Sentence endings (.!?…) followed by uppercase / dialogue dash / quote
      3. Clause boundaries (; , — –) for oversized sentences
      4. Word boundaries (last resort)
    """

    def wc(s: str) -> int:
        return len(s.split())

    def split_sentences(paragraph: str) -> list[str]:
        """Split a paragraph into sentences using Russian-aware rules.

        Splits after .!?… only when followed by an uppercase letter,
        opening quote («"'), or dialogue dash (–—).
        This naturally preserves abbreviations like т.д., г., в.
        because they are followed by lowercase text.
        """
        p = paragraph.replace('...', '…')
        parts = re.split(r'(?<=[.!?…])\s+(?=[А-ЯЁA-Z«"\'(–—\[])', p)
        return [s.strip() for s in parts if s.strip()]

    def split_oversized(sentence: str, limit: int) -> list[str]:
        """Break an oversized sentence on clause boundaries, then words."""
        clauses = re.split(r'(?<=[;,])\s+|\s+(?=[—–]\s)', sentence)
        if len(clauses) > 1:
            parts, buf, n = [], [], 0
            for cl in clauses:
                cw = wc(cl)
                if n + cw > limit and buf:
                    parts.append(' '.join(buf))
                    buf, n = [cl], cw
                else:
                    buf.append(cl)
                    n += cw
            if buf:
                parts.append(' '.join(buf))
            return parts
        # Last resort: hard split on word boundary
        words = sentence.split()
        return [' '.join(words[i:i + limit]) for i in range(0, len(words), limit)]

    # 1. Split on paragraph breaks, then each paragraph into sentences
    paragraphs = re.split(r'\n\s*\n', text.replace('\r\n', '\n'))
    sentences = []
    for para in paragraphs:
        para = ' '.join(para.split())          # collapse whitespace
        if para:
            sentences.extend(split_sentences(para))

    # 2. Accumulate sentences into chunks up to max_words
    chunks = []
    chunk, count = [], 0

    for sent in sentences:
        sw = wc(sent)

        # Oversized single sentence → flush current chunk, then split it
        if sw > max_words:
            if chunk:
                chunks.append(' '.join(chunk))
                chunk, count = [], 0
            chunks.extend(split_oversized(sent, max_words))
            continue

        # Adding this sentence would exceed the limit → start new chunk
        if count + sw > max_words:
            if chunk:
                chunks.append(' '.join(chunk))
            chunk, count = [sent], sw
        else:
            chunk.append(sent)
            count += sw

    if chunk:
        chunks.append(' '.join(chunk))

    print(f"Total chunks: {len(chunks)}")

    return chunks

def is_valid_chunk(filepath: str) -> bool:
    """Check that an MP3 file exists and is not empty/corrupted."""
    return os.path.isfile(filepath) and os.path.getsize(filepath) >= MIN_FILE_SIZE

async def process_text(index: int, text: str, voice: str,
                       total: int, progress: dict, lock: threading.Lock) -> None:
    """Generate a single chunk MP3 with retry and validation."""
    filepath = f"temp_chunk_{index}.mp3"
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(filepath)

            # Validate the generated file
            if is_valid_chunk(filepath):
                with lock:
                    progress['done'] += 1
                    print(f"Chunk {index} OK  [{progress['done']}/{total}]")
                return

            size = os.path.getsize(filepath) if os.path.isfile(filepath) else 0
            raise RuntimeError(f"Output file too small ({size} bytes)")

        except Exception as e:
            last_error = e
            print(f"Chunk {index} attempt {attempt} failed: {e}")
            # Remove bad file so it doesn't block a resume run
            if os.path.isfile(filepath):
                os.remove(filepath)
            if attempt < MAX_RETRIES:
                wait = 2 ** attempt  # 2s, 4s, 8s
                print(f"Retrying chunk {index} in {wait}s...")
                await asyncio.sleep(wait)

    raise RuntimeError(f"Chunk {index} failed after {MAX_RETRIES} attempts: {last_error}")

def run_sync_chunk(index: int, text: str, voice: str,
                   total: int, progress: dict, lock: threading.Lock) -> None:
    """Wrapper to run the async process in a thread-safe way."""
    asyncio.run(process_text(index, text, voice, total, progress, lock))

async def process_batch_async(tasks):
    loop = asyncio.get_running_loop()
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as executor:
        futures = [
            loop.run_in_executor(
                executor,
                run_sync_chunk,
                i,
                task,
                VOICE
            ) for i, task in enumerate(tasks, 1)
        ]
        results = await asyncio.gather(*futures, return_exceptions=True)

    # Collect failures
    failed = []
    for i, result in enumerate(results, 1):
        if isinstance(result, Exception):
            failed.append((i, result))
    return failed

async def amain() -> None:
    text = read_text_from_file(SOURCE_FILE)
    text_chunks = split_text_into_chunks(text)
    total = len(text_chunks)

    # Resume: skip chunks that already have valid MP3 files
    to_process = []
    skipped = 0
    for i, chunk_text in enumerate(text_chunks, 1):
        filepath = f"temp_chunk_{i}.mp3"
        if is_valid_chunk(filepath):
            skipped += 1
        else:
            to_process.append((i, chunk_text))

    if skipped:
        print(f"Resuming: {skipped} chunks already done, {len(to_process)} remaining.")

    if not to_process:
        print("All chunks already generated. Nothing to do.")
        return

    # Thread-safe progress counter
    progress = {'done': skipped}
    lock = threading.Lock()

    start_time = time.time()

    # Build tasks list preserving original indices
    loop = asyncio.get_running_loop()
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as executor:
        futures = [
            loop.run_in_executor(
                executor,
                run_sync_chunk,
                idx,
                chunk_text,
                VOICE,
                total,
                progress,
                lock
            ) for idx, chunk_text in to_process
        ]
        results = await asyncio.gather(*futures, return_exceptions=True)

    end_time = time.time()

    # Report results
    failed = [(to_process[i][0], r) for i, r in enumerate(results) if isinstance(r, Exception)]
    succeeded = len(to_process) - len(failed)

    total_time = end_time - start_time
    minutes, seconds = divmod(total_time, 60)

    print(f"\nDone: {succeeded + skipped}/{total} chunks ready ({skipped} resumed, {succeeded} new).")
    print(f"Time: {int(minutes)}:{int(seconds):02d}")

    if failed:
        print(f"\nFAILED chunks ({len(failed)}):")
        for idx, err in failed:
            print(f"  chunk {idx}: {err}")
        print("\nRe-run the script to retry failed chunks.")

if __name__ == "__main__":
    asyncio.run(amain())
