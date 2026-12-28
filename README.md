# cli

Command-line programs for [BinX](https://github.com/binx-lang/compiler): commands, options, help, clear errors, completion with the Tab key and man pages. You write a type; the package makes the rest, as Go's cobra and Rust's clap do.

```sh
binx add github.com/binx-packages/cli
binx allow cli
```

`binx allow cli` lets it read environment variables (`NO_COLOR`, `COLUMNS`, and those your options name). It needs nothing else: no files, no network, no C code. It also runs in the strictest sandbox.

```
import cli.{Argument, Command, Option}

#[Command(name: "orders list", about: "Lists the orders")]
type ListOrders {
  #[Option(short: "c", help: "Only the orders of this city")]
  city: String = "Montreal"

  #[Option(short: "n", help: "How many at most", min: 1, max: 100)]
  limit: Int = 10

  fn handle(self) -> ! {
    cli.line("{self.limit} orders of {self.city}")
  }
}

#[Command(name: "orders show", about: "Shows one order")]
type ShowOrder {
  #[Argument(help: "The order's number")]
  id: Int

  fn handle(self) -> ! {
    cli.line("order {self.id}")
  }
}

fn main() {
  cli.app("shop")
    .version("1.0.0")
    .add(ListOrders.command())
    .add(ShowOrder.command())
    .run()
}
```

```console
$ shop orders list --city Laval -n 5
5 orders of Laval
$ shop orders list --help
Lists the orders

Usage: shop orders list [options]

Options:
  -c, --city <city>     Only the orders of this city [default: Montreal]
  -n, --limit <number>  How many at most [default: 10]

Options for every command:
  -h, --help            Shows this help
$ shop orders list --limt 5
error: there's no option --limt

  shop orders list --limt ...
                   ^^^^^^

help: did you mean --limit?
help: `shop orders list --help` lists the options
$ shop orders show abc
error: <id> takes a whole number, not "abc"

  shop orders show abc
                   ^^^

help: `shop orders show --help` lists the options
```

If you know Laravel: a command is a class of `app/Console/Commands`, `handle` is `handle`, and the fields take the place of `$signature`. The values arrive with their type, and a field's name with a typing mistake is an error when you build, not when somebody runs it.

A longer example is in [examples/shop.bx](examples/shop.bx).

## Contents

- [Commands](#commands)
- [Options and arguments](#options-and-arguments)
- [Every setting of an option](#every-setting-of-an-option)
- [Options that several commands share](#options-that-several-commands-share)
- [Asking for what's missing](#asking-for-whats-missing)
- [Rules between options](#rules-between-options)
- [Inside a command](#inside-a-command)
- [Exit codes](#exit-codes)
- [Before and after](#before-and-after)
- [Commands without a type](#commands-without-a-type)
- [The program's settings](#the-programs-settings)
- [Testing](#testing)
- [Completion with the Tab key](#completion-with-the-tab-key)
- [Man pages and Markdown](#man-pages-and-markdown)
- [Other languages](#other-languages)
- [Compared with Go and Rust](#compared-with-go-and-rust)
- [Speed](#speed)
- [Limits](#limits)
- [How it's tested](#how-its-tested)
- [License](#license)

## Commands

`#[Command]` above a type makes it a command, and `Type.command()` gives it to the program. The name is the whole path: `"orders list"` is `list` inside `orders`. You don't have to declare `orders`; `App.group("orders", "Works with the orders")` gives it a line of help.

Without a `name`, it's the type's: `SendInvoices` is `send-invoices`. A type without `handle` only holds other commands (and options for them), and shows its help.

| Setting of `#[Command]` | |
|---|---|
| `name` | the whole path, `"orders list"` |
| `about`, `details` | one line for the lists; more text for `--help` and the man page |
| `examples` | `["shop orders list --city Laval  # only Laval"]`: what follows ` # ` is a note |
| `aliases` | other names for its last word: `["ls"]` |
| `heading` | the title it goes under in the list of commands |
| `usage` | your own words after `Usage: shop orders list` |
| `hidden` | works, and isn't in help or completion |
| `deprecated` | works, and says on the error output what to use instead |
| `confirm` | a question before it runs ([below](#asking-for-whats-missing)) |
| `raw` | everything after its name goes to the last argument as it is, options included |
| `at_most_one`, `at_least_one`, `together` | [rules between options](#rules-between-options) |

A program that does one thing has no command's name: `cli.app("copy").main(Copy.command())`.

## Options and arguments

Each field is an option. `dry_run: Bool` is `--dry-run`. `#[Argument]` makes a field an argument, a value without a name; arguments go in the order of the fields.

| The field | What people type |
|---|---|
| `city: String = "Laval"` | `--city Quebec`, `--city=Quebec`; Laval when it's left out |
| `city: String` | the same, and it must be there |
| `city: String?` | the same, and it's `none` when it's left out |
| `limit: Int`, `ratio: Float`, `price: Decimal` | `--limit 10`, `--ratio 0.5`, `--price 19.90` |
| `json: Bool` | `--json`; also `--json=false` |
| `color: Bool = true` | `--no-color` |
| `day: time.Time` | `--day 2026-12-17`, `--day 2026-12-17T09:30:00-05:00` |
| `wait: time.Duration` | `--wait 1h30m`, `--wait 90s`; units `ns us ms s m h d w` |
| `tags: List[String]` | `--tags new --tags rush` |
| `labels: Map[String, String]` | `--labels city=Laval --labels floor=2` |

A `List` or `Map` holds any of these kinds. Short names go together: with `short: "a"`, `"b"` and `"c"`, people can type `-abc Laval`, `-abcLaval` or `-abc=Laval`. After `--`, everything is an argument. A word such as `-5` is a number, not an option.

```
import cli.{Argument, Command, Option}
import time

#[Command]
type Ship {
  #[Argument(help: "The orders to ship", min_items: 1)]
  ids: List[Int]

  #[Option(short: "v", count: true)]
  verbose: Int

  #[Option(kind: "size")]
  max_weight: Int = 0

  labels: Map[String, String]
  express: Bool = true
  wait: time.Duration = time.Duration(0)

  fn handle(self) -> ! {
    cli.line("{self.ids.len()} orders, {self.labels["floor"] ?? "?"}, {self.express}, {self.wait.text()}")
    cli.line("{self.verbose} {self.max_weight}")
  }
}

fn main() {
  cli.app("ship").main(Ship.command()).run()
}
```

```console
$ ship 17 18 -vv --labels floor=2 --no-express --wait 1h30m --max-weight 2KiB
2 orders, 2, false, 1h30m0s
2 2048
```

## Every setting of an option

`#[Option(...)]` and `#[Argument(...)]` go above the field. All of them are optional.

| For both | |
|---|---|
| `help`, `details` | one line; more text for `--help` |
| `value` | the word that stands for the value in help: `"path"` shows `<path>` |
| `env` | the environment variable that gives it when it isn't typed |
| `choices` | the values it takes: `["csv", "json"]`; `any_case: true` takes `CSV` too, and gives `csv` |
| `min`, `max` | the range of a number |
| `min_items`, `max_items` | how many values a `List` takes |
| `required` | must be there, though the field has a default |
| `ask` | the question when it's missing |
| `from_input` | `-` is what comes on the input: `git log \| shop note -` |
| `kind` | `"file"` or `"folder"` (for completion, with `extensions: ["csv"]`), or `"size"`: an `Int` of bytes written `10MB` or `2KiB`. Your editor lists them, and any other word doesn't compile |
| `secret` | never shown: not in errors, nor its default in help |
| `hide_default`, `hidden` | leaves the default, or all of it, out of help |

| For options | |
|---|---|
| `short`, `name`, `aliases` | `"c"`; another long name than the field's; more names, long or of one letter |
| `heading` | the title it goes under in help |
| `count` | `-vvv` is 3 |
| `negate` | `--no-cache` too, for a switch that is off by default |
| `when_alone` | the value of `--color` with nothing after it; then `--color=never` needs its `=` |
| `take` | how many words follow it: `take: 2` for `--point 3 4`, 0 for all until the next option |
| `separator` | `","` takes `--ids 1,2,3` |
| `dash_values` | its value may start with a dash: `--args --fast` |
| `last_wins` | the last one counts; otherwise typing it twice is an error |
| `needs`, `excludes`, `required_if`, `required_unless` | [rules](#rules-between-options) |
| `deprecated` | works, and warns: `"use --format"` |
| `everywhere` | for the commands below this one too |

| For arguments | |
|---|---|
| `rest` | takes everything from its first word on, options included: `run <command>...` |
| `last` | takes only what comes after `--` |

A file named `-` is often the input. The package doesn't open files, so that stays with you: `self.file == "-" ? io.read_all() : fs.read(self.file)`.

## Options that several commands share

`#[Options]` above a type makes a set. `App.options` gives it to every command; `#[Include]` puts it in one command, as a field. `Type.given()` reads the values from anywhere in the program.

```
import cli.{Command, Include, Options, Option}

#[Options]
type Everywhere {
  #[Option(short: "v", count: true, help: "Says more")]
  verbose: Int = 0
}

#[Options]
type Page {
  page: Int = 1
  per_page: Int = 20
}

#[Command(name: "list")]
type ListOrders {
  #[Include]
  shown: Page

  fn handle(self) -> ! {
    cli.line("page {self.shown.page}, {self.shown.per_page} a page, verbose {Everywhere.given().verbose}")
  }
}

fn main() {
  cli.app("shop").options(Everywhere.options()).add(ListOrders.command()).run()
}
```

```console
$ shop list --page 2 -vv
page 2, 20 a page, verbose 2
```

Every field of such a type needs a default, or to be optional.

## Asking for what's missing

With `ask`, a value that's missing is a question, when somebody is there to answer. In a script it's the usual error. What's typed for a `secret` isn't shown. A wrong answer is asked again, 3 times in all. A `List` is answered in one line: `17, 18`.

`confirm` is a question before a command that can't be undone. `:id` in it is the value of the field `id`. The command gets the option `--yes` (`-y`), which answers it. Without it, a script stops with an error instead of going on.

```
import cli.{Argument, Command}

#[Command(name: "cancel", about: "Cancels one order", confirm: "Cancel order :id?")]
type CancelOrder {
  #[Argument(ask: "Which order?")]
  id: Int

  fn handle(self) -> ! {
    cli.info("order {self.id} is cancelled")
  }
}

fn main() {
  cli.app("shop").add(CancelOrder.command()).run()
}
```

```console
$ shop cancel 17
error: shop cancel asks before it goes on, and nobody can answer here
help: to go on without the question, add --yes
$ shop cancel 17 --yes
order 17 is cancelled
```

On a terminal:

```text
$ shop cancel
Which order? 17
Cancel order 17? [y/N] n
stopped: nothing was done
```

Questions go to the error output, so `shop ... > file` keeps them out of the file. Menus, tables and progress bars aren't in this package.

## Rules between options

| | |
|---|---|
| `needs: ["key"]` | with this one, `--key` must be there too |
| `excludes: ["json"]` | this one and `--json` don't go together; `["*"]`: it goes alone |
| `required_if: ["format=csv", "all"]` | must be there when `--format` is csv, or when `--all` is typed |
| `required_unless: ["all"]` | must be there, unless `--all` is |
| `at_most_one: ["json csv"]` on the command | one of them, or none |
| `at_least_one: ["id email"]` on the command | one of them, or more |
| `together: ["user password"]` on the command | all of them, or none |

They name fields. A rule that names a field that isn't there is found by the program's first [test](#testing).

## Inside a command

| | |
|---|---|
| `cli.line(text)`, `cli.info(text)` | a line on the output; in green |
| `cli.warn(text)`, `cli.alert(text)` | a line on the error output, in yellow; in red |
| `cli.exit(3)` | ends the command with this exit code |
| `cli.stop("the shop is closed", 4)` | ends it with an error and this exit code |
| `cli.refuse("city", "there's no shop in Laval")` | refuses a value, with the arrow under it, as for any wrong one |
| `cli.source("city")` | where the value came from: `"typed"`, `"asked"`, `"environment"`, `"default"` or `""` |

`print` works too, but a test can't read what it writes.

## Exit codes

0 when all went well, 2 for a wrong command line. A command that fails ends with BinX's own codes: `NotFound` 66, `Invalid` 65, `Unauthorized` and `Forbidden` 77, `Conflict` 75, `Unavailable` 69, any other 1. A question answered with no is 1. `App.exit_code(cli.IsNotFound, 4)` changes one; `cli.WrongUsage` is the wrong command line's and `cli.SaidNo` the question's.

## Before and after

`App.before(fn(call) ...)` runs before every command, and `App.after(fn(call, code) ...)` after it, also when it failed. `Cmd.before` and `Cmd.after` do it for one command and those below it. A failure in `before` stops there. `call` has `command` (its name; `""` for a program without commands), `args` and `values`.

```
import cli.{Command}

#[Command]
type Hello {
  fn handle(self) -> ! {
    cli.line("hello")
  }
}

fn main() {
  cli.app("shop")
    .before(fn(call) => cli.line("before {call.command}"))
    .after(fn(call, code) => cli.line("after {call.command}: {code}"))
    .add(Hello.command())
    .run()
}
```

```console
$ shop hello
before hello
hello
after hello: 0
```

## Commands without a type

For a command whose options you only know while the program runs. Everything a type can say is a function or a field here too.

```
import cli

fn main() {
  cli.app("tool").add(
    cli.command("ping")
      .about("Says pong")
      .option(cli.option("times").short_name("t").int().default("1").between(1, 5))
      .argument(cli.argument("who").must())
      .run(fn(v) => cli.line("pong {v.text("who") ?? ""} ".repeat(v.int("times") ?? 1).trim())),
  ).run()
}
```

```console
$ tool ping Laval -t 2
pong Laval pong Laval
```

- **`cli.option(name)` and `cli.argument(name)`**: `help`, `short_name`, `alias`, `int`, `float`, `decimal`, `time`, `duration`, `bool`, `counted`, `list`, `default`, `from_env`, `must`, `asking`, `one_of`, `between`. The other settings are fields: `var o = cli.option("tags").list()`, then `o.separator = ","`.
- **`cli.command(name)`**: `about`, `more`, `example`, `alias`, `under`, `hide`, `deprecate`, `option`, `argument`, `options`, `run`, `before`, `after`, `ask_first`, `complete`. They work on `Type.command()` too.
- **`v`, the values**: `text`, `int`, `float`, `decimal` (each `none` when it isn't there), `on`, `list`, `source`.

## The program's settings

`cli.app("shop")` and then:

| | |
|---|---|
| `version("1.0.0")` | `--version` and `-V`; without it there's no such option |
| `about(text)`, `more(text)`, `example(line)` | for the program's own help |
| `add(command)`, `commands(list)`, `group(name, about)`, `main(command)` | what it does |
| `options(list)` | options of every command |
| `before(step)`, `after(step)` | [hooks](#before-and-after) |
| `otherwise(fn(args) ...)` | gets a command the program doesn't know, to look for a plugin |
| `header(text)`, `footer(text)` | above and below the program's help |
| `show_all()`, `sorted()` | lists `orders list` beside `orders`; lists commands by name |
| `colors(cli.Auto)` | `cli.Auto`, `cli.Always` or `cli.Never` |
| `style(cli.Style(heading: "1"))` | the colors, as terminal codes: `heading`, `name`, `value`, `note`, `error`, `warning`, `info` |
| `width(n)`, `max_width(n)` | exactly this many columns; at most this many (100; 0 for no limit) |
| `words(map)` | [other words](#other-languages) |
| `env_prefix("SHOP_")` | every option reads a variable: `--dry-run` reads `SHOP_DRY_RUN` |
| `env(map)` | variables that count before the real ones, for tests |
| `allow_abbreviations()` | `--li 5` for `--limit 5` and `ord` for `orders`, when only one fits |
| `last_one_wins()` | an option typed twice isn't an error |
| `guesses(n)` | how many letters may differ for "did you mean" (by the word's length; 0 for none) |
| `ask(when)`, `ask_times(n)` | `cli.Auto` (when somebody can answer), `cli.Always` or `cli.Never`; how often in all (3) |
| `yes_option("force", "f")` | another name for `--yes` |
| `max_input(bytes)` | the most that `from_input` reads (10,000,000) |
| `longest_quote(n)` | how much of a wrong word an error repeats (60 letters) |
| `exit_code(cli.IsNotFound, code)` | [exit codes](#exit-codes) |
| `dated("2026-12-27")` | the date on the man pages |
| `completion_command(name)`, `without_help_command()` | another name for `completion` (`""` for none); no `help` command |

Help is as wide as the terminal, or as the variable `COLUMNS` says. Colors show on a terminal, never with `NO_COLOR` or `TERM=dumb`, and always with `FORCE_COLOR` or `CLICOLOR_FORCE`.

`run()` reads the program's arguments and ends it when the exit code isn't 0. `call(args)` runs one command line and gives the exit code.

## Testing

`App.test` runs a command line without starting the program:

```
import cli.{Command}

#[Command]
type Hello {
  name: String = "Laval"

  fn handle(self) -> ! {
    cli.line("hello {self.name}")
  }
}

fn app() -> cli.App {
  cli.app("shop").add(Hello.command())
}

fn test_hello() {
  let r = app().test("hello --name 'Quebec City'")
  assert_eq(r.output, "hello Quebec City\n")
  assert_eq(r.errors, "")
  assert_eq(r.code, 0)
}
```

- `test_args(list)` takes the arguments one by one.
- `env({"SHOP_LIMIT": "5"})` gives it variables, and `answers(["17", "yes"])` answers its questions.
- `test` also checks the program itself, and stops on a mistake: two options with one name, a rule about a field that isn't there, a default that isn't one of the choices. `problems()` gives the list.

## Completion with the Tab key

Every program has a `completion` command, whose help says where its line goes:

```sh
echo 'eval "$(shop completion zsh)"' >> ~/.zshrc
echo 'eval "$(shop completion bash)"' >> ~/.bashrc
shop completion fish > ~/.config/fish/completions/shop.fish
```

It completes commands, options, choices, files and folders. For other values, give a function; what follows a tab is a description:

```text
ShowOrder.command().complete("id", fn(typed) => ["17\tMontreal", "18\tLaval"])
```

The shell asks the program itself, so the answers are always those of the version that's installed.

## Man pages and Markdown

`app.man("orders list")` gives one page, and `man_pages()` all of them by file name (`shop-orders-list.1`). `markdown()` is the whole program in one text, `markdown_pages()` one text for each command. `help_of("orders list")` is the help as text. Write them to files from a small program of your own.

## Other languages

`cli.app("shop").words(cli.french())` puts every text of the package in French. `words({"Commands": "What it does"})` changes one. The keys are the English texts, in [languages/words.bx](languages/words.bx).

## Compared with Go and Rust

| | cli | cobra and pflag | clap |
|---|---|---|---|
| Declared as | a type | values and functions | a type, or values |
| `--limt` typed for `--limit` | says so and asks "did you mean" | says so | says so and asks "did you mean" |
| Shows where the mistake is, with an arrow | yes | no | no |
| Choices, ranges | yes | write your own | yes |
| Rules between options | needs, excludes, required if and unless, groups | groups | needs, excludes, required if and unless, groups |
| Variables of the environment | yes | with viper | yes |
| Asks for what's missing, asks before it goes on | yes | no | no |
| Testing in the same process | output, errors and exit code | output | the values |
| Completion | bash, zsh, fish | bash, zsh, fish, PowerShell | five shells, in `clap_complete` |
| Man pages | yes | yes | in `clap_mangen` |
| Markdown | yes | yes | another package |

Where the answer differs for the same words:

- **`--city --all`**: pflag takes `--all` as the city. Here, as in clap, it's an error; `--city=--all` works.
- **`-5`**: a number here. pflag reads it as an option, and clap does unless told.
- **`-c=`**: the empty text here and in clap. pflag gives `=`.
- **`--all=true`**: works here and in pflag, not with clap's switches.
- **An option typed twice** is an error here and in clap. In pflag the last one counts.

## Speed

The program of [bench/shop.bx](bench/shop.bx), written the same with cobra 1.10.2 (Go 1.25.4) and clap 4.6 (Rust 1.100). On an Apple M1, best of 3 rounds, taking turns, while the computer was busy with other work. `python3 bench/run.py` measures it again.

|  | BinX cli | Go cobra | Rust clap |
|---|---:|---:|---:|
| make the program, run one line | 18.8 µs | 9.9 µs | 8.9 µs |
| make one page of help | 38.0 µs | 14.1 µs | 17.0 µs |
| the whole program, from the start to its end | 3.64 ms | 3.61 ms | 2.87 ms |
| most memory | 2.6 MB | 4.7 MB | 1.9 MB |
| size of the program | 1.0 MB | 2.4 MB | 0.8 MB |

In the program, this package takes about twice cobra's and clap's time for a command line, and more than twice for a page of help. Both are far below a thousandth of a second. What a person waits for is the whole program, on the third line: there it ties with cobra, and clap is faster.

## Limits

What cobra, pflag or clap have, and this package doesn't:

- **PowerShell, Elvish and Nushell completion.** BinX programs run on Linux and macOS.
- **The fish script hasn't been run in a real fish.** It's written from fish's documentation. The bash and zsh ones have.
- **fish completes any file**, also for an argument with `extensions`.
- **An enum as an option's type.** BinX can't make an enum from text in a package yet. Use `choices`, and a `String`.
- **Your own type as an option's type**, or a function that reads it. Take a `String`, and say what's wrong with `cli.refuse`.
- **pflag's types for IP addresses and bytes in base64 or hexadecimal**, for the same reason.
- **A default that depends on another option.** Look at `cli.source("x") == "default"` in `handle`.
- **Going on after an unknown option** (`ignore_errors`, `UnknownFlags`). A `raw` command takes everything.
- **A program that acts by the name it was started with**, as BusyBox. BinX doesn't tell a program that name.
- **Help made from your own template.** There are `header`, `footer`, `style`, `words` and `usage`.
- **Documentation as YAML or reStructuredText.**

Other limits:

- The value of an option can't be a list of lists.
- A `Time` typed without an hour is midnight in UTC.

## How it's tested

`./test.sh` runs the tests, and every line of the package runs in them. They include 2,000 random command lines, and hostile ones: 300,000 letters in one word, 50,000 words, bytes that aren't text, codes that would move the terminal's cursor.

Four more checks need other programs, and run by hand:

- `python3 interop/compare.py 200000` gives random command lines to this package, pflag and clap, and compares the values. Where one refuses what another takes, the reason must be one of those [above](#compared-with-go-and-rust). The last run of 200,000 lines had no other difference.
- `python3 interop/shells.py` starts bash and zsh, types lines and presses Tab.
- `python3 interop/terminal.py` starts a program in terminals of 50, 90 and 200 columns, looks at its colors, and answers its questions.
- `python3 bench/run.py` measures the speed.

## License

[Apache 2.0](LICENSE).
