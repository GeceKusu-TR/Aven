use serde::Deserialize;
use std::collections::BTreeMap;

pub const DEFAULT_RULES: &str = include_str!("../rules.json");

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RuleFile { schema: u32, rules: Vec<RuleEntry> }

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct RuleEntry { input: String, command: String }

pub fn normalize(input: &str) -> String {
    input.trim().replace('İ', "i").to_lowercase()
}

#[derive(Clone, Debug)]
pub struct Rules(BTreeMap<String, String>);

impl Rules {
    pub fn from_json(text: &str) -> Result<Self, &'static str> {
        let file: RuleFile = serde_json::from_str(text).map_err(|_| "ERR_RULE_SCHEMA")?;
        if file.schema != 1 { return Err("ERR_RULE_SCHEMA"); }
        let mut map = BTreeMap::new();
        for rule in file.rules {
            let key = normalize(&rule.input);
            if key.is_empty() || key.starts_with('/') ||
                !matches!(rule.command.as_str(), "/help" | "/status" | "/new" | "/alias") ||
                map.insert(key, rule.command).is_some() {
                return Err("ERR_RULE_SCHEMA");
            }
        }
        Ok(Self(map))
    }
    pub fn len(&self) -> usize { self.0.len() }
    pub fn lookup(&self, input: &str) -> Option<&str> {
        self.0.get(&normalize(input)).map(String::as_str)
    }
}
