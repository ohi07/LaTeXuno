# Compile report checklist

Use this checklist when reporting a LaTeX compile problem or reviewing a compile-related change. It keeps the report focused on the input, settings, and first useful error.

## Document details

- Record the document type and template in use.
- Note whether the source is single-file or split across files.
- List included images, bibliography files, and custom packages.
- Remove private content before sharing a reduced example.

## Compile settings

- Record the compiler and engine used.
- Note the operating system and whether the app was local, portable, or desktop.
- State whether the build started from a clean state.
- Record any timeout, shell escape, or network setting that was changed.

## Error details

- Copy the first error message and the file and line it names.
- Note warnings that appear before the first error.
- State whether a smaller example still fails.
- Attach the smallest source file that reproduces the problem.

## Verification

- Compile the reduced example after the fix.
- Check page count, references, citations, and included images.
- Confirm that generated files are not committed by mistake.
