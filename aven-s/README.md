# Aven S 11.5.0

Deterministic Rust command core. JSON rules, persisted counters and aliases,
and a local simulation-only bridge. No device or remote execution.

## Source

```sh
cargo test --locked
cargo run --release --locked -- --state-dir ./test-state --rules rules.json
```

## Commands

```text
/help
durum
yeni oturum
/alias add h /help
/h
version
```

`rules.json` schema 1 maps normalized phrases to fixed commands.
Edit the file and load it again with `--rules rules.json`.
Default state is independent of previous versions at `~/.aven/s-11/state.json`.

## Android ARM64 package

[aven-s-11.5.0-android-aarch64.tar.gz](dist/aven-s-11.5.0-android-aarch64.tar.gz)
contains the native Android API 24+ executable, rules and documentation.
Extract it in the Termux home directory and run `./aven --version` or `./aven`.
The existing Aven installation is not modified.
