"""ClingoVoice desktop GUI (CustomTkinter, dark premium theme).

Layout: header with app name + offline badges, a large script card on
the left, a voice & sound sidebar on the right, a prominent Generate
button, clean secondary actions, a styled progress bar, and a history
list of real rows (not a raw listbox). Generation runs in a background
thread so the window never freezes.

Design system: near-black background, one teal accent used everywhere,
rounded cards, generous spacing, one sans font family throughout.
"""

import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

import customtkinter as ctk
import numpy as np

from .audio import play_wav, stop_playback, wav_to_mp3, write_wav
from .chunking import char_count, word_count
from .engine import SAMPLE_RATE, TTSEngine
from .preview import get_preview, preview_text_for_lang
from .settings import add_history, load_history, load_settings, save_settings
from .voices import LANGUAGES, get_voice, voices_for_lang

APP_TITLE = "ClingoVoice"

# -- design system ---------------------------------------------------------
BG = "#0E1116"          # near-black app background
CARD = "#171B22"        # card surface
CARD2 = "#20242E"       # raised surface (inputs, rows, pills)
INPUT = "#10131A"       # text area background
BORDER = "#2A3040"      # hairline borders
ACCENT = "#14B8A6"      # teal — the one accent colour
ACCENT_HOVER = "#0D9488"
ACCENT_DARK_TEXT = "#04211D"   # dark text on the teal Generate button
TEXT = "#EDF0F5"
MUTED = "#8B94A7"
FAINT = "#6B7386"

