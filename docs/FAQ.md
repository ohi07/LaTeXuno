# Frequently asked questions

## What is LaTeXuno?

LaTeXuno is a Python project with web and desktop entry points for working with LaTeX documents. Start from the README for the current installation and launch instructions for your platform.

## Which entry point should I use?

Use the web entry point when you want to run the app in a browser, and the desktop entry point when you want a local desktop build. The repository root contains `app.py` and `desktop.py`, and `build_desktop.py` is used for desktop builds.

## What should I check first when something does not start?

Confirm that you installed the requirements for the entry point you are using, then run the project doctor checks described in the README. Note your Python version, operating system, the command you ran, and the full error message.

## Does it support more than one language?

The project includes multilingual support code. If text renders in the wrong language or direction, include a small example document, the expected output, and a screenshot or log when you report it.

## How do I report a rendering problem?

Reduce it to the smallest document that still shows the problem. Include the source, the expected result, the actual result, and any compiler or application errors. Remove private document content before posting.

## How can I contribute?

Read `CONTRIBUTING.md`, keep the change focused, and run the relevant tests in `tests/` when your change affects behaviour. Explain how you tested the change in the pull request.
