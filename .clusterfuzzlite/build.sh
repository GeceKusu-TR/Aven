#!/bin/bash -eu

export PYTHONPATH="$SRC"

for fuzzer in "$SRC"/fuzz/*_fuzzer.py; do
    [[ -f "$fuzzer" ]] || continue
    fuzzer_name="$(basename "$fuzzer" .py)"
    package_name="${fuzzer_name}.pkg"
    pyinstaller --distpath "$OUT" --onefile --name "$package_name" "$fuzzer"

    cat > "$OUT/$fuzzer_name" <<EOF
#!/bin/sh
# LLVMFuzzerTestOneInput for fuzzer detection.
this_dir=\$(dirname "\$0")
LD_PRELOAD="\$this_dir/sanitizer_with_fuzzer.so" \
ASAN_OPTIONS="\${ASAN_OPTIONS:-}:symbolize=1:external_symbolizer_path=\$this_dir/llvm-symbolizer:detect_leaks=0" \
    "\$this_dir/$package_name" "\$@"
EOF
    chmod +x "$OUT/$fuzzer_name"
done
