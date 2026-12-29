# iaiso-gate (on-ECU, C)

The **on-ECU inline safety gate**: the automotive build of the universal governor,
sized for an ECU / domain controller. Freestanding C11, **no dynamic allocation**,
fixed-size structs, a bounded hash-chained ledger — the shape that belongs in an
AUTOSAR-Classic / MISRA-C context, not a cloud service.

It gates a proposed action that must pass through the vehicle's **inline** plane (an
OTA step, a config change, a runtime request) and records every decision.

## Why C here

This tier runs on the ECU, where the OEM service is C/C++ (AUTOSAR), memory is
counted, and there is no runtime to lean on. The gate pulls in nothing beyond the C
standard library — SHA-256 for the evidence chain is implemented in-tree
(`src/sha256.c`) and checked against the FIPS 180-4 vectors. The R156 OTA-campaign
orchestration that lives in the cloud is the Python [`backend/`](../backend) tier.

## API

```c
#include "iaiso_gate.h"

iaiso_policy_t pol = iaiso_default_policy();
iaiso_ledger_t led; iaiso_ledger_init(&led);

iaiso_request_t r = { .dims = { .resource=0.1, .risk=0.5, .pressure=0.1, .rate=0.1 },
                      .tags = IAISO_TAG_UNSIGNED };          /* R156: not signed */

iaiso_decision_t d = iaiso_gate(&pol, &r, &led, "ecu-brake");
/* d.verb == IAISO_DENY, d.reason == "unsigned_update" */
iaiso_ledger_verify(&led);                                   /* 1 == intact */
```

Hard-stop flags encode the gating intent of UNECE **R155** (secure boot, device
identity, IDS), **R156** (signed + type-approved packages) and **ISO/SAE 21434**
(tested ASIL-C/D changes). The pressure and resource ceilings escalate the smooth verb
exactly as the reference cores do.

## Build & test

```bash
make test            # builds the harness and runs 15 checks
make lib             # libiaisogate.a
make CC=clang test   # also builds clean under clang
```

Builds warning-clean under `gcc` and `clang` with `-Wall -Wextra -Wpedantic -Werror`.

## Honesty

The R155/R156/21434 encodings are engineering representations of each regime's gating
intent, **not a certified compliance assessment**. Checks demonstrate the gate firing
on the inputs shown — engineering validity only. Each ledger verifies its own chain;
cross-language chain interop is out of scope.

## License

Apache-2.0.
