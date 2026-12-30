"""Build the modular pedestrian and passenger kit (adults only).

blender -b --python tools/build-people-kit.py -- blender/traffic/people-kit.blend

Scene "People" holds example pedestrians and seated passengers, "Kit parts" every
single part. All parts share one skeleton per body and are recoloured per object.

Sculpting helpers: volumes are signed distance fields, turned into meshes with OpenVDB.

Axes: x = the person's left, y = backwards (they face -Y, glTF +Z), z = up, metres.
Fields are written in (X=|x|, F=forward, Z) so everything is mirrored by itself.
"""
import bpy, math
import numpy as np
import openvdb
from mathutils import Vector, Matrix, Quaternion

def sm(a, b, k):
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b+(a-b)*h-k*h*(1-h)
def smax(a, b, k): return -sm(-a, -b, k)
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def ell(P, c, r):
    q = [(P[i]-c[i]) for i in range(3)]; k0 = np.sqrt(sum((q[i]/r[i])**2 for i in range(3))); k1 = np.sqrt(sum((q[i]/r[i]**2)**2 for i in range(3)))
    return k0*(k0-1)/np.maximum(k1, 1e-6)
def cap(P, a, b, ra, rb=None, flat=1.):
    "tapered capsule; flat > 1 squeezes it front to back"
    rb = ra if rb is None else rb; d = [b[i]-a[i] for i in range(3)]; t = np.clip(sum((P[i]-a[i])*d[i] for i in range(3))/max(1e-9, sum(x*x for x in d)), 0, 1)
    return np.sqrt(sum(((P[i]-a[i]-d[i]*t)*(flat if i == 1 else 1))**2 for i in range(3)))-(ra+(rb-ra)*t)
def path(P, pts, rs):
    d = None
    for (a, b, ra, rb) in zip(pts, pts[1:], rs, rs[1:]): e = cap(P, a, b, ra, rb); d = e if d is None else np.minimum(d, e)
    return d
def tube(P, prof, f0=0.):
    "vertical elliptic column: prof rows are (z, half width, half depth, centre forward)"
    z = [p[0] for p in prof]; w, d, c = (np.interp(P[2], z, [p[i] for p in prof]) for i in (1, 2, 3)); q = np.sqrt((P[0]/w)**2+((P[1]-c-f0)/d)**2); return (q-1)*np.minimum(w, d)
def rot2(P, c, ang, ax=(1, 2)):
    "coordinates turned by ang around point c in one plane"
    P = list(P); u, v = P[ax[0]]-c[ax[0]], P[ax[1]]-c[ax[1]]; s, k = math.sin(ang), math.cos(ang); P[ax[0]] = c[ax[0]]+u*k+v*s; P[ax[1]] = c[ax[1]]-u*s+v*k; return P

def carve(field, lo, hi, vox):
    "sample field(P, x) over a box (x, forward, z) and return the zero surface"
    ax = [np.arange(lo[i]-2*vox, hi[i]+2*vox, vox, dtype=np.float32) for i in range(3)]; X, F, Z = np.meshgrid(*ax, indexing='ij')
    v = np.asarray(field((np.abs(X), F, Z), X), dtype=np.float32); v[0], v[-1], v[:, 0], v[:, -1], v[:, :, 0], v[:, :, -1] = vox, vox, vox, vox, vox, vox
    g = openvdb.FloatGrid(3*vox); g.copyFromArray(np.clip(v, -3*vox, 3*vox)); p, t, q = g.convertToPolygons(isovalue=0.)
    p = p*vox+np.array([a[0] for a in ax]); p[:, 1] *= -1; faces = t.tolist()+q.tolist(); return p, faces

def mat(name, c, rough=.75, metal=0., tint=True, sheen=0.):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); m.diffuse_color = (*c, 1)
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if tint:
        # vertex tint times instance colour, the same product three.js uses
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Tint'; x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1
        cs = [i for i in x.inputs if i.type == 'RGBA']; cs[0].default_value = (*c, 1); nt.links.new(a.outputs[0], cs[1]); nt.links.new(next(o for o in x.outputs if o.type == 'RGBA'), b.inputs['Base Color'])
    return m

def finish(name, pts, faces, slots=('Main',), rule=None, tint=None, target=None, smooth_it=1, bones=None, flat=False, relax=None):
    "mesh from points; rule(centres) picks the slot, tint(points, normals) the vertex colour"
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(pts).tolist(), [], faces); me.update()
    if me.polygons:
        A = np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal', A); G = np.empty(len(A)); me.polygons.foreach_get('center', G); G = G.reshape(-1, 3); ar = np.empty(len(me.polygons)); me.polygons.foreach_get('area', ar)
        if ((A.reshape(-1, 3)*(G-G.mean(0))).sum(1)*ar).sum() < 0: me.flip_normals()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ms = []
    if smooth_it: a = ob.modifiers.new('s', 'SMOOTH'); a.factor = .5; a.iterations = smooth_it
    if target and target < 2*len(faces): d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = target/(2*len(faces)); d.use_symmetry = False
    if ob.modifiers:
        dg = bpy.context.evaluated_depsgraph_get(); new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); old = ob.data; ob.data = new; bpy.data.meshes.remove(old); new.name = name; me = new
    me.materials.clear(); [me.materials.append(bpy.data.materials.get('Slot '+s) or bpy.data.materials.new('Slot '+s)) for s in slots]
    n = len(me.polygons); C = np.empty(n*3); me.polygons.foreach_get('center', C); C = C.reshape(-1, 3)
    if rule is not None: me.polygons.foreach_set('material_index', np.asarray(rule(C), dtype=np.int32))
    me.polygons.foreach_set('use_smooth', [not flat]*n); V = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); N = np.empty(len(V)*3); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)
    col = np.ones((len(V), 4)); 
    if tint is not None: col[:, :3] = np.clip(tint(V, N), 0, 1)
    la = me.color_attributes.new(name='Tint', type='FLOAT_COLOR', domain='POINT'); la.data.foreach_set('color', col.ravel()); me.color_attributes.active_color = la; me.update(); return ob

"""Heads, faces, hair and beards. Local origin: middle of the head; the neck runs down into the collar."""
HEADS = dict(
    f_young=dict(f=1, jaw=.92, nose=.85, nosew=.9, lip=1.15, age=0), f_adult=dict(f=1, jaw=.97, nose=.95, nosew=1.3, lip=1.45, age=.25), f_adult2=dict(f=1, jaw=1.0, nose=.90, nosew=.96, lip=1.05, age=.2, lid=.8, flatf=1), f_senior=dict(f=1, jaw=.98, nose=1.08, nosew=1.05, lip=.75, age=1),
    m_young=dict(f=0, jaw=1.03, nose=1., nosew=1., lip=.95, age=0), m_adult=dict(f=0, jaw=1.08, nose=1., nosew=1.4, lip=1.4, age=.3), m_adult2=dict(f=0, jaw=1.1, nose=1.16, nosew=1.08, lip=.85, age=.45), m_senior=dict(f=0, jaw=1.05, nose=1.18, nosew=1.18, lip=.65, age=1))
EYE = (.0315, .0705, .0035)
def skull(P, h):
    j = h['jaw']; f = h['f']; d = ell(P, (0, -.014, .040), (.0745, .0945, .0865)); d = sm(d, ell(P, (0, .022, -.022), (.0615, .064, .080)), .035)
    d = sm(d, cap(P, (.0, .055, -.092), (.012*j, .054, -.091), .0195 if not f else .0165), .030); d = sm(d, cap(P, (.046*j, .000, -.052), (.022*j, .044, -.088), .017, .014), .028)
    return d
def face(P, x, h):
    j, f, a = h['jaw'], h['f'], h['age']; n = h['nose']; w = h['nosew']; l = h['lip']; d = skull(P, h)
    d = sm(d, ell(P, (.040, .050, -.018), (.024, .021, .020)), .024)
    d = sm(d, cap(P, (.0, .0725, .026), (.036, .062, .026), .0105 if f else .0135), .020); d = sm(d, ell(P, (0, .055, .058), (.050, .024, .030)), .03)
    if a < .8: d = sm(d, ell(P, (.036, .040, -.044), (.022, .022, .030)), .034)
    # eye sockets, eyeballs' lids and their opening
    d = smax(d, -ell(P, (.031, .096, .004), (.021, .022, .0145)), .014)
    lid = np.sqrt((P[0]-EYE[0])**2+(P[1]-EYE[1])**2+(P[2]-EYE[2])**2)-.0143; d = sm(d, lid, .005)
    bag = ell(P, (.031, .0735, -.0115), (.013, .008, .004)); d = sm(d, bag, .008) if a > .5 else d
    # nose
    br = h.get('flatf', 0)*.004; d = sm(d, cap(P, (0, .0745-br, .013), (0, .0905*1+.004*n-br, -.024), .0062, .0088*(.8+.2*n)), .012); d = sm(d, ell(P, (0, .0945+.004*n-br, -.0285), (.0098*(.6+.4*w), .0100*n, .0088)), .007)
    d = sm(d, ell(P, (.0108*w, .0855, -.0325), (.0066*w, .0095, .0068)), .006); d = smax(d, -ell(P, (.0062*w, .0905, -.0395), (.0034*w, .0052, .0040)), .003)
    # mouth: muzzle, lips, parting line, philtrum
    d = sm(d, ell(P, (0, .058, -.057), (.034, .0225, .026)), .026); up = sm(cap(P, (.005, .0800, -.0545), (.0250, .0685, -.0560), .0040*l**.5, .0010), cap(P, (0, .0795, -.0556), (.005, .0800, -.0545), .0038*l**.5), .003); lo = cap(P, (0, .0785, -.0648), (.0220, .0705, -.0582), .0050*l**.5, .0010)
    d = sm(d, up, .0035); d = sm(d, lo, .0035); d = smax(d, -cap(P, (0, .0865, -.0594), (.0225, .0740, -.0566), .0013, .0005), .003); d = smax(d, -ell(P, (0, .0885, -.046), (.0028, .005, .006)), .004)
    d = smax(d, -ell(P, (0, .0835, -.0765), (.016, .0075, .0050)), .008)
    if a > .4: d = smax(d, -cap(P, (.0165*w**.5, .0865, -.036), (.0315, .0705, -.064), .0010*a+.0005, .0006), .008)
    if a > .6:
        for z in (.045, .055, .065): d = smax(d, -cap(P, (0, .0835-(z-.045)*.35, z), (.030, .0745-(z-.045)*.35, z+.002), .0011), .003)
        d = sm(d, ell(P, (.034, .030, -.088), (.014, .02, .014)), .02)
    # ears
    E = rot2(P, (0, -.012, -.006), -.18); E = rot2(E, (.074, -.012, 0), .45, (0, 1)); ear = ell(E, (.0775, -.014, -.004), (.0060, .0185, .0300*(1+.12*a))); ear = smax(ear, -ell(E, (.0835, -.011, .001), (.0050, .0105, .0185)), .004); ear = sm(ear, ell(E, (.0755, -.006, -.031), (.0055, .008, .009)), .006); d = sm(d, ear, .007)
    # neck and collar bones
    nr = .049 if f else .058; ne = cap(P, (0, -.022, -.045), (0, -.030, -.19), nr, nr*1.06, .95); ne = sm(ne, cap(P, (.030, -.012, -.055), (.010, .024, -.175), .011, .009), .02)
    if not f: ne = sm(ne, ell(P, (0, .030, -.128), (.009, .010, .013)), .012)
    d = sm(d, ne, .020); d = sm(d, ell(P, (0, -.022, -.235), (.125, .068, .055)), .05)
    # the opening between the lids comes last so nothing fills it
    op = ell(rot2(P, EYE, .10, (0, 2)), (EYE[0], EYE[1]+.015, EYE[2]-.0005), (.0138, .022, .0047*h.get('lid', 1)*(1-.12*a))); return smax(d, -op, .0015)
