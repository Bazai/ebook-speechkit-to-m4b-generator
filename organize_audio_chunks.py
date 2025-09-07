#!/usr/bin/env python3
"""
Скрипт для организации аудио чанков по папкам глав согласно блоку 5 README.

Берет файлы из output/audio_chunks/*.ogg и организует их в структуру:
output/chapters_mp3/
├── 0001 - Посвящение/
│   ├── 0001 - Посвящение__001.ogg
├── 0004 - Глава 1_ СЛАГАЕМЫЕ УСПЕХА В БЕГЕ/
│   ├── 0004 - Глава 1_ СЛАГАЕМЫЕ УСПЕХА В БЕГЕ__001.ogg
│   ├── 0004 - Глава 1_ СЛАГАЕМЫЕ УСПЕХА В БЕГЕ__002.ogg
│   └── ...
└── ...

Это подготовит материал для последующей склейки чанков одной главы 
в один mp3 файл, как описано в README блок 5.
"""

import os
import sys
import shutil
from pathlib import Path
import re
from collections import defaultdict


def main():
    # Пути согласно README
    input_dir = Path("output/audio_chunks")
    output_dir = Path("output/chapters_mp3")
    
    if not input_dir.exists():
        print(f"❌ Папка {input_dir} не найдена!")
        sys.exit(1)
    
    print(f"📂 Обрабатываем файлы из: {input_dir}")
    print(f"📂 Результат будет в: {output_dir}")
    
    # Создаем выходную папку
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Находим все .ogg файлы
    ogg_files = list(input_dir.glob("*.ogg"))
    print(f"🎵 Найдено {len(ogg_files)} .ogg файлов")
    
    if not ogg_files:
        print("❌ Не найдено .ogg файлов для обработки!")
        sys.exit(1)
    
    # Группируем файлы по главам
    chapters = defaultdict(list)
    
    for ogg_file in ogg_files:
        filename = ogg_file.name
        
        # Паттерн: "НАЗВАНИЕ_ГЛАВЫ__XXX.ogg"
        # Например: "0004 - Глава 1_ СЛАГАЕМЫЕ УСПЕХА В БЕГЕ__001.ogg"
        match = re.match(r'^(.+)__\d{3}\.ogg$', filename)
        if match:
            chapter_name = match.group(1)
            chapters[chapter_name].append(ogg_file)
        else:
            print(f"⚠️  Пропускаем файл с неожиданным форматом: {filename}")
    
    print(f"📖 Обнаружено {len(chapters)} глав:")
    
    # Обрабатываем каждую главу
    for chapter_name, files in chapters.items():
        print(f"\n📚 Глава: {chapter_name}")
        print(f"   Файлов: {len(files)}")
        
        # Создаем папку для главы
        chapter_dir = output_dir / chapter_name
        chapter_dir.mkdir(exist_ok=True)
        
        # Копируем файлы в папку главы
        files_copied = 0
        for ogg_file in sorted(files):  # Сортируем для корректного порядка
            dest_file = chapter_dir / ogg_file.name
            
            if dest_file.exists():
                print(f"   ⏭️  Пропускаем (уже существует): {ogg_file.name}")
                continue
                
            try:
                shutil.copy2(ogg_file, dest_file)
                files_copied += 1
                print(f"   ✅ Скопирован: {ogg_file.name}")
            except Exception as e:
                print(f"   ❌ Ошибка копирования {ogg_file.name}: {e}")
        
        print(f"   📁 Скопировано в {chapter_dir}: {files_copied} файлов")
    
    print(f"\n🎉 Готово! Структура создана в {output_dir}")
    print(f"📋 Всего глав обработано: {len(chapters)}")
    
    # Показываем итоговую структуру
    print(f"\n📂 Структура {output_dir}:")
    for chapter_dir in sorted(output_dir.iterdir()):
        if chapter_dir.is_dir():
            file_count = len(list(chapter_dir.glob("*.ogg")))
            print(f"   📁 {chapter_dir.name}/ ({file_count} файлов)")
    
    print(f"\n🔄 Следующий шаг согласно README:")
    print(f"   Запустить склейку чанков в один mp3 на главу:")
    print(f"   Используйте команды ffmpeg из блока 5 README для конвертации .ogg -> .mp3")
    print(f"   и склейки файлов каждой главы в единый .mp3 файл")


if __name__ == "__main__":
    main()
