# Script to concatenate all audio files which has chunk in their name in a directory into a single mp3 file with 48 kbit/s bitrate.

import os, re
from pydub import AudioSegment

# Get all audio files in the current directory
all_audio_files = [f for f in os.listdir() if f.endswith('.mp3') and 'chunk' in f]

# Filter out empty files and warn the user
audio_files = []
for f in all_audio_files:
    if os.path.getsize(f) == 0:
        print(f"Warning: {f} is empty (0 bytes) and will be skipped.")
    else:
        audio_files.append(f)

def extract_num(name):
    m = re.search(r'(\d+)(?=\.mp3$)', name)
    return int(m.group(1)) if m else None

# Sort audio files based on their names (assuming the names are like 'output_1.mp3', 'output_2.mp3', etc.)
audio_files.sort(key=extract_num)

# Define batch size limit
batch_size = 90

if len(audio_files) <= batch_size:
    # Initialize an empty audio segment
    combined_audio = AudioSegment.empty()
    
    # Load and append each audio file to the combined audio
    for audio_file in audio_files:
        print(f"Processing {audio_file}...")
        try:
            audio = AudioSegment.from_mp3(audio_file)
            combined_audio += audio
        except Exception as e:
            print(f"Error processing {audio_file}: {e}. Skipping.")

    # Export the final combined audio
    output_file = "juliette.mp3"
    combined_audio.export(output_file, bitrate="48k", format="mp3")
    print(f"Final audio saved as {output_file}")
else:
    # Process in batches of 50
    for i in range(0, len(audio_files), batch_size):
        batch = audio_files[i:i + batch_size]
        batch_num = (i // batch_size) + 1
        
        print(f"\nProcessing batch {batch_num} ({len(batch)} chunks)...")
        combined_audio = AudioSegment.empty()
        
        for audio_file in batch:
            print(f"Processing {audio_file}...")
            try:
                audio = AudioSegment.from_mp3(audio_file)
                combined_audio += audio
            except Exception as e:
                print(f"Error processing {audio_file}: {e}. Skipping.")
            
        output_file = f"juliette_{batch_num}.mp3"
        combined_audio.export(output_file, bitrate="48k", format="mp3")
        print(f"Batch {batch_num} audio saved as {output_file}")