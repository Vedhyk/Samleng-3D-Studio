"""Illustrative earth section, secondary navigation route and tunnel detailing."""
from engine.mesh import Batch, group, solid
import random


def geology():
    b=Batch()
    for z,h,k in [(-9.29,1.31,'grey'),(-10.53,1.18,'soil'),(-11.3,.36,'wood'),
                  (-12.2,1.44,'soil'),(-13.13,.45,'cream'),(-15.56,4.42,'wood'),
                  (-54,72.54,'soil')]:
        b.box((0,0,z),(160,10,h),k)
    rng=random.Random(312)
    for i in range(800):
        x,z=rng.uniform(-44,44),rng.uniform(-24,-10)
        w=rng.uniform(.035,.28)
        b.box((x,-5.02,z),(w,.066,w*.52),rng.choice(['grey','cream','wood','soil']),(0,rng.uniform(-.7,.7),0))
    for x in range(-42,43,6):
        b.box((x,-5.08,-13.17),(.59,.34,9.05),'concrete')
        b.box((x,-5.12,-9.08),(1.19,.4,.7),'grey')
    b.make('Section layers')
    b=Batch()
    for x in range(-81,82,2):
        b.box((x,0,-4.246),(2,9.99,8.57),'grey')
    fill=b.make('Formation')
    from lake_site import depression
    fill.shape_key_add(name='Grade')
    key=fill.shape_key_add(name='Excavation')
    for v in key.data:
        if v.co.z>-1:
            v.co.z-=8.8*depression(v.co.x)
        else:
            v.co.z=-8.83
    return fill,key


def harbor():
    b=Batch()
    for side in (-1,1):
        b.box((105,side*5.75,-.32),(51,11.5,.636),'lake')
        b.box((165,side*5.53,-.32),(70,11.1,.6),'lake')
        for x in (97,113):
            for y in (9,14):
                b.rod((x,side*y,-.2),(x,side*y,2.4),.28,'steel')
                b.rod((x,side*y,1.5),(x,side*y,2.81),.31,'red' if x==97 else 'green')
        for j in range(96,131,2):
            b.box((j,side*4.7,4.56),(.091,.088,.99),'steel')
        b.box((113,side*4.7,5.04),(34,.11,.12),'white')
        b.box((113,side*4.982,3.75),(34,.12,.24),'orange')
    b.box((216,0,1),(79,62,2),'grass')
    b.box((156,0,4.058),(52,9.52,.06),'road')
    b.make('Fixed bridge details')
    boat=group('Launch')
    b=Batch()
    b.rings([[(x*w,y,z) for x,y in [(0,-4),(1,-1.5),(1,3),(-1,3),(-1,-1.5)]]
             for z,w in [(-.28,.92),(.44,1.5),(.8,1.54)]],'red')
    b.make('Launch hull',boat)
    solid('Deckhouse',(0,.51,1),(2.6,4.5,.59),'white',boat,.14)
    solid('Pilothouse',(0,1,1.61),(2.13,2.19,.78),'glass',boat,.16)
    solid('Canopy',(0,1,2.02),(2.31,2.43,.135),'cream',boat,.06)
    b=Batch()
    for sign in [-1,1]:
        for i in range(3):
            b.rod((sign*1.2,1+i,.04),(sign*(4+.3*i),12+i,.04),.096,'white',6,.017)
    b.make('Wash',boat)
    return boat


def lamps(parent):
    b=Batch()
    for side in (-1,1):
        for j in range(-9,10,3):
            b.box((j,side*3.36,-3.405),(1.14,.185,.096),'lamp')
        for x in (-9.91,9.91):
            b.box((x,side*4.98,-5.42),(.19,.13,4.06),'ink')
            for i in range(6):
                b.box((x,side*4.9,-7.12+i*.64),(.203,.145,.31),'yellow')
    b.make('Portal lighting',parent)
