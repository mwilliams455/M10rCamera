"""Planckian locus helpers (Kim et al. cubic approximation) and CCT/Duv in CIE 1960 uv."""
import numpy as np
def planck_xy(T):
    # CIE 1931 2deg via Kim et al. cubic spline approximation
    if T<4000: x=-0.2661239e9/T**3-0.2343589e6/T**2+0.8776956e3/T+0.179910
    else: x=-3.0258469e9/T**3+2.1070379e6/T**2+0.2226347e3/T+0.240390
    if T<2222: y=-1.1063814*x**3-1.34811020*x**2+2.18555832*x-0.20219683
    elif T<4000: y=-0.9549476*x**3-1.37418593*x**2+2.09137015*x-0.16748867
    else: y=3.0817580*x**3-5.87338670*x**2+3.75112997*x-0.37001483
    return np.array([x,y])
def uv(xy):
    x,y=xy; d=-2*x+12*y+3; return np.array([4*x/d,6*y/d])
def cct_duv(xy):
    best=None
    for T in np.arange(1667,25000,5.0):
        d=np.linalg.norm(uv(xy)-uv(planck_xy(T)))
        if best is None or d<best[1]: best=(T,d)
    T=best[0]; p=uv(planck_xy(T)); q=uv(xy)
    # sign: above the locus (green side, larger v) is positive
    s=1.0 if q[1]>=p[1] else -1.0
    return T, s*best[1]
def xy_of(XYZ): return XYZ[:2]/XYZ.sum()
