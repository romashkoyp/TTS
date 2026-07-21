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
    """Split text into chunks based on word count, preserving sentence boundaries."""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks = []
    current_chunk = []
    current_word_count = 0
    
    for sentence in sentences:
        # Count words in this sentence
        sentence_words = len(sentence.split())
        
        # If adding this sentence would exceed the word limit
        if current_word_count + sentence_words > max_words:
            # Save current chunk if not empty
            if current_chunk:
                chunks.append(" ".join(current_chunk))
            # Start new chunk with this sentence
            current_chunk = [sentence]
            current_word_count = sentence_words
        else:
            # Add sentence to current chunk
            current_chunk.append(sentence)
            current_word_count += sentence_words
    
    # Add the last chunk if not empty
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    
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
