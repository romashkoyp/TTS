from google import genai
from dotenv import load_dotenv
import os

# Load variables from .env file
load_dotenv()
api_key=os.getenv("GOOGLE_API_KEY")
client = genai.Client(api_key=api_key)

response = client.models.generate_content(
    model="gemini-3-flash-preview",
    contents="Translate the following English text to French: 'Hello, how are you?'"
)
print(response.text)