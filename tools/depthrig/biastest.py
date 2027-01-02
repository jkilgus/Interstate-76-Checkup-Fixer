# biastest.py: at fixed spots, count pixels in the ground band that change against the painter's order, for several bias sets
import time, depth, shot, survey
rig = depth.rig
SPOTS = [(1615,50200,0),(1615,50200,45),(1632.5,49397.5,0),(1640,49400,60),(1615,50100,10),(1615,49800,180)]
SETS = [dict(zip((1,2,8,11),v)) for v in ((0,0,0,0),(-16,-18,-20,-24),(-32,-36,-40,-48),(-64,-72,-80,-96),(-128,-140,-150,-192))]
def cap(): time.sleep(0.07); return shot.grab((0,1440,3840,360),(1280,120))
for s in SPOTS:
    survey.place(*s); time.sleep(0.3); row = []
    for b in SETS:
        depth.off(); time.sleep(0.05); survey.place(*s); a = cap(); depth.on(b, quiet=True); time.sleep(0.05); survey.place(*s); c = cap(); row.append(shot.diff(a, c)[0])
    print(s, row, flush=True)
