use serde_json::json;
use crate::{bridge::{self, ServiceState}, result::RouteResult, state::{State, COMMANDS, valid_alias}};

fn done(action: &str, payload: serde_json::Value) -> RouteResult {
    RouteResult::new(true, "command", action, payload)
}

pub fn dispatch(command: &str, args: &[&str], state: &mut State, service: ServiceState) -> RouteResult {
    match (command, args) {
        ("/help", []) => done("help", json!({"commands": COMMANDS})),
        ("/status", []) => done("status", json!({
            "version": env!("CARGO_PKG_VERSION"), "edition": "S",
            "schema": state.schema, "session": state.session, "requests": state.requests,
            "aliases": state.aliases.len(), "queue": state.queue
        })),
        ("/new", []) => match state.session.checked_add(1) {
            Some(value) => { state.session = value; done("new", json!({"session": value})) }
            None => RouteResult::err("command", "new", "ERR_COUNTER_LIMIT"),
        },
        ("/alias", []) | ("/alias", ["list"]) => done("alias", json!({"aliases": state.aliases})),
        ("/alias", ["add", name, target]) => {
            if !valid_alias(name, target) {
                return RouteResult::err("command", "alias", "ERR_INVALID_ALIAS");
            }
            state.aliases.insert((*name).into(), (*target).into());
            done("alias", json!({"aliases": state.aliases}))
        },
        ("/alias", ["remove", name]) => {
            if state.aliases.remove(*name).is_none() {
                return RouteResult::err("command", "alias", "ERR_UNKNOWN_ALIAS");
            }
            done("alias", json!({"aliases": state.aliases}))
        },
        ("/shizuku", _) => bridge::shizuku(args, service),
        ("/exec", _) => bridge::execute(args, state),
        _ if COMMANDS.contains(&command) => RouteResult::err("command", command.trim_start_matches('/'), "ERR_INVALID_ARGS"),
        _ => RouteResult::err("router", "error", "ERR_UNKNOWN_CMD"),
    }
}
