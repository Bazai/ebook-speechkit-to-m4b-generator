#!/usr/bin/env python3
"""
Мастер-скрипт для первой части пайплайна: EPUB → Аудио чанки

Выполняет полный цикл:
1. extract_chapters.py - извлекает главы из EPUB
2. chunk_chapters.py - разбивает главы на чанки ≤4500 символов
3. synthesize_yandex.py - синтезирует аудио через Yandex SpeechKit

Использование:
    # С настройками по умолчанию
    uv run python run_epub_to_audio.py input/daniels_800meters.epub

    # С кастомными настройками
    uv run python run_epub_to_audio.py input/daniels_800meters.epub \
        --voice marina --role good --speed 1.1 --format mp3

Предварительные условия:
- Установленный ffmpeg
- Настроенная аутентификация Yandex (YANDEX_API_KEY или YANDEX_IAM_TOKEN)
- EPUB файл в папке input/
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def check_prerequisites():
    """Проверяет предварительные условия"""
    print("🔍 Проверка предварительных условий...")
    
    # Проверка ffmpeg
    try:
        subprocess.run(["ffmpeg", "-version"], 
                      capture_output=True, check=True)
        print("✅ ffmpeg найден")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ ffmpeg не найден! Установите: brew install ffmpeg")
        return False
    
    # Проверка аутентификации Yandex
    api_key = os.environ.get("YANDEX_API_KEY") or os.environ.get("API_KEY")
    iam_token = os.environ.get("YANDEX_IAM_TOKEN") or os.environ.get("IAM_TOKEN")
    
    if not api_key and not iam_token:
        print("❌ Не найдена аутентификация Yandex Cloud!")
        print("   Установите одну из переменных окружения:")
        print("   export YANDEX_API_KEY='your_api_key'")
        print("   # или")
        print("   export YANDEX_IAM_TOKEN='your_iam_token'")
        print("   export YANDEX_FOLDER_ID='your_folder_id'")
        return False
    
    if api_key:
        print("✅ Найден YANDEX_API_KEY")
    else:
        print("✅ Найден YANDEX_IAM_TOKEN")
        folder_id = os.environ.get("YANDEX_FOLDER_ID") or os.environ.get("FOLDER_ID")
        if not folder_id:
            print("⚠️  IAM токен требует YANDEX_FOLDER_ID!")
            return False
        print("✅ Найден YANDEX_FOLDER_ID")
    
    return True


def run_step(command, description, check_output=None):
    """Выполняет один шаг пайплайна"""
    print(f"\n{'='*60}")
    print(f"🔄 {description}")
    print(f"{'='*60}")
    print(f"Команда: {' '.join(command)}")
    
    try:
        result = subprocess.run(command, check=True, capture_output=False)
        print(f"✅ Шаг завершен: {description}")
        
        # Проверка результата
        if check_output and callable(check_output):
            if not check_output():
                print(f"⚠️  Предупреждение: проверка результата не прошла")
                return False
        
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка в шаге: {description}")
        print(f"   Код ошибки: {e.returncode}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Мастер-скрипт: EPUB → Аудио чанки через Yandex SpeechKit"
    )
    parser.add_argument("epub_file", help="Путь к EPUB файлу")
    parser.add_argument("--chapters-dir", default="input/chapters", 
                       help="Папка для текстовых глав (по умолчанию: input/chapters)")
    parser.add_argument("--chunks-dir", default="input/chunks",
                       help="Папка для текстовых чанков (по умолчанию: input/chunks)")
    parser.add_argument("--audio-dir", default="output/audio_chunks",
                       help="Папка для аудио чанков (по умолчанию: output/audio_chunks)")
    parser.add_argument("--chunk-size", type=int, default=4500,
                       help="Размер чанка в символах (по умолчанию: 4500)")
    parser.add_argument("--voice", default="filipp",
                       help="Голос для синтеза (по умолчанию: filipp)")
    parser.add_argument("--role", default=None,
                       help="Роль/эмоция для голоса (good, neutral, evil)")
    parser.add_argument("--speed", type=float, default=1.0,
                       help="Скорость речи (по умолчанию: 1.0)")
    parser.add_argument("--format", choices=["ogg", "mp3", "wav"], default="ogg",
                       help="Формат аудио (по умолчанию: ogg)")
    parser.add_argument("--overwrite", action="store_true",
                       help="Перезаписать существующие файлы")
    parser.add_argument("--skip-extract", action="store_true",
                       help="Пропустить извлечение глав (если уже есть)")
    parser.add_argument("--skip-chunk", action="store_true",
                       help="Пропустить разбиение на чанки (если уже есть)")
    parser.add_argument("--skip-synthesize", action="store_true",
                       help="Пропустить синтез аудио (только подготовка текста)")
    
    args = parser.parse_args()
    
    # Проверка входного файла
    epub_path = Path(args.epub_file)
    if not epub_path.exists():
        print(f"❌ EPUB файл не найден: {epub_path}")
        sys.exit(1)
    
    print("📚 Мастер-скрипт: EPUB → Аудио чанки")
    print("="*60)
    print(f"📖 Исходный EPUB: {epub_path}")
    print(f"🎤 Голос: {args.voice}")
    if args.role:
        print(f"🎭 Роль: {args.role}")
    print(f"⚡ Скорость: {args.speed}")
    print(f"🔊 Формат: {args.format}")
    
    if not check_prerequisites():
        print("\n❌ Предварительные условия не выполнены!")
        sys.exit(1)
    
    success_count = 0
    total_steps = 3
    
    # Шаг 1: Извлечение глав
    if not args.skip_extract:
        chapters_path = Path(args.chapters_dir)
        
        def check_chapters():
            txt_files = list(chapters_path.glob("*.txt"))
            print(f"📄 Создано {len(txt_files)} файлов глав")
            return len(txt_files) > 0
        
        if run_step(
            ["uv", "run", "python", "extract_chapters.py", str(epub_path), args.chapters_dir],
            "Шаг 1: Извлечение глав из EPUB",
            check_chapters
        ):
            success_count += 1
    else:
        print(f"\n⏭️  Пропуск шага 1: извлечение глав")
        success_count += 1
    
    # Шаг 2: Разбиение на чанки
    if success_count > 0 and not args.skip_chunk:
        chunks_path = Path(args.chunks_dir)
        
        def check_chunks():
            txt_files = list(chunks_path.glob("*.txt"))
            print(f"📝 Создано {len(txt_files)} файлов чанков")
            return len(txt_files) > 0
        
        if run_step(
            ["uv", "run", "python", "chunk_chapters.py", 
             args.chapters_dir, args.chunks_dir, str(args.chunk_size)],
            f"Шаг 2: Разбиение глав на чанки (≤{args.chunk_size} символов)",
            check_chunks
        ):
            success_count += 1
    elif success_count > 0:
        print(f"\n⏭️  Пропуск шага 2: разбиение на чанки")
        success_count += 1
    
    # Шаг 3: Синтез аудио
    if success_count > 1 and not args.skip_synthesize:
        audio_path = Path(args.audio_dir)
        
        def check_audio():
            audio_files = list(audio_path.glob(f"*.{args.format}"))
            print(f"🎵 Создано {len(audio_files)} аудио файлов")
            return len(audio_files) > 0
        
        # Формирование команды синтеза
        synth_cmd = [
            "uv", "run", "python", "synthesize_yandex.py",
            "--in-dir", args.chunks_dir,
            "--out-dir", args.audio_dir,
            "--voice", args.voice,
            "--speed", str(args.speed),
            "--ext", args.format
        ]
        
        if args.role:
            synth_cmd.extend(["--role", args.role])
        if args.overwrite:
            synth_cmd.append("--overwrite")
        
        if run_step(
            synth_cmd,
            f"Шаг 3: Синтез аудио с голосом {args.voice}",
            check_audio
        ):
            success_count += 1
    elif success_count > 1:
        print(f"\n⏭️  Пропуск шага 3: синтез аудио")
        success_count += 1
    
    # Итоги
    print(f"\n{'='*60}")
    if success_count == total_steps:
        print("🎉 ПАЙПЛАЙН ЗАВЕРШЕН УСПЕШНО!")
        print("="*60)
        
        audio_path = Path(args.audio_dir)
        if audio_path.exists():
            audio_files = list(audio_path.glob(f"*.{args.format}"))
            total_size = sum(f.stat().st_size for f in audio_files) / 1024 / 1024
            
            print(f"📁 Папка с аудио: {audio_path}")
            print(f"🎵 Файлов создано: {len(audio_files)}")
            print(f"📊 Общий размер: {total_size:.1f} MB")
            
            print(f"\n🔗 Следующий этап:")
            print(f"   Используйте вторую часть пайплайна для создания M4B:")
            print(f"   uv run python run_full_pipeline.py")
        
    else:
        print("❌ ПАЙПЛАЙН НЕ ЗАВЕРШЕН")
        print(f"   Выполнено шагов: {success_count}/{total_steps}")
        print("="*60)
        sys.exit(1)


if __name__ == "__main__":
    main()
