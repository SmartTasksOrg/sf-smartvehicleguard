# sf-smartvehicleguard

**Automotive software‑update governance for the software‑defined vehicle: a UNECE
R155/R156 and ISO/SAE 21434‑aware gate that blocks unsigned, unapproved or untested OTA
changes, throttles fleet rollouts, and records every decision on a tamper‑evident chain.**
Two tiers, each in the language that tier actually runs.

Keywords: automotive cybersecurity · UNECE R155 (CSMS) · UNECE R156 (SUMS) · ISO/SAE 21434
· ISO 24089 · OTA software updates · software update management · ECU · AUTOSAR · UDS ·
DoIP · secure boot · SBOM · IDS/IDPS · ASIL · type approval · software‑defined vehicle
(SDV) · BMW Neue Klasse · Mercedes MB.OS · vehicle SOC.

## The problem

Regulated OTA is now mandatory: under UNECE R155/R156 an OEM must run a certified
cyber‑security (CSMS) and software‑update (SUMS) process, and ISO/SAE 21434 governs
engineering risk. In practice that means hard questions at the moment of change — *is this
package signed? type‑approved? has this ASIL‑C/D change been tested? is this rollout going
out faster than approved? has this vehicle's IDS fired?* — and a defensible record of every
answer. Those checks are the same loop whether they run on an ECU or in the campaign
backend.

## What it is

`sf-smartvehicleguard` governs OTA campaigns and runtime vehicle posture on the universal
governor core, split across the **two tiers where automotive software actually runs**:

| Tier | Dir | Language | What it governs |
|---|---|---|---|
| On‑ECU inline safety gate | [`ecu/`](ecu) | **C** (freestanding, no heap) | the action at the ECU / domain controller — the R155 inline plane |
| OTA campaign backend | [`backend/`](backend) | **Python** | R156 SUMS orchestration; per‑OEM adapters (BMW Neue Klasse, Mercedes MB.OS, generic OEM) |

Both tiers run the same measure → score → decide → record loop with the same four
dimensions, four verbs (allow / shape / defer / deny), thresholds and SHA‑256 hash‑chained
evidence. UNECE R155/R156 and ISO/SAE 21434 gating is encoded as policy in both.

## Who it's for

- **OEM / Tier‑1 cybersecurity and software‑update teams** standing up R155/R156/21434
  gating around OTA.
- **ECU / platform engineers** who need an on‑device, no‑heap gate in the update path
  (AUTOSAR / MISRA‑C context).
- **Vehicle SOC / fleet operations** controlling rollout rate and intrusion response.

## On‑ECU gate (C)

```bash
cd ecu && make test        # 15 checks, incl. SHA-256 vectors and the evidence chain
```

Freestanding C11, no dynamic allocation, bounded ledger; builds warning‑clean under gcc and
clang with `-Werror`. See [`ecu/README.md`](ecu/README.md).

## OTA backend (Python)

```bash
cd backend && pip install -e ".[dev]" && pytest -q
python backend/tests/test_symptoms.py
```

BMW Neue Klasse and Mercedes MB.OS honor the **inline** plane (the update passes through the
ECU gate above). Symptom outcomes: a good campaign is allowed; an **unsigned** package is
denied (R156); an **untested ASIL‑D** change is denied (ISO 21434); a rollout going out
faster than approved to most of the fleet is throttled; an **IDS intrusion** denies further
change to that vehicle (R155).

## Honesty / limitations

The R155/R156/21434 encodings are engineering representations of each regime's **gating
intent** — not a certified compliance assessment, and not legal advice. Both tiers consume
normalized backend/vehicle feeds (fixtures provided); the tests demonstrate engineering
validity on those inputs.

## Related — the SmartFamily governance stack

- **[iaiso-governor](https://github.com/SmartTasksOrg/iaiso-governor)** — Python reference core.
- **[iaiso-governor-rs](https://github.com/SmartTasksOrg/iaiso-governor-rs)** — Rust edge /
  controller build.
- **[sf-smartnetguard](https://github.com/SmartTasksOrg/sf-smartnetguard)** — network device
  governance (gNMI / NETCONF, multivendor).
- **sf-smartvehicleguard** (this repo) — automotive governance.

## License

Apache-2.0.

<!-- smarttasks-funding -->
## Supporting this work

Open-source work from **[SmartTasks.Cloud](https://smarttasks.cloud)**. We give back about 80% of
what we learn building SmartTasks - the vetted registry, [IAIso](https://github.com/SmartTasksOrg/IAISO)
and SmartFabric - as free, open tools, and we're for keeping a **human in the loop (HITL)**. Two ways
to keep it going:

- **[Fund the work](https://smarttasks.cloud/open-source)** - one-time or monthly, any amount helps
  keep these tools free. Already a monthly supporter? [Manage it here](https://smarttasks.cloud/open-source/manage).
- **[Rep the crew that keeps a human in the loop](https://smarttasks.cloud/shop)** - HITL merch
  (print-on-demand, U.S. shipping). The badge; the mission is the point.

Prefer not to spend anything? Sign up for updates on the same page - and share the work.
