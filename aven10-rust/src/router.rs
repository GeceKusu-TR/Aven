use std::collections::BTreeMap;
use crate::{bridge::{self, ServiceState}, commands, result::RouteResult, rules::{Rules, normalize},
            state::{State, StateStore}};

pub type Hook = fn() -> RouteResult;

pub struct Router {
    store: StateStore,
    state: State,
    rules: Rules,
    service: ServiceState,
    hooks: BTreeMap<String, Hook>,
}

impl Router {
    pub fn new(store: StateStore, rules: Rules, service: ServiceState) -> Result<Self, &'static str> {
        let state = store.load()?;
        Ok(Self { store, state, rules, service, hooks: BTreeMap::new() })
    }

    pub fn register(&mut self, key: &str, handler: Hook) -> Result<(), &'static str> {
        let key = normalize(key);
        if key.is_empty() || key.starts_with('/') || self.rules.lookup(&key).is_some() ||
            self.hooks.contains_key(&key) {
            return Err("ERR_PLUGIN_REGISTRATION");
        }
        self.hooks.insert(key, handler);
        Ok(())
    }

    fn dispatch(&self, text: &str, state: &mut State) -> RouteResult {
        if text.starts_with('/') {
            let words: Vec<&str> = text.split_whitespace().collect();
            let first = words[0];
            let cmd = state.aliases.get(&first[1..]).cloned().unwrap_or_else(|| first.into());
            return commands::dispatch(&cmd, &words[1..], state, self.service);
        }
        if let Some(cmd) = self.rules.lookup(text) {
            let mut result = commands::dispatch(cmd, &[], state, self.service);
            result.source = "rule".into();
            return result;
        }
        if let Some(hook) = self.hooks.get(&normalize(text)) {
            let mut result = hook();
            result.source = "plugin".into();
            return result;
        }
        RouteResult::err("router", "error", "ERR_UNKNOWN_CMD")
    }

    pub fn route(&mut self, raw: &str) -> RouteResult {
        let mut next = self.state.clone();
        next.requests = match next.requests.checked_add(1) {
            Some(value) => value,
            None => return RouteResult::err("state", "error", "ERR_COUNTER_LIMIT"),
        };
        let result = self.dispatch(raw.trim(), &mut next);
        if let Err(code) = self.store.save(&next) {
            if result.source == "aven_bridge" {
                let target = if result.action == "exec" { "pc" } else { "shizuku" };
                return bridge::reply(false, &result.action, code, target, "error");
            }
            return RouteResult::err("state", "error", code);
        }
        self.state = next;
        result
    }
}
