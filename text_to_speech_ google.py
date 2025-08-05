from gtts import gTTS

# Specify the path to your text file
file_path = 'file.txt'

# Read text from the file
with open(file_path, 'r', encoding='utf-8') as file:
    text = file.read()

language = 'ru'

tts = gTTS(text=text, lang=language, slow=False)
tts.save("test.mp3")
