"""Blender kit of badge-free road vehicles common in Germany, for the traffic simulation.

No emblems, model names or brand lettering are modelled. Run inside Blender
(or `blender -b --python tools/build-german-road-vehicles.py -- out.blend`).

Working axes: x = right, s = forward, z = up, metres. Blender output faces -Y,
so a plain glTF export faces +Z like the traffic code expects.
Shells are stacks of horizontal outlines; windows, lamps, grilles and shut
lines are drawn as flat outlines and projected onto the shell.
"""
import bpy, math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

def mat(name, c, metal=0., rough=.5, emit=0., coat=0.):
    name = 'Vehicle · '+name
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = (*c, 1)
    return m

def materials():
    return dict(
        glass=mat('Tinted glass', (.012, .017, .022), .3, .07), trim=mat('Dark trim', (.022, .024, .027), 0, .6),
        gloss=mat('Gloss black', (.008, .008, .01), 0, .15), metal=mat('Bright metal', (.62, .64, .66), .9, .25),
        plate=mat('Number plate', (.86, .87, .85), 0, .45), band=mat('Number plate band', (.01, .06, .42), 0, .45),
        head=mat('Headlamp lens', (.88, .91, .95), .1, .12, .35), tail=mat('Tail lamp lens', (.42, .008, .010), .1, .2, .12),
        amber=mat('Indicator lens', (.85, .28, .02), 0, .25), tyre=mat('Tyre rubber', (.014, .014, .015), 0, .9),
        rim=mat('Wheel alloy', (.50, .52, .54), .85, .3), seam=mat('Shut lines', (.006, .006, .007), 0, .8))

def curve(pts):
    "monotone cubic through (a, b) points"
    P = sorted(pts); n = len(P)
    d = [(P[i+1][1]-P[i][1])/(P[i+1][0]-P[i][0]) for i in range(n-1)]
    m = [d[0]]+[0 if d[i-1]*d[i] <= 0 else 2*d[i-1]*d[i]/(d[i-1]+d[i]) for i in range(1, n-1)]+[d[-1]]
    def f(a):
        if a <= P[0][0]: return P[0][1]
        if a >= P[-1][0]: return P[-1][1]
        i = next(k for k in range(n-1) if a <= P[k+1][0]); h = P[i+1][0]-P[i][0]; t = (a-P[i][0])/h
        return (P[i][1]*(1+2*t)*(1-t)**2+P[i+1][1]*t*t*(3-2*t)+h*t*(1-t)*(m[i]*(1-t)-m[i+1]*t))
    return f
def ss(a, b, x): t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)
def rng(a, b, n): return [a+(b-a)*i/n for i in range(n+1)]

def rounded(pts, r=.03, k=3):
    "closed outline with rounded corners; a point may carry its own radius"
    o = []; n = len(pts)
    for i in range(n):
        a, b, c = V(pts[i-1][:2]), V(pts[i][:2]), V(pts[(i+1) % n][:2]); q = pts[i][2] if len(pts[i]) > 2 else r
        u, w = a-b, c-b; q = min(q, u.length*.45, w.length*.45)
        if q < 1e-4: o.append(tuple(b)); continue
        p, e = b+u.normalized()*q, b+w.normalized()*q
        o += [tuple(p*(1-t)**2+b*2*t*(1-t)+e*t*t) for t in rng(0, 1, k)]
    return o
def inside(p, poly):
    r = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:]+poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1-x0)*(p[1]-y0)/(y1-y0)+x0: r = not r
    return r
def seg(p, a, b):
    d = V(b)-V(a); t = min(1, max(0, (V(p)-V(a)).dot(d)/(d.dot(d)+1e-12))); return (V(p)-V(a)-d*t).length
def shrink(poly, k):
    "outline moved inwards by k metres"
    n = len(poly); area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(poly, poly[1:]+poly[:1])); g = 1 if area > 0 else -1; o = []
    for i in range(n):
        a, b, c = V(poly[i-1]), V(poly[i]), V(poly[(i+1) % n]); t = ((b-a).normalized() if (b-a).length > 1e-6 else V((0, 0)))+((c-b).normalized() if (c-b).length > 1e-6 else V((0, 0)))
        t = t.normalized() if t.length > 1e-6 else V((1, 0)); o.append(tuple(b+V((-t.y, t.x))*k*g))
    return o

