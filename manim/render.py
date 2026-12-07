"""Reproducible figures for the atlas. Manim CE 0.20.1 + mpmath. No external data."""
from __future__ import annotations
import argparse
from fractions import Fraction
from math import exp, pi, sqrt, floor, factorial, log, sin, cos, gcd
from pathlib import Path
import json, tempfile
import mpmath as mp
import numpy as np
from manim import (Scene, tempconfig, Axes, Text, Rectangle, RoundedRectangle,
    Dot, Line, DashedLine, Arrow, Polygon, Circle, Arc, VGroup, VMobject,
    ManimColor, ORIGIN, UP, DOWN, LEFT, RIGHT, DEGREES)

BG='#111e38'; WHITE='#eaf1ff'; SUB='#b9c9ea'; EDGE='#526995'
BLUE='#84a7ff'; GOLD='#ffd49d'; MINT='#78e0c3'; PINK='#f7aebb'

def text(s,size=29,color=WHITE):
    return Text(str(s),font_size=size,font="DejaVu Sans",color=color,disable_ligatures=True)

def top(scene,tag,label):
    scene.add(text(tag.upper(),21,GOLD).move_to([-5.75,2.68,0],aligned_edge=LEFT))
    tl=text(label,34).move_to([-5.75,2.12,0],aligned_edge=LEFT)
    if tl.width>11.6: tl.scale_to_fit_width(11.6)
    scene.add(tl)

def value(sc,s,x,y,col=WHITE,fs=23):
    sc.add(text(s,fs,col).move_to([x,y,0]))

def line_at(sc,p,q,col=EDGE,w=2,dash=False):
    cls=DashedLine if dash else Line
    sc.add(cls(p,q,stroke_color=col,stroke_width=w))

def axes(sc,xr,yr,xlab,ylab=""):
    a=Axes(x_range=xr,y_range=yr,x_length=9.7,y_length=3.35,tips=False,
        axis_config={'stroke_color':EDGE,'stroke_width':1.3,'include_ticks':False})
    a.move_to([0,-.40,0])
    sc.add(a)
    # Requested tick labels are explicit, sampled from the mathematically mapped coordinates.
    if xlab: value(sc,xlab,5.40,-2.36,SUB,22)
    if ylab: value(sc,ylab,-5.36,1.18,SUB,22)
    return a

def tick(sc,a,orient,val,label=None):
    if orient=='x':
        x,y,_=a.c2p(val,a.y_range[0])
        line_at(sc,[x,y,0],[x,y-.10,0])
        value(sc,label or f"{val:g}",x,y-.26,SUB,21)
    else:
        x,y,_=a.c2p(a.x_range[0],val)
        line_at(sc,[x-.10,y,0],[x,y,0])
        value(sc,label or f"{val:g}",x-.35,y,SUB,20)
        if not np.isclose(val,a.y_range[0]):
            line_at(sc,[x,y,0],a.c2p(a.x_range[1],val),EDGE,.85)

def graph(sc,a,xs,fn,col=BLUE,w=4):
    points=np.array([a.c2p(float(x),float(fn(float(x)))) for x in xs])
    assert np.isfinite(points).all()
    sc.add(VMobject(stroke_color=col,stroke_width=w).set_points_as_corners(points))

def point(sc,a,x,y,col=GOLD,rad=.08):
    sc.add(Dot(a.c2p(x,y),radius=rad,color=col))

def bar(sc,a,x,y,color=BLUE,half=.32,floor_y=0):
    sc.add(Polygon(a.c2p(x-half,floor_y),a.c2p(x+half,floor_y),
         a.c2p(x+half,y),a.c2p(x-half,y),color=color,stroke_width=1.4,
         fill_color=color,fill_opacity=.48))

