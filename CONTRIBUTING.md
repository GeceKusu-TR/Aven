# Contributing to Aven

## Before opening a change

- Keep NetOps, conversation, memory, and device-control behavior in their
  existing separate layers.
- Add or update tests for behavior changes.
- Never include tokens, private device data, generated APKs, or local databases.
- Report security issues privately using the process in `SECURITY.md`.

## Checks

Install the hash-locked development dependencies and run the test suite:

```sh
python -m pip install --require-hashes -r requirements-dev.txt
python -m pytest -q
```

Pull requests should describe user-visible changes, tests run, and any Android
or Termux-specific assumptions. CI and CodeQL checks run automatically on pull
requests.
