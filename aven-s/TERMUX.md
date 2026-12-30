# Aven S 11.5.1 — Termux

The Rust executable starts immediately and reads its JSON rules. There is no
model runtime or corpus in the installation. Simulated bridge only.

```sh
curl -fL https://raw.githubusercontent.com/GeceKusu-TR/Aven/aven-s-11.5.1/aven-s/install-termux.sh -o ~/aven-s-install.sh && . ~/aven-s-install.sh
```

Then type:

```sh
aven
```

Enter `/help`, `durum` or `yeni oturum`. The installer adds a reversible Bash
function without overwriting existing executables. Customized JSON rules, state and older installations are preserved. The previous unmodified default rule file upgrades to 16 rules. Rules live at `~/.aven/s-11/rules.json`.
