# Полный пайплайн: EPUB → M4B аудиокнига

Комплексная система для создания профессиональных аудиокниг из EPUB файлов с использованием Yandex SpeechKit TTS.

На 8 часовую книгу ушло 250-300₽

## 🎯 Обзор пайплайна

### Часть 1: EPUB → Аудио чанки

```
input/book.epub
    ↓ extract_chapters.py (ebooklib + BeautifulSoup)
input/chapters/*.txt
    ↓ chunk_chapters.py (≤4500 символов)
input/chunks/*.txt
    ↓ synthesize_yandex.py (Yandex SpeechKit)
output/audio_chunks/*.ogg
```

### Часть 2: Аудио чанки → M4B аудиокнига

```
output/audio_chunks/*.ogg
    ↓ organize_audio_chunks.py
output/chapters_mp3/{chapter}/
    ↓ merge_chapter_chunks.py (ffmpeg)
output/final_chapters/*.mp3
    ↓ create_final_m4b.py (m4b-tool)
output/final_audiobook.m4b
```

## 📁 Структура проекта

```
ebook2text/
├── input/
│   ├── daniels_800meters.epub     # Исходная книга
│   ├── chapters/                   # Текстовые главы
│   └── chunks/                     # Текстовые чанки ≤4500 символов
├── output/
│   ├── audio_chunks/              # OGG чанки от Yandex SpeechKit
│   ├── chapters_mp3/              # Промежуточные файлы (папки по главам)
│   ├── final_chapters/            # MP3 файлы глав
│   └── final_audiobook.m4b        # Итоговая M4B аудиокнига
├── # Скрипты первой части (EPUB → Audio)
├── extract_chapters.py           # Извлечение глав из EPUB
├── chunk_chapters.py              # Разбиение на чанки
├── synthesize_yandex.py          # Синтез через Yandex SpeechKit
├── run_epub_to_audio.py          # Мастер-скрипт части 1
├── # Скрипты второй части (Audio → M4B)
├── organize_audio_chunks.py      # Организация чанков по главам
├── merge_chapter_chunks.py       # Склейка чанков в MP3
├── create_final_m4b.py          # Создание M4B аудиокниги
├── run_full_pipeline.py         # Мастер-скрипт части 2
├── # Документация
├── 00_README_FULL_PIPELINE.md      # Этот файл
├── 01_EPUB_TO_AUDIO_GUIDE.md       # Подробная инструкция части 1
└── 02_GENERATE_M4B_GUIDE.md                      # Подробная инструкция части 2
```

## ⚙️ Установка и настройка

### 1. Зависимости

```bash
# Python зависимости
uv sync

# Системные зависимости (macOS)
brew install ffmpeg                    # Для аудио обработки
brew install sandreas/tap/m4b-tool   # Для создания M4B файлов
```

### 2. Аутентификация Yandex Cloud

```bash
# Получите API ключ в https://console.cloud.yandex.ru/
export YANDEX_API_KEY="YOUR_API_KEY_HERE"

# Альтернативно - IAM токен (требует folder_id)
export YANDEX_IAM_TOKEN="YOUR_IAM_TOKEN_HERE"
export YANDEX_FOLDER_ID="YOUR_FOLDER_ID_HERE"
```

### 3. Исходные данные

Поместите EPUB файл в `input/book.epub`

## 🚀 Быстрый старт

### Вариант 1: Полный автоматический пайплайн

```bash
# Часть 1: EPUB → Аудио чанки
uv run python run_epub_to_audio.py input/daniels_800meters.epub

# Часть 2: Аудио чанки → M4B аудиокнига
uv run python run_full_pipeline.py
```

### Вариант 2: С кастомными настройками

```bash
# Часть 1 с настройками голоса
uv run python run_epub_to_audio.py input/daniels_800meters.epub \
    --voice marina --role good --speed 1.1 --format ogg

# Часть 2 (стандартная)
uv run python run_full_pipeline.py
```

### Вариант 3: Пошаговое выполнение

```bash
# === ЧАСТЬ 1: EPUB → Аудио ===
# Шаг 1: Извлечение глав
uv run python extract_chapters.py input/daniels_800meters.epub input/chapters

# Шаг 2: Разбиение на чанки
uv run python chunk_chapters.py input/chapters input/chunks 4500

# Шаг 3: Синтез аудио
uv run python synthesize_yandex.py \
    --in-dir input/chunks \
    --out-dir output/audio_chunks \
    --voice ermil --role good --ext ogg

# === ЧАСТЬ 2: Аудио → M4B ===
# Шаг 4: Организация по главам
uv run python organize_audio_chunks.py

# Шаг 5: Склейка в MP3
uv run python merge_chapter_chunks.py

# Шаг 6: Создание M4B
uv run python create_final_m4b.py
```

