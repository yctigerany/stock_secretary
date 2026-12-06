import re

from app.rag.pdf_parser import Page

_SENT_SPLIT = re.compile(r'(?<=[。！？!?；;])')


def _split_long(paragraph: str, max_chars: int) -> list[str]:
    """段落太長時，依句號切開再重新組合；連一句都超長（例如表格）就硬切"""
    if len(paragraph) <= max_chars:
        return [paragraph]
    out, buf = [], ''
    for sent in _SENT_SPLIT.split(paragraph):
        while len(sent) > max_chars:
            if buf:
                out.append(buf)
                buf = ''
            out.append(sent[:max_chars])
            sent = sent[max_chars:]
        if buf and len(buf) + len(sent) > max_chars:
            out.append(buf)
            buf = ''
        buf += sent
    if buf:
        out.append(buf)
    return out


def chunk_pages(pages: list[Page], max_chars: int = 800) -> list[dict]:
    """
    同一章節內，以段落為單位合併成約 max_chars 字的 chunk；換章節一定切開。
    每個 chunk 記錄起訖頁碼，相鄰 chunk 重疊一個短段落。
    """
    units = [(p.section, p.page_no, u)
             for p in pages
             for para in p.text.split('\n') if para.strip()
             for u in _split_long(para.strip(), max_chars)]

    chunks: list[dict] = []
    buf: list[tuple[int, str]] = []
    section = None

    def flush():
        if buf:
            chunks.append({'section': section, 'page_start': buf[0][0], 'page_end': buf[-1][0],
                           'content': '\n'.join(t for _, t in buf)})

    for sec, page_no, text in units:
        if sec != section:
            flush()
            buf, section = [], sec
        elif buf and sum(len(t) for _, t in buf) + len(text) > max_chars:
            flush()
            last = buf[-1]
            buf = [last] if len(last[1]) < max_chars // 4 else []
        buf.append((page_no, text))
    flush()
    return chunks
