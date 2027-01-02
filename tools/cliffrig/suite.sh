#!/bin/bash
# suite.sh tag : the wall-push set, throttle held, prints one line per run
tag=$1
r(){ THR=1 python launch.py up $1 $2 $3 $4 $5 $6 20 $tag $7 | sed -E "s/^runs.$tag-up-//; s/ \| rows.*body-hit rows/ | hits/; s/ \| end speed.*//" ; }
r 328 10041 1 0 12 8 70
r 328 10041 1 0 12 8 60
r 328 10042 1 0 12 8 80
r 328 10041 1 0 5 8 45
r 328 10040 1 0 3 8 0
r 255 9858 1 0 12 8 60
r 255 9822 1 0 12 8 50
r 323 10099 0 1 12 8 70