def headtint(h):
    def t(V, N):
        x, f, z = np.abs(V[:, 0]), -V[:, 1], V[:, 2]; c = np.ones((len(V), 3)); g = lambda cx, cf, cz, r: np.exp(-((x-cx)**2+(f-cf)**2+(z-cz)**2)/r**2)[:, None]
        c *= 1-g(.042, .065, -.028, .022)*np.array([.0, .07, .07]); c *= 1-g(0, .1, -.03, .012)*np.array([0, .10, .10]); c *= 1-g(.031, .080, -.010, .010)*np.array([.10, .14, .10])*(1+h['age'])
        w = .0236-np.abs(z+.0597-5.0*x**2)*1.0; lip = ss(-.0015, .0012, w-x)*ss(.0084*h['lip']**.5+.0008, .0062*h['lip']**.5, np.abs(z+.0597-5.0*x**2))*ss(.066, .072, f); k = np.array([.84, .58, .57]) if h['f'] else np.array([.90, .76, .74]); c = c*(1-lip[:, None])+k*lip[:, None]
        line = np.exp(-((z+.0594-4.8*x**2)/.0013)**2)*ss(.0265, .023, x)*ss(.066, .072, f); c *= 1-.45*line[:, None]; c *= 1-g(.0062*h['nosew'], .0905, -.039, .0042)*.6
        lash = np.exp(-(((x-EYE[0])/.0145)**4+((z-EYE[2]-.0045)/.0022)**2))*ss(.072, .078, f); c *= 1-(.62 if h['f'] else .35)*lash[:, None]; return c
    return t
def eyes(name, iris):
    "both eyeballs as one mesh: white, iris ring, pupil"
    vs, fs, mi = [], [], []; R = .0127; A = [0, .20, .23, .50, .55, .8, 1.15, 1.6]; n = 14
    for g in (1, -1):
        o = len(vs); vs.append((g*EYE[0], -EYE[1]-R, EYE[2]))
        for a in A[1:]:
            for j in range(n): b = 2*math.pi*j/n; vs.append((g*EYE[0]+R*math.sin(a)*math.cos(b), -EYE[1]-R*math.cos(a), EYE[2]+R*math.sin(a)*math.sin(b)))
        for j in range(n): fs.append((o, o+1+j, o+1+(j+1) % n)); mi.append(2)
        for i in range(len(A)-2):
            for j in range(n): fs.append((o+1+i*n+j, o+1+(i+1)*n+j, o+1+(i+1)*n+(j+1) % n, o+1+i*n+(j+1) % n)); mi.append(2 if i == 0 else 1 if i <= 2 else 0)
    ob = finish(name, np.array(vs), fs, ('Eye white', 'Iris', 'Pupil'), None, None, None, 0); ob.data.polygons.foreach_set('material_index', mi); return ob
def brows(name, h):
    f = h['f']; t = .0021 if f else .0033
    def fld(P, x):
        X = P[0]; arc = np.interp(X, [.010, .022, .036, .052], [.0256, .0276, .0286 if f else .0272, .0222 if f else .0228]); half = t*np.interp(X, [.010, .020, .040, .054], [.75, 1.1, .8, .15]); return np.maximum(face(P, x, h)-.0022, np.maximum(np.abs(P[2]-arc)-half, np.maximum(.0105-X, X-.054)))
    p, q = carve(fld, (-.06, .03, .012), (.06, .1, .038), .0014); return finish(name, p, q, ('Hair',), None, None, 420)
def strand(P, x, n=46, amp=.0022, wav=0.):
    a = np.arctan2(x, P[1]+.02); return amp*np.sin(a*n+wav*np.sin(P[2]*55)+3*np.sin(a*5))+amp*.6*np.sin(a*n*.43+1.7+wav*np.sin(P[2]*34+1))
def hairline(P, z0=.074, back=-.085, side=.052):
    "negative where hair may grow: above the forehead line, behind the temples, down to the nape"
    f = P[1]; z = P[2]; front = z0+.004-.35*np.minimum(P[0], .06)**1.0*.35; line = np.where(f > .0, front-(side+.058)*(1-ss(-.004, .074, f))**1.3+.003*np.sin(P[0]*260), -.045); line = np.where(f < -.0, -.045+(back+.045)*ss(0, .045, -f), line); return line-z
def hair(style, h):
    def fld(P, x):
        s = skull(P, h); b = sm(s, ell(P, (0, -.02, .045), (.078, .096, .086)), .02); hl = hairline(P, .066 if style in ('pixie', 'curly', 'afro') else .078); top = ss(.02, .11, P[2]); st = strand(P, x)
        ear = ell(P, (.080, -.012, -.006), (.022, .024, .036))
        def shell(t, k=.006, hl=hl): q = .22+.78*ss(.0, .034, -hl); return smax(b-(t+st)*q, hl, k)
        if style == 'crop': return np.maximum(shell(.005+.011*top+.002*np.sin(P[1]*160+np.sin(x*90)*2)*top), -ear)
        if style == 'buzz': return np.maximum(smax(b-.0042, hl, .003), -ear)
        if style == 'side-part':
            part = np.exp(-((x-.032)/.004)**2)*ss(.08, .1, P[2]+.0); sweep = .012*ss(-.03, .05, .032-x)*ss(.0, .06, P[1]); return np.maximum(shell(.007+.013*top+sweep-.008*part), -ear)
        if style == 'quiff': return np.maximum(np.minimum(shell(.005+.012*top), smax(ell(P, (0, .050, .108), (.058, .042, .028))-st*1.3, -(P[2]-.066), .006)), -ear)
        if style == 'curly': return np.maximum(shell(.017+.010*top+.0055*np.sin(x*190+1)*np.sin(P[1]*190)*np.sin(P[2]*190+.6), .01), -ear)
        if style == 'afro': return smax(ell(P, (0, -.026, .058), (.128, .130, .118))+.0040*np.sin(x*230)*np.sin(P[1]*230)*np.sin(P[2]*230), hl-.012, .014)
        if style == 'receding':
            hl2 = np.maximum(hl, .045*ss(-.05, .03, P[1])+P[2]-.040-.03*ss(.02, -.06, P[1])); return np.maximum(smax(b-.0065-st*.7, hl2, .004), -ear)
        if style == 'pixie': return np.maximum(shell(.012+.012*top+.010*ss(-.05, .06, x)*ss(0, .06, P[1]), .006, hl-.010*ss(-.01, .06, x)*ss(.03, .07, P[1])), -ear)
        if style == 'bob':
            c = sm(b-.014-st, np.maximum(tube(P, [(-.115, .083, .068, -.030), (-.04, .088, .082, -.026), (.04, .078, .09, -.020)])-st, P[2]-.045), .03); cut = np.maximum(-.108-P[2]+.10*0, 0*P[2]-1); fr = smax(c, -(ell(P, (0, .100, -.030), (.062, .080, .094))), .006); return np.maximum(np.maximum(fr, -.106-P[2]-.02*ss(0, .08, P[1])), P[1]-np.interp(P[2], [-.12, -.07, -.02, .03, .06], [.000, .016, .044, .074, .3]))
        if style in ('long', 'wavy'):
            w = strand(P, x, 40, .0028, 2.4 if style == 'wavy' else .25)*(1.5 if style == 'wavy' else 1); L = -.27 if style == 'long' else -.24
            c = sm(b-.013-w, np.maximum(P[2]-.045, tube(P, [(-.30, .098, .030, -.082), (-.17, .100, .038, -.070), (-.08, .090, .060, -.046), (.04, .078, .09, -.020)])-w), .03); c = smax(c, -ell(P, (0, .100, -.030), (.060, .082, .096)), .006); c = np.maximum(c, P[1]-np.interp(P[2], [-.12, -.05, .0, .05], [-.03, .012, .050, .12])); return np.maximum(c, L-P[2]+.012*np.sin(x*70))
        if style == 'ponytail':
            k = np.maximum(shell(.0085), -ear); tail = cap(P, (0, -.120, .058), (0, -.150, .020), .020, .026); tail = sm(tail, path(P, [(0, -.150, .020), (0, -.140, -.07), (0, -.120, -.17)], [.026, .026, .009]), .02); return sm(k, tail-st*.8, .012)
        if style == 'bun': return sm(np.maximum(shell(.0085), -ear), ell(P, (0, -.112, .078), (.036, .034, .033))+.0022*np.sin(np.arctan2(P[2]-.078, x)*3+P[1]*260), .010)
    return fld
HAIR = dict(crop=2200, buzz=1200, **{'side-part': 2400}, quiff=2600, curly=3200, afro=3000, receding=1500, pixie=2400, bob=2600, long=3000, wavy=3400, ponytail=2600, bun=2400)
def beard(kind, h):
    def fld(P, x):
        d = face(P, x, h); t = .0075 if kind == 'full' else .0045; mouth = ell(P, (0, .085, -.0605), (.0225, .03, .0070)); chin = np.maximum(d-t-strand(P, x, 60, .0012), P[2]+.040+.30*np.maximum(0, .058-P[1])*(-1)); chin = np.maximum(chin, -.118-P[2]); chin = np.maximum(chin, .004-P[1]); chin = np.maximum(chin, -mouth)
        cheek = np.maximum(chin, (P[2]+.052)-(.050-P[1]).clip(0, .05)*1.1); mo = np.maximum(np.maximum(d-t, np.abs(P[2]+.0462+7*P[0]**2)-.0050), np.maximum(P[0]-.030, .05-P[1]))
        if kind == 'moustache': return mo
        if kind == 'goatee': return np.minimum(mo, np.maximum(cheek, P[0]-.028))
        return np.minimum(cheek, mo)
    return fld
def make_head(k):
    h = HEADS[k]; p, f = carve(lambda P, x: face(P, x, h), (-.13, -.13, -.275), (.13, .115, .135), .0022); lo = lambda V, N: headtint(h)(V, N)
    return finish('Head · '+k, p, f, ('Skin',), None, lo, 5200)
def make_hair(s, sex='m'):
    p, f = carve(hair(s, HEADS['f_young' if sex == 'f' else 'm_young']), (-.14, -.21, -.31), (.14, .125, .185), .0032)
    root = lambda V, N: (.80+.20*ss(-.02, .09, V[:, 2])+.10*np.sin(np.arctan2(V[:, 0], -V[:, 1]+.02)*46))[:, None]*np.ones(3); return finish('Hair · '+s, p, f, ('Hair',), None, root, HAIR[s])
def make_beard(s):
    p, f = carve(beard(s, HEADS['m_adult2']), (-.08, 0, -.125), (.08, .115, .0), .0022); return finish('Beard · '+s, p, f, ('Hair',), None, None, 1100)

"""Two rigged bodies (joint heights in metres) and the clothes cut from them."""
BODY = dict(
    m=dict(sh=.160, hx=.092, ank=.085, knee=.495, hip=.925, waist=1.10, chest=1.29, shz=1.450, neck=1.50, head=1.660, up=.295, fo=.255, R=1.),
    f=dict(sh=.136, hx=.088, ank=.080, knee=.465, hip=.875, waist=1.045, chest=1.215, shz=1.352, neck=1.40, head=1.553, up=.270, fo=.235, R=.90))
SPREAD = .50
def joints(b):
    s, c = math.sin(SPREAD), math.cos(SPREAD); S = (b['sh'], -.012, b['shz']-.014); E = (S[0]+b['up']*s, -.016, S[2]-b['up']*c); W = (E[0]+b['fo']*s, -.004, E[2]-b['fo']*c); return S, E, W, (s, 0, -c)
