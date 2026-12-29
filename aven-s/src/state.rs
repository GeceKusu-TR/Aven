use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};

pub const COMMANDS: &[&str] = &["/help", "/status", "/new", "/alias", "/shizuku", "/exec"];

#[derive(Clone, Debug, Default, Eq, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Queue {
    pub pending: u64,
    pub completed: u64,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct State {
    pub schema: u32,
    pub session: u64,
    pub requests: u64,
    pub aliases: BTreeMap<String, String>,
    pub queue: Queue,
}

impl Default for State {
    fn default() -> Self {
        Self { schema: 1, session: 1, requests: 0, aliases: BTreeMap::new(), queue: Queue::default() }
    }
}

pub fn valid_alias(name: &str, target: &str) -> bool {
    let bytes = name.as_bytes();
    !bytes.is_empty() && bytes.len() <= 32 && bytes[0].is_ascii_lowercase()
        && bytes.iter().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || *b == b'_' || *b == b'-')
        && !COMMANDS.iter().any(|cmd| cmd.strip_prefix('/') == Some(name))
        && target != "/alias" && COMMANDS.contains(&target)
}

impl State {
    pub fn validate(&self) -> Result<(), &'static str> {
        if self.schema != 1 || self.session == 0 ||
            self.aliases.iter().any(|(name, cmd)| !valid_alias(name, cmd)) {
            return Err("ERR_STATE_SCHEMA");
        }
        Ok(())
    }
}

pub struct StateStore { path: PathBuf }

impl StateStore {
    pub fn new(directory: impl AsRef<Path>) -> Self {
        Self { path: directory.as_ref().join("state.json") }
    }
    pub fn load(&self) -> Result<State, &'static str> {
        let state: State = match fs::read(&self.path) {
            Ok(bytes) => serde_json::from_slice(&bytes).map_err(|_| "ERR_STATE_SCHEMA")?,
            Err(e) if e.kind() == io::ErrorKind::NotFound => State::default(),
            Err(_) => return Err("ERR_STATE_IO"),
        };
        state.validate()?;
        Ok(state)
    }
    pub fn save(&self, state: &State) -> Result<(), &'static str> {
        state.validate()?;
        let directory = self.path.parent().ok_or("ERR_STATE_IO")?;
        fs::create_dir_all(directory).map_err(|_| "ERR_STATE_IO")?;
        let bytes = serde_json::to_vec(state).map_err(|_| "ERR_STATE_SCHEMA")?;
        let temporary = directory.join(format!(".state-{}.tmp", std::process::id()));
        let mut file = OpenOptions::new().write(true).create_new(true).open(&temporary)
            .map_err(|_| "ERR_STATE_IO")?;
        let result = (|| -> io::Result<()> {
            file.write_all(&bytes)?;
            file.write_all(b"\n")?;
            file.sync_all()?;
            drop(file);
            fs::rename(&temporary, &self.path)?;
            Ok(())
        })();
        if result.is_err() {
            let _ = fs::remove_file(&temporary);
            return Err("ERR_STATE_IO");
        }
        Ok(())
    }
}
