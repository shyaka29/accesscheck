# AccessCheck

AccessCheck is a dependency-free command-line scanner for frequent accessibility issues in static HTML. It checks for missing image alternatives, unnamed controls and links, missing document language, heading level jumps, and duplicate IDs.

This is a source-level heuristic tool. It cannot replace testing with assistive technology, keyboard interaction, browser accessibility trees, or a full standards audit.

## Install and use

Requires Python 3.11 or newer.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -e .
accesscheck .\site
accesscheck .\site\index.html --format json --fail-on warning
```

Use `--fail-on error` or `--fail-on warning` to make a pipeline return a nonzero status when findings meet that threshold. By default, findings are informational and the command exits successfully.

Run local checks with `python -m unittest discover -s tests -v`. CI checks Python 3.11 through 3.13 and builds a wheel.

## Roadmap

- Improve label and accessible-name analysis across complex markup
- Add configurable severity and rule suppression
- Add focused fixtures for malformed and nested HTML cases
- Explore an optional browser-backed mode for rendered-page checks

This is an AI-assisted project under active development. Review and understand the code before presenting it as your work.

## License

No license has been selected yet. Ask the maintainer before redistributing or reusing this code.