def torso(P, b, sex):
    w, c, h, R = b['waist'], b['chest'], b['hip'], b['R']
    if sex == 'm':
        d = ell(P, (0, -.012, h+.035), (.162, .112, .135)); d = sm(d, ell(P, (0, .004, w), (.146, .104, .16)), .07); d = sm(d, ell(P, (0, -.006, c-.01), (.168, .116, .19)), .07); d = sm(d, ell(P, (.068, .055, c+.035), (.075, .048, .060)), .04)
    else:
        d = ell(P, (0, -.012, h+.03), (.166, .110, .125)); d = sm(d, ell(P, (0, .002, w+.02), (.116, .085, .14)), .07); d = sm(d, ell(P, (0, -.006, c+.005), (.134, .096, .165)), .06); d = sm(d, ell(P, (.062, .066, c-.005), (.058, .052, .056)), .03)
    d = sm(d, ell(P, (.066, -.072, h-.01), (.082, .062, .085)), .04); d = sm(d, cap(P, (0, -.016, b['shz']-.005), (b['sh']-.012, -.014, b['shz']-.030), .060*R, .044*R), .05); return sm(d, cap(P, (0, -.022, b['shz']+.01), (0, -.026, b['neck']+.03), .062*R, .054*R), .05)
def leg(P, b, sex):
    R = .97 if sex == 'm' else .95; x = b['hx']; d = cap(P, (x, -.005, b['hip']-.03), (x, .004, b['knee']), .088*R, .056*R); d = sm(d, cap(P, (x, .002, b['knee']), (x, -.012, b['ank']+.02), .053*R, .036*R), .03); return sm(d, ell(P, (x, -.028, b['knee']-.13), (.046*R, .042*R, .12)), .03)
def arm(P, b, sex, to=1.):
    S, E, W, _ = joints(b); R = 1. if sex == 'm' else .82; d = cap(P, S, E, .046*R, .039*R); d = sm(d, cap(P, E, W, .040*R, .026*R), .02); return sm(d, ell(P, tuple(E[i]*.7+W[i]*.3 for i in range(3)), (.041*R, .040*R, .07)), .02)
def hand(P, b, sex):
    S, E, W, u = joints(b); k = 1. if sex == 'm' else .88; a = lambda s, f, o=0.: (W[0]+u[0]*s*k-u[2]*o*k, W[1]+f*k, W[2]+u[2]*s*k+u[0]*o*k)
    d = cap(P, a(-.03, 0), a(.02, 0), .027*k, .024*k); d = sm(d, cap(P, a(.03, .012), a(.085, .022), .017*k, .013*k), .02); d = sm(d, cap(P, a(.03, -.010), a(.082, -.020), .017*k, .013*k), .02)
    for f, l in ((.026, .068), (.009, .078), (-.008, .072), (-.023, .056)): d = sm(d, np.minimum(cap(P, a(.080, f), a(.080+l*.5, f, -.004), .0092*k, .0082*k), cap(P, a(.080+l*.5, f, -.004), a(.080+l, f*.9, -.022), .0082*k, .0066*k)), .005)
    return sm(d, np.minimum(cap(P, a(.025, .020), a(.062, .044, -.010), .0125*k, .0100*k), cap(P, a(.062, .044, -.010), a(.095, .046, -.020), .0100*k, .0078*k)), .010)
# --- cloth ----------------------------------------------------------------
def along(P, b):
    "distance down the sleeve from the shoulder joint, and round it"
    S, _, _, u = joints(b); return sum((P[i]-S[i])*u[i] for i in range(3))
def folds(P, x, z0, amp, wl=.045, spread=.07):
    "soft diagonal creases bunching around one height"
    s = np.sign(x)+1.3; return amp*np.exp(-((P[2]-z0)/spread)**2)*np.sin(P[2]*2*np.pi/wl+5.5*np.sin(x*21+s)+3.4*np.sin(P[1]*24+s)+s)
def shell(P, x, b, sex, ease=.010, sleeve='long', hem=None, neck=.0, drape=.6, sease=None, flare=0., vneck=0., rib=0., quilt=0., fold=.0028):
    "upper garment: torso with draped flanks plus sleeves, cut at hem, cuffs and neckline"
    hem = b['hip']-.02 if hem is None else hem; S, E, W, u = joints(b); w, c, h, R = b['waist'], b['chest'], b['hip'], b['R']; t = torso(P, b, sex); mw, cd = (.150, .102) if sex == 'm' else (.128, .100)
    hw = (.160 if sex == 'm' else .158)+flare; dr = tube(P, [(hem-.05, hw, .112+flare*.8, -.012), (h, .157+flare*.5, .110+flare*.4, -.012), (w, mw, .100, 0), (c, mw, cd, 0)]); dr = np.maximum(dr, P[2]-c-.02); t = sm(t, dr+(1-drape)*.03, .04)
    seat = sm(cap(P, (b['hx'], -.006, h+.0), (b['hx'], -.004, h-.25), .098, .096), torso(P, b, sex)-.010, .03); t = sm(t, np.maximum(seat+(ease-.012)*0-.002, P[2]-h-.10), .045)
    q = quilt*np.abs(np.sin(np.pi*P[2]/.078))**.55 if quilt else 0; t = t-ease-q
    t = t-folds(P, x, w+.0, fold, .06, .10)-folds(P, x, c-.08, fold*.5, .07, .09)
    if rib: t = t+rib*.9*ss(hem+.075, hem+.045, P[2])
    d = t
    if sleeve != 'none':
        s = along(P, b); L = dict(long=b['up']+b['fo']-.004, half=b['up']*.62, three=b['up']+b['fo']*.45)[sleeve]; se = ease if sease is None else sease; a = arm(P, b, sex)
        a = sm(a, cap(P, S, tuple(S[i]+u[i]*L*1.02 for i in range(3)), .050*R, .041*R if sleeve == 'long' else .058*R), .02); qs = quilt*.8*np.abs(np.sin(np.pi*s/.070))**.55 if quilt else 0
        cr = fold*1.3*(np.exp(-((s-b['up'])/.06)**2)+.55*np.exp(-((s-L+.03)/.05)**2)*(sleeve == 'long')); a = a-se-qs-cr*np.sin(s*2*np.pi/.034+3.4*np.sin(P[1]*38+np.sign(x))+2*np.sin(P[0]*30))
        if rib: a = a+rib*.8*ss(L-.055, L-.035, s)
        a = np.maximum(a, s-L); a = smax(a, -s-.09, .02); d = sm(t, a, .035)
    d = smax(d, hem-P[2]+.006*np.cos(P[0]*14), .010); cut = ell((P[0], P[1], P[2]+.55*np.minimum(P[1], 0)), (0, .012, b['neck']+.050+neck*0), (.066*R+neck, .072*R+neck, .066+neck*.6)); d = smax(d, -cut, .004)
    if vneck: d = np.maximum(d, -np.maximum(P[0]-np.interp(P[2], [b['shz']-vneck, b['neck']+.02], [0, .060*R]), -P[1]))
    return d
def opening(P, b, top, bottom, wtop, wbot=.0, z1=None):
    "front wedge taken out of open jackets: half width grows from the bottom button upwards"
    g = np.interp(P[2], [bottom-.30, bottom, top], [wbot, .003, wtop]); return np.maximum(P[0]-g, -P[1]-0.)
def collar(P, b, h=.036, r=.0, lean=.010, notch=.028, t=.0042, z=None, thick=0.):
    R = b['R']; z0 = b['neck']-.012 if z is None else z; u = (P[2]-z0)/h; w = .066*R+r+lean*u; dpt = .070*R+r+lean*u; q = np.sqrt((P[0]/w)**2+((P[1]+.012-.010*(1-u))/dpt)**2); d = np.abs((q-1)*w)-t-thick
    d = np.maximum(d, np.maximum(z0-.018-P[2]+.0, P[2]-z0-h+.5*np.maximum(P[1], 0)*.5)); return np.maximum(d, -np.maximum(P[0]-notch*np.clip(u+.55, 0, 2), -P[1]))
def fallcollar(P, b, r=.004, h=.038, notch=.010, spread=.014, t=.0052):
    "stand with a turned-down leaf"
    R = b['R']; top = b['neck']+.030-.33*np.maximum(P[1], 0); u = np.clip((top-P[2])/h, -1, 2); stand = collar(P, b, .040, r-.002, .002, notch*.5, t); w = .067*R+r+.015*u; q = np.sqrt((P[0]/w)**2+((P[1]+.012)/(w*1.06))**2); leaf = np.abs((q-1)*w)-t; leaf = np.maximum(leaf, np.maximum(P[2]-top, top-h-.35*np.maximum(P[1], 0)-P[2])); leaf = np.maximum(leaf, -np.maximum(P[0]-notch-spread*np.clip(u, 0, 1), -P[1])); return np.minimum(leaf, np.maximum(stand, P[2]-top))
def pants(P, x, b, sex, cut='straight', hem=None, waist=None, fold=.0032):
    X = b['hx']; hem = b['ank']-.022 if hem is None else hem; wz = b['hip']+.115 if waist is None else waist; e = dict(slim=.006, straight=.011, wide=.018, tight=.0025)[cut]; hr = dict(slim=.047, straight=.057, wide=.090, tight=.038)[cut]; kr = dict(slim=.058, straight=.066, wide=.088, tight=.054)[cut]
    d = leg(P, b, sex); 
    if cut != 'tight': d = sm(d, sm(cap(P, (X, -.006, b['hip']-.03), (X, -.002, b['knee']), .092 if cut == 'wide' else .087, kr), cap(P, (X, -.002, b['knee']), (X, -.012, hem), kr, hr), .02), .02)
    k = fold*(0 if cut == 'tight' else .55); d = d-e-folds(P, x, b['knee']+.0, k, .040, .07)-folds(P, x, hem+.05, k*1.1, .034, .05)-folds(P, x, b['hip']-.09, k*.8, .05, .05); d = smax(d, -(P[0]-.004), .012) if cut != 'tight' else d
    t = np.maximum(torso(P, b, sex)-.0045, -P[2]+b['hip']-.10); d = sm(d, t, .03); return np.maximum(np.maximum(d, P[2]-wz), hem-P[2])
def skirt(P, x, b, sex, hem, w0=.0, w1=.20, pleat=.004, waist=None):
    wz = b['waist']-.01 if waist is None else waist; h = b['hip']; mid = (h+hem)/2; a = np.arctan2(x, P[1]+.012); g = ss(h+.02, hem, P[2]); pr = [(hem-.02, w1, w1*.82, -.010), (mid, (w1+.172)/2, (w1+.172)*.40, -.012), (h-.02, .172, .122, -.014), (h+.06, .158, .108, -.010), (wz, .124, .092, 0)]; d = tube(P, pr)-g*pleat*(np.sin(a*13+.5*np.sin(P[2]*9))+.4*np.sin(a*29)); d = sm(d, np.maximum(torso(P, b, sex)-.006, hem-P[2]), .02); return np.maximum(np.maximum(d, P[2]-wz), hem-P[2])
def shoe(P, b, kind):
    x = b['hx']; k = 1. if b['R'] == 1 else .90; q = ((P[0]-x)/k, (P[1]+.012)/k, P[2]/k); Q = rot2(q, (0, 0, 0), -.10, (0, 1)); sole = {'sneaker': .026, 'leather': .014, 'boot': .024, 'flat': .010}[kind]; wide = {'sneaker': 1.06, 'leather': .95, 'boot': 1.05, 'flat': .92}[kind]
    foot = sm(ell(Q, (0, -.030, .045), (.036*wide, .042, .048)), ell(Q, (.003, .115, .030), (.045*wide, .078, .034)), .05); foot = sm(foot, cap(Q, (0, .0, .070), (.002, .085, .040), .036*wide, .030), .03)
    f = Q[1]; wd = np.interp(f, [-.07, -.04, .03, .11, .16, .20], [.026, .037, .036, .049, .042, .018])*wide; e = np.maximum(np.abs(Q[0]-.004*ss(0, .1, f))-wd, np.maximum(f-.196, -.072-f)); so = np.maximum(e, np.abs(Q[2]-sole/2)-sole/2)
    if kind == 'leather': so = np.maximum(so, -np.maximum(np.abs(f-.045)-.035, Q[2]-.008))
    top = {'sneaker': .098, 'leather': .082, 'boot': .175, 'flat': .060}[kind]; col = cap(Q, (0, -.014, .06), (0, -.018, .20), .040, .046 if kind == 'boot' else .038); up = sm(foot, col, .02) if kind != 'flat' else foot; up = np.maximum(up, np.maximum(Q[2]-top+(.10*np.maximum(f-.0, 0) if kind != 'flat' else 0), .004-Q[2]))
    if kind == 'flat': up = np.maximum(up, -ell(Q, (0, .010, .075), (.031, .075, .045)))
    elif kind != 'boot': up = np.maximum(up, -cap(Q, (0, -.014, top-.012), (0, -.018, .20), .031, .034))
    if kind == 'sneaker':
        tongue = cap(Q, (0, .030, .098), (0, .075, .068), .017, .017)*1.; up = np.minimum(up, tongue); up = np.minimum(up, cap(Q, (-.022, .036, .092), (.022, .036, .092), .0036)); 
        for i in (1, 2, 3): up = np.minimum(up, cap(Q, (-.022, .036+.014*i, .090-.0095*i), (.022, .036+.014*i, .090-.0095*i), .0036))
    return np.minimum(up, so)*k

