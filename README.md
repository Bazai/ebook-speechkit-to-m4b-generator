Коротко — что делает пайплайн

(опционально) fb2 → epub (Calibre).

Извлекает главы из EPUB в текстовые файлы (скрипт extract_chapters.py).

Разбивает длинные главы на куски ≤ 4 500–5 000 символов (Yandex ограничение 5 000).
Yandex Cloud

Для каждого текстового куска вызывает Yandex SpeechKit TTS (используем tts:synthesize, можно передавать Api-Key или IAM token). Пример — cURL, Yandex возвращает OggOpus (по умолчанию) / или WAV, в примерах — Ogg.
Yandex Cloud
+1

Конвертирует/склеивает куски в одну mp3 на главу (ffmpeg).

Собирает все mp3-главы в единый .m4b с главами с помощью m4b-tool (эта утилита специально для аудиокниг).
GitHub
Emby

Требуемое ПО (macOS)

# Homebrew (если ещё нет)

# /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

brew install --cask calibre # даст ebook-convert
brew install ffmpeg jq uv

# Подготовка Python окружения через uv (создаст/обновит виртуальное окружение по pyproject.toml)

uv sync

1. Конвертация .fb2 → .epub (если нужно)
   ebook-convert ~/Downloads/mybook.fb2 ~/Downloads/mybook.epub

(Если у тебя уже .epub, этот шаг пропускаем.)

2. Скрипт: извлечь главы из EPUB в текстовые файлы

Сохрани как extract_chapters.py (в той же папке, где лежит mybook.epub):

#!/usr/bin/env python3

# extract_chapters.py

# pip install ebooklib beautifulsoup4 lxml

from ebooklib import epub
from bs4 import BeautifulSoup
import sys, os, re, html

def text_from_item(item):
soup = BeautifulSoup(item.get_content(), "lxml") # удалим навигацию/таблицы содержания
for nav in soup.select('nav'):
nav.decompose()
txt = soup.get_text("\n")
txt = re.sub(r'\n{2,}', '\n\n', txt)
return txt.strip()

def flatten_toc(toc, out):
from ebooklib import epub as \_epub
for node in toc: # node can be Link or (Link, [subitems])
if isinstance(node, tuple) or isinstance(node, list):
link = node[0]
out.append((link.title, link.href))
if len(node) > 1:
flatten_toc(node[1], out)
else:
try:
out.append((node.title, node.href))
except:
pass

if len(sys.argv) < 3:
print("Usage: extract_chapters.py book.epub out_dir")
sys.exit(1)

book_path = sys.argv[1]
out_dir = sys.argv[2]
os.makedirs(out_dir, exist_ok=True)

book = epub.read_epub(book_path)
toc = book.get_toc()
chap_list = []
flatten_toc(toc, chap_list)

# fallback: если TOC пуст — используем все document items in spine order

if not chap_list:
docs = [i for i in book.get_items_of_type(ebooklib.ITEM_DOCUMENT)]
for idx, item in enumerate(docs, 1):
title = item.get_id()
href = item.get_name()
chap_list.append((title, href))

for i, (title, href) in enumerate(chap*list, 1):
href_clean = href.split('#')[0]
item = book.get_item_with_href(href_clean)
if item is None: # попробовать по id
try:
item = book.get_item_with_id(href_clean)
except:
item = None
if item is None:
continue
text = text_from_item(item)
safe_title = re.sub(r'[^0-9A-Za-zА-Яа-я *-]', '\_', title)[:80].strip()
fname = f"{i:04d} - {safe_title}.txt"
with open(os.path.join(out_dir, fname), "w", encoding="utf-8") as f:
f.write(text)
print("Wrote", fname)

Запуск:

uv run python extract_chapters.py ~/Downloads/mybook.epub ~/Downloads/ebook2/chapters

(полезный ресурс по работе с epub/ebooklib: документация EbookLib).
docs.sourcefabric.org

3. Разбить длинные главы на куски ≤ 4500 символов (чтобы не превысить лимит)

Лимит в Yandex — 5000 символов; я беру 4500 для запасa. Сохрани скрипт chunk_chapters.py:

#!/usr/bin/env python3

# chunk_chapters.py

import os, sys, math, pathlib

