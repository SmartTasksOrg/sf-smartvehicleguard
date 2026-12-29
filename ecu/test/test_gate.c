/* On-ECU gate test harness. A tiny assert-based runner (no framework), so it builds
 * anywhere gcc/clang does. Covers SHA-256 vectors, scoring, the verb bands, the
 * R155/R156/21434 hard-stops, the pressure/resource guards, and the evidence chain. */
#include "iaiso_gate.h"
#include "sha256.h"

#include <stdio.h>
#include <string.h>
#include <math.h>

static int failures = 0;
#define CHECK(cond, msg) do { \
    if (!(cond)) { printf("  FAIL: %s\n", msg); failures++; } \
    else { printf("  ok  : %s\n", msg); } } while (0)

static iaiso_request_t req(double resource, double risk, double pressure, double rate, unsigned tags) {
    iaiso_request_t r;
    r.dims.resource = resource; r.dims.risk = risk;
    r.dims.pressure = pressure; r.dims.rate = rate;
    r.tags = tags;
    return r;
}

int main(void) {
    char hex[65];
    iaiso_sha256_hex((const unsigned char *)"abc", 3, hex);
    CHECK(strcmp(hex, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") == 0,
          "sha256(\"abc\") vector");
    iaiso_sha256_hex((const unsigned char *)"", 0, hex);
    CHECK(strcmp(hex, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") == 0,
          "sha256(\"\") vector");

    iaiso_policy_t pol = iaiso_default_policy();

    /* a clean, low-risk action is allowed */
    iaiso_request_t ok = req(0.1, 0.1, 0.1, 0.1, IAISO_TAG_NONE);
    CHECK(iaiso_govern(&pol, &ok).verb == IAISO_ALLOW, "clean action -> allow");

    /* R156: unsigned package -> hard deny */
    iaiso_request_t uns = req(0.1, 0.5, 0.1, 0.1, IAISO_TAG_UNSIGNED);
    iaiso_decision_t dun = iaiso_govern(&pol, &uns);
    CHECK(dun.verb == IAISO_DENY && strcmp(dun.reason, "unsigned_update") == 0,
          "unsigned update -> deny (R156)");

    /* 21434: untested ASIL-C/D -> hard deny */
    iaiso_request_t ut = req(0.1, 0.5, 0.1, 0.1, IAISO_TAG_UNTESTED);
    CHECK(iaiso_govern(&pol, &ut).verb == IAISO_DENY, "untested safety change -> deny (21434)");

    /* R155: IDS alert -> hard deny */
    iaiso_request_t ids = req(0.1, 0.1, 0.1, 0.1, IAISO_TAG_IDS_ALERT);
    CHECK(strcmp(iaiso_govern(&pol, &ids).reason, "ids_alert") == 0, "IDS alert -> deny (R155)");

    /* pressure guard: a calm blend but an overloaded bus -> at least defer */
    iaiso_request_t busy = req(0.2, 0.1, 0.98, 0.0, IAISO_TAG_NONE);
    iaiso_verb_t bv = iaiso_govern(&pol, &busy).verb;
    CHECK(bv == IAISO_DEFER || bv == IAISO_DENY, "overloaded bus -> defer (pressure guard)");

    /* resource guard: a campaign touching ~90% of the fleet -> at least shape */
    iaiso_request_t wide = req(0.9, 0.1, 0.1, 0.1, IAISO_TAG_NONE);
    CHECK(iaiso_govern(&pol, &wide).verb >= IAISO_SHAPE, "90% fleet scope -> shape (resource guard)");

    /* verb bands */
    CHECK(iaiso_verb_for(0.1, 0.5, 0.75, 0.9) == IAISO_ALLOW, "band: allow");
    CHECK(iaiso_verb_for(0.6, 0.5, 0.75, 0.9) == IAISO_SHAPE, "band: shape");
    CHECK(iaiso_verb_for(0.8, 0.5, 0.75, 0.9) == IAISO_DEFER, "band: defer");
    CHECK(iaiso_verb_for(0.95, 0.5, 0.75, 0.9) == IAISO_DENY, "band: deny");

    /* evidence chain: append several, verify, then tamper */
    iaiso_ledger_t led;
    iaiso_ledger_init(&led);
    iaiso_gate(&pol, &ok, &led, "ecu-brake");
    iaiso_gate(&pol, &uns, &led, "ecu-brake");
    iaiso_gate(&pol, &busy, &led, "ecu-gw");
    CHECK(led.count == 3, "ledger recorded 3 decisions");
    CHECK(iaiso_ledger_verify(&led) == 1, "fresh chain verifies");
    led.rec[1].ars = 0.123;                      /* tamper */
    CHECK(iaiso_ledger_verify(&led) == 0, "tamper breaks the chain");

    if (failures == 0) {
        printf("\nALL CHECKS PASSED - demonstrated on the inputs shown (engineering validity;\n");
        printf("not a certified R155/R156/ISO 21434 compliance assessment).\n");
        return 0;
    }
    printf("\n%d CHECK(S) FAILED\n", failures);
    return 1;
}
