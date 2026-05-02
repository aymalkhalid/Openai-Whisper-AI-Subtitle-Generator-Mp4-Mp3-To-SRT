# Quick Start Guide - Command Line 🚀

> **For installation and prerequisites, see [README.md](../README.md)**

## Quick Start

### Test with Sample Files (Recommended First Step!)

Try the application with included sample files:
```powershell
# Test with sample audio
python main.py samples/test.wav

# Test with sample video
python main.py samples/Facial_expression_the_202511041949_nzzse.mp4
```

**Note:** The `samples/` directory contains sample files and example outputs. See [samples/README.md](../samples/README.md) for details.

### Basic Usage

Convert an audio or video file to subtitles:
```powershell
python main.py your_file.mp3
```

**Or with MP4 video:**
```powershell
python main.py video.mp4
```

## Output Files

Output files use the format: **first 5 characters + "_subtitle"**

**Examples:**
- Input: `aymal_khalid_khan.mp3` → Output: `aymal_subtitle.srt`, `aymal_subtitle.txt`, `aymal_subtitle_full.txt`
- Input: `video.mp4` → Output: `video_subtitle.srt`, `video_subtitle.txt`, `video_subtitle_full.txt`
- Input: `test.wav` → Output: `test_subtitle.srt`, `test_subtitle.txt`, `test_subtitle_full.txt`

## Common Examples

### Test with Sample Files
```powershell
# Test with included sample audio (fast)
python main.py samples/test.wav -m tiny

# Test with included sample video
python main.py samples/Facial_expression_the_202511041949_nzzse.mp4 -m base
```

### Quick Test (Fast)
```powershell
python main.py audio.mp3 -m tiny
```

### Good Quality (Recommended)
```powershell
python main.py audio.mp3 -m small
```

### Language Selection
```powershell
# Auto-detect language
python main.py audio.mp3 --language auto

# Urdu audio
python main.py audio.mp3 --language ur
```

### Subtitle Style
```powershell
# 1-2 words per subtitle segment
python main.py audio.mp3 --style karaoke

# 3-5 words per subtitle segment
python main.py audio.mp3 --style standard
```

### Best Quality (Slower)
```powershell
python main.py audio.mp3 -m medium
```

### MP4 Video Files
```powershell
python main.py video.mp4 -m small
```
*Note: Audio is automatically extracted from MP4 files*

### Custom Output Name
```powershell
python main.py audio.mp3 -o my_custom_name
```
*Creates: `my_custom_name.srt`, `my_custom_name.txt`, `my_custom_name_full.txt`*

### Output Format Options
```powershell
# Only SRT format
python main.py audio.mp3 -f srt

# Only TXT format
python main.py audio.mp3 -f txt

# Both formats (default)
python main.py audio.mp3 -f both
```

## Supported File Types

- **Audio:** MP3, WAV, M4A, FLAC, OGG, WMA, AAC
- **Video:** MP4 (audio automatically extracted)

## Model Sizes

| Model | Speed | Accuracy | RAM |
|-------|-------|----------|-----|
| `tiny` | Fastest | Basic | ~1GB |
| `base` | Fast | Good | ~1GB |
| `small` | Medium | Better | ~2GB |
| `medium` | Slow | High | ~5GB |
| `large` | Slowest | Best | ~10GB |

**Recommendation:** Start with `tiny` for testing, use `small` for normal use.

## Output Format Details

### SRT Format (.srt)
Standard subtitle format with 1-2 words per segment and no punctuation in caption text:
```
1
00:00:00,000 --> 00:00:01,000
Watch the

2
00:00:01,000 --> 00:00:02,000
eyes

3
00:00:02,000 --> 00:00:03,000
This is

4
00:00:03,000 --> 00:00:04,160
not
```

### TXT Format (.txt)
Plain text with timestamps:
```
[00:00:00,000 --> 00:00:01,000]
Watch the

[00:00:01,000 --> 00:00:02,000]
eyes.

[00:00:02,000 --> 00:00:03,000]
This is

[00:00:03,000 --> 00:00:04,160]
not
```

### Full Transcription (_full.txt)
Complete text without timestamps.

## Tips

- ⚡ First run downloads the model (one-time delay)
- 🧪 **Start by testing with sample files:** `python main.py samples/test.wav`
- 🎯 Use `-m tiny` for quick tests
- 🎤 Use `-m small` for best balance
- 📁 Files are saved in the same directory as input
- 🎬 MP4 files automatically extract audio (no manual conversion needed)
- 📂 Check `samples/` directory for example outputs

## Need More Help?

- 📖 See [README.md](../README.md) for full documentation
- 🖥️ See [QUICKSTART_APP.md](QUICKSTART_APP.md) for desktop app guide
- 📚 See [COMPLETE_GUIDE.md](COMPLETE_GUIDE.md) for detailed guide

---

**Ready? Just run the command! 🎉**