"""Garments, shoes and accessories, all cut for both bodies and weighted to the same joints."""
from mathutils.bvhtree import BVHTree
def strips(ob, items, slot, name=None):
    "ribbons and buttons laid on the front (or back) of a garment, joined into it as an extra slot"
    me = ob.data; t = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); vs, fs = [], []
    def hit(x, z, back=0):
        h = t.ray_cast(Vector((x, 1 if back else -1, z)), Vector((0, -1 if back else 1, 0))); return None if h[0] is None else (h[0]+Vector((0, .0018 if back else -.0018, 0)), h[1])
    for it in items:
        if it[0] == 'dot':
            _, x, z, r = it[:4]; h = hit(x, z)
            if h: o = len(vs); c = h[0]; vs += [c+Vector((r*math.cos(a), -.0012, r*math.sin(a))) for a in [math.tau*k/8 for k in range(8)]]+[c+Vector((r*1.1*math.cos(a), .002, r*1.1*math.sin(a))) for a in [math.tau*k/8 for k in range(8)]]; fs.append(tuple(range(o, o+8))); fs += [(o+k, o+8+k, o+8+(k+1) % 8, o+(k+1) % 8) for k in range(8)]
        else:
            _, pts, w = it[:3]; back = len(it) > 3 and it[3]; row = []; P = [Vector(p) for p in pts]; Q = []
            for a, b in zip(P, P[1:]): n = max(1, math.ceil((b-a).length/.022)); Q += [a.lerp(b, k/n) for k in range(n)]
            Q.append(P[-1])
            for i, q in enumerate(Q):
                d = (Q[min(i+1, len(Q)-1)]-Q[max(i-1, 0)]).normalized(); n = Vector((-d.y, d.x))*w/2; a, b = hit(*(q+n), back), hit(*(q-n), back); row.append((a, b))
            for (a, b), (c, d) in zip(row, row[1:]):
                if a and b and c and d and max((a[0]-c[0]).length, (b[0]-d[0]).length) < .06:
                    o = len(vs); vs += [a[0], b[0], d[0], c[0]]; q = (vs[o+1]-vs[o]).cross(vs[o+2]-vs[o]); fs.append((o, o+1, o+2, o+3) if (q.y < 0) != bool(back) else (o+3, o+2, o+1, o))
    if not fs: return ob
    o2 = finish(ob.name+' trim', np.array([tuple(v) for v in vs]), fs, (slot,), None, None, None, 0); return join(ob, o2)
def join(a, *bs):
    "join meshes keeping slot names and tints"
    n = a.name; V, F, MI, C, S, slots = [], [], [], [], [], []
    for o in (a, *bs):
        me = o.data; k = len(V); V += [tuple(v.co) for v in me.vertices]; F += [tuple(k+i for i in p.vertices) for p in me.polygons]; c = np.ones(len(me.vertices)*4); me.color_attributes['Tint'].data.foreach_get('color', c); C.append(c); names = [m.name[5:] for m in me.materials]
        for x in names:
            if x not in slots: slots.append(x)
        MI += [slots.index(names[p.material_index]) for p in me.polygons]; S += [p.use_smooth for p in me.polygons]
    for o in (a, *bs): m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
    me = bpy.data.meshes.new(n); me.from_pydata(V, [], F); [me.materials.append(bpy.data.materials.get('Slot '+x) or bpy.data.materials.new('Slot '+x)) for x in slots]; me.polygons.foreach_set('material_index', MI); me.polygons.foreach_set('use_smooth', S); la = me.color_attributes.new(name='Tint', type='FLOAT_COLOR', domain='POINT'); la.data.foreach_set('color', np.concatenate(C)); me.color_attributes.active_color = la; me.update()
    o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); return o
def box(b, z0, z1, x=.62, f=.24): return (-x, -f, z0), (x, f, z1)
def ao(b, sex):
    "a little baked shade under arms, between legs and below hems"
    def t(V, N):
        X = np.abs(V[:, 0]); z = V[:, 2]; a = 1-.16*np.exp(-((X-b['sh']+.03)/.035)**2-((z-b['shz']+.17)/.09)**2)-.18*np.exp(-(X/.03)**2-((z-b['hip']+.16)/.13)**2)*(z < b['hip']); a = a*(1-.10*np.clip(-N[:, 2], 0, 1)); return a[:, None]*np.ones(3)
    return t
def G(name, field, b, sex, z0, z1, tris, slot, vox=.0062, x=.62, f=.26, sm_=1, tint=None, slots=None, rule=None):
    p, q = carve(field, *box(b, z0, z1, x, f), vox); return finish(name, p, q, slots or (slot,), rule, tint or ao(b, sex), tris, sm_)

def tee(b, s): return G('T-shirt', lambda P, x: shell(P, x, b, s, .011, 'half', b['hip']-.045, .006, .8), b, s, b['hip']-.1, b['neck']+.06, 2200, 'Top')
def polo(b, s):
    o = G('Polo', lambda P, x: np.minimum(np.maximum(shell(P, x, b, s, .011, 'half', b['hip']-.045, .0, .7), -opening(P, b, b['neck']+.02, b['shz']-.10, .016, -.03)), fallcollar(P, b, .007, .034)), b, s, b['hip']-.1, b['neck']+.07, 2700, 'Top', .0055); return strips(o, [('dot', .008, b['shz']-.115, .0055), ('dot', .008, b['shz']-.150, .0055)], 'Buttons')
def shirt(b, s):
    o = G('Shirt', lambda P, x: np.minimum(np.maximum(shell(P, x, b, s, .010, 'long', b['hip']-.035, .0, .75), -opening(P, b, b['neck']+.02, b['shz']-.040, .013, -.03)), fallcollar(P, b, .006, .038)), b, s, b['hip']-.1, b['neck']+.07, 3200, 'Top', .0048); H = b['shz']-.07
    return strips(o, [('line', [(.017, b['hip']-.02), (.017, H)], .0022), *[('dot', 0, H-.085*i, .0055) for i in range(6)], ('line', [(.055, b['chest']+.045), (.110, b['chest']+.045)], .003)], 'Buttons')
def sweater(b, s): return G('Knit sweater', lambda P, x: np.minimum(shell(P, x, b, s, .016, 'long', b['hip']-.025, .004, .7, rib=.006, fold=.0034)+.0012*np.sin(x*330), collar(P, b, .020, .006, .002, 0, .006, b['neck']-.004)), b, s, b['hip']-.08, b['neck']+.06, 3000, 'Top')
def turtleneck(b, s): return G('Roll-neck', lambda P, x: np.minimum(shell(P, x, b, s, .008, 'long', b['hip']-.02, .0, .35, rib=.003), collar(P, b, .052, .001, .001, 0, .006, b['neck']-.004)), b, s, b['hip']-.08, b['neck']+.09, 2600, 'Top')
def hood(P, b, r=.0):
    z = b['neck']; h = ell(P, (0, -.098, z+.008), (.112+r, .066+r, .088+r)); h = np.maximum(h, -ell(P, (0, -.060, z+.055), (.080, .070, .075))); rim = tube(P, [(z-.05, .085, .098, -.018), (z+.02, .092, .104, -.024), (z+.05, .098, .102, -.034)]); rim = np.maximum(np.abs(rim)-.010, np.maximum(z-.045-P[2], P[2]-z-.030+.42*np.maximum(P[1]+.02, 0))); return sm(h, rim, .015)
def hoodie(b, s):
    def f(P, x):
        d = shell(P, x, b, s, .020, 'long', b['hip']-.045, .004, .85, rib=.008, fold=.0042); w = b['waist']; pk = np.maximum(np.maximum(P[0]-.120+.55*np.maximum(P[2]-w+.055, 0), np.abs(P[2]-w+.055)-.075), .02-P[1]); d = np.minimum(d, np.maximum(d-.0085, pk)); return sm(d, hood(P, b), .008)
    o = G('Hoodie', f, b, s, b['hip']-.1, b['neck']+.12, 3600, 'Top'); z = b['neck']-.045; return strips(o, [('line', [(.028, z), (.034, z-.13)], .0055), ('line', [(-.028, z), (-.031, z-.11)], .0055)], 'Cord')
def lapel(P, b, z0, z1, w0, wd=.040):
    "raised revers beside the opening"
    g = np.interp(P[2], [z0, z1], [.003, w0]); u = np.clip((P[2]-z0)/(z1-z0), 0, 1); e = P[0]-g; return ss(-.002, .003, e)*ss(wd*u**.7+.004, wd*u**.7, e)*ss(.0, .04, P[1])*(P[2] > z0)
def tailored(name, b, s, ease, hem, flare, z0, w0, tris, wbot=.03, col=.010, extra=0.):
    top = b['neck']+.02
    def f(P, x):
        d = shell(P, x, b, s, ease, 'long', hem, .008, .75, flare=flare, fold=.0024); d = d-.0055*lapel(P, b, z0, top, w0); d = np.maximum(d, -opening(P, b, top, z0, w0, wbot)); back = np.maximum(collar(P, b, .040, .010, .014, .01, .0050, b['neck']-.014), P[1]-.035); return np.minimum(d, back)
    o = G(name, f, b, s, hem-.05, b['neck']+.08, tris, 'Outer', .0058); pk = b['hip']+.045
    return strips(o, [*[('dot', .014, z0-.012-i*.10, .009) for i in range(2)], *[('line', [(g*.075, pk), (g*.140, pk+.006)], .005) for g in (1, -1)]], 'Zip')
def blazer(b, s): return tailored('Blazer', b, s, .019, b['hip']-.075, .010, b['waist']+.02, .058, 3400)
def coat(b, s): return tailored('Wool coat', b, s, .027, b['knee']+.06, .050, b['waist']+.07, .055, 3800, .05)
def zipped(name, b, s, ease, hem, tris, quilt=0., rib=0., hooded=False, open_=0., colh=.045, flare=0., drape=.85):
    def f(P, x):
        d = shell(P, x, b, s, ease, 'long', hem, .008, drape, quilt=quilt, rib=rib, flare=flare, fold=.0036); c = hood(P, b, .012) if hooded else collar(P, b, colh, .012, .004, .014, .007); d = sm(d, c, .006)
        if open_: d = np.maximum(d, -opening(P, b, b['neck']+.05, hem, open_+.018, open_*.6))
        return d
    o = G(name, f, b, s, hem-.05, b['neck']+.13, tris, 'Outer'); L = []
    if not open_: L.append(('line', [(0, hem+.01), (0, b['neck']+.005)], .011))
    L += [('line', [(g*.095, b['waist']-.02), (g*.135, b['waist']-.125)], .007) for g in (1, -1)]; return strips(o, L, 'Zip')
