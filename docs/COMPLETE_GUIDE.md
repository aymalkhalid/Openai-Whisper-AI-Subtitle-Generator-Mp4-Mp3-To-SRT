# 🎯 COMPLETE SETUP & USAGE GUIDE

## ✅ Installation Complete!

All dependencies are installed and ready to go!

---

## 🚀 HOW TO USE - Step by Step

### **Option 1: Desktop App (Recommended - Easy!)** 🖥️

#### Launch the App:
```powershell
python app.py
```

#### Using the Desktop App:

**Method A: Drag & Drop** ⭐ Easiest!
1. The app window opens automatically
2. Drag your audio file (MP3, WAV, etc.) into the gray drop zone
3. Select model size, language, and subtitle style
4. Keep both SRT and TXT checkboxes checked ✅
5. Click "🚀 Generate Subtitles" button
6. Wait for success message!
7. Find your subtitle files in the same folder as your audio

**Method B: Browse Files**
1. Launch app: `python app.py`
2. Click "📂 Browse Files" button
3. Select your audio file
4. Choose settings
5. Click "🚀 Generate Subtitles"
6. Done!

---

### **Option 2: Command Line (Advanced)** ⌨️

#### Basic Usage:
```powershell
python main.py your_audio.mp3
```

#### With Options:
```powershell
# Fast test with tiny model
python main.py audio.mp3 -m tiny

# Better accuracy with small model
python main.py audio.mp3 -m small

# Only create SRT file
python main.py audio.mp3 -f srt

# Custom output location
python main.py audio.mp3 -o output/my_subtitles

# Urdu audio with 1-2 word karaoke captions
python main.py audio.mp3 --language ur --style karaoke

# Standard 3-5 word subtitles
python main.py audio.mp3 --style standard
```

---

## 📁 What You Get

### For input file `audio.mp3`, you'll receive:

1. **audio.srt** - Standard subtitle file
   ```
   1
   00:00:00,000 --> 00:00:05,000
   Hello and welcome to this tutorial.
   ```

2. **audio.txt** - Text with timestamps
   ```
   [00:00:00,000 --> 00:00:05,000]
   Hello and welcome to this tutorial.
   ```

3. **audio_full.txt** - Plain transcription
   ```
   Hello and welcome to this tutorial. Today we'll learn...
   ```

---

## ⚙️ Model Selection Guide

| Model | Speed | Accuracy | Download | RAM | Use Case |
|-------|-------|----------|----------|-----|----------|
| **tiny** | ⚡⚡⚡⚡⚡ | ⭐⭐ | 75 MB | 1 GB | Quick tests, clear audio |
| **base** | ⚡⚡⚡⚡ | ⭐⭐⭐ | 150 MB | 1 GB | **Default, balanced** |
| **small** | ⚡⚡⚡ | ⭐⭐⭐⭐ | 500 MB | 2 GB | Good quality |
| **medium** | ⚡⚡ | ⭐⭐⭐⭐⭐ | 1.5 GB | 5 GB | High accuracy |
| **large** | ⚡ | ⭐⭐⭐⭐⭐ | 3 GB | 10 GB | Best possible |

**Recommendations:**
- 🧪 **Testing**: Use `tiny`
- 📝 **Normal use**: Use `base` or `small`
- 🎯 **Important work**: Use `medium` or `large`

## 🌐 Language and Subtitle Style

- **Language**: Use `Auto Detect` in the desktop app or `--language auto` in CLI.
- **Manual language**: Use codes such as `en`, `ur`, `hi`, `ar`, `es`, or `fr`.
- **Karaoke style**: `--style karaoke` creates 1-2 word captions.
- **Standard style**: `--style standard` creates 3-5 word captions.

---

## 📝 Supported Audio Formats

✅ **MP3** - Most common
✅ **WAV** - High quality
✅ **M4A** - Apple format
✅ **FLAC** - Lossless
✅ **OGG** - Open source
✅ **WMA** - Windows Media
✅ **AAC** - Advanced coding
✅ **And many more!**

