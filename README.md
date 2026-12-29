# sf-smartvehicleguard

Automotive device governance on the universal governor core, split across the **two
tiers where automotive software actually runs** — each in the language that matches it:

| Tier | Dir | Language | What it governs |
|---|---|---|---|
| On-ECU inline safety gate | [`ecu/`](ecu) | **C** (freestanding, no heap) | the action at the ECU / domain controller — the UNECE **R155** inline plane |
| OTA campaign backend | [`backend/`](backend) | **Python** | R156 SUMS campaign orchestration, per-OEM adapters (BMW Neue Klasse, Mercedes MB.OS, generic OEM) |

Both tiers run the same measure → score → decide → record loop with the same four
dimensions, four verbs, thresholds and hash-chained evidence. UNECE **R155/R156** and
**ISO/SAE 21434** gating is encoded as policy in both.

## On-ECU gate (C)

```bash
cd ecu && make test        # 15 checks, incl. SHA-256 vectors and the evidence chain
```

Freestanding C11, no dynamic allocation, bounded ledger; builds warning-clean under
gcc and clang with `-Werror`. See [`ecu/README.md`](ecu/README.md).

## OTA backend (Python)

```bash
cd backend && pip install -e ".[dev]" && pytest -q
python backend/tests/test_symptoms.py
```

Per-OEM adapters; BMW Neue Klasse and Mercedes MB.OS honor the **inline** plane
(the update passes through the ECU gate above). See [`backend/`](backend).

Symptom outcomes: a good campaign is allowed; an **unsigned** package is denied (R156);
an **untested ASIL-D** change is denied (ISO 21434); a rollout going out faster than
approved to most of the fleet is throttled; an **IDS intrusion** denies further change
to that vehicle (R155).

## Honesty

The R155/R156/21434 encodings represent each regime's gating **intent** — not a
certified compliance assessment. Both tiers consume normalized backend/vehicle feeds
(fixtures provided); the tests demonstrate engineering validity on those inputs.

## License

Apache-2.0.
