#!/bin/bash
# leave.sh : fire a little, leave the match the way a player does (Escape, Abort, Reconfigure, Done) and report if the game survives
cd "$(dirname "$0")"; I(){ powershell -NoProfile -ExecutionPolicy Bypass -Command "& ../terrain-peek/inp.ps1 $*" | tail -1; }
I -Keys F2,THREE,TWO; I -Keys ESC; I -Keys ENTER; I -Keys DOWN; I -Keys ENTER; sleep 5; I -Click 320,463; sleep 2; I -Shot n9