class Vehicle:
    def __init__(self, name, M):
        self.name = name; self.M = M; self.B = {}; self.shell = []; self.wheels = []
    # --- raw geometry -----------------------------------------------------
    def add(self, m, vs, fs, smooth=True):
        b = self.B.setdefault(m, ([], [], [])); o = len(b[0]); b[0].extend(V(v) for v in vs); b[1].extend(tuple(o+i for i in f) for f in fs); b[2].extend([smooth]*len(fs))
    def grid(self, m, rows, closed=False, shell=False, out=None):
        n = len(rows[0]); vs = [V(p) for r in rows for p in r]; fs = []
        for i in range(len(rows)-1):
            for j in range(n if closed else n-1):
                k = (j+1) % n; f = [i*n+j, i*n+k, (i+1)*n+k, (i+1)*n+j]; q = []
                for a in f:
                    if all((vs[a]-vs[b]).length > 1e-5 for b in q): q.append(a)
                if len(q) < 3: continue
                nrm = sum(((vs[q[t]]-vs[q[0]]).cross(vs[q[t+1]]-vs[q[0]]) for t in range(1, len(q)-1)), V())
                c = sum((vs[t] for t in q), V())/len(q)
                if nrm.dot(out(c)) < 0: q = q[::-1]
                fs.append(q)
        if shell: self.shell.append((m, vs, fs))
        else: self.add(m, vs, fs)
    def box(self, m, x0, x1, s0, s1, z0, z1, r=.02):
        "bevelled block"
        r = min(r, (x1-x0)/2.01, (s1-s0)/2.01, (z1-z0)/2.01); c = V(((x0+x1)/2, (s0+s1)/2, (z0+z1)/2)); h = V(((x1-x0)/2, (s1-s0)/2, (z1-z0)/2))
        if r < .004:
            vs = [c+V((h.x*a, h.y*b, h.z*d)) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]; fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            self.add(m, vs, fs, False); return
        vs = []; idx = {}
        for a in (-1, 1):
            for b in (-1, 1):
                for d in (-1, 1):
                    for k in range(3):
                        p = V((h.x*a, h.y*b, h.z*d)); q = V((r*a, r*b, r*d)); q[k] = 0; idx[a, b, d, k] = len(vs); vs.append(c+p-q)
        fs = []
        for k in range(3):
            u, w = (k+1) % 3, (k+2) % 3
            for g in (-1, 1):
                f = []
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): e = [0, 0, 0]; e[k] = g; e[u] = i; e[w] = j; f.append(idx[(*e, k)])
                fs.append(f if g > 0 else f[::-1])
            for i in (-1, 1):
                for j in (-1, 1):
                    def id_(t, kk): e = [0, 0, 0]; e[k] = t; e[u] = i; e[w] = j; return idx[(*e, kk)]
                    f = [id_(-1, u), id_(1, u), id_(1, w), id_(-1, w)]; fs.append(f if i*j < 0 else f[::-1])
        for a in (-1, 1):
            for b in (-1, 1):
                for d in (-1, 1): f = [idx[a, b, d, k] for k in range(3)]; fs.append(f if a*b*d > 0 else f[::-1])
        self.add(m, vs, fs, False)
    def sym(self, m, x0, x1, *a, **k): self.box(m, x0, x1, *a, **k); self.box(m, -x1, -x0, *a, **k)
    def tube(self, m, pts, r, n=8, caps=True):
        P = [V(p) for p in pts]; rows = []; ref = None
        for i, p in enumerate(P):
            t = (P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized(); u = t.cross(V((0, 0, 1)) if abs(t.z) < .9 else V((1, 0, 0))).normalized()
            if ref and u.dot(ref) < 0: u = -u
            ref = u; w = t.cross(u); q = r[i] if isinstance(r, (list, tuple)) else r
            rows.append([p+(u*math.cos(a)+w*math.sin(a))*q for a in [2*math.pi*j/n for j in range(n)]])
        vs = [v for r_ in rows for v in r_]; fs = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(rows)-1) for j in range(n)]
        if caps: fs += [tuple(range(n))[::-1], tuple((len(rows)-1)*n+j for j in range(n))]
        self.add(m, vs, fs)
    def blob(self, m, c, h, e=.55, n=10, k=6, flat=None):
        "rounded pebble shape for mirrors and pods; flat(p) may reshape it"
        f = lambda t: math.copysign(abs(t)**e, t); rows = []
        for i in range(k+1):
            a = math.pi*(i/k-.5); rows.append([V((h[0]*f(math.cos(a))*f(math.cos(b)), h[1]*f(math.cos(a))*f(math.sin(b)), h[2]*f(math.sin(a)))) for b in [2*math.pi*j/n for j in range(n)]])
        c = V(c); rows = [[c+(flat(p) if flat else p) for p in r] for r in rows]
        self.grid(m, rows, True, out=lambda p: p-c)
    # --- shells -----------------------------------------------------------
    def lower(self, W, Sf, Sr, shoulder, axles, R, sill=.20, side=None, front=None, rear=None, nf=6., nr=6., bow=.07, bowr=.05, crown=.07, arch=.055, m='paint', cabin=None, hoodcrown=None):
        "car body below the belt line, with wheel arches cut into its lower edge"
        side = curve(side); front = curve(front); rear = curve(rear); sh = curve(shoulder); c = (Sf+Sr)/2; L = (Sf-Sr)/2; ar = R+arch
        cut = 2**(-1/nf); cutr = 2**(-1/nr); T = [('R', x) for x in rng(0, cutr, 9)][:-1]
        S = set(rng(c-L*cutr, c+L*cut, 26))
        for a in axles:
            S = {s for s in S if abs(s-a) > ar+.02} | {a+ar*math.cos(t) for t in rng(0, math.pi, 14)} | {a-ar-.006, a+ar+.006}
        T += [('S', (s-c)/L) for s in sorted(S) if c-L*cutr <= s <= c+L*cut]+[('F', x) for x in rng(cut, 0, 9)][1:]
        def low(s):
            d = min(abs(s-a) for a in axles); return max(sill, R+math.sqrt(ar*ar-d*d)) if d < ar else sill
        hc = curve(hoodcrown) if hoodcrown else (lambda s: crown)
        def P(t, v, g):
            k, q = t; n = nr if (k == 'R' or (k == 'S' and q < 0)) else nf
            if k == 'S': x, l = (1-abs(q)**n)**(1/n), q
            else: x, l = q, (1-q**n)**(1/n)*(1 if k == 'F' else -1)
            s = c+L*l; z1 = sh(s)+hc(s)*(1-x*x); lo = low(s) if k == 'S' else sill; z = lo+(z1-lo)*v; e = (z-sill)/(z1-sill)
            w = ss(.72, .97, abs(l)); f = front(e)+bow*x*x if l > 0 else rear(e)+bowr*x*x
            return V((g*(W*x-side(e)*min(1, x*1.1)), s-math.copysign(f*w, l), z))
        rows_v = [0, .06, .16, .30, .44, .56, .68, .78, .87, .94, .98, 1]; full = [(t, 1) for t in T]+[(t, -1) for t in T[-2:0:-1]]
        mid = lambda p: V((p.x, (p.y-min(max(p.y, Sr+.5), Sf-.5))*2, 0.)); self.grid(m, [[P(t, v, g) for t, g in full] for v in rows_v], True, True, mid)
        ring = [P(t, 1, g) for t, g in full]; rows = []
        for q in (0, .05, .16, .34, .56, .78, 1):
            r = []
            for p, (t, g) in zip(ring, full):
                x = abs(t[1]) if t[0] != 'S' else (1-abs(t[1])**(nf if t[1] > 0 else nr))**(1/(nf if t[1] > 0 else nr))
                r.append(V((p.x*(1-q), p.y, p.z+hc(p.y)*x*x*(1-(1-q)**2))))
            rows.append(r)
        self.grid(m, rows, True, True, lambda p: V((0, 0, 1)))
        # shadowed wheel wells and a flat floor
        wa = math.asin(min(1, max(0, (R-sill-.02)/ar)))
        for a in axles:
            for g in (1, -1): self.grid('seam', [[V((g*x, a+(ar-.004)*math.cos(t), R+(ar-.004)*math.sin(t))) for t in rng(-wa, math.pi+wa, 14)] for x in (W-.115, W-.42)], out=lambda p, a=a: V((0, a-p.y, R-p.z)))
            for g in (1, -1): self.grid('seam', [[V((g*(W-.42), a+k*ar*math.cos(t), R+k*ar*math.sin(t))) for t in rng(-wa, math.pi+wa, 14)] for k in (.99, 0)], out=lambda p, g=g: V((g, 0, 0)))
        ends = sorted(axles); spans = [(Sr+.30, ends[0]-ar, .34)]+[(a+ar, b-ar, .13) for a, b in zip(ends, ends[1:])]+[(ends[-1]+ar, Sf-.34, .34)]
        for a, b, k in spans: self.box('trim', -(W-k), W-k, a, b, sill+.005, sill+.12, .03)
        self.edge = lambda s: P(('S', (s-c)/L), 0, 1).x
        self.dim = dict(W=W, Sf=Sf, Sr=Sr, sh=sh, axles=axles, R=R, ar=ar, sill=sill, P=P)
        # wheel arch lip
        for a in axles:
            for g in (1, -1):
                o = []; i = []
                for t in rng(0, math.pi, 18):
                    s = a+ar*math.cos(t); p = P(('S', (s-c)/L), 0, g); o.append(p); i.append(p-V((g*.10, 0, 0)))
                self.grid(m, [o, i], out=lambda p, a=a: V((0, a-p.y, R-p.z)))
    def stack(self, front, rear, width, nf=4., nr=4.5, bow=.10, bowr=.04, crown=.05, zs=None, m='paint', drop=None, close=True, nx=8, ns=16, crownend=0.):
        "closed shell from horizontal outlines: front, rear and half width given over height"
        f, r, w = curve(front), curve(rear), curve(width); zs = zs or sorted({p[0] for p in front} | {p[0] for p in width}); d = curve(drop) if drop else (lambda s: 0); z0, z1 = zs[0], zs[-1]
        self.toplevel = len(self.shell); self.top = dict(f=f, r=r, w=w, z0=z0, z1=z1)
        def ring(z):
            cut, cutr = 2**(-1/nf), 2**(-1/nr); c, L = (f(z)+r(z))/2, (f(z)-r(z))/2; H = []
            for x in rng(0, cutr, nx)[:-1]: H.append((x, -(1-x**nr)**(1/nr)))
            for q in rng(-cutr, cut, ns): n = nf if q > 0 else nr; H.append(((1-abs(q)**n)**(1/n), q))
            for x in rng(cut, 0, nx)[1:]: H.append((x, (1-x**nf)**(1/nf)))
            H = [(x, l) for x, l in H]+[(-x, l) for x, l in H[-2:0:-1]]; o = []
            for x, l in H:
                b = ss(.5, .98, abs(l))*x*x*(bow if l > 0 else -bowr); s = c+L*l-b; o.append(V((w(z)*x, s, z+d(s)*(z-z0)/(z1-z0))))
            return o
        rows = [ring(z) for z in zs]
        if close:
            c0 = (f(z1)+r(z1))/2; L0 = (f(z1)-r(z1))/2
            for p in rows[-1]: p.z += crown*(1-min(1, abs(p.x/w(z1)))**2.4)*(1-(1-crownend)*min(1, abs((p.y-c0)/L0))**3)
        cc = lambda p: V((p.x/w(min(max(p.z, z0), z1)), (p.y-(f(min(max(p.z, z0), z1))+r(min(max(p.z, z0), z1)))/2)/(f(z0)-r(z0))*2, .25*(p.z > (z0+z1)/2)))
        self.grid(m, rows, True, True, cc)
        if close:
            t = rows[-1]; c = (f(z1)+r(z1))/2; L = (f(z1)-r(z1))/2; fill = []; dome = lambda x, l: crown*(1-min(1, abs(x))**2.4)*(1-(1-crownend)*min(1, abs(l))**3)
            for q in (0, .06, .18, .38, .62, .84, 1): fill.append([V((p.x*(1-q), p.y, p.z+dome(p.x*(1-q)/w(z1), (p.y-c)/L)-dome(p.x/w(z1), (p.y-c)/L))) for p in t])
            self.grid(m, fill, True, True, lambda p: V((0, 0, 1)))
    # --- projected details ------------------------------------------------
    def bake(self):
        "weld all shells into one triangle set with smooth normals for cutting and casting"
        self.tv = []; self.tf = []; self.tn = []; self.src = []; vs = []; fs = []
        for k, (m, v, f) in enumerate(self.shell):
            key = {}; n = {}
            ids = [key.setdefault(tuple(round(q, 4) for q in p), i) for i, p in enumerate(v)]
            for j, q in enumerate(f):
                nn = sum(((v[q[t]]-v[q[0]]).cross(v[q[t+1]]-v[q[0]]) for t in range(1, len(q)-1)), V())
                for i in q: n[ids[i]] = n.get(ids[i], V())+nn
            o = len(vs); vs += v; self.tn += [n.get(i, V((0, 0, 1))).normalized() if n.get(i, V()).length > 1e-9 else V((0, 0, 1)) for i in ids]
            for j, q in enumerate(f):
                for t in range(1, len(q)-1): fs.append((o+q[0], o+q[t], o+q[t+1])); self.src.append((k, j))
        self.tv, self.tf = vs, fs; self.tree = BVHTree.FromPolygons(vs, fs); self.gone = {}
    def cast(self, view, p, off=.0):
        a, b = p
        o, d = {'F': (V((a, 12, b)), V((0, -1, 0))), 'R': (V((a, -14, b)), V((0, 1, 0))), 'S': (V((6, a, b)), V((-1, 0, 0))), 'L': (V((-6, a, b)), V((1, 0, 0))), 'T': (V((a, b, 8)), V((0, 0, -1)))}[view]
        h, n, i, l = self.tree.ray_cast(o, d)
        if h is None:
            g = o+d*(12-(self.dim['Sf']-.25) if view == 'F' else 14+(self.dim['Sr']+.25) if view == 'R' else 5.2 if view in 'SL' else 7); h, n, i, l = self.tree.find_nearest(g)
            q = {'F': V((a, h.y, b)), 'R': V((a, h.y, b)), 'S': V((h.x, a, b)), 'L': V((h.x, a, b)), 'T': V((a, b, h.z))}[view]; h = q
        if n.dot(d) > 0: n = -n
        return h+n*off*.6-d*off*.4
    AX = {'F': (0, 2, 1, 1), 'R': (0, 2, 1, -1), 'S': (1, 2, 0, 1), 'L': (1, 2, 0, -1), 'T': (0, 1, 2, 1)}
    def sheet(self, m, view, poly, off, cut=False, face=.12, top=False, deep=0):
        "cut an outline out of the shell: every shell triangle keeps the part inside the outline"
        a, b, c, sg = self.AX[view]; x0, x1 = min(p[0] for p in poly), max(p[0] for p in poly); y0, y1 = min(p[1] for p in poly), max(p[1] for p in poly); vs = []; fs = []
        for ti, f in enumerate(self.tf):
            if top and self.src[ti][0] < self.toplevel: continue
            T = [self.tv[i] for i in f]
            if deep and (max(p.y for p in T) < self.dim['Sf']-deep if view == 'F' else min(p.y for p in T) > self.dim['Sr']+deep): continue
            if max(p[a] for p in T) < x0 or min(p[a] for p in T) > x1 or max(p[b] for p in T) < y0 or min(p[b] for p in T) > y1: continue
            n = (T[1]-T[0]).cross(T[2]-T[0])
            if n.length < 1e-10 or n.normalized()[c]*sg < face: continue
            mid = (T[0]+T[1]+T[2])/3; seen = top
            for t in () if top else (mid, *(mid*.04+p*.96 for p in T)):
                o = V(t); o[c] = 12*sg; d = V((0, 0, 0)); d[c] = -sg; h = self.tree.ray_cast(o, d)[0]
                if h is not None and abs(h[c]-t[c]) < .02: seen = True; break
            if not seen: continue
            P = [(p[a], p[b]) for p in T]; ar = (P[1][0]-P[0][0])*(P[2][1]-P[0][1])-(P[2][0]-P[0][0])*(P[1][1]-P[0][1])
            if abs(ar) < 1e-9: continue
            q = [tuple(p) for p in poly]; g = 1 if ar > 0 else -1; whole = True
            for i in range(3):
                u, w = P[i], P[(i+1) % 3]; e = lambda p: g*((w[0]-u[0])*(p[1]-u[1])-(w[1]-u[1])*(p[0]-u[0])); r = []
                for p, t in zip(q, q[1:]+q[:1]):
                    ep, et = e(p), e(t)
                    if ep >= 0: r.append(p)
                    if (ep > 0 > et) or (ep < 0 < et): k = ep/(ep-et); r.append((p[0]+(t[0]-p[0])*k, p[1]+(t[1]-p[1])*k))
                q = r
                if len(q) < 3: break
            if len(q) < 3: continue
            pa = abs(sum(p[0]*t[1]-t[0]*p[1] for p, t in zip(q, q[1:]+q[:1])))
            if pa < 1e-8: continue
            if cut and pa > abs(ar)*.9999: self.gone.setdefault(self.src[ti], 0); self.gone[self.src[ti]] += 1
            N = [self.tn[i] for i in f]; idx = []
            for p in q:
                l1 = ((p[0]-P[0][0])*(P[2][1]-P[0][1])-(P[2][0]-P[0][0])*(p[1]-P[0][1]))/ar; l2 = ((P[1][0]-P[0][0])*(p[1]-P[0][1])-(p[0]-P[0][0])*(P[1][1]-P[0][1]))/ar; l0 = 1-l1-l2
                idx.append(len(vs)); vs.append(T[0]*l0+T[1]*l1+T[2]*l2+(N[0]*l0+N[1]*l1+N[2]*l2).normalized()*off)
            fs.append(idx if (sum(p[0]*t[1]-t[0]*p[1] for p, t in zip(q, q[1:]+q[:1])) > 0) == (g > 0) else idx[::-1])
        self.add(m, vs, fs)
    def both(self, view, xs, mirror=True):
        return ('S', 'L') if view == 'S' else (view, view+'-') if mirror and min(xs) > 1e-3 else (view,)
    def patch(self, m, view, poly, off=.005, step=0, cut=False, r=None, mirror=True, top=False):
        "filled outline laid on the shell; side and off-centre outlines are mirrored to the other side"
        poly = [tuple(p[:2]) for p in (rounded(poly, r) if r is not None else poly)]
        for w in self.both(view, [p[0] for p in poly], mirror): self.sheet(m, w[0], [(-p[0], p[1]) for p in poly][::-1] if w.endswith('-') else poly, off, cut, top=top, deep=.30 if view in 'FR' and 'P' in self.dim and max(p[1] for p in poly) < .62 else 0)
    def line(self, m, view, pts, w=.008, off=.004, closed=False, step=.07, mirror=True):
        "thin ribbon along a drawn line"
        P = [V(p[:2]) for p in pts]; P = P+[P[0]] if closed else P; Q = []
        for a, b in zip(P, P[1:]): n = max(1, math.ceil((b-a).length/step)); Q += [a.lerp(b, k/n) for k in range(n)]
        Q.append(P[-1])
        L_, R_ = [], []
        for i, p in enumerate(Q):
            a = Q[i-1] if i else (Q[-2] if closed else p); b = Q[i+1] if i+1 < len(Q) else (Q[1] if closed else p); t = (b-a).normalized(); n = V((-t.y, t.x))*w/2; L_.append(tuple(p+n)); R_.append(tuple(p-n))
        for k in self.both(view, [p.x for p in Q], mirror):
            f = -1 if k.endswith('-') else 1
            for i in range(len(Q)-1): self.sheet(m, k[0], [(q[0]*f, q[1]) for q in (R_[i], R_[i+1], L_[i+1], L_[i])], off)
    def plate(self, end, z, w=.52, h=.11):
        view = 'F' if end > 0 else 'R'; s = max((self.cast(view, (x, z+q)).y*end for x in (-w/2, 0, w/2) for q in (-h/2, h/2)))*end; g = end
        self.box('trim', -w/2-.012, w/2+.012, *sorted((s-g*.05, s+g*.016)), z-h/2-.012, z+h/2+.012, .004); self.box('plate', -w/2, w/2, *sorted((s, s+g*.022)), z-h/2, z+h/2, .0)
        x = g*(w/2-.022); self.box('band', x-.021, x+.021, *sorted((s, s+g*.0245)), z-h/2+.002, z+h/2-.002, .0)
    # --- wheels -----------------------------------------------------------
    def wheel(self, x, s, R, w, style='five', dual=False): self.wheels.append((x, s, R, w, style, dual))
    # --- output -----------------------------------------------------------
    def build(self, paint, at=(0, 0, 0), col=None, note=''):
        for k, (m, vs, fs) in enumerate(self.shell): self.add(m, vs, [f for j, f in enumerate(fs) if self.gone.get((k, j), 0) < len(f)-2])
        c = bpy.data.collections.new(self.name); (col or bpy.context.scene.collection).children.link(c)
        root = bpy.data.objects.new(self.name, None); c.objects.link(root); root.empty_display_size = .4; root.location = at; root['forward'] = 'local -Y (glTF +Z)'; root['units'] = 'metres'
        if note: root['type'] = note
        M = dict(self.M); M['paint'] = paint if not isinstance(paint, dict) else paint['paint']
        if isinstance(paint, dict): M.update(paint)
        W = lambda p: (-p[0], -p[1], p[2]); names = dict(paint='Paint', glass='Glass', trim='Trim', gloss='Gloss black', metal='Bright metal', plate='Plates', band='Plate bands', head='Headlamps', tail='Tail lamps', amber='Indicators', seam='Shut lines')
        for m, (vs, fs, sm) in self.B.items():
            me = bpy.data.meshes.new(self.name+' · '+names.get(m, m)); used = {}; V_ = []; F_ = []
            for f in fs:
                g = []
                for i in f:
                    k = tuple(round(q, 5) for q in vs[i])
                    if k not in used: used[k] = len(V_); V_.append(W(vs[i]))
                    g.append(used[k])
                g = list(dict.fromkeys(g)); F_.append(g if len(g) > 2 else None)
            S_ = [s for s, g in zip(sm, F_) if g]; F_ = [g for g in F_ if g]
            me.from_pydata(V_, [], F_); me.validate(); me.materials.append(M[m])
            if len(me.polygons) == len(S_): me.polygons.foreach_set('use_smooth', S_)
            me.set_sharp_from_angle(angle=math.radians(38)); o = bpy.data.objects.new(me.name, me); c.objects.link(o); o.parent = root
        made = {}
        for i, (x, s, R, w, style, dual) in enumerate(self.wheels):
            k = (R, w, style, dual); made.setdefault(k, wheelmesh(self.name, *k, self.M)); side = 1 if x > 0 else -1
            o = bpy.data.objects.new(f'{self.name} · Wheel {"R" if x > 0 else "L"}{1+sorted({q[1] for q in self.wheels}, reverse=True).index(s)}', made[k]); c.objects.link(o); o.parent = root; o.location = W((x, s, R)); o.rotation_euler = (0, 0, 0 if side < 0 else math.pi)
        return root

