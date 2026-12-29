/* Compact SHA-256 (FIPS 180-4), freestanding, no heap. */
#ifndef IAISO_SHA256_H
#define IAISO_SHA256_H

#include <stddef.h>

/* Write the 64-char lowercase hex digest of (data,len) into out (>=65 bytes). */
void iaiso_sha256_hex(const unsigned char *data, size_t len, char out[65]);

#endif
