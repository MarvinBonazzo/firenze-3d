#!/bin/bash
# fotografa piu' inquadrature: quattro.sh uscita colonne larghezza "js1" "js2" ... (z = -nord)   R=misura SITO=... NOTTE=1
cd "$(dirname "$0")/.."; O=$1; C=$2; W=$3; shift 3; mkdir -p foto/q; A=(); F=(); i=0
[ -n "$NOTTE" ] && A+=("__fz.atm.vai(true,true);;300;;")
for j in "$@"; do f=foto/q/$(basename "$O" .jpg)$i.jpg; rm -f "$f"; F+=("$f"); w=2200; [ $i -lt 1 ] && w=5000; A+=("$j;;$w;;$f"); i=$((i+1)); done
caffeinate -i node strumenti/scene.mjs ${R:-1100x700} "${A[@]}" 2>&1 | tail -8 | cut -c1-300
.venv/bin/python strumenti/griglia.py "$O" $C $W "${F[@]}"
