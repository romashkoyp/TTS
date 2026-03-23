# https://ai.google.dev/gemini-api/docs/rate-limits
# https://ai.google.dev/gemini-api/docs/models
# Script gets text from source.txt using Google Gemeni saves result as Russian text to target.txt
# For Gemini 2.5 Pro limits are:
# - Requests per minute (RPM) 5;
# - Tokens per minute (TPM) 250 000 tokens (each token is 3.5 characters);
# - Requests per day (RPD) 100;
# - Maximum response tokens (MRT) 65 536 tokens;
# Script splits text into chunks of 50 000 characters or less.

from google import genai
from google.genai import types
from dotenv import load_dotenv
import os
import re
import logging


# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('translation_gemeni_log.txt', encoding='utf-8'),
        logging.StreamHandler()  # Print to console
    ]
)
logger = logging.getLogger(__name__)

# Limits
RPM = 5
TPM = 250000
RPD = 100
CHUNK_SIZE = 50000
TEXT = 'source.txt'
MODEL = 'gemini-2.0-flash' # gemini-3-pro-preview
SYSTEM_INSTRUCTION = "" \
  "You are professional translator from Finnish to English." \
  "Your task is translate Finnish text to English." \
  "Provide only translation." \
  "Skip any additional explanations or comments, skip references." \
  "Preserve the original formatting, including paragraphs and line breaks." \
""

# Load variables from .env file
load_dotenv()
api_key=os.getenv("GOOGLE_API_KEY")
client = genai.Client(api_key=api_key)

# Read text from the file
def read_text_from_file(text_file) -> str:
    try:
        with open(text_file, 'r', encoding='utf-8') as file:
            logger.info(f'{text_file} successfully opened.')
            return file.read()
    except Exception as e:
        logger.error(f"Error opening '{text_file}': {e}")
        
# Caclulate tokens
def calculate_tokens(chunk) -> int:
    try:
        prompt = [chunk]
        total_tokens = client.models.count_tokens(
            model=MODEL,
            contents=prompt
        )
        return total_tokens.total_tokens
    except Exception as e:
        logger.error(f"Error calculating tokens: {e}")
        return 0

# Function to split text into chunks with 150 000 characters or less using sentence boundaries
def split_text_into_chunks(text, max_chars) -> list[str]:
    try:    
        # Split text into sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)
        chunks = []
        current_chunk = []
        current_char_count = 0

        for sentence in sentences:
            # Count characters in this sentence
            sentence_chars = len(sentence)
            
            # If adding this sentence would exceed the character limit
            if current_char_count + sentence_chars > max_chars:
                # Save current chunk if not empty
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                # Start new chunk with this sentence
                current_chunk = [sentence]
                current_char_count = sentence_chars
            else:
                # Add sentence to current chunk
                current_chunk.append(sentence)
                current_char_count += sentence_chars
        
        # Add the last chunk if not empty
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks
    except Exception as e:
        logger.error(f"Error splitting text into chunks: {e}")

# Function to translate text
def translate_text(chunk) -> str:
    try:    
        response = client.models.generate_content(
            model=MODEL,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION),
            contents=[chunk]
        )
        return response.text
    except Exception as e:
        logger.error(f"Error translating text: {e}")

def main() -> None:
    text = read_text_from_file(TEXT)

    length = len(text)
    logger.info(f"Total characters: {length}")

    tokens = calculate_tokens(text)
    logger.info(f"Total tokens: {tokens}")

    chunk_size = int(length / tokens * CHUNK_SIZE)
    logger.info(f"Chunk size in characters: {chunk_size}")

    chunks = split_text_into_chunks(text, chunk_size)
    logger.info(f"Number of chunks: {len(chunks)}")

    try:
      for i in range(0, len(chunks), 1):
          logger.info(f'Processing chunk {i+1}/{len(chunks)}...')
          logger.info(f"Chunk: {chunks[i][0:30]}...{chunks[i][-30:]}")
          result = translate_text(chunks[i])
          logger.info(f"Result: {result[0:30]}...")
          with open('target.txt', 'a', encoding='utf-8') as file:
              file.write(result)
    except Exception as e:
        logger.error(f"Error processing chunk: {e}")

if __name__ == "__main__":
    main()
    logger.info("Completed!")