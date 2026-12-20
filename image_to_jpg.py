from __future__ import annotations
import os, sys, threading, queue
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Image to JPG Converter"
SUPPORTED = {
    '.jpg', '.jpeg', '.jpe', '.jfif', '.png', '.bmp', '.dib', '.gif', '.tif', '.tiff',
    '.webp', '.ico', '.avif', '.heic', '.heif', '.jp2', '.j2k', '.ppm', '.pgm', '.pbm',
    '.pnm', '.tga', '.pcx', '.sgi', '.dds', '.exr', '.hdr', '.cr2', '.cr3', '.nef',
    '.arw', '.dng', '.orf', '.rw2', '.raf', '.pef', '.srw'
}

try:
    from PIL import Image, ImageOps, ImageCms
except Exception as e:
    raise SystemExit('Pillow is required. Install dependencies from requirements.txt') from e

# Register HEIF/HEIC and AVIF decoders when installed.
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass
try:
    import pillow_avif  # noqa: F401
except Exception:
    pass

try:
    import rawpy
except Exception:
    rawpy = None


def unique_destination(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix, parent = path.stem, path.suffix, path.parent
    n = 1
    while True:
        candidate = parent / f"{stem}_{n}{suffix}"
        if not candidate.exists():
            return candidate
        n += 1


def load_image(path: Path):
    ext = path.suffix.lower()
    if ext in {'.cr2', '.cr3', '.nef', '.arw', '.dng', '.orf', '.rw2', '.raf', '.pef', '.srw'}:
        if rawpy is None:
            raise RuntimeError('RAW support is unavailable. Reinstall using the full installer.')
        with rawpy.imread(str(path)) as raw:
            rgb = raw.postprocess(use_camera_wb=True, output_bps=8)
        return Image.fromarray(rgb), None
    im = Image.open(path)
    try:
        im.seek(0)  # First frame/page for animated or multi-page files.
    except EOFError:
        pass
    icc = im.info.get('icc_profile')
    im = ImageOps.exif_transpose(im)
    return im.copy(), icc


def convert_one(source: Path, destination: Path, quality: int, background: str):
    im, icc = load_image(source)
    # JPG has no alpha channel: composite transparency onto the selected background.
    if im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info):
        rgba = im.convert('RGBA')
        base = Image.new('RGB', rgba.size, background)
        base.paste(rgba, mask=rgba.getchannel('A'))
        im = base
    elif im.mode not in ('RGB', 'L'):
        im = im.convert('RGB')
    elif im.mode == 'L':
        im = im.convert('RGB')
    kwargs = {'format': 'JPEG', 'quality': quality, 'optimize': True, 'progressive': True, 'subsampling': 0}
    if icc:
        kwargs['icc_profile'] = icc
    destination.parent.mkdir(parents=True, exist_ok=True)
    im.save(destination, **kwargs)
    im.close()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry('760x570')
        self.minsize(680, 520)
        self.configure(padx=18, pady=16)
        self.jobs = queue.Queue()
        self.sources: list[Path] = []
        self.input_label = tk.StringVar(value='No files selected')
        self.output_dir = tk.StringVar(value=str(Path.home() / 'Pictures' / 'JPG Converted'))
        self.quality = tk.IntVar(value=95)
        self.background = tk.StringVar(value='White')
        self.recursive = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value='Ready')
        self._build()
        self.after(100, self._poll)

    def _build(self):
        ttk.Label(self, text='Image to JPG Converter', font=('Segoe UI', 19, 'bold')).pack(anchor='w')
        ttk.Label(self, text='Batch-convert images into widely compatible JPEG files.', foreground='#555').pack(anchor='w', pady=(2, 16))
        src = ttk.LabelFrame(self, text='1. Choose images', padding=12)
        src.pack(fill='x', pady=5)
        row = ttk.Frame(src); row.pack(fill='x')
        ttk.Button(row, text='Add image files…', command=self.add_files).pack(side='left')
        ttk.Button(row, text='Add folder…', command=self.add_folder).pack(side='left', padx=8)
        ttk.Button(row, text='Clear', command=self.clear).pack(side='left')
        ttk.Label(src, textvariable=self.input_label, wraplength=680).pack(anchor='w', pady=(10, 0))
        ttk.Checkbutton(src, text='Include subfolders when adding a folder', variable=self.recursive).pack(anchor='w', pady=(7, 0))

        out = ttk.LabelFrame(self, text='2. Save converted JPG files to', padding=12)
        out.pack(fill='x', pady=5)
        rr = ttk.Frame(out); rr.pack(fill='x')
        ttk.Entry(rr, textvariable=self.output_dir).pack(side='left', fill='x', expand=True)
        ttk.Button(rr, text='Browse…', command=self.choose_output).pack(side='left', padx=(8, 0))
        ttk.Label(out, text='Existing files are never overwritten; a numbered filename is created instead.', foreground='#666').pack(anchor='w', pady=(7, 0))

        opts = ttk.LabelFrame(self, text='3. JPG settings', padding=12)
        opts.pack(fill='x', pady=5)
        qrow = ttk.Frame(opts); qrow.pack(fill='x')
        ttk.Label(qrow, text='JPEG quality').pack(side='left')
        ttk.Scale(qrow, from_=60, to=100, variable=self.quality, orient='horizontal').pack(side='left', fill='x', expand=True, padx=12)
        self.quality_label = ttk.Label(qrow, text='95 / 100', width=10)
        self.quality_label.pack(side='left')
        self.quality.trace_add('write', lambda *_: self.quality_label.config(text=f'{self.quality.get()} / 100'))
        brow = ttk.Frame(opts); brow.pack(fill='x', pady=(9, 0))
        ttk.Label(brow, text='Transparent areas').pack(side='left')
        ttk.Combobox(brow, textvariable=self.background, values=['White', 'Black'], state='readonly', width=12).pack(side='left', padx=10)
        ttk.Label(brow, text='Animated and multi-page images use their first frame/page.', foreground='#666').pack(side='left', padx=10)

        self.convert_btn = ttk.Button(self, text='Convert to JPG', command=self.start)
        self.convert_btn.pack(fill='x', pady=(13, 8), ipady=7)
        self.progress = ttk.Progressbar(self, mode='determinate')
        self.progress.pack(fill='x')
        ttk.Label(self, textvariable=self.status).pack(anchor='w', pady=(7, 0))
        ttk.Label(self, text='Supports common formats plus HEIC/HEIF, AVIF and camera RAW files when decoded by the included libraries. Corrupt, encrypted or proprietary files may not convert.', foreground='#666', wraplength=710).pack(anchor='w', pady=(12, 0))

    def add_files(self):
        paths = filedialog.askopenfilenames(title='Select images', filetypes=[('Image files', ' '.join('*'+e for e in sorted(SUPPORTED))), ('All files', '*.*')])
        self._add(Path(p) for p in paths)

    def add_folder(self):
        folder = filedialog.askdirectory(title='Choose image folder')
        if not folder: return
        root = Path(folder)
        iterator = root.rglob('*') if self.recursive.get() else root.glob('*')
        self._add(p for p in iterator if p.is_file() and p.suffix.lower() in SUPPORTED)

    def _add(self, paths):
        existing = {str(p.resolve()) for p in self.sources}
        for p in paths:
            if p.is_file() and p.suffix.lower() in SUPPORTED and str(p.resolve()) not in existing:
                self.sources.append(p); existing.add(str(p.resolve()))
        self.input_label.set(f'{len(self.sources)} image file(s) selected' if self.sources else 'No supported image files selected')

    def clear(self):
        self.sources.clear(); self.input_label.set('No files selected'); self.progress['value'] = 0; self.status.set('Ready')

    def choose_output(self):
        p = filedialog.askdirectory(title='Choose output folder', initialdir=self.output_dir.get())
        if p: self.output_dir.set(p)

    def start(self):
        if not self.sources:
            messagebox.showinfo(APP_NAME, 'Add one or more image files or choose a folder first.'); return
        out = Path(self.output_dir.get()).expanduser()
        try: out.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            messagebox.showerror(APP_NAME, f'Cannot create output folder:\n{e}'); return
        self.convert_btn.config(state='disabled')
        self.progress['maximum'] = len(self.sources); self.progress['value'] = 0
        files = list(self.sources); quality = max(60, min(100, int(self.quality.get())))
        bg = '#FFFFFF' if self.background.get() == 'White' else '#000000'
        threading.Thread(target=self._worker, args=(files, out, quality, bg), daemon=True).start()

    def _worker(self, files, out, quality, bg):
        success, failures = 0, []
        for idx, src in enumerate(files, 1):
            try:
                dest = unique_destination(out / (src.stem + '.jpg'))
                convert_one(src, dest, quality, bg); success += 1
                self.jobs.put(('progress', idx, len(files), f'Converted {idx} of {len(files)}: {src.name}'))
            except Exception as e:
                failures.append(f'{src.name}: {e}')
                self.jobs.put(('progress', idx, len(files), f'Could not convert {src.name}'))
        self.jobs.put(('done', success, failures, str(out)))

    def _poll(self):
        try:
            while True:
                item = self.jobs.get_nowait()
                if item[0] == 'progress':
                    _, value, maximum, status = item
                    self.progress['maximum'] = maximum; self.progress['value'] = value; self.status.set(status)
                else:
                    _, success, failures, out = item
                    self.convert_btn.config(state='normal')
                    self.status.set(f'Finished: {success} converted, {len(failures)} failed.')
                    msg = f'Successfully converted {success} image(s).\n\nOutput folder:\n{out}'
                    if failures: msg += '\n\nSome files could not be converted:\n' + '\n'.join(failures[:12])
                    messagebox.showinfo(APP_NAME, msg)
        except queue.Empty:
            pass
        self.after(100, self._poll)


if __name__ == '__main__':
    App().mainloop()
