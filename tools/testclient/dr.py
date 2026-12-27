"""drift and ramp lanes; prints commands"""
import sys
pre,car=sys.argv[1:3]; o=['cmd kill @e[type=!player]','cmd gamemode creative','cmd gamerule max_block_modifications 200000','gui 0','cmd tp @s 60 -40 0 0 70','wait 20']; c=o.append
f=lambda *a: c('cmd fill %d %d %d %d %d %d stone'%a); L=[]
def lane(n,z,plan,b=None):
    L.append((n,z,plan)); b and b(z)
def ramp(run,h):
    def g(z):
        for i in range(h): f(40+i*run,-60,z-4,40+i*run+run-1,-60+i,z+4)
    return g
R=lambda v:[(400,v,0)]
def up(z):
    for i in range(5): f(40+i*2,-60+i,z-4,58-i*2+0,-60+i,z+4)
def go(batch,zc,n):
    global L
    c('cmd tp @s 60 -40 %d 0 70'%zc); c('wait 30')
    B=L; L=[]; batch(zc)
    for nm,z,p in L: c('lane %s %d %.1f %s %s%s'%(car,4,z+.5,';'.join(','.join(map(str,q)) for q in p),nm,' -58' if nm=='cliff_70' else ''))
    c('lengines'); c('lgo %s%s.csv'%(pre,n)); c('wait %d'%(190 if n=='r' else 270)); c('lstop'); c('lclear')
def ramps(o_):
    z=o_-54; ls=[('ramp1_60',R(60),ramp(1,4)),('ramp1_100',R(100),ramp(1,4)),('ramp2_60',R(60),ramp(2,4)),('ramp2_100',R(100),ramp(2,4)),('ramp3_150',R(150),ramp(3,4)),('step_100',R(100),lambda z:f(40,-60,z-4,55,-60,z+4)),('hill_90',R(90),up),('table',R(80),lambda z:(ramp(2,3)(z),f(60,-60,z-4,80,-58,z+4))),('cliff_70',R(70),lambda z:f(0,-60,z-4,40,-57,z+4))]
    for n,p,b in ls:
        if n=='cliff_70': b(z); L.append((n,z,p))
        else: lane(n,z,p,b)
        z+=12
def drifts(o_):
    lane('d_hold',o_-90,[(60,90,0),(75,999,45,1),(170,999,45),(400,999,0)]); lane('d_left',o_-45,[(60,90,0),(75,999,-45,1),(160,999,-45),(400,60,0)])
    lane('d_link',o_,[(70,100,0),(82,999,40,1),(125,999,40),(190,999,-45),(400,60,0)]); lane('d_brake',o_-190,[(60,90,0),(200,-2,0,1),(400,40,0)]); lane('d_fast',o_+60,[(90,160,0),(105,999,45,1),(170,999,45),(400,60,0)]); lane('grip',o_+190,[(60,90,0),(220,80,45),(400,60,0)])
def solo(o_):
    lane('d_brake',o_-50,[(60,90,0),(200,-2,0,1),(400,40,0)]); lane('grip',o_,[(60,90,0),(160,80,45),(400,60,0)]); lane('d_near',o_+50,[(60,90,0),(75,999,-45,1),(100,999,-45),(400,60,0)])
if pre[0]=='s': go(solo,900,'d')
else: go(drifts,900,'d'); go(ramps,1300,'r')
print('\n'.join(o)); sys.exit()
for n,z,p in L: c('lane %s 4 %.1f %s %s'%(car,z+.5,';'.join(','.join(map(str,q)) for q in p),n))
c('lengines'); c('lgo %s.csv'%pre); c('wait 330'); c('lstop'); c('lclear'); c('cmd fill 38 -60 -125 92 -50 -30 air')
print('\n'.join(o))
