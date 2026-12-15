# NovelForge Command Reference

Natural language is accepted everywhere; Claude Code plugin installs also expose the 30 slash commands from `commands/` shown in brackets below. Commands route through `novel-orchestrator`, which selects only the specialists the task actually needs.

## Project and onboarding
`/novel-create` (`/novel create`) — initialise a project from `templates/project/`
`/novel-import` (`/novel import`) — ingest an existing manuscript with verified evidence
`/novel-check` (`/novel check`) — check project record integrity without modifying files
`/novel-status` (`/novel status`) — inspect project health, obligations, retcons, and open decisions
`/novel-report` (`/novel report`) — produce an agent report
`/onboarding` — first-time orientation from setup through first scene
`/setup` — configure POV, tense, approval strictness, and enabled engines
`/dashboard` — generate an offline local HTML project health dashboard
`/bible update|audit` — update or audit the Novel Bible against domain files

## Workspace and series
`/workspace` (`list|use|audit`) — list novels, switch active project, or audit isolation
`/series` (`list|check|book`) — manage series-level shared canon across novels
`/author profile` — view or amend cross-novel author preferences

## Planning and drafting
`/plan` (`story|saga|arc|chapter|scene`) — plan before drafting
`/write` (`chapter|scene`) — draft approved scope
`/budget` (`[scope]`) — size and trim a Context Packet against token ceilings

## Characters, world, and power
`/character` (`analyse|create|simulate|arc|voice`) — identity, simulation, voice, and arc
`/world analyse|expand` — setting rules and geography
`/faction simulate|audit` — institutional blocs and partial-information responses
`/power` (`check|exploit|scale`) — power rules, costs, limits, and loopholes
`/battle analyse` — spatial and tactical combat choreography

## Mystery, information, and reader experience
`/mystery` (`create|analyse|reveal|solve`) — clues, suspects, and fair solvability
`/blind-read` (`<cutoff-chapter> [branch]`) — spoiler-isolated reader simulation up to cutoff
`/reader analyse|check` — intended reader knowledge states
`/foreshadow add|check|payoff` — layered setups (`FS-###`)
`/payoff` (`audit|show|resolve`) — narrative obligation ledger (`O-###`)

## Structure, causality, and chronology
`/continuity` (`check`) — cross-scene fact and knowledge consistency
`/timeline` (`[branch]`) — chronology, DAG cycle checks, ages, and presentation order
`/causality check` — mechanism and cause-effect links
`/consequences check` — downstream effects
`/pacing audit` — tempo, scene function, and breathing space
`/tension audit` — stakes, uncertainty, pressure, credible consequence

## Style, voice, originality, and thematics
`/style` (`analyse|drift|compare`) — Style DNA, drift checks, and prose telemetry
`/voice check` — POV limits, focalisation, and head-hopping
`/generic check` — generic, interchangeable prose detection
`/cliche check` and `/trope track|audit` — convention vs cliché
`/theme analyse` and `/motif track|audit` — thematic coherence and motif evolution

## Canon, versions, and export
`/canon-impact` (`/canon impact|update|show`) — graph-led canon change analysis
`/branch` (`create|compare|merge|rollback`) — isolated story branches and merge proposals
`/version snapshot|diff|compare|rollback` — snapshots and diffs
`/export` (`[scenes|chapters]`) — readiness checks and clean reading manuscript compilation

## Research, language, feedback, and quality
`/research` (`topic|audit|sources`) — verified research and source provenance
`/localise` (`chapter|scene`) — voice-preserving translation and canonical glossary
`/feedback` (`<notes>`) — triage beta-reader and editorial feedback without silent rewrites
`/critique` (`[scope]`) — independent evidence-based review
`/audit` (`<scope> [id]`) — sequenced cross-engine audit
`/gate` (`[scope]`) — run quality gate (`PASS`, `PASS_WITH_ACCEPTED_ISSUES`, `BLOCKED`)
`/memory update|audit|show` — scoped session memory maintenance

## Notes
- `/version` and `/branch` overlap deliberately: `/branch` operates on story alternatives, `/version` on snapshots and diffs.
- `/critique` and `/feedback` do not modify prose directly. Repairs are proposed, then applied according to risk approval.
- Risk classification decides autonomy, not the command. `LOW`-risk work may proceed; `HIGH`-risk work always requires approval before execution.
