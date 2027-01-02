# Doctor troubleshooting

LaTeXuno Doctor is a local, advisory check of your TeX setup. Open **Check TeX setup** in LaTeXuno to run it. It checks the selected engine and `latexmk`, looks up standard classes and formats with `kpsewhich` when that tool is available, and reports on `fontspec` compatibility and bibliography tools. Nothing is uploaded, and Doctor never builds your project or enables shell escape.

A clean Doctor report does not guarantee a successful PDF build. Doctor does not evaluate arbitrary TeX macros, custom search paths, or every package your document loads. If Doctor and a real build disagree, trust the build error.

## First steps for any failure

1. Note which check failed and copy the report before changing anything. The copy is useful if you ask for help.
2. Confirm the engine you selected is the one you meant to use. Doctor checks the selected engine, so a missing XeLaTeX says nothing about pdfLaTeX.
3. Check that the tool is on your `PATH` from a fresh terminal:

   ```sh
   pdflatex --version
   xelatex --version
   lualatex --version
   latexmk --version
   kpsewhich article.cls
   ```

   On Windows, `where pdflatex` shows which copy Windows finds first. On macOS and Linux, use `which pdflatex`.
4. After installing TeX or changing your `PATH`, fully quit and relaunch LaTeXuno. **Retry** refreshes detection inside the running server, but it cannot pick up `PATH` changes made at operating system level after LaTeXuno started.

## Engine not found

Doctor reports the selected engine as missing when it cannot run it.

- **Windows:** install MiKTeX or TeX Live, then relaunch LaTeXuno. If you use MiKTeX, open MiKTeX Console once after installing so it can finish its first run setup. Note that LaTeXuno disables MiKTeX automatic package installation during builds, so a package MiKTeX has not installed yet will fail a build instead of downloading silently. Install missing packages from MiKTeX Console.
- **macOS:** install MacTeX for a full setup or BasicTeX for a smaller one, then relaunch LaTeXuno. BasicTeX is deliberately minimal, so expect to add packages with `tlmgr` as Doctor or a build asks for them.
- **Linux:** install TeX Live from your distribution packages or from the TeX Live installer, then relaunch LaTeXuno. Distribution packages split TeX Live into pieces, so having `pdflatex` does not mean every class and package is present.

If the engine works in a terminal but Doctor still cannot find it, the terminal and LaTeXuno are seeing different `PATH` values. Launch LaTeXuno from that terminal, or add the TeX binary folder to the `PATH` your desktop session uses and log in again.

## latexmk not found

LaTeXuno uses `latexmk` to drive builds. If Doctor cannot find it, install it alongside your TeX distribution. With TeX Live or MacTeX, `tlmgr install latexmk` adds it. On Linux it is often a separate distribution package named `latexmk`. On Windows, MiKTeX Console can install it.

## Class or format lookup fails

Doctor uses `kpsewhich` to check that standard classes and formats can be found. A failure usually means a partial TeX installation rather than a broken document.

- Run `kpsewhich article.cls` yourself. No output means the class is not installed or not on the search path.
- Install the missing piece with your distribution tools, for example `tlmgr install latex` on TeX Live, or the matching package in MiKTeX Console.
- If `kpsewhich` itself is missing, your TeX installation is incomplete. Reinstall or repair it before debugging documents.

## fontspec warnings

`fontspec` only works with XeLaTeX and LuaLaTeX. If Doctor flags `fontspec` while pdfLaTeX is selected, either switch the engine or remove `fontspec` and any `\setmainfont` style commands from the document. If Doctor flags it under XeLaTeX or LuaLaTeX, install the `fontspec` package and make sure the fonts named in the document are installed on the system.

## Bibliography tools

Doctor reports whether bibliography tools such as Biber and BibTeX are available.

- Documents using `biblatex` with the Biber backend need `biber` on the `PATH`. Install it with `tlmgr install biber`, MiKTeX Console, or your Linux distribution package.
- Classic BibTeX workflows need `bibtex`, which is normally included with a TeX distribution.
- A missing bibliography tool does not stop a document with no bibliography from building.

## Missing glyphs and the sample glyph test

The optional **Test sample glyphs** button builds a separate temporary document from bounded text samples taken from scanned Bangla, Arabic, and Devanagari sources. It does not load your project preamble, export your text, or change project files, and you can choose an engine and optionally a system font family for XeLaTeX or LuaLaTeX.

- If the probe reports missing characters, the chosen font does not cover those scripts. Pick a font with coverage for the script, or install one and run the probe again.
- The probe does not verify complex shaping or bidirectional layout, and it cannot certify every glyph. Always review the actual PDF for font problems, including after an otherwise successful build.
- pdfLaTeX has limited Unicode font support. For Bangla, Arabic, or Devanagari text, XeLaTeX or LuaLaTeX with a suitable font is normally the practical choice.

## Sharing a report

Use the copy button to copy the Doctor report if you want to share it. Review it first: it describes your local setup, and no report is uploaded automatically.
