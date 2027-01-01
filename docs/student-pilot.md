# Student pilot: your first assignment with LaTeXuno

LaTeXuno is free, open-source and runs on your computer. This is an optional early-testing workflow, not a university-endorsed tool or a production release. Keep a backup and a known-working submission workflow until you have verified your own PDF. No account, API key or cloud service is required for local writing.

## Install and start

1. Install Python 3.10 or newer and Git (or use the repository's **Code → Download ZIP** and extract it).
2. Install a TeX distribution with pdfLaTeX, latexmk and Perl: TeX Live on Linux, MacTeX on macOS, or MiKTeX/TeX Live on Windows. Consult the distribution's installation instructions and restart your terminal after changes to PATH.
3. Open a terminal and run the appropriate commands below. If you downloaded a ZIP, open the extracted folder instead of cloning.

**Windows (PowerShell)**

```powershell
git clone https://github.com/ohi07/LaTeXuno.git
cd LaTeXuno
py app.py
```

**macOS / Linux**

```sh
git clone https://github.com/ohi07/LaTeXuno.git
cd LaTeXuno
python3 app.py
```

Open http://127.0.0.1:8765 if your browser does not open. Keep the terminal running while writing; stop it with Ctrl+C when done. If the port is occupied, pass `--port 8766` and open that port instead. The default project workspace is the LaTeXuno folder in your home directory. Do not expose the server to the internet or compile untrusted sources.

## Try one small project first

- Choose **Getting started → Check TeX setup → Build test PDF**. A pass means the selected engine built a minimal example only, not that your assignment will necessarily build. Fix missing prerequisites before continuing.
- Choose **Getting started → Start course assignment**, enter a fresh project name and create it. Replace all placeholders in main.tex with your own content.
- Select **Compile PDF**. Review the real PDF, including every page and any glyph warnings. If compilation fails, inspect the first relevant error and use Doctor. The preview may be the previous successful build.
- Drag a supported image into the editor and confirm the generated figure path. Add citations in **References** using your own BibTeX or RIS data. Uncomment the bibliography commands in the starter after adding citations; check the compiled reference list.
- Try **Comments & changes** on the source file: a local comment, tracking a baseline, and recovering a copy. These are not shared review accounts or per-change accept/reject.
- Once satisfied, use **Open PDF** to open and save your PDF and **Export ZIP** to save the source. Review both before submission. Review metadata and local history are not included in the source ZIP; separately back up the full project folder if you need them.

Academic paper, dissertation, poster and slide starters are available but may need additional TeX packages and class files. Always follow your course, venue or institution's actual requirements. Portable binaries are experimental Actions artifacts, not a signed stable release.

## Optional cloud backup

If you use Google Drive or OneDrive, you can configure a separate synced folder and save a new source ZIP with **Backup copy**. See the [backup setup and recovery guide](cloud-backup.md). Verify the provider upload separately and keep your live project local.

## Report what worked (or did not)

Use a fictional sample instead of sharing unpublished research, student IDs, real grades, credentials or private paths. Include:

- OS and version; TeX distribution, selected engine and LaTeXuno commit.
- The exact steps you tried and expected result versus actual result.
- Whether Doctor passed, the real project compiled, and export worked.
- A sanitized screenshot or relevant error excerpt, if safe to share.

Share feedback in [workflow QA #27](https://github.com/ohi07/LaTeXuno/issues/27) or open a new [bug report](https://github.com/ohi07/LaTeXuno/issues/new?template=bug.md) for a distinct issue. See [the roadmap](../README.md#roadmap) and [contributor guide](../CONTRIBUTING.md) if you want to help build a fix. No GitHub contribution is required to try the app.

## Pilot success criteria

A small voluntary group should complete the first-build, edit, figure, citation and export workflow on Windows, macOS and Linux with documented outcomes. A failed check is useful feedback, not a reason to hide or skip the result. The maintainers will prioritize reproducible setup and data-loss problems before advertising a stable release.
