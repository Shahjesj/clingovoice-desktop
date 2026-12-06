"""Tests for CLI argument parsing (no model is loaded here)."""

from clingovoice.cli import build_parser, list_voices, run_cli


def test_list_voices_prints_curated_voices(capsys):
    assert list_voices() == 0
    out = capsys.readouterr().out
    assert "af_heart" in out
    assert "hf_alpha" in out


def test_parser_defaults():
    args = build_parser().parse_args(["--text", "hi"])
    assert args.text == "hi"
    assert args.format == "wav"
    assert args.batch is False
    assert args.speed is None


def test_parser_batch_and_format():
    args = build_parser().parse_args(
        ["--file", "x.txt", "--batch", "--format", "mp3", "--speed", "1.5"])
    assert args.batch is True
    assert args.format == "mp3"
    assert args.speed == 1.5


def test_invalid_speed_is_rejected_without_loading_model(capsys):
    rc = run_cli(["--text", "hello", "--speed", "5"])
    assert rc == 2
    assert "speed" in capsys.readouterr().err


def test_no_text_is_rejected(capsys):
    # --text "" counts as no text; engine must never be loaded.
    rc = run_cli(["--text", "   "])
    assert rc == 2
