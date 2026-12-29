use aven10_core::{bridge::ServiceState, plugins, result::RouteResult, router::Router,
                  rules::{Rules, DEFAULT_RULES}, state::StateStore};
use std::{env, fs, io::{self, BufRead, Write}, path::PathBuf, process};

fn run() -> Result<(), &'static str> {
    if env::args().len() == 2 && env::args().nth(1).as_deref() == Some("--version") {
        println!("{}", serde_json::json!({"name":"Aven S", "version":env!("CARGO_PKG_VERSION")}));
        return Ok(());
    }
    // An independent directory keeps the existing Python state untouched.
    let mut directory = env::var_os("HOME").or_else(|| env::var_os("USERPROFILE")).map(PathBuf::from)
        .ok_or("ERR_STATE_IO")?.join(".aven").join("s-11");
    let mut rules_file: Option<PathBuf> = None;
    let mut args = env::args().skip(1);
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "--state-dir" => directory = args.next().ok_or("ERR_INVALID_ARGS")?.into(),
            "--rules" => rules_file = Some(args.next().ok_or("ERR_INVALID_ARGS")?.into()),
            _ => return Err("ERR_INVALID_ARGS"),
        }
    }
    let rules_text = match rules_file {
        Some(path) => fs::read_to_string(path).map_err(|_| "ERR_RULE_IO")?,
        None => DEFAULT_RULES.to_owned(),
    };
    let mut router = Router::new(StateStore::new(directory), Rules::from_json(&rules_text)?, ServiceState::Offline)?;
    plugins::example::register(&mut router)?;
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let line = line.map_err(|_| "ERR_INPUT_IO")?;
        let result = router.route(&line);
        writeln!(out, "{}", result.output()).map_err(|_| "ERR_OUTPUT_IO")?;
        out.flush().map_err(|_| "ERR_OUTPUT_IO")?;
    }
    Ok(())
}

fn main() {
    if let Err(code) = run() {
        println!("{}", RouteResult::err("router", "error", code).output());
        process::exit(1);
    }
}
