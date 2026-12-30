use aven10_core::{bridge::ServiceState, plugins, result::RouteResult, router::Router,
                  rules::{Rules, DEFAULT_RULES}, state::{State, StateStore}};
use serde_json::json;
use std::{fs, path::PathBuf, sync::atomic::{AtomicUsize, Ordering}};

static NEXT: AtomicUsize = AtomicUsize::new(0);
struct Temp(PathBuf);
impl Temp {
    fn new() -> Self {
        Self(std::env::temp_dir().join(format!("aven10-test-{}-{}", std::process::id(), NEXT.fetch_add(1, Ordering::Relaxed))))
    }
    fn router(&self) -> Router {
        Router::new(StateStore::new(&self.0), Rules::from_json(DEFAULT_RULES).unwrap(), ServiceState::Offline).unwrap()
    }
}
impl Drop for Temp {
    fn drop(&mut self) { let _ = fs::remove_dir_all(&self.0); }
}

#[test]
fn help_table() {
    let t = Temp::new();
    let mut r = t.router();
    assert_eq!(r.route("/help").payload["commands"], json!(["/help","/status","/new","/alias","/shizuku","/exec"]));
}
#[test]
fn unknown_inputs() {
    let t = Temp::new();
    let mut r = t.router();
    for value in ["", "selam", "/wrong"] {
        assert_eq!(r.route(value).payload["code"], "ERR_UNKNOWN_CMD");
    }
}
#[test]
fn rules_turkish() {
    let t = Temp::new();
    let mut r = t.router();
    assert_eq!(r.route(" DURUM ").source, "rule");
    assert_eq!(r.route("yeni oturum").payload["session"], 2);
    assert_eq!(r.route("yardım").action, "help");
}
#[test]
fn custom_json_rule() {
    let t = Temp::new();
    let rules = Rules::from_json(r#"{"schema":1,"rules":[{"input":"bilgi","command":"/status"}]}"#).unwrap();
    let mut r = Router::new(StateStore::new(&t.0), rules, ServiceState::Offline).unwrap();
    assert_eq!(r.route("bilgi").action, "status");
    assert!(!r.route("status").ok);
}
#[test]
fn rules_schema() {
    for input in [
        r#"{}"#,
        r#"{"schema":2,"rules":[]}"#,
        r#"{"schema":1,"rules":[{"input":"/status","command":"/help"}]}"#,
        r#"{"schema":1,"rules":[{"input":"a","command":"/other"}]}"#,
        r#"{"schema":1,"rules":[{"input":"A","command":"/help"},{"input":"a","command":"/status"}]}"#,
        r#"{"schema":1,"rules":[],"extra":true}"#,
    ] { assert!(Rules::from_json(input).is_err(), "{input}"); }
}
#[test]
fn persistent_alias_and_session() {
    let t = Temp::new();
    {
        let mut r = t.router();
        assert!(r.route("/alias add h /help").ok);
        assert_eq!(r.route("/new").payload["session"], 2);
    }
    let mut r = t.router();
    assert_eq!(r.route("/h").action, "help");
    let status = r.route("/status");
    assert_eq!(status.payload["requests"], 4);
    assert_eq!(status.payload["session"], 2);
    assert_eq!(status.payload["aliases"], 1);
}
#[test]
fn alias_validation_and_removal() {
    let t = Temp::new();
    let mut r = t.router();
    for input in ["/alias add help /new", "/alias add A /help", "/alias add h /alias", "/alias add h /missing"] {
        assert_eq!(r.route(input).payload["code"],"ERR_INVALID_ALIAS");
    }
    assert!(r.route("/alias add h /status").ok);
    assert!(r.route("/alias remove h").ok);
    assert_eq!(r.route("/h").payload["code"], "ERR_UNKNOWN_CMD");
}
#[test]
fn invalid_args() {
    let t = Temp::new();
    let mut r = t.router();
    assert_eq!(r.route("/help anything").payload["code"], "ERR_INVALID_ARGS");
}
#[test]
fn plugin_priority() {
    let t = Temp::new();
    let mut r = t.router();
    plugins::example::register(&mut r).unwrap();
    assert_eq!(r.route("version").source, "plugin");
    let hook = || RouteResult::err("plugin","test","ERR_TEST");
    assert!(r.register("version", hook).is_err());
    assert!(r.register("status", hook).is_err());
    assert!(r.register("/help", hook).is_err());
}
#[test]
fn state_schema_errors() {
    let t = Temp::new();
    fs::create_dir_all(&t.0).unwrap();
    for value in ["{", r#"{"schema":2,"session":1,"requests":0,"aliases":{},"queue":{"pending":0,"completed":0}}"#] {
        fs::write(t.0.join("state.json"), value).unwrap();
        assert!(matches!(StateStore::new(&t.0).load(), Err("ERR_STATE_SCHEMA")));
        assert_eq!(fs::read_to_string(t.0.join("state.json")).unwrap(), value);
    }
}
#[test]
fn state_counter_limit() {
    let t = Temp::new();
    let mut state = State::default();
    state.requests = u64::MAX;
    StateStore::new(&t.0).save(&state).unwrap();
    assert_eq!(t.router().route("/status").payload["code"],"ERR_COUNTER_LIMIT");
}
#[test]
fn bridge_offline_and_denied() {
    let t = Temp::new();
    assert_eq!(t.router().route("/shizuku dumpsys battery").payload["code"], "ERR_SHIZUKU_OFFLINE");
    let mut r = Router::new(StateStore::new(&t.0), Rules::from_json(DEFAULT_RULES).unwrap(), ServiceState::NoPermission).unwrap();
    assert_eq!(r.route("/shizuku pm list packages").payload["code"], "ERR_SHIZUKU_PERM");
}
#[test]
fn bridge_simulation_only() {
    let t = Temp::new();
    let mut r = Router::new(StateStore::new(&t.0), Rules::from_json(DEFAULT_RULES).unwrap(), ServiceState::Simulated).unwrap();
    let result = r.route("/shizuku dumpsys battery");
    assert_eq!(result.output(), json!({"source":"aven_bridge","ok":true,"code":"OK_SIMULATED","target":"shizuku","status":"simulated"}));
    assert_eq!(r.route("/shizuku unknown").payload["code"], "ERR_CMD_BLOCKED");
}
#[test]
fn bridge_queue_persistence() {
    let t = Temp::new();
    {
        let mut r = t.router();
        assert_eq!(r.route("/exec run").payload["status"],"queued");
        assert_eq!(r.route("/exec run").payload["status"],"queued");
        assert!(!r.route("/exec run example").ok);
    }
    let mut r = t.router();
    assert_eq!(r.route("/exec status").payload["status"],"queued");
    assert_eq!(r.route("/exec sync").payload["status"],"simulated");
    assert_eq!(r.route("/exec status").payload["status"],"idle");
    assert_eq!(StateStore::new(&t.0).load().unwrap().queue.completed, 2);
}
#[test]
fn deterministic_sequence() {
    let a = Temp::new();
    let b = Temp::new();
    let mut r = a.router();
    let mut s = b.router();
    for input in ["/help", "/status", "/alias add h /help", "/h", "yeni oturum", "/exec run", "/exec sync", "unknown"] {
        assert_eq!(r.route(input), s.route(input));
    }
}
#[test]
fn cli_json_lines() {
    use std::io::Write;
    use std::process::{Command, Stdio};
    let t = Temp::new();
    let mut child = Command::new(env!("CARGO_BIN_EXE_aven"))
        .arg("--state-dir").arg(&t.0)
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all(b"/help\ndurum\n/missing\n").unwrap();
    let result = child.wait_with_output().unwrap();
    assert!(result.status.success());
    assert!(result.stderr.is_empty());
    let output = String::from_utf8(result.stdout).unwrap();
    let values: Vec<serde_json::Value> = output.lines().map(|s| serde_json::from_str(s).unwrap()).collect();
    assert_eq!(values.len(), 3);
    assert_eq!(values[0]["action"],"help");
    assert_eq!(values[1]["source"],"rule");
    assert_eq!(values[2]["payload"]["code"],"ERR_UNKNOWN_CMD");
}

#[test]
fn cli_version() {
    let result = std::process::Command::new(env!("CARGO_BIN_EXE_aven")).arg("--version").output().unwrap();
    assert!(result.status.success());
    assert!(result.stderr.is_empty());
    let value: serde_json::Value = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(value, json!({"name":"Aven S","version":"11.5.1"}));
}

#[test]
fn cli_check_read_only() {
    let t = Temp::new();
    let output = std::process::Command::new(env!("CARGO_BIN_EXE_aven"))
        .arg("--state-dir").arg(&t.0).arg("--check").output().unwrap();
    assert!(output.status.success());
    let value: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(value["action"], "ready");
    assert_eq!(value["payload"]["version"], "11.5.1");
    assert_eq!(value["payload"]["rules"], 16);
    assert_eq!(value["payload"]["next"], "/help");
    assert!(!t.0.exists());
}
#[test]
fn cli_ready_before_routing() {
    use std::io::Write;
    use std::process::{Command, Stdio};
    let t = Temp::new();
    let mut child = Command::new(env!("CARGO_BIN_EXE_aven"))
        .arg("--state-dir").arg(&t.0).arg("--ready")
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all("sürüm\n".as_bytes()).unwrap();
    let output = child.wait_with_output().unwrap();
    assert!(output.status.success());
    let text = String::from_utf8(output.stdout).unwrap();
    let values: Vec<serde_json::Value> = text.lines().map(|x| serde_json::from_str(x).unwrap()).collect();
    assert_eq!(values.len(), 2);
    assert_eq!(values[0]["action"], "ready");
    assert_eq!(values[1]["action"], "status");
    assert_eq!(values[1]["payload"]["version"], "11.5.1");
    assert_eq!(values[1]["payload"]["requests"], 1);
}
#[test]
fn cli_invalid_rules_no_ready() {
    let t = Temp::new();
    fs::create_dir_all(&t.0).unwrap();
    let rules = t.0.join("rules.json");
    fs::write(&rules, "{}").unwrap();
    let output = std::process::Command::new(env!("CARGO_BIN_EXE_aven"))
        .arg("--state-dir").arg(&t.0).arg("--rules").arg(rules).arg("--check").output().unwrap();
    assert!(!output.status.success());
    let value: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(value["payload"]["code"], "ERR_RULE_SCHEMA");
    assert!(!t.0.join("state.json").exists());
}
#[test]
fn new_turkish_rules() {
    let t = Temp::new();
    let mut r = t.router();
    assert_eq!(r.route("SÜRÜM").action, "status");
    assert_eq!(r.route("versiyon").action, "status");
    assert_eq!(r.route("komutları göster").action, "help");
    assert_eq!(r.route("oturum aç").action, "new");
}
