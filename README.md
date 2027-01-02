# .cwt config files for Hearts of Iron IV
Rule files for CWTools - Hearts of Iron IV Edition

CWTools is a static code analysis tool for Paradox games. It shows potential errors in the codebase, provides autofilling, handy tooltips and much more. This repo tells CWTools how to read hoi4 code and how to recognise errors.

## Use the rules in VS Code
The rules ship with [CWTools MD Edition](https://marketplace.visualstudio.com/items?itemName=milleniumdawnmodteam.cwtools-md-edition), the Millennium Dawn fork of the CWTools extension. They are written for its engine and use options the original CWTools extension does not read.

- Get VS Code [here](https://code.visualstudio.com/docs/setup/setup-overview) and install CWTools MD Edition from the Extensions view (CTRL+Shift+X).
- Open your mod folder ("File -> Open Folder"). CWTools starts only when the folder has a `descriptor.mod` at its root.
- Run "Select base game installation" from the command palette (CTRL+Shift+P) and pick your Hearts of Iron IV install. This sets `cwtools.cache.hoi4`. Example: `C:\SteamLibrary\steamapps\common\Hearts of Iron IV`
- Open any event, decision or focus file and wait for the first scan to finish.
- New errors and warnings appear in the "Problems" tab (CTRL+Shift+M). This means the extension works.

Starting with 4.2.3, the extension checks `master` for new rules each time it starts. It keeps its local copy if it cannot connect. You do not need a checkout of this repository.

## Use your own copy of the rules
1. Clone this repository to a folder, e.g. `D:\Git\cwtools-hoi4-config` (or unpack the zip).
2. In VS Code open File, Preferences, Settings. To change one mod only, use the "Workspace" tab.
3. Set `cwtools.rules_folder` to the `Config` folder of the clone, e.g. `D:\Git\cwtools-hoi4-config\Config`.

The change applies without a reload, and edits to the `.cwt` files reload on their own while `cwtools.rules.autoReload` is on. "Reload config rules" in the command palette reloads them by hand.

## Tips
- [Guidance on the `.cwt` file format](https://github.com/cwtools/cwtools/wiki/.cwt-config-file-guidance). The [engine README](https://github.com/MillenniumDawn/cwtools-vscode/blob/main/docs/engine/README.md) lists what this engine adds to it.
- CTRL+Space triggers autocompletion.
- After a Hearts of Iron IV update, run "Regenerate game vanilla cache file" from the command palette.
- "Show Setup Report" in the command palette shows which rules, base game and cache are in use. Start there when the Problems tab looks wrong.
- Without a base game path the checks that need the base game do not run, such as missing sprites (CW500) and misspelled names in lists.

## Changing the rules
CI builds `cwtools` from [cwtools-vscode `main`](https://github.com/MillenniumDawn/cwtools-vscode/tree/main) on each pull request and push to `master`. The pull request summary lists the findings added and removed on Millennium Dawn compared with the base branch. Both scans use the same engine. The log shows the engine and base rules commits.

To run the rule check locally, build the CLI with `cargo build --locked --release -p cwtools_cli` in `cwtools-vscode/engine`. From this repository, run `cwtools rules Config --fail-on warning` with that binary.

### Tests
Run these from the repository root. Pull requests run them too.

- `python3 tests/test_samples.py path/to/cwtools` validates the small mod in `tests/samples/mod`. Correct script there must report nothing, and each mistake must report exactly the codes in the comment on its line, such as `# expect CW263`.
- `python3 tests/test_check_script_documentation.py` lists the effects, triggers, math functions, modifiers and variables that `Config/script_documentation.json` has and the rules lack. It also lists the scopes in which the documentation allows an effect or trigger and the rules do not. After a game update, copy in the new file from the game's `documentation` folder and run this.
- `python3 tests/test_check_game_documentation.py [directory]` compares that JSON with the game's documentation markdown. With no directory it uses Millennium Dawn's `resources/documentation`, then a Hearts of Iron IV install.
- `python3 tests/test_check_modifier_enums.py` checks that the enums at the end of `Config/modifiers.cwt` match its modifiers. Add `--write` to rebuild them.
- `python3 tests/test_check_unused_enums.py` lists enums that no rule uses.
- `python3 tests/test_check_alias_categories.py` lists rules such as `alias_name[a] = alias_match_left[b]`, which check the names of one category and offer those of another in completion.
- `python3 tests/test_check_hover_texts.py` lists effects and triggers without a `###` text, and texts that are written bottom to top. The editor shows the `###` lines above a rule on hover, in the order they have in the file.
- `ruff check .` and `ruff format .` lint and format these scripts.

When you change a rule, add a sample that fails without the change. `tests/samples/vanilla` stands in for the base game. `cwtools` accepts any name of a type that has no instances at all, so if a misspelled name goes unreported, add one instance of that type there.

Give a new type `## unique = yes`, so that a second definition with the same name is reported (CW261). Leave it out when the game merges such definitions, as it does for on actions.

Give a type a `localisation` block when the game builds the key of a text from the name, such as `my_decision_desc`. A rename in the editor then renames the texts too, and the graph view shows the one marked `## primary` instead of the name.

### Merging is releasing
A merge reaches users of 4.2.3 and later on their next start. Versions 4.2.1 and 4.2.2 only get rules updates when the "Rules pins" workflow in [cwtools-vscode](https://github.com/MillenniumDawn/cwtools-vscode) moves their pin.

Before you merge a change to the rules:

- Validate a mod and the base game's own files with the old and new rules, using the same build of `cwtools` and `--vanilla`. CI does not have the base game.
- Check that every released version that follows `master` can read the new rules. CI tests the latest engine, which may already support features that installed versions do not.

## Limitations
- The checks of names that the base game can also define need the base game path. Without it they stay silent.
- Opening the base game itself as a mod reports thousands of problems. This is expected.
