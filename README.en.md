# DST Mod Engineering

`v2026.12.05.8` is an engineering Skill and knowledge base for Don't Starve Together mod development. Retrieve relevant knowledge, inspect current source, then design, implement, review and validate. [中文](README.md)

This release checks game source from `765779 / Steam build 27075228`. Strict source preparation returned `LOCAL_RUNTIME_PREPARED` and the independent evidence snapshot is `PARTIAL`. The preceding game version, 765609, is documented alongside the hotfix. The player-client record describes the tested scenarios and versions. The following records are in Chinese. [765779 source assessment](docs/version-765779.md) · [763928 source assessment](docs/version-763928.md) · [Player-client acceptance](docs/player-latency-acceptance.md) · [November 18 release history](docs/local-release-20261118.md)

For UI material parameters, particle atlas frames, and transparent waterfalls that occlude the background, the shader guide documents the tested inputs and the limits of each result. [Shader cases](docs/shader-client-cases.md)

The character case guide covers the last bite of a candy loop and interruptions during consumption. The boat guide follows a trawl net from occupied server inventory slots to the visual child drawn by each client. [Candy and state lifecycles](references/lulu-clocks-sound.md) · [Trawl net fullness](references/trawlnet-fullness.md)

The knowledge base has **310 registered records: 64 foundation, 13 Native AI, 110 Native Core and 123 mechanism research records**. Default retrieval discovers and reads public knowledge and task guides. Current-source evidence is assessed independently, and one maintenance entry produces correction candidates. See [public reading](docs/public-reader.md), [evidence snapshots](docs/evidence-snapshots.md), and [author maintenance](docs/author-maintenance.md). Detailed technical guides are mainly in Chinese.

The published `v2026.12.05.8` package includes 77 searchable guides. The `v2026.12.06.2` source package on main has 78, including a runnable mod that connects custom character, item and equipment skins to the native selection, wardrobe and crafting interfaces. [Mod skins (Chinese)](references/mod-skin-system.md)

The mechanism research family contains 438 API contracts. Readers new to DST can start with a player-visible action and follow it into the game code. A second guide explains how objects and their relationships survive changes of view or a world reload. [From play to code](references/from-play-to-code.md) · [Entity identity](references/entity-identity.md)

The vanilla fence gate and cookbook show how a multiplayer feature can expose current world state to a late arrival and deliver a separate result to the player who acted. [Shared state and player feedback (Chinese)](references/shared-state-and-feedback.md)

Portal construction, the Crabby Hermit and bee boxes illustrate three decisions in a cooperative feature. Who owns the work in progress, where does the game remember what one player has done, and when has a promised item actually reached them? [Shared progress and player history (Chinese)](references/shared-progress-and-player-history.md)

The ocean whirlpool timer shows how the game counts and saves a remaining duration. Woby's pack lock shows when a private message reaches its owner's HUD. Both matter when players expect a timed activity to make sense after a pause or a fresh connection. [Clocks and pauses (Chinese)](references/game-time-and-pause.md) · [HUD readiness and player results (Chinese)](references/local-hud-on-join.md)

Minimal examples cover active skills, fueled equipment, deployable structures, two-state creatures, timed effects, and a skill resource HUD. Start from the [task map](references/task-map.md) or read about the [timed effect and resource HUD examples](docs/phase16-effect-and-resource.md).

## Download and setup

Download `dst-mod-engineering.zip` and `SHA256SUMS.txt` from the release page. Verify the checksum, extract the complete directory containing `SKILL.md`, and install that directory in your agent’s supported skill location. [Download v2026.12.05.8](https://github.com/Zechariah0121/dst-mod-engineering/releases/tag/v2026.12.05.8) · [Installation](docs/install-and-use.md)

Invoke `dst-mod-engineering` with the task and mod directory. Supply authorized game source when current behavior needs verification. With Python 3.10+, generate the default public MCP configuration from the package root:

```text
python -B -X utf8 run_kb.py mcp-config
```

Apply the printed configuration and run a task query. When the task specifies a package, compare its `RELEASE-MANIFEST.json` with the connected MCP’s `package_version` and `manifest_sha256`. Run the specified package directly if those fields are missing or differ. Public reading needs no game source. To check actual behavior, read the target game or server’s `scripts.zip` with the bundled source tool. Use `prepare_sources.py` when authorized source-evidence maintenance or a source-verified feature requires it. The full legacy source service also requires SQLite FTS5. [Installation](docs/install-and-use.md) · [Source maintenance](docs/source-compatibility.md)

## Knowledge and evidence

Use `run_kb.py find` to locate records and `run_kb.py review ID` to read them. For another page, pass the returned cursor, byte budget, and any nonempty pointer to `review ID`. With file access alone, use the catalog’s file and pointer for registered records or open guides from the Skill topic table and case index. Default `auto` serves public knowledge without prepared source. Explicit `catalog` retains the two-tool compatibility protocol, and `full` requires complete prepared source. [Public reading](docs/public-reader.md)

Read Scope, claim type, version, corrections and admission together. Native AI Coding uses its ten-field projection and at most five records per task. Core retains Coding HOLD; mechanism research remains research/restricted/hold ; default public reading uses Reviewer access. A declaration or search hit is navigation; read the relevant contract and evidence before using it. Private context marked `UNK` remains unknown. Exact parameters, budgets and identity rules are in [retrieval](references/kb-retrieval.md); source identities and compatibility states are in [source maintenance](docs/source-compatibility.md).

Default `search_kb` and `get_context_bundle` return relevant whole objects. When the first result leaves a decision open, look at relevant objects already returned with other hits and their guide context before fetching more. Use `get_entry` for a record and `lookup_api` or `run_kb.py review --api "symbol"` for declaration navigation. Explicit Coding and legacy evidence calls retain their source and admission checks.

The package includes original example Mods. Restored game source excerpts and machine-specific state stay in local `cache/`. Public `$dst_source_payload_slot` values mark source to restore locally.

Report source research, automated checks and game observations by their tested scope. See [testing](references/testing-release.md), [evidence snapshots](docs/evidence-snapshots.md) and [limits](docs/public-limits.md).

Use the [development task map](references/task-map.md) to find existing record IDs, guides, partial coverage, project dependencies and next validation steps. Use [SKILL.md](SKILL.md) for topic routing, [module architecture](references/complex-mod-architecture.md) for ownership and [action integration](references/action-lifecycle-architecture.md) for cancellable interactions.

Read the bounded chains for [active skills](references/chain-active-skill.md), [equipment](references/chain-equipment.md), [deployable structures](references/chain-deployable.md), [two-state creatures](references/chain-creature-stage.md), [timed effects](references/chain-timed-effect.md), and [skill resources and HUD](references/chain-skill-resource-hud.md).

Project-owned material uses the [custom non-commercial LICENSE](LICENSE). Commercial use requires separate written permission; valid historical MIT grants and third-party terms remain in force. See [licensing](docs/licensing.md).
