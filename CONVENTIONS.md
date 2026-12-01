# Conventions

Every repo in the Jaeger ecosystem (JaegerOS, Jaeger-AI, modules, hardware
packages, projects) follows these rules. They're condensed from
`JaegerOS/dev/docs/vision/THREE_TIER_STRUCTURE.md` — read that doc for the
full reasoning; this file is the operating checklist.

## The two laws

1. **Modularize CONTRACTS early; modularize IMPLEMENTATIONS late.**
   One copy of every truth — topic names, ports, wire formats, dependency
   direction — from day one. That class of drift compounds (a two-copies-
   of-one-truth bug is the worst kind: both copies look right in
   isolation). Don't split a boundary into a separate repo or a frozen
   interface until a *second real consumer* exists — boundaries drawn
   before two consumers are usually wrong boundaries.
   **Units are part of the contract:** every contract-type field is SI,
   with a unit-suffixed name (`_s`/`_ms`/`_m`/`_rad`/`_hz`/`_pct`) — no
   bare numeric field ships without one (see the JaegerOS vault's
   `Interfaces_And_Conventions.md` for the full convention and its one
   known gap, `sample_rate`).

2. **The nervous-system rule, enforced not promised.**
   Lower layers never wait on higher ones; higher layers cannot bypass
   lower safety. Concretely, in any repo that has both a runtime/hardware
   layer and an agent/Mind layer: the runtime/hardware layer never imports
   the agent layer, and any contract package imports nothing. This is a
   CI-checked rule, not a code-review reminder — see `.github/workflows/ci.yml`'s
   NERVOUS-SYSTEM CHECK step.

## The connection rule

Bodies **provide capabilities** · the Mind **consumes them** · the
runtime is **where they meet** · the protocol is **how outside apps reach
in**. Three connection mechanisms, pick the one that matches what you're
building:

- **Capability layer (Mind ↔ Body)** — a hardware package declares
  `capabilities:` in its topology manifest (name, controller, permission
  tier, arg schema); the framework materializes them into tools at boot.
- **Slots + `module.yaml` (Mind ↔ engine modules)** — a module directory
  declares a `slot`, its bus topics (`consumes`/`produces`), the tools it
  serves, its factory, and `requires_libraries`/`requires_platform`. This
  is what `{{package_name}}/module.yaml.example` in this template is.
- **The NDJSON protocol (outside apps ↔ the Mind)** — one wire contract,
  many transports. Never pip-dissect the agent to embed it; speak the
  protocol instead.

A simulator is a body made of math — same capability names as a real
body, so you teach in sim and deploy real with no code-path changes.

## Designing a module

A module owns a capability end to end. JaegerOS provides the plumbing —
transport, discovery, lifecycle, supervision — and nothing else. Deciding
what a host can *drive*, *monitor*, and *configure* is the module's job,
not the framework's. Get this wrong and the capability is half-built even
though the code works.

### Declare three surfaces

Every module declares all three in `module.yaml`. The shipped engine
modules are the ground truth:

| Surface | Field | `kokoro_tts` | `whisper_stt` |
|---|---|---|---|
| **General I/O** — any consumer | `consumes:` / `produces:` | `/act/speech/say` → `/act/speech/spoken` | → `/sense/stt/transcript` |
| **Agentic I/O** — a model | `tools:` | `text_to_speech` | `listen` |
| **Configuration** | `config:` | `kokoro_tts` | `whisper_stt` |

**Why two I/O surfaces and not one.** This is the ecosystem's deliberate
divergence from ROS, so it is worth stating plainly: the topics serve
*any* consumer — a plain Python project, a control loop, another node —
exactly as ROS would. The `tools:` serve an **agent**, and can be shaped
for what a model is good at: coarse-grained, named, described,
permission-tiered, returning results phrased for a language model rather
than a control loop. You might drive `/act/speech/say` directly from your own
project and never touch the tool. An agent calls `text_to_speech` and
gets an interface designed for it. **Same engine, two pipelines, two
audiences.** ROS has no equivalent — services and actions exist for other
nodes, not for a model.

A module that declares topics but no tools is not "minimal", it is
**incomplete**: it offers a capability an agent cannot reach.

### Naming a topic

A topic is a **path**, not a string:

```
/sense/camera/cam0/image_raw
 └cat─┘ └class┘ └inst┘ └─msg─┘
```

