# Contributing

The whole tool is `index.html`. To work on it, open the file in a browser, or serve the folder with `python -m http.server` and visit `http://localhost:8000`.

Before you open a pull request:

- Keep the file pure ASCII. Use HTML entities such as `&middot;` and `&mdash;` instead of the characters; CI rejects anything else.
- Run the tests: `pip install pytest` and `python -m pytest -q tests`. They also run in CI.
- Keep credentials out of the page. See SECURITY.md.
