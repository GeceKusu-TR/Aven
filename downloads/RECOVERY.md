# Aven Recovery Bundles

`.avn` files are local, data-only Aven Core recovery archives. They are not
Magisk modules and they do not execute install scripts.

Install on Termux:

```sh
aven .recovery
aven .recovery --latest
aven core install https://github.com/GeceKusu-TR/Aven/releases/download/v9.0.0/aven-9.0-fast.avn
```

Every archive is checked for an allowlisted path and SHA-256 digest. A local
backup is created before files are replaced. Recovery never pushes to GitHub.
The SHA-256 check verifies archive integrity; it is not a cryptographic
signature.