---

## 🎬 Complete Example

### Example 1: Using Desktop App

```powershell
# 1. Start the app
python app.py

# 2. In the app window:
#    - Drag "interview.mp3" into the drop zone
#    - Select "small" model (good balance)
#    - Keep SRT and TXT checked
#    - Click "Generate Subtitles"
#    - Wait for "Success!" message

# 3. Check your folder for:
#    ✓ interview.srt
#    ✓ interview.txt
#    ✓ interview_full.txt
```

### Example 2: Using Command Line

```powershell
# Process with tiny model (fast)
python main.py interview.mp3 -m tiny

# Process with small model (better quality)
python main.py interview.mp3 -m small

# Only create SRT file
python main.py interview.mp3 -f srt -m tiny

# Process file from samples folder
python main.py samples\test.wav -m base
```

---

## ⏱️ Processing Time Expectations

**For a 5-minute audio file:**

- `tiny` model: ~1-2 minutes
- `base` model: ~2-3 minutes  
- `small` model: ~3-5 minutes
- `medium` model: ~5-10 minutes
- `large` model: ~10-15 minutes

**Note:** First run adds download time for the model (one-time only!)

---

## 🔧 Troubleshooting

### Desktop App Won't Start?
```powershell
# Check Python version
python --version

# Reinstall dependencies
pip install -r requirements.txt

# Check FFmpeg
ffmpeg -version
```

### Drag-Drop Not Working?
- Use the "Browse Files" button instead
- Drag-drop requires `tkinterdnd2` (already installed)
- Some systems may not support drag-drop - browsing always works!

### Processing Too Slow?
- Use a smaller model (`tiny` or `base`)
- Close other memory-intensive programs
- Consider shorter audio clips

### Out of Memory Error?
- Use `tiny` or `base` model
- Close other applications
- Process shorter audio segments

### Audio File Not Found?
- Check file path is correct
- Make sure file extension is included
- Try dragging the file instead of typing path

---

## 💡 Pro Tips

### For Best Results:
1. 🎤 **Clear Audio** - Minimize background noise
2. 🗣️ **Good Speech** - Clear pronunciation helps
3. 📊 **Quality Recording** - Higher quality = better transcription
4. 🎯 **Right Model** - Balance speed vs accuracy for your needs
5. 📝 **Language Setting** - Choose the spoken language or use auto-detect

### Workflow Tips:
1. **First Time**: Test with `tiny` model on short audio
2. **Real Use**: Move to `small` or `base` model
3. **Important Work**: Use `medium` or `large` model
4. **Batch Work**: Use command line with scripts
5. **One-Off Files**: Use desktop app for convenience

---

## 📚 Quick Reference

### Launch Desktop App
```powershell
python app.py
```

### Command Line Examples
```powershell
# Basic
python main.py audio.mp3

# Fast
python main.py audio.mp3 -m tiny

# Accurate
python main.py audio.mp3 -m medium

# SRT only
python main.py audio.mp3 -f srt

# Help
python main.py --help
```

### Check Installation
```powershell
# Python version
python --version

# FFmpeg installed
ffmpeg -version

# Package list
pip list | findstr whisper
```

---

## 🎓 Documentation Files

- **PROJECT_SUMMARY.md** - This overview
- **DESKTOP_APP_GUIDE.md** - Complete desktop app guide
- **QUICKSTART_APP.md** - Quick 3-step guide
- **README.md** - Full project documentation
- **QUICKSTART.md** - Command-line reference

---

## ✅ You're All Set!

### Quick Start Right Now:

**Desktop App (Easiest):**
```powershell
python app.py
```
Then drag in an audio file!

**Command Line (Fastest):**
```powershell
python main.py test.wav -m tiny
```

---

## 🎉 That's It!

You now have a **fully functional AI subtitle generator** with both:
- 🖥️ Beautiful desktop application
- ⌨️ Powerful command-line tool

**Choose whichever method you prefer - both produce identical results!**

Happy subtitle generating! 🚀🎙️📝
