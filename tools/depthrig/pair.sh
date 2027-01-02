#!/bin/bash
# pair.sh name x,y,w,h [bias...] : same spot without and with the depth buffer, plus a difference image
cd "$(dirname "$0")"; n=$1; r=$2; shift 2
c(){ powershell -NoProfile -ExecutionPolicy Bypass -Command "& .\\crop.ps1 $*" | tail -1; }
python depth.py off >/dev/null; c -Name $n-off -Rect $r; python depth.py on "$@"; c -Name $n-on -Rect $r; c -Name $n-diff -Diff $n-off,$n-on