def wheelmesh(name, R, w, style, dual, M):
    "wheel with its axle along X and its visible face towards +X"
    vs = []; fs = []; mi = []; sm = []
    def lathe(prof, m, n=28):
        o = len(vs); k = len(prof)
        for j in range(n): a = 2*math.pi*j/n; vs.extend((x, r*math.cos(a), r*math.sin(a)) for x, r in prof)
        for j in range(n):
            for i in range(k-1): fs.append((o+j*k+i, o+((j+1) % n)*k+i, o+((j+1) % n)*k+i+1, o+j*k+i+1)); mi.append(m); sm.append(True)
    def prism(pts, x0, x1, m, tilt=0.):
        o = len(vs); n = len(pts); vs.extend((x0, *p) for p in pts); vs.extend((x1+tilt*math.hypot(*p), *p) for p in pts); fs.append(tuple(o+n+i for i in range(n))); mi.append(m); sm.append(False)
        for i in range(n): j = (i+1) % n; fs.append((o+i, o+j, o+n+j, o+n+i)); mi.append(m); sm.append(False)
    truck = style.startswith('truck'); r = R*(.60 if truck else .70); h = w/2
    tyre = lambda c: [(c-h*.80, r), (c-h, r+(R-r)*.35), (c-h*.96, R-.03), (c-h*.80, R), (c+h*.80, R), (c+h*.96, R-.03), (c+h, r+(R-r)*.35), (c+h*.80, r)]
    if dual: lathe(tyre(-w*.56), 0); lathe(tyre(w*.56), 0); f = w*.56+h
    else: lathe(tyre(0), 0); f = h
    lathe([(f*.55 if not truck else f*.2, r*.97), (f-.012, r), (f-.004, r*.985), (f-.010, r*.93), (f-.05, r*.90)], 1)
    lathe([(-f+.02, r), (-f+.03, 0)], 2); 
    def rot(p, a): return (p[0]*math.cos(a)-p[1]*math.sin(a), p[0]*math.sin(a)+p[1]*math.cos(a))
    if not truck:
        lathe([(f-.10, r*.93), (f-.105, 0)], 2)
        N, a0, a1, tw = dict(five=(5, .15, .085, 0), ten=(10, .075, .042, 0), twin=(5, .05, .035, .17), turbine=(7, .12, .07, .0), blade=(5, .24, .11, .0), steel=(9, .10, .13, 0))[style]
        for k in range(N):
            for t in ((-tw, tw) if tw else (0,)):
                a = 2*math.pi*k/N; sk = .16 if style == 'turbine' else 0
                q = [rot((r*.13, -r*a1), t*.35), rot((r*.94, -r*a0+sk*r), t), rot((r*.94, r*a0+sk*r), t), rot((r*.13, r*a1), t*.35)]; prism([rot(p, a) for p in q], f-.085, f-.040, 1, .035/r*.7)
        lathe([(f-.10, r*.19), (f-.035, r*.18), (f-.028, r*.13), (f-.028, 0)], 1)
    else:
        rear = style == 'truckrear'; d = -.13 if rear else .0
        if rear: lathe([(f-.02, r*.93), (f-.17, r*.86), (f-.18, r*.52), (f-.10, r*.46), (f-.05, r*.34), (f-.045, 0)], 1)
        else: lathe([(f-.05, r*.90), (f-.06, r*.78), (f+.015, r*.60), (f+.02, r*.42), (f+.055, r*.38), (f+.06, 0)], 1)
        rr = r*(.60 if rear else .52); bx = f-(.18 if rear else -.012)
        for k in range(10): a = 2*math.pi*k/10; prism([(rr*math.cos(a)+.017*math.cos(b), rr*math.sin(a)+.017*math.sin(b)) for b in [2*math.pi*j/6 for j in range(6)]], bx, bx+.03, 1)
    me = bpy.data.meshes.new(name+' · Wheel'); me.from_pydata(vs, [], fs); [me.materials.append(M[k]) for k in ('tyre', 'rim', 'seam')]; me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', sm)
    import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); b.faces.ensure_lookup_table()
    b.to_mesh(me); b.free(); me.set_sharp_from_angle(angle=math.radians(35)); return me
def screen(v, view, z0, z1, k0, k1, r=.06, sag=.0, off=.006, m='glass', cut=True):
    "windscreen or rear window following the taper of the cabin"
    w = v.top['w']; a, b = w(z0)*k0, w(z1)*k1
    v.patch(m, view, rounded([(-a, z0+sag, r), (0, z0, .3), (a, z0+sag, r), (b, z1, r), (0, z1+.012, .3), (-b, z1, r)], r), off, .13, cut, top=True)
def sideglass(v, poly, posts=(), r=.03, rim=.012, chrome=True, m='glass'):
    p = rounded(poly, r); v.patch('trim', 'S', shrink(p, -rim), .003, .16, True); v.patch(m, 'S', p, .006, .16)
    if chrome: v.line('metal', 'S', shrink(p, -rim-.004), .011, .006, True)
    for a, b, w in posts: v.line('gloss', 'S', [a, b], w, .009)
def doors(v, lines, handles, m='paint'):
    for l in lines: v.line('seam', 'S', l, .008, .0035)
    for s, z in handles:
        for g in (1, -1): p = v.cast('S' if g > 0 else 'L', (s, z)); v.blob(m, p+V((g*.018, 0, 0)), (.017, .105, .014), .7, 8, 4)
def mirrors(v, s, z, m='paint', size=(.105, .075, .068), out=.10):
    for g in (1, -1):
        p = v.cast('S' if g > 0 else 'L', (s, z-.03)); c = V((g*(abs(p.x)+out+size[0]*.5), s+.02, z+.015)); v.tube('trim', [p-V((g*.02, 0, 0)), c-V((g*.03, 0, .035))], .026, 6)
        v.blob(m, c, size, .62, 12, 6, lambda q: V((q.x, q.y*(1.15 if q.y > 0 else .75), q.z*(1-.12*g*q.x/size[0])))); v.blob('trim', c-V((0, size[1]*.62, 0)), (size[0]*.88, .02, size[2]*.84), .5, 12, 4)
def bars(v, view, x0, x1, z0, z1, n, vertical=False, m='metal', w=.012, off=.014, f0=None):
    for i in range(n):
        t = (i+.5)/n
        if vertical: x = x0+(x1-x0)*t; v.line(m, view, [(x, z0), (x, z1)], w, off, mirror=False)
        else: z = z0+(z1-z0)*t; a = f0(z) if f0 else (x0, x1); v.line(m, view, [(a[0], z), (a[1], z)], w, off, mirror=False)
def saloon_e(M):
    v = Vehicle('Executive saloon', M); ax = (1.48, -1.48); R = .345; W = .94
    v.lower(W, 2.32, -2.63, [(-2.63, .96), (-2.2, 1.0), (-1.4, 1.005), (-.4, .965), (.7, .93), (1.2, .90), (1.7, .845), (2.05, .785), (2.32, .70)], ax, R,
        side=[(0, .075), (.12, .035), (.3, .012), (.5, .012), (.66, .0), (.74, .0), (.8, .012), (.92, .03), (1, .085)], front=[(0, .13), (.12, .05), (.35, .0), (.6, .01), (.8, .05), (.93, .11), (1, .21)],
        rear=[(0, .16), (.18, .05), (.45, .0), (.7, .015), (.92, .055), (1, .10)], nf=5.2, nr=5.6, bow=.13, bowr=.08, hoodcrown=[(-2.6, .03), (-1.5, .05), (.8, .07), (1.6, .085), (2.0, .075), (2.32, .05)])
    v.stack([(.86, 1.24), (.98, 1.00), (1.12, .72), (1.27, .44), (1.38, .20), (1.42, .10)], [(.86, -2.06), (1.0, -1.94), (1.14, -1.68), (1.28, -1.38), (1.38, -1.12), (1.42, -1.00)],
        [(.86, .85), (.98, .825), (1.12, .775), (1.27, .70), (1.37, .635), (1.42, .55)], nf=3.6, nr=4.2, bow=.20, bowr=.12, crown=.035, drop=[(-2.2, -.05), (-1.3, -.03), (-.4, .0), (.5, -.01)])
    v.bake()
    screen(v, 'F', .955, 1.352, .90, .93, .07); screen(v, 'R', 1.02, 1.335, .80, .86, .07)
    sideglass(v, [(-1.86, 1.035, .05), (.60, .985, .02), (.52, 1.075, .05), (.14, 1.285, .12), (-.3, 1.335, .3), (-.95, 1.30, .2), (-1.52, 1.145, .15)], [((-.42, .99), (-.46, 1.34), .055), ((-1.32, 1.02), (-1.20, 1.25), .022)])
    doors(v, [[(.80, .30), (.83, .62), (.76, .95)], [(-.38, .27), (-.40, .97)], [(-1.06, .30), (-1.12, .58), (-1.42, .83), (-1.45, 1.0)], [(.80, .29), (-1.05, .29)]], [(-.20, .80), (-1.22, .82)]); mirrors(v, .66, 1.02)
    v.line('metal', 'S', [(1.0, .325), (-1.02, .325)], .014, .004)
    # front: upright chrome grille, slim swept lamps
    g = rounded([(-.36, .39, .05), (.36, .39, .05), (.415, .56, .10), (.37, .69, .07), (-.37, .69, .07), (-.415, .56, .10)]); v.patch('gloss', 'F', g, .006, .1, True); v.line('metal', 'F', g, .022, .012, True)
    for z in (.475, .56, .645): v.line('metal', 'F', [(-.38, z), (.38, z)], .014, .014)
    for i in range(-7, 8): v.line('trim', 'F', [(i*.05, .41), (i*.05, .68)], .007, .010, mirror=False)
    lamp = rounded([(.45, .60, .02), (.70, .57, .05), (.865, .66, .04), (.875, .73, .03), (.66, .70, .08), (.455, .675, .02)]); v.patch('gloss', 'F', lamp, .006, .07, True); v.patch('metal', 'F', shrink(lamp, .014), .009); v.patch('head', 'F', shrink(lamp, .028), .0115); v.line('head', 'F', [(.47, .662), (.66, .690), (.855, .722)], .016, .014)
    v.patch('gloss', 'F', [(.50, .27), (.80, .30), (.83, .42), (.55, .36)], .006, .08, r=.03); v.patch('trim', 'F', [(-.46, .25), (.46, .25), (.43, .335), (-.43, .335)], .006, .1, r=.03); v.line('metal', 'F', [(-.72, .235), (.72, .235)], .014, .008)
    v.plate(1, .355)
    # rear: wide two-part lamps joined by a bright strip
    t = rounded([(.38, .80, .02), (.66, .755, .05), (.90, .77, .04), (.90, .88, .04), (.66, .90, .06), (.38, .885, .02)]); v.patch('tail', 'R', t, .006, .07, True); v.line('gloss', 'R', [(.40, .825), (.88, .805)], .012, .010); v.line('metal', 'R', [(-.40, .87), (.40, .87)], .02, .008)
    v.patch('trim', 'R', [(-.78, .27), (.78, .27), (.70, .40), (-.70, .40)], .006, .1, r=.05)
    for g in (1,): v.patch('metal', 'R', [(.44, .295), (.66, .295), (.64, .365), (.46, .365)], .012, .1, r=.03)
    v.line('seam', 'R', [(-.62, .56), (-.68, .74), (-.37, .90)], .008, .004, mirror=False); v.line('seam', 'R', [(.62, .56), (.68, .74), (.37, .90)], .008, .004, mirror=False); v.line('seam', 'R', [(-.62, .56), (.62, .56)], .008, .004); v.plate(-1, .655)
    v.line('seam', 'T', [(.40, 2.20), (.66, 1.95), (.76, 1.35)], .008, .004)
    for x in (.40, -.40): v.line('seam', 'T', [(x*.45, 2.12), (x*.8, 1.35)], .006, .003, mirror=False)
    for s in ax:
        for g in (1, -1): v.wheel(g*(v.edge(s)-.235/2-.012), s, R, .235, 'ten')
    return v

