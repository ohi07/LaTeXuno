# LaTeXuno

Write LaTeX, manage BibTeX references and compile a PDF on your own computer.

An independent, open-source, local-first LaTeX workspace. Early development prototype (v0.5.1-alpha).

[Contribute](CONTRIBUTING.md) · [Give feedback](https://github.com/ohi07/LaTeXuno/issues/new?template=feedback.md) · [Open tasks](https://github.com/ohi07/LaTeXuno/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22)

![LaTeXuno research paper editor with a section outline and successful build log](docs/workspace.png)

## Quick start

1. Install Python 3.10+ and a LaTeX distribution with `latexmk`, Perl and `pdflatex` (TeX Live, MacTeX or MiKTeX).
2. Run `git clone https://github.com/ohi07/LaTeXuno.git` and then `cd LaTeXuno`.
3. Run:

```sh
python app.py
```

On Windows, `py app.py` also works. On macOS/Linux, use `python3 app.py` if needed. Open http://127.0.0.1:8765 if your browser does not launch automatically.

No pip dependencies, account, cloud service or API key needed. Projects are saved under your home directory in `LaTeXuno/`. Use `--workspace PATH` to choose a different directory, or `--port 8766` if the default port is busy.

## Try it and give feedback

Create a **New project** using **Research paper**, open `main.tex` and select **Compile PDF**. What was the first step that felt unclear? Use a sample project when reporting problems.

[Share your experience](https://github.com/ohi07/LaTeXuno/issues/new?template=feedback.md) or [report a bug](https://github.com/ohi07/LaTeXuno/issues/new?template=bug.md).

### Ways to contribute

[Explain empty citation search results](https://github.com/ohi07/LaTeXuno/issues/1) · [Label the citation and snapshot inputs](https://github.com/ohi07/LaTeXuno/issues/2)

Check the issue status before starting. See the [contributor guide](CONTRIBUTING.md) for setup and checks.

## Current features

- Create and switch local projects; create nested source files.
- Edit TeX and bibliography files, save with Ctrl/Cmd+S.
- Drag/drop PNG, JPEG and PDF figures; generate figure markup at the cursor.
- Insert section, bold, equation and table snippets.
- Compile main.tex locally with latexmk and pdfLaTeX, inspect build logs and preview the real PDF.
- Import and export source project ZIP archives (21 MB compressed upload limit; 100 MB expanded limit).
- Select a TeX compilation entrypoint.
- Autosave after a short pause, syntax coloring, outline, file search, line/column indicator, dark/light themes.
- Configure figure caption, width and placement; paste spreadsheet cells into a visual table builder.

## Research workflow (v0.3)

- Choose a research article, report, thesis or lecture notes starter when creating a project.
- Open References to search citation keys, insert citations, paste a BibTeX entry or import a .bib file exported from Zotero or another reference manager. Templates include references.bib; for other files add the corresponding bibliography command.
- Optional DOI lookup sends only the entered DOI to Crossref after confirmation. Metadata should be reviewed before adding. Offline editing remains available.
- Create named local Git snapshots from History (requires Git). Snapshots are stored in .latexuno-history inside the project; no remote push, automatic restore or history export is provided.

## Portable packages
The Desktop packages workflow builds Windows x64, macOS ARM64 and Linux x64 browser-mode executables. Download artifacts from a successful Actions run and follow packaging/README.md. No standalone Python installation is required for the portable version; a TeX distribution remains necessary. Native webview packaging is available separately from source and not yet verified.

## Experimental desktop mode

Install optional dependencies with `python -m pip install -r requirements-desktop.txt`, then run `python desktop.py`. Linux may require a supported system WebKit/Qt backend; Windows needs WebView2 for the modern renderer. Native PDF viewing and ZIP downloads depend on the platform webview; browser mode remains available via app.py.

To build on your target OS, install PyInstaller (`python -m pip install pyinstaller`) and run `python build_desktop.py`. The output is a one-folder application in dist/LaTeXuno (not an installer). TeX and Git remain external prerequisites. Packages are not yet signed or published.

Use Cancel build to stop active compilation; file-and-line diagnostics can be clicked to select the relevant source line. Run `python packaging/verify.py` to check prerequisites. See packaging/README.md for native build instructions.

The compiler selector detects installed pdfLaTeX, XeLaTeX and LuaLaTeX and uses latexmk. Detection does not guarantee a complete TeX installation.

## LaTeXuno Doctor

Choose **Check TeX setup** for an optional, local report. It runs version checks for the selected engine and latexmk, checks standard class and format lookup with kpsewhich when available, and offers platform-specific setup guidance. It also checks literal project references, root hints, documentclass candidates, fontspec compatibility and bibliography tool availability. Retry refreshes detections within the running server's environment; OS-level PATH changes may still require relaunching. Copy the report if you want to share it. No report is uploaded automatically.

Doctor never builds the user's project or enables shell escape. Its optional **Test sample glyphs** button creates a separate temporary document using bounded text samples from scanned Bangla, Arabic and Devanagari sources. Choose an engine and optionally a system font family (XeLaTeX/LuaLaTeX). The probe reports missing characters without exporting text or changing project files; it does not load the project's preamble, verify complex shaping or bidirectional layout, or certify every glyph. It disables MiKTeX's installer for the sample when detected. Review actual PDFs for font problems, including after otherwise successful builds.

Thanks to [easycvbd](https://github.com/easycvbd) for suggesting these multilingual checks in [discussion #216425](https://github.com/orgs/community/discussions/216425).

 Its checks are advisory and intentionally do not evaluate arbitrary TeX macros, custom search paths or all package dependencies. Actual build errors remain authoritative. A successful report does not guarantee a successful PDF build.

Community feedback: [GitHub discussion #216425](https://github.com/orgs/community/discussions/216425), with thanks to aaas72, trippiez, ShashankS1011 and Zakariaa-Adli.

## Important limitations

This is a trusted-local-project prototype, not a production server. Do not expose it to the network or compile untrusted projects. Shell escape is disabled and builds run in temporary directories, but this is **not** an operating-system sandbox. Compilation currently has a 120-second safety timeout. Browser PDF support is required. Only listed source/asset file types are included in builds or exports. Autosave is debounced; wait for the Saved indicator before closing. Unsupported archive files are reported and skipped.

## Development

```sh
python -m unittest discover -s tests -v
```

## Roadmap

- v0.2: initial syntax coloring, autosave, ZIP import, entrypoint selection, figure controls and spreadsheet paste. Rich autocomplete and full visual table editing remain future enhancements.
- v0.3: reference library, DOI lookup, BibTeX import, templates and local Git snapshots. Direct Zotero sync, SyncTeX and alternate compiler engines remain future work.
- v0.4: desktop packaging, accessible themes and cross-platform CI.
- Later: sandboxed compilation, optional self-hosted collaboration and local AI.


## Maintainer

Founded and maintained by Abdur Rahman Ohi (GitHub: ohi07).

## License

Apache-2.0. See NOTICE for attribution. Third-party tools retain their own licenses.

