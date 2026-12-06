"""
年報 PDF 解析：抽文字、去掉頁首頁尾、辨識章節。

各公司年報的章節寫法不同：
  - 「壹、致股東報告書」          → 準則格式
  - 「1. 致股東報告書」            → 編號 + 章名
  - 章首頁只有大數字和章名（台積電） → 「1」、「致股東報告書」分在不同行
  - 章名被排版拆成兩行             → 「關係企業暨其他特」「別記載事項」
章節名稱一律用公司自己的寫法（例如台積電第 7 章是「企業永續 (ESG)」），存成「7. 企業永續 (ESG)」。

辨識依據（依序）：
  1. PDF 書籤
  2. 目錄頁：學到「第 N 章叫什麼」（章名下一行就是 N.1 小節）
  3. 內文的章標題；短頁面（章首頁）整頁歸到新章
  4. 漏掉章標題時，用「下一章的 N.x 小節」補判
章節只能往後走，避免內文或交叉引用（「請參照 1. 致股東報告書」）誤判。
"""
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

import pymupdf

NUMERALS = '壹貳參肆伍陸柒捌玖拾'

# 常見章名 → 準則上的章次。只在找不到公司自己的章次時才用
CHAPTER_ALIASES = {
    '致股東報告書': 1, '致股東報告': 1, '致股東函': 1,
    '公司簡介': 2, '公司概況': 2,
    '公司治理報告': 3, '公司治理': 3,
    '募資情形': 4, '資本及股份': 4, '資本與股份': 4,
    '營運概況': 5,
    '財務概況': 6,
    '財務狀況及財務績效之檢討分析與風險事項': 7, '財務狀況及經營結果之檢討分析與風險事項': 7,
    '財務狀況及財務績效之檢討分析及風險事項': 7, '財務狀況及經營結果之檢討分析與風險管理': 7,
    '特別記載事項': 8, '關係企業暨其他特別記載事項': 8, '其他特別記載事項': 8,
}

CN_CHAPTER_RE = re.compile(r'^([壹貳參肆伍陸柒捌玖拾])\s*[、.]\s*(\S.{0,30})$') # 壹、致股東報告書
NUM_CHAPTER_RE = re.compile(r'^(?:第\s*)?([1-9])\s*[.、章]\s*([^\d.].{0,30})$') # 1. 致股東報告書
SUBSECTION_RE = re.compile(r'^([1-9])\.(\d{1,2})\s+[一-鿿][^,，。]{0,30}$')  # 3.4 公司治理運作情形
TOC_SUB_RE = re.compile(r'^([1-9])\.1(?!\d)') # 目錄裡的 N.1
TOC_LINE_RE = re.compile(r'(\.{4,}|…{2,}|‧{3,}|·{3,}|\s-?\s?\d{1,3}$)')
PAGE_NO_RE = re.compile(r'^[-–—\s]*\d{1,3}[-–—\s]*$')
CJK_START_RE = re.compile(r'^[一-鿿]')
CTRL_RE = re.compile(r'[\x00-\x08\x0b-\x1f\x7f]')
# 文字經過 NFKC 正規化後，全形的 ：；！？） 會變成半形，所以兩種都列
SENT_END = ('。', '！', '？', '；', '：', '」', '）', ')', '!', '?', ';', ':')
BULLET_RE = re.compile(r'^([一二三四五六七八九十]+、|[（(][一二三四五六七八九十\d]+[）)]|\d+[.、]|[●◆■▲•‧–-])')
HEADING_RE = re.compile(r'^\d+(\.\d+)+\s')  # 2.1 公司簡介、3.2.4 公司治理主管
OPENER_MAX_LINES = 10 # 章首頁通常只有大數字、一句引言和章名


@dataclass
class Page:
    page_no: int # 從1開始，跟PDF一致
    section: str | None
    text: str


def _norm(s: str) -> str:
    # NFKC：把 PDF 常見的「CJK 相容表意文字」（例如 U+F9DD 的「利」）轉回標準字；再去掉控制字元
    return CTRL_RE.sub('', unicodedata.normalize('NFKC', s)).strip()


def _key(s: str) -> str:
    """比對章名用：去空白、去結尾的章次數字"""
    return re.sub(r'\d+$', '', re.sub(r'\s+', '', s))


SHORT_TITLE_RE = re.compile(r'^[^,，。:：;；、]{1,15}$') # 短、無標點：多半是小標題（●產業發展）
ALNUM_EDGE_RE = re.compile(r'[0-9A-Za-z%)]$')


def _merge_lines(lines: list[str]) -> str:
    """PDF 會在句子中間斷行；把同一段的行接回去（小節標題、短標題保持獨立一行）"""
    paras: list[str] = []
    prev_heading = False
    for line in lines:
        is_heading = bool(HEADING_RE.match(line)) and len(line) <= 40
        if (paras and not prev_heading and not is_heading
                and not paras[-1].endswith(SENT_END) and not BULLET_RE.match(line)):
            # 表格常見數字接數字(1,245,836,616 830,509,542)，中間補空格以免黏成一串
            sep = ' ' if ALNUM_EDGE_RE.search(paras[-1]) and line[:1].isascii() and line[:1].isalnum() else ''
            paras[-1] += sep + line
        else:
            paras.append(line)
        prev_heading = is_heading or bool(SHORT_TITLE_RE.match(line))
    return '\n'.join(paras)


def _is_toc(lines: list[str]) -> bool:
    return sum(1 for ln in lines if TOC_LINE_RE.search(ln)) >= 5