IN = pathlib.Path(sys.argv[1]) # папка с txt главами
OUT = pathlib.Path(sys.argv[2]) # куда писать chunk'и
chunk_size = int(sys.argv[3]) if len(sys.argv)>3 else 4500

OUT.mkdir(parents=True, exist_ok=True)

for p in sorted(IN.glob("\*.txt")):
text = p.read_text(encoding="utf-8").strip()
if not text:
continue
parts = [ text[i:i+chunk_size] for i in range(0, len(text), chunk_size) ]
base = p.stem
for idx, part in enumerate(parts, 1):
fname = OUT / f"{base}\_\_{idx:03d}.txt"
fname.write_text(part, encoding="utf-8")
print(f"{p.name} -> {len(parts)} chunks")

Запуск:

uv run python chunk_chapters.py ~/Downloads/ebook2/chapters ~/Downloads/ebook2/chunks 4500

4. Синтезировать аудио через Yandex SpeechKit (пример с API-ключом)

Важно: получи API key или IAM token в Yandex Cloud (в доках — как получить IAM token / API key). Для автоматизации проще — сгенерируй API key в консоли сервиса (или используй Api-Key заголовок).
Yandex Cloud
+1

Скрипт synthesize_yandex.sh (подставь API_KEY):

#!/usr/bin/env bash
set -euo pipefail
API_KEY="PUT_YOUR_API_KEY_HERE" # или export API_KEY=...
IN_DIR=~/Downloads/ebook2/chunks
OUT_DIR=~/Downloads/ebook2/audio_chunks
mkdir -p "$OUT_DIR"

for txt in "$IN_DIR"/*.txt; do
  base=$(basename "$txt" .txt)
  out="$OUT_DIR/${base}.ogg"
  echo "Synthesize: $base -> $(basename "$out")"

# запрос к v1 (сразу отдаёт ogg-opus бинарный файл)

curl -s -X POST \
 -H "Authorization: Api-Key ${API_KEY}" \
    --data-urlencode "text@${txt}" \
 --data "lang=ru-RU&voice=ermil" \
 "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize" \
 --output "${out}"
done

Примеры и объяснение параметров TTS в доках Yandex: REST v3 / v1 и список голосов (можно выбрать ermil, marina и др.).
Yandex Cloud
+1

5. Склеить куски одной главы в один mp3 (ffmpeg)

Мы получили для каждой части CHAPTER**001.ogg, CHAPTER**002.ogg и т.д. Теперь:

mkdir -p ~/Downloads/ebook2/chapters_mp3
for chapter_prefix in $(ls ~/Downloads/ebook2/audio_chunks/*.ogg | sed -E 's#^.*/([^/]+)__[0-9]{3}\.ogg$#\1#' | sort -u); do
CHDIR=~/Downloads/ebook2/chapters_mp3/$chapter_prefix
  mkdir -p "$CHDIR"

# конвертируем каждую .ogg -> .mp3 (mono, 22050 Hz, 64k)

for ogg in ~/Downloads/ebook2/audio_chunks/${chapter_prefix}__*.ogg; do
    name=$(basename "$ogg" .ogg)
    ffmpeg -y -v error -i "$ogg" -ar 22050 -ac 1 -c:a libmp3lame -b:a 64k "${CHDIR}/${name}.mp3"
done

# составим список и склеим (concat demuxer)

