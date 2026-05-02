# Desktop App Guide 🖥️

## AI Subtitle Generator - Desktop Application

A beautiful, user-friendly desktop application to convert audio files to subtitles with drag-and-drop support!

---

## 🚀 How to Run the Desktop App

### Step 1: Launch the Application
```powershell
python app.py
```

The desktop application window will open automatically!

---

## 📖 How to Use

### Method 1: Drag and Drop (Easiest!)
1. **Open the app** by running `python app.py`
2. **Drag your audio file** (MP3, WAV, etc.) into the gray drop zone
3. **Select your preferences** (model size, language, subtitle style, and output formats)
4. **Click "Generate Subtitles"**
5. Wait for processing to complete
6. **Done!** Your subtitle files will be saved in the same folder as your audio file

### Method 2: Browse for Files
1. **Open the app** by running `python app.py`
2. **Click "Browse Files"** button
3. **Select your audio file** from the file browser
4. **Configure settings** (model size, language, subtitle style, and formats)
5. **Click "Generate Subtitles"**
6. Wait for the magic to happen!

---

## ⚙️ Application Features

### 🎨 User Interface
- **Drag & Drop Zone** - Simply drag audio files into the app
- **Browse Button** - Traditional file selection dialog
- **Progress Bar** - Real-time processing status
- **Model Selection** - Choose AI model size (tiny to large)
- **Language Selection** - Auto-detect speech or choose a specific language
- **Subtitle Style** - Choose karaoke, short, standard, or reading segments
- **Format Options** - Select SRT and/or TXT output

### 🎯 Supported Audio Formats
✅ MP3 - Most common format
✅ WAV - High quality uncompressed
✅ M4A - Apple audio format
✅ FLAC - Lossless compression
✅ OGG - Open-source format
✅ WMA - Windows Media Audio
✅ AAC - Advanced Audio Coding

### 📝 Output Files

When you process `audio.mp3`, you'll get:

1. **audio.srt** - Standard subtitle format
   - Compatible with video players (VLC, etc.)
   - Contains timestamps and text
   
2. **audio.txt** - Plain text with timestamps
   - Easy to read format
   - Includes time markers
   
3. **audio_full.txt** - Full transcription
   - No timestamps
   - Plain text only

---

## 🎛️ Settings Explained

### AI Model Selection

| Model  | Speed    | Accuracy | RAM Usage | Best For |
|--------|----------|----------|-----------|----------|
| **tiny**   | ⚡⚡⚡⚡⚡ | ⭐⭐     | ~1 GB     | Quick tests, clear audio |
| **base**   | ⚡⚡⚡⚡  | ⭐⭐⭐   | ~1 GB     | Balanced (default) |
| **small**  | ⚡⚡⚡   | ⭐⭐⭐⭐ | ~2 GB     | Good accuracy |
| **medium** | ⚡⚡    | ⭐⭐⭐⭐⭐ | ~5 GB   | High accuracy |
| **large**  | ⚡     | ⭐⭐⭐⭐⭐ | ~10 GB  | Best quality |

**Recommendation:**
- **First-time users**: Start with `tiny` for quick testing
- **Normal use**: Use `base` or `small`
- **Important transcriptions**: Use `medium` or `large`

### Output Formats

**SRT (Subtitle File)**
- Standard subtitle format
- Use with video editing software
- Compatible with most video players
- Contains precise timestamps

**TXT (Plain Text)**
- Human-readable format
- Includes timestamps in brackets
- Easy to edit and share
- Good for reading transcripts

**Tip:** Keep both formats checked to get the most flexibility!

### Language Selection

Use **Auto Detect** when you are unsure of the spoken language, or choose a specific language such as English, Urdu, Hindi, Arabic, Spanish, or French.

### Subtitle Style

| Style | Words per Segment | Best For |
|-------|-------------------|----------|
| **Karaoke** | 1-2 | Short-form and punchy captions |
| **Short** | 2-3 | Fast social videos |
| **Standard** | 3-5 | General subtitles |
| **Reading** | 5-8 | Slower reading transcripts |

---

## 📊 Step-by-Step Example

Let's say you have `interview.mp3`:

### Step 1: Launch
```powershell
python app.py
```

### Step 2: Add File
- **Drag** `interview.mp3` into the drop zone
- OR **click** "Browse Files" and select it

### Step 3: Configure
- **Model**: Select `small` (good balance)
- **Language**: Use `Auto Detect` or choose the spoken language
- **Subtitle Style**: Use `Karaoke` for 1-2 word captions
- **Formats**: Keep both ✅ SRT and ✅ TXT checked

### Step 4: Generate
- Click **"Generate Subtitles"** button
- Watch the progress bar

### Step 5: Results
You'll see a success message with:
- ✓ interview.srt
- ✓ interview.txt
- ✓ interview_full.txt

All files saved in the same folder as `interview.mp3`!

---

## 💡 Tips & Tricks

### For Best Results:
1. **Clear Audio** - Less background noise = better transcription
2. **Language Setting** - Choose the spoken language or use auto-detect
3. **Good Quality** - Higher quality audio = better accuracy
4. **Model Size** - Use larger models for difficult audio

### Performance Tips:
1. **First Run** - Will download the AI model (one-time)
2. **Model Download Sizes:**
   - tiny: ~75 MB
   - base: ~150 MB
   - small: ~500 MB
   - medium: ~1.5 GB
   - large: ~3 GB
3. **Processing Time** - Depends on audio length and model size
4. **Background Processing** - App remains responsive during transcription

### Troubleshooting:
- **App won't start?** Check that FFmpeg is installed (`ffmpeg -version`)
- **Slow processing?** Try a smaller model (tiny or base)
- **Out of memory?** Use a smaller model or close other apps
- **Drag-drop not working?** Use the "Browse Files" button instead

---

## 🎯 Quick Reference Commands

### Launch the App
```powershell
python app.py
```

### Install Additional Dependencies (if needed)
```powershell
pip install tkinterdnd2
```

### Check FFmpeg Installation
```powershell
ffmpeg -version
```

---

## 🆚 Desktop App vs Command Line

### Desktop App (app.py)
✅ User-friendly interface
✅ Drag-and-drop support
✅ Visual progress feedback
✅ Easy for non-technical users
✅ Point and click operation

### Command Line (main.py)
✅ Scriptable/automatable
✅ Batch processing capable
✅ Lower resource usage
✅ Good for advanced users
✅ Can be integrated into workflows

**Choose based on your preference!** Both produce identical results.

---

## 🎉 You're Ready!

Just run:
```powershell
python app.py
```

Then drag in your audio file and click **Generate Subtitles**! 

It's that simple! 🚀

---

**Need more help?** Check `README.md` for detailed information about the AI models and features.
