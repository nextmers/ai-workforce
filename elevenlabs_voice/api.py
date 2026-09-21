import os
import time

import requests

API_BASE = "https://api.elevenlabs.io/v1"
DEFAULT_MODEL = "eleven_multilingual_v2"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"
MAX_CHUNK_CHARS = 2500
RETRY_ATTEMPTS = 3
RETRY_BACKOFF = 2.0


def _load_dotenv(path: str = ".env"):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def get_api_key() -> str:
    _load_dotenv()
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        raise SystemExit("ELEVENLABS_API_KEY не задан: экспортируйте переменную или создайте .env")
    return key


class ElevenLabsClient:
    def __init__(self, api_key: str | None = None, timeout: int = 120):
        self.api_key = api_key or get_api_key()
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers["xi-api-key"] = self.api_key

    def _request(self, method: str, url: str, **kwargs):
        last_error = None
        for attempt in range(1, RETRY_ATTEMPTS + 1):
            try:
                resp = self.session.request(method, url, timeout=self.timeout, **kwargs)
                if resp.status_code == 429:
                    last_error = f"HTTP 429: {resp.text[:300]}"
                    time.sleep(RETRY_BACKOFF ** attempt)
                    continue
                resp.raise_for_status()
                return resp
            except requests.RequestException as e:
                last_error = str(e)
                if attempt < RETRY_ATTEMPTS:
                    time.sleep(RETRY_BACKOFF ** attempt)
        raise SystemExit(f"Ошибка запроса ElevenLabs ({url}): {last_error}")

    def list_voices(self) -> list[dict]:
        data = self._request("GET", f"{API_BASE}/voices").json()
        return data.get("voices", [])

    def resolve_voice(self, voice: str) -> dict:
        voices = self.list_voices()
        for v in voices:
            if v["voice_id"] == voice:
                return v
        needle = voice.lower()
        for v in voices:
            if v["name"].lower() == needle:
                return v
        for v in voices:
            if needle in v["name"].lower():
                return v
        names = ", ".join(v["name"] for v in voices)
        raise SystemExit(f"Голос «{voice}» не найден. Доступные: {names}")

    def text_to_speech_bytes(
        self,
        text: str,
        voice_id: str,
        model_id: str = DEFAULT_MODEL,
        output_format: str = DEFAULT_OUTPUT_FORMAT,
        voice_settings: dict | None = None,
    ) -> bytes:
        payload = {
            "text": text,
            "model_id": model_id,
            "voice_settings": voice_settings
            or {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True},
        }
        resp = self._request(
            "POST",
            f"{API_BASE}/text-to-speech/{voice_id}?output_format={output_format}",
            json=payload,
        )
        return resp.content

    def synthesize(
        self,
        text: str,
        voice_id: str,
        model_id: str = DEFAULT_MODEL,
        output_format: str = DEFAULT_OUTPUT_FORMAT,
        voice_settings: dict | None = None,
        max_chars: int = MAX_CHUNK_CHARS,
        is_markdown: bool = True,
        on_chunk=None,
    ) -> bytes:
        from .text import split_chunks

        chunks = split_chunks(text, max_chars=max_chars, is_markdown=is_markdown)
        if not chunks:
            raise SystemExit("Пустой текст: нечего озвучивать")
        parts = []
        for i, chunk in enumerate(chunks, 1):
            if on_chunk:
                on_chunk(i, len(chunks), len(chunk))
            parts.append(
                self.text_to_speech_bytes(
                    chunk,
                    voice_id,
                    model_id=model_id,
                    output_format=output_format,
                    voice_settings=voice_settings,
                )
            )
        return b"".join(parts)


def list_voices(api_key: str | None = None) -> list[dict]:
    return ElevenLabsClient(api_key).list_voices()


def resolve_voice(voice: str, api_key: str | None = None) -> dict:
    return ElevenLabsClient(api_key).resolve_voice(voice)
