#!/bin/bash
cd "$(dirname "$0")"; powershell -NoProfile -ExecutionPolicy Bypass -Command "& .\\crop.ps1 $*" | tail -1
