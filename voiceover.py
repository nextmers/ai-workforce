import argparse
import os
import shutil
import subprocess
import sys
import tempfile

from elevenlabs_voice import ElevenLabsClient, load_text
from elevenlabs_voice.api import DEFAULT_MODEL, DEFAULT_OUTPUT_FORMAT
from tts import DEFAULT_VOICE


def find_ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg не найден: установите ffmpeg или pip install imageio-ffmpeg")


def probe_duration(ffmpeg: str, media: str) -> float:
    cmd = [ffmpeg, "-i", media, "-f", "null", "-"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    for line in proc.stderr.splitlines():
        if "time=" in line:
            t = line.split("time=")[-1].split()[0]
            h, m, s = t.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def build_parser():
    p = argparse.ArgumentParser(
        prog="voiceover",
        description="Озвучка видео: текст сценария -> аудио ElevenLabs -> наложение на видео (ffmpeg)",
    )
    p.add_argument("script", help="файл сценария .txt/.md или «-» для stdin")
    p.add_argument("--video", help="исходное видео (mp4/mkv/mov и т.д.)")
    p.add_argument("-o", "--output", help="итоговый файл (по умолчанию <видео>_voiced.mp4 или output.mp3)")
    p.add_argument("--voice", default=DEFAULT_VOICE, help="ID или имя голоса (по умолчанию Arina)")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--format", default=DEFAULT_OUTPUT_FORMAT)
    p.add_argument("--mode", choices=["replace", "add", "pad"], default="replace",
                   help="replace: заменить аудиодорожку; add: добавить речь к существующему звуку; pad: заменить и растянуть видео под аудио")
    p.add_argument("--plain", action="store_true", help="не чистить Markdown-разметку")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    ffmpeg = find_ffmpeg()

    text = load_text(args.script)
    client = ElevenLabsClient()
    voice = client.resolve_voice(args.voice)

    def progress(i, total, size):
        print(f"Чанк {i}/{total} ({size} симв.) -> ElevenLabs", file=sys.stderr)

    audio = client.synthesize(
        text,
        voice["voice_id"],
        model_id=args.model,
        output_format=args.format,
        is_markdown=not args.plain,
        on_chunk=progress,
    )

    if not args.video:
        output = args.output or "output.mp3"
        with open(output, "wb") as f:
            f.write(audio)
        print(f"Готово (только аудио): {output} ({len(audio)} байт), голос: {voice['name']}", file=sys.stderr)
        return 0

    if not os.path.exists(args.video):
        raise SystemExit(f"Видео не найдено: {args.video}")

    stem, _ = os.path.splitext(args.video)
    output = args.output or f"{stem}_voiced.mp4"

    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
        tf.write(audio)
        audio_path = tf.name

    try:
        if args.mode == "pad":
            audio_dur = probe_duration(ffmpeg, audio_path)
            video_dur = probe_duration(ffmpeg, args.video)
            filters = []
            if audio_dur > video_dur:
                pad = audio_dur - video_dur
                filters.append(f"tpad=stop_mode=clone:stop_duration={pad:.3f}")
            if filters:
                vf = ["-vf", ",".join(filters)]
            else:
                vf = ["-c:v", "copy"]
            cmd = [ffmpeg, "-y", "-i", args.video, "-i", audio_path,
                   "-map", "0:v", "-map", "1:a", *vf, "-c:a", "aac", "-b:a", "192k",
                   "-shortest", output]
        elif args.mode == "add":
            cmd = [ffmpeg, "-y", "-i", args.video, "-i", audio_path,
                   "-filter_complex", "[0:a]volume=0.15[bg];[bg][1:a]amix=inputs=2:duration=first:dropout_transition=2[a]",
                   "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", output]
        else:
            cmd = [ffmpeg, "-y", "-i", args.video, "-i", audio_path,
                   "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                   "-shortest", output]

        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            sys.stderr.write(proc.stderr[-2000:])
            raise SystemExit("ffmpeg завершился с ошибкой")
    finally:
        os.unlink(audio_path)

    print(f"Готово: {output}, голос: {voice['name']}, режим: {args.mode}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
