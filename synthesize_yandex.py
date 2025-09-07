#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Synthesize speech for text chunks using Yandex SpeechKit (Python SDK),
exporting Ogg/Opus by default to match the existing bash script output.

Auth:
  - set one of the env vars before running:
      export YANDEX_API_KEY={{YANDEX_API_KEY}}
      # or
      export YANDEX_IAM_TOKEN={{YANDEX_IAM_TOKEN}}
  - for backward-compatibility, API_KEY / IAM_TOKEN are also accepted.

Dependencies:
  - yandex-speechkit (Python SDK)
  - pydub (for exporting to ogg/mp3)
  - ffmpeg must be installed and available in PATH

Usage example:
  python3 synthesize_yandex.py \
    --in-dir ~/Downloads/ebook2/chunks \
    --out-dir ~/Downloads/ebook2/audio_chunks \
    --voice filipp --ext ogg

This is a drop-in replacement for synthesize_yandex.sh generating .ogg files.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Optional

from speechkit import configure_credentials, creds, model_repository
from speechkit.tts.yandex.model import YandexSynthesizer


def _create_synthesis_model(folder_id: Optional[str] = None):
    """Create synthesis model with proper folder_id handling."""
    api_key = os.environ.get("YANDEX_API_KEY") or os.environ.get("API_KEY")
    iam_token = os.environ.get("YANDEX_IAM_TOKEN") or os.environ.get("IAM_TOKEN")
    folder_id = folder_id or os.environ.get("YANDEX_FOLDER_ID") or os.environ.get("FOLDER_ID")

    if api_key:
        configure_credentials(yandex_credentials=creds.YandexCredentials(api_key=api_key))
        if folder_id:
            # For API key + folder_id, use custom headers
            return YandexSynthesizer(custom_headers=[('x-folder-id', folder_id)])
        else:
            return model_repository.synthesis_model()
    elif iam_token:
        configure_credentials(yandex_credentials=creds.YandexCredentials(iam_token=iam_token))
        if folder_id:
            # For IAM token + folder_id, use custom headers (required)
            return YandexSynthesizer(custom_headers=[('x-folder-id', folder_id)])
        else:
            raise SystemExit(
                "Using IAM token requires Yandex Cloud folder_id. Provide --folder-id or set YANDEX_FOLDER_ID/FOLDER_ID."
            )
    else:
        raise SystemExit(
            "No Yandex auth found. Set YANDEX_API_KEY or YANDEX_IAM_TOKEN (or API_KEY/IAM_TOKEN) in env."
        )


def synthesize_text(
    text: str,
    out_path: Path,
    model,
    *,
    voice: str = "filipp",
    role: Optional[str] = None,
    speed: float = 1.0,
    unsafe_mode: bool = True,
    out_ext: str = "ogg",
) -> None:
    """Synthesize a single text chunk and export to out_path.

    out_ext controls export format: ogg (libopus), mp3, wav.
    """
    # model tag (only 'general' is available for full text synthesis as of docs)
    model.model = "general"
    model.voice = voice
    if role:
        model.role = role
    model.speed = speed
    model.unsafe_mode = unsafe_mode

    # returns pydub.AudioSegment when raw_format=False
    audio_segment = model.synthesize(text, raw_format=False)

    out_ext = out_ext.lower().lstrip(".")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if out_ext == "ogg":
        # Export to Ogg Opus to match the original bash workflow
        audio_segment.export(out_f=out_path.as_posix(), format="ogg", codec="libopus")
    elif out_ext == "mp3":
        audio_segment.export(out_f=out_path.as_posix(), format="mp3")
    elif out_ext == "wav":
        audio_segment.export(out_f=out_path.as_posix(), format="wav")
    else:
        raise ValueError(f"Unsupported output extension: {out_ext}")


def run(
    in_dir: Path,
    out_dir: Path,
    *,
    glob: str = "*.txt",
    voice: str = "filipp",
    role: Optional[str] = None,
    speed: float = 1.0,
    unsafe_mode: bool = True,
    ext: str = "ogg",
    overwrite: bool = False,
    folder_id: Optional[str] = None,
) -> None:
    model = _create_synthesis_model(folder_id=folder_id)

    inputs = sorted(in_dir.glob(glob))
    if not inputs:
        print(f"No input files found in {in_dir} matching {glob}")
        return

    out_dir.mkdir(parents=True, exist_ok=True)

    for txt_path in inputs:
        if not txt_path.is_file():
            continue
        base = txt_path.stem
        out_path = out_dir / f"{base}.{ext.lstrip('.')}"
        if out_path.exists() and not overwrite:
            print(f"[skip] {out_path.name} (exists)")
            continue

        text = txt_path.read_text(encoding="utf-8").strip()
        if not text:
            print(f"[skip] {txt_path.name} (empty)")
            continue

        print(f"Synthesize: {txt_path.name} -> {out_path.name}")
        synthesize_text(
            text,
            out_path,
            model,
            voice=voice,
            role=role,
            speed=speed,
            unsafe_mode=unsafe_mode,
            out_ext=ext,
        )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Synthesize audio for text chunks using Yandex SpeechKit")
    p.add_argument("--in-dir", required=True, type=Path, help="Input directory with .txt chunks")
    p.add_argument("--out-dir", required=True, type=Path, help="Output directory for audio files")
    p.add_argument("--glob", default="*.txt", help="Glob pattern for input files (default: *.txt)")

    p.add_argument("--voice", default="filipp", help="Yandex TTS voice (e.g., filipp, marina)")
    p.add_argument("--role", default=None, help="Optional emotion/role for the voice")
    p.add_argument("--speed", default=1.0, type=float, help="Speech speed (e.g., 1.0)")
    p.add_argument(
        "--ext",
        default="ogg",
        choices=["ogg", "mp3", "wav"],
        help="Output format/extension (default: ogg)",
    )
    p.add_argument("--no-unsafe", action="store_true", help="Disable unsafe_mode for long texts")
    p.add_argument("--overwrite", action="store_true", help="Overwrite existing outputs")
    p.add_argument("--folder-id", default=None, help="Yandex Cloud Folder ID (required if using IAM token)")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    run(
        in_dir=args.in_dir,
        out_dir=args.out_dir,
        glob=args.glob,
        voice=args.voice,
        role=args.role,
        speed=float(args.speed),
        unsafe_mode=not args.no_unsafe,
        ext=args.ext,
        overwrite=args.overwrite,
        folder_id=args.folder_id,
    )


if __name__ == "__main__":
    main()