SAMPLE_TEXT = (
    "Hello, this is ClingoVoice, a free desktop text to speech app. "
    "Type anything, pick a voice, and generate audio right on your computer."
)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title(APP_TITLE)
        self.geometry("1080x800")
        self.minsize(980, 680)
        self.configure(fg_color=BG)
        self.settings = load_settings()
        self.engine = TTSEngine()
        self._job_queue: queue.Queue = queue.Queue()
        self._player = None
        self._preview_player = None
        self._preview_playing = False
        self._preview_wav: Path | None = None
        self._last_wav: Path | None = None
        self._last_samples: np.ndarray | None = None
        self._build_ui()
        self._refresh_history()
        self.after(200, self._poll_queue)

    # -- fonts --------------------------------------------------------------
    @staticmethod
    def _font(size: int, weight: str = "normal"):
        return ctk.CTkFont(size=size, weight=weight)

    # -- UI construction ----------------------------------------------------
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_main()
        self._build_history()

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 6))
        header.grid_columnconfigure(1, weight=1)

        dot = ctk.CTkLabel(header, text="●", font=self._font(20),
                           text_color=ACCENT)
        dot.grid(row=0, column=0, sticky="w", padx=(0, 10))
        title = ctk.CTkLabel(header, text="ClingoVoice",
                             font=self._font(24, "bold"), text_color=TEXT)
        title.grid(row=0, column=1, sticky="w")
        tagline = ctk.CTkLabel(
            header, text="Free offline AI text-to-speech  ·  Kokoro-82M  ·  no sign-up, no uploads",
            font=self._font(12), text_color=MUTED)
        tagline.grid(row=1, column=1, sticky="w", pady=(2, 0))

        pill = ctk.CTkLabel(header, text="  ●  100% OFFLINE  ",
                            font=self._font(11, "bold"), text_color=ACCENT,
                            fg_color=CARD2, corner_radius=12, height=28)
        pill.grid(row=0, column=2, rowspan=2, sticky="e", padx=(12, 0))

    def _build_main(self):
        main = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        main.grid(row=1, column=0, sticky="nsew", padx=24, pady=6)
        main.grid_columnconfigure(0, weight=1)
        main.grid_columnconfigure(1, minsize=300)
        main.grid_rowconfigure(0, weight=1)

        self._build_script_card(main)
        self._build_sidebar(main)

    def _build_script_card(self, main):
        left = ctk.CTkFrame(main, fg_color=BG, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(left, fg_color=CARD, corner_radius=16,
                            border_width=1, border_color=BORDER)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(card, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 4))
        head.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(head, text="YOUR SCRIPT", font=self._font(11, "bold"),
                     text_color=MUTED).grid(row=0, column=0, sticky="w")
        self.count_var = tk.StringVar(value="0 words · 0 characters")
        ctk.CTkLabel(head, textvariable=self.count_var,
                     font=self._font(11, "bold"), text_color=ACCENT,
                     fg_color=CARD2, corner_radius=12, height=26
                     ).grid(row=0, column=1, sticky="e")

        self.text = ctk.CTkTextbox(card, wrap="word", font=self._font(14),
                                   fg_color=INPUT, text_color=TEXT,
                                   border_width=0, corner_radius=12,
                                   height=180)
        self.text.grid(row=1, column=0, sticky="nsew", padx=18, pady=(8, 8))
        self.text.bind("<<Modified>>", self._on_text_change)
        self.text.bind("<KeyRelease>", self._on_text_change)

        foot = ctk.CTkFrame(card, fg_color="transparent")
        foot.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 16))
        self.btn_open = ctk.CTkButton(
            foot, text="Open .txt / .md…", command=self._open_file,
            fg_color="transparent", border_width=1, border_color=BORDER,
            text_color=TEXT, hover_color=CARD2, corner_radius=10, height=34,
            font=self._font(12))
        self.btn_open.pack(side="left")
        ctk.CTkButton(
            foot, text="Clear", command=self._clear_text,
            fg_color="transparent", border_width=1, border_color=BORDER,
            text_color=MUTED, hover_color=CARD2, corner_radius=10, height=34,
            font=self._font(12)).pack(side="left", padx=(8, 0))

        # Generate — the one big accent action.
        self.btn_gen = ctk.CTkButton(
            left, text="▶   Generate audio", command=self._generate,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            text_color=ACCENT_DARK_TEXT, corner_radius=12, height=52,
            font=self._font(15, "bold"))
        self.btn_gen.grid(row=1, column=0, sticky="ew", pady=(14, 0))

        actions = ctk.CTkFrame(left, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        for i in range(4):
            actions.grid_columnconfigure(i, weight=1)
        self.btn_play = self._secondary_btn(actions, "▶  Play", self._play, 0)
        self.btn_stop = self._secondary_btn(actions, "■  Stop", self._stop, 1)
        self.btn_wav = self._secondary_btn(actions, "Save WAV", self._save_wav, 2)
        self.btn_mp3 = self._secondary_btn(actions, "Save MP3", self._save_mp3, 3)
        for btn in (self.btn_play, self.btn_stop, self.btn_wav, self.btn_mp3):
            btn.configure(state="disabled")

        self.progress = ctk.CTkProgressBar(
            left, fg_color=BORDER, progress_color=ACCENT,
            height=10, corner_radius=5)
        self.progress.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        self.progress.set(0)
        self.status_var = tk.StringVar(
            value="Ready. Model downloads once on first run (~338 MB), then works offline.")
        ctk.CTkLabel(left, textvariable=self.status_var,
                     font=self._font(12), text_color=MUTED, anchor="w"
                     ).grid(row=4, column=0, sticky="ew", pady=(8, 0))

    def _secondary_btn(self, parent, text, command, col):
        btn = ctk.CTkButton(parent, text=text, command=command,
                            fg_color="transparent", border_width=1,
                            border_color=BORDER, text_color=TEXT,
                            hover_color=CARD2, corner_radius=10, height=40,
                            font=self._font(13))
        btn.grid(row=0, column=col, sticky="ew", padx=(0, 8) if col < 3 else (0, 0))
        return btn

    def _build_sidebar(self, main):
        # Scrollable so the controls are never clipped, even on a
        # short window — the frame's requested height stays bounded.
        side = ctk.CTkScrollableFrame(
            main, fg_color=CARD, corner_radius=16,
            border_width=1, border_color=BORDER, height=420,
            scrollbar_button_color=CARD2,
            scrollbar_button_hover_color=BORDER)
        side.grid(row=0, column=1, sticky="nsew")
        side.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(side, text="VOICE & SOUND", font=self._font(11, "bold"),
                     text_color=MUTED, anchor="w"
                     ).pack(anchor="w", padx=18, pady=(18, 4))

        self.lang_var = tk.StringVar(value=self.settings["language"])
        self.lang_combo = ctk.CTkComboBox(
            side, variable=self.lang_var, state="readonly",
            values=[f"{code} — {name}" for code, name in LANGUAGES.items()],
            command=self._on_lang_change,
            fg_color=INPUT, button_color=ACCENT, button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=CARD2, text_color=TEXT,
            corner_radius=10, height=38, font=self._font(13))
        self._section(side, "Language", self.lang_combo)
        self.lang_combo.set(
            f"{self.settings['language']} — "
            f"{LANGUAGES.get(self.settings['language'], '')}")

        self.voice_var = tk.StringVar(value=self.settings["voice"])
        self.voice_combo = ctk.CTkComboBox(
            side, variable=self.voice_var, state="readonly",
            fg_color=INPUT, button_color=ACCENT, button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=CARD2, text_color=TEXT,
            corner_radius=10, height=38, font=self._font(13),
            command=self._on_voice_change)
        self._section(side, "Voice", self.voice_combo)
        self._fill_voices()
        self.voice_meta_var = tk.StringVar(value="")
        ctk.CTkLabel(side, textvariable=self.voice_meta_var,
                     font=self._font(12), text_color=MUTED, anchor="w"
                     ).pack(anchor="w", padx=18, pady=(2, 0))
        self._update_voice_meta()

        # Voice preview — hear a voice before selecting it.
        self.btn_preview = ctk.CTkButton(
            side, text="▶  Preview voice", command=self._on_preview_click,
            fg_color="transparent", border_width=1, border_color=ACCENT,
            text_color=ACCENT, hover_color=CARD2, corner_radius=10,
            height=38, font=self._font(13, "bold"))
        self.btn_preview.pack(fill="x", padx=18, pady=(8, 0))
        ctk.CTkLabel(side,
                     text="Hear a sample first — pre-installed, plays instantly.",
                     font=self._font(11), text_color=FAINT, anchor="w",
                     wraplength=250, justify="left"
                     ).pack(anchor="w", padx=18, pady=(0, 0))

        self.speed_var = tk.DoubleVar(value=self.settings["speed"])
        self.pitch_var = tk.DoubleVar(value=self.settings["pitch"])
        self.volume_var = tk.DoubleVar(value=self.settings["volume"])
        self.speed_val = tk.StringVar(value=f"{self.settings['speed']:.2f}×")
        self.pitch_val = tk.StringVar(value=f"{self.settings['pitch']:+.0f} st")
        self.volume_val = tk.StringVar(value=f"{self.settings['volume']:.2f}")
        self._slider(side, "Speed", self.speed_var, self.speed_val,
                     0.5, 2.0, lambda v: f"{float(v):.2f}×")
        self._slider(side, "Pitch", self.pitch_var, self.pitch_val,
                     -12, 12, lambda v: f"{float(v):+.0f} st")
        self._slider(side, "Volume", self.volume_var, self.volume_val,
                     0.0, 1.5, lambda v: f"{float(v):.2f}")

        divider = ctk.CTkFrame(side, fg_color=BORDER, height=1, corner_radius=0)
        divider.pack(fill="x", padx=18, pady=(8, 6))

        ctk.CTkLabel(side,
                     text="⚡  Kokoro-82M · on-device · offline",
                     font=self._font(12), text_color=MUTED, anchor="w",
                     wraplength=240, justify="left"
                     ).pack(anchor="w", padx=18, pady=(0, 8))

    def _section(self, parent, label, widget):
        ctk.CTkLabel(parent, text=label, font=self._font(12, "bold"),
                     text_color=TEXT, anchor="w").pack(anchor="w", padx=18, pady=(6, 2))
        widget.pack(fill="x", padx=18)

    def _slider(self, parent, label, var, val_var, lo, hi, fmt):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(6, 2))
        row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(row, text=label, font=self._font(12, "bold"),
                     text_color=TEXT).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(row, textvariable=val_var, font=self._font(12, "bold"),
                     text_color=ACCENT).grid(row=0, column=1, sticky="e")
        slider = ctk.CTkSlider(parent, from_=lo, to=hi,
                               fg_color=CARD2, progress_color=ACCENT,
                               button_color=ACCENT,
                               button_hover_color=ACCENT_HOVER, height=16,
                               command=lambda v: self._on_slider(var, val_var, v, fmt))
        slider.pack(fill="x", padx=18, pady=(0, 2))
        slider.set(var.get())

    def _on_slider(self, var, val_var, value, fmt):
        var.set(float(value))
        val_var.set(fmt(value))

    def _build_history(self):
        # Fixed height: the scrollable list must never eat the main area.
        card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=16,
                            border_width=1, border_color=BORDER, height=156)
        card.grid(row=2, column=0, sticky="ew", padx=24, pady=(6, 20))
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)
        card.grid_propagate(False)

        head = ctk.CTkFrame(card, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 6))
        head.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(head, text="RECENT GENERATIONS",
                     font=self._font(11, "bold"), text_color=MUTED
                     ).grid(row=0, column=0, sticky="w")
        self.history_count_var = tk.StringVar(value="")
        ctk.CTkLabel(head, textvariable=self.history_count_var,
                     font=self._font(11), text_color=FAINT
                     ).grid(row=0, column=1, sticky="e")

        self.history_box = ctk.CTkScrollableFrame(
            card, fg_color="transparent", corner_radius=12, height=96,
            scrollbar_button_color=CARD2, scrollbar_button_hover_color=BORDER)
        self.history_box.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 12))
        self.history_box.grid_columnconfigure(0, weight=1)
        self._history_rows: list = []

    # -- voice / language ---------------------------------------------------
    def _fill_voices(self):
        lang = self.lang_var.get().split(" — ")[0]
        voices = voices_for_lang(lang)
        labels = [v.label for v in voices]
        self.voice_combo.configure(values=labels)
        current = self.settings["voice"]
        try:
            voice = get_voice(current)
            if voice in voices:
                self.voice_combo.set(voice.label)
                return
        except ValueError:
            pass
        if voices:
            self.voice_combo.set(voices[0].label)

    def _on_lang_change(self, _value=None):
        self._stop_preview()
        self.settings["language"] = self.lang_var.get().split(" — ")[0]
        self._fill_voices()
        self._update_voice_meta()

    def _on_voice_change(self, _value=None):
        self._stop_preview()
        self._update_voice_meta()

    def _update_voice_meta(self):
        try:
            voice = get_voice(self._selected_voice_id())
            lang_name = LANGUAGES.get(voice.lang, voice.lang)
            self.voice_meta_var.set(f"{voice.gender} · {voice.accent} · {lang_name}")
        except ValueError:
            self.voice_meta_var.set("")

    def _selected_voice_id(self) -> str:
        label = self.voice_combo.get()
        for v in voices_for_lang(self.lang_var.get().split(" — ")[0]):
            if v.label == label:
                return v.id
        return self.settings["voice"]

    # -- text ---------------------------------------------------------------
    def _on_text_change(self, _event=None):
        text = self.text.get("1.0", "end")
        self.count_var.set(f"{word_count(text)} words · {char_count(text)} characters")
        try:
            self.text.edit_modified(False)
        except Exception:
            pass

    def _clear_text(self):
        self.text.delete("1.0", "end")
        self._on_text_change()

    def _open_file(self):
        path = filedialog.askopenfilename(
            title="Open text file",
            filetypes=[("Text files", "*.txt *.md"), ("All files", "*.*")],
        )
        if path:
            self.text.delete("1.0", "end")
            self.text.insert("1.0", Path(path).read_text(encoding="utf-8"))
            self._on_text_change()

    # -- voice preview ------------------------------------------------------
    def _stop_all_playback(self):
        """Stop whichever audio is playing (main or preview) — one
        player at a time, so the two never overlap."""
        self._stop_preview()
        if self._player is not None:
            stop_playback(self._player)
            self._player = None

    def _stop_preview(self):
        if self._preview_player is not None:
            stop_playback(self._preview_player)
            self._preview_player = None
        if self._preview_playing:
            self._preview_playing = False
            if hasattr(self, "btn_preview"):
                self.btn_preview.configure(text="▶  Preview voice")
                self.btn_preview.configure(state="normal")

    def _on_preview_click(self):
        if self._preview_playing:
            self._stop_preview()
            self.status_var.set("Preview stopped.")
            return
        voice = self._selected_voice_id()
        lang = self.lang_var.get().split(" — ")[0]
        # Stop any main-audio playback first — one player at a time.
        if self._player is not None:
            stop_playback(self._player)
            self._player = None
        self.btn_preview.configure(text="Generating preview…", state="disabled")
        self.status_var.set(f"Generating preview for {voice}…")
        thread = threading.Thread(
            target=self._preview_worker, args=(voice, lang), daemon=True)
        thread.start()

    def _preview_worker(self, voice, lang):
        try:
            path = get_preview(self.engine, voice=voice, lang=lang)
            self._job_queue.put(("preview_done", path, voice))
        except Exception as exc:  # noqa: BLE001 - shown to the user
            self._job_queue.put(("preview_error", str(exc)))

    def _on_preview_ready(self, path, voice):
        self._preview_wav = path
        self._preview_playing = True
        self.btn_preview.configure(text="■  Stop preview", state="normal")
        try:
            self._preview_player = play_wav(path)
            self.status_var.set(f"Playing preview — {voice} …")
        except RuntimeError as exc:
            self._preview_playing = False
            self.btn_preview.configure(text="▶  Preview voice")
            messagebox.showerror("Cannot play preview", str(exc))

    # -- generation ---------------------------------------------------------
    def _generate(self):
        text = self.text.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("No text", "Type or paste some text first.")
            return
        self._stop_preview()
        self._save_current_settings()
        voice = self._selected_voice_id()
        lang = self.lang_var.get().split(" — ")[0]
        self.btn_gen.configure(state="disabled")
        self.progress.set(0)
        self.status_var.set("Loading model (first run downloads it)…")
        thread = threading.Thread(
            target=self._generate_worker,
            args=(text, voice, lang, self.speed_var.get(),
                  self.pitch_var.get(), self.volume_var.get()),
            daemon=True,
        )
        thread.start()

    def _generate_worker(self, text, voice, lang, speed, pitch, volume):
        try:
            def progress(done, total):
                self._job_queue.put(("progress", done, total))

            samples, sr = self.engine.synthesize(
                text, voice=voice, speed=speed, pitch_semitones=pitch,
                volume=volume, lang=lang, progress_cb=progress,
            )
            self._job_queue.put(("done", samples, sr, text, voice, speed))
        except Exception as exc:  # noqa: BLE001 - shown to the user
            self._job_queue.put(("error", str(exc)))

    def _poll_queue(self):
        try:
            while True:
                msg = self._job_queue.get_nowait()
                kind = msg[0]
                if kind == "progress":
                    _, done, total = msg
                    self.progress.set(done / max(total, 1))
                    self.status_var.set(f"Generating… chunk {done}/{total}")
                elif kind == "done":
                    _, samples, sr, text, voice, speed = msg
                    self._on_generated(samples, sr, text, voice, speed)
                elif kind == "error":
                    self.btn_gen.configure(state="normal")
                    self.status_var.set("Ready.")
                    messagebox.showerror("Generation failed", msg[1])
                elif kind == "preview_done":
                    _, path, voice = msg
                    self._on_preview_ready(path, voice)
                elif kind == "preview_error":
                    self.btn_preview.configure(
                        text="▶  Preview voice", state="normal")
                    self.status_var.set("Ready.")
                    messagebox.showerror("Preview failed", msg[1])
        except queue.Empty:
            pass
        # Preview finished on its own (player exited) — reset the button.
        if self._preview_playing and self._preview_player is not None:
            try:
                if self._preview_player.poll() is not None:
                    self._stop_preview()
                    self.status_var.set("Preview finished.")
            except Exception:
                pass
        self.after(200, self._poll_queue)

    def _on_generated(self, samples, sr, text, voice, speed):
        out_dir = Path(self.settings["output_dir"])
        out_dir.mkdir(parents=True, exist_ok=True)
        from datetime import datetime

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self._last_wav = out_dir / f"clingovoice-{stamp}.wav"
        write_wav(self._last_wav, samples, sr)
        self._last_samples = samples
        add_history(self._last_wav, text, voice, speed)
        self.progress.set(1)
        self.status_var.set(
            f"Done — {len(samples) / sr:.1f}s of audio saved to {self._last_wav}"
        )
        for btn in (self.btn_play, self.btn_stop, self.btn_wav, self.btn_mp3):
            btn.configure(state="normal")
        self.btn_gen.configure(state="normal")
        self._refresh_history()

    # -- playback / saving ----------------------------------------------------
    def _play(self):
        if not self._last_wav or not self._last_wav.exists():
            return
        self._stop_preview()
        try:
            self._player = play_wav(self._last_wav)
            self.status_var.set(f"Playing {self._last_wav.name} …")
        except RuntimeError as exc:
            messagebox.showerror("Cannot play audio", str(exc))

    def _stop(self):
        self._stop_all_playback()
        self.status_var.set("Stopped.")

    def _save_wav(self):
        if not self._last_wav:
            return
        dest = filedialog.asksaveasfilename(
            title="Save WAV", defaultextension=".wav",
            filetypes=[("WAV audio", "*.wav")],
            initialfile=self._last_wav.name,
        )
        if dest:
            write_wav(dest, self._last_samples, SAMPLE_RATE)
            self.status_var.set(f"Saved {dest}")

    def _save_mp3(self):
        if not self._last_wav:
            return
        dest = filedialog.asksaveasfilename(
            title="Save MP3", defaultextension=".mp3",
            filetypes=[("MP3 audio", "*.mp3")],
            initialfile=self._last_wav.with_suffix(".mp3").name,
        )
        if not dest:
            return
        try:
            wav_to_mp3(self._last_wav, dest)
            self.status_var.set(f"Saved {dest}")
        except RuntimeError as exc:
            messagebox.showerror("MP3 export failed", str(exc))

    # -- history / settings ---------------------------------------------------
    def _refresh_history(self):
        for row in self._history_rows:
            row.destroy()
        self._history_rows = []
        items = list(reversed(load_history()))
        self.history_count_var.set(
            f"{len(items)} file{'s' if len(items) != 1 else ''}" if items else "")
        if not items:
            empty = ctk.CTkLabel(
                self.history_box,
                text="No generations yet — your audio will appear here.",
                font=self._font(12), text_color=FAINT, anchor="w")
            empty.grid(row=0, column=0, sticky="w", padx=8, pady=10)
            self._history_rows.append(empty)
            return
        for i, item in enumerate(items):
            preview = (item["text"] or "").strip().replace("\n", " ")
            if len(preview) > 72:
                preview = preview[:72] + "…"
            created = str(item.get("created", ""))[:16].replace("T", " ")
            row = ctk.CTkButton(
                self.history_box,
                text=f"▶   {preview}\n{item['voice']}  ·  {created}",
                anchor="w", font=self._font(12), text_color=TEXT,
                fg_color=CARD2, hover_color=BORDER, corner_radius=10,
                height=48, command=lambda it=item: self._on_history_play(item=it))
            row.grid(row=i, column=0, sticky="ew", padx=4, pady=3)
            self._history_rows.append(row)

    def _on_history_play(self, _event=None, item=None):
        if item is None:
            return
        path = Path(item["file"])
        if path.exists():
            self._stop_preview()
            try:
                self._player = play_wav(path)
                self.status_var.set(f"Playing {path.name} …")
            except RuntimeError as exc:
                messagebox.showerror("Cannot play audio", str(exc))

    def _save_current_settings(self):
        self.settings.update({
            "voice": self._selected_voice_id(),
            "language": self.lang_var.get().split(" — ")[0],
            "speed": round(self.speed_var.get(), 2),
            "pitch": round(self.pitch_var.get(), 1),
            "volume": round(self.volume_var.get(), 2),
        })
        save_settings(self.settings)


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
