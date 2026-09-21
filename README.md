# ai-workforce: озвучка текстов и видео через ElevenLabs

Утилиты для синтеза речи (TTS) на основе ElevenLabs:

- `tts.py` — озвучка текста (TXT/MD → MP3)
- `voiceover.py` — озвучка видео: сценарий → аудио → наложение на видео через ffmpeg

## Установка

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # и вставьте свой ключ ElevenLabs
```

Ключ берётся из переменной окружения `ELEVENLABS_API_KEY` или из файла `.env` в корне проекта.

## Озвучка текста

```bash
python tts.py examples/sample.md -o out.mp3
python tts.py article.txt -o out.mp3 --voice "Max - Clear & Professional"
python tts.py - < notes.txt > out.mp3   # stdin
```

Полезные опции:

- `--voice` — ID или имя голоса (по умолчанию русский голос Arina)
- `--list-voices` — список всех доступных голосов (ID, имя, язык, пол)
- `--model` — модель TTS (по умолчанию `eleven_multilingual_v2`, поддерживает русский)
- `--stability / --similarity / --style` — настройки тембра
- `--plain` — не вычищать Markdown-разметку из входного файла

Длинные тексты автоматически разбиваются на чанки (до 2500 символов) и склеиваются в один MP3.

## Озвучка видео

```bash
# заменить аудиодорожку видео озвучкой сценария
python voiceover.py script.md --video clip.mp4 -o clip_voiced.mp4

# добавить речь поверх существующего звука (оригинал приглушается до 15%)
python voiceover.py script.md --video clip.mp4 --mode add

# заменить аудио и растянуть последний кадр, если речь длиннее видео
python voiceover.py script.md --video clip.mp4 --mode pad

# без видео — просто получить MP3 из сценария
python voiceover.py script.md -o voice.mp3
```

Режимы `--mode`:

| Режим     | Что делает                                                        |
|-----------|-------------------------------------------------------------------|
| `replace` | полностью заменяет аудиодорожку (по умолчанию)                     |
| `add`     | микширует речь с оригинальным звуком (оригинал приглушается)       |
| `pad`     | заменяет аудио и «замораживает» последний кадр, если речь длиннее  |

Требуется ffmpeg: системный (`apt install ffmpeg`) или автоматически из пакета `imageio-ffmpeg`.

## Структура

```
elevenlabs_voice/       # библиотека: клиент API, чистка Markdown, чанкинг
tts.py                  # CLI озвучки текста
voiceover.py            # CLI озвучки видео
examples/sample.md      # пример сценария
```

## Безопасность

Ключ хранится только в `.env` (в `.gitignore`) или в переменных окружения — никогда не коммитьте его в репозиторий.
