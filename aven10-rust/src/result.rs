use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct RouteResult {
    pub ok: bool,
    pub source: String,
    pub action: String,
    pub payload: Value,
}

impl RouteResult {
    pub fn new(ok: bool, source: &str, action: &str, payload: Value) -> Self {
        Self { ok, source: source.into(), action: action.into(), payload }
    }

    pub fn err(source: &str, action: &str, code: &str) -> Self {
        Self::new(false, source, action, json!({"code": code}))
    }

    pub fn output(&self) -> Value {
        if self.source == "aven_bridge" {
            json!({
                "source": self.source,
                "ok": self.ok,
                "code": self.payload["code"],
                "target": self.payload["target"],
                "status": self.payload["status"]
            })
        } else {
            json!(self)
        }
    }
}