## 📊 Ожидаемые результаты

### Характеристики итогового файла

- **Формат**: M4B (MPEG-4 Audiobook)
- **Кодировка**: AAC (из MP3 64kbps, mono, 22050 Hz)
- **Размер**: ~250-300 MB для книги ~400 страниц
- **Длительность**: ~8-10 часов
- **Главы**: Автоматическая навигация по главам
- **Совместимость**: Apple Books, Audible, большинство аудиоплееров

### Статистика обработки (пример)

- **Исходный EPUB**: 22 MB, ~400 страниц
- **Глав извлечено**: 22 файла
- **Чанков создано**: ~100 файлов (≤4500 символов каждый)
- **Аудио чанков**: ~100 OGG файлов (~280 MB)
- **Финальных глав**: 19 MP3 файлов (~220 MB)
- **Итоговый M4B**: 259 MB

## 🎛️ Настройки и параметры

### Голоса Yandex SpeechKit

- **ermil** - мужской, эмоциональный
- **filipp** - мужской, нейтральный (по умолчанию)
- **marina** - женский, приятный
- **jane** - женский, четкий
- **omazh** - женский, мягкий
- **zahar** - мужской, глубокий
- **dasha** - женский, молодежный

### Роли и эмоции

- **good** - доброжелательный
- **neutral** - нейтральный (по умолчанию)
- **evil** - зловещий

### Форматы аудио

- **OGG/Opus** - лучше для речи, меньше размер
- **MP3** - универсальная совместимость
- **WAV** - без сжатия (большой размер)

## ⚠️ Важные замечания

### Время выполнения

- **Часть 1**: 2-4 часа (зависит от размера книги и скорости Yandex API)
- **Часть 2**: 10-30 минут (зависит от количества глав и мощности CPU)

### Стоимость

- **Yandex SpeechKit** - платный сервис (~$0.10-0.15 за книгу 400 страниц)
- Следите за балансом и лимитами в Yandex Cloud Console

### Ограничения

- **Yandex лимит**: 5000 символов на запрос (учтено в скриптах)
- **Качество разбиения**: чанки могут разрывать слова/предложения
- **Языковая поддержка**: оптимизировано для русского языка
- **EPUB совместимость**: работает с большинством стандартных EPUB

## 🔧 Расширенные возможности

### Пропуск шагов в части 1

```bash
# Если главы уже извлечены
uv run python run_epub_to_audio.py input/book.epub --skip-extract

# Если чанки уже созданы
uv run python run_epub_to_audio.py input/book.epub --skip-extract --skip-chunk

# Только текстовая подготовка (без синтеза)
uv run python run_epub_to_audio.py input/book.epub --skip-synthesize
```

### Кастомные пути

```bash
uv run python run_epub_to_audio.py input/book.epub \
    --chapters-dir my/chapters \
    --chunks-dir my/chunks \
    --audio-dir my/audio
```

### Перезапись существующих файлов

```bash
uv run python run_epub_to_audio.py input/book.epub --overwrite
```

## 🐛 Устранение неисправностей

### Частые проблемы

1. **"ffmpeg не найден"** → `brew install ffmpeg`
2. **"m4b-tool не найден"** → `brew install sandreas/tap/m4b-tool`
3. **"Yandex auth не найден"** → Проверьте переменные окружения
4. **"Превышены лимиты Yandex"** → Проверьте баланс и квоты
5. **"Нет глав в EPUB"** → Попробуйте другой EPUB или проверьте структуру

### Логи и отладка

- Все скрипты выводят подробную информацию о прогрессе
- При ошибках показываются конкретные команды и коды ошибок
- Промежуточные файлы сохраняются для анализа

## 📚 Дополнительная документация

- **`EPUB_TO_AUDIO_GUIDE.md`** - Детальное описание первой части пайплайна
- **`USAGE.md`** - Детальное описание второй части пайплайна
- **Официальная документация Yandex SpeechKit**: https://cloud.yandex.ru/docs/speechkit/
- **m4b-tool документация**: https://github.com/sandreas/m4b-tool

## 🎉 Результат

После выполнения полного пайплайна вы получите:

- Профессиональную M4B аудиокнигу с главами
- Готовность к импорту в Apple Books, Audible и другие плееры
- Высокое качество речи благодаря Yandex SpeechKit
- Правильную структуру глав для удобной навигации

**Файл готов к использованию**: `output/final_audiobook.m4b` 🎧
