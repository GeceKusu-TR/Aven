use serde_json::json;
use crate::{result::RouteResult, router::Router};

fn version() -> RouteResult {
    RouteResult::new(true, "plugin", "version", json!({"version":"10.0"}))
}

pub fn register(router: &mut Router) -> Result<(), &'static str> {
    router.register("version", version)
}
