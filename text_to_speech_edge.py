# https://github.com/rany2/edge-tts/
# Check edge-tts installed version: python -m pip show edge-tts
# Check edge-tts versions: python -m pip index versions edge-tts
# Delete edge-tts: python -m pip uninstall edge-tts
# Install specific version: python -m pip install edge-tts==VERSION

import re
import asyncio
import time
import concurrent.futures
import edge_tts

# Settings
SOURCE_FILE = 'book.txt'
VOICE = "ru-RU-DmitryNeural" #ru-RU-SvetlanaNeural ru-RU-DmitryNeural fi-FI-HarriNeural fi-FI-NooraNeural en-GB-RyanNeural
WORDS_PER_MINUTE = 150
MAX_WORDS_PER_FILE = WORDS_PER_MINUTE * 8
CHUNKS_NUMBER = 0
WORKERS = 20

# Read text from the file
def read_text_from_file(text_file) -> str:
    try:
        with open(text_file, 'r', encoding='utf-8') as file:
            print(f'{text_file} successfully opened.')
            return file.read()
    except Exception as e:
        print(f"Error opening '{text_file}': {e}")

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

    global CHUNKS_NUMBER
    CHUNKS_NUMBER = len(chunks)
    print(f"Total chunks: {CHUNKS_NUMBER}")

    return chunks

async def process_text(index: int, text: str, voice: str) -> None:
    print(f"Generating chunk {index}/{CHUNKS_NUMBER}...")
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(f"temp_chunk_{index}.mp3")
    print(f"Chunk {index} processed and saved")

def run_sync_chunk(index: int, text: str, voice: str) -> None:
    """Wrapper to run the async process in a thread-safe way."""
    asyncio.run(process_text(index, text, voice))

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
        await asyncio.gather(*futures)

async def amain() -> None:
    text = read_text_from_file(SOURCE_FILE)
    text_chunks = split_text_into_chunks(text)

    start_time = time.time()
    await process_batch_async(text_chunks)
    end_time = time.time()

    # print total time taken in format mm:ss
    total_time = end_time - start_time
    minutes, seconds = divmod(total_time, 60)
    
    print(f"All {CHUNKS_NUMBER} chunks processed.")
    print(f"Total time taken: {int(minutes)}:{int(seconds)}")

if __name__ == "__main__":
    asyncio.run(amain())
