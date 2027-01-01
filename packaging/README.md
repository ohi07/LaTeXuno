# Building desktop packages

Build on the target OS (Windows, macOS or Linux); cross-compilation is not supported. Python 3.10+ and a supported native webview are required at build time.

1. Create and activate a virtual environment.
2. Install: `python -m pip install -r requirements-desktop.txt pyinstaller`
3. Build: `python build_desktop.py`
4. Test the executable or app on the target OS with TeX Live/MiKTeX installed.

Windows: install WebView2 runtime if missing. macOS: unsigned local builds may need manual approval. Linux: install the distribution's GTK/WebKit or supported Qt backend. The one-folder output is portable on compatible systems; it is not an installer. Archive the entire output folder, not only its executable. Do not distribute untested binaries.

For browser fallback: `python app.py`. No Python packages required for browser mode.

## Download portable packages

Open the repository's Actions tab, select a successful Desktop packages run, and download the artifact for your OS. Extract the artifact and the contained archive, keep the entire LaTeXuno directory together, then launch LaTeXuno.exe (Windows) or ./LaTeXuno (macOS/Linux). The portable builds open your default browser and do not require a separate Python installation. TeX Live/MiKTeX and optional Git are still external. These are unsigned alpha builds, not native GUI installers. GitHub Actions artifacts expire after 30 days.

## Package acceptance checks

Run `python portable.py --self-test path-to-result.txt` from source, or use the same
`--self-test path-to-result.txt` argument on the packaged executable. A successful test
writes PASS after serving all editor scripts, creating a course project, saving an
edited source file and checking that the exported ZIP contains that exact edit.
The test uses a temporary workspace, requires no TeX distribution, and does not open a GUI.
A package still needs real desktop checks for window launch, native PDF rendering, TeX compilation,
keyboard navigation, and import/export on each target OS. The fast CI matrix runs the
source smoke check; the package workflow must run the packaged smoke check separately.