def puffer(b, s): return zipped('Puffer jacket', b, s, .022, b['hip']-.03, 4000, quilt=.017, colh=.058)
def bomber(b, s): return zipped('Bomber jacket', b, s, .023, b['hip']+.015, 3400, rib=.010, open_=.030)
def raincoat(b, s): return zipped('Rain jacket', b, s, .024, b['hip']-.13, 3600, hooded=True, flare=.025)
def denim(b, s):
    o = G('Denim jacket', lambda P, x: np.maximum(np.minimum(shell(P, x, b, s, .019, 'long', b['hip']+.0, .006, .7, rib=.004), fallcollar(P, b, .016, .046, .02, .035, .005)), -opening(P, b, b['neck']+.05, b['hip'], .050, .024)), b, s, b['hip']-.06, b['neck']+.08, 3300, 'Outer', .0058); c = b['chest']+.03
    return strips(o, [*[('line', [(g*.058, c), (g*.120, c), (g*.118, c-.055), (g*.089, c-.068), (g*.060, c-.055), (g*.058, c)], .0032) for g in (1, -1)], *[('line', [(g*.070, c-.075), (g*.058, b['hip']+.07)], .0032) for g in (1, -1)], *[('dot', g*.089, c-.014, .006) for g in (1, -1)]], 'Stitching')
def dress(b, s):
    hem = b['knee']-.02
    def f(P, x): u = shell(P, x, b, s, .008, 'three', b['waist']-.04, .016, .2); sk = skirt(P, x, b, s, hem, w1=.215, pleat=.007, waist=b['waist']+.03)-.003; return sm(u, sk, .015)
    o = G('Dress', f, b, s, hem-.03, b['neck']+.06, 3600, 'Top'); return strips(o, [('line', [(-.13, b['waist']+.012), (.13, b['waist']+.012)], .020), ('line', [(-.13, b['waist']+.012), (.13, b['waist']+.012)], .020, True)], 'Belt')
def trousers(name, cut, tris, slot='Bottom', hem=None, belt=True, denim_=False):
    def make(b, s):
        h = None if hem is None else b['knee']+hem; wz = b['hip']+.105
        def t(V, N):
            a = ao(b, s)(V, N)
            if denim_: a = a*(1+.28*np.exp(-((V[:, 2]-b['knee']-.10)/.16)**2-((np.abs(V[:, 0])-b['hx'])/.045)**2)*(V[:, 1] < 0))[:, None]
            return a
        o = G(name, lambda P, x: pants(P, x, b, s, cut, h), b, s, (b['ank']-.07) if h is None else h-.03, wz+.03, tris, slot, .0058, .24, .22, 1, t); L = []
        if belt: L = [('line', [(-.15, wz-.018), (.15, wz-.018)], .026), ('line', [(-.15, wz-.018), (.15, wz-.018)], .026, True)]
        o = strips(o, L, 'Belt') if L else o
        if belt or denim_: o = strips(o, [('line', [(0, wz-.03), (.004, b['hip']-.045)], .0035), *[('line', [(g*.075, wz-.034), (g*.098, wz-.075), (g*.135, wz-.090)], .0035) for g in (1, -1)], *[('line', [(g*.050, b['hip']+.03), (g*.050, b['hip']-.055), (g*.088, b['hip']-.072), (g*.125, b['hip']-.055), (g*.125, b['hip']+.03), (g*.050, b['hip']+.03)], .0035, True) for g in (1, -1)]], 'Stitching')
        return o
    return make
jeans = trousers('Jeans', 'slim', 2900, denim_=True); chinos = trousers('Chinos', 'straight', 2700); wide = trousers('Wide trousers', 'wide', 2700); shorts = trousers('Shorts', 'wide', 1800, hem=.035); leggings = trousers('Leggings', 'tight', 2000, belt=False)
def midi(b, s): return G('Pleated skirt', lambda P, x: skirt(P, x, b, s, b['knee']-.14, w1=.235, pleat=.009), b, s, b['knee']-.17, b['waist']+.02, 2600, 'Bottom', .006, .28, .24)
def pencil(b, s): return G('Pencil skirt', lambda P, x: skirt(P, x, b, s, b['knee']+.02, w1=.150, pleat=.0), b, s, b['knee']-.02, b['waist']+.02, 1700, 'Bottom', .006, .28, .24)
def shoes(kind, name):
    def make(b, s):
        z = {'sneaker': .026, 'leather': .014, 'boot': .024, 'flat': .010}[kind]*(1 if b['R'] == 1 else .9); y = lambda C: -C[:, 1]
        o = G(name, lambda P, x: shoe(P, b, kind), b, s, -.004, .22, 2600 if kind != 'flat' else 1700, 'Shoe', .0036, .17, .23, 1, lambda V, N: np.ones((len(V), 3)), ('Shoe', 'Sole' if kind == 'sneaker' else 'Dark sole', 'Cord'), lambda C: np.where(C[:, 2] < z, 1, np.where((kind == 'sneaker') & (np.abs(np.abs(C[:, 0])-b['hx']-.004) < .021) & (-C[:, 1] > .018) & (-C[:, 1] < .078) & (C[:, 2] > .058), 2, 0))); return o
    return make
def hands(b, s): return bare('Hands', b, s, lambda P: hand(P, b, s), b['up']+b['fo']-.075, 2600)
def arms(b, s): return bare('Bare arms', b, s, lambda P: sm(arm(P, b, s), hand(P, b, s), .015), b['up']*.35, 3600)
def bare(name, b, s, fn, cut, tris):
    S, E, W, u = joints(b); L = b['up']+b['fo']+.20
    def f(P, x): return np.maximum(fn(P), cut-along(P, b))
    def t(V, N): P = (np.abs(V[:, 0]), -V[:, 1], V[:, 2]); q = ss(b['up']+b['fo']+.11, b['up']+b['fo']+.17, along(P, b)); return 1-q[:, None]*np.array([.0, .10, .10])
    x = S[0]+u[0]*L+.05; p, q = [], []; 
    lo, hi = (S[0]-.06, -.09, S[2]+u[2]*L-.03), (x, .09, S[2]-cut*.8+.02)
    for g in (1, -1): a, c = carve(lambda P, X: f(P, X), lo if g > 0 else (-hi[0], lo[1], lo[2]), hi if g > 0 else (-lo[0], hi[1], hi[2]), .0034 if name == 'Hands' else .0040); n = sum(len(v) for v in p); p.append(a); q += [tuple(i+n for i in k) for k in c]
    return finish(name, np.concatenate(p), q, ('Skin',), None, t, tris)
def legs(b, s): return G('Bare legs', lambda P, x: np.maximum(sm(leg(P, b, s), ell(P, (b['hx'], .03, b['ank']-.03), (.032, .07, .035)), .03), np.maximum(P[2]-b['knee']-.10, .045-P[2])), b, s, .03, b['knee']+.13, 1700, 'Skin', .005, .2, .2)
# --- things people carry ----------------------------------------------------
def backpack(b, s):
    z = b['chest']-.055; c = -.215 if s == 'm' else -.195
    def f(P, x):
        d = np.sqrt(sum(np.maximum(np.abs(P[i]-m)-(r-.045), 0)**2 for i, m, r in ((0, 0, .145), (1, c, .078), (2, z, .215))))-.045; pk = np.sqrt(sum(np.maximum(np.abs(P[i]-m)-(r-.025), 0)**2 for i, m, r in ((0, 0, .110), (1, c-.075, .040), (2, z-.085, .095))))-.025; d = sm(d, pk, .008)
        top = b['shz']+.035; st = path(P, [(.075, -.135, b['shz']-.02), (.085, -.075, top+.020), (.092, .005, top+.018), (.095, .088, b['shz']-.05), (.105, .118, b['chest']-.03), (.140, .070, b['waist']+.01), (.150, -.060, b['waist']-.02), (.120, -.150, b['waist']-.02)], [.013]*8); return np.minimum(d, st)
    o = G('Backpack', f, b, s, z-.24, b['shz']+.09, 2600, 'Bag', .0058, .2, .36, 1); return strips(o, [('line', [(-.115, z+.02), (-.10, z+.135), (.10, z+.135), (.115, z+.02)], .006, True), ('line', [(-.09, z-.03), (.09, z-.03)], .006, True)], 'Zip')
def shoulderbag(b, s):
    x0 = (.215 if s == 'm' else .205); z = b['hip']+.02
    def f(P, x):
        d = np.sqrt(np.maximum(np.abs(x-x0)-.022, 0)**2+np.maximum(np.abs(P[1]-.015)-.115, 0)**2+np.maximum(np.abs(P[2]-z)-.080, 0)**2)-.022; fl = np.sqrt(np.maximum(np.abs(x-x0-.018)-.012, 0)**2+np.maximum(np.abs(P[1]-.015)-.120, 0)**2+np.maximum(np.abs(P[2]-z-.035)-.045, 0)**2)-.018; Q = (x, P[1], P[2]); top = b['shz']+.062
        st = path(Q, [(x0-.005, -.09, z+.08), (.13, -.150, b['chest']), (-.02, -.135, b['shz']-.02), (-.075, -.055, top), (-.080, .025, top-.012), (-.045, .100, b['shz']-.06), (.06, .152 if s == 'm' else .162, b['chest']-.02), (.16, .122, b['waist']-.02), (x0-.005, .11, z+.08)], [.009]*9); return np.minimum(np.minimum(d, fl), st)
    p, q = carve(f, (-.12, -.20, z-.12), (.28, .2, b['shz']+.09), .0055); return finish('Shoulder bag', p, q, ('Bag',), None, None, 1800)
def scarf(b, s):
    R = b['R']; z = b['neck']+.004
    def f(P, x):
        w = np.sqrt((P[0]/(.088*R))**2+((P[1]+.004)/(.098*R))**2); q = (w-1)*.09*R; d = np.sqrt(q**2+((P[2]-z+.10*np.clip(P[1], -.1, .1)*.9)*.80)**2)-.030-.0040*np.sin(P[2]*170+3*np.sin(x*14)); Q = (x, P[1], P[2]); tl = cap(Q, (.030, .108*R+.012, z-.02), (.048, .150 if s == 'm' else .160, z-.29), .034, .040, 1.); tl = np.maximum(np.maximum(tl, np.abs(P[1]-np.interp(P[2], [z-.29, z-.05], [.150, .118]))-.013), z-.30-P[2]); return sm(d, tl, .015)
    return G('Scarf', f, b, s, z-.33, z+.09, 1700, 'Scarf', .0052, .16, .22)
def headwear(kind):
    h = HEADS['m_young']
    def f(P, x):
        s = sm(skull(P, h), ell(P, (0, -.02, .045), (.078, .096, .086)), .02)
        if kind == 'beanie': d = s-.015-.0016*np.sin(np.arctan2(x, P[1]+.02)*50); lim = .040+.10*(P[1])*.25-P[2]; d = np.maximum(d, lim); return np.minimum(d, np.maximum(s-.021, np.maximum(lim, P[2]-.080)))
        if kind == 'cap':
            d = np.maximum(s-.012, .052-P[2]); u = P[1]-.055; pk = np.abs(P[2]-.056+.9*np.maximum(u, 0)**1.5*.9+4.5*P[0]**2)-.0030; ed = np.sqrt((P[0]/.072)**2+(np.maximum(u, 0)/.105)**2)-1; pk = np.maximum(np.maximum(pk, ed*.07), .02-P[1]); return np.minimum(d, pk)
        c = sm(s-.017, ell(P, (0, -.035, .035), (.088, .108, .096)), .02); nk = tube(P, [(-.20, .118, .112, -.02), (-.13, .088, .086, -.010), (-.06, .083, .090, -.012), (.0, .086, .10, -.012)]); nk = np.maximum(nk, P[2]-.01); c = sm(c, nk, .03); c = c-.0030*np.sin(P[2]*95+5*np.sin(x*20)+18*P[1])*ss(.03, -.05, P[2]); c = smax(c, -ell(P, (0, .115, -.014), (.057, .085, .082)), .006); return np.maximum(c, -.195-P[2])
    n = dict(beanie='Beanie', cap='Cap', headscarf='Headscarf')[kind]; p, q = carve(f, (-.14, -.17, -.21), (.14, .20, .16), .0036); return finish(n, p, q, ('Headwear',), None, None, dict(beanie=1400, cap=1300, headscarf=2600)[kind])
