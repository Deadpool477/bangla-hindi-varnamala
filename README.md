# अक्षর সে अक्षর · Hindi ⇄ Bangla Varnamala

An **offline-first, single-file trilingual web application** for learning **Hindi (Devanagari)** through **Bangla (Bengali)** and **Bangla** through **Hindi**, with full interface localization in **English, हिन्दी, and বাংলা**.

Built with zero external frameworks, zero CDN dependencies, and embedded base64 MP3 pronunciation—download **one HTML file** (`hindi-bengali-varnamala-v4-optionC.html`) and run it anywhere on **Windows, Android, macOS, or Linux** completely offline.

---

## ✨ Key Features

### 1. Core Script & Grammar Guide
* **Bidirectional Learning:** Switch seamlessly between **Hindi → Bangla** and **Bangla → Hindi** at any time; all examples, audio targets, flashcards, and exercises adapt automatically.
* **Trilingual Interface:** Read explanations and menus in **English**, **हिन्दी (Hindi)**, or **বাংলা (Bangla)** with 5 adjustable text-size levels and print/PDF stylesheet support.
* **Interactive Alphabet & Matra Charts:** 11 independent Bangla vowels, 33 consonant comparisons, dependent vowel signs (কার / मात्राएँ), special signs (`ং`, `ঃ`, `ঁ`, `ড়`, `ঢ়`, `য়`, `ৎ`), grammar notes, and everyday sentence patterns with live search filtering.
* **111 Embedded Offline Audio Clips:** Tap any vowel, consonant, or matra to hear built-in base64 MP3 pronunciation offline, with Web Speech API fallback for full sentences.
* **20 Guided Course Chapters:** 5×4 icon grid opening 5-part lessons (*Learn, Compare, Examples, Practice, Mini-Quiz*) with completion tracking.
* **Gesture-Enabled Flashcards & Quizzes:** Flip cards on tap, swipe left/right or double-tap to advance, and test recall with randomized quizzes.

### 2. Complete 8-Tab Offline Study Studio
* **🔁 Spaced Revision (SRS):** Prioritizes due and difficult items with *Again / Hard / Good / Easy* scheduling.
* **📚 Everyday Vocabulary:** 110 categorized words and 10 mini-dialogues with instant SRS registration.
* **🎧 Listening Drills:** Audio-first recognition challenges.
* **🧩 Sentence Builder:** Interactive word-order assembly exercises.
* **📊 Progress Dashboard:** Tracks accuracy, streaks, mastered items, and **3-Tier JSON Backup (Export / Import with Merge or Replace)** to sync progress across PC and Android.
* **✍️ Handwriting & Stroke-Order Tracing:**
  * Covers **52 Hindi** and **52 Bangla** vowels, consonants, nuktas, and conjuncts.
  * **1:1 Stroke-Matched Guide & Playback (`▶ Watch strokes`):** Animates authentic stroke-by-stroke writing order (Hindi *shirorekha* last with split gaps; Bangla *matra* first) with `0.6× / 1× / 1.5×` speed control.
  * **Automatic Evaluation:** Scores **Traced %** and **On-track %** automatically on every stroke lift, plus **Memory Mode** (`Hide guide`) and `↺ Undo`.
* **⭐ Personal Wordbook & Global Search (`🔍` / `Ctrl+K`):**
  * Bookmark (`☆` / `★`) any letter, word, sentence, grammar card, flashcard, or traced glyph.
  * Filter by content type, custom tags, *Weak in SRS Only*, or *With Personal Notes Only*, write auto-saving notes, and run instant Flash Drills.
* **🎙️ Audio & Shadowing Studio:**
  * 48 essential travel & survival phrases with normal and **🐢 Slow (`0.78×`)** playback, verified syllable/matra soundboard with minimal-pair A/B comparison, ears-only Shadowing Trainer, and local in-memory microphone recording.

### 3. Interactive Feature Tour (`?`)
* Scroll-locked, trilingual 6-step walkthrough highlighting non-obvious gestures (flashcard swipes/double-tap, tap-to-speak, `☆` bookmarks, `Ctrl+K`, memory-mode tracing, and cross-device JSON backup) with a live interactive cutout for hands-on steps.

---

## 🚀 Quick Start (No Installation Required)

1. Download **`hindi-bengali-varnamala-v4-optionC.html`** from this repository (or [Releases](../../releases)).
2. **On Windows / macOS / Linux:** Double-click the file to open it in Chrome, Edge, Brave, or Firefox.
3. **On Android:** Open your **Files** app, tap `hindi-bengali-varnamala-v4-optionC.html`, and choose **Open with → Chrome** or **Brave** *(avoid Android's built-in "HTML Viewer", which restricts JavaScript and `localStorage`)*.
4. Disconnect from the internet—every chart, chapter, tracing pad, search index, and embedded audio clip works 100% offline.

---

## 🛠️ Building from Modular Sources (Optional)

If you modify any of the `partC*.html` modules, rebuild the single-file bundle using Python 3.9+ (standard library only):

```bash
# 1. (Optional) Generate offline MP3 clips for the 48 survival phrases
pip install edge-tts
python build/generate_survival_audio.py

# 2. Compile & verify the self-contained single-file HTML bundle
python build/compile_option_c.py
```

`compile_option_c.py` automatically validates:
* SHA-256 integrity of `embeddedAlphabetAudio`
* Strict `<head>` CSS and `<body>` script load ordering
* Balanced JavaScript delimiters with zero ES module syntax
* Zero external CDN URLs and zero duplicate DOM IDs

---

## 🔒 Privacy & Offline Storage

* **100% Local:** All bookmarks, personal notes, SRS schedules, tracing mastery, and microphone recordings stay strictly inside your browser's local storage / RAM. Nothing is ever sent to any server.
* **Cross-Device Sync:** Open **Study Studio → Dashboard → Export JSON** on one device and **Import (Merge / Replace)** on another.

---

## 📄 License

Free for personal and non-commercial use. Modifications and commercial use require prior written permission. See the [LICENSE](./LICENSE) file for full terms.
