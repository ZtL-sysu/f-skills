# Provenance

Imported from `Sleepy-Avacado/FigGenie-paper-diagram-skill` at upstream commit
`c136a6aeefc6f6fe11fc615a5199cca57be3322a` on 2026-11-22.

The runtime skill directory (`SKILL.md`, `assets/`, `references/`, `scripts/`) is copied byte-for-byte from
`skills/figgenie-paper-diagram/` in that commit. Upstream `LICENSE`, `CREDITS.md`, and `SOURCES.md` are included
alongside it; `assets/fonts/LICENSES.md` remains inside the skill. `agents/openai.yaml` is added locally to match
the interface-metadata convention of this repository. No files from the upstream `.claude-plugin/` directory are
included because this repository distributes plain Agent Skills directories.

The software is MIT-licensed (Copyright (c) 2026 Sleepy Avacado). The upstream figure/parts corpus and bundled fonts
carry additional source-specific licenses and credits; see `CREDITS.md`, `SOURCES.md`, and
`assets/fonts/LICENSES.md` before redistributing those assets. A local `.gitattributes` marks copied files as binary
(`* -text`) to preserve byte-identical third-party content on all platforms.
