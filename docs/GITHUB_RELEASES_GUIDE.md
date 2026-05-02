# 📦 GitHub Releases & Packages Guide

## 🎯 What are GitHub Releases?

**GitHub Releases** are **versioned snapshots** of your project that you can distribute to users.

### ✅ **Perfect for:**
- **Standalone executables** (`.exe` files) ✅
- Installers and binaries
- Versioned distributions
- Release notes and changelogs
- Stable versions for end-users

### 📋 **Features:**
- Attach binary files (`.exe`, `.zip`, `.msi`, etc.)
- Write release notes describing changes
- Tag specific commits (e.g., `v1.0.0`)
- Users can download specific versions
- GitHub automatically creates a download page

---

## 📚 What are GitHub Packages?

**GitHub Packages** is a package hosting service for **libraries and dependencies**.

### ✅ **Perfect for:**
- Python packages (`pip install your-package`)
- npm packages
- NuGet packages
- Docker images
- Maven packages

### ❌ **NOT for:**
- Standalone executables (`.exe` files)
- End-user applications
- Installers

---

## 🚀 How to Add Your `.exe` to GitHub Releases

### **Step 1: Build the Executable**

First, build your `.exe` file:

```powershell
# Using the spec file (recommended)
pyinstaller AI-Subtitle-Generator.spec --clean

# Or using the build script
.\build_exe.ps1
```

**Output:** `dist/AI-Subtitle-Generator.exe`

---

### **Step 2: Create a GitHub Release**

#### **Option A: Using GitHub Website (Easiest)**

1. **Go to your repository:**
   - https://github.com/aymalkhalid/Openai-Whisper-AI-Subtitle-Generator-Mp4-Mp3-To-SRT

2. **Click "Releases"** (on the right sidebar, or click "Create a new release")

3. **Click "Create a new release"** button

4. **Fill in the release form:**

   **Choose a tag:**
   - Click "Choose a tag" → Type `v1.0.0` → Click "Create new tag: v1.0.0"
   - Or select an existing tag

   **Target branch:**
   - Select `main` (default)

   **Release title:**
   ```
   AI Subtitle Generator v1.0.0
   ```

   **Release notes:**
   ```markdown
   # 🎉 First Release - AI Subtitle Generator v1.0.0

   ## ✨ Features
   - Desktop GUI with drag-and-drop support
   - Command-line interface
   - MP4 video support (automatic audio extraction)
   - Language auto-detect and manual language selection
   - Multiple output formats (SRT, TXT)
   - Subtitle style presets, including 1-2 word karaoke captions
   - Works completely offline - no API keys required

   ## 📦 Installation
   1. Download `AI-Subtitle-Generator.exe` from the assets below
   2. Double-click to run (no installation needed)
   3. Requires FFmpeg for audio processing

   ## 🚀 Usage
   - **Desktop App:** Double-click the EXE file
   - **Command Line:** Run from terminal: `AI-Subtitle-Generator.exe your_file.mp3`

   ## 📝 Notes
   - File size: ~500MB-1GB (includes PyTorch and Whisper models)
   - First run may be slower as it extracts bundled files
   - Tested on Windows 10/11

   ## 🐛 Known Issues
   - None reported yet

   ## 🙏 Acknowledgments
   - Built with OpenAI Whisper
   - Uses FFmpeg for audio processing
   ```

5. **Attach the `.exe` file:**
   - Scroll down to "Attach binaries by dropping them here or selecting them"
   - Drag and drop `dist/AI-Subtitle-Generator.exe`
   - Or click "selecting them" and browse to `dist/AI-Subtitle-Generator.exe`

6. **Optional: Add additional files:**
   - `README.md` (if you want to include it)
   - `SHA256SUMS.txt` (for file verification - see below)

7. **Click "Publish release"** button

8. **Done!** Your release is now live and users can download the `.exe`

---

#### **Option B: Using GitHub CLI (Advanced)**

If you have GitHub CLI installed:

```powershell
# Install GitHub CLI first: https://cli.github.com/
gh release create v1.0.0 `
  --title "AI Subtitle Generator v1.0.0" `
  --notes "First release with desktop GUI and CLI support" `
  dist/AI-Subtitle-Generator.exe
```

---

### **Step 3: Verify the Release**

1. Go to your repository
2. Click "Releases" on the right sidebar
3. You should see your release with:
   - Version tag (e.g., `v1.0.0`)
   - Release notes
   - Download link for `AI-Subtitle-Generator.exe`

---

## 🔒 Optional: Add File Verification (SHA256)

For security, you can provide a checksum file so users can verify the download:

### **Generate SHA256 Checksum:**

```powershell
# Generate checksum
Get-FileHash -Path "dist\AI-Subtitle-Generator.exe" -Algorithm SHA256 | Format-List

# Or create a checksum file
Get-FileHash -Path "dist\AI-Subtitle-Generator.exe" -Algorithm SHA256 | Out-File -FilePath "SHA256SUMS.txt" -Encoding UTF8
```

### **Create `SHA256SUMS.txt`:**

```
SHA256(AI-Subtitle-Generator.exe)= abc123def456... (your hash here)
```

### **Upload with Release:**

Attach `SHA256SUMS.txt` to the release so users can verify the file integrity.

---

## 📥 How Users Download Your Release

### **From GitHub:**

1. Go to your repository
2. Click "Releases" (right sidebar)
3. Click on the latest release (e.g., "v1.0.0")
4. Scroll to "Assets" section
5. Click `AI-Subtitle-Generator.exe` to download

### **Direct Link:**

Users can also use direct download links:
```
https://github.com/aymalkhalid/Openai-Whisper-AI-Subtitle-Generator-Mp4-Mp3-To-SRT/releases/download/v1.0.0/AI-Subtitle-Generator.exe
```

---

## 🔄 Creating Future Releases

For each new version:

1. **Build the new `.exe`:**
   ```powershell
   pyinstaller AI-Subtitle-Generator.spec --clean
   ```

2. **Create a new release:**
   - Tag: `v1.1.0`, `v1.2.0`, etc.
   - Update release notes with new features/fixes
   - Upload the new `.exe` file

3. **Git tags:**
   - GitHub automatically creates a Git tag
   - You can also create tags manually:
     ```powershell
     git tag v1.0.0
     git push origin v1.0.0
     ```

---

## 📋 Best Practices

### ✅ **Do:**
- Use semantic versioning (`v1.0.0`, `v1.1.0`, `v2.0.0`)
- Write clear release notes
- Test the `.exe` before publishing
- Include installation instructions
- Mention system requirements (Windows version, FFmpeg, etc.)

### ❌ **Don't:**
- Upload `.exe` files directly to the repository (use Releases)
- Commit large binary files to Git
- Skip testing before release
- Forget to mention breaking changes

---

## 🎯 Summary

### **For Your `.exe` File:**
- ✅ **Use GitHub Releases** - Perfect for distributing executables
- ❌ **Don't use GitHub Packages** - Not designed for standalone executables

### **Quick Steps:**
1. Build `.exe` → `dist/AI-Subtitle-Generator.exe`
2. Create GitHub Release → Tag + Release notes
3. Upload `.exe` → Attach as asset
4. Publish → Users can download

---

## 📚 Additional Resources

- **GitHub Releases Documentation:** https://docs.github.com/en/repositories/releasing-projects-on-github
- **Semantic Versioning:** https://semver.org/
- **GitHub CLI:** https://cli.github.com/

---

**Last Updated:** 2025-01-27