def wheels(v, ax, R, w, style):
    for s in ax:
        for g in (1, -1): v.wheel(g*(v.edge(s)-w/2-.012), s, R, w, style)
def lamp(v, view, poly, m='head', rim=.014, r=.03, strip=None, house='gloss'):
    p = rounded(poly, r); v.patch(house, view, p, .006, 0, True); v.patch('metal' if m == 'head' else m, view, shrink(p, rim), .009)
    if m == 'head': v.patch(m, view, shrink(p, rim+.014), .0115)
    if strip: v.line(m, view, strip, .016, .014)
def bonnet(v, *lines):
    for l in lines: v.line('seam', 'T', l, .008, .004)
def rack(v, x, s0, s1, m='metal', h=.045):
    "roof rails"
    for g in (1, -1): P = [v.cast('T', (g*x, s)) for s in rng(s0, s1, 6)]; v.tube(m, [P[0]]+[p+V((0, 0, h)) for p in P[1:-1]]+[P[-1]], .016, 6)
def exhaust(v, x, z, w=.05): v.patch('metal', 'R', rounded([(x-w, z-.028), (x+w, z-.028), (x+w, z+.028), (x-w, z+.028)], .02), .012); v.patch('seam', 'R', rounded([(x-w+.012, z-.017), (x+w-.012, z-.017), (x+w-.012, z+.017), (x-w+.012, z+.017)], .012), .016)
def spoiler(v, z, w, s, d=.16, m='paint'):
    "roof lip that grows out of the trailing roof edge"
    xs = rng(-w, w, 10); top = [[], [], []]; bot = []
    for x in xs:
        k = 1-(x/w)**2; p = v.cast('T', (x, s+.10)); q = v.cast('T', (x, s+.02)); e = V((x*1.02, s-d*(.55+.45*k), q.z-.012)); top[0].append(p+V((0, 0, .003))); top[1].append(q+V((0, 0, .012))); top[2].append(e); bot.append((e+V((0, .012, -.022)), V((x, s+.0, q.z-.075))))
    v.grid(m, top, out=lambda p: V((0, 0, 1))); v.grid('gloss', [top[2], [b[0] for b in bot], [b[1] for b in bot]], out=lambda p: V((0, -.6, -1)))
    for i in (0, -1):
        f = [top[0][i], top[1][i], top[2][i], bot[i][0], bot[i][1]]; g = (f[1]-f[0]).cross(f[2]-f[0]); v.add(m, f, [tuple(range(5)) if g.x*xs[i] > 0 else tuple(range(5))[::-1]], False)
    e = top[2][5]; v.box('tail', -.15, .15, e.y-.006, e.y+.006, e.z-.018, e.z-.004, .003)
def cladding(v, m='trim', w=.05):
    "wheel arch and sill cladding of the taller cars"
    d = v.dim
    for a in d['axles']: v.line(m, 'S', [(a+(d['ar']+w*.42)*math.cos(t), d['R']+(d['ar']+w*.42)*math.sin(t)) for t in rng(-.12, math.pi+.12, 20)], w, .008)
    a, b = sorted(d['axles']); v.patch(m, 'S', [(a+d['ar']+.02, d['sill']+.008), (b-d['ar']-.02, d['sill']+.008), (b-d['ar']-.05, d['sill']+.12), (a+d['ar']+.05, d['sill']+.12)], .008, r=.02)

def saloon_b(M):
    "sporty mid-size saloon: twin upright grille, long bonnet, short rear deck"
    v = Vehicle('Sport saloon', M); ax = (1.425, -1.425); R = .335; W = .915
    v.lower(W, 2.215, -2.495, [(-2.495, .985), (-2.1, 1.01), (-1.4, .995), (-.4, .945), (.6, .915), (1.1, .885), (1.6, .83), (1.95, .765), (2.215, .67)], ax, R,
        side=[(0, .08), (.12, .04), (.28, .014), (.48, .018), (.66, .010), (.78, .0), (.85, .012), (.93, .03), (1, .08)], front=[(0, .10), (.14, .02), (.35, .0), (.6, .015), (.8, .035), (.93, .08), (1, .17)],
        rear=[(0, .17), (.2, .06), (.45, .0), (.7, .03), (.9, .04), (1, .07)], nf=5.0, nr=5.4, bow=.14, bowr=.10, hoodcrown=[(-2.4, .03), (-1.5, .05), (.8, .07), (1.6, .085), (1.95, .075), (2.215, .05)])
    v.stack([(.85, 1.16), (.97, .93), (1.10, .66), (1.25, .37), (1.36, .13), (1.395, .03)], [(.85, -1.98), (.99, -1.90), (1.12, -1.66), (1.26, -1.31), (1.36, -1.05), (1.395, -.93)],
        [(.85, .83), (.97, .80), (1.10, .75), (1.25, .675), (1.35, .615), (1.395, .53)], nf=3.6, nr=4.2, bow=.20, bowr=.12, crown=.035, drop=[(-2.0, -.04), (-1.2, -.025), (-.4, 0), (.4, -.01)])
    v.bake(); screen(v, 'F', .94, 1.325, .90, .93, .07); screen(v, 'R', 1.015, 1.31, .80, .86, .07)
    sideglass(v, [(-1.52, 1.03, .03), (.53, .97, .02), (.45, 1.055, .05), (.08, 1.26, .12), (-.35, 1.315, .3), (-.95, 1.285, .2), (-1.36, 1.17, .08), (-1.40, 1.10, .05)], [((-.44, .97), (-.48, 1.32), .055), ((-1.22, 1.0), (-1.10, 1.24), .022)], chrome=False)
    v.line('gloss', 'S', [(-1.56, 1.012), (.54, .955)], .014, .008)
    doors(v, [[(.72, .29), (.76, .60), (.69, .93)], [(-.40, .27), (-.42, .95)], [(-1.02, .30), (-1.08, .57), (-1.36, .80), (-1.40, .98)], [(.72, .285), (-1.01, .285)]], [(-.22, .79), (-1.16, .81)]); mirrors(v, .58, 1.0)
    v.line('trim', 'S', [(1.0, .265), (-1.0, .265)], .05, .005)
    for g in (1, -1):
        k = rounded([(g*.035, .475, .03), (g*.27, .46, .05), (g*.355, .565, .05), (g*.30, .665, .04), (g*.045, .675, .03)]); k = k if g > 0 else k[::-1]
        v.patch('gloss', 'F', k, .006, 0, True, mirror=False); v.line('metal', 'F', k, .020, .013, True, mirror=False)
        for i in range(1, 6): x = g*(.035+i*.050); v.line('metal', 'F', [(x, .49), (x, .66)], .009, .011, mirror=False)
    lamp(v, 'F', [(.40, .60, .02), (.62, .575, .03), (.835, .63, .04), (.845, .71, .03), (.62, .695, .05), (.41, .665, .02)], strip=[(.44, .615), (.60, .597), (.81, .652)])
    v.patch('gloss', 'F', [(-.42, .24), (.42, .24), (.34, .40), (-.34, .40)], .006, 0, True, r=.04); v.patch('gloss', 'F', [(.58, .27), (.80, .29), (.80, .47), (.70, .44)], .006, 0, True, r=.03); v.plate(1, .345)
    bonnet(v, [(.355, 2.10), (.62, 1.90), (.74, 1.28)], [(.17, 2.06), (.36, 1.28)])
    lamp(v, 'R', [(.40, .80, .02), (.63, .77, .05), (.87, .80, .03), (.875, .90, .03), (.62, .90, .05), (.41, .875, .02)], 'tail', .008, strip=None); v.line('gloss', 'R', [(.43, .82), (.62, .80), (.63, .845), (.85, .855)], .012, .013)
    v.patch('trim', 'R', [(-.74, .25), (.74, .25), (.62, .41), (-.62, .41)], .006, 0, True, r=.05); exhaust(v, .52, .30); v.patch('gloss', 'R', [(.66, .46), (.80, .47), (.79, .54), (.67, .50)], .006, r=.015)
    for g in (1, -1): v.line('seam', 'R', [(g*.10, .53), (g*.60, .53), (g*.66, .72), (g*.41, .885)], .008, .004, mirror=False)
    v.plate(-1, .625); wheels(v, ax, R, .235, 'twin'); return v

