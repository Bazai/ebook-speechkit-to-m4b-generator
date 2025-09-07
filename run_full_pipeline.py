#!/usr/bin/env python3
"""
Мастер-скрипт для полного пайплайна создания аудиокниги из OGG чанков.

Запускает все шаги:
1. Организует аудио чанки по папкам глав
2. Склеивает чанки каждой главы в один MP3
3. Создает финальный M4B файл аудиокниги

Использование:
    uv run python run_full_pipeline.py

Предварительные условия:
- OGG файлы чанков в output/audio_chunks/
- Установленные ffmpeg и m4b-tool
"""

import subprocess
import sys
from pathlib import Path


def run_script(script_name, description):
    """Запускает Python скрипт и показывает результат"""
    print(f"\n{'='*60}")
    print(f"🔄 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run([
            "uv", "run", "python", script_name
        ], check=True, capture_output=False, text=True)
        
        print(f"✅ Шаг завершен: {description}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка в шаге: {description}")
        print(f"   Код ошибки: {e.returncode}")
        return False
    except FileNotFoundError:
        print(f"❌ Не найден скрипт: {script_name}")
        return False


def check_prerequisites():
    """Проверяет наличие необходимых файлов и программ"""
    print("🔍 Проверка предварительных условий...")
    
    # Проверяем наличие исходных файлов
    audio_chunks_dir = Path("output/audio_chunks")
    if not audio_chunks_dir.exists():
        print(f"❌ Папка {audio_chunks_dir} не найдена!")
        return False
    
    ogg_files = list(audio_chunks_dir.glob("*.ogg"))
    if not ogg_files:
        print(f"❌ Не найдено .ogg файлов в {audio_chunks_dir}")
        return False
    
    print(f"✅ Найдено {len(ogg_files)} .ogg файлов")
    
    # Проверяем наличие необходимых программ
    try:
        subprocess.run(["ffmpeg", "-version"], 
                      capture_output=True, check=True)
        print("✅ ffmpeg найден")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ ffmpeg не найден! Установите: brew install ffmpeg")
        return False
    
    try:
        subprocess.run(["m4b-tool", "--version"], 
                      capture_output=True, check=True)
        print("✅ m4b-tool найден")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ m4b-tool не найден! Установите: brew install sandreas/tap/m4b-tool")
        return False
    
    return True


def main():
    print("📚 Мастер-скрипт создания аудиокниги из OGG чанков")
    print("="*60)
    
    if not check_prerequisites():
        print("\n❌ Не выполнены предварительные условия!")
        print("   Исправьте ошибки и запустите снова.")
        sys.exit(1)
    
    print("\n✅ Все предварительные условия выполнены")
    
    # Шаги пайплайна
    steps = [
        ("organize_audio_chunks.py", "Шаг 1: Организация аудио чанков по папкам глав"),
        ("merge_chapter_chunks.py", "Шаг 2: Склейка чанков каждой главы в MP3"),
        ("create_final_m4b.py", "Шаг 3: Создание финального M4B файла")
    ]
    
    success_count = 0
    for script, description in steps:
        if run_script(script, description):
            success_count += 1
        else:
            print(f"\n❌ Пайплайн прерван на шаге: {description}")
            break
    
    print(f"\n{'='*60}")
    if success_count == len(steps):
        print("🎉 ПАЙПЛАЙН ЗАВЕРШЕН УСПЕШНО!")
        print("="*60)
        
        # Показываем финальный результат
        final_file = Path("output/final_audiobook.m4b")
        if final_file.exists():
            size_mb = final_file.stat().st_size / 1024 / 1024
            print(f"📁 Файл аудиокниги: {final_file}")
            print(f"📊 Размер: {size_mb:.1f} MB")
            
            print(f"\n📱 Готово к использованию:")
            print(f"   • Импортируйте {final_file.name} в Apple Books")
            print(f"   • Или используйте любой M4B-совместимый плеер")
            print(f"   • Главы доступны для навигации")
        else:
            print("⚠️  Финальный файл не найден, но пайплайн завершился")
    else:
        print("❌ ПАЙПЛАЙН НЕ ЗАВЕРШЕН")
        print(f"   Выполнено шагов: {success_count}/{len(steps)}")
        print("="*60)
        sys.exit(1)


if __name__ == "__main__":
    main()