(for f in "$CHDIR"/*.mp3; do echo "file '$PWD/$f'"; done) > "$CHDIR/list.txt"
ffmpeg -y -v error -f concat -safe 0 -i "$CHDIR/list.txt" -c copy ~/Downloads/ebook2/chapters_mp3/"${chapter_prefix}.mp3"
echo "Created ~/Downloads/ebook2/chapters_mp3/${chapter_prefix}.mp3"
done

(Это даёт одну mp3-файл на главу; m4b-tool ниже примет такие mp3-файлы и автоматически сделает главы по именам файлов.)

6. Собрать финальный .m4b c главами — m4b-tool

m4b-tool — удобная CLI-утилита для создания/объединения аудиокниг (обёртка для ffmpeg/mp4v2). Установи и запусти:

# Затем, в каталоге с mp3 (один mp3 на главу):

uvx m4b-tool merge --use-filenames-as-chapters ~/Downloads/ebook2/chapters_mp3/ -o ~/Downloads/ebook2/audiobooks/mybook.m4b

m4b-tool умеет использовать имена файлов как названия глав, добавлять обложку (положи cover.jpg рядом), задавать битрейт и т.д. Это — самый надёжный способ получить .m4b с корректными главами для iOS/Apple Books и большинства плееров.
GitHub
Emby

Несколько важных замечаний и советы

Yandex ограничивает длину запроса 5000 символов — поэтому обязательно разбивать.
Yandex Cloud

Yandex TTS платный/имеет квоты — проверь тарифы и лимиты у себя в аккаунте перед массовой генерацией.
Yandex Cloud

Для более «живого» звучания выбирай из списка голосов ermil, marina, ... (список в доках).
Yandex Cloud

Если хочешь SSML-контроля (паузы, ударение) — используй TTS/SSML разметку в запросах (доки описывают).
Yandex Cloud

Если хочется автоматизировать весь процесс в один bash/python workflow — я могу подготовить готовый архив со скриптами, который тебе останется только заполнить API_KEY и указать путь к файлу. (Не спрашиваю путь — оставил везде стандартные ~/Downloads/ebook2/... чтобы ты просто заменил.)

Источники (официально)

Yandex SpeechKit — REST API (примеры синтеза, auth, формат вывода).
Yandex Cloud
+1

Список голосов Yandex SpeechKit.
Yandex Cloud

ebook2audiobook (инструмент, который ты пробовал) — репозиторий / поддерживаемые форматы. (он может генерировать m4b напрямую, но у тебя ломался step с обработкой времени — поэтому мы используем Yandex TTS отдельно).
GitHub

m4b-tool — утилита для слияния mp3 → m4b и создания глав.
GitHub

Обновление: Шаг 4 — синтез через Python (yandex-speechkit)

Если удобнее использовать Python вместо bash/curl, можно синтезировать аудио так:

Требования:

- Установи зависимости проекта (в каталоге ebook2text):

```bash path=null start=null
  uv sync
  # нужен ffmpeg в PATH
  # macOS: brew install ffmpeg
```

Аутентификация:

- Заранее выставь один из вариантов (секрет не печатаем):

  ```bash path=null start=null
  export YANDEX_API_KEY={{YANDEX_API_KEY}}
  # или
  export YANDEX_IAM_TOKEN={{YANDEX_IAM_TOKEN}}
  ```

Запуск (OGG/Opus — как раньше в bash-скрипте):

```bash path=null start=null
uv run python synthesize_yandex.py \
  --in-dir ~/Downloads/ebook2/chunks \
  --out-dir ~/Downloads/ebook2/audio_chunks \
  --voice ermil --role good --ext ogg
```

Экспорт в MP3 (вместо OGG):

```bash path=null start=null
uv run python synthesize_yandex.py \
  --in-dir ~/Downloads/ebook2/chunks \
  --out-dir ~/Downloads/ebook2/audio_chunks \
  --voice ermil --role good --ext mp3
```

Примечания:

- Если синтезируешь сразу в mp3, шаг 5 (конвертация .ogg → .mp3) можно пропустить и сразу формировать list.txt и склеивать в один mp3 на главу.
- По умолчанию библиотека возвращает аудио как AudioSegment (WAV в памяти), затем мы экспортируем в нужный формат.
- Можно настраивать голос (--voice), эмоцию (--role), скорость (--speed). Для длинных текстов включён unsafe_mode (можно отключить --no-unsafe).

Что выбрать: OGG/Opus или MP3?

- Качество/битрейт: Opus обычно даёт лучшее качество речи на низких битрейтах (например, 48–64 kbps) по сравнению с MP3.
- Совместимость: MP3 максимально совместим «везде».
- Перекодирование в пайплайне:
  - Раньше: OGG → (ffmpeg) → MP3 → (m4b-tool) → M4B.
  - Если сразу MP3: минус одна перекодировка (OGG → MP3), потенциально чуть меньше деградации и быстрее.
  - Итоговый M4B обычно содержит AAC, так что на финальном шаге всё равно может быть транскодирование.
- Вывод: для чистого качества речи и маленьких файлов — OGG/Opus; для простоты и экономии шага конвертации — MP3.
