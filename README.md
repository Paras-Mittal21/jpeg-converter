# Image to JPG Converter (Windows)

A lightweight Windows desktop batch converter. It has no account, cloud upload, or internet requirement at runtime. Select individual files or a folder, choose an output folder and JPEG quality, then convert.

## Supported input formats

Common formats: JPG/JPEG, PNG, BMP, GIF, TIFF, WebP, ICO, AVIF, HEIC/HEIF, JPEG 2000, PPM/PGM/PBM/PNM, TGA, PCX, SGI, DDS, EXR/HDR (where supported by Pillow), and common camera RAW formats including CR2/CR3, NEF, ARW, DNG, ORF, RW2, RAF, PEF and SRW.

Format support depends on the relevant decoder and the particular file variant. Encrypted, damaged, proprietary or unusual files may fail. Animated and multi-page files are converted using the first frame/page. Transparency is composited onto white or black. Existing output files are not overwritten.

## Build the Windows installer

The repository includes a GitHub Actions workflow that builds a self-contained Windows x64 EXE and an Inno Setup installer on a Windows runner.

1. Create a new GitHub repository and upload the contents of this folder.
2. Open **Actions** and select **Build Windows installer**.
3. Click **Run workflow**.
4. When complete, open the workflow run and download the `ImageToJPG-Windows-Installer` artifact. It contains `ImageToJPG-Setup.exe`.

You can also push a version tag such as `v1.0.0` to trigger a build.

## Local development

Requires Python 3.12 on Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python image_to_jpg.py
```

To create only the standalone EXE:

```powershell
pyinstaller --noconfirm --clean --onefile --windowed --name ImageToJPG image_to_jpg.py
```

The EXE will be in `dist\ImageToJPG.exe`.
