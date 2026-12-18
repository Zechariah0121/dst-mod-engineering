# DST Mod Engineering

`v2026.12.19.1` is the community edition of DST Mod Engineering, an Agent Skill and engineering knowledge base for Don't Starve Together mod developers. Use it yourself or with an AI coding assistant to locate Lua integration points, understand vanilla behavior, implement features and investigate bugs. [中文](README.md)

This release targets `768513 / Steam build 27462381`, following the Winter's Feast update. When working with an older server, check behavior against that server's actual code. Existing game observations retain their original test conditions. [Release notes (Chinese)](docs/release-20261219.md) · [768513 source assessment](docs/version-768513.md) · [Player-client acceptance](docs/player-latency-acceptance.md)

The knowledge base has **310 registered records: 64 foundation, 13 Native AI, 110 Native Core and 123 mechanism research records**. Default retrieval discovers and reads public knowledge and task guides. Current-source evidence is assessed independently, and one maintenance entry produces correction candidates. See [public reading](docs/public-reader.md), [evidence snapshots](docs/evidence-snapshots.md), and [author maintenance](docs/author-maintenance.md). Detailed technical guides are mainly in Chinese.

The package includes **80 searchable guides**, including a runnable mod that connects custom character, item and equipment skins to the native selection, wardrobe and crafting interfaces, and a practical checklist for multiplayer development. [Mod skins (Chinese)](references/mod-skin-system.md) · [Multiplayer checklist (Chinese)](references/multiplayer-checklist.md)

## Download and setup

