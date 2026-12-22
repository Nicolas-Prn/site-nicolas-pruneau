#!/usr/bin/env bash
# Renders every image of the machine into $OUT (default ~/renders/sorter). Resumable: existing frames are kept.
set -euo pipefail
OUT=${OUT:-$HOME/renders/sorter}
PY=${PY:-python}
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT"
job() { "$PY" "$HERE/sorter.py" "$@" >/dev/null; }
case "${1:-all}" in
	stills)
		job still --out "$OUT/day.png" --samples 160 --frame 0
		job still --out "$OUT/evening.png" --samples 256 --frame 160 --evening
		;;
	details) for n in twice crank pile; do job detail --name "$n" --out "$OUT/$n.png" --samples 128; done ;;
	tray)
		job tray --out "$OUT/tray-empty.png" --samples 128
		job tray --filled --out "$OUT/tray-full.png" --samples 128
		;;
	line) job line --out "$OUT/line" --rect 1040,1260,3100,2120 --scale 70 "${@:2}" ;;
	drop) job drop --out "$OUT/drop" --scale 70 "${@:2}" ;;
	all) for part in stills details tray line drop; do "$0" "$part"; done ;;
esac
