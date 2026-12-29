# 10.0 Rust preview

```sh
cargo test
cargo run --release -- --state-dir ./test-state --rules rules.json
```

```text
/help
durum
yeni oturum
/alias add h /help
/h
version
```

`rules.json`: schema 1, exact case-normalized phrases mapped to fixed commands.
Changes are loaded at startup. Unknown inputs return `ERR_UNKNOWN_CMD`.
The bridge is local simulation only. No device or remote execution.
State is stored separately from the Python version.