def glasses():
    def f(P, x):
        r = ell(P, (.0325, .0885, .001), (.0225, 9, .0180)); fr = np.maximum(np.abs(np.sqrt(((P[0]-.0325)/.0225)**2+((P[2]-.001)/.0175)**2)*.02-.02)-.0016, np.abs(P[1]-.0900+.10*P[0])-.0018); br = cap(P, (0, .0915, .006), (.011, .0895, .005), .0016); tm = path(P, [(.0545, .0845, .006), (.078, .070, .006), (.083, -.010, .004), (.080, -.028, -.014)], [.0018]*4); return np.minimum(np.minimum(fr, br), tm)
    p, q = carve(f, (-.09, -.04, -.03), (.09, .1, .03), .0013); return finish('Glasses', p, q, ('Frame',), None, None, 1100)
def headphones():
    def f(P, x):
        a = np.abs(np.sqrt((P[0]/.098)**2+((P[2]-.020)/.112)**2)-1)*.1-.0050; band = np.maximum(np.maximum(a, np.abs(P[1]+.012)-.011), .01-P[2]); cup = np.maximum(np.sqrt((P[1]+.010)**2+((P[2]+.004)*.85)**2)-.034, np.abs(P[0]-.094)-.013); return sm(band, cup, .006)
    p, q = carve(f, (-.12, -.06, -.06), (.12, .04, .15), .0032); return finish('Headphones', p, q, ('Frame',), None, None, 1200)
def phone(b, s):
    S, E, W, u = joints(b); c = [W[i]+u[i]*.105 for i in range(3)]
    def f(P, x): a = sum((P[i]-c[i])*u[i] for i in range(3)); o = (P[0]-c[0])*-u[2]+(P[2]-c[2])*u[0]; return np.where(x > 0, np.maximum(np.maximum(np.abs(a)-.074, np.abs(P[1]-c[1]-.0)-.036), np.abs(o+.024)-.0045), 1)
    p, q = carve(f, (c[0]-.1, -.06, c[2]-.11), (c[0]+.1, .06, c[2]+.1), .0030); return finish('Phone', p, q, ('Frame',), None, None, 200)
def cane(b, s):
    S, E, W, u = joints(b); c = [W[i]+u[i]*.075 for i in range(3)]; o = finish('Walking stick', *tubemesh([(c[0], .055, c[2]-.02), (c[0], .03, c[2]+.004), (c[0], -.03, c[2]+.006), (c[0], -.052, c[2]-.012), (c[0], -.056, c[2]-.05), (c[0], -.056, -.012)], .0105), ('Bag',), None, None, None, 0); return o
def tubemesh(P, r, n=8):
    vs, fs = [], []; P = [Vector(p) for p in P]
    for i, p in enumerate(P):
        t = (P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized(); a = Vector((1, 0, 0)); a = (a-t*a.dot(t)).normalized(); c = t.cross(a); vs += [tuple(p+(a*math.cos(k)+c*math.sin(k))*r) for k in [math.tau*j/n for j in range(n)]]
    for i in range(len(P)-1): fs += [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for j in range(n)]
    return np.array(vs), fs+[tuple(range(n))[::-1], tuple((len(P)-1)*n+j for j in range(n))]

"""Skeleton, shared skin weights, the heavier build and poses."""
def bones(b):
    S, E, W, u = joints(b); B = [('hips', None, (0, .005, b['hip']+.02), (0, .005, b['waist']-.01)), ('spine', 'hips', (0, .005, b['waist']-.01), (0, .008, b['waist']+.10)), ('chest', 'spine', (0, .008, b['waist']+.10), (0, .02, b['neck']-.02)), ('neck', 'chest', (0, .024, b['neck']-.02), (0, .016, b['head']-.075)), ('head', 'neck', (0, .016, b['head']-.075), (0, .016, b['head']+.12))]
    for g, n in ((1, 'L'), (-1, 'R')):
        f = lambda p: (g*p[0], -p[1], p[2]); H = tuple(W[i]+u[i]*.09 for i in range(3)); x = b['hx']
        B += [('upper_arm.'+n, 'chest', f(S), f(E)), ('forearm.'+n, 'upper_arm.'+n, f(E), f(W)), ('hand.'+n, 'forearm.'+n, f(W), f(H)), ('thigh.'+n, 'hips', (g*x, .004, b['hip']), (g*x, -.002, b['knee'])), ('shin.'+n, 'thigh.'+n, (g*x, -.002, b['knee']), (g*x, .012, b['ank'])), ('foot.'+n, 'shin.'+n, (g*x, .012, b['ank']), (g*x, -.12, .03))]
    return B
def armature(name, b):
    a = bpy.data.armatures.new(name); o = bpy.data.objects.new(name, a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
    for n, p, h, t in bones(b): e = a.edit_bones.new(n); e.head, e.tail = h, t; e.parent = a.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT'); o.show_in_front = False; a.display_type = 'STICK'; return o
def region(V, b, sex):
    P = (np.abs(V[:, 0]), -V[:, 1], V[:, 2]); S, E, W, u = joints(b); s = along(P, b); r = np.sqrt(np.maximum(sum((P[i]-S[i]-u[i]*np.maximum(s, 0))**2 for i in range(3)), 1e-12)); return P, s, r, ss(-.012, .050, torso(P, b, sex)-(r-.052))*ss(-.06, .02, s)*ss(W[2]-.05, W[2]+.0, V[:, 2])
def weights(V, b, sex, kind='body'):
    x, z = V[:, 0], V[:, 2]; W = {}; L = b['up']
    if kind in ('head',): W['head'] = np.ones(len(V)); return W
    if kind == 'neckhead': z = z; h = ss(b['head']-.115, b['head']-.065, z); c = ss(b['neck']+.005, b['neck']-.045, z); W['head'] = h; W['chest'] = c; W['neck'] = np.clip(1-h-c, 0, 1); return W
    P, s, r, a = region(V, b, sex)
    if kind in ('hand', 'prop'): a = np.ones(len(V))
    if kind in ('leg', 'trouser', 'bag'): a = a*0
    fo = ss(L-.035, L+.035, s); ha = ss(L+b['fo']-.018, L+b['fo']+.014, s); ha = ha*0+1 if kind == 'prop' else ha; fo = fo*0+1 if kind == 'prop' else fo; soft = .14 if kind == 'skirt' else .022; g = ss(-soft, soft, x); lw = ss(b['hip']+.06, b['hip']-.08, z)*(.92 if kind == 'skirt' else 1); lw = lw*0 if kind == 'bag' else lw; sh = ss(b['knee']+.045, b['knee']-.045, z)*(0 if kind == 'skirt' else 1); ft = ss(b['ank']+.035, b['ank']-.005, z)*(kind not in ('skirt', 'trouser')); side = (x > 0)*1.
    for n, q, e in (('L', g, side), ('R', 1-g, 1-side)):
        W['upper_arm.'+n] = a*e*(1-fo); W['forearm.'+n] = a*e*fo*(1-ha); W['hand.'+n] = a*e*fo*ha; t = (1-a)*lw*q; W['thigh.'+n] = t*(1-sh); W['shin.'+n] = t*sh*(1-ft); W['foot.'+n] = t*sh*ft
    t = (1-a)*(1-lw); sp = ss(b['waist']-.06, b['waist']+.05, z); ch = ss(b['waist']+.05, b['waist']+.15, z)
    if kind == 'bag': sp = ch = sp*0+1
    W['hips'] = t*(1-sp); W['spine'] = t*sp*(1-ch); W['chest'] = t*sp*ch; return W
def heavier(V, b, sex, kind):
    "offsets of the fuller build; the same field for skin and every layer of cloth"
    if kind in ('head', 'prop'): return V*0
    P, s, r, a = region(V, b, sex); a = a if kind not in ('leg', 'trouser', 'hand', 'skirt', 'bag', 'neckhead') else a*0+(kind == 'hand'); z = V[:, 2]; D = np.zeros_like(V); q = np.sqrt(V[:, 0]**2+V[:, 1]**2)+1e-6; fr = np.clip(-V[:, 1]/q, -1, 1); belly = np.exp(-((z-b['waist']+.03)/.15)**2)
    t = ss(b['hip']-.16, b['hip']-.02, z)*ss(b['neck']+.02, b['shz']-.10, z); w = (1-a)*t*(.016+belly*(.034+.034*np.maximum(fr, 0))); w = w*np.clip(q/.05, 0, 1); D[:, 0] += V[:, 0]/q*w; D[:, 1] += V[:, 1]/q*w
    lx = np.sign(V[:, 0])*b['hx']; dx, dy = V[:, 0]-lx, V[:, 1]; l = np.sqrt(dx**2+dy**2)+1e-6; v = (1-a)*(1-ss(b['hip']-.16, b['hip']-.02, z))*ss(.10, .40, z)*.012*np.clip(l/.04, 0, 1); v = v*(kind != 'skirt')+.02*(kind == 'skirt')*(1-ss(b['hip']-.16, b['hip']-.02, z)); D[:, 0] += dx/l*v; D[:, 1] += dy/l*v
    ar = a*ss(b['up']+b['fo'], b['up']*.8, s)*.009; S, E, W, u = joints(b); C = np.stack([np.sign(V[:, 0])*(S[0]+u[0]*np.maximum(s, 0)), 0*z-S[1], S[2]+u[2]*np.maximum(s, 0)], 1); R = V-C; n = np.linalg.norm(R, axis=1)+1e-6; D += R/n[:, None]*(ar*np.clip(n/.03, 0, 1))[:, None]; D[:, 0] += np.sign(V[:, 0])*a*.018; return D
def skin(ob, b, sex, kind):
    "vertex groups and shape key"
    me = ob.data; V = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); W = weights(V, b, sex, kind); T = sum(W.values()); T[T == 0] = 1
    for n, w in W.items():
        w = w/T
        if w.max() < .01: continue
        vg = ob.vertex_groups.new(name=n)
        for i in np.nonzero(w > .01)[0]: vg.add([int(i)], float(w[i]), 'REPLACE')
    ob.shape_key_add(name='Basis'); k = ob.shape_key_add(name='Build · heavier'); k.data.foreach_set('co', (V+heavier(V, b, sex, kind)).ravel()); k.value = 0; ob['kind'] = kind
    N = np.empty(len(V)*3); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)
    if kind == 'body': k = ob.shape_key_add(name='Fit · under a jacket'); r = region(V, b, sex)[3]; k.data.foreach_set('co', (V-N*(.010+.016*r)[:, None]).ravel())
    if kind == 'body': k = ob.shape_key_add(name='Fit · tucked in'); H = V*[1, 1, 0]; H /= np.linalg.norm(H, axis=1)[:, None]+1e-6; d = np.maximum(torso((np.abs(V[:, 0]), -V[:, 1], V[:, 2]), b, sex)+.006, 0); k.data.foreach_set('co', (V-H*(1.25*d*(1-r)*ss(b['waist']+.05, b['waist']-.015, V[:, 2]))[:, None]).ravel())
    if kind == 'bag':
        k = ob.shape_key_add(name='Fit · over a jacket'); q = np.sqrt(V[:, 0]**2+V[:, 1]**2)+1e-6; D = V*0; o = .017*np.clip(q/.05, 0, 1); D[:, 0], D[:, 1] = V[:, 0]/q*o, V[:, 1]/q*o; D[:, 2] = .016*ss(b['shz']-.06, b['shz']+.02, V[:, 2]); k.data.foreach_set('co', (V+D).ravel())
    for k in ob.data.shape_keys.key_blocks[1:]: k.value = 0
    return ob
