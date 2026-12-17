"""Text-to-speech with edge-tts, falling back to the offline system voice (pyttsx3)."""
import asyncio
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

_SPOKEN = {"[EMAIL]": "an email address", "[PHONE]": "a phone number", "[EMPLOYEE_ID]": "an employee ID",
           "[AADHAAR]": "an ID number", "[PAN]": "an ID number", "INR": "rupees"}


def speakable(text: str) -> str:
    """Turn the agent's Markdown answer into something that sounds right read aloud."""
    for token, words in _SPOKEN.items():
        text = text.replace(token, words)
    text = re.sub(r"#(\d+)", r"number \1", text)
    text = re.sub(r"(?m)^\s*(?:[-*>]|#{1,6})\s+", "", text)
    text = re.sub(r"[*`_]", "", text)
    text = re.sub(r"(?<![.!?:,])\s*\n+\s*", ". ", text)
    return " ".join(text.split())


async def _edge(text: str) -> bytes:
    import edge_tts
    audio = bytearray()
    async for chunk in edge_tts.Communicate(text, os.getenv("TTS_VOICE", "en-IN-NeerjaNeural")).stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    if not audio:
        raise RuntimeError("edge-tts returned no audio")
    return bytes(audio)


def _offline(text: str) -> bytes:
    # A separate process, because pyttsx3 is unreliable inside Streamlit's worker threads.
    code = ("import sys, pyttsx3; e = pyttsx3.init(); "
            "e.save_to_file(sys.stdin.buffer.read().decode('utf-8'), sys.argv[1]); e.runAndWait()")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "answer.wav"
        subprocess.run([sys.executable, "-c", code, str(path)], input=text.encode("utf-8"),
                       check=True, capture_output=True, timeout=30)
        return path.read_bytes()


def synthesize(answer: str) -> tuple[bytes, str]:
    """Return (audio bytes, MIME type) for the agent's final answer."""
    text = speakable(answer)
    try:
        return asyncio.run(asyncio.wait_for(_edge(text), timeout=15)), "audio/mpeg"
    except Exception as error:
        print(f"[tts] edge-tts unavailable ({type(error).__name__}), using the offline voice")
        return _offline(text), "audio/wav"
