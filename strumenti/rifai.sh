#!/bin/bash
# rilancia case, monumenti e muri insieme, poi l'indice finale
cd "$(dirname "$0")/.."; P=.venv/bin/python
$P scripts/11_monumenti.py > dati/11.log 2>&1 || tail -5 dati/11.log
[ "$1" = solo11 ] || { $P scripts/05_edifici.py > dati/05.log 2>&1 & $P scripts/13_muri.py > dati/13.log 2>&1 & wait; tail -1 dati/05.log; tail -1 dati/13.log; }
$P scripts/12*.py > dati/12.log 2>&1 || tail -5 dati/12.log; tail -1 dati/11.log
