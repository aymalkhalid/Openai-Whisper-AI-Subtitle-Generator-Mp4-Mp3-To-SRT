# 🎯 Quick Start - Desktop App

## Launch the Desktop Application

```powershell
python app.py
```

## What You'll See

A beautiful window with:
- 📁 **Drag & Drop Zone** - Drop your audio files here
- 📂 **Browse Button** - Click to select files manually
- ⚙️ **Settings Panel** - Choose model size, language, subtitle style, and output formats
- 🚀 **Generate Button** - Start the conversion
- 📊 **Progress Bar** - See real-time status

## 3 Simple Steps

### 1️⃣ Add Your Audio File
- **Drag** your MP3/WAV file into the gray zone
- OR **click** "Browse Files" button

### 2️⃣ Choose Settings (Optional)
- **Model**: `tiny` (fast) or `small` (accurate)
- **Language**: `Auto Detect` or choose the spoken language
- **Style**: `Karaoke` for 1-2 word captions
- **Formats**: Keep both SRT and TXT checked ✅

### 3️⃣ Generate!
- Click **"Generate Subtitles"**
- Wait for completion message
- Find your files in the same folder!

## Example

```powershell
# Start the app
python app.py

# Then in the app:
# 1. Drag test.wav into the window
# 2. Select "tiny" model
# 3. Click "Generate Subtitles"
# 4. Done! Check test.srt and test.txt
```

## First Time Use

⚠️ **First run will download the AI model** (one-time delay)
- `tiny` model: ~75 MB download
- `base` model: ~150 MB download
- `small` model: ~500 MB download

After that, it's much faster!

## Output Files

For `audio.mp3`, you'll get:
- ✅ `audio.srt` - Subtitle file
- ✅ `audio.txt` - Text with timestamps  
- ✅ `audio_full.txt` - Plain transcription

---

## Two Ways to Use This Tool

### 🖥️ Desktop App (Recommended for most users)
```powershell
python app.py
```
- Beautiful graphical interface
- Drag-and-drop files
- Easy to use

### ⌨️ Command Line (For advanced users)
```powershell
python main.py audio.mp3 -m tiny
```
- Quick automation
- Batch processing
- Scriptable

**Both produce identical results!**

---

That's it! You're ready to generate subtitles! 🎉
