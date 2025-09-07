#!/usr/bin/env python3
"""
Финальный скрипт для создания M4B аудиокниги из mp3 файлов глав.

Реализует блок 6 README: создает финальный .m4b файл с главами 
с помощью m4b-tool, используя имена файлов как названия глав.

Использует команду:
uvx m4b-tool merge --use-filenames-as-chapters output/final_chapters/ -o output/final_audiobook.m4b
"""

import os
import sys
import subprocess
from pathlib import Path
import re


def run_command(cmd, description=""):
    """Запускает команду с обработкой ошибок"""
    try:
        print(f"🔄 {description}")
        print(f"   Команда: {' '.join(cmd)}")
        
        # Запуск с выводом прогресса в реальном времени
        process = subprocess.Popen(cmd, 
                                 stdout=subprocess.PIPE, 
                                 stderr=subprocess.STDOUT,
                                 text=True,
                                 universal_newlines=True,
                                 bufsize=1)
        
        print(f"   📊 Прогресс:")
        while True:
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                print(f"      {output.strip()}")
        
        return_code = process.poll()
        if return_code == 0:
            print(f"   ✅ Готово")
            return True
        else:
            print(f"   ❌ Ошибка: команда завершилась с кодом {return_code}")
            return False
        
    except FileNotFoundError:
        print(f"   ❌ m4b-tool не найден! Установите m4b-tool:")
        print(f"      brew install sandreas/tap/m4b-tool")
        return False
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        return False


def main():
    # Пути согласно README
    input_dir = Path("output/final_chapters")
    output_file = Path("output/final_audiobook.m4b")
    
    if not input_dir.exists():
        print(f"❌ Папка {input_dir} не найдена!")
        print(f"   Сначала запустите: uv run python merge_chapter_chunks.py")
        sys.exit(1)
    
    # Найти все mp3 файлы
    mp3_files = sorted(list(input_dir.glob("*.mp3")))
    if not mp3_files:
        print(f"❌ Не найдено mp3 файлов в {input_dir}")
        sys.exit(1)
    
    print(f"📂 Создание M4B аудиокниги")
    print(f"📂 Исходные MP3: {input_dir}")
    print(f"📂 Результат: {output_file}")
    print(f"🎵 Найдено {len(mp3_files)} mp3 файлов:")
    
    total_size = 0
    for mp3_file in mp3_files:
        size_mb = mp3_file.stat().st_size / 1024 / 1024
        total_size += size_mb
        print(f"   📄 {mp3_file.name} ({size_mb:.1f} MB)")
    
    print(f"📊 Общий размер исходных файлов: {total_size:.1f} MB")
    
    # Создаем выходную папку
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Удаляем старый файл если есть
    if output_file.exists():
        print(f"🗑️  Удаляем старый файл: {output_file}")
        output_file.unlink()
    
    # Создаем M4B с помощью m4b-tool
    # m4b-tool merge --use-filenames-as-chapters input_dir/ -o output_file
    cmd = [
        "m4b-tool", "merge",
        "--use-filenames-as-chapters",
        str(input_dir) + "/",  # Путь должен заканчиваться на /
        "-o", str(output_file)
    ]
    
    success = run_command(cmd, f"Создание M4B аудиокниги: {output_file.name}")
    
    if success and output_file.exists():
        # Проверяем результат
        output_size_mb = output_file.stat().st_size / 1024 / 1024
        print(f"\n🎉 Успешно создана M4B аудиокнига!")
        print(f"📁 Файл: {output_file}")
        print(f"📊 Размер: {output_size_mb:.1f} MB")
        print(f"📖 Глав: {len(mp3_files)}")
        
        # Дополнительная информация
        print(f"\n📱 Как использовать:")
        print(f"   • Импортируйте {output_file.name} в Apple Books (iOS/macOS)")
        print(f"   • Или используйте любой плеер, поддерживающий M4B")
        print(f"   • Главы будут доступны для навигации")
        
        print(f"\n📋 Информация о файле:")
        print(f"   • Формат: M4B (MPEG-4 Audiobook)")
        print(f"   • Кодировка: AAC")
        print(f"   • Главы: использованы имена файлов")
        print(f"   • Совместимость: Apple Books, Audible, большинство аудиоплееров")
        
        # Показать время аудиокниги (приблизительно)
        # Предполагаем 64 kbps bitrate
        estimated_duration_hours = (output_size_mb * 8) / (64 / 1000) / 3600
        print(f"   • Приблизительная длительность: {estimated_duration_hours:.1f} часов")
    else:
        print(f"\n❌ Не удалось создать M4B файл!")
        print(f"   Проверьте установку m4b-tool:")
        print(f"   brew install sandreas/tap/m4b-tool")
        sys.exit(1)


if __name__ == "__main__":
    main()
