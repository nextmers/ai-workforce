import argparse
import os
import sys

from elevenlabs_voice import ElevenLabsClient, load_text
from elevenlabs_voice.api import DEFAULT_MODEL, DEFAULT_OUTPUT_FORMAT

DEFAULT_VOICE = "Arina"


def build_parser():
    p = argparse.ArgumentParser(
        prog="tts",
        description="Озвучка текста через ElevenLabs (TXT/MD -> MP3)",
    )
    p.add_argument("input", nargs="?", help="файл .txt/.md или «-» для stdin")
    p.add_argument("-o", "--output", default="output.mp3", help="итоговый MP3 (по умолчанию output.mp3)")
    p.add_argument("--voice", default=DEFAULT_VOICE, help="ID или имя голоса (по умолчанию Arina)")
    p.add_argument("--model", default=DEFAULT_MODEL, help=f"модель (по умолчанию {DEFAULT_MODEL})")
    p.add_argument("--format", default=DEFAULT_OUTPUT_FORMAT, help="формат вывода ElevenLabs")
    p.add_argument("--stability", type=float, default=0.5)
    p.add_argument("--similarity", type=float, default=0.75)
    p.add_argument("--style", type=float, default=0.0)
    p.add_argument("--plain", action="store_true", help="не чистить Markdown-разметку")
    p.add_argument("--list-voices", action="store_true", help="показать доступные голоса и выйти")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    client = ElevenLabsClient()

    if args.list_voices:
        for v in client.list_voices():
            labels = v.get("labels", {})
            print(f"{v['voice_id']} | {v['name']} | {labels.get('language', '?')} | {labels.get('gender', '?')}")
        return 0

    if not args.input:
        print("Укажите входной файл или используйте --list-voices", file=sys.stderr)
        return 2

    text = load_text(args.input)
    voice = client.resolve_voice(args.voice)
    settings = {
        "stability": args.stability,
        "similarity_boost": args.similarity,
        "style": args.style,
        "use_speaker_boost": True,
    }

    def progress(i, total, size):
        print(f"Чанк {i}/{total} ({size} симв.) -> ElevenLabs", file=sys.stderr)

    audio = client.synthesize(
        text,
        voice["voice_id"],
        model_id=args.model,
        output_format=args.format,
        voice_settings=settings,
        is_markdown=not args.plain,
        on_chunk=progress,
    )

    with open(args.output, "wb") as f:
        f.write(audio)
    print(f"Готово: {args.output} ({len(audio)} байт), голос: {voice['name']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