def estate_a(M):
    "mid-size estate: wide six-cornered grille, long roof with rails, raked tailgate"
    v = Vehicle('Mid-size estate', M); ax = (1.41, -1.41); R = .33; W = .925
    v.lower(W, 2.29, -2.47, [(-2.47, .96), (-2.1, .985), (-1.4, .985), (-.4, .945), (.7, .915), (1.15, .885), (1.65, .835), (2.0, .775), (2.29, .69)], ax, R,
        side=[(0, .08), (.12, .04), (.28, .016), (.5, .024), (.68, .012), (.80, .0), (.87, .016), (.94, .034), (1, .08)], front=[(0, .08), (.14, .01), (.35, .0), (.6, .02), (.8, .04), (.93, .08), (1, .18)],
        rear=[(0, .16), (.2, .05), (.42, .0), (.62, .045), (.9, .07), (1, .10)], nf=5.6, nr=6., bow=.12, bowr=.08, hoodcrown=[(-2.4, .02), (-1.5, .04), (.8, .065), (1.6, .08), (2.0, .07), (2.29, .045)])
    v.stack([(.85, 1.26), (.97, 1.02), (1.10, .74), (1.25, .42), (1.36, .14), (1.40, 0.)], [(.85, -2.40), (.98, -2.34), (1.12, -2.19), (1.27, -1.98), (1.36, -1.86), (1.40, -1.80)],
        [(.85, .84), (.97, .81), (1.10, .765), (1.25, .69), (1.35, .63), (1.40, .55)], nf=3.7, nr=5., bow=.19, bowr=.10, crown=.05, drop=[(-2.4, -.055), (-1.2, -.015), (-.2, 0), (.5, -.01)])
    v.bake(); screen(v, 'F', .945, 1.335, .90, .93, .07); screen(v, 'R', 1.0, 1.265, .82, .86, .06)
    sideglass(v, [(-2.06, 1.035, .06), (.62, .98, .02), (.53, 1.065, .05), (.16, 1.27, .12), (-.3, 1.325, .3), (-1.1, 1.31, .3), (-1.82, 1.255, .08), (-1.96, 1.12, .06)], [((-.42, .98), (-.46, 1.33), .055), ((-1.30, .99), (-1.22, 1.32), .06)])
    rack(v, .575, -1.72, -.02); doors(v, [[(.78, .29), (.82, .60), (.75, .94)], [(-.38, .27), (-.40, .95)], [(-1.0, .30), (-1.06, .57), (-1.34, .80), (-1.38, .97)], [(.78, .285), (-.99, .285)]], [(-.20, .79), (-1.14, .81)]); mirrors(v, .66, 1.0)
    g = rounded([(-.30, .285, .03), (.30, .285, .03), (.43, .40, .03), (.40, .635, .04), (.33, .665, .03), (-.33, .665, .03), (-.40, .635, .04), (-.43, .40, .03)]); v.patch('gloss', 'F', g, .006, 0, True); v.line('metal', 'F', g, .016, .012, True)
    for i in range(7): z = .325+i*.048; x = .33+min(.08, (z-.285)*.8) if z < .4 else .405-(z-.4)*.09; v.line('trim', 'F', [(-x, z), (x, z)], .012, .011)
    lamp(v, 'F', [(.46, .575, .02), (.70, .575, .03), (.86, .625, .03), (.87, .705, .03), (.66, .685, .05), (.455, .655, .02)], strip=[(.49, .595), (.68, .594), (.84, .642)])
    v.patch('gloss', 'F', [(.54, .27), (.82, .29), (.84, .44), (.62, .40)], .006, 0, True, r=.03); v.line('metal', 'F', [(.56, .285), (.81, .305)], .010, .010); v.plate(1, .385)
    bonnet(v, [(.40, 2.20), (.68, 1.98), (.76, 1.35)], [(.40, 2.10), (.52, 1.35)])
    lamp(v, 'R', [(.42, .755, .02), (.64, .74, .03), (.89, .765, .03), (.89, .875, .03), (.64, .87, .04), (.42, .845, .02)], 'tail', .008); v.line('gloss', 'R', [(.44, .80), (.87, .815)], .010, .013); v.line('metal', 'R', [(-.40, .80), (.40, .80)], .014, .008)
    v.patch('trim', 'R', [(-.80, .25), (.80, .25), (.72, .385), (-.72, .385)], .006, 0, True, r=.04); exhaust(v, .56, .305, .07)
    for g in (1, -1): v.line('seam', 'R', [(0, .545), (g*.70, .545), (g*.70, .74), (g*.71, .93)], .008, .004, mirror=False)
    v.plate(-1, .665); spoiler(v, 1.372, .56, -1.80, .13); wheels(v, ax, R, .235, 'five'); return v

def hatch(M, name, W, Sf, Sr, ax, R, belt, nose, zr, f0, f1, r0, r1, wb, wr, crown=.05, nf=5.2, drop=-.05):
    "shared volume of the compact two-box cars; the faces are drawn per model"
    v = Vehicle(name, M); b = belt
    v.lower(W, Sf, Sr, [(Sr, b+.02), (Sr+.4, b+.03), (-1.0, b+.025), (0, b), (.7, b-.02), (1.1, b-.05), (Sf-.62, b-.105), (Sf-.25, b-.17), (Sf, nose)], ax, R,
        side=[(0, .085), (.12, .045), (.28, .018), (.5, .022), (.68, .010), (.79, .0), (.86, .012), (.94, .032), (1, .08)], front=[(0, .11), (.14, .03), (.35, .0), (.6, .015), (.8, .04), (.93, .085), (1, .17)],
        rear=[(0, .13), (.2, .03), (.40, .0), (.62, .035), (.9, .05), (1, .075)], nf=nf, nr=5.8, bow=.15, bowr=.10, hoodcrown=[(-2., .02), (-1., .04), (.8, .065), (1.4, .08), (Sf-.3, .075), (Sf, .05)])
    z = lambda t: b-.08+(zr-b+.08)*t; mixf = lambda a, c, t: a+(c-a)*t
    v.stack([(z(0), f0), (z(.22), mixf(f0, f1, .20)), (z(.48), mixf(f0, f1, .46)), (z(.76), mixf(f0, f1, .75)), (z(.93), mixf(f0, f1, .95)), (z(1), f1-.12)],
        [(z(0), r0), (z(.22), mixf(r0, r1, .10)), (z(.48), mixf(r0, r1, .34)), (z(.76), mixf(r0, r1, .74)), (z(.93), mixf(r0, r1, .97)), (z(1), r1+.05)],
        [(z(0), wb), (z(.22), wb-.025), (z(.48), mixf(wb, wr, .38)), (z(.76), mixf(wb, wr, .78)), (z(.93), wr), (z(1), wr-.075)], nf=3.7, nr=5., bow=.19, bowr=.12, crown=crown, drop=[(r0, drop), (-1.0, drop*.25), (-.1, 0), (.5, -.01)])
    v.bake(); return v

def hatch_v(M):
    "compact hatchback: thin grille line between the lamps, broad rear pillar"
    ax = (1.315, -1.315); R = .32; v = hatch(M, 'Compact hatchback', .895, 2.185, -2.095, ax, R, .955, .70, 1.425, 1.20, .10, -2.02, -1.60, .82, .635)
    screen(v, 'F', .985, 1.365, .90, .93, .07); screen(v, 'R', 1.03, 1.31, .82, .86, .06)
    sideglass(v, [(-1.47, 1.035, .03), (.60, .99, .02), (.50, 1.08, .05), (.12, 1.295, .12), (-.3, 1.355, .3), (-1.0, 1.33, .3), (-1.30, 1.285, .06), (-1.38, 1.15, .06)], [((-.40, .99), (-.43, 1.36), .055), ((-1.12, 1.0), (-1.05, 1.34), .024)], chrome=False)
    doors(v, [[(.74, .29), (.78, .60), (.71, .96)], [(-.34, .27), (-.36, .97)], [(-.92, .30), (-.98, .57), (-1.20, .80), (-1.23, .98)], [(.74, .285), (-.91, .285)]], [(-.17, .80), (-1.03, .82)]); mirrors(v, .60, 1.02)
    v.patch('gloss', 'F', [(-.46, .625), (.46, .625), (.46, .665), (-.46, .665)], .007, 0, True, r=.01); v.line('metal', 'F', [(-.44, .633), (.44, .633)], .010, .011); v.line('head', 'F', [(-.44, .653), (.44, .653)], .010, .011)
    lamp(v, 'F', [(.46, .605, .02), (.66, .575, .03), (.835, .625, .04), (.845, .71, .03), (.66, .695, .05), (.46, .675, .02)], strip=[(.49, .625), (.65, .597), (.81, .645)])
    v.patch('gloss', 'F', [(-.66, .285), (.66, .285), (.60, .47), (-.60, .47)], .006, 0, True, r=.05); [v.line('trim', 'F', [(-.60, z), (.60, z)], .014, .012) for z in (.33, .375, .42)]
    v.patch('gloss', 'F', [(.70, .30), (.81, .32), (.80, .46), (.67, .46)], .006, 0, True, r=.02); v.plate(1, .40)
    bonnet(v, [(.44, 2.06), (.68, 1.84), (.74, 1.30)])
    lamp(v, 'R', [(.43, .80, .02), (.62, .765, .03), (.855, .79, .03), (.86, .905, .03), (.62, .91, .04), (.43, .89, .02)], 'tail', .008); v.line('gloss', 'R', [(.45, .835), (.62, .815), (.84, .84)], .010, .013)
    v.patch('trim', 'R', [(-.76, .24), (.76, .24), (.68, .37), (-.68, .37)], .006, 0, True, r=.04); v.line('metal', 'R', [(-.60, .305), (.60, .305)], .012, .010); v.patch('tail', 'R', [(.66, .42), (.80, .43), (.80, .455), (.66, .445)], .007, r=.01)
    for g in (1, -1): v.line('seam', 'R', [(0, .52), (g*.62, .52), (g*.66, .72), (g*.67, .97)], .008, .004, mirror=False)
    v.plate(-1, .64); spoiler(v, 1.402, .56, -1.60, .14); wheels(v, ax, R, .22, 'blade'); return v

def hatch_o(M):
    "supermini: dark visor joining the lamps, contrasting roof line"
    ax = (1.27, -1.27); R = .312; v = hatch(M, 'Supermini', .8825, 2.10, -1.96, ax, R, .945, .705, 1.375, 1.17, .08, -1.88, -1.42, .81, .625, nf=4.8, drop=-.06)
    screen(v, 'F', .975, 1.32, .90, .93, .07); screen(v, 'R', 1.03, 1.255, .80, .85, .07)
    sideglass(v, [(-1.36, 1.05, .04), (.58, .975, .02), (.48, 1.065, .05), (.10, 1.255, .12), (-.3, 1.31, .3), (-.9, 1.28, .3), (-1.24, 1.205, .06)], [((-.36, .98), (-.39, 1.31), .055)], chrome=False)
    v.patch('gloss', 'S', [(-1.22, 1.19), (-1.30, 1.06), (-1.66, 1.08), (-1.46, 1.21)], .005, 0, True, r=.03)
    doors(v, [[(.72, .29), (.76, .60), (.69, .95)], [(-.30, .27), (-.32, .97)], [(-.86, .30), (-.92, .57), (-1.14, .80), (-1.17, .98)], [(.72, .285), (-.85, .285)]], [(-.13, .79), (-.97, .82)]); mirrors(v, .58, 1.01, 'gloss')
    vis = rounded([(-.84, .60, .03), (-.60, .565, .04), (0, .55, .3), (.60, .565, .04), (.84, .60, .03), (.845, .68, .03), (.60, .685, .04), (0, .675, .3), (-.60, .685, .04), (-.845, .68, .03)]); v.patch('gloss', 'F', vis, .006, 0, True)
    v.patch('head', 'F', [(.50, .60), (.80, .622), (.80, .668), (.56, .668)], .011, r=.02); v.line('head', 'F', [(.80, .614), (.46, .588), (.50, .668)], .014, .014); v.line('metal', 'F', [(-.34, .615), (.34, .615)], .012, .011)
    v.patch('gloss', 'F', [(-.52, .27), (.52, .27), (.62, .42), (-.62, .42)], .006, 0, True, r=.05); [v.line('trim', 'F', [(-.50, z), (.50, z)], .014, .012) for z in (.31, .35, .39)]; v.patch('trim', 'F', [(.68, .29), (.80, .31), (.79, .43), (.72, .42)], .006, r=.02); v.plate(1, .47)
    bonnet(v, [(.46, 1.98), (.66, 1.76), (.72, 1.26)], [(0, 1.98), (0, 1.26)])
    lamp(v, 'R', [(.50, .80, .02), (.66, .775, .03), (.84, .80, .03), (.845, .90, .03), (.66, .895, .04), (.50, .87, .02)], 'tail', .008); v.line('gloss', 'R', [(.52, .835), (.82, .85)], .012, .013); v.line('gloss', 'R', [(-.50, .845), (.50, .845)], .030, .007)
    v.patch('trim', 'R', [(-.76, .24), (.76, .24), (.70, .44), (-.70, .44)], .006, 0, True, r=.05); exhaust(v, .46, .29, .035); v.plate(-1, .52)
    for g in (1, -1): v.line('seam', 'R', [(0, .60), (g*.60, .60), (g*.66, .74), (g*.66, .96)], .008, .004, mirror=False)
    spoiler(v, 1.348, .54, -1.42, .15, 'gloss'); wheels(v, ax, R, .205, 'turbine'); return v

