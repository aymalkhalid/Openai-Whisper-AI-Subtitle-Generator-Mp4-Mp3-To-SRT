# 🔨 Building the Executable (.exe)

This guide explains how to build a standalone executable file for the AI Subtitle Generator.

## 📋 Prerequisites

- Python 3.8 or higher installed
- All dependencies installed: `pip install -r requirements.txt`
- PyInstaller installed: `pip install pyinstaller`

## 🚀 Method 1: Using PyInstaller Spec File (Recommended)

The easiest way to build using the provided configuration:

```powershell
pyinstaller AI-Subtitle-Generator.spec --clean
```

This uses the optimized `.spec` file that:
- Includes all required dependencies
- Excludes unnecessary modules (smaller EXE)
- Configures the executable properly

**Output:** `dist/AI-Subtitle-Generator.exe`

---

## 🛠️ Method 2: Simple PyInstaller Command

For a quick build without the spec file:

```powershell
pyinstaller --name="AI-Subtitle-Generator" --onefile --windowed --hidden-import=whisper --hidden-import=tkinterdnd2 --collect-all=whisper --collect-all=torch --collect-all=tkinterdnd2 app.py
```

**What this does:**
- `--name="AI-Subtitle-Generator"` - Sets the output filename
- `--onefile` - Creates a single EXE file
- `--windowed` - Hides console window (GUI mode)
- `--hidden-import` - Ensures Whisper and tkinterdnd2 are included
- `--collect-all` - Collects all files from these packages

**Note:** The EXE will be large (~500MB-1GB) due to PyTorch and Whisper dependencies.

---

## 🎨 Method 3: Using Auto-Py-to-Exe (GUI Tool)

For a visual interface instead of command-line:

### Step 1: Install Auto-Py-to-Exe
```powershell
pip install auto-py-to-exe
```

### Step 2: Run the GUI
```powershell
auto-py-to-exe
```

### Step 3: Configure in the GUI
1. **Script Location:** Browse to `app.py`
2. **Onefile:** Select "One File"
3. **Console Window:** Select "Window Based (hide console)"
4. **Additional Files:** Add `README.md` if needed (optional)
5. **Hidden Imports:** Add `whisper` and `tkinterdnd2`
6. **Collect All:** Add `whisper`, `torch`, and `tkinterdnd2`
7. Click **"CONVERT .PY TO .EXE"**

This gives you a visual interface instead of command-line complexity!

---

## 📦 Using the Build Scripts

### PowerShell Script
```powershell
.\build_exe.ps1
```

This script:
- Checks if PyInstaller is installed
- Builds the EXE with all dependencies
- Shows progress and results

### Alternative Build Script
```powershell
.\build_exe_fix.ps1
```

This uses environment variables for Python paths (useful for avoiding virtual environment conflicts).

---

## 📁 Output Location

After building, find your executable at:
```
dist/AI-Subtitle-Generator.exe
```

## ⚠️ Important Notes

### File Size
- The EXE will be **large** (~500MB-1GB) due to:
  - PyTorch deep learning framework
  - Whisper AI model dependencies
  - All required libraries

### First Run
- First run may be slower as it extracts bundled files
- Subsequent runs will be faster

### Distribution
- The EXE is **standalone** - no Python installation needed
- Users can run it directly without any setup
- Test the EXE on a clean system before distributing

---

## 🔧 Troubleshooting

### Build Fails
- Ensure PyInstaller is installed: `pip install pyinstaller`
- Check all dependencies are installed: `pip install -r requirements.txt`
- Try building with `--clean` flag: `pyinstaller AI-Subtitle-Generator.spec --clean`

### EXE is Too Large
- Use the `.spec` file which excludes unnecessary modules
- The size is normal due to PyTorch and Whisper

### EXE Doesn't Run
- Test on a clean Windows system
- Ensure FFmpeg is installed (if needed for audio processing)
- Check Windows Defender isn't blocking the EXE

---

## 📚 Additional Resources

- **PyInstaller Documentation:** https://pyinstaller.org/
- **Auto-Py-to-Exe:** https://github.com/brentvollebregt/auto-py-to-exe
- **Spec File:** See `AI-Subtitle-Generator.spec` for detailed configuration

---

**Last Updated:** 2025-01-27

