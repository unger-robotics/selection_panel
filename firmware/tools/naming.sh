#!/usr/bin/env bash
# Prüft Bezeichner nach docs/konventionen mit clang-tidy (Regeln: .clang-tidy).
# Arduino und FreeRTOS kommen als Attrappen aus den F04-Host-Tests, deshalb
# braucht die Prüfung weder Toolchain noch Gerät.
set -euo pipefail
cd "$(dirname "$0")/.."

stubs=../stromlaufplan-leiterplatine/Selection-Panel-F04/Software/tests
tidy=$(command -v clang-tidy || echo /opt/homebrew/opt/llvm/bin/clang-tidy)

# PANEL_MODULES=1: zwei Register je Richtung wie beim Prototyp mit 10 Kanälen
find src -name '*.cpp' -print0 | xargs -0 -n 1 -P 4 -I{} \
  "$tidy" --quiet {} -- -std=c++17 -DPANEL_MODULES=1 -I"$stubs" -Iinclude -Isrc
echo "Namen in Ordnung"