def suv_v(M):
    "family crossover: tall flanks, dark arch cladding, roof rails"
    ax = (1.34, -1.34); R = .355; v = hatch(M, 'Family crossover', .92, 2.24, -2.30, ax, R, 1.085, .82, 1.605, 1.24, .16, -2.23, -1.80, .845, .665, crown=.045)
    screen(v, 'F', 1.115, 1.54, .90, .93, .07); screen(v, 'R', 1.17, 1.475, .82, .87, .06)
    sideglass(v, [(-1.92, 1.185, .05), (.64, 1.115, .02), (.54, 1.21, .05), (.16, 1.455, .12), (-.3, 1.525, .3), (-1.1, 1.51, .3), (-1.72, 1.455, .08)], [((-.40, 1.10), (-.43, 1.54), .055), ((-1.20, 1.12), (-1.14, 1.53), .06)])
    rack(v, .60, -1.70, 0, h=.05); cladding(v); doors(v, [[(.78, .36), (.82, .68), (.75, 1.09)], [(-.34, .36), (-.36, 1.10)], [(-.93, .36), (-.99, .64), (-1.22, .90), (-1.26, 1.11)]], [(-.16, .92), (-1.05, .94)]); mirrors(v, .64, 1.15, size=(.11, .08, .08))
    v.patch('gloss', 'F', [(-.52, .655), (.52, .655), (.50, .775), (-.50, .775)], .006, 0, True, r=.02); [v.line('metal', 'F', [(-.50, z), (.50, z)], .012, .012) for z in (.675, .715, .755)]
    lamp(v, 'F', [(.52, .665, .02), (.72, .655, .03), (.865, .70, .03), (.87, .80, .03), (.70, .795, .04), (.51, .77, .02)], strip=[(.55, .68), (.71, .674), (.84, .715)])
    v.patch('trim', 'F', [(-.78, .23), (.78, .23), (.80, .43), (.58, .50), (-.58, .50), (-.80, .43)], .006, 0, True, r=.05); v.line('metal', 'F', [(-.46, .275), (.46, .275)], .035, .012); [v.line('gloss', 'F', [(-.54, z), (.54, z)], .016, .010) for z in (.34, .385, .43)]; v.plate(1, .56)
    bonnet(v, [(.48, 2.12), (.70, 1.90), (.76, 1.32)])
    lamp(v, 'R', [(.40, .925, .02), (.62, .90, .03), (.875, .915, .03), (.88, 1.03, .03), (.62, 1.03, .04), (.40, 1.01, .02)], 'tail', .008); v.line('gloss', 'R', [(.42, .955), (.86, .965)], .012, .013); v.line('tail', 'R', [(-.40, .975), (.40, .975)], .022, .009)
    v.patch('trim', 'R', [(-.80, .23), (.80, .23), (.78, .47), (-.78, .47)], .006, 0, True, r=.05); v.line('metal', 'R', [(-.56, .30), (.56, .30)], .035, .012)
    for g in (1, -1): v.line('seam', 'R', [(0, .60), (g*.66, .60), (g*.70, .84), (g*.71, 1.10)], .008, .004, mirror=False)
    v.plate(-1, .74); spoiler(v, 1.578, .585, -1.80, .14); wheels(v, ax, R, .235, 'five'); return v

def van(M, name, W, Sf, Sr, ax, R, belt, nose, zr, screen_, wr, front, crown=.05, nr=9.):
    "one-box van: tall straight body with a short sloping nose"
    v = Vehicle(name, M); b = belt; z1, s0, s1 = screen_
    v.lower(W, Sf, Sr, [(Sr, b), (0, b), (s0-.35, b), (s0, b-.03), (Sf-.35, nose+.13), (Sf-.12, nose+.05), (Sf, nose)], ax, R, sill=.24,
        side=[(0, .05), (.12, .02), (.3, .004), (.6, .0), (.78, .008), (.9, .02), (1, .045)], front=[(0, .07), (.12, .015), (.3, .0), (.6, .02), (.8, .05), (.93, .09), (1, .15)], rear=[(0, .02), (.1, .0), (.3, .0), (.35, .05), (1, .06)],
        nf=5.0, nr=nr, bow=.17, bowr=.02, hoodcrown=[(-3., .0), (s0-.5, .0), (s0, .03), (Sf-.4, .05), (Sf, .05)])
    f = [(b-.10, s0+.14), (b+.05, s0-.04), (b+(z1-b)*.5, (s0+s1)/2+.03), (z1, s1)]+front
    v.stack(f, [(b-.10, Sr+.055), (zr-.2, Sr+.075), (zr, Sr+.13)], [(b-.10, W-.035), (b+.12, W-.05), (b+(z1-b)*.55, W-.05-(W-wr)*.35), (z1, W-.05-(W-wr)*.62), (zr-.10, wr), (zr-.045, wr-.022), (zr-.012, wr-.06), (zr, wr-.11)],
        nf=4.2, nr=nr, bow=.24, bowr=.02, crown=crown, zs=sorted({p[0] for p in f} | {b+.12, zr-.10, zr-.2, zr-.045, zr-.012}), crownend=.6)
    v.bake(); return v

def van_v(M):
    "seven-seat van with side windows"
    ax = (1.50, -1.50); R = .34; v = van(M, 'Passenger van', .952, 2.41, -2.49, ax, R, 1.12, .87, 1.90, (1.80, 1.78, 1.05), .80, [(1.90, .80)])
    screen(v, 'F', 1.16, 1.775, .845, .84, .08); screen(v, 'R', 1.18, 1.72, .84, .86, .06)
    sideglass(v, [(.42, 1.16, .04), (1.20, 1.135, .03), (1.08, 1.28, .05), (.80, 1.68, .08), (.42, 1.70, .05)], chrome=False); sideglass(v, [(-1.02, 1.165, .05), (.30, 1.165, .05), (.30, 1.70, .06), (-1.02, 1.70, .06)], chrome=False); sideglass(v, [(-2.26, 1.17, .06), (-1.14, 1.165, .05), (-1.14, 1.70, .06), (-2.22, 1.68, .08)], chrome=False)
    doors(v, [[(1.36, .34), (1.36, .75), (1.30, 1.11)], [(.36, .30), (.36, 1.72)], [(-1.08, .72), (-1.08, 1.72)], [(1.36, .32), (.36, .32)], [(.36, .31), (-1.0, .31)]], [(.50, 1.0), (.18, 1.0)]); v.line('trim', 'S', [(-1.10, 1.075), (-2.36, 1.075)], .018, .005); mirrors(v, 1.10, 1.25, size=(.11, .085, .12))
    v.patch('gloss', 'F', [(-.50, .755), (.50, .755), (.50, .845), (-.50, .845)], .006, 0, True, r=.015); [v.line('metal', 'F', [(-.48, z), (.48, z)], .012, .012) for z in (.775, .825)]
    lamp(v, 'F', [(.51, .73, .02), (.72, .705, .03), (.87, .745, .03), (.89, .89, .04), (.70, .87, .04), (.51, .85, .02)], strip=[(.54, .748), (.71, .726), (.85, .764)])
    v.patch('gloss', 'F', [(-.62, .31), (.62, .31), (.56, .50), (-.56, .50)], .006, 0, True, r=.04); [v.line('trim', 'F', [(-.56, z), (.56, z)], .016, .012) for z in (.355, .405, .455)]; v.patch('gloss', 'F', [(.70, .33), (.83, .35), (.83, .46), (.68, .45)], .006, 0, r=.02); v.plate(1, .60)
    bonnet(v, [(.52, 2.28), (.74, 2.10), (.78, 1.88)])
    lamp(v, 'R', [(.80, .86, .02), (.905, .86, .02), (.872, 1.17, .02), (.80, 1.17, .02)], 'tail', .006); v.patch('amber', 'R', [(.815, 1.0), (.872, 1.0), (.866, 1.06), (.815, 1.06)], .013, r=.01); v.patch('trim', 'R', [(-.90, .26), (.90, .26), (.90, .48), (-.90, .48)], .006, 0, True, r=.04)
    v.line('seam', 'R', rounded([(-.76, .56), (.76, .56), (.74, 1.78), (-.74, 1.78)], .06), .010, .004, True); v.plate(-1, .82); wheels(v, ax, R, .235, 'ten'); return v

def van_m(M):
    "high-roof delivery van with plain load bay sides"
    ax = (1.83, -1.83); R = .345; v = van(M, 'Delivery van', 1.01, 2.83, -3.10, ax, R, 1.22, .98, 2.56, (1.98, 2.20, 1.50), .84, [(2.20, 1.20), (2.46, .72), (2.56, .52)])
    screen(v, 'F', 1.27, 1.95, .845, .835, .08); sideglass(v, [(.78, 1.27, .04), (1.50, 1.24, .03), (1.36, 1.42, .05), (1.02, 1.86, .08), (.78, 1.88, .05)], chrome=False)
    doors(v, [[(1.72, .36), (1.72, .8), (1.68, 1.21)], [(.70, .32), (.70, 1.98)], [(1.68, .33), (.70, .33)], [(-.56, .32), (-.56, 2.16)], [(.58, .32), (.58, 2.16)], [(-.56, 2.16), (.58, 2.16)]], [(.86, 1.08), (.40, 1.08)], 'trim')
    v.line('trim', 'S', [(.56, .62), (-.54, .62)], .11, .010); v.line('trim', 'S', [(1.38, .62), (.74, .62)], .11, .010); v.line('trim', 'S', [(-.60, .62), (-1.34, .62)], .11, .010); v.line('trim', 'S', [(-2.33, .62), (-2.86, .62)], .11, .010); v.line('seam', 'S', [(-.60, 1.16), (-3.0, 1.16)], .016, .005)
    for a, b in ((-1.70, -.68), (-2.92, -1.82)): v.line('seam', 'S', rounded([(a, 1.30), (b, 1.30), (b, 2.10), (a, 2.10)], .10), .009, .004, True)
    mirrors(v, 1.46, 1.42, 'trim', (.12, .09, .18), .13)
    g = rounded([(-.40, .72, .06), (.40, .72, .06), (.46, .92, .08), (-.46, .92, .08)]); v.patch('gloss', 'F', g, .006, 0, True); [v.line('metal', 'F', [(-x, z), (x, z)], .022, .012) for z, x in ((.775, .39), (.825, .41), (.875, .42))]
    lamp(v, 'F', [(.52, .82, .02), (.70, .77, .03), (.90, .80, .04), (.945, 1.02, .05), (.80, 1.03, .05), (.53, .92, .02)], strip=[(.55, .838), (.70, .793), (.88, .822)])
    v.patch('trim', 'F', [(-.93, .26), (.93, .26), (.93, .52), (.60, .60), (-.60, .60), (-.93, .52)], .006, 0, True, r=.05); v.patch('gloss', 'F', [(-.48, .32), (.48, .32), (.48, .43), (-.48, .43)], .010, r=.03); v.patch('head', 'F', [(.70, .36), (.80, .36), (.80, .43), (.70, .43)], .011, r=.03); v.plate(1, .51)
    bonnet(v, [(.54, 2.68), (.80, 2.50), (.84, 2.30)])
    v.line('seam', 'R', [(0, .56), (0, 2.32)], .012, .004); v.line('seam', 'R', rounded([(-.78, .56), (.78, .56), (.70, 2.32), (-.70, 2.32)], .06), .012, .004, True); v.patch('trim', 'R', [(-.96, .26), (.96, .26), (.96, .48), (-.96, .48)], .006, 0, True, r=.04)
    lamp(v, 'R', [(.87, .78, .02), (.975, .78, .02), (.96, 1.14, .02), (.875, 1.14, .02)], 'tail', .006); v.patch('amber', 'R', [(.885, .93), (.955, .93), (.955, .99), (.885, .99)], .013, r=.01); v.patch('trim', 'R', [(.06, 1.02), (.10, 1.02), (.10, 1.20), (.06, 1.20)], .02, r=.01)
    for g in (1, -1):
        for z, x in ((.75, .775*g), (1.45, .745*g), (2.15, .71*g)): p = v.cast('R', (x, z)); v.box('trim', x-.03, x+.03, p.y-.03, p.y+.02, z-.05, z+.05, .008)
    v.plate(-1, .70); wheels(v, ax, R, .225, 'steel'); return v
CARS = dict(saloon_e=(saloon_e, (.33, .36, .39)), saloon_b=(saloon_b, (.015, .07, .20)), estate_a=(estate_a, (.07, .075, .08)), hatch_v=(hatch_v, (.62, .64, .65)), hatch_o=(hatch_o, (.45, .025, .02)), suv_v=(suv_v, (.03, .10, .085)), van_v=(van_v, (.20, .23, .26)), van_m=(van_m, (.70, .71, .70)))
def guard(v, s, R, x0, x1, a0=.05, a1=math.pi-.05, k=.07, m='trim', t=.02):
    "mudguard bent over a wheel"
    for g in (1, -1):
        A = rng(a0, a1, 12); f = lambda x, q, a: V((g*x, s+(R+q)*math.cos(a), R+(R+q)*math.sin(a))); c = V((0, s, R))
        v.grid(m, [[f(x, k+t, a) for a in A] for x in (x0, x1)], out=lambda p: V((0, p.y-s, p.z-R))); v.grid(m, [[f(x, k, a) for a in A] for x in (x0, x1)], out=lambda p: V((0, s-p.y, R-p.z)))
        v.grid(m, [[f(x1, q, a) for a in A] for q in (k-.035, k+t)], out=lambda p: V((g, 0, 0)))
