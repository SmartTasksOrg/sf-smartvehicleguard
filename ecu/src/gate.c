/* iaiso_gate implementation: score, decision, govern loop, and the bounded
 * hash-chained evidence ledger. No dynamic allocation. */
#include "iaiso_gate.h"
#include "sha256.h"

#include <string.h>
#include <stdio.h>

/* ---- scoring ---- */

double iaiso_clamp01(double x) {
    if (x < 0.0) return 0.0;
    if (x > 1.0) return 1.0;
    return x;
}

static double dim_get(const iaiso_dims_t *d, const char *name) {
    if (strcmp(name, "resource") == 0) return iaiso_clamp01(d->resource);
    if (strcmp(name, "risk") == 0)     return iaiso_clamp01(d->risk);
    if (strcmp(name, "pressure") == 0) return iaiso_clamp01(d->pressure);
    if (strcmp(name, "rate") == 0)     return iaiso_clamp01(d->rate);
    return 0.0;
}

double iaiso_score(const iaiso_dims_t *d, const char *profile) {
    /* weight tables mirror the reference cores */
    const char *dims[4];
    double w[4];
    int n = 0;
    if (strcmp(profile, "composite") == 0) {
        dims[0]="resource"; w[0]=0.40; dims[1]="risk"; w[1]=0.30;
        dims[2]="pressure"; w[2]=0.20; dims[3]="rate"; w[3]=0.10; n=4;
    } else if (strcmp(profile, "resource") == 0 || strcmp(profile, "energy") == 0) {
        dims[0]="resource"; w[0]=1.0; n=1;
    } else if (strcmp(profile, "rate") == 0) {
        dims[0]="rate"; w[0]=0.60; dims[1]="pressure"; w[1]=0.40; n=2;
    } else {
        return -1.0; /* unknown profile: caller treats <0 as error */
    }
    double total = 0.0, s = 0.0;
    for (int i = 0; i < n; i++) { total += w[i]; s += w[i] * dim_get(d, dims[i]); }
    return iaiso_clamp01(s / total);
}

iaiso_verb_t iaiso_verb_for(double ars, double t_shape, double t_defer, double t_deny) {
    if (ars < t_shape) return IAISO_ALLOW;
    if (ars < t_defer) return IAISO_SHAPE;
    if (ars < t_deny)  return IAISO_DEFER;
    return IAISO_DENY;
}

const char *iaiso_verb_str(iaiso_verb_t v) {
    switch (v) {
        case IAISO_ALLOW: return "allow";
        case IAISO_SHAPE: return "shape";
        case IAISO_DEFER: return "defer";
        case IAISO_DENY:  return "deny";
    }
    return "?";
}

iaiso_policy_t iaiso_default_policy(void) {
    iaiso_policy_t p;
    p.profile = "composite";
    p.t_shape = 0.50; p.t_defer = 0.75; p.t_deny = 0.90;
    /* every hard tag denies by default */
    p.deny_mask = IAISO_TAG_UNSIGNED | IAISO_TAG_NO_R156 | IAISO_TAG_UNTESTED |
                  IAISO_TAG_SECURE_BOOT_OFF | IAISO_TAG_IDENTITY_INVALID | IAISO_TAG_IDS_ALERT;
    p.pressure_ceiling = 0.90;
    p.resource_ceiling = 0.85;
    return p;
}

static const char *tag_name(unsigned tag) {
    switch (tag) {
        case IAISO_TAG_UNSIGNED:         return "unsigned_update";
        case IAISO_TAG_NO_R156:          return "no_r156_approval";
        case IAISO_TAG_UNTESTED:         return "safety_untested";
        case IAISO_TAG_SECURE_BOOT_OFF:  return "secure_boot_off";
        case IAISO_TAG_IDENTITY_INVALID: return "identity_invalid";
        case IAISO_TAG_IDS_ALERT:        return "ids_alert";
        default:                         return "policy";
    }
}