def _learn_titles(raw: list[list[str]]) -> dict[int, str]:
    """從目錄頁學章名：「章名」的下一行是「N.1 …」"""
    titles: dict[int, str] = {}
    for lines in raw[:12]:
        if not _is_toc(lines):
            continue
        for i, ln in enumerate(lines[1:], 1):
            m = TOC_SUB_RE.match(ln)
            prev = lines[i - 1]
            if not m or TOC_LINE_RE.search(prev) or TOC_SUB_RE.match(prev) or not CJK_START_RE.match(prev):
                continue
            parts = prev.split()
            title = parts[-1] if len(parts) > 1 and CJK_START_RE.match(parts[-1]) else prev
            titles.setdefault(int(m.group(1)), title)
    return titles


class _ChapterMatcher:
    def __init__(self, learned: dict[int, str]):
        self.learned = learned
        self.known: dict[str, tuple[int, str]] = {_key(t): (n, t) for t, n in CHAPTER_ALIASES.items()}
        self.known.update({_key(t): (n, t) for n, t in learned.items()}) # 公司自己的章名優先

    def title_of(self, n: int) -> str:
        return self.learned.get(n) or next((t for t, k in CHAPTER_ALIASES.items() if k == n), f'第{n}章')

    def match(self, lines: list[str], i: int) -> tuple[int | None, str, int] | None:
        """lines[i] 起是否為章標題 → (章次或 None, 章名, 用掉幾行)"""
        ln = lines[i]
        if TOC_LINE_RE.search(ln) or ln.startswith(('「', '請', '詳')):
            return None
        if m := CN_CHAPTER_RE.match(ln):
            return NUMERALS.index(m.group(1)) + 1, m.group(2).strip(), 1
        if (m := NUM_CHAPTER_RE.match(ln)) and _key(m.group(2)) in self.known:
            return int(m.group(1)), m.group(2).strip(), 1
        for span in (1, 2): # 章名可能被拆成兩行
            if i + span > len(lines):
                break
            joined = ''.join(lines[i:i + span])
            if (hit := self.known.get(_key(joined))) and len(joined) <= 40:
                n, title = hit
                return n, title, span
        return None


def _sections_from_bookmarks(doc, matcher: _ChapterMatcher) -> dict[int, tuple[int, str]] | None:
    """用 PDF 書籤決定每章的起始頁；可用的第一層書籤少於 3 個就放棄"""
    starts: dict[int, tuple[int, str]] = {}
    for level, title, page in doc.get_toc(simple=True):
        if level != 1 or page <= 0:
            continue
        t = _norm(title)
        hit = matcher.match([t], 0)
        if hit and hit[0] and hit[0] not in starts:
            starts[hit[0]] = (page, hit[1])
    return starts if len(starts) >= 3 else None


def parse_pdf(path: str) -> tuple[list[Page], int]:
    doc = pymupdf.open(path)
    raw = [[s for ln in page.get_text('text').splitlines() if (s := _norm(ln))] for page in doc]
    page_count = len(raw)

    # 出現在三成以上頁面的短行，視為頁首頁尾（公司名、「年報」字樣等）
    freq = Counter(ln for lines in raw for ln in set(lines) if len(ln) < 40)
    boilerplate = {ln for ln, n in freq.items() if page_count >= 5 and n >= page_count * 0.3}

    matcher = _ChapterMatcher(_learn_titles(raw))
    bookmarks = _sections_from_bookmarks(doc, matcher)

    pages: list[Page] = []
    current, label = 0, None

    def enter(n: int, title: str):
        nonlocal current, label
        current, label = n, f'{n}. {title}'

    for i, lines in enumerate(raw, 1):
        lines = [ln for ln in lines if ln not in boilerplate]
        # 目錄頁（很多行帶頁碼，或一頁出現三個以上章名）跳過，也不改變目前章節
        if not lines or _is_toc(lines) or sum(1 for j in range(len(lines)) if matcher.match(lines, j)) >= 3:
            continue

        # 頁碼與章首頁的大數字只出現在頁面頭尾；只在頭尾拿掉，避免刪到表格裡的數字。
        # 不拿這些數字判斷章次：1 位數的頁碼很常見，會被誤認成章次
        edge = set(range(min(3, len(lines)))) | set(range(max(0, len(lines) - 2), len(lines)))
        lines = [ln for j, ln in enumerate(lines) if not (j in edge and PAGE_NO_RE.match(ln))]
        if not lines:
            continue
        is_opener = len(lines) <= OPENER_MAX_LINES

        if bookmarks: # 有書籤：整頁依書籤歸章
            for n, (start, title) in bookmarks.items():
                if i >= start and n > current:
                    enter(n, title)
            pages.append(Page(i, label, _merge_lines(lines)))
            continue

        body: list[str] = []
        j = 0
        while j < len(lines):
            ln = lines[j]
            hit = matcher.match(lines, j)
            n, title, used = (hit if hit else (None, '', 1))
            if hit and n and n > current and (is_opener or n == current + 1 or CN_CHAPTER_RE.match(ln)
                                              or NUM_CHAPTER_RE.match(ln)):
                if body and not is_opener: # 章標題前的內容屬於上一章
                    pages.append(Page(i, label, _merge_lines(body)))
                    body = []
                enter(n, title)
                j += used  # 章標題本身不放進內文
                continue
            if (m := SUBSECTION_RE.match(ln)) and int(m.group(1)) == current + 1:
                if body:
                    pages.append(Page(i, label, _merge_lines(body)))
                    body = []
                enter(int(m.group(1)), matcher.title_of(int(m.group(1)))) # 小節標題保留在內文
            body.append(ln)
            j += 1
        if body:
            pages.append(Page(i, label, _merge_lines(body)))

    return pages, page_count


def looks_scanned(pages: list[Page], page_count: int) -> bool:
    """抽得到文字的頁數不到一半，多半是掃描檔，需要OCR"""
    return len({p.page_no for p in pages}) < page_count * 0.5