def cyl(v, m, c, r, h, axis, n=14):
    c = V(c); d = V(axis)*h/2; v.tube(m, [c-d, c+d], r, n)
def truckcab(v, sf, W, H, L, zb=1.12, wind=(1.98, 2.86), rake=.20, bow=.13, low=.36, axle=1.42, R=.51, roof=.75, nf=6.5):
    "forward-control cab: bumper shell, cab shell with a raked screen and roof fairing"
    v.dim = dict(Sf=sf, Sr=sf-L); v.sf = sf; b0, b1 = wind; ar = R+.07
    v.stack([(low, sf-.07), (low+.12, sf-.01), (.80, sf+.02), (zb+.03, sf-.005)], [(low, sf-axle+ar+.02), (zb+.03, sf-axle+ar+.02)], [(low, W-.05), (low+.14, W-.005), (.8, W), (zb+.03, W-.01)], nf=nf, nr=12, bow=bow, bowr=0, crown=0, zs=[low, low+.05, low+.12, .62, .8, .98, zb+.03])
    z = [zb, zb+.05, zb+.3, b0-.1, b0, (b0+b1)/2, b1, b1+.12]+[b1+.12+(H-b1-.12)*t for t in (.35, .7, .9, 1)]
    f = [(zb, sf-.01), (zb+.3, sf), (b0-.1, sf-.02), (b0, sf-.045), (b1, sf-.045-rake), (b1+.12, sf-.075-rake), (b1+.12+(H-b1-.12)*.7, sf-.075-rake-roof*.55), (H, sf-.075-rake-roof)]
    v.stack(f, [(zb, sf-L), (H, sf-L)], [(zb, W-.01), (zb+.3, W), (b0, W-.01), (b1, W-.055), (b1+.12, W-.075), (H-.12, W-.14), (H, W-.24)], nf=nf, nr=12, bow=bow, bowr=0, crown=.03, zs=sorted(set(z)), crownend=.5)
    v.bake(); s = sf
    screen(v, 'F', b0+.02, b1, .945, .95, .10)
    sideglass(v, [(s-1.42, b0+.0, .05), (s-.36, b0-.12, .06), (s-.50, b1-.10, .12), (s-1.42, b1-.07, .08)], chrome=False)
    v.line('seam', 'S', [(s-.27, zb+.02), (s-.24, b0-.2), (s-.42, b1-.02), (s-.62, b1+.05), (s-1.50, b1+.05), (s-1.54, b1-.1), (s-1.54, zb+.02)], .012, .004)
    for g in (1, -1): p = v.cast('S' if g > 0 else 'L', (s-1.38, b0-.22)); v.box('trim', *sorted((p.x-g*.01, p.x+g*.03)), p.y-.10, p.y+.10, p.z-.02, p.z+.02, .01)
    # entry steps, grab rails, mudguard and mirrors
    for zz in (.46, .76): v.patch('seam', 'S', [(s-.28, zz), (s-.80, zz), (s-.80, zz+.20), (s-.28, zz+.20)], .005, r=.03); v.sym('metal', W-.12, W+.006, s-.79, s-.29, zz-.01, zz+.025, .006)
    guard(v, s-axle, R, W-.36, W-.01, -.12, math.pi+.10, .075)
    v.sym('trim', W-.34, W-.02, s-L+.02, s-axle-ar-.02, .62, zb, .04)
    for g in (1, -1):
        p = v.cast('S' if g > 0 else 'L', (s-.50, b1-.12)); c = V((g*(W+.20), s-.20, (b0+b1)/2+.10)); v.tube('trim', [p, V((c.x, c.y, b1-.02)), c+V((0, 0, .3))], .026, 6); v.tube('trim', [V((g*(W-.03), s-.34, b0-.02)), c-V((0, 0, .40))], .022, 6)
        v.blob('trim', c, (.115, .075, .29), .5, 12, 6); v.box('gloss', c.x-.095, c.x+.095, c.y-.079, c.y-.070, c.z-.24, c.z+.25, .004); v.blob('trim', c-V((0, 0, .42)), (.115, .075, .11), .5, 12, 6)
    v.box('gloss', -(W-.26), W-.26, s-.17-rake, s+.0-rake*.55, b1+.055, b1+.125, .025)
    for x in (-.55, .1): v.line('trim', 'F', [(x, b0+.045), (x+.52, b0+.13)], .022, .016, mirror=False)
    for x in (.85, .28): v.patch('amber', 'F', [(x-.06, b1+.17), (x+.06, b1+.17), (x+.06, b1+.20), (x-.06, b1+.20)], .008, r=.01)
def cabside(v, W, H, L, d=.5, zb=1.15):
    "side air deflectors behind the cab"
    s = v.sf-L
    for g in (1, -1):
        P = [(s+.02, zb), (s+.02, H-.14), (s-d*.7, H-.22), (s-d, H-.5), (s-d, zb+.1), (s-d*.8, zb)]; o = [V((g*(W-.03), *p)) for p in P]; i = [V((g*(W-.07), *p)) for p in P]; n = len(P); f = tuple(range(n))
        a = (o[1]-o[0]).cross(o[2]-o[0]).x*g > 0; v.add('paint', o+i, [f if a else f[::-1], tuple(n+k for k in (f[::-1] if a else f))]+[((k, k+1, n+k+1, n+k) if not a else (k, n+k, n+k+1, k+1)) for k in range(n-1)]+[((n-1, 0, n, 2*n-1) if not a else (n-1, 2*n-1, n, 0))], False)
def frame(v, s0, s1, R=.51, z=.86):
    v.sym('trim', .36, .46, s0, s1, z, z+.26, .01)
    for s in rng(s0+.25, s1-.3, max(2, int((s1-s0)/1.3))): v.box('trim', -.40, .40, s-.05, s+.05, z+.03, z+.2, 0)
def axles(v, W, front, rear, R=.51):
    for s in front:
        for g in (1, -1): v.wheel(g*(W-.18), s, R, .31, 'truckfront')
        cyl(v, 'trim', (0, s, R), .07, 1.7, (1, 0, 0), 8)
    for s in rear:
        for g in (1, -1): v.wheel(g*(W-.33), s, R, .27, 'truckrear', dual=True)
        cyl(v, 'trim', (0, s, R), .09, 1.5, (1, 0, 0), 8); v.blob('trim', (0, s, R), (.24, .24, .22), .8, 10, 5)
def tail(v, s, W, z=.80, plate=True):
    "rear lamps, underrun bar and plate"
    v.box('trim', -W+.08, W-.08, s-.02, s+.08, z-.30, z-.18, .02); v.sym('trim', .42, .50, s+.0, s+.10, z-.2, z+.12, .01); v.box('trim', -W+.05, W-.05, s, s+.07, z-.06, z+.10, .02)
    v.sym('tail', W-.42, W-.08, s-.025, s+.01, z-.035, z+.075, .012); v.sym('amber', W-.13, W-.09, s-.032, s, z-.02, z+.06, .006); v.sym('metal', W-.42, W-.36, s-.030, s, z-.02, z+.06, .006)
    if plate: v.box('plate', -.26, .26, s-.022, s+.01, z-.035, z+.075, 0); v.box('band', -.26, -.215, s-.025, s, z-.033, z+.073, 0)
def tank(v, s0, s1, W, m='metal', z0=.42, z1=1.02, side=(1, -1)):
    for g in side:
        v.box(m, *sorted((g*.55, g*(W-.05))), s0, s1, z0, z1, .10)
        for s in (s0+(s1-s0)*.25, s0+(s1-s0)*.75): v.box('trim', *sorted((g*.53, g*(W-.035))), s-.03, s+.03, z0-.012, z1+.012, .10)
def face_m(v, W, z0=1.0):
    "wide black mask with a shallow V bar, angular lamps set low"
    b = rounded([(-.98, 1.17, .06), (.98, 1.17, .06), (1.02, 1.62, .10), (.86, 1.80, .06), (-.86, 1.80, .06), (-1.02, 1.62, .10)]); v.patch('gloss', 'F', b, .008, 0, True)
    for z, x in ((1.24, .92), (1.34, .95), (1.44, .97), (1.54, .98)): v.line('trim', 'F', [(-x, z), (x, z)], .040, .016)
    v.line('metal', 'F', [(-.94, 1.66), (-.40, 1.655), (0, 1.60), (.40, 1.655), (.94, 1.66)], .024, .018); v.patch('gloss', 'F', [(-.80, .60), (.80, .60), (.74, 1.07), (-.74, 1.07)], .008, 0, True, r=.05)
    for z in (.76, .86, .96): v.line('trim', 'F', [(-.72, z), (.72, z)], .035, .016)
    lamp(v, 'F', [(.82, .74, .02), (1.10, .70, .03), (1.20, .80, .03), (1.20, 1.03, .03), (1.02, 1.00, .04), (.80, .93, .03)], rim=.022, strip=[(.86, .775), (1.09, .738), (1.165, .815), (1.165, .98)])
    v.patch('head', 'F', [(.92, .50), (1.08, .50), (1.08, .59), (.92, .59)], .010, r=.03); v.plate(1, .50)
def face_a(v, W):
    "tapered louvre grille framed in body colour, sweeping lamps"
    b = rounded([(-.62, 1.17, .05), (.62, 1.17, .05), (.86, 1.74, .08), (-.86, 1.74, .08)]); v.patch('gloss', 'F', b, .008, 0, True); v.line('metal', 'F', b, .022, .014, True)
    for i in range(5): z = 1.235+i*.108; x = .60+(z-1.17)*.42; v.line('metal', 'F', [(-x, z), (x, z)], .042, .018)
    v.patch('trim', 'F', [(-1.18, .40), (1.18, .40), (1.18, .60), (-1.18, .60)], .008, 0, True, r=.04); v.patch('gloss', 'F', [(-.60, .66), (.60, .66), (.66, 1.06), (-.66, 1.06)], .008, 0, True, r=.05)
    for z in (.76, .86, .96): v.line('metal', 'F', [(-.60, z), (.60, z)], .020, .016)
    lamp(v, 'F', [(.74, .72, .03), (1.02, .69, .05), (1.20, .78, .05), (1.21, 1.06, .05), (1.08, 1.02, .08), (.76, .88, .04)], rim=.022, strip=[(.79, .755), (1.01, .728), (1.165, .81), (1.170, 1.0)])
    v.patch('head', 'F', [(.88, .46), (1.04, .46), (1.04, .54), (.88, .54)], .012, r=.03); v.plate(1, .50)
def tractor(v, face, H, wb=3.65, accent=False):
    W = 1.245; sf = 2.70; L = 2.28; truckcab(v, sf, W, H, L, roof=.85); face(v, W); cabside(v, W, H, L)
    a = sf-1.42; b = a-wb; R = .51; frame(v, b-.95, sf-.7); axles(v, W, [a], [b]); tank(v, a-2.05, a-1.00, W); v.sym('trim', W-.10, W-.03, b+.80, a-1.0+.0, .30, .42, .02)
    guard(v, b, R, W-.62, W-.02); v.box('trim', -.45, .45, b-.45, b+.55, 1.12, 1.16, .01); cyl(v, 'seam', (0, b+.15, 1.19), .46, .07, (0, 0, 1), 20); v.box('trim', -.8, .8, a-1.95, a-1.0, 1.08, 1.12, .01); tail(v, b-1.0, W)
    for x, m in ((-.25, 'tail'), (0, 'amber'), (.25, 'metal')): v.tube(m, [(x, sf-L-.02, 1.7+x*.2), (x, sf-L-.16, 1.35), (x*.8, sf-L-.05, 1.16)], .014, 6)
    v.kingpin = b+.15; return v
