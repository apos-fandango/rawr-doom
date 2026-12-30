#!/bin/sh
# Compiles the engine for Linux with the test player
set -e; cd "$(dirname "$0")"; ${CC:-clang} ${SAN:--O2} -g -w -std=gnu11 -DNORMALUNIX -DLINUX -DDOOMGENERIC_RESX=320 -DDOOMGENERIC_RESY=200 -Idoom -I. doom/*.c rawr/rd_game.c test_play.c -lm -o "${1:-/tmp/test_play}"
