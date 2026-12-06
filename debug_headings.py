"""
列出年報中疑似章節標題的行，用來調整 pdf_parser.CHAPTER_RE。
用法：python debug_headings.py data/annual_reports/年報檔名.pdf
結果寫到 headings.txt（UTF-8），避免 Windows 終端機的 cp950 編碼錯誤。
"""
import re
import sys
import unicodedata

import pymupdf

path = sys.argv[1]
doc = pymupdf.open(path)
KEYWORDS = re.compile(r'致股東|公司簡介|公司治理|募資|營運概況|財務概況|風險事項|特別記載')

with open('headings.txt', 'w', encoding='utf-8') as out:
    out.write(f'總頁數：{len(doc)}\n')
    out.write(f'第 1 頁尺寸：{doc[0].rect}（寬大於高代表是橫式跨頁）\n\n')
    toc = doc.get_toc(simple=True)
    out.write(f'PDF 書籤（共 {len(toc)} 個，只列前兩層）：\n')
    for level, title, page in toc:
        if level <= 2:
            out.write(f'  {"  " * (level - 1)}L{level} p{page:>3} | {unicodedata.normalize("NFKC", title)}\n')
    out.write('\n內文中疑似章節標題的行：\n')
    for i, page in enumerate(doc, 1):
        for line in page.get_text('text').splitlines():
            s = unicodedata.normalize('NFKC', line).strip()
            if KEYWORDS.search(s) and len(s) <= 40:
                out.write(f'p{i:>3} | {s!r}\n')

print('已寫入 headings.txt')
