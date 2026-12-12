"""Shot list and optical parameters. Times are seconds in the 120 BPM master."""
from math import cos, sin, radians, pi, exp
import numpy as np


def ease(t, start=0, end=1):
    f = min(1, max(0, (t - start)/(end - start)))
    return f * f * (3 - 2 * f)


def ease_out(t, start=0, end=1):
    return 1 - (1 - min(1, max(0, (t-start)/(end-start))))**3


def shot(t):
    # yaw, elevation and roll in degrees, in-camera framing shift in screen heights
    a, b, roll, dx, dy = 0, 0, 0, 0, 0
    at, h, radius = (0., 0., 0.), 3.4, 8
    opened, split, light, flash, lift, shake, mode = 1., 0., 0., 0., 0., 0., 0.
    blur, focus = .026, 0.
    fade = ease(t, -.06, .66) * (1-ease(t, 39.61, 40))
    if t < 2:
        a, b, roll = 64-22*t, 29-3.5*t, -23+5*t
        at = (.92-.24*t, .81-.102*t, .84+.061*t)
        h, radius, opened = .53+.19*t, 2.31, .0
        blur, focus = .125, -.067
    elif t < 4:
        u=t-2
        pull=ease(u,1.38,2.18)
        a,b,roll = -27+11*u, 6-u*5, 9-4*u
        at=(-.441+.015*u+.106*pull,.378,1.121)
        h,radius=.76+.112*u+.81*pull,2.6+1.2*pull
        opened=ease(u,.22,1.02)
        blur,focus=.059,-.052
    elif t < 8:
        u=(t-4)/4
        g=ease_out(u,0,.83)
        push=ease(u,.886,1.12)
        a,b=42-24*g-10*u+35*push, 20-13*g-4*u+6*push
        at=(.18-.16*g,.05,.4)
        h,radius=2.74+.59*g+.10*u-.97*push,7.1+2*g
        dx,dy=.365*ease_out(u,0,.65)+.04,.016-.034*g
        focus=-.69
    elif t < 12:
        u=(t-8)/4
        mode=1.
        a,b,roll=55-42*u,16-24*u,-19+15*u
        at=(-.38,.32,.28+.059*u)
        dx,dy=-.297-.116*ease(u,0,.61),.016
        h,radius=.67+.15*u+.255*ease(u,.77,1),1.66+u*.6
        blur,focus=.105,-.009
    elif t < 16:
        u=(t-12)/4
        g=ease_out(u,.025,.456)
        back=ease(u,.685,1)
        split=.015+.985*g-.997*back
        a,b,roll=28+34*g-8*u-20*back,12-8*u,-4-6*g+9*back
        h,radius=3.84+1.65*g-2.06*back,11+10*g-10*back
        lift=.15+.15*sin(pi*u)
        dx,dy=.008+.084*g-.081*back,.014
        at=(0.,lift,.12)
        opened=.48+.52*ease(u,.48,.96)
        blur=.007
    elif t < 20:
        u=(t-16)/4
        a,b,roll=-32+23*u,9-9*u,4-5*u
        at=(.0,.28,.93)
        dx,dy=.528-.175*u,-.012
        opened=1-.50*ease(u,.21,.65)
        h,radius=1.55+.47*u,4.17+.88*u
        blur,focus=.077,-.177
    elif t < 24:
        u=(t-20)/4
        a,b,roll=27-19*u,16-13*u,-2+2*u
        at=(.07,0,.39)
        dx,dy=-.392,.002
        opened=.50*(1-ease(u,.047,.41))
        h,radius=3.59-.67*u,9.5-1.1*u
        focus=-.698
    elif t < 28:
        u=(t-24)/4
        a,b=6-11*u,6+7*u
        h,radius=2.929+.58*ease_out(u,0,.87),8.3+1.3*u
        at=(0.,0.,.43)
        dy=.073
        opened=ease(t,24.55,25.28)*(1-ease(t,25.58,26.44))
        for beat in (24.25,25.25,26.25):
            delta=t-beat
            if 0<=delta<.5:
                shake+=.024*sin(2*pi*10.5*delta)*ease(delta,0,.055)*ease(delta,.5,.34)
        focus=-.535
        flash=ease(t,27.49,28)
    elif t < 32:
        u=(t-28)/4
        a,b,roll=32-25*u, -6+11*u,-7+6*u
        at=(0,.29,.961)
        dx=-.43+.104*u
        h,radius=1.67+.52*u,4.7+1.2*u
        opened=.5*ease(u,.24,.52)+.5*ease(u,.53,.83)
        light=.4+.6*ease(u,0,.66)
        flash=1-ease(t,28,28.86)
        focus,blur=-.146,.11
    elif t < 36:
        u=(t-32)/4
        a,b,roll=-22+14*u,8-6*u,0
        h,radius=3.63+.26*u,8.4+.5*u
        at=(-.038,0.,.41)
        dx,dy=.311+.056*u,-.039
        light=1
        focus,blur=-.59,.043
    else:
        u=(t-36)/4
        a,b=32-15*ease_out(u)-3*u, 13-8*ease_out(u)
        at=(.108,0,.39)
        dx,dy=.394,-.015
        h,radius=3.73-.342*ease_out(u)-.083*u,9.1+.46*u
        opened=.49+.51*ease(t,36.09,36.89)
        focus=-.65
    a,b,roll=map(radians,(a,b,roll))
    fw=-np.array((cos(b)*sin(a), sin(b),cos(b)*cos(a)))
    rt=np.array((cos(a),0.,-sin(a)))
    up=np.cross(rt,fw)
    ro=np.array(at)-fw*radius
    return np.array([*ro,*fw,*(rt*cos(roll)+up*sin(roll)),*(up*cos(roll)-rt*sin(roll)),
                     h,dx,dy,radius+focus,blur,t,opened,split,light,flash,lift,shake,fade,mode,
                     radius],dtype='f')