def cards(sc,items,colors=None,arrow=True,y=-.18):
    colors=colors or [BLUE,MINT,GOLD,PINK]
    count=len(items); step=min(3.65,10.8/count)
    centers=[(i-(count-1)/2)*(step+.35) for i in range(count)]
    for i,(title,sub) in enumerate(items):
        x=centers[i]
        box=RoundedRectangle(width=step,height=1.63,corner_radius=.16,
            stroke_color=colors[i%len(colors)],stroke_width=2,fill_color=colors[i%len(colors)],fill_opacity=.095)
        box.move_to([x,y,0]); a=text(title,28,colors[i%len(colors)]); b=text(sub,22,SUB)
        for t in (a,b):
            if t.width>step-.28:t.scale_to_fit_width(step-.28)
        a.move_to([x,y+.27,0]); b.move_to([x,y-.29,0]);sc.add(box,a,b)
        if arrow and i:
            l=centers[i-1]+step/2;r=x-step/2
            sc.add(Arrow([l+.04,y,0],[r-.04,y,0],buff=0,stroke_width=1.75,color=EDGE,max_tip_length_to_length_ratio=.33))

def grid_num(sc,values,pos,color=BLUE,cols=9):
    x0=-4.9; dx=9.8/(cols-1)
    for i,v in enumerate(values):
        x=x0+(i%cols)*dx;y=pos-(i//cols)*1.25
        a=Circle(radius=.32,stroke_color=color,stroke_width=1.7,
            fill_color=color,fill_opacity=.09).move_to([x,y,0])
        sc.add(a,text(v,24,color).move_to(a))

def geo(sc):
    top(sc,"Computed from r = 1/2","Geometric sums approach 2")
    a=axes(sc,[-.5,7.6,1],[0,2.12,.5],"N")
    vals=[2-2**(-n) for n in range(8)]
    for n,s in enumerate(vals):
        bar(sc,a,n,s)
        tick(sc,a,'x',n)
    for y in [0,1,2]:tick(sc,a,'y',y)
    line_at(sc,a.c2p(-.4,2),a.c2p(7.6,2),GOLD,1.6,True)
    value(sc,"S₇ = 1.9921875",3.45,.56,GOLD,24)
    assert vals[-1]==sum(Fraction(1,2)**i for i in range(8))

def calculus(sc):
    top(sc,"Computed example","Partial summation: A(t) = floor(t)")
    a=axes(sc,[1,6,1],[0,6.35,1],"t")
    for n in range(1,6):
        line_at(sc,a.c2p(n,n),a.c2p(n+1,n),BLUE,4)
        point(sc,a,n,n)
        tick(sc,a,'x',n)
    point(sc,a,6,6);tick(sc,a,'x',6)
    for y in [0,2,4,6]:tick(sc,a,'y',y)
    value(sc,"f(t) = 1/t",2.55,-.61,GOLD)

def gaussian(sc,variant):
    if variant=='polar':
        top(sc,"Computed example","Why a radial integral appears")
        a=axes(sc,[0,1.45,.25],[0,1.57,.5],"r")
        fn=lambda r: 2*pi*r*exp(-pi*r*r)
        graph(sc,a,np.linspace(0,1.45,200),fn)
        for x in [0,.5,1]:tick(sc,a,'x',x)
        for y in [0,.5,1,1.5]:tick(sc,a,'y',y)
        value(sc,"2πr exp(−πr²)",2.88,.72,GOLD)
        return
    top(sc,"Fourier convention: exp(−2πixξ)","A narrow Gaussian transforms to a wide one")
    a=axes(sc,[-1.3,1.3,.5],[0,1.12,.25],"x / ξ")
    graph(sc,a,np.linspace(-1.3,1.3,240),lambda x: exp(-4*pi*x*x),BLUE)
    graph(sc,a,np.linspace(-1.3,1.3,240),lambda x: .5*exp(-pi*x*x/4),GOLD)
    for x in [-1,0,1]:tick(sc,a,'x',x)
    for y in [0,.5,1]:tick(sc,a,'y',y)
    value(sc,"f: blue    Fourier transform: amber",2.70,.76,SUB,21)

def vectors(sc,variant):
    top(sc,"Exact coordinates", "Orthogonal projection" if variant=='cs' else "Gram determinant is squared area")
    v=np.array([2,1,0]) if variant=='cs' else np.array([1,1,0])
    u=np.array([1,2,0]) if variant=='cs' else np.array([1,0,0])
    k=1.22; o=np.array([-3.1,-1.6,0]); pt=lambda w:o+k*np.array(w)
    P=v*np.dot(u,v)/np.dot(v,v)
    if variant=='gram':
        sc.add(Polygon(o,pt(u),pt(u+v),pt(v),fill_color=BLUE,fill_opacity=.22,stroke_color=BLUE))
        assert np.linalg.det(np.array([[np.dot(u,u),np.dot(u,v)],[np.dot(v,u),np.dot(v,v)]]))==1
    else:
        line_at(sc,pt(u),pt(P),MINT,2,True)
        assert np.isclose(np.dot(u-P,v),0)
        sc.add(Dot(pt(P),color=MINT))
    for lab,vec,c in [('u',u,BLUE),('v',v,GOLD)]:
        sc.add(Arrow(o,pt(vec),buff=0,color=c,stroke_width=4))
        label=text(lab,28,c).next_to(pt(vec),UP,buff=.1);sc.add(label)
    value(sc,"u = (1, 2)    v = (2, 1)" if variant=='cs' else "u = (1, 0)    v = (1, 1)",3.28,.41,WHITE,26)
    value(sc,"projection: (8/5, 4/5)" if variant=='cs' else "area = 1    det G = 1",3.28,-.22,MINT,24)

def balance(sc):
    top(sc,"Computed toy model · not the proof bound","m + 100/m is minimized at m = 10")
    a=axes(sc,[1,30,1],[18,104,10],"m")
    graph(sc,a,np.linspace(1,30,300),lambda m:m+100/m)
    for m in [1,5,10,20,30]:tick(sc,a,'x',m)
    for y in [20,40,60,80,100]:tick(sc,a,'y',y)
    line_at(sc,a.c2p(10,18),a.c2p(10,34),MINT,1.4,True)
    for m in [5,10,20]:point(sc,a,m,m+100/m)
    value(sc,"(10, 20)",-.78,-1.37,GOLD)
    assert min((Fraction(m)+Fraction(100,m),m) for m in range(1,31))==(20,10)

def taylor(sc):
    top(sc,"Computed near x = 0","Exponential and two Taylor polynomials")
    a=axes(sc,[-1.1,1.1,.5],[0,3.2,1],"x")
    xs=np.linspace(-1,1,161)
    graph(sc,a,xs,lambda x:1+x,GOLD,3)
    graph(sc,a,xs,lambda x:1+x+x*x/2+x*x*x/6,MINT,3)
    graph(sc,a,xs,exp,BLUE,4)
    for x in [-1,0,1]:tick(sc,a,'x',x)
    for y in [0,1,2,3]:tick(sc,a,'y',y)
    value(sc,"eˣ",3.10,.95,BLUE);value(sc,"degree 3",1.94,.38,MINT,22)
    value(sc,"degree 1",3.88,-.49,GOLD,22)

def euler(sc):
    top(sc,"Computed at s = 2","Finite Euler products approach ζ(2)")
    a=axes(sc,[.5,8.5,1],[1.25,1.67,.1],"")
    ps=[2,3,5,7,11,13,17,19]
    vals=[];prod=Fraction(1)
    for i,p in enumerate(ps,1):
        prod*=Fraction(p*p,p*p-1); vals.append(float(prod))
        point(sc,a,i,vals[-1],BLUE);tick(sc,a,'x',i,str(p))
    graph(sc,a,range(1,9),lambda i:vals[int(i)-1],BLUE,2)
    for y in [1.3,1.4,1.5,1.6]:tick(sc,a,'y',y)
    line_at(sc,a.c2p(.5,pi*pi/6),a.c2p(8.5,pi*pi/6),GOLD,1.5,True)
    value(sc,"π²/6",3.8,1.05,GOLD,24)
    assert all(np.diff(vals)>0) and vals[-1]<pi*pi/6

def cauchy(sc):
    top(sc,"Exact contour","The unit circle around a simple pole")
    o=np.array([-2.4,-.36,0]);r=1.42
    line_at(sc,o+2*LEFT,o+2*RIGHT);line_at(sc,o+1.72*DOWN,o+1.72*UP)
    sc.add(Circle(radius=r,color=BLUE,stroke_width=3).move_to(o))
    th=pi/3; P=o+r*np.array([cos(th),sin(th),0])
    sc.add(Arrow(P+np.array([.28,-.16,0]),P+np.array([-.33,.19,0]),buff=0,
        max_tip_length_to_length_ratio=.38,color=GOLD))
    sc.add(Dot(o,color=GOLD))
    value(sc,"0",o[0]-.20,o[1]-.25,GOLD)
    value(sc,"z(t) = exp(it)",2.38,.35,WHITE)
    value(sc,"Counterclockwise • radius 1",2.49,-.36,SUB,23)

def theta(sc):
    top(sc,"Computed using n = −14,…,14","Jacobi theta: two graphs coincide")
    a=axes(sc,[.25,4.05,1],[.95,2.11,.25],"t")
    th=lambda t:sum(exp(-pi*n*n*t) for n in range(-14,15))
    ys=np.linspace(.25,4,220)
    graph(sc,a,ys,th,BLUE,6)
    for x in [.25,.5,1,2,4]:
        y=th(1/x)/sqrt(x);point(sc,a,x,y,GOLD)
        assert abs(y-th(x))<5e-14
    for x in [.25,1,2,3,4]:tick(sc,a,'x',x)
    for y in [1,1.5,2]:tick(sc,a,'y',y)
    value(sc,"θ(t): line    θ(1/t)/√t: dots",2.45,.60,SUB,23)

def gamma(sc):
    top(sc,"Computed integer values","Γ(n) = (n − 1)! for positive integers")
    a=axes(sc,[.55,5.55,1],[0,27,5],"n")
    for n in range(1,6):
        y=factorial(n-1);bar(sc,a,n,y,GOLD if n==5 else BLUE);tick(sc,a,'x',n)
        xx,yy,_=a.c2p(n,y);value(sc,y,xx,yy+.19,WHITE,24)
    for v in [0,6,12,18,24]:tick(sc,a,'y',v)

def symmetry(sc,variant):
    title={"functional":"Reflections of a hypothetical zero","rh":"Three numerical zeta zeros","density":"A fixed box right of the critical line"}[variant]
    top(sc, "Synthetic coordinates" if variant!='rh' else "Computed with mpmath · not a proof",title)
    maxy=29 if variant=='rh' else 10
    a=axes(sc,[-.15,1.15,.25],([0,maxy,5] if variant=='rh' else [-maxy,maxy,4]),"Re s")
    low=0 if variant=='rh' else -maxy
    for x in [0,.5,1]:
        line_at(sc,a.c2p(x,low),a.c2p(x,maxy),BLUE if x==.5 else EDGE,2 if x==.5 else 1,x!=.5)
        tick(sc,a,'x',x)
    if variant=='rh':
        with mp.workdps(25):
            for idx in range(1,4):
                z=mp.zetazero(idx)
                assert abs(mp.zeta(z))<mp.mpf('1e-22')
                y=float(z.imag);point(sc,a,float(z.real),y,GOLD)
                xx,yy,_=a.c2p(.5,y);value(sc,f"{y:.4f}",xx+1.15,yy,GOLD,24)
        for y in [0,10,20]:tick(sc,a,'y',y)
    elif variant=='functional':
        for y in [-8,0,8]:tick(sc,a,'y',y)
        for x,y in [(.7,8),(.3,-8),(.7,-8),(.3,8)]:point(sc,a,x,y,GOLD)
        x,y,_=a.c2p(.7,8);value(sc,"0.7 + 8i",x+.85,y-.33,GOLD,22)
        for yy in [-8,8]:line_at(sc,a.c2p(.3,yy),a.c2p(.7,yy),GOLD,1.1,True)
        for xx in [.3,.7]:line_at(sc,a.c2p(xx,-8),a.c2p(xx,8),GOLD,1.1,True)
    else:
        box=[(.60,-5),(1.0,-5),(1.0,5),(.60,5)]
        sc.add(Polygon(*(a.c2p(*p) for p in box),fill_color=GOLD,fill_opacity=.15,color=GOLD,stroke_width=2))
        x,y,_=a.c2p(.75,0);value(sc,"B",x,y,GOLD,36)
        for yy in [-5,0,5]: tick(sc,a,'y',yy)

def prings(sc):
    top(sc,"Exact location for two example series","Same radius, opposite singularities")
    o=np.array([0,-.2,0]);r=1.52
    sc.add(Circle(radius=r,color=BLUE,stroke_width=2).move_to(o))
    line_at(sc,[-4,-.2,0],[4,-.2,0]);line_at(sc,[0,-2,0],[0,1.42,0])
    sc.add(Dot(o+r*RIGHT,color=GOLD),Dot(o+r*LEFT,color=MINT))
    value(sc,"+1",1.52,-.65,GOLD);value(sc,"−1",-1.52,-.65,MINT)
    value(sc,"Σ zⁿ",3.00,.37,GOLD);value(sc,"Σ (−z)ⁿ",-3.16,.37,MINT)

def landau(sc):
    top(sc,"Computed model · α = 1/2","Mellin transform has a real pole")
    a=axes(sc,[0,2.5,.5],[0,8.2,2],"s")
    graph(sc,a,np.linspace(.625,2.5,200),lambda s:1/(s-.5))
    line_at(sc,a.c2p(.5,0),a.c2p(.5,8.2),GOLD,2,True)
    for x in [0,.5,1,1.5,2,2.5]:tick(sc,a,'x',x)
    for y in [0,2,4,6,8]:tick(sc,a,'y',y)
    value(sc,"1/(s − 1/2),  s > 1/2",2.00,.55,GOLD,25)

def ramp(sc):
    top(sc,"Computed example · fixed n = 4","The smoothing weight starts at zero")
    a=axes(sc,[0,32,4],[0,.28,.05],"y")
    graph(sc,a,np.linspace(0,32,300),lambda y:0 if y<=4 else .25-1/y)
    line_at(sc,a.c2p(0,.25),a.c2p(32,.25),GOLD,1.7,True)
    for x in [0,4,8,16,24,32]:tick(sc,a,'x',x)
    for y in [0,.1,.2,.25]:tick(sc,a,'y',y)
    point(sc,a,4,0,GOLD);point(sc,a,8,1/8,MINT)
    value(sc,"limit = 1/4",2.42,.60,GOLD)
    assert .25-1/8==1/8

def residue(sc,name,label,items):
    top(sc,name,label)
    cards(sc,items,arrow=False)
    for i,(a,b) in enumerate(items):
        assert a and b

def pnt(sc):
    top(sc,"Computed finite counts · not the asymptotic theorem","Primes in classes 1 and 3 modulo 4")
    nmax=600; sieve=[True]*(nmax+1);sieve[0]=sieve[1]=False
    for p in range(2,int(sqrt(nmax))+1):
        if sieve[p]: sieve[p*p:nmax+1:p]=[False]*len(sieve[p*p:nmax+1:p])
    a=axes(sc,[0,620,100],[0,64,10],"x")
    for mod,c in [(1,BLUE),(3,GOLD)]:
        k=0; points=[a.c2p(0,0)]
        for p in range(nmax+1):
            if sieve[p] and p%4==mod:
                points.extend([a.c2p(p,k),a.c2p(p,k+1)]);k+=1
        points.append(a.c2p(nmax,k))
        sc.add(VMobject(stroke_color=c,stroke_width=3).set_points_as_corners(points))
    for x in [0,200,400,600]:tick(sc,a,'x',x)
    for y in [0,20,40,60]:tick(sc,a,'y',y)
    value(sc,"1 mod 4: blue    3 mod 4: amber",-0.5,.95,SUB,22)

def reciprocity(sc):
    top(sc,"Exact lattice count · p = 7, q = 3","Two parity counts partition a rectangle")
    a=axes(sc,[0,3.5,1],[0,1.47,.5],"i")
    graph(sc,a,np.linspace(0,3.4,101),lambda i:3*i/7,GOLD,3)
    below=0
    for i in [1,2,3]:
        is_below=7<3*i; below+=int(is_below)
        point(sc,a,i,1,MINT if is_below else BLUE,.115);tick(sc,a,'x',i)
    tick(sc,a,'y',1)
    value(sc,"2 above, 1 below",1.40,-1.27,SUB,24)
    assert below==1

def moment(sc):
    top(sc,"Exact eigenvalues","The trace bound detects two active directions")
    a=axes(sc,[.45,3.55,1],[0,2.35,.5],"i")
    for i,y in enumerate([2,1,0],1):
        if y:bar(sc,a,i,y,MINT)
        else:point(sc,a,i,0,GOLD)
        tick(sc,a,'x',i)
    for y in [0,1,2]:tick(sc,a,'y',y)
    value(sc,"(2 + 1)² / (2² + 1²) = 1.8",1.73,.59,GOLD,27)
    assert Fraction(3**2,2**2+1)==Fraction(9,5)

def three(sc):
    top(sc,"Exact extremizer for this example","Three-lines: geometric interpolation")
    a=axes(sc,[0,1.02,.25],[0,9.7,3],"t")
    graph(sc,a,np.linspace(0,1,160),lambda t:9**t,MINT)
    for x,y in [(0,1),(.5,3),(1,9)]:
        point(sc,a,x,y,GOLD);tick(sc,a,'x',x)
    for y in [1,3,9]:tick(sc,a,'y',y)
    value(sc,"F(z) = exp(z log 9)",-.13,.91,GOLD,25)

def cutoff(sc):
    top(sc,"Computed with all other factors held fixed","The reciprocal of the lift count")
    a=axes(sc,[1.7,8.12,1],[0,.55,.125],"k")
    fn=lambda k:2**(-k/2)
    for i in range(2,9):
        x=2**i; y=1/np.ceil(sqrt(x))
        tick(sc,a,'x',i)
        point(sc,a,i,y,GOLD)
        assert 0<y<=fn(i)+1e-14
    graph(sc,a,np.linspace(2,8,200),fn,BLUE)
    for y in [0,.125,.25,.5]:tick(sc,a,'y',y)
    value(sc,"x = 2ᵏ",3.30,.69,WHITE,27)
    value(sc,"line: 1/√x",3.30,.22,BLUE,24)
    value(sc,"dots: 1/ceil(√x)",3.25,-.21,GOLD,24)

def special(sc,id):
    if id=="fta":
        residue(sc,"Exact factorization","84 = 2² × 3 × 7",[("2","exponent 2"),("3","exponent 1"),("7","exponent 1")])
    elif id=="mod":
        residue(sc,"Exact values on units modulo 4","A nontrivial character sums to zero",[("χ(1) = +1","unit 1"),("χ(3) = −1","unit 3"),("sum = 0","orthogonality")])
    elif id=="spectral":
        residue(sc,"Exact diagonal matrix","diag(3, 0, −2) has rank 2",[("λ₁ = 3","active"),("λ₂ = 0","kernel"),("λ₃ = −2","active")])
    elif id=="inert":
        residue(sc,"Example over the Gaussian integers","Split, inert, or ramified?",[("p = 5","split"),("p = 3","inert"),("p = 2","ramified")])
    elif id=="gauss":
        top(sc,"Exact example · character modulo 4","Two imaginary summands give τ = 2i")
        o=np.array([-2.5,-1.65,0]); k=.94
        line_at(sc,o+1.6*LEFT,o+1.6*RIGHT);line_at(sc,o,o+2.75*UP)
        for i in range(2):
            x=o+np.array([0,i*k,0])
            sc.add(Arrow(x,x+np.array([0,k,0]),buff=0,color=BLUE if i==0 else GOLD,stroke_width=4))
        value(sc,"i",o[0]-.38,o[1]+k,BLUE);value(sc,"2i",o[0]-.46,o[1]+2*k,GOLD)
        value(sc,"χ(1)eⁱπᐟ² = i",2.32,.40,WHITE)
        value(sc,"χ(3)e³ⁱπᐟ² = i",2.32,-.35,WHITE)
    elif id=="prime-rem":
        top(sc,"Toy inert-prime filter · before the Q congruence","Only odd powers survive for an inert p")
        a=axes(sc,[.55,5.55,1],[0,2.45,.5],"h")
        for h in range(1,6):
            v=1-(-1)**h
            if v:bar(sc,a,h,v,BLUE)
            else:point(sc,a,h,0,GOLD)
            tick(sc,a,'x',h)
        for y in [0,1,2]:tick(sc,a,'y',y)
        value(sc,"1 − (−1)ʰ",2.6,.84,GOLD)
    elif id=="no-cancel":
        top(sc,"Toy residues · not observed L-function zeros","Opposite signs can cancel at one point")
        cards(sc,[("−2","untwisted pole"),("+2","twisted pole"),("0","total at ρ")])
        value(sc,"Choose a twist with no pole at ρ: total stays −2",0,-1.78,MINT,25)
    elif id=="cheby":
        residue(sc,"Exact divisibility example","84 = 12 × 7",[("log 84","total size"),("log 12","forced part"),("log 7","remaining part")])
    elif id=="hensel":
        top(sc,"Exact lift · x² − 2","The root 3 modulo 7 lifts to 10 modulo 49")
        cards(sc,[("3² − 2 = 7","root mod 7"),("10 = 3 + 7","same root mod 7"),("10² − 2 = 98","root mod 49")])
        assert (10*10-2)%49==0 and 10%7==3
    elif id=="cm":
        residue(sc,"Conceptual map · not a numerical valuation","Where CM gives divisibility",[("CM model","theta derivatives"),("Inert place","local formal group"),("Valuation","forced prime powers")])
    elif id=="period":
        top(sc,"Exact norm identity · j = 0,…,4","Gaussian squared norms are factorials")
        a=axes(sc,[-.45,4.55,1],[0,27,6],"j")
        for j in range(5):
            y=factorial(j);bar(sc,a,j,y,BLUE);tick(sc,a,'x',j);xx,yy,_=a.c2p(j,y);value(sc,y,xx,yy+.20,GOLD,24)
        for y in [0,6,12,18,24]:tick(sc,a,'y',y)
    elif id=="seesaw":
        top(sc,"Exact finite-sum analogue · not the seesaw proof","Both summation orders give 10")
        cards(sc,[("2   1","row 1 → 3"),("3   4","row 2 → 7"),("5 + 5 = 10","sum by columns")])
        assert (2+1)+(3+4)==(2+3)+(1+4)==10
    elif id=="product":
        top(sc,"Exact rational example · a = 12/5","Local factors multiply to one")
        cards(sc,[("12/5","infinite place"),("1/4","prime 2"),("1/3","prime 3"),("5","prime 5")],arrow=False)
        assert Fraction(12,5)*Fraction(1,4)*Fraction(1,3)*5==1
    elif id=="height":
        top(sc,"Exact basis scaling · 2D","Triple one basis vector")
        for x,w,h,c in [(-3.0,1.07,1.07,BLUE),(2.3,3.21,1.07,GOLD)]:
            r=Rectangle(width=w,height=h,color=c,fill_color=c,fill_opacity=.19).move_to([x,-.17,0]);sc.add(r)
        value(sc,"area 1  ·  det G = 1",-3,-1.23,BLUE,22)
        value(sc,"area 3  ·  det G = 9",2.3,-1.23,GOLD,22)
    elif id=="euler-systems":
        top(sc,"Conceptual map · no L-values evaluated","Local estimates feed a global ledger")
        cards(sc,[("Choose twists","one local place at a time"),("Compare lattices","special values and denominators"),("Combine","product-formula ledger")])
    elif id=="A":
        top(sc,"Toy logarithmic ledger","A fixed gain accumulates additively")
        a=axes(sc,[0,5.55,1],[0,11.4,2],"m")
        for k in range(1,6):
            bar(sc,a,k,2*k,GOLD if k==5 else BLUE);tick(sc,a,'x',k)
        for y in [0,2,6,10]:tick(sc,a,'y',y)
        value(sc,"2m",.54,.83,GOLD,27)
    elif id=="B":
        top(sc,"Exact threshold example","D = 100, b = 10: at least 96 directions")
        for i in range(100):
            x=-3.8+(i%20)*.40;y=.93-(i//20)*.43;c=BLUE if i<96 else EDGE
            sc.add(Rectangle(width=.29,height=.28,color=c,stroke_width=1.2,fill_color=c,fill_opacity=.75 if i<96 else .13).move_to([x,y,0]))
        value(sc,"shaded: 96",0,-1.30,GOLD,27)
        assert (1-Fraction(4,100))*100==96
    elif id=="C":
        top(sc,"Structural schematic · no numerical bounds","Theorem C: one common baseline")
        cards(sc,[("Complete basis","add few directions"),("Local twists","control denominators"),("Lower bound","D(h − 3E) ≤ c + 2δ")])
    elif id=="sandwich":
        top(sc,"Toy substitution · not proof parameters","The signed h-term can only help")
        cards(sc,[("−12","(n − D)h"),("+78","(3D + n)E"),("+2","2δ"),("68","sum")])
        value(sc,"n = 9, D = 10, h = 12, E = 2, δ = 1",0,-1.65,SUB,25)
        assert (9-10)*12+(3*10+9)*2+2==68
    elif id=="mobius":
        top(sc,"Exact divisor sum · n = 6","1 − 1 − 1 + 1 = 0")
        cards(sc,[("μ(1) = +1","divisor 1"),("μ(2) = −1","divisor 2"),("μ(3) = −1","divisor 3"),("μ(6) = +1","divisor 6")],arrow=False)
    else:
        raise KeyError(id)

FUN={
 "geo":geo,"calculus":calculus,"polar":lambda s:gaussian(s,"polar"),"cs":lambda s:vectors(s,"cs"),
 "gram":lambda s:vectors(s,"gram"),"balance":balance,"taylor":taylor,"euler":euler,
 "poisson":lambda s:gaussian(s,"poisson"),"cauchy":cauchy,"theta":theta,"gamma":gamma,
 "functional":lambda s:symmetry(s,"functional"),"pringsheim":prings,"landau":landau,
 "mellin":ramp,"pnt":pnt,"density":lambda s:symmetry(s,"density"),"moment":moment,
 "square-root":cutoff,"rh":lambda s:symmetry(s,"rh"),"reciprocity":reciprocity,"three-lines":three
}
SPECIAL="fta mod spectral inert gauss prime-rem no-cancel cheby hensel cm period seesaw product height euler-systems A B C sandwich mobius".split()
for n in SPECIAL:
    FUN[n]=lambda sc,n=n:special(sc,n)

class Figure(Scene):
    def __init__(self,id): self.id=id; super().__init__()
    def construct(self): FUN[self.id](self)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=Path("docs/manim"))
    parser.add_argument("ids",nargs="*")
    args=parser.parse_args(); out=args.out.resolve();out.mkdir(exist_ok=True,parents=True)
    ids=args.ids or sorted(FUN)
    from PIL import Image
    with tempfile.TemporaryDirectory(prefix="rh-manim-") as tx:
        for id in ids:
            opt={"media_dir":tx,"images_dir":tx,"text_dir":str(Path(tx)/"text"),
                "pixel_width":1056,"pixel_height":500,"frame_width":12.88,
                "frame_height":6.1,"background_color":BG,"write_to_movie":False,
                "save_last_frame":True,"progress_bar":"none","disable_caching":True,
                "output_file":id,"verbosity":"WARNING"}
            with tempconfig(opt):
                Figure(id).render()
            f=Path(tx)/f"{id}.png"
            if not f.is_file():
                matches=list(Path(tx).rglob(id+"*.png"))
                if len(matches)!=1: raise FileNotFoundError(str(matches))
                f=matches[0]
            with Image.open(f) as pic:
                pic.convert("RGB").save(out/f"{id}.webp","WEBP",quality=92,method=4)
            print(id,flush=True)
if __name__=='__main__':main()
