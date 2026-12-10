# Aven 6.0 Foundation Specification

## Goal

Aven 6.0 will add three local, testable foundations without replacing the
existing Turkish dialogue and NetOps engine:

1. Device-profile based runtime tuning.
2. A safe module contract for built-in and explicitly registered providers.
3. Shared session history and factual context between terminal and localhost.

## Constraints

- No external LLM, paid API, model download, root, or Magisk integration.
- External plugin manifests remain metadata-only; arbitrary plugin code is not
  imported or executed.
- Existing `/net`, web research, memory, guardrails, and Termux commands keep
  their current behavior.
- All persisted state stays under `~/.aven` and is written atomically or in a
  SQLite transaction.
- Device tuning is a default, not a forced override: explicit constructor
  values and test doubles remain authoritative.

## Device Profile

`aven.device_profile` provides `DeviceProfile` and `DeviceProfileStore`.
The store creates `~/.aven/device_profile.json` on first use and records the
platform, machine, CPU count, performance tier, search result budget, cache
age, and localhost enabled/disabled preference. The tier is deterministic:
`low` for fewer than 4 logical CPUs, `balanced` for 4-7, and `high` for 8+.

Defaults are conservative: low uses 3 search results and a 12-hour cache,
balanced uses 5 and 24 hours, high uses 8 and 48 hours. The localhost flag is
enabled by default and can be toggled from the existing settings menu.

## Module Contract

`aven.module_contract` defines:

- `ModuleRequest(command, args)`;
- `ModuleResult(ok, text, module, action)`;
- `AvenModule` protocol with `name`, `commands`, `providers`, and
  `handle(request)`;
- `ModuleRouter.register()` and `ModuleRouter.dispatch()`.

Only explicitly registered in-process modules run. Unknown commands continue
to use the normal Aven fallback. Plugin JSON files may advertise `commands`
and `providers`, but discovery still returns metadata and never imports a
module entrypoint.

## Shared Session

`MemoryStore` persists a single session snapshot containing the last factual
topic and source documents. `AvenApp.sync_shared_session()` reloads recent
turns and that snapshot before handling a message; the localhost status
endpoint also syncs before reading status. Therefore separately running
terminal and localhost processes see the same recent history and factual
topic through the existing shared SQLite file.

Clearing the conversation clears the shared snapshot as well.
