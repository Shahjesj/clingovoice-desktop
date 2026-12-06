"""Tests for text chunking."""

from clingovoice.chunking import (
    char_count,
    split_paragraphs,
    split_sentences,
    split_text,
    word_count,
)


def test_split_short_text_is_one_chunk():
    assert split_text("Hello world.") == ["Hello world."]


def test_split_empty_text():
    assert split_text("") == []
    assert split_text("   ") == []


def test_split_respects_sentence_boundaries():
    text = "First sentence here. Second sentence here. Third one."
    chunks = split_text(text, max_chars=25)
    assert len(chunks) >= 2
    assert all(len(c) <= 25 for c in chunks)
    # Re-joining the chunks must reproduce the original text.
    assert " ".join(chunks) == text


def test_split_long_text_never_exceeds_limit():
    text = " ".join(["word"] * 500)  # 2,499 chars, no sentence breaks
    chunks = split_text(text, max_chars=400)
    assert len(chunks) > 1
    assert all(len(c) <= 400 for c in chunks)
    assert " ".join(chunks).split() == text.split()


def test_split_sentences_keeps_punctuation():
    assert split_sentences("Hi there! How are you? Fine.") == [
        "Hi there!",
        "How are you?",
        "Fine.",
    ]


def test_split_paragraphs():
    text = "Para one.\n\nPara two.\n\n\nPara three."
    assert split_paragraphs(text) == ["Para one.", "Para two.", "Para three."]


def test_counts():
    assert word_count("one two three") == 3
    assert char_count("abc") == 3
