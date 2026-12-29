# On-ECU gate: static library + test harness.
CC      ?= cc
CFLAGS  ?= -std=c11 -Wall -Wextra -Wpedantic -Os -Iinclude -Isrc
SRC      = src/gate.c src/sha256.c
OBJ      = $(SRC:.c=.o)

.PHONY: all test clean lib
all: lib test

lib: libiaisogate.a
libiaisogate.a: $(OBJ)
	$(AR) rcs $@ $(OBJ)

%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@

test: test_gate
	./test_gate

test_gate: test/test_gate.c $(SRC)
	$(CC) $(CFLAGS) $^ -o $@ -lm

clean:
	rm -f $(OBJ) libiaisogate.a test_gate