def tractor_m(M): return tractor(Vehicle('Long-haul tractor A', M), face_m, 3.78)
def tractor_a(M): return tractor(Vehicle('Long-haul tractor B', M), face_a, 3.86)
def body(v, s0, s1, W, z0, z1, ribs=0, corner='metal'):
    "plain box body with edge profiles and rear doors"
    v.box('cargo', -W, W, s0, s1, z0, z1, .03)
    for z in (z0, z1): v.sym(corner, W-.05, W+.012, s0-.005, s1+.005, z-.02 if z == z0 else z-.07, z+.08 if z == z0 else z+.012, .008)
    for s in (s0, s1): v.sym(corner, W-.06, W+.010, *sorted((s-(.012 if s == s0 else .05), s+(.05 if s == s0 else .012))), z0, z1, .008)
    for i in range(1, ribs+1): s = s0+(s1-s0)*i/(ribs+1); v.sym('trim', W-.01, W+.008, s-.022, s+.022, z0+.07, z1-.07, 0); v.sym('trim', W-.01, W+.02, s-.03, s+.03, z0-.04, z0+.12, .006)
    v.box('seam', -.006, .006, s0-.006, s0+.01, z0+.05, z1-.05, 0)
    for x in (.30, .78): v.sym('metal', x-.014, x+.014, s0-.045, s0-.017, z0+.02, z1-.03, .006); v.sym('metal', x-.02, x+.12, s0-.055, s0-.040, z0+.45, z0+.48, .004)
    for z in (z0+.3, (z0+z1)/2, z1-.3): v.sym('trim', W-.16, W-.01, s0-.025, s0, z-.03, z+.03, .005)
    v.sym('tail', W-.14, W-.05, s0-.03, s0, z1-.055, z1-.025, .005)
def trailer(M):
    "curtain-sided semitrailer; origin on the ground below the kingpin"
    v = Vehicle('Curtain-side semitrailer', M); W = 1.275; s1 = 1.62; s0 = s1-13.6; R = .51; v.dim = dict(Sf=s1, Sr=s0); body(v, s0, s1, W, 1.24, 3.98, 11)
    v.sym('trim', .42, .52, s0+.1, s1-.9, .84, 1.22, .01); cyl(v, 'metal', (0, 0, 1.19), .045, .12, (0, 0, 1), 10)
    for s in rng(s0+.5, s1-1.2, 8): v.box('trim', -W+.1, W-.1, s-.04, s+.04, 1.12, 1.23, 0)
    ax = [-6.55, -7.86, -9.17]
    for s in ax:
        for g in (1, -1): v.wheel(g*(W-.21), s, R, .385, 'truckfront')
        cyl(v, 'trim', (0, s, R), .075, 1.9, (1, 0, 0), 8); guard(v, s, R, W-.42, W-.02, .35, math.pi-.35)
    for g in (1, -1):
        v.box('trim', *sorted((g*.72, g*.84)), -2.55, -2.41, .22, 1.2, .01); v.box('trim', *sorted((g*.64, g*.92)), -2.62, -2.34, .16, .22, .01)
        for z in (.50, .80): v.box('metal', *sorted((g*(W-.06), g*(W-.03))), -5.75, -3.0, z, z+.11, .006)
        for s in (-3.2, -4.4, -5.55): v.box('trim', *sorted((g*(W-.10), g*(W-.06))), s-.03, s+.03, .5, 1.2, 0)
        for s in (-1.2, -4.4, -8.5, -11.2): v.box('amber', *sorted((g*(W-.02), g*(W+.012))), s-.05, s+.05, 1.16, 1.20, .004)
    v.box('trim', -.62, .62, -5.6, -4.5, .55, .85, .03); tail(v, s0, W, .92); return v
def boxtruck(M):
    "twelve-tonne city distribution truck with a tail lift"
    v = Vehicle('City box truck', M); W = 1.16; sf = 4.05; R = .43; truckcab(v, sf, W, 2.70, 1.72, .98, (1.62, 2.32), .16, .13, .34, 1.12, R, .42)
    b = rounded([(-.60, 1.02, .05), (.60, 1.02, .05), (.76, 1.40, .07), (-.76, 1.40, .07)]); v.patch('gloss', 'F', b, .008, 0, True); [v.line('metal', 'F', [(-x, z), (x, z)], .034, .018) for z, x in ((1.09, .59), (1.19, .63), (1.29, .67))]
    v.patch('trim', 'F', [(-1.08, .36), (1.08, .36), (1.08, .58), (-1.08, .58)], .008, 0, True, r=.04); lamp(v, 'F', [(.68, .64, .03), (.95, .62, .05), (1.11, .70, .05), (1.12, .92, .05), (.98, .90, .06), (.70, .80, .04)], rim=.020, strip=[(.72, .675), (.94, .654), (1.08, .73)]); v.plate(1, .47)
    a = sf-1.12; b_ = a-4.25; frame(v, -4.0, sf-.6, R, .72); axles(v, W+.02, [a], [b_], R); W2 = 1.25; body(v, -4.10, 2.18, W2, 1.08, 3.42, 0)
    v.blob('paint', (0, 2.72, 2.76), (.92, .50, .50), .75, 16, 8, lambda p: V((p.x, p.y*(1-.0*p.z), max(p.z, -.10)))); v.box('trim', -.5, .5, 1.95, 2.19, 2.7, 3.2, .06)
    v.sym('trim', .42, .5, -4.0, 2.1, .96, 1.08, 0); tank(v, .7, 1.6, W, 'trim', .42, .88); guard(v, b_, R, W-.56, W+.02, m='trim')
    for g in (1, -1):
        for z in (.46, .70): v.box('metal', *sorted((g*(W2-.07), g*(W2-.04))), b_+.62, .55, z, z+.10, .006)
        for s in (b_+.75, .4): v.box('trim', *sorted((g*(W2-.11), g*(W2-.07))), s-.03, s+.03, .46, 1.08, 0)
    v.box('metal', -W2+.02, W2-.02, -4.20, -4.145, 1.06, 2.55, .012); [v.box('trim', x-.03, x+.03, -4.215, -4.19, 1.1, 2.5, .005) for x in (-.8, 0, .8)]; tail(v, -4.12, W2, .80); return v
def tipper(M):
    "three-axle construction tipper"
    v = Vehicle('Construction tipper', M); W = 1.245; sf = 3.90; R = .51; truckcab(v, sf, W, 3.10, 1.85, 1.16, (2.02, 2.78), .12, .11, .42, 1.42, R, .30)
    b = rounded([(-1.0, 1.22, .05), (1.0, 1.22, .05), (1.02, 1.66, .08), (.88, 1.83, .05), (-.88, 1.83, .05), (-1.02, 1.66, .08)]); v.patch('gloss', 'F', b, .008, 0, True); [v.line('trim', 'F', [(-.96, z), (.96, z)], .045, .016) for z in (1.30, 1.42, 1.54)]; v.line('metal', 'F', [(-.94, 1.70), (-.4, 1.695), (0, 1.64), (.4, 1.695), (.94, 1.70)], .024, .018)
    v.patch('trim', 'F', [(-1.22, .44), (1.22, .44), (1.22, 1.12), (-1.22, 1.12)], .008, 0, True, r=.05); lamp(v, 'F', [(.80, .76), (1.12, .74), (1.17, .82), (1.17, 1.02), (.80, .98)], rim=.022, strip=[(.84, .80), (1.10, .78)]); [v.line('gloss', 'F', [(-.66, z), (.66, z)], .05, .014) for z in (.80, .92, 1.04)]; v.plate(1, .60)
    a = sf-1.42; r1 = a-3.65; r2 = r1-1.38; frame(v, r2-.85, sf-.7); axles(v, W, [a], [r1, r2]); tank(v, a-2.2, a-1.25, W, 'trim', .46, 1.0)
    for r_ in (r1, r2): guard(v, r_, R, W-.62, W-.02, .25, math.pi-.25)
    s0, s1, z0, z1, X = r2-.98, 1.72, 1.30, 2.42, 1.25; t = .06; v.box('cargo', -X+.03, X-.03, s0+.02, s1-.02, z0+.01, z0+.08, .01); v.sym('cargo', X-t, X, s0, s1, z0, z1, .012); v.box('cargo', -X+.012, X-.012, s1-t, s1+.012, z0+.01, z1+.42, .012); v.box('cargo', -X+.01, X-.01, s0-.03, s0+.04, z0+.02, z1-.04, .012); v.box('cargo', -X+.1, X-.1, s1-.05, s1+.75, z1+.36, z1+.42, .012)
    v.sym('cargo', X-.05, X+.045, s0-.02, s1+.01, z1-.10, z1+.01, .015)
    for s in rng(s0+.1, s1-.1, 7): v.sym('cargo', X-.02, X+.04, s-.05, s+.05, z0, z1-.05, .012)
    for x in rng(-.95, .95, 4): v.box('cargo', x-.04, x+.04, s0-.07, s0-.02, z0+.05, z1-.08, .01)
    v.box('trim', -X+.15, X-.15, s0, s1, 1.12, 1.30, .01); tail(v, r2-.88, W, .84); return v
CARS.update(tractor_m=(tractor_m, (.02, .10, .28)), tractor_a=(tractor_a, (.60, .62, .63)), trailer=(trailer, (.5, .5, .5)), boxtruck=(boxtruck, (.62, .64, .64)), tipper=(tipper, (.55, .16, .015)))

def lay_out(col):
    "every vehicle side by side in one collection tree; returns the roots"
    M = materials(); M['cargo'] = mat('Cargo body - recolour per instance', (.62, .64, .66), 0, .55); roots = {}
    row = [k for k in CARS if k not in ('tractor_m', 'tractor_a', 'trailer', 'boxtruck', 'tipper')]; place = {k: ((i-3.5)*3.1, 0, 0) for i, k in enumerate(row)}
    place.update(tractor_m=(-8.5, 12, 0), tractor_a=(-3.6, 12, 0), boxtruck=(3.0, 12, 0), tipper=(8.5, 12, 0)); king = 0
    for k, (fn, c) in CARS.items():
        v = fn(M)
        if k == 'trailer': at = (place['tractor_m'][0], 12-king, 0)
        else: at = place[k]
        if k == 'tractor_m': king = v.kingpin
        paint = mat('Paint - '+v.name+' - recolour per instance', c, .35, .28, 0, .8); roots[k] = v.build(paint, at, col, NOTES[k])
    return roots
NOTES = dict(saloon_e='executive saloon', saloon_b='mid-size saloon', estate_a='estate', hatch_v='compact hatchback', hatch_o='supermini', suv_v='crossover', van_v='seven-seat van', van_m='delivery van', tractor_m='tractor unit', tractor_a='tractor unit', trailer='semitrailer, origin at the kingpin', boxtruck='rigid truck', tipper='rigid three-axle tipper')
def studio():
    S = bpy.context.scene; S.name = 'German road vehicles'; S.unit_settings.system = 'METRIC'; st = bpy.data.collections.new('Studio'); S.collection.children.link(st)
    m = bpy.data.meshes.new('Studio floor'); m.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)]); m.materials.append(mat('Studio floor', (.30, .31, .32), 0, .6)); st.objects.link(bpy.data.objects.new('Studio floor', m))
    for loc, e, z in (((-14, -16, 12), 4200, 10), ((16, -6, 11), 3000, 10), ((0, 10, 16), 4500, 14)):
        l = bpy.data.lights.new('Softbox', 'AREA'); l.energy = e; l.size = z; o = bpy.data.objects.new('Softbox', l); st.objects.link(o); o.location = loc; o.rotation_euler = (V((0, 3, 0))-V(loc)).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('Studio sky'); S.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (.75, .82, .9, 1); b.inputs[1].default_value = .6
    for n, eye, to, lens in (('01 · Whole fleet', (-21, -23, 12), (-.3, 6.5, .6), 40), ('02 · Cars', (-15, -19, 7), (-1.2, 0, .4), 34), ('03 · Trucks', (-17, -7, 6.5), (-.5, 14, 1.2), 36), ('04 · Cars from behind', (14, 14, 7), (.6, 0, .4), 36)):
        c = bpy.data.cameras.new(n); c.lens = lens; o = bpy.data.objects.new(n, c); st.objects.link(o); o.location = eye; o.rotation_euler = (V(to)-V(eye)).to_track_quat('-Z', 'Y').to_euler()
    S.camera = bpy.data.objects['01 · Whole fleet']; S.render.engine = 'CYCLES'; S.cycles.samples = 48; S.render.resolution_x, S.render.resolution_y = 1600, 900
if __name__ == '__main__' and '--' in __import__('sys').argv:
    bpy.ops.wm.read_factory_settings(use_empty=True); top = bpy.data.collections.new('Vehicles'); bpy.context.scene.collection.children.link(top); lay_out(top); studio(); bpy.ops.wm.save_as_mainfile(filepath=__import__('sys').argv[-1], compress=True)
