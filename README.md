# LaTeXuno

Write LaTeX, manage BibTeX references and compile a PDF on your own computer.

An independent, open-source, local-first LaTeX workspace. Early development prototype (v0.5.1-alpha baseline; v0.6–v0.8 and academic workflow features in development on main).

[Contribute](CONTRIBUTING.md) · [Give feedback](https://github.com/ohi07/LaTeXuno/issues/new?template=feedback.md) · [Open tasks](https://github.com/ohi07/LaTeXuno/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22) · [Roadmap](#roadmap) · [Join the discussion](https://github.com/ohi07/LaTeXuno/discussions/20)

![LaTeXuno research paper editor with a section outline and successful build log](docs/workspace.png)

## Try LaTeXuno as a student

Start with the [student pilot guide](docs/student-pilot.md) for Windows, macOS and Linux. Create a **Course assignment / lab report** using the **Getting started** button, run an optional TeX check, compile and verify the PDF, and export your work. This is a voluntary early pilot, not a stable release or a replacement for a course-mandated workflow.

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

Create a **New project** using **Course assignment / lab report**, open `main.tex` and select **Compile PDF**. What was the first step that felt unclear? Use a sample project when reporting problems.

[Share your experience](https://github.com/ohi07/LaTeXuno/issues/new?template=feedback.md) or [report a bug](https://github.com/ohi07/LaTeXuno/issues/new?template=bug.md).

### Ways to contribute

LaTeXuno is built for students, researchers and anyone who wants a convenient, free local LaTeX workflow. Developers, designers, technical writers, translators and testers are welcome, including first-time contributors. You don't need to write code to help.

| Area | Where help is needed |
| --- | --- |
| First PR / frontend | Keyboard and screen-reader verification of the updated dialog labels ([#2](https://github.com/ohi07/LaTeXuno/issues/2)) |
| Python / JavaScript | Review root persistence ([#5](https://github.com/ohi07/LaTeXuno/issues/5)); help with advanced completion and SyncTeX |
| TeX and multilingual QA | [#8 Bangla, Arabic and Devanagari rendering](https://github.com/ohi07/LaTeXuno/issues/8), [#19 Portable package and desktop testing](https://github.com/ohi07/LaTeXuno/issues/19), [#22 Citation browser QA](https://github.com/ohi07/LaTeXuno/issues/22), [#26 Real-TeX CI](https://github.com/ohi07/LaTeXuno/issues/26), [#27 New workflow browser QA](https://github.com/ohi07/LaTeXuno/issues/27) |
| Reviews | [#9 Troubleshooting PR](https://github.com/ohi07/LaTeXuno/pull/9) addresses assigned issue [#6](https://github.com/ohi07/LaTeXuno/issues/6). Other [open PRs](https://github.com/ohi07/LaTeXuno/pulls) also welcome constructive review. |

Comment on an open issue with your proposed approach before starting, and check whether someone is already working on it. Open a small PR with reproducible checks or share a test report using a fictional project. See [CONTRIBUTING.md](CONTRIBUTING.md). For security concerns, use [SECURITY.md](SECURITY.md), not public exploit reports.

## Current features

- Create and switch local projects; create nested source files.
- Edit TeX and bibliography files, save with Ctrl/Cmd+S.
- Drag/drop PNG, JPEG and PDF figures; generate figure markup at the cursor. Filename collisions offer a new name or cancellation without overwriting the original ([#23](https://github.com/ohi07/LaTeXuno/pull/23)).
- Insert section, bold, equation and table snippets.
- Before building, LaTeXuno saves edits, validates the selected TeX entrypoint and checks PDF destination writability. Temporary and standard Downloads locations get advisory guidance; a failed build leaves the last successful preview intact. The local preview is stored as `.preview.pdf` in the project; use Open PDF to save a copy.
- Compile the selected entrypoint locally using latexmk and an installed pdfLaTeX, XeLaTeX or LuaLaTeX engine, inspect build logs and preview the real PDF.
- Import and export source project ZIP archives (21 MB compressed upload limit; 100 MB expanded limit).
- Select and remember a TeX compilation entrypoint and engine per project with **Remember build**. Literal documentclass candidates and existing magic-comment roots are advisory; ambiguous or missing roots require an explicit choice. Settings are local, not included in exported source ZIPs. Thanks to @ShashankS1011 for this suggestion ([#5](https://github.com/ohi07/LaTeXuno/issues/5)).
- Autosave after a short pause, syntax coloring, outline, file search, line/column indicator, dark/light themes.
- Configure figure caption, width and placement; **Existing figures** reuses a project asset without copying it. Paste PNG/JPEG clipboard files into a TeX editor (when the browser provides a named image file) or drag and drop. Reused figures do not automatically get a label.
- Build tables from pasted spreadsheet cells with alignment and optional header rules; use **Commands** (Ctrl/Cmd+Space) for lists, labels, references and other common snippets. This is a curated command picker, not semantic autocomplete.

## Research workflow (v0.3)

- Choose a research article, report, thesis or lecture notes starter when creating a project.
- Open References to search citation keys, insert citations, paste a BibTeX entry or import a .bib file exported from Zotero or another reference manager. Empty-library and no-match messages are implemented ([#21](https://github.com/ohi07/LaTeXuno/pull/21)); real-browser QA remains open ([#22](https://github.com/ohi07/LaTeXuno/issues/22)). Templates include references.bib; for other files add the corresponding bibliography command.
- Optional DOI lookup sends only the entered DOI to Crossref after confirmation. Metadata should be reviewed before adding. Offline editing remains available.
- Create named local Git snapshots from History (requires Git). Snapshots are stored in .latexuno-history inside the project; no remote push is provided. **Restore as new project** copies a recent snapshot into an unused project name after confirmation, leaving the original project untouched (21 MB compressed/100 MB expanded limits). In-place restore and full history export are not provided.

- **Search project** finds matching lines in local text files, case-insensitively, and lets you jump to the source. **Check citation keys** identifies duplicate keys and common literal citations whose key is absent from scanned project BibTeX files. Both are advisory, local-only and bounded (1 MB/file, 20 MB and 2,000 files; up to 200 results). Skipped files and capped results are reported; macro-generated citations, external libraries, and active bibliography selection are not resolved.
- Reference search and snapshot messages have persistent input labels; real-browser and assistive-technology checks remain open.

## Portable packages
The Desktop packages workflow builds Windows x64, macOS ARM64 and Linux x64 browser-mode executables. Download artifacts from a successful Actions run and follow packaging/README.md. No standalone Python installation is required for the portable version; a TeX distribution remains necessary. Native webview packaging is available separately from source and not yet verified.

## Experimental desktop mode

Install optional dependencies with `python -m pip install -r requirements-desktop.txt`, then run `python desktop.py`. Linux may require a supported system WebKit/Qt backend; Windows needs WebView2 for the modern renderer. Native PDF viewing and ZIP downloads depend on the platform webview; browser mode remains available via app.py.

To build on your target OS, install PyInstaller (`python -m pip install pyinstaller`) and run `python build_desktop.py`. The output is a one-folder application in dist/LaTeXuno (not an installer). TeX and Git remain external prerequisites. Packages are not yet signed or published.

Use Cancel build to stop active compilation; file-and-line diagnostics can be clicked to select the relevant source line. Run `python packaging/verify.py` to check prerequisites. See packaging/README.md for native build instructions.

The compiler selector detects installed pdfLaTeX, XeLaTeX and LuaLaTeX and uses latexmk. Detection does not guarantee a complete TeX installation.

## LaTeXuno Doctor

To check whether the selected compiler can actually make a PDF, open **Check TeX setup** and choose **Build test PDF**. This optional test works without a project. It runs the engine directly on a fixed, one-page article in a fresh temporary directory and discards the result. It disables shell escape and MiKTeX package installation and limits compilation to 20 seconds. A pass leaves latexmk, project files and project-specific packages untested.

After a repair, choose **Build test PDF** again to replace the previous result. **Retry** refreshes the lightweight checks only. If you changed the system PATH after starting LaTeXuno, restart the server from a terminal that sees the new PATH.

Choose **Check TeX setup** for an optional, local report. It runs version checks for the selected engine and latexmk, checks standard class and format lookup with kpsewhich when available, and offers platform-specific setup guidance. It also checks literal project references, root hints, documentclass candidates, fontspec compatibility and bibliography tool availability. Copy the report if you want to share it. No report is uploaded automatically.

Doctor never builds the user's project or enables shell escape. Its optional **Test sample glyphs** button creates a separate temporary document using bounded text samples from scanned Bangla, Arabic and Devanagari sources. Choose an engine and optionally a system font family (XeLaTeX/LuaLaTeX). The probe reports missing characters without exporting text or changing project files; it does not load the project's preamble. Remaining limitations: it does not verify complex shaping, ligatures, or right-to-left/bidirectional layout, and it does not certify every glyph. It disables MiKTeX's installer for the sample when detected. Review actual PDFs for font problems, including after otherwise successful builds.

Thanks to [easycvbd](https://github.com/easycvbd) for suggesting these multilingual checks in [discussion #216425](https://github.com/orgs/community/discussions/216425).

The [Bangla shaping QA fixture](docs/qa/bangla/README.md) preserves @easycvbd's fictional paragraph from [issue #8](https://github.com/ohi07/LaTeXuno/issues/8#issuecomment-8273033553), with a real XeLaTeX preview, deliberate missing-glyph control and reproducible visual checklist. LuaLaTeX and wider platform verification remain open.

Its checks are advisory and intentionally do not evaluate arbitrary TeX macros, custom search paths or all package dependencies. Actual build errors remain authoritative. A successful report does not guarantee a successful PDF build.

Community feedback: [GitHub discussion #216425](https://github.com/orgs/community/discussions/216425), with thanks to aaas72, trippiez, ShashankS1011 and Zakariaa-Adli.

## Important limitations

This is a trusted-local-project prototype, not a production server. Do not expose it to the network or compile untrusted projects. Shell escape is disabled and builds run in temporary directories, but this is **not** an operating-system sandbox. Compilation currently has a 120-second safety timeout. Browser PDF support is required. Only listed source/asset file types are included in builds or exports. Autosave is debounced; wait for the Saved indicator before closing. Unsupported archive files are reported and skipped.

## Development

The fast unit matrix explicitly skips real TeX builds (`LATEXUNO_FAST_TESTS=1`).
A separate Linux real-TeX job installs TeX Live, checks formats with the engine
name, requires an actual minimal PDF, and runs core assignment/research/dissertation,
poster and slide starter builds; publisher class cases report skips if their optional
class is unavailable. Run `LATEXUNO_REAL_TEX=1 python -m unittest discover -s tests -v`
on a complete TeX installation (POSIX shell). These are development checks, not
a guarantee that a publisher submission meets its formatting rules.

```sh
python -m unittest discover -s tests -v
```

## Academic writing and review

- Create a course assignment / lab report starter with a sample table and no mandatory figures or citations, or original IEEEtran, ACM (non-ACM draft), Springer LNCS and Elsevier class-based paper starters, a generic dissertation, academic poster or Beamer presentation from **New project**. Publisher starters are not official submission templates; install the corresponding class and follow the venue's current formatting rules. Bibliography commands in new paper/dissertation starters are commented until citations are added.
- Posters support A0–A3, 36 × 48 and 24 × 36 inches, 16:9 and 4:3, portrait/landscape, and custom width/height from 20 to 150 cm. Dimensions are fixed in the TeX source; inspect the final PDF and confirm event requirements before printing. Slides support 16:9 and 4:3. The starters contain placeholders, not fabricated research.
- Open **Comments & changes** on a source file. Leave a named line comment, resolve/reopen it, or jump to its anchor. Changed anchors are flagged rather than silently relocated. Start tracking to compare the saved file with a baseline; accept the entire current revision, stop tracking, or recover the baseline as a new file beside the original. This is local-only review, not shared accounts or per-change accept/reject. Review metadata is stored separately in the project and is not included in ZIP export or Git snapshots; back it up separately if needed.
- Import a BibTeX or RIS export from Zotero/Mendeley using References. RIS converts common bibliographic fields locally into a new .bib file with collision-safe keys. Review converted records and cite the new bibliography manually; this is not live synchronization. Existing files are not overwritten.
- Ctrl/Cmd+Space opens the existing command picker with a matching typed command preselected when available. Bold, italic and underline wrap selected source text. Missing package/class errors identify filenames and give package-manager guidance. Additional common TeX support-file extensions are accepted by ZIP import/export, but full Overleaf project compatibility is not yet verified.

## Roadmap

Last reviewed: 1 January 2027. These are proposed release milestones, not fixed dates or promises. Features land when tests and review support them. The priority is a dependable local editor before adding hosted services.

| Milestone | Planned scope | Exit criteria |
| --- | --- | --- |
| v0.5.1-alpha (current) | Local projects, figures, references, PDF builds, ZIP import/export, Git snapshots, experimental desktop packaging, optional Doctor & multilingual sample probes. | Existing alpha; real TeX/platform validation still needed. |
| Student pilot (main, pre-release) | Course-assignment starter, first-project guidance and voluntary feedback; validate academic templates ([#29](https://github.com/ohi07/LaTeXuno/issues/29)) and workflow QA ([#27](https://github.com/ohi07/LaTeXuno/issues/27)). | Successful real installs, first PDF, edit, figure, reference and ZIP/PDF exports across Windows, macOS and Linux; document failures and workarounds. |
| v0.6 — Reliable first build | Root/engine persistence implemented ([#5](https://github.com/ohi07/LaTeXuno/issues/5)); first-build save and PDF guidance implemented ([#17](https://github.com/ohi07/LaTeXuno/issues/17)); actionable Doctor messages merged ([#16](https://github.com/ohi07/LaTeXuno/pull/16)), platform troubleshooting, multilingual rendering and accessibility checks ([#5](https://github.com/ohi07/LaTeXuno/issues/5), [#6](https://github.com/ohi07/LaTeXuno/issues/6), [#8](https://github.com/ohi07/LaTeXuno/issues/8), [#17](https://github.com/ohi07/LaTeXuno/issues/17)). | Reproducible success and failure/recovery cases; real engine tests on supported platforms; review open PRs. |
| v0.7 — Writing and asset workflow | Safe figure collision handling merged ([#23](https://github.com/ohi07/LaTeXuno/pull/23)); reusable asset picker, clipboard import, aligned tables and command picker implemented; next: semantic completion, deeper visual editing, keyboard navigation and editor/preview polish. | No silent overwrite or data loss; correct project-relative references; accessible keyboard and regression checks. |
| v0.8 — Research productivity | Citation empty states merged ([#21](https://github.com/ohi07/LaTeXuno/pull/21)); browser QA ([#22](https://github.com/ohi07/LaTeXuno/issues/22)), persistent dialog labels, literal citation checks, project text search and non-destructive snapshot restore implemented; next: verify keyboard/browser behavior ([#2](https://github.com/ohi07/LaTeXuno/issues/2)), optional Zotero integration and SyncTeX source/PDF navigation. | Offline core remains functional; original sources preserved; reproducible bibliography and SyncTeX checks. |
| v0.9 — Desktop beta | Support matrix, real package and native webview QA ([#19](https://github.com/ohi07/LaTeXuno/issues/19)), installers, release automation, backup/recovery and performance measurements on larger projects. | Verify Windows/macOS/Linux workflows and document platform limitations; signed distribution or explicit unsigned status. |
| v1.0 — Stable local editor | Consolidate core writing, image/reference workflow, build diagnostics, accessibility, reliability, recovery, and documentation. | No known release-blocking data-loss or security bugs; reproducible tests, support documentation and upgrade guidance. |

### Ten-workstream development plan

| Workstream | Implementation and remaining work |
| --- | --- |
| 1. ZIP compatibility | Expanded supported TeX support files; test real exported, nested and multi-root projects. Preserve archive safety rules. |
| 2. Completion and errors | Prefix-assisted command picker and named missing-file hints; semantic completion and source-linked diagnostics remain. |
| 3. SyncTeX | Implement build-specific source/PDF navigation, test stale builds and multi-file mappings. |
| 4. Academic templates | Original publisher-class, dissertation, poster and slide starters implemented; compile each with real TeX and verify venue/print dimensions. |
| 5. Packages | Doctor and specific missing class/package filename guidance; optional package-availability checks and distribution-specific documentation next. |
| 6. Visual editing | Basic selected-text formatting implemented; structured rich-text/source round-trip remains. |
| 7. References | BibTeX and local RIS import; direct Zotero/Mendeley synchronization remains optional future work. |
| 8. Review and collaboration | Local line comments and whole-file revision tracking implemented; per-hunk review, durable anchors, portable review metadata and multi-user collaboration remain. |
| 9. Self-hosting | Design isolated compilation, authenticated project access, quotas and secure storage before any internet-facing deployment. Current server is trusted-local only. |
| 10. Desktop installers | Continue platform/release validation in #19, real-TeX CI in #26 and workflow QA in #27. |

### Current responsiveness and academic reliability work (in review)

- Large source files over 24,000 UTF-16 code units enter a clearly labelled plain-text editing mode; cursor tracking uses cached line starts, and the outline is limited to 200 headings. Saving and compilation use the unchanged source. Smaller files retain highlighting.
- Compact viewports have Files / Source / PDF navigation; wide viewports retain a split view with collapsible files. Real touch, rotation, IME and native desktop checks remain open.
- Course starters have student/institution placeholders and original academic writing guidance; general research starters defer bibliography commands until citations are added. The expanded package smoke test checks saved source and ZIP export.
- Thanks to Ahmad Khan for the changed-source profiling and engine-qualified format lookup suggestions, and Sarvesh M and Vinil Naik for the initial Android editing/ZIP and side-by-side feedback in [community discussion #217055](https://github.com/orgs/community/discussions/217055) and [CI discussion #216986](https://github.com/orgs/community/discussions/216986). Reviewer measurements are not independently reproduced yet.

### Optional Android and cloud roadmap (proposed)

[Public GitHub Community technical discussion and contributor feedback](https://github.com/orgs/community/discussions/217055).

| Phase | Scope | Community task |
| --- | --- | --- |
| Responsiveness first | Measure large-project typing, outline refresh, scrolling and PDF preview; keep offline autosave and recovery reliable. | [#40](https://github.com/ohi07/LaTeXuno/issues/40) |
| Adaptive editor | Tablet landscape source/PDF panes; portrait and large-phone navigation; touch, external keyboard, IME and split-screen QA. | [#39](https://github.com/ohi07/LaTeXuno/issues/39) |
| Android feasibility | Investigate an offline app with app-private projects and system file-picker import/export; assess on-device TeX, fonts, package licensing, and PDF rendering separately. No Android APK or local compilation support is promised yet. | [#39](https://github.com/ohi07/LaTeXuno/issues/39) |
| User-owned cloud (optional) | Review versioned backups to existing synced folders ([#37](https://github.com/ohi07/LaTeXuno/pull/37)); investigate direct provider connection, private-by-default folder permissions, conflict protection and explicit log inclusion. No LaTeXuno-operated storage or mandatory login. | [#38](https://github.com/ohi07/LaTeXuno/issues/38) |
| Stable release | Preserve desktop compatibility, resolve release-blocking issues, verify actual student workflows and document support limits. | [#19](https://github.com/ohi07/LaTeXuno/issues/19), [#27](https://github.com/ohi07/LaTeXuno/issues/27) |

Android, cloud sync and collaboration are optional extensions, not release prerequisites for a dependable free local desktop application. Mobile developers, UI/accessibility contributors, TeX specialists and tablet testers are welcome to claim a small task and submit evidence or a focused PR. Never expose the current trusted-local server to the Internet to access it from a phone.

### Student pilot priorities for contributors

- Test setup and the course starter on each OS; report failures without sharing private coursework ([#27](https://github.com/ohi07/LaTeXuno/issues/27)).
- Validate academic PDF starters, poster dimensions and class dependencies ([#29](https://github.com/ohi07/LaTeXuno/issues/29)).
- Review collaboration/revision and academic workflows through the [open issues](https://github.com/ohi07/LaTeXuno/issues). Claim an unassigned task before starting and keep PRs focused.
- Use the existing [real-TeX CI task #26](https://github.com/ohi07/LaTeXuno/issues/26) to turn reproducible build cases into automated checks.

### Next release gates (v0.6)

- Manual validation of implemented root/engine persistence and safe recovery when the chosen entrypoint disappears ([#5](https://github.com/ohi07/LaTeXuno/issues/5)).
- First-build recovery and output-location checks on Windows, macOS and Linux ([#17](https://github.com/ohi07/LaTeXuno/issues/17)).
- Troubleshooting review ([#6](https://github.com/ohi07/LaTeXuno/issues/6)) and real TeX tests including Bangla conjuncts, vowel signs, numerals and justified line breaks, Arabic shaping and Devanagari ([#8](https://github.com/ohi07/LaTeXuno/issues/8)). Thanks to @easycvbd for proposing the Bangla sample; contributions are welcome.
- Browser keyboard and screen-reader checks, especially citation empty states ([#22](https://github.com/ohi07/LaTeXuno/issues/22)) and dialog labels ([#2](https://github.com/ohi07/LaTeXuno/issues/2)).
- Verify portable packages ([#19](https://github.com/ohi07/LaTeXuno/issues/19)) with documented reproducible results before promoting a release.

### New Year development update (v0.6–v0.8)

- v0.6: local root/engine preferences, explicit missing/ambiguous-root handling, root directives and persistent input labels.
- v0.7: reuse images, paste clipboard image files, table alignment/header options and a keyboard-accessible command picker.
- v0.8: bounded source search with jump-to-line, advisory citation-key diagnostics and snapshot recovery into a separate project.

See [PR #25](https://github.com/ohi07/LaTeXuno/pull/25) for changes and cross-platform CI. Help with [real-TeX CI #26](https://github.com/ohi07/LaTeXuno/issues/26) and [new workflow browser QA #27](https://github.com/ohi07/LaTeXuno/issues/27), or join the [public GitHub Actions discussion #216986](https://github.com/orgs/community/discussions/216986).

Release-ready status is deliberately separate from implementation. Real engine, browser, assistive-technology and platform QA must still be performed. SyncTeX, semantic completion, direct Zotero synchronization, real-time collaboration and hosted compilation are not shipped. Academic starters and review require real-engine/browser QA before a release.

### Recent progress on main

- First-build preflight and output guidance ([#17](https://github.com/ohi07/LaTeXuno/issues/17)), inspired by Daniel Collins ([@uaecheckbalance](https://github.com/uaecheckbalance)) in the community discussion. Real-platform manual validation remains welcome.

- Actionable multilingual Doctor guidance: [#16](https://github.com/ohi07/LaTeXuno/pull/16), thanks to [@Anshieee](https://github.com/Anshieee) and [@easycvbd](https://github.com/easycvbd) for the student-centered feedback. Includes bounded build-snapshot diagnostics, stale-response protection, accessible expandable details and actionable warnings. Windows, macOS and Ubuntu CI passed (53 tests collected per platform; 4 skipped). Real TeX rendering, shaping and browser keyboard QA remain open.

- Optional minimal PDF test: [#10](https://github.com/ohi07/LaTeXuno/pull/10), thanks to @rashed4t4y.
- Citation empty states: [#21](https://github.com/ohi07/LaTeXuno/pull/21), thanks to @jay23606. Manual browser QA remains open.
- Safe figure filename collisions: [#23](https://github.com/ohi07/LaTeXuno/pull/23), thanks to @buchardexme-spec. All three CI platform jobs passed; native webview and large-project performance validation remain open.

These changes are on main, not a new tagged release. The next release remains focused on first-build reliability and real-platform validation, while the v0.7/v0.8 development features receive focused QA.

### Beyond the local editor

- Optional self-hosted collaboration: authenticated project access, isolated compile workers, resource limits, abuse protection, storage quotas, backups, and concurrency/load testing. The current server must **not** be deployed publicly. Capacity (including 100 concurrent users) is unverified and is not a promise.
- Optional local AI assistance only when useful, with user consent and offline core functionality. No mandatory AI service or paid API.
- Keep core local editing, compilation and export free and open source. Hosted infrastructure has real costs; any future hosted offering will be designed separately and will not be required to use the local editor.

Follow [open issues](https://github.com/ohi07/LaTeXuno/issues) and [pull requests](https://github.com/ohi07/LaTeXuno/pulls) for implementation status. Contributions are reviewed for scope, correctness, safety and maintainability.

## Maintainer

Founded and maintained by Abdur Rahman Ohi (GitHub: ohi07).

## License

Apache-2.0. See NOTICE for attribution. Third-party tools retain their own licenses.
