# Building desktop packages

Build on the target OS (Windows, macOS or Linux); cross-compilation is not supported. Python 3.10+ and a supported native webview are required at build time.

1. Create and activate a virtual environment.
2. Install: `python -m pip install -r requirements-desktop.txt pyinstaller`
3. Build: `python build_desktop.py`
4. Test the executable or app on the target OS with TeX Live/MiKTeX installed.

Windows: install WebView2 runtime if missing. macOS: unsigned local builds may need manual approval. Linux: install the distribution's GTK/WebKit or supported Qt backend. The one-folder output is portable on compatible systems; it is not an installer. Archive the entire output folder, not only its executable. Do not distribute untested binaries.

For browser fallback: `python app.py`. No Python packages required for browser mode.
