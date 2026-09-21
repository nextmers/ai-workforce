import os
import re
import sys

MAX_CHUNK_CHARS = 2500

_CODE_FENCE = re.compile(r"```.*?```", re.DOTALL)
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_HEADING = re.compile(r"^#{1,6}\s*", re.MULTILINE)
_EMPHASIS = re.compile(r"(\*\*|__|\*|_|`|~~)")
_LIST_BULLET = re.compile(r"^\s*[-*+]\s+", re.MULTILINE)
_BLOCKQUOTE = re.compile(r"^>\s?", re.MULTILINE)
_TABLE_SEP = re.compile(r"^\s*\|?[\s:|-]+\|?\s*$", re.MULTILINE)
_TABLE_PIPE = re.compile(r"\|")
_HR = re.compile(r"^\s*([-*_]\s*){3,}$", re.MULTILINE)
_TAG = re.compile(r"</?[a-zA-Z][^>]*>")
_MULTI_BLANK = re.compile(r"\n{3,}")


def load_text(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def strip_markdown(text: str) -> str:
    text = _CODE_FENCE.sub(" ", text)
    text = _IMAGE.sub(" ", text)
    text = _LINK.sub(r"\1", text)
    text = _HEADING.sub("", text)
    text = _LIST_BULLET.sub("", text)
    text = _BLOCKQUOTE.sub("", text)
    text = _TABLE_SEP.sub("", text)
    text = _TABLE_PIPE.sub(" ", text)
    text = _HR.sub(" ", text)
    text = _TAG.sub(" ", text)
    text = _EMPHASIS.sub("", text)
    text = _MULTI_BLANK.sub("\n\n", text)
    return text.strip()


def _split_paragraphs(text: str, limit: int):
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks = []
    current = ""
    for p in paragraphs:
        if len(current) + len(p) + 2 <= limit:
            current = f"{current}\n\n{p}" if current else p
        else:
            if current:
                chunks.append(current)
            if len(p) <= limit:
                current = p
            else:
                for s in _split_sentences(p, limit):
                    chunks.append(s)
                current = ""
    if current:
        chunks.append(current)
    return chunks


def _split_sentences(text: str, limit: int):
    sentences = re.split(r"(?<=[.!?…])\s+", text)
    chunks = []
    current = ""
    for s in sentences:
        if len(current) + len(s) + 1 <= limit:
            current = f"{current} {s}" if current else s
        else:
            if current:
                chunks.append(current)
            while len(s) > limit:
                cut = s.rfind(" ", 0, limit)
                if cut == -1:
                    cut = limit
                chunks.append(s[:cut])
                s = s[cut:].lstrip()
            current = s
    if current:
        chunks.append(current)
    return chunks


def split_chunks(text: str, max_chars: int = MAX_CHUNK_CHARS, is_markdown: bool = True):
    if is_markdown:
        text = strip_markdown(text)
    return _split_paragraphs(text, max_chars)
