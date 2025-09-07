#!/usr/bin/env python3
"""
Скрипт для склейки чанков каждой главы в один MP3 файл согласно блоку 5 README.

Реализует следующую логику из README:
1. Конвертирует каждую .ogg -> .mp3 (mono, 22050 Hz, 64k)
2. Создает список файлов list.txt для каждой главы
3. Склеивает все чанки главы в один mp3 файл с помощью ffmpeg concat demuxer
4. Сохраняет результат в output/final_chapters/ 

Структура:
input: output/chapters_mp3/{chapter_name}/*.ogg
output: output/final_chapters/{chapter_name}.mp3
"""

import os
import sys
import subprocess
from pathlib import Path
import re
from collections import defaultdict


def run_ffmpeg_command(cmd, description=""):
    """Запускает команду ffmpeg с обработкой ошибок"""
    try:
        print(f"🔄 {description}")
        print(f"   Команда: {' '.join(cmd)}")
        
        result = subprocess.run(cmd, 
                              capture_output=True, 
                              text=True, 
                              check=True)
        
        if result.stderr:
            # ffmpeg выводит прогресс в stderr, это нормально
            print(f"   ℹ️  ffmpeg: {result.stderr.strip()}")
        
        print(f"   ✅ Готово")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Ошибка ffmpeg:")
        print(f"      stdout: {e.stdout}")
        print(f"      stderr: {e.stderr}")
        return False
    except FileNotFoundError:
        print(f"   ❌ ffmpeg не найден в PATH! Установите ffmpeg:")
        print(f"      brew install ffmpeg")
        return False


def process_chapter(chapter_dir, output_dir):
    """Обрабатывает одну главу: конвертирует .ogg -> .mp3 и склеивает"""
    
    chapter_name = chapter_dir.name
    print(f"\n📚 Обработка главы: {chapter_name}")
    
    # Найти все .ogg файлы в папке главы
    ogg_files = sorted(list(chapter_dir.glob("*.ogg")))
    if not ogg_files:
        print(f"   ⚠️  Нет .ogg файлов в {chapter_dir}")
        return False
    
    print(f"   🎵 Найдено {len(ogg_files)} .ogg файлов")
    
    # Создать временную папку для mp3 файлов этой главы
    temp_chapter_dir = chapter_dir / "temp_mp3"
    temp_chapter_dir.mkdir(exist_ok=True)
    
    # 1. Конвертируем каждую .ogg -> .mp3 (mono, 22050 Hz, 64k)
    mp3_files = []
    for i, ogg_file in enumerate(ogg_files, 1):
        mp3_file = temp_chapter_dir / f"{ogg_file.stem}.mp3"
        mp3_files.append(mp3_file)
        
        if mp3_file.exists():
            print(f"   ⏭️  Пропускаем конвертацию (уже существует): {ogg_file.name}")
            continue
        
        # ffmpeg -y -v error -i "input.ogg" -ar 22050 -ac 1 -c:a libmp3lame -b:a 64k "output.mp3"
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(ogg_file),
            "-ar", "22050", "-ac", "1",
            "-c:a", "libmp3lame", "-b:a", "64k",
            str(mp3_file)
        ]
        
        success = run_ffmpeg_command(cmd, f"Конвертация {i}/{len(ogg_files)}: {ogg_file.name}")
        if not success:
            print(f"   ❌ Не удалось сконвертировать {ogg_file.name}")
            return False
    
    # 2. Создаем список файлов для concat demuxer
    list_file = temp_chapter_dir / "list.txt"
    with open(list_file, 'w', encoding='utf-8') as f:
        for mp3_file in mp3_files:
            # Используем абсолютные пути для concat demuxer
            f.write(f"file '{mp3_file.resolve()}'\n")
    
    print(f"   📝 Создан список файлов: {list_file}")
    
    # 3. Склеиваем с помощью concat demuxer
    output_file = output_dir / f"{chapter_name}.mp3"
    
    # ffmpeg -y -v error -f concat -safe 0 -i "list.txt" -c copy "output.mp3"
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0",
        "-i", str(list_file),
        "-c", "copy",
        str(output_file)
    ]
    
    success = run_ffmpeg_command(cmd, f"Склейка главы в: {output_file.name}")
    if not success:
        print(f"   ❌ Не удалось склеить главу {chapter_name}")
        return False
    
    # 4. Очистка временных файлов
    try:
        import shutil
        shutil.rmtree(temp_chapter_dir)
        print(f"   🗑️  Удалены временные файлы")
    except Exception as e:
        print(f"   ⚠️  Не удалось удалить временные файлы: {e}")
    
    # Проверим размер результата
    if output_file.exists():
        size_mb = output_file.stat().st_size / 1024 / 1024
        print(f"   ✅ Создан: {output_file.name} ({size_mb:.1f} MB)")
        return True
    else:
        print(f"   ❌ Файл не создан: {output_file}")
        return False


def main():
    # Пути согласно README и нашей структуре
    chapters_dir = Path("output/chapters_mp3")
    output_dir = Path("output/final_chapters")
    
    if not chapters_dir.exists():
        print(f"❌ Папка {chapters_dir} не найдена!")
        print(f"   Сначала запустите: uv run python organize_audio_chunks.py")
        sys.exit(1)
    
    print(f"📂 Обрабатываем главы из: {chapters_dir}")
    print(f"📂 Результат будет в: {output_dir}")
    
    # Создаем выходную папку
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Найти все папки глав
    chapter_dirs = [d for d in chapters_dir.iterdir() if d.is_dir()]
    chapter_dirs.sort()  # Сортируем по имени для правильного порядка
    
    print(f"📖 Найдено {len(chapter_dirs)} глав для обработки")
    
    if not chapter_dirs:
        print("❌ Не найдено папок с главами!")
        sys.exit(1)
    
    # Обрабатываем каждую главу
    success_count = 0
    for chapter_dir in chapter_dirs:
        success = process_chapter(chapter_dir, output_dir)
        if success:
            success_count += 1
    
    print(f"\n🎉 Готово!")
    print(f"📊 Успешно обработано: {success_count}/{len(chapter_dirs)} глав")
    
    # Показываем итоговые файлы
    final_files = sorted(list(output_dir.glob("*.mp3")))
    if final_files:
        print(f"\n📂 Итоговые mp3 файлы в {output_dir}:")
        total_size = 0
        for mp3_file in final_files:
            size_mb = mp3_file.stat().st_size / 1024 / 1024
            total_size += size_mb
            print(f"   🎵 {mp3_file.name} ({size_mb:.1f} MB)")
        
        print(f"\n📊 Общий размер: {total_size:.1f} MB")
        print(f"\n🔄 Следующий шаг согласно README:")
        print(f"   Создать финальный .m4b файл:")
        print(f"   uvx m4b-tool merge --use-filenames-as-chapters {output_dir}/ -o output/final_audiobook.m4b")
    else:
        print(f"\n❌ Не создано ни одного mp3 файла!")


if __name__ == "__main__":
    main()