POSES = dict(
    stand={'upper_arm.L': (4, 13, 0), 'upper_arm.R': (-2, 14, 0), 'forearm.L': (-14, 0, 0), 'forearm.R': (-10, 0, 0), 'thigh.R': (-3, -3, 0), 'shin.R': (6, 0, 0), 'foot.R': (-3, 0, 0), 'thigh.L': (1, -2, 0), 'head': (2, 0, 6)},
    walk={'thigh.L': (-27, 0, 0), 'shin.L': (8, 0, 0), 'foot.L': (12, 0, 0), 'thigh.R': (17, 0, 0), 'shin.R': (30, 0, 0), 'foot.R': (-2, 0, 0), 'upper_arm.L': (20, 13, 0), 'forearm.L': (-14, 0, 0), 'upper_arm.R': (-24, 13, 0), 'forearm.R': (-26, 0, 0), 'chest': (2, 0, 5), 'hips': (2, 0, -4)},
    phone={'upper_arm.L': (-22, 10, 0), 'forearm.L': (-88, 0, -24), 'hand.L': (8, 0, 0), 'upper_arm.R': (-3, 13, 0), 'forearm.R': (-14, 0, 0), 'head': (20, 0, 8), 'neck': (8, 0, 0), 'thigh.R': (-5, -3, 0), 'shin.R': (9, 0, 0), 'foot.R': (-4, 0, 0)},
    sit={'thigh.L': (-84, -5, 0), 'shin.L': (82, 0, 0), 'thigh.R': (-84, -5, 0), 'shin.R': (76, 0, 0), 'foot.R': (6, 0, 0), 'upper_arm.L': (-20, 12, 0), 'forearm.L': (-48, 0, -26), 'hand.L': (6, 0, 0), 'upper_arm.R': (-17, 12, 0), 'forearm.R': (-52, 0, -26), 'hand.R': (8, 0, 0), 'head': (4, 0, -8)},
    lean={'spine': (6, 0, 0), 'chest': (7, 0, 0), 'neck': (-3, 0, 0), 'head': (-8, 0, 5), 'upper_arm.L': (-22, 11, 0), 'forearm.L': (-14, 0, 0), 'hand.L': None, 'upper_arm.R': (-6, 13, 0), 'forearm.R': (-20, 0, 0), 'thigh.L': (-10, -1, 0), 'shin.L': (12, 0, 0), 'thigh.R': (4, -1, 0), 'shin.R': (6, 0, 0)},
    hold={'upper_arm.R': (-8, 13, 0), 'forearm.R': (-66, 0, -26), 'upper_arm.L': (3, 13, 0), 'forearm.L': (-12, 0, 0), 'head': (0, 0, -14), 'thigh.L': (-6, -4, 0), 'shin.L': (9, 0, 0), 'foot.L': (-3, 0, 0)})
def pose(arm, name):
    "angles in degrees: forward swing about x, sideways towards the body, twist"
    done = {}
    for n, v in POSES[name].items():
        if v is None:
            # keep a stick upright whatever the arm does
            R = (done['upper_arm.'+n[-1]] @ done['forearm.'+n[-1]]).inverted(); pb = arm.pose.bones[n]; q = pb.bone.matrix_local.to_quaternion(); pb.rotation_quaternion = q.inverted() @ R @ q; continue
        sw, dn, tw = v; pb = arm.pose.bones[n]; g = -1 if n.endswith('R') else 1; dn += math.degrees(SPREAD)-19.5 if n.startswith('upper') else 0
        R = Quaternion((0, 0, 1), math.radians(tw)*(g if '.' in n else 1)) @ Quaternion((1, 0, 0), math.radians(sw)) @ Quaternion((0, 1, 0), math.radians(dn)*g); done[n] = R; q = pb.bone.matrix_local.to_quaternion(); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q.inverted() @ R @ q

"""Colours, the example people and the display scene."""
SKIN = dict(porcelain=(.73, .45, .33), fair=(.65, .375, .25), olive=(.56, .33, .20), tan=(.44, .235, .135), brown=(.27, .132, .072), deep=(.125, .060, .036))
HAIRC = dict(black=(.012, .010, .010), dark=(.045, .024, .014), brown=(.115, .055, .028), blond=(.42, .26, .11), copper=(.24, .075, .025), grey=(.27, .265, .26), white=(.62, .61, .59))
IRIS = dict(blue=(.10, .22, .34), brown=(.075, .036, .016), green=(.11, .17, .08), grey=(.20, .24, .27))
C = dict(white=(.72, .71, .68), cream=(.62, .54, .42), sand=(.44, .33, .21), camel=(.36, .20, .09), navy=(.018, .030, .075), denim=(.050, .095, .19), washed=(.17, .26, .37), black=(.016, .016, .018), charcoal=(.050, .052, .058), grey=(.22, .23, .24), sage=(.20, .25, .17), forest=(.022, .070, .042), burgundy=(.13, .016, .028), rust=(.36, .095, .030), mustard=(.52, .29, .035), sky=(.27, .42, .58), rose=(.56, .25, .25), teal=(.020, .16, .17), lilac=(.36, .29, .47), yellow=(.72, .46, .02), brown=(.085, .042, .022), olive=(.10, .10, .042), red=(.42, .025, .025))
KIND = dict(skirt=('Dress', 'Pleated skirt', 'Pencil skirt', 'Wool coat'), hand=('Hands', 'Bare arms'), trouser=('Jeans', 'Chinos', 'Wide trousers', 'Shorts', 'Leggings'), leg=('Bare legs', 'Sneakers', 'Leather shoes', 'Ankle boots', 'Ballerinas'), bag=('Backpack', 'Shoulder bag', 'Scarf'), prop=('Phone', 'Walking stick'))
WEAR = dict(tee=tee, polo=polo, shirt=shirt, sweater=sweater, turtleneck=turtleneck, hoodie=hoodie, dress=dress, blazer=blazer, coat=coat, puffer=puffer, bomber=bomber, raincoat=raincoat, denim=denim, jeans=jeans, chinos=chinos, wide=wide, shorts=shorts, leggings=leggings, midi=midi, pencil=pencil, sneakers=shoes('sneaker', 'Sneakers'), leather=shoes('leather', 'Leather shoes'), boots=shoes('boot', 'Ankle boots'), flats=shoes('flat', 'Ballerinas'), hands=hands, arms=arms, legs=legs, backpack=backpack, bag=shoulderbag, scarf=scarf, phone=phone, cane=cane)
FONLY = {'dress', 'midi', 'pencil', 'leggings', 'wide', 'flats'}; TOPS = {'tee', 'polo', 'shirt', 'sweater', 'turtleneck', 'hoodie', 'dress'}; OUT = {'blazer', 'coat', 'puffer', 'bomber', 'raincoat', 'denim'}; LOW = {'jeans', 'chinos', 'wide', 'shorts', 'leggings', 'midi', 'pencil'}; SHOE = {'sneakers', 'leather', 'boots', 'flats'}
PARTS = {}
def lift(o, sex):
    o.data.transform(Matrix.Translation((0, .014, BODY[sex]['head']))@Matrix.Scale(1 if sex == 'm' else .95, 4)); return o
def part(key, sex):
    "build a kit part once and keep it"
    if (key, sex) in PARTS: return PARTS[key, sex]
    b = BODY[sex]; g, _, k = key.partition(':')
    if k:
        o = dict(head=lambda: make_head(k), brows=lambda: brows('Brows · '+k, HEADS[k]), hair=lambda: make_hair(k, sex), beard=lambda: make_beard(k), hat=lambda: headwear(k), worn=lambda: glasses() if k == 'glasses' else headphones(), eyes=lambda: eyes('Eyes', 0))[g](); lift(o, sex); kind = 'neckhead' if g == 'head' or k == 'headscarf' else 'head'
    else: o = WEAR[key](b, sex); kind = next((n for n, v in KIND.items() if o.name.split('.')[0] in v), 'body')
    skin(o, b, sex, kind); o.name = o.name.split('.')[0]+(' · women' if sex == 'f' else ' · men'); o.data.name = o.name; PARTS[key, sex] = o; bpy.context.scene.collection.objects.unlink(o); return o
def paint(slot, look):
    c = look.get(slot)
    if slot == 'Skin': return mat('Skin · '+look['skin'], SKIN[look['skin']], .52)
    if slot == 'Hair': return mat('Hair · '+look['haircol'], HAIRC[look['haircol']], .55)
    if slot == 'Eye white': return mat('Eye white', (.60, .58, .56), .25, tint=False)
    if slot == 'Pupil': return mat('Pupil', (.004, .004, .004), .15, tint=False)
    if slot == 'Iris': return mat('Iris · '+look['iris'], IRIS[look['iris']], .2, tint=False)
    if slot == 'Dark sole': c = 'black'
    if slot in ('Zip', 'Frame'): c = c or 'charcoal'
    if slot in ('Stitching',): c = c or 'camel'
    if slot == 'Buttons': c = c or 'cream'
    if slot == 'Belt': c = c or 'brown'
    if slot in ('Cord', 'Sole'): c = c or 'white'
    c = c or 'grey'; r = dict(Shoe=.5, Bag=.6, Belt=.5, Frame=.35, Zip=.4).get(slot, .86); r = .42 if slot == 'Outer' and look.get('gloss') else r
    return mat(f"{'Leather' if slot in ('Shoe', 'Belt', 'Bag') else 'Detail' if slot in ('Zip', 'Frame', 'Buttons', 'Cord', 'Sole', 'Stitching') else 'Shell' if r == .42 else 'Cloth'} · {c}", C[c], r, sheen=.15 if r > .8 else 0)
def person(name, sex, head, hair_, wear, look, pose_='stand', at=(0, 0), turn=0., build=0., height=1., extra=(), beard_=None, col=None, drop=0.):
    b = BODY[sex]; a = armature(name, b); keys = ['head:'+head, 'eyes:x', 'brows:'+head]+(['hair:'+hair_] if hair_ else [])+(['beard:'+beard_] if beard_ else [])+list(wear)+list(extra); keys.append('arms' if 'tee' in wear or 'polo' in wear or 'dress' in wear else 'hands')
    if {'shorts', 'dress', 'midi', 'pencil'} & set(wear): keys.append('legs')
    for k in keys:
        m = part(k, sex); o = bpy.data.objects.new(name+' · '+m.name.split(' · ')[0], m.data); o['kind'] = m['kind']; bpy.context.scene.collection.objects.link(o)
        o.parent = a; mod = o.modifiers.new('Skeleton', 'ARMATURE'); mod.object = a
        for s in o.material_slots: n = s.material.name[5:]; s.link = 'OBJECT'; s.material = paint(n, look)
        if col: col.objects.link(o); bpy.context.scene.collection.objects.unlink(o)
        want = {'Build · heavier': build, 'Fit · under a jacket': bool(OUT & set(wear)) and k in TOPS, 'Fit · tucked in': bool({'midi', 'pencil'} & set(wear)) and k in TOPS, 'Fit · over a jacket': k in ('backpack', 'bag', 'scarf') and bool((OUT | {'hoodie'}) & set(wear))}
        if any(want.values()):
            # shape key values live on the mesh, so a changed fit gets its own copy
            o.data = o.data.copy(); keys_ = o.data.shape_keys.key_blocks
            for n, v in want.items():
                if n in keys_: keys_[n].value = v
    if col: col.objects.link(a); bpy.context.scene.collection.objects.unlink(a)
    pose(a, pose_); a.location = (*at, -drop); a.rotation_euler = (0, 0, turn); a.scale = (height,)*3; a['sex'] = sex
    if not drop:
        # plant the lower foot on the ground
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); lo = 9
        for o in a.children:
            if any(s in o.name for s in ('Sneakers', 'shoes', 'boots', 'Ballerinas')): e = o.evaluated_get(dg); m = e.to_mesh(); lo = min(lo, min((e.matrix_world @ v.co).z for v in m.vertices)); e.to_mesh_clear()
        if lo < 9: a.location.z -= lo
    return a

