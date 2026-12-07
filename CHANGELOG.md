# Changelog

All notable changes to this skill are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the version in `SKILL.md` (`metadata.version`) follows [Semantic Versioning](https://semver.org/).

## [1.1.0] - 2026-12-07

### Added

- Plugin icon (`.claude-plugin/icon.png`, 1024×1024) for the Claude plugin directory listing.
- `SKILL.md` rule: most numbers in `skills/` and `presets/` are unsourced starting points; only sourced or `Last verified` figures are facts.

### Changed

- `SKILL.md` body is a router (11.3 KB → 5.8 KB): a "which file to load" table replaces the body trigger table, persona bio, target-market list and duplicated freshness cadences. The 5-step workflow applies to new game concepts only.
- Engine routing points to the `engine/*-skill-stub.md` quick starts. No `unity.skill` / `godot.skill` / `unreal.skill` exists, so the skill no longer tells users to install them.

### Fixed

- Simulation code: open-world `enemy_scaling` divided by zero at a 10-level gap and returned negative HP below it; card-pack pity counted cards instead of packs and never reset; the exponential retention model gave D30 0.4% from D1 40% (now a power-law fit); the gacha block needed an unimported numpy (now standard library); breakeven used list price × 70%.
- Platform-fit scoring claimed 100 points; the tables sum to 70 (Steam) and 69 (mobile). Thresholds rescaled.
- Wishlist conversion had four different values across files; all point to GameDiscoverCo's 0.15x first-week median (25k+ wishlists).
- Fabricated Derek Yu quote and "loop of restarting" attribution, nonexistent villain references, Hollow Knight described as a solo-scope example, non-VN titles in VN references, Godot 4 `.gitignore` (`.godot/`, not `.import/`), stub files naming the skill `game-designer`.

## [1.0.0] - 2026-12-07

First versioned release. Earlier history is in the git log.

### Added

- `.claude-plugin/plugin.json`, so the skill installs as a Claude Code plugin from the `rhino-ty/skills` marketplace.
- `metadata.version` and `license` in the `SKILL.md` frontmatter.
- "When to use" section in `SKILL.md` with the full 8-language trigger list.
- Partial review record (2026-12) in `ref/data-freshness.md`, listing which facts were re-checked and which were not.

### Changed
- Shortened the frontmatter `description` to 865 characters (agentskills.io limit: 1,024).
- Web search references are runtime-neutral (`웹 검색("...")` query examples; Claude Code uses `WebSearch` / `WebFetch`).
- Search query examples use `[현재 연도]` instead of a hardcoded 2024/2025.
- README install section shows both global (`-g`) and project scopes.

### Fixed
- Unity: Personal cap is $200K revenue + funding, Plus is retired, the runtime fee is cancelled, and there is no royalty.
- Godot: no official Switch export; console ports go through third parties such as W4 Games (`ref/steam-market.md` no longer contradicts `engine/engine-selection.md`).
- Steam Next Fest runs about three times a year (February / June / October); the February 2027 edition was cancelled.
- FMOD and Wwise free-tier conditions, Affinity (now free), GitHub Git LFS free quota, and the App Annie query (now Sensor Tower).
