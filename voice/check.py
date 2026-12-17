"""Check voice works on this machine, and download the Whisper model before a demo.

    python -m voice.check

Speaks a sentence with TTS, then transcribes that audio with STT.
"""
from .speech_to_text import get_model, transcribe
from .text_to_speech import synthesize

SENTENCE = "How many leave days do I have remaining?"


def main() -> int:
    print("1/3 Loading faster-whisper (the first run downloads about 150 MB)...")
    get_model()
    print("    OK")
    print("2/3 Generating speech...")
    audio, mime = synthesize(SENTENCE)
    print(f"    OK ({'edge-tts' if mime == 'audio/mpeg' else 'offline pyttsx3 voice'}, {len(audio) // 1024} KB)")
    print("3/3 Transcribing that speech...")
    heard = transcribe(audio)
    print(f"    Said:  {SENTENCE}\n    Heard: {heard}")
    print("\nVoice is ready." if "leave" in heard.lower() else "\nTranscription looks wrong. Try WHISPER_MODEL=small.en in .env")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
