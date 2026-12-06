"""Text chunking for TTS.

Kokoro's phonemizer has a hard limit (MAX_PHONEME_LENGTH = 510
phonemes per chunk), so long text must be split before synthesis.
We split on sentence boundaries first, then on commas/semicolons,
and finally hard-split very long words — so a chunk never breaks
mid-sentence unless it has to.
"""

import re

MAX_CHUNK_CHARS = 400

_SENTENCE_END = re.compile(r"(?<=[.!?…।])\s+")
_CLAUSE_SEP = re.compile(r"(?<=[,;:])\s+")


def split_sentences(text: str) -> list[str]:
    """Split text into sentences, keeping the punctuation."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    parts = _SENTENCE_END.split(text)
    return [p.strip() for p in parts if p.strip()]


def split_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split text into chunks of at most ``max_chars`` characters.

    Prefers sentence boundaries, then clause boundaries, then words.
    Every returned chunk is non-empty and no chunk exceeds the limit
    unless it is a single unbreakable word longer than the limit.
    """
    chunks: list[str] = []
    current = ""

    def flush():
        nonlocal current
        if current.strip():
            chunks.append(current.strip())
        current = ""

    for sentence in split_sentences(text):
        if len(sentence) <= max_chars:
            if current and len(current) + 1 + len(sentence) > max_chars:
                flush()
            current = f"{current} {sentence}".strip() if current else sentence
            continue
        # Long sentence: split on clauses.
        for clause in _CLAUSE_SEP.split(sentence):
            clause = clause.strip()
            if not clause:
                continue
            if len(clause) <= max_chars:
                if current and len(current) + 1 + len(clause) > max_chars:
                    flush()
                current = f"{current} {clause}".strip() if current else clause
                continue
            # Very long clause: split on words.
            for word in clause.split():
                if current and len(current) + 1 + len(word) > max_chars:
                    flush()
                current = f"{current} {word}".strip() if current else word
    flush()
    return chunks


def split_paragraphs(text: str) -> list[str]:
    """Split text into paragraphs (blank-line separated) for batch mode."""
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def word_count(text: str) -> int:
    return len(text.split())


def char_count(text: str) -> int:
    return len(text)