Download `dst-mod-engineering.zip` and `SHA256SUMS.txt` from the release page. Verify the checksum and extract the complete directory containing `SKILL.md`. The package includes the Skill, knowledge, scripts, original examples and a read-only MCP server. Public command-line reading and retrieval require Python 3.10+ and work without the game, extra Python dependencies or prepared source caches. [Download v2026.12.19.1](https://github.com/Zechariah0121/dst-mod-engineering/releases/tag/v2026.12.19.1) · [Installation, checksums and troubleshooting](docs/install-and-use.md)

Choose one or combine the following:

| Method | When to use |
|---|---|
| [Agent Skill](docs/install-and-use.md#安装-skill) | Codex, Claude Code, Cursor or GitHub Copilot in a mod project |
| [MCP](docs/install-and-use.md#接入-mcp) | Let your assistant look up knowledge, entries, APIs and guides directly |
| Command line | Search and read yourself, or have a terminal-enabled assistant run the commands |
| [Web chat](references/web-chat.md) | Import the Skill or upload task-specific attachments to a supported web assistant |

Install the complete Skill directory in your agent’s supported location and invoke `dst-mod-engineering` with the task, actual mod directory and game version.

### Your first query

From the extracted `dst-mod-engineering/` directory, run:

```text
python -B -X utf8 run_kb.py status
python -B -X utf8 run_kb.py find "night vision fuel hat"
python -B -X utf8 run_kb.py review EXP-CHAIN-GEAR-001 --pointer /claims/0
python -B -X utf8 run_kb.py review EXP-CRAFT-002-C02
python -B -X utf8 run_kb.py review --api "Deployable:CanDeploy"
```

Try asking your assistant to build a night-vision hat that consumes fuel, activates when equipped, and stops when removed or empty. Ask it to check the vanilla lifecycle and provide multiplayer test steps. Include your own item's prefab and existing code, if available.

To connect MCP, run `python -B -X utf8 run_kb.py mcp-config`, apply the printed launch configuration in your client, then run a task query. When the task specifies a package, compare its `RELEASE-MANIFEST.json` with the connected MCP’s `package_version` and `manifest_sha256`. Run the specified package directly if those fields are missing or differ.

To check actual game behavior, read the target game's or server's `scripts.zip` with the bundled source tool. Use `prepare_sources.py` for authorized source-evidence maintenance or when a chosen source-verified feature requires it. The full legacy source service also requires SQLite FTS5. [Installation](docs/install-and-use.md) · [Source maintenance](docs/source-compatibility.md)

## Knowledge and evidence

Use `run_kb.py find` to locate records and `run_kb.py review ID` to read them. For another page, pass the returned cursor, byte budget, and any nonempty pointer to `review ID`. With file access alone, use the catalog’s file and pointer for registered records or open guides from the Skill topic table and case index. Default `auto` serves public knowledge without prepared source. Explicit `catalog` retains the two-tool compatibility protocol, and `full` requires complete prepared source. [Public reading](docs/public-reader.md)

Read Scope, claim type, version, corrections and admission together. Native AI Coding uses its ten-field projection and at most five records per task. Core retains Coding HOLD; mechanism research remains research/restricted/hold ; default public reading uses Reviewer access. A declaration or search hit is navigation; read the relevant contract and evidence before using it. Private context marked `UNK` remains unknown. Exact parameters, budgets and identity rules are in [retrieval](references/kb-retrieval.md); source identities and compatibility states are in [source maintenance](docs/source-compatibility.md).

Default `search_kb` and `get_context_bundle` return relevant whole objects. When the first result leaves a decision open, look at relevant objects already returned with other hits and their guide context before fetching more. Use `get_entry` to read a record or a mechanism research claim ID such as `EXP-CRAFT-002-C02`; use `lookup_api` or `run_kb.py review --api "symbol"` for declaration navigation. Explicit Coding and legacy evidence calls retain their source and admission checks.

The package includes original example Mods. Restored game source excerpts and machine-specific state stay in local `cache/`. Public `$dst_source_payload_slot` values mark source to restore locally.

Report source research, automated checks and game observations by their tested scope. See [testing](references/testing-release.md), [evidence snapshots](docs/evidence-snapshots.md) and [limits](docs/public-limits.md).

## Find the right guide

Use the [development task map](references/task-map.md) to find existing API contracts, record IDs, guides, partial coverage, project dependencies and next validation steps. Use [SKILL.md](SKILL.md) for the full topic directory.

| Task or scenario | Guide |
|---|---|
| Trace a player-visible action into game code | [From play to code](references/from-play-to-code.md) |
| Find and recover the same item or entity relationship | [Entity identity](references/entity-identity.md) |
| Ground-targeted casting and interruption | [Active skills](references/chain-active-skill.md) |
| Fueled equipment and its effects | [Equipment](references/chain-equipment.md) |
| Deployment, packing and durability handoff | [Deployable structures](references/chain-deployable.md) |
| Creatures with two states | [Two-state creatures](references/chain-creature-stage.md) |
| Timed damage effects and restoration | [Timed effects](references/chain-timed-effect.md) |
| Skill costs, resource synchronization and HUD reconstruction | [Skill resources and HUD](references/chain-skill-resource-hud.md) |
| Host, remote players, dedicated server, late join, shard transfer and reload | [Multiplayer checklist](references/multiplayer-checklist.md) |
| Module ownership and cancellation | [Module architecture](references/complex-mod-architecture.md) · [Action integration](references/action-lifecycle-architecture.md) |
| Prediction and client/server state graphs | [Player prediction](references/player-prediction-stategraphs.md) · [Player skill update budget](references/player-skill-update-budget.md) |
| Character, clothing, item and equipment skins | [Mod skins](references/mod-skin-system.md) |
| UI materials, particle atlas frames and transparent waterfall depth | [Shader cases](docs/shader-client-cases.md) |

### Practical cases and examples

| Scenario | Guide |
|---|---|
| A late joiner sees an already-open fence gate; a cookbook discovery reaches the player who acted | [Shared state and player feedback](references/shared-state-and-feedback.md) |
| Portal construction, Crabby Hermit or bee-box rewards need persistent progress or individual history | [Shared progress and player history](references/shared-progress-and-player-history.md) |
| Remaining durations across pauses and shutdowns; HUD messages after a fresh connection | [Clocks and pauses](references/game-time-and-pause.md) · [HUD readiness and player results](references/local-hud-on-join.md) |
| Candy consumption audio interrupted on the last bite or when the character takes damage | [Candy and state lifecycles](references/lulu-clocks-sound.md) |
| A trawl net already has occupied server inventory slots but the remote client still shows an empty net | [Trawl net fullness](references/trawlnet-fullness.md) |
| Runnable examples for effect restoration and a resource HUD | [Timed effect and resource HUD examples](docs/phase16-effect-and-resource.md) |

Historical records: [v2026.12.05.8 release](https://github.com/Zechariah0121/dst-mod-engineering/releases/tag/v2026.12.05.8) · [765779 source assessment](docs/version-765779.md) · [763928 source assessment](docs/version-763928.md) · [November 18 release history](docs/local-release-20261118.md).

Project-owned material uses the [custom non-commercial LICENSE](LICENSE). Commercial use requires separate written permission; valid historical MIT grants and third-party terms remain in force. See [licensing](docs/licensing.md).
