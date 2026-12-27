//! Reads command lines, one JSON list a line, and prints what clap makes of
//! each. See interop/compare.py.
use clap::{Arg, ArgAction, Command, value_parser};
use serde_json::json;
use std::io::{BufRead, BufWriter, Write};

fn joined<T: ToString + Clone + Send + Sync + 'static>(m: &clap::ArgMatches, name: &str) -> String {
    let all = m.get_many::<T>(name).unwrap_or_default();
    all.map(|v| v.to_string()).collect::<Vec<_>>().join("|")
}

fn main() {
    let switch = |name: &'static str, letter| Arg::new(name).long(name).short(letter).action(ArgAction::SetTrue);
    let value = |name: &'static str, letter| Arg::new(name).long(name).short(letter);
    let command = Command::new("box")
        .no_binary_name(true)
        .args_override_self(true)
        .arg(switch("all", 'a'))
        .arg(switch("brief", 'b'))
        .arg(value("city", 'c').allow_negative_numbers(true))
        .arg(value("size", 's').value_parser(value_parser!(i64)).allow_negative_numbers(true).default_value("1"))
        .arg(value("ratio", 'r').value_parser(value_parser!(f64)).allow_negative_numbers(true))
        .arg(value("verbose", 'v').action(ArgAction::Count))
        .arg(value("tag", 't').action(ArgAction::Append).allow_negative_numbers(true))
        .arg(
            value("ids", 'i')
                .action(ArgAction::Append)
                .value_parser(value_parser!(i64))
                .value_delimiter(',')
                .allow_negative_numbers(true),
        )
        .arg(Arg::new("words").num_args(0..).allow_negative_numbers(true));

    let mut out = BufWriter::new(std::io::stdout().lock());
    for line in std::io::stdin().lock().lines() {
        let args: Vec<String> = serde_json::from_str(&line.unwrap()).unwrap();
        let answer = match command.clone().try_get_matches_from(args) {
            Err(e) => json!({"error": e.to_string().lines().next()}),
            Ok(m) => json!({
                "all": m.get_flag("all").to_string(),
                "brief": m.get_flag("brief").to_string(),
                "city": m.get_one::<String>("city").cloned().unwrap_or_default(),
                "size": m.get_one::<i64>("size").unwrap().to_string(),
                "ratio": m.get_one::<f64>("ratio").copied().unwrap_or(0.0).to_string(),
                "verbose": m.get_count("verbose").to_string(),
                "tag": joined::<String>(&m, "tag"),
                "ids": joined::<i64>(&m, "ids"),
                "words": joined::<String>(&m, "words"),
            }),
        };
        writeln!(out, "{answer}").unwrap();
    }
}
