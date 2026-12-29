use serde_json::json;
use crate::{result::RouteResult, state::State};

// Simulation-only interface. There is no device or PC connector.
#[derive(Clone, Copy, Debug, Default)]
pub enum ServiceState {
    #[default]
    Offline,
    NoPermission,
    Simulated,
}

pub fn reply(ok: bool, action: &str, code: &str, target: &str, status: &str) -> RouteResult {
    RouteResult::new(ok, "aven_bridge", action, json!({
        "ok": ok, "code": code, "target": target, "status": status
    }))
}

pub fn shizuku(args: &[&str], service: ServiceState) -> RouteResult {
    if !matches!(args, ["pm","list","packages"] | ["pm","clear"] |
        ["dumpsys","battery"] | ["cmd","package"]) {
        return reply(false, "shizuku", "ERR_CMD_BLOCKED", "shizuku", "blocked");
    }
    match service {
        ServiceState::Offline => reply(false, "shizuku", "ERR_SHIZUKU_OFFLINE", "shizuku", "offline"),
        ServiceState::NoPermission => reply(false, "shizuku", "ERR_SHIZUKU_PERM", "shizuku", "denied"),
        ServiceState::Simulated => reply(true, "shizuku", "OK_SIMULATED", "shizuku", "simulated"),
    }
}

pub fn execute(args: &[&str], state: &mut State) -> RouteResult {
    let status = match args {
        ["run"] => match state.queue.pending.checked_add(1) {
            Some(value) => { state.queue.pending = value; "queued" },
            None => return reply(false, "exec", "ERR_COUNTER_LIMIT", "pc", "error"),
        },
        ["sync"] => match state.queue.completed.checked_add(state.queue.pending) {
            Some(value) => {
                state.queue.completed = value;
                state.queue.pending = 0;
                "simulated"
            },
            None => return reply(false, "exec", "ERR_COUNTER_LIMIT", "pc", "error"),
        },
        ["status"] => if state.queue.pending > 0 { "queued" } else { "idle" },
        _ => return reply(false, "exec", "ERR_CMD_BLOCKED", "pc", "blocked"),
    };
    reply(true, "exec", "OK_SIMULATED", "pc", status)
}
