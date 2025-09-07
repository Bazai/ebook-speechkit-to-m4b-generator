#!/usr/bin/env python3
# extract_chapters.py
# pip install ebooklib beautifulsoup4 lxml

from ebooklib import epub
from bs4 import BeautifulSoup
import sys, os, re, html

def text_from_item(item):
    soup = BeautifulSoup(item.get_content(), "lxml")
    # удалим навигацию/таблицы содержания
    for nav in soup.select('nav'):
        nav.decompose()
    txt = soup.get_text("\n")
    txt = re.sub(r'\n{2,}', '\n\n', txt)
    return txt.strip()

def flatten_toc(toc, out):
    from ebooklib import epub as _epub
    for node in toc:
        # node can be Link or (Link, [subitems])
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
toc = book.toc
chap_list = []
flatten_toc(toc, chap_list)

# fallback: если TOC пуст — используем все document items in spine order
if not chap_list:
    docs = [i for i in book.get_items_of_type(ebooklib.ITEM_DOCUMENT)]
    for idx, item in enumerate(docs, 1):
        title = item.get_id()
        href = item.get_name()
        chap_list.append((title, href))

for i, (title, href) in enumerate(chap_list, 1):
    href_clean = href.split('#')[0]
    item = book.get_item_with_href(href_clean)
    if item is None:
        # попробовать по id
        try:
            item = book.get_item_with_id(href_clean)
        except:
            item = None
    if item is None:
        continue
    text = text_from_item(item)
    safe_title = re.sub(r'[^0-9A-Za-zА-Яа-я _-]', '_', title)[:80].strip()
    fname = f"{i:04d} - {safe_title}.txt"
    with open(os.path.join(out_dir, fname), "w", encoding="utf-8") as f:
        f.write(text)
    print("Wrote", fname)
