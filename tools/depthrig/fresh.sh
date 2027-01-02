# fresh.sh : if the mission has ended, start it again (skip the scene, outside view)
cd "$(dirname "$0")"; I(){ powershell -NoProfile -ExecutionPolicy Bypass -Command "& ../terrain-peek/inp.ps1 $*" | tail -1; }
python -c "
import depth,time,sys; r=depth.rig; a=r.f(0x5B22DC); time.sleep(.2); sys.exit(r.f(0x5B22DC)==a or len(sys.argv)>1)" $1 || { I -Keys ENTER; sleep 8; I -Keys ESC; sleep 1.2; I -Keys F2; sleep .5; }
