# Bangla shaping QA fixture

Thanks to [@easycvbd](https://github.com/easycvbd) for the exact fictional paragraph and the visual QA checklist in [issue #8](https://github.com/ohi07/LaTeXuno/issues/8#issuecomment-8273033553). This is a standalone reproducible rendering fixture, not a claim that the existing Doctor coverage probe validates shaping.

## Run on your own machine

Install a complete XeLaTeX or LuaLaTeX distribution and the Noto Serif Bengali and Latin Modern Roman fonts. From this directory:

```sh
xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error bangla-shaping.tex
```

For LuaLaTeX, repeat with `lualatex`. Its fixture explicitly selects HarfBuzz; the XeLaTeX fixture uses the Bengali script option. Save the engine's PDF/log before running the other engine. Alternatively, use the fixture as the main TeX file in a disposable LaTeXuno project and select the corresponding compiler. No personal data or project preamble is required.

## Inspect the PDF

- ক্ষ in ক্ষুদ্র and স্ত্র in স্ত্রী should be composed correctly.
- The pre-base ি in তিনি should appear visually before its consonant; the two-part vowel sign ৌ in পৌঁছান should be positioned around its base.
- All ten Bangla digits should render with the Bangla font; the Latin name and ID intentionally use Latin Modern Roman, without silent fallback of Bangla glyphs.
- In the 65 mm justified column, check that no conjunct is split across a line, that marks do not collide, and that line spacing remains legible.
- Check the log for missing-character warnings independently of successful compilation. For a negative control, make a separate copy and change Noto Serif Bengali to Latin Modern Roman in both branches. Do not change your installed fonts or the original fixture.

## Initial results (1 January 2027)

Linux x86_64, XeTeX 0.999996 (TeX Live 2025/dev/Debian), Noto Serif Bengali regular (fontconfig version 131138), Latin Modern Roman regular (131334). This test environment lacked generated TeX formats and the package search database; the XeLaTeX format was built in a temporary workspace and the installed TeX trees selected explicitly, without modifying system configuration.

- XeLaTeX: one-page PDF produced, zero missing-character warnings. Embedded-font inspection confirmed Noto Serif Bengali and Latin Modern Roman. The targeted words/digits and both paragraphs appeared intact during initial visual inspection; independent native-reader review is welcome.
- Negative control (Latin Modern Roman as Bangla font): PDF produced despite 355 missing-character warnings. A successful build alone is not evidence of correct rendering.
- LuaLaTeX: blocked here because `luaotfload-main` was unavailable; no PDF generated. Test on a complete installation.

### Enlarged visual review

Thanks to [@easycvbd](https://github.com/easycvbd) for pointing out that the full-page thumbnail is too small for visual review in [issue #8](https://github.com/ohi07/LaTeXuno/issues/8#issuecomment-8273237376). The following images are direct 360-dpi cropped renders of the same XeLaTeX PDF, not recreated or retouched text. Open the PNGs at full size to inspect individual marks.

![Enlarged narrow justified paragraph](xe-paragraph-detail.png)

![Enlarged targeted conjuncts, vowel signs and ten Bengali digits](xe-conjunct-detail.png)

[Full-page preview](xe-preview.png). To reproduce these crops with Poppler after building the fixture:

```sh
pdftoppm -f 1 -l 1 -r 360 -x 325 -y 860 -W 1000 -H 470 -png -singlefile bangla-shaping.pdf xe-paragraph-detail
pdftoppm -f 1 -l 1 -r 360 -x 325 -y 1475 -W 970 -H 135 -png -singlefile bangla-shaping.pdf xe-conjunct-detail
```

These coordinates correspond to the original XeLaTeX output; adjust the crop if fonts or layout differ on another installation.

Please report OS, distribution, compiler version, font/version, warnings and a screenshot of the fictional sample in #8. A passing check only covers this fixture and these fonts; Arabic, Devanagari, platform coverage and complete project's shaping remain separate tests.
