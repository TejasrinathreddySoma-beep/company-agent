"""Speech-to-text with faster-whisper. Runs locally; audio never leaves the machine."""
import io
import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

# Nudges Whisper towards the words employees will actually say.
VOCABULARY = "HR and IT questions: casual leave, sick leave, earned leave, leave balance, WFH, VPN, laptop, ticket, reimbursement, payslip."


class TranscriptionError(RuntimeError):
    """A message that is safe to show to the user."""


@lru_cache(maxsize=1)
def get_model():
    from faster_whisper import WhisperModel
    name = os.getenv("WHISPER_MODEL", "base.en")
    try:
        return WhisperModel(name, device="cpu", compute_type="int8", local_files_only=True)
    except Exception:
        return WhisperModel(name, device="cpu", compute_type="int8")   # first run: download


def transcribe(audio: bytes) -> str:
    if not audio:
        raise TranscriptionError("The recording was empty. Please try again.")
    try:
        model = get_model()
    except Exception as error:
        raise TranscriptionError(f"Couldn't load the speech model. Run: python -m voice.check  ({error})") from error
    try:
        segments, _ = model.transcribe(io.BytesIO(audio), language="en", beam_size=5,
                                       vad_filter=True, initial_prompt=VOCABULARY,
                                       condition_on_previous_text=False)
        text = " ".join(s.text.strip() for s in segments).strip()
    except Exception as error:
        raise TranscriptionError(f"Couldn't read that recording. ({error})") from error
    if not text:
        raise TranscriptionError("I didn't hear anything. Check your microphone and try again.")
    return text
