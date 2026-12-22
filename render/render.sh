#!/usr/bin/env bash
# Renders every image of the machine into $OUT (default ~/renders/desk). Resumable: existing frames are kept.
set -euo pipefail
OUT=${OUT:-$HOME/renders/desk}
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
	board)
		for i in 0 1 2 3 4 5 6 7 8; do [ -f "$OUT/board-$i.png" ] || job board --phase "$i" --out "$OUT/board-$i.png" --samples "$([ "$i" = 0 ] && echo 160 || echo 80)"; done
		job board --pressed --out "$OUT/board-pressed.png" --samples 128
		;;
	done) job still --frame 160 --rect 1000,1180,2720,2140 --scale 200 --samples 96 --out "$OUT/done.png" ;;
	line) job line --out "$OUT/line" --rect 1040,1260,3100,2120 --scale 70 "${@:2}" ;;
	drop) job drop --out "$OUT/drop" --scale 70 "${@:2}" ;;
	all) for part in stills details board done line drop; do "$0" "$part"; done ;;
esac
