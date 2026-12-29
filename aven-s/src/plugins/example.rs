use serde_json::json;
use crate::{result::RouteResult, router::Router};

fn version() -> RouteResult {
    RouteResult::new(true, "plugin", "version", json!({"version":env!("CARGO_PKG_VERSION"),"edition":"S"}))
}

pub fn register(router: &mut Router) -> Result<(), &'static str> {
    router.register("version", version)
}