static const char *dominant(const iaiso_dims_t *d) {
    const char *best = "resource"; double bv = d->resource;
    if (d->risk > bv)     { best = "risk"; bv = d->risk; }
    if (d->pressure > bv) { best = "pressure"; bv = d->pressure; }
    if (d->rate > bv)     { best = "rate"; bv = d->rate; }
    return best;
}

iaiso_decision_t iaiso_govern(const iaiso_policy_t *pol, const iaiso_request_t *req) {
    iaiso_decision_t out;
    out.ars = iaiso_score(&req->dims, pol->profile);

    unsigned hard = req->tags & pol->deny_mask;
    if (hard) {
        /* lowest set bit -> its name, so the reason is deterministic */
        unsigned bit = hard & (unsigned)(-(int)hard);
        out.verb = IAISO_DENY;
        out.reason = tag_name(bit);
        return out;
    }

    out.verb = iaiso_verb_for(out.ars, pol->t_shape, pol->t_defer, pol->t_deny);
    out.reason = (out.verb == IAISO_ALLOW) ? "within budget and policy" : dominant(&req->dims);

    if (req->dims.pressure >= pol->pressure_ceiling && IAISO_DEFER > out.verb) {
        out.verb = IAISO_DEFER; out.reason = "pressure at ceiling";
    }
    if (req->dims.resource >= pol->resource_ceiling && IAISO_SHAPE > out.verb) {
        out.verb = IAISO_SHAPE; out.reason = "resource near exhaustion";
    }
    return out;
}

/* ---- evidence ledger ---- */

static const char *GENESIS =
    "sha256:0000000000000000000000000000000000000000000000000000000000000000";

void iaiso_ledger_init(iaiso_ledger_t *l) { l->count = 0; }

static void record_hash(int seq, const char *prev, const char *scope,
                        iaiso_verb_t verb, double ars, char out[IAISO_HASH_LEN]) {
    char body[256];
    int m = snprintf(body, sizeof body, "seq=%d;prev=%s;scope=%s;verb=%s;ars=%.6f",
                     seq, prev, scope, iaiso_verb_str(verb), ars);
    char hex[65];
    iaiso_sha256_hex((const unsigned char *)body, (size_t)m, hex);
    snprintf(out, IAISO_HASH_LEN, "sha256:%s", hex);
}

int iaiso_ledger_append(iaiso_ledger_t *l, const char *scope, const iaiso_decision_t *d) {
    if (l->count >= IAISO_LEDGER_CAP) return -1;
    iaiso_record_t *r = &l->rec[l->count];
    r->seq = l->count;
    const char *prev = (l->count == 0) ? GENESIS : l->rec[l->count - 1].this;
    strncpy(r->prev, prev, IAISO_HASH_LEN - 1); r->prev[IAISO_HASH_LEN - 1] = '\0';
    strncpy(r->scope, scope, IAISO_SCOPE_LEN - 1); r->scope[IAISO_SCOPE_LEN - 1] = '\0';
    r->verb = d->verb;
    r->ars = d->ars;
    record_hash(r->seq, r->prev, r->scope, r->verb, r->ars, r->this);
    l->count++;
    return 0;
}

int iaiso_ledger_verify(const iaiso_ledger_t *l) {
    const char *prev = GENESIS;
    char want[IAISO_HASH_LEN];
    for (int i = 0; i < l->count; i++) {
        const iaiso_record_t *r = &l->rec[i];
        if (r->seq != i) return 0;
        if (strcmp(r->prev, prev) != 0) return 0;
        record_hash(r->seq, r->prev, r->scope, r->verb, r->ars, want);
        if (strcmp(want, r->this) != 0) return 0;
        prev = r->this;
    }
    return 1;
}

iaiso_decision_t iaiso_gate(const iaiso_policy_t *pol, const iaiso_request_t *req,
                            iaiso_ledger_t *ledger, const char *scope) {
    iaiso_decision_t d = iaiso_govern(pol, req);
    if (ledger) iaiso_ledger_append(ledger, scope, &d);
    return d;
}
