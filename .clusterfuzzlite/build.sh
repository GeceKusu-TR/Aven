#!/bin/bash -eu

export PYTHONPATH="$SRC"

for fuzzer in "$SRC"/fuzz/*_fuzzer.py; do
    [ -f "$fuzzer" ] || continue
    fuzzer_name="$(basename "$fuzzer" .py)"
    package_name="${fuzzer_name}.pkg"
    pyinstaller --distpath "$OUT" --onefile --name "$package_name" "$fuzzer"

    cat > "$OUT/$fuzzer_name" <<EOF
#!/bin/sh
this_dir=\$(dirname "\$0")
"\$this_dir/$package_name" "\$@"
EOF
    chmod +x "$OUT/$fuzzer_name"
done
