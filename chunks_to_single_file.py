# Script to concatenate all audio files which has chunk in their name in a directory into a single mp3 file with 48 kbit/s bitrate.

import os, re
from pydub import AudioSegment

# Get all audio files in the current directory
audio_files = [f for f in os.listdir() if f.endswith('.mp3') and 'chunk' in f]

def extract_num(name):
    m = re.search(r'(\d+)(?=\.mp3$)', name)
    return int(m.group(1)) if m else None

# Sort audio files based on their names (assuming the names are like 'output_1.mp3', 'output_2.mp3', etc.)
audio_files.sort(key=extract_num)

# Initialize an empty audio segment
combined_audio = AudioSegment.empty()

# Load and append each audio file to the combined audio
for audio_file in audio_files:
    audio = AudioSegment.from_mp3(audio_file)
    combined_audio += audio

# Export the final combined audio
output_file = "PÄIVÄKIRJA MATKALTANI VENÄJÄLLÄ Ja käynti Leo Tolstoin luona keväällä 1899.mp3"
combined_audio.export(output_file, bitrate="48k", format="mp3")
print(f"Final audio saved as {output_file}")