CAST = [
 # name, sex, head, hair, clothes, extras, pose, build, height, beard, look
 ('Ben', 'm', 'm_young', 'crop', ['tee', 'jeans', 'sneakers'], ['bag'], 'stand', 0, 1.02, None, dict(skin='fair', haircol='brown', iris='blue', Top='sage', Bottom='denim', Shoe='navy', Bag='charcoal')),
 ('Lena', 'f', 'f_young', 'long', ['shirt', 'midi', 'flats'], ['backpack'], 'walk', 0, 1.0, None, dict(skin='porcelain', haircol='blond', iris='green', Top='white', Bottom='teal', Shoe='camel', Bag='mustard')),
 ('Omar', 'm', 'm_adult2', 'side-part', ['shirt', 'blazer', 'chinos', 'leather'], [], 'walk', .25, 1.0, 'full', dict(skin='olive', haircol='black', iris='brown', Top='sky', Outer='navy', Bottom='sand', Shoe='brown')),
 ('Amara', 'f', 'f_adult', 'afro', ['dress', 'boots'], ['bag'], 'stand', 0, 1.02, None, dict(skin='brown', haircol='black', iris='brown', Top='mustard', Shoe='black', Bag='burgundy')),
 ('Paul', 'm', 'm_senior', 'receding', ['sweater', 'coat', 'chinos', 'leather'], ['cane', 'worn:glasses'], 'lean', .35, .97, 'moustache', dict(skin='fair', haircol='grey', iris='blue', Top='burgundy', Outer='charcoal', Bottom='olive', Shoe='black', Bag='brown')),
 ('Mei', 'f', 'f_adult2', 'bob', ['sweater', 'puffer', 'jeans', 'sneakers'], ['phone'], 'phone', 0, .97, None, dict(skin='fair', haircol='black', iris='brown', Top='cream', Outer='burgundy', Bottom='black', Shoe='grey', gloss=1)),
 ('Kofi', 'm', 'm_adult', 'buzz', ['hoodie', 'jeans', 'sneakers'], ['backpack', 'worn:headphones'], 'walk', 0, 1.04, 'goatee', dict(skin='deep', haircol='black', iris='brown', Top='rust', Bottom='washed', Shoe='red', Bag='navy')),
 ('Helga', 'f', 'f_senior', 'pixie', ['turtleneck', 'raincoat', 'chinos', 'boots'], ['bag', 'worn:glasses'], 'stand', .5, .96, None, dict(skin='porcelain', haircol='white', iris='grey', Top='white', Outer='yellow', Bottom='navy', Shoe='brown', Bag='brown')),
 ('Samira', 'f', 'f_young', None, ['shirt', 'coat', 'wide', 'flats'], ['bag', 'hat:headscarf'], 'hold', 0, 1.0, None, dict(skin='olive', haircol='black', iris='brown', Top='white', Outer='camel', Bottom='black', Shoe='black', Bag='forest', Headwear='rose')),
 ('Jonas', 'm', 'm_young', 'quiff', ['tee', 'denim', 'jeans', 'boots'], [], 'hold', 0, 1.0, None, dict(skin='porcelain', haircol='copper', iris='green', Top='white', Outer='denim', Bottom='charcoal', Shoe='brown')),
 ('Nadia', 'f', 'f_adult', 'bun', ['turtleneck', 'blazer', 'pencil', 'flats'], ['bag'], 'walk', 0, 1.0, None, dict(skin='tan', haircol='dark', iris='brown', Top='black', Outer='grey', Bottom='grey', Shoe='black', Bag='black')),
 ('Klaus', 'm', 'm_senior', None, ['polo', 'shorts', 'sneakers'], ['hat:cap', 'backpack'], 'stand', .8, 1.0, 'full', dict(skin='fair', haircol='white', iris='blue', Top='red', Bottom='sand', Shoe='grey', Bag='olive', Headwear='navy')),
 ('Ravi', 'm', 'm_adult', 'curly', ['sweater', 'chinos', 'sneakers'], ['scarf', 'worn:glasses'], 'phone', 0, .98, None, dict(skin='brown', haircol='black', iris='brown', Top='forest', Bottom='charcoal', Shoe='white', Scarf='mustard')),
 ('Sofia', 'f', 'f_young', 'ponytail', ['tee', 'bomber', 'leggings', 'sneakers'], ['worn:headphones'], 'walk', 0, 1.01, None, dict(skin='tan', haircol='brown', iris='green', Top='lilac', Outer='olive', Bottom='black', Shoe='rose')),
 ('Tomasz', 'm', 'm_adult2', None, ['hoodie', 'puffer', 'jeans', 'boots'], ['hat:beanie'], 'stand', .4, 1.0, 'full', dict(skin='fair', haircol='brown', iris='grey', Top='grey', Outer='forest', Bottom='denim', Shoe='brown', Headwear='rust')),
 ('Ingrid', 'f', 'f_senior', 'bob', ['sweater', 'coat', 'midi', 'boots'], ['scarf'], 'hold', .2, .98, None, dict(skin='porcelain', haircol='grey', iris='blue', Top='cream', Outer='navy', Bottom='burgundy', Shoe='black', Scarf='sky')),
]
SEATED = [
 ('Seated · Julia', 'f', 'f_adult2', 'wavy', ['sweater', 'jeans', 'boots'], [], 'sit', 0, 1.0, None, dict(skin='fair', haircol='copper', iris='green', Top='teal', Bottom='denim', Shoe='brown')),
 ('Seated · Deniz', 'm', 'm_adult2', 'crop', ['tee', 'bomber', 'chinos', 'sneakers'], ['worn:headphones'], 'sit', 0, 1.0, 'goatee', dict(skin='olive', haircol='dark', iris='brown', Top='white', Outer='navy', Bottom='olive', Shoe='white')),
 ('Seated · Esther', 'f', 'f_senior', 'curly', ['shirt', 'chinos', 'flats'], ['worn:glasses'], 'sit', .5, .97, None, dict(skin='deep', haircol='grey', iris='brown', Top='rose', Bottom='charcoal', Shoe='black')),
 ('Seated · Martin', 'm', 'm_senior', 'side-part', ['shirt', 'blazer', 'jeans', 'leather'], [], 'sit', .6, 1.0, None, dict(skin='fair', haircol='white', iris='grey', Top='white', Outer='charcoal', Bottom='denim', Shoe='brown')),
]
KIT_ROWS = [
 [('head:'+k, k[0]) for k in HEADS]+[('hair:'+k, 'f') for k in ('long', 'wavy', 'bob', 'pixie', 'ponytail', 'bun', 'afro')]+[('hair:'+k, 'm') for k in ('crop', 'buzz', 'side-part', 'quiff', 'curly', 'receding')],
 [('beard:'+k, 'm') for k in ('full', 'goatee', 'moustache')]+[('hat:'+k, 'm') for k in ('beanie', 'cap')]+[('hat:headscarf', 'f'), ('worn:glasses', 'm'), ('worn:headphones', 'm')]+[(k, 'm') for k in ('scarf', 'backpack', 'bag', 'phone', 'cane', 'hands', 'arms', 'legs', 'sneakers', 'leather', 'boots')]+[('flats', 'f')],
 [(k, s) for s in 'mf' for k in ('tee', 'polo', 'shirt', 'sweater', 'turtleneck', 'hoodie')]+[('dress', 'f')],
 [(k, s) for s in 'mf' for k in ('denim', 'bomber', 'puffer', 'raincoat', 'blazer', 'coat')],
 [(k, 'm') for k in ('jeans', 'chinos', 'shorts')]+[(k, 'f') for k in ('jeans', 'chinos', 'wide', 'shorts', 'leggings', 'midi', 'pencil')]]
def studio(S, col, cams):
    m = bpy.data.meshes.new('Studio floor'); m.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)]); m.materials.append(mat('Studio floor', (.30, .31, .32), .8, tint=False)); col.objects.link(bpy.data.objects.new('Studio floor', m))
    for loc, e, z in (((-5, -7, 7), 1500, 4), ((7, -4, 4), 650, 4), ((0, 6, 7), 700, 5)):
        l = bpy.data.lights.new('Softbox', 'AREA'); l.energy = e; l.size = z; o = bpy.data.objects.new('Softbox', l); col.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, .5, .9))-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.get('Studio sky') or bpy.data.worlds.new('Studio sky'); S.world = w; w.use_nodes = True; g = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); g.inputs[0].default_value = (.75, .82, .9, 1); g.inputs[1].default_value = .7
    for n, eye, to, lens in cams: c = bpy.data.cameras.new(n); c.lens = lens; o = bpy.data.objects.new(n, c); col.objects.link(o); o.location = eye; o.rotation_euler = (Vector(to)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); S.camera = S.camera or o
    S.render.engine = 'CYCLES'; S.cycles.samples = 48; S.cycles.use_denoising = True; S.render.resolution_x, S.render.resolution_y = 1600, 900; S.unit_settings.system = 'METRIC'
def stage():
    S = bpy.context.scene; S.name = 'People'; kids = lambda n: (lambda c: (S.collection.children.link(c), c)[1])(bpy.data.collections.new(n)); A, B, st = kids('Pedestrians'), kids('Seated passengers'), kids('Studio')
    def make(t, at, turn, col, drop=0.): n, sex, h, ha, we, ex, po, bu, he, be, lo = t; return person(n, sex, h, ha, we, lo, po, at, turn, bu, he, ex, be, col, drop)
    for i, t in enumerate(CAST): make(t, ((i % 8-3.5)*.92+(.40 if i > 7 else 0), 1.35*(i > 7)), [.3, -.25, .2, -.1, .25, -.3, .15, -.35][i % 8], A)
    for i, t in enumerate(SEATED): make(t, (4.75+i*.66, -.05), 0, B, (BODY[t[1]]['hip']-.105)*t[8]-.435)
    for z0, z1, y0, y1 in ((.39, .435, -.20, .26), (.56, .92, .27, .31)): m = bpy.data.meshes.new('Bench'); v = [(x, y, z) for x in (4.35, 7.1) for y in (y0, y1) for z in (z0, z1)]; m.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); m.materials.append(mat('Bench', (.10, .13, .16), .5, tint=False)); B.objects.link(bpy.data.objects.new('Bench', m))
    studio(S, st, [('01 · Everyone', (.6, -11.2, 2.3), (1.45, .6, .72), 42), ('02 · Front left', (-2.2, -4.7, 1.55), (-1.95, 0, .98), 40), ('03 · Front right', (1.6, -4.7, 1.55), (1.75, 0, .98), 40), ('04 · Seated', (5.3, -4.4, 1.5), (5.75, 0, .72), 46), ('05 · From behind', (1.5, 7.2, 2.0), (.2, .8, .9), 42), ('06 · Faces left', (-2.0, -3.6, 1.62), (-1.95, 0, 1.52), 52), ('07 · Faces right', (1.75, -3.6, 1.62), (1.75, 0, 1.52), 52)])
    K = bpy.data.scenes.new('Kit parts'); kc = bpy.data.collections.new('Kit parts'); K.collection.children.link(kc); look = dict(skin='fair', haircol='brown', iris='blue', Top='sage', Outer='navy', Bottom='denim', Shoe='brown', Bag='olive', Scarf='mustard', Headwear='rust')
    for r, row in enumerate(KIT_ROWS):
        w = [.42, .52, .82, .86, .62][r]; z0 = [4.55, 3.35, 2.30, 1.05, .0][r]
        for i, (k, sex) in enumerate(row):
            m = part(k, sex); o = bpy.data.objects.new(m.name, m.data); kc.objects.link(o); V = [v.co for v in m.data.vertices]; c = [(min(v[j] for v in V)+max(v[j] for v in V))/2 for j in (0, 1)]; lo = min(v.z for v in V); o.location = ((i-(len(row)-1)/2)*w-c[0], -c[1], z0-lo)
            for s in o.material_slots: n = s.material.name[5:]; s.link = 'OBJECT'; s.material = paint(n, look)
            if m.data.shape_keys: pass
            o.show_name = False
    ks = bpy.data.collections.new('Kit studio'); K.collection.children.link(ks); studio(K, ks, [('10 · All parts', (0, -13.5, 2.7), (0, 0, 2.45), 46)])
    for o in list(PARTS.values()):
        if not o.users_collection: bpy.data.objects.remove(o)
    for m in list(bpy.data.materials):
        if m.users == 0: bpy.data.materials.remove(m)
if __name__ == '__main__' and '--' in __import__('sys').argv:
    bpy.ops.wm.read_factory_settings(use_empty=True); stage(); bpy.ops.wm.save_as_mainfile(filepath=__import__('sys').argv[-1], compress=True)