Subscribe to any prefix and the **transport** filters for you — the
in-process bus and the ZMQ bus behave identically, so code that works
fused does not break when a node moves to its own process:

```
/sense/                 every input
/sense/camera/          every camera
/sense/camera/cam0/     just that one — cam1 never arrives
```

That last line is the point. A flat namespace forces a consumer to
receive everything and discard what it does not want: free in-process,
81 MB/s of wasted link at 720p30 across a network.

**Three categories, split by direction relative to the brain.**

| | |
|---|---|
| `/sense/` | input devices — camera, mic, touch, encoders — and derived readings (transcript, detections). A reading is an input whether it came off a wire or out of a model. |
| `/act/` | output devices — motor, display, speaker, light, estop. A display is an actuator that takes pixels the way a motor is one that takes velocity. |
| `/sys/` | the framework's own traffic — health, node meta, tracing. |

Direction is the one property of a topic that never becomes debatable.
Richer taxonomies were tried and dropped: one family per *concern*
(`/safety/`, `/telemetry/`, `/control/`, …) reads well in a table and
then forces a judgement call at every new topic — is a servo fault
`/safety/` or `/sense/`? — that nothing routes on.

**The class segment names the DEVICE**, and one device's whole
conversation lives under one prefix — command, data, and feedback
together:

```
/act/display/face0/play    /act/display/face0/frame
/act/display/face0/state   /act/display/face0/stats
```

Do not split feedback into its own category. It scatters one device
across two trees and buys nothing.

**Two rules make instances work.**

1. **The instance id is stable and opaque** — `cam0`, never
   `left_camera`. Human-facing names live in the topology manifest and
   can be renamed freely because nothing routes on them. This is a
   deliberate departure from common ROS practice: put a semantic name
   in a topic and you can never rename the thing without breaking every
   subscriber.
2. **The last segment names the TYPE**, which is what lets an instance
   id be runtime data the contract has never seen. Declare the
   **canonical** (instance-free) topic in `module.yaml`; the runtime
   binds instances, and every one resolves back to that single
   registration.

**Every topic you declare must already exist in
`jaeger_os.contract.topics`.** `dev/tests/test_framework_standards.py`
enforces it. Naming one that does not exist binds a node to something
nothing publishes, and the failure is *silent* — the subscribe
succeeds, delivery simply never happens. Need a topic the contract
lacks? Add it to the contract first; a module may not invent wire
truth.

### Tools are the mechanism, never the policy

The line that is easy to get wrong. A tool exposes *what the engine can
do*. It must not encode *what a particular product wants done*.

```
✅  play_animation(asset_path, adapter, duration_ms)   mechanism
❌  set_avatar_state(emotion="happy")                  policy
```

The second needs a character's emotion→asset table — content owned by
the consumer, not by the engine. Ship the first; let the consumer map
`"happy"` to an asset and call it. Same test for any module: if the tool
needs to know something that differs per product, per character, or per
deployment, that knowledge belongs to the consumer.

### Add a telemetry topic if the module produces at a rate

`health()` answers "is it alive". It does not answer "is it keeping up".
A module emitting frames, audio chunks, or samples continuously should
publish its own stats topic — measured rate against target, items
emitted, items dropped, processing time, queue depth — on a **fixed low
cadence, never per item** (per-item stats double the message rate of the
thing they measure).

Keep it off the data topic. Monitoring whether a face is keeping up must
not require subscribing to its full pixel stream.

### Decide deliberately what stays OUT

A module is defined as much by what it refuses to own. Three tests, each
learned from a real mistake:

- **Would including it make this module require another module?** Then
  it belongs to the consumer. An avatar auto-state driver that subscribes
  to TTS topics turns an animation module into one that silently requires
  a TTS engine.
- **Is it a sink?** Renderers, displays, and transports are subscribers,
  owned by whoever consumes the data. A module that embeds its renderer
  can only ever serve that one renderer.
- **Is it content?** Character assets, personas, and preset tables are a
  product's, not an engine's.

### Pin the framework, nothing else

An engine module pins **JaegerOS only** — never the Mind, never a sibling
module, never an authoring tool. The reason is concrete: a robot body has
to be able to speak, listen, and show a face with no AI product
installed. Enforce it with a test that parses imports rather than trusting
discipline; see `tests/test_module_contract.py.example`.

