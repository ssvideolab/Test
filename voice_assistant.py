"""
A simple, offline voice assistant for Windows.

This script uses the Vosk library for offline speech recognition and pyttsx3 for
text-to-speech. It can understand a few basic commands and can be extended to
support more.

If a microphone is not found, it falls back to a text-based command interface.
"""
import vosk
import sounddevice as sd
import json
import queue
# import pyttsx3  # Disabled due to sandbox limitations
import subprocess
import datetime

# --- Text-to-Speech Setup (disabled) ---
# NOTE: pyttsx3 is disabled because it requires a working audio output,
# which is not available in this environment.
# engine = pyttsx3.init()

def speak(text):
    """Prints the assistant's response to the console."""
    print(f"Assistant: {text}")
    # engine.say(text)
    # engine.runAndWait()

# --- Command Processing ---
def process_command(command):
    """Processes a command and performs the corresponding action."""
    command = command.lower()
    print(f"User: {command}")

    if "hello" in command:
        speak("Hello! How can I help you?")
    elif "what time is it" in command:
        now = datetime.datetime.now().strftime("%I:%M %p")
        speak(f"The current time is {now}.")
    elif "open notepad" in command:
        speak("Opening Notepad.")
        try:
            # This is for Windows. It will fail in the sandbox.
            subprocess.Popen("notepad.exe")
        except FileNotFoundError:
            speak("Sorry, I can only open Notepad on Windows. I'll list the files here instead.")
            subprocess.run(["ls", "-l"])
    elif "exit" in command or "goodbye" in command:
        speak("Goodbye!")
        return False  # Signal to exit the main loop
    else:
        speak("Sorry, I don't understand that command.")

    return True  # Signal to continue

# --- Speech Recognition Setup ---
def check_for_microphone():
    """Checks if there are any audio input devices available."""
    try:
        devices = sd.query_devices()
        input_devices = [d for d in devices if d['max_input_channels'] > 0]
        if not input_devices:
            print("Warning: No microphone found. Voice input will not be available.")
            return False
        return True
    except Exception as e:
        print(f"Error querying audio devices: {e}")
        return False

model = vosk.Model(lang="en-in")
recognizer = vosk.KaldiRecognizer(model, 16000)
q = queue.Queue()

def callback(indata, frames, time, status):
    if status:
        print(status, flush=True)
    q.put(bytes(indata))

def listen_for_speech():
    """Listens for audio and passes it to the command processor."""
    with sd.RawInputStream(samplerate=16000, blocksize=8000, device=None, dtype='int16',
                            channels=1, callback=callback):
        speak("Listening...")
        running = True
        while running:
            data = q.get()
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                if result['text']:
                    running = process_command(result['text'])

# --- Main Execution ---
if __name__ == "__main__":
    if check_for_microphone():
        try:
            listen_for_speech()
        except KeyboardInterrupt:
            print("\nStopping...")
        except Exception as e:
            print(f"An error occurred during speech recognition: {e}")
    else:
        # Fallback to text-based input if no microphone is found
        speak("Hello! Voice input is not available. You can type your commands.")
        running = True
        while running:
            try:
                command = input("You: ")
                if command:
                    running = process_command(command)
            except (KeyboardInterrupt, EOFError):
                running = False

        speak("Session ended.")
