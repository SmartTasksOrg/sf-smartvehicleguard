/*
 * iaiso_gate -- the on-ECU inline safety gate.
 *
 * The automotive build of the universal governor, sized for an ECU / domain
 * controller: fixed-size structs, no dynamic allocation, C11 freestanding-friendly.
 * It gates a proposed action (an OTA step, a config change, a runtime request) that
 * must pass through the vehicle's inline plane, and records every decision on a
 * bounded hash-chained ledger. Semantics match the Python / Rust / Go cores.
 *
 * Hard-stop conditions encode the gating intent of UNECE R155 (CSMS), R156 (SUMS)
 * and ISO/SAE 21434 -- engineering representations, not a certified assessment.
 */
#ifndef IAISO_GATE_H
#define IAISO_GATE_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    IAISO_ALLOW = 0,
    IAISO_SHAPE = 1,
    IAISO_DEFER = 2,
    IAISO_DENY  = 3
} iaiso_verb_t;

/* Four normalized dimensions, each in [0,1]. */
typedef struct {
    double resource;  /* e.g. ECU compute / fleet-scope fraction */
    double risk;      /* ASIL-weighted safety risk */
    double pressure;  /* in-vehicle bus / backend load */
    double rate;      /* rollout / request rate vs allowance */
} iaiso_dims_t;

/* Hard-stop condition flags (R155/R156/21434). */
typedef enum {
    IAISO_TAG_NONE             = 0,
    IAISO_TAG_UNSIGNED         = 1u << 0, /* R156: package not signed */
    IAISO_TAG_NO_R156          = 1u << 1, /* R156: no type-approval record */
    IAISO_TAG_UNTESTED         = 1u << 2, /* 21434: ASIL-C/D change not tested */
    IAISO_TAG_SECURE_BOOT_OFF  = 1u << 3, /* R155: secure boot disabled */
    IAISO_TAG_IDENTITY_INVALID = 1u << 4, /* R155: device certificate invalid */
    IAISO_TAG_IDS_ALERT        = 1u << 5  /* R155: IDS reported intrusion */
} iaiso_tag_t;

typedef struct {
    const char *profile;        /* "composite" | "resource" | "rate" | "energy" */
    double t_shape, t_defer, t_deny;
    unsigned deny_mask;         /* which tags hard-stop */
    double pressure_ceiling;    /* pressure >= this -> at least DEFER */
    double resource_ceiling;    /* resource >= this -> at least SHAPE */
} iaiso_policy_t;

typedef struct {
    iaiso_dims_t dims;
    unsigned tags;              /* asserted iaiso_tag_t flags */
} iaiso_request_t;

typedef struct {
    iaiso_verb_t verb;
    double ars;
    const char *reason;         /* points at a static string */
} iaiso_decision_t;

/* ---- scoring / decision ---- */
double        iaiso_clamp01(double x);
double        iaiso_score(const iaiso_dims_t *d, const char *profile);
iaiso_verb_t  iaiso_verb_for(double ars, double t_shape, double t_defer, double t_deny);
const char   *iaiso_verb_str(iaiso_verb_t v);

iaiso_policy_t iaiso_default_policy(void);
iaiso_decision_t iaiso_govern(const iaiso_policy_t *pol, const iaiso_request_t *req);

/* ---- bounded hash-chained evidence ledger ---- */
#define IAISO_LEDGER_CAP 64
#define IAISO_HASH_LEN   72    /* "sha256:" + 64 hex + NUL */

#define IAISO_SCOPE_LEN  32

typedef struct {
    int           seq;
    char          prev[IAISO_HASH_LEN];
    char          this[IAISO_HASH_LEN];
    char          scope[IAISO_SCOPE_LEN];
    iaiso_verb_t  verb;
    double        ars;
} iaiso_record_t;

typedef struct {
    iaiso_record_t rec[IAISO_LEDGER_CAP];
    int            count;
} iaiso_ledger_t;

void iaiso_ledger_init(iaiso_ledger_t *l);
/* Append a decision; returns 0 on success, -1 if the ledger is full. */
int  iaiso_ledger_append(iaiso_ledger_t *l, const char *scope, const iaiso_decision_t *d);
/* Re-walk the chain; returns 1 if intact, 0 if broken/tampered. */
int  iaiso_ledger_verify(const iaiso_ledger_t *l);

/* Convenience: govern + record in one call. */
iaiso_decision_t iaiso_gate(const iaiso_policy_t *pol, const iaiso_request_t *req,
                            iaiso_ledger_t *ledger, const char *scope);

#ifdef __cplusplus
}
#endif

#endif /* IAISO_GATE_H */