### Checklist

- [ ] `module.yaml` declares `slot`, `kind`, `consumes`, `produces`,
      `tools`, `config`, `factory`, `requires_libraries`
- [ ] Every declared topic exists in the JaegerOS contract
- [ ] Every declared tool is implemented, documented (an agent reads the
      docstring), and validates its arguments — a model calling a tool
      wrongly is expected traffic, so return a reason, never raise
- [ ] `config.py` exports a Pydantic model matching the `config:` key
- [ ] `requires_libraries` lists only TOP-LEVEL hard imports; lazily
      imported optional engines stay out and degrade gracefully
- [ ] A test asserts the manifest matches the implementations, so the
      three surfaces cannot drift
- [ ] A test asserts the module imports nothing above its tier
- [ ] The module runs in a venv holding only `jaeger-os` and itself

## The three repo shapes

This template scaffolds two of these; the third is documented here so
you pick the right home for new work even when this repo isn't it.

- **Module repo** — one swappable engine capability (`module.yaml` +
  `config.py` + `node.py` + tests), consumed by MANY projects through a
  **slot**. This template's `{{package_name}}/` directory is this shape.
  Reach for it when you're building something reusable across more than
  one project — a TTS/STT engine, a messaging bridge, a media backend.
- **Workspace repo** — a project that owns ONE Body's bringup:
  `topology.yaml` (capabilities + safety), `manifest.toml` (the node
  graph), `unit.yaml` (this unit's identity + live-verified gate), and
  `bringup/boot.py`. This template's `workspace/` directory is this
  shape, mirroring JaegerOS's own reference hardware package
  (`jaeger_os/hardware/packages/jp01/`). Reach for it when you're
  standing up a robot, a rig, or any other physical/simulated body —
  even a one-off, never reused by another project.
- **Suite app** — a project that owns a Mind-facing product surface
  (chat window, tray, voice), assembling JaegerOS + Jaeger AI + whichever
  modules it needs. The `jaeger.toml` / `jaeger.windowed.toml` manifest
  shapes in Jaeger-AI are the reference. **(planned)** — this template
  doesn't scaffold this shape yet; start from Jaeger-AI itself and pin
  forward rather than improvising one from a module or workspace repo.

A repo can need more than one shape as it grows (a workspace that later
extracts a reusable module), but start from whichever shape matches
today's actual need — don't scaffold a module repo for a one-off body,
and don't scaffold a workspace for something meant to be reused.

## Versioning & pinning

- Projects and modules **pin** a JaegerOS release range
  (`pyproject.toml.example`'s `dependencies`); they never fork the
  framework to make a local change.
- A **contract change** (a topic name, a `module.yaml` field's meaning, a
  wire format, the capability-layer API) is a **version bump**, not a
  patch — and needs sign-off from every affected team/repo before it
  merges. Contract packages import nothing, so they're cheap to review in
  isolation.
- Inside a repo's own boundary, delete-freely applies — no back-compat
  shims for internal refactors. At the seam between repos, the version
  bump *is* the compat guarantee.

## No spec ahead of code

A doc — README, module docs, a `module.yaml` comment — never describes
behavior the code doesn't implement yet. If it's designed but not built,
label it **`(planned)`** inline. A doc describing a phantom tool or an
unwired config field is worse than no doc: it costs someone a debugging
session before they find out it was fiction.

## STATUS stays truthful

Any commit that changes behavior updates `dev/docs/reality/STATUS.md` in
the **same commit**. STATUS.md is the one place a new contributor (human
or agent) can read to get the current truth without archaeology through
commit history. Stale STATUS.md is a bug, not a documentation nice-to-have.

## Walk the flow before shipping

Inspection is not verification. Before shipping installer, wizard, CLI,
or any user-facing flow change, actually run it start to finish as the
operator would — don't ship on "the code looks right." Patching things a
prior release already had working, discovered only after ship, burns more
trust than the extra ten minutes of walking the flow would have cost.

## Pre-1.0 note

Before this repo's 1.0, the no-back-compat-shims rule inside this repo's
own boundary is in full effect: no dual-field reads, no legacy migration
paths, no defensive code for operators who don't exist yet. Delete freely.
This note itself should be deleted once the repo cuts 1.0 and gets real
consumers who need compat guarantees.
