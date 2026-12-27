//! The program of bench/shop.bx, with clap's derive.
use clap::{ArgAction, Args, CommandFactory, Parser, Subcommand, ValueEnum};
use std::time::Instant;

#[derive(Parser)]
#[command(name = "shop", version, about = "Orders of a Montreal café")]
struct Shop {
    /// Says more
    #[arg(short, long, action = ArgAction::Count, global = true)]
    verbose: u8,
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Works with the orders
    #[command(subcommand)]
    Orders(Orders),
    /// Reads orders from a file
    Import {
        /// A CSV file
        file: String,
        /// Only says what it would do
        #[arg(long)]
        dry_run: bool,
    },
}

#[derive(Subcommand)]
enum Orders {
    /// Lists the orders
    #[command(visible_alias = "ls")]
    List(List),
    /// Shows one order
    Show {
        /// The order's number
        id: i64,
    },
}

#[derive(Args)]
struct List {
    /// Only the orders of this city
    #[arg(short, long, default_value = "")]
    city: String,
    /// How many at most
    #[arg(short = 'n', long, default_value_t = 10, value_parser = clap::value_parser!(i64).range(1..=100))]
    limit: i64,
    /// In which state
    #[arg(long, value_enum, default_value_t = State::Open)]
    state: State,
}

#[derive(Clone, Copy, Debug, ValueEnum)]
enum State {
    Open,
    Paid,
    Shipped,
}

fn play(shop: Shop) {
    match shop.command {
        Command::Orders(Orders::List(l)) => {
            if l.limit == 99 {
                println!("{} {:?} {}", l.city, l.state, shop.verbose);
            }
        }
        Command::Orders(Orders::Show { id }) => println!("order {id}"),
        Command::Import { file, dry_run } => println!("{file} {dry_run}"),
    }
}

fn measure(name: &str, times: u128, act: impl Fn()) {
    let start = Instant::now();
    for _ in 0..times {
        act();
    }
    println!("{name} {}", start.elapsed().as_nanos() / times);
}

fn main() {
    if std::env::args().skip(1).ne(["--bench".to_string()]) {
        play(Shop::parse());
        return;
    }
    measure("run", 20000, || {
        play(Shop::parse_from(["shop", "orders", "list", "--city", "Laval", "-n", "20", "--state=paid", "-v"]));
    });
    measure("help", 20000, || {
        let mut shop = Shop::command();
        shop.build();
        let orders = shop.find_subcommand_mut("orders").unwrap();
        let list = orders.find_subcommand_mut("list").unwrap();
        std::hint::black_box(list.render_long_help().to_string());
    });
}
