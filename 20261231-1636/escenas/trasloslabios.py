from lib import *
from humano import *
import humano, lib
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial.transform import Rotation as Ro
E = 27.   # con esta escala la boca mide casi 2 unidades: una sala


def vidrio(N, L, tinte, cuerpo, op=None, pot=2.2, fuerza=.75, atras=.35, fuera=None, doble=True, cerca=0):
    """Vidrio soplado grueso: transparente en el centro, teñido y opaco en el canto, con reflejos. op = atributo de opacidad propia."""
    M = lambda *x: nodo_mat(N, L, *x)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; p = M('POWER', lw.outputs['Facing'], pot)
    ge = N.new('ShaderNodeNewGeometry'); cara = M('SUBTRACT', 1, M('MULTIPLY', ge.outputs['Backfacing'], 1 - atras)); fac = M('MULTIPLY', M('MULTIPLY', p, fuerza), cara)
    if op: a = N.new('ShaderNodeAttribute'); a.attribute_name = op; fac = M('ADD', fac, a.outputs['Fac'] if doble else M('MULTIPLY', a.outputs['Fac'], cara))
    if cerca: cd = N.new('ShaderNodeCameraData'); fac = M('MULTIPLY', fac, M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('SUBTRACT', cd.outputs['View Distance'], .3), cerca), 0), 1))   # se aparta al cruzarlo la cámara
    fac = M('MINIMUM', fac, .96)
    if fuera: a = N.new('ShaderNodeAttribute'); a.attribute_name = fuera; fac = M('MULTIPLY', fac, a.outputs['Fac'])
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tinte, 1)
    if fuera:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(a.outputs['Fac'], mx.inputs[0]); mx.inputs[6].default_value = (1, 1, 1, 1); mx.inputs[7].default_value = (*tinte, 1); L.new(mx.outputs[2], tr.inputs[0])
    b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = .16; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .05; b.inputs['Emission Strength'].default_value = .30
    if isinstance(cuerpo, str):
        c = N.new('ShaderNodeAttribute'); c.attribute_name = cuerpo; L.new(c.outputs['Color'], b.inputs['Base Color']); L.new(c.outputs['Color'], b.inputs['Emission Color'])
    else: b.inputs['Base Color'].default_value = (*cuerpo, 1); b.inputs['Emission Color'].default_value = (*cuerpo, 1)
    x = N.new('ShaderNodeMixShader'); L.new(fac, x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2])
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .10; gl.inputs[0].default_value = (1, .95, .9, 1)
    y = N.new('ShaderNodeMixShader'); f2 = M('MULTIPLY', M('ADD', .016, M('MULTIPLY', p, .07)), cara)
    if fuera: f2 = M('MULTIPLY', f2, a.outputs['Fac'])
    L.new(f2, y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(gl.outputs[0], y.inputs[2]); return y.outputs[0]


def mat_vidrio(nombre, **k):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); L.new(vidrio(N, L, **k), out.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def ola(m, final, centro, borde=(1, .75, .55)):
    """Cambia el material por `final` detrás de un frente que crece desde `centro` (metros, en reposo). Devuelve el nodo del radio."""
    N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); antes = out.inputs[0].links[0].from_socket
    ge = N.new('ShaderNodeNewGeometry'); d = N.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; L.new(ge.outputs['Position'], d.inputs[0]); d.inputs[1].default_value = centro
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .9; L.new(ge.outputs['Position'], n.inputs['Vector'])
    r = N.new('ShaderNodeValue'); q = M('SUBTRACT', r.outputs[0], M('ADD', d.outputs['Value'], M('MULTIPLY', n.outputs[0], .9))); k = M('MINIMUM', M('MAXIMUM', M('DIVIDE', q, .30), 0), 1)
    k = M('MAXIMUM', k, M('MULTIPLY', ge.outputs['Backfacing'], M('GREATER_THAN', r.outputs[0], .8)))   # lo de detrás no se ve opaco a través del vidrio
    x = N.new('ShaderNodeMixShader'); L.new(k, x.inputs[0]); L.new(antes, x.inputs[1]); L.new(final(N, L), x.inputs[2])
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*borde, 1); L.new(M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', k, M('SUBTRACT', 1, k)), 4), .30), e.inputs[1])
    s = N.new('ShaderNodeAddShader'); L.new(x.outputs[0], s.inputs[0]); L.new(e.outputs[0], s.inputs[1]); L.new(s.outputs[0], out.inputs[0]); return r


def velo(m):
    """Deja que un material opaco se vuelva translúcido: OP = opacidad, CORTE = cuánto se borra el lado de la cámara (x > 0), como una maqueta abierta."""
    N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x); out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); antes = out.inputs[0].links[0].from_socket
    o = N.new('ShaderNodeValue'); o.name = 'OP'; o.outputs[0].default_value = 1; c = N.new('ShaderNodeValue'); c.name = 'CORTE'; c.outputs[0].default_value = 0; ge = N.new('ShaderNodeNewGeometry'); xy = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'], xy.inputs[0])
    q = M('SUBTRACT', 1, M('MULTIPLY', c.outputs[0], M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('SUBTRACT', xy.outputs[0], .22), .10), 0), 1)))
    x = N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY', q, o.outputs[0]), x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(antes, x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    def f(op, corte): o.outputs[0].default_value = float(op); c.outputs[0].default_value = float(corte)
    return f


def plano(nombre, col, fuerza=1.):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fuerza
    L.new(e.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def silueta(luz):
    """Mini silueta de perfil, pegada a la cámara. luz = puntos (x,z,r) encendidos."""
    pf = curve([(.10, .98), (-.22, .93), (-.42, .72), (-.47, .48), (-.50, .34), (-.66, .12), (-.53, .05), (-.55, -.06), (-.50, -.13), (-.53, -.22), (-.46, -.32), (-.44, -.44), (-.20, -.50), (-.12, -.62), (-.16, -.98), (.42, -.98), (.40, -.55), (.52, -.2), (.60, .25), (.72, .52), (.86, .62), (.84, .84), (.62, .86), (.40, .90), (.10, .98)], 120)[:-1] * .72
    a = np.linspace(0, 2 * np.pi, 72)[:-1]; ob = []
    for nom, p, z, m in (('aro', np.c_[np.cos(a), np.sin(a)] * 1.07, -.02, plano('s0', (.42, .13, .08))), ('disco', np.c_[np.cos(a), np.sin(a)], 0, plano('s1', (.95, .70, .48))), ('perfil', pf, .02, plano('s2', (.20, .045, .04)))):
        ob.append(mesh('sil_' + nom, np.c_[p, np.full(len(p), z)], [tuple(range(len(p)))], m, False))
    for x, z, r in luz:
        for rr, c, f, y in ((r * 1.6, (.75, .12, .08), 1., .03), (r, (1, .55, .32), 2.2, .04)): ob.append(mesh('sil_luz', np.c_[np.c_[np.cos(a), np.sin(a) * .7] * rr + [x, z], np.full(len(a), y)], [tuple(range(len(a)))], plano('s3', c, f), False))
    for o in ob:
        for q in ('diffuse', 'glossy', 'shadow', 'transmission'): setattr(o, 'visible_' + q, False)
    return ob


def pega(ob, vis, u, px=-.355, py=.405, tam=.062, k=.35, tope=.42):
    """Sitúa la silueta en la esquina del cuadro, a la distancia de enfoque (nítida) y escalada con la lente."""
    c = bpy.context.scene.camera
    if not c: return
    f = min(tope,(vis[5] * (1 - u) + vis[6] * u) * k); alto = f * 36 / vis[7]
    for o in ob: o.parent = c; o.matrix_parent_inverse.identity(); o.location = (px * alto * 9 / 16, py * alto, -f); o.scale = (tam * alto,) * 3; o.rotation_euler = (0, 0, 0)


# --- arcada dental: distancia d a lo largo del arco (0 = centro) -> punto y tangente
_t = np.linspace(0, np.pi / 2, 300)
def arco(d, ax=.86, ay=1.24, y0=-2.45):
    s = 1 if d >= 0 else -1; x = ax * np.sin(_t); y = y0 + ay * (1 - np.cos(_t)); x = np.r_[x, ax + .02]; y = np.r_[y, y0 + ay + .8]; l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    q = abs(d); p = V(np.interp(q, l, x), np.interp(q, l, y)); e = V(np.interp(q + .02, l, x), np.interp(q + .02, l, y)) - p; e /= np.linalg.norm(e); return V(p[0] * s, p[1]), V(e[0], e[1] * s)


def arcada(sg, h):
    """Dientes y encía de un lado (sg=1 arriba, -1 abajo). Borde de mordida en z=-.60."""
    lo = V(-1.25, -2.80, -.86 if sg > 0 else -1.24); P = grid(lo, V(1.25, -.45, .06 if sg > 0 else -.46), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; T = np.full(X.shape, 2., np.float32); G = T.copy(); g = np.random.default_rng(4)
    an = (.23, .175, .20, .19, .185, .27, .26) if sg > 0 else (.155, .165, .19, .19, .19, .28, .27); kw = dict() if sg > 0 else dict(ax=.82, ay=1.20, y0=-2.37)
    for lado in (1, -1):
        s = 0
        for k, w in enumerate(an):
            c, tg = arco(lado * (s + w / 2), **kw); s += w; base = -.60 + (.02 if sg < 0 else 0); al = (.33, .30, .345, .28, .27, .25, .24)[k]; q = [X - c[0], Y - c[1]]
            M_ = (np.abs(q[0]) < .34) & (np.abs(q[1]) < .34); lx = q[0][M_] * tg[0] + q[1][M_] * tg[1]; ly = -q[0][M_] * tg[1] + q[1][M_] * tg[0]; z = (Z[M_] - base) * sg   # z=0 borde, crece hacia la encía
            f = np.clip(z / al, 0, 1.4); an_ = w * .5 * (.965 - .20 * ss(f, .45, 1.2)); gr = (.030 + .075 * f ** .8) if k < 3 else (.105 + .035 * np.sin(np.clip(f, 0, 1) * 2.4) + .02 * (k > 4)); z0 = 0.
            if k == 2: z0 = .055 * np.clip(np.abs(lx) / (w * .5), 0, 1) - .035
            if k > 2: z0 = .032 * (np.exp(-(lx / .035) ** 2) + .8 * np.exp(-(ly / .035) ** 2)) - .012
            if k < 2: z0 = .012 * (np.abs(lx) / (w * .5)) ** 4
            r = .035; a_ = np.abs(lx) - an_ + r; b_ = np.abs(ly) - gr + min(r, .028); c_ = np.maximum(z0 - z, z - al - .05) + r
            d = np.sqrt(np.maximum(a_, 0) ** 2 + np.maximum(b_, 0) ** 2 + np.maximum(c_, 0) ** 2) + np.minimum(np.maximum(np.maximum(a_, b_), c_), 0) - r; T[M_] = np.minimum(T[M_], d)
            e = np.sqrt((lx * .62) ** 2 + (ly * .95) ** 2 + ((z - al - .115) * 1.0) ** 2) - (.140 if k < 3 else .178); G[M_] = smin(G[M_], e.astype(np.float32), .06)
    G = np.maximum(G, -(T + .003)); return iso(T, lo, h), iso(G + noise3(X.shape, .06 / h, 6) * .003, lo, h)


def paladar():
    """Bóveda: duro delante con crestas cortas a cada lado de la línea media; blando liso detrás, cayendo hacia la úvula."""
    ns, nu = 260, 200; s = np.linspace(0, 1, ns); u = np.linspace(-1, 1, nu); S, U = np.meshgrid(s, u, indexing='ij'); yc = -2.36 + 1.92 * S
    med = CubicSpline([0, .10, .28, .50, .64, .80, .92, 1.0], [-.24, -.10, .14, .20, .17, .02, -.17, -.34])(S); w = np.array([np.interp(y, [arco(d)[0][1] for d in np.linspace(0, 2.3, 80)], [arco(d)[0][0] for d in np.linspace(0, 2.3, 80)]) for y in yc[:, 0]]); w = np.maximum(w - .05, .06)
    w = w * (1 - .22 * ss(s, .75, 1)); X = U * w[:, None]; bor = -.27 - .05 * ss(S, .7, 1); Z = bor + (med - bor) * (1 - np.abs(U) ** 2.6); Y = yc + .10 * np.abs(U) ** 2 * ss(S, .75, 1)
    cr = np.zeros_like(S); ax = np.abs(X)
    for k in range(5):
        c = .125 + .072 * k; lar = (.20, .34, .42, .40, .30)[k]; m = c + .030 * np.sin(ax * 7 + k * 1.3) + .05 * ax; cr += np.exp(-((S - m) / .0125) ** 2) * ss(ax, .035, .075) * (1 - ss(ax, lar, lar + .10))
    raf = np.exp(-(X / .016) ** 2) * ss(S, .06, .12) * (1 - ss(S, .62, .70)); Z = Z - .045 * cr - .018 * raf
    bl = ss(S, .62, .70); op = .10 + .55 * np.clip(cr, 0, 1) + .35 * raf + .42 * bl; col = V(.93, .60, .45) * np.ones((*S.shape, 1)); col = col * (1 - .75 * bl[..., None]) + V(.66, .20, .15) * .75 * bl[..., None]; cc = np.clip(cr + raf, 0, 1)[..., None]; col = col * (1 - cc) + V(.95, .72, .58) * cc
    v = np.stack([X, Y, Z], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(ns - 1), np.arange(nu - 1), indexing='ij'); return v, np.stack([i * nu + j, (i + 1) * nu + j, (i + 1) * nu + j + 1, i * nu + j + 1], -1).reshape(-1, 4), op.ravel(), col.reshape(-1, 3)


class Lengua:
    """Un solo cuerpo: punta, dorso, base y raíz unida al hioides. forma(k): 0 reposo (toca los dientes), 1 recogida hacia la garganta."""
    A = ([(-2.31, -.60), (-2.27, -.50), (-2.08, -.38), (-1.65, -.26), (-1.15, -.21), (-.78, -.38), (-.60, -.75), (-.56, -1.15), (-.66, -1.50)], [(-2.30, -.64), (-2.22, -.74), (-2.10, -.86), (-1.85, -1.02), (-1.55, -1.18), (-1.25, -1.34), (-1.05, -1.48), (-.95, -1.56), (-.86, -1.62)])
    H = ([(-1.16, -.86), (-1.14, -.70), (-1.01, -.53), (-.78, -.40), (-.48, -.39), (-.21, -.58), (-.12, -.92), (-.24, -1.25), (-.55, -1.54)], [(-1.20, -.93), (-1.27, -1.02), (-1.34, -1.12), (-1.32, -1.20), (-1.24, -1.28), (-1.12, -1.37), (-1.01, -1.48), (-.93, -1.56), (-.86, -1.62)])   # muy recogida
    def __init__(self, mt, ns=230, nc=150):
        s = np.linspace(0, 1, 9); f = np.linspace(0, 1, ns) ** 1.25; self.f = f; self.C = [[CubicSpline(s, np.array(q))(f) for q in p] for p in (self.A, self.H)]
        self.w = [PchipInterpolator(s, q)(f) for q in ([.03, .30, .55, .67, .70, .66, .56, .46, .34], [.04, .36, .60, .72, .76, .74, .62, .48, .34])]
        a = np.linspace(0, 2 * np.pi, nc + 1)[:-1]; self.ca = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .80; self.sa = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .75; self.dor = ss(np.sin(a), .15, .6)
        g = np.random.default_rng(11).standard_normal((ns, nc)); fi = gaussian_filter(g, (1.0, .9), mode='wrap'); fi /= fi.std(); gr = gaussian_filter(g, (7, 6), mode='wrap'); gr /= gr.std(); self.rel = (.0048 * np.clip(fi, -.6, 3) * self.dor + .006 * gr)
        i, j = np.meshgrid(np.arange(ns - 1), np.arange(nc), indexing='ij'); k = (j + 1) % nc; F = np.stack([i * nc + j, i * nc + k, (i + 1) * nc + k, (i + 1) * nc + j], -1).reshape(-1, 4)
        t = np.clip(.5 + .22 * fi, 0, 1)[..., None] * self.dor[None, :, None]; col = V(.40, .030, .018) * (1 - t) + V(.56, .085, .050) * t; self.o = mesh('lengua', self.forma(0), F, mt, attrs={'Col': col.reshape(-1, 3)})
    def forma(self, k, baja=0.):
        T = self.C[0][0] * (1 - k) + self.C[1][0] * k; B = self.C[0][1] * (1 - k) + self.C[1][1] * k; w = self.w[0] * (1 - k) + self.w[1] * k; f = self.f[:, None]
        plg = .040 * math.sin(math.pi * min(1, k * .85)) ** 1 * np.sin(self.f * 62 - 3 * k) * ss(self.f, .05, .14) * (1 - ss(self.f, .30, .46))   # pliegues de alfombra
        x = w[:, None] * self.ca[None]; h = .5 + .5 * self.sa[None]; su = -.055 * np.exp(-(x / .07) ** 2) * self.dor[None] * ss(f, .04, .15) * (1 - ss(f, .5, .7)) + plg[:, None] * self.dor[None] + self.rel
        n = T - B; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-6; p = B[:, None] + (T - B)[:, None] * h[..., None] + n[:, None] * su[..., None]
        z = p[..., 1] - baja * ss(-p[..., 0], .7, 1.6); return np.stack([x, p[..., 0], z], -1).reshape(-1, 3)


def dentro(pts, Y, Z, n=240):
    """Distancia con signo (negativa dentro) a un contorno suave cerrado dado por puntos (y,z)."""
    c = curve(list(pts) + [pts[0]], n)[:-1]; d = cKDTree(curve(list(pts) + [pts[0]], n * 6)).query(np.stack([Y, Z], -1).reshape(-1, 2))[0].reshape(Y.shape); a = np.zeros(Y.shape, bool)
    for p, q in zip(c, np.roll(c, -1, 0)):
        if p[1] != q[1]: a ^= ((p[1] > Z) != (q[1] > Z)) & (Y < (q[0] - p[0]) * (Z - p[1]) / (q[1] - p[1]) + p[0])
    return np.where(a, -d, d)


# contorno (y,z) de la cavidad: boca, detrás del velo y garganta
CAV = [(-2.56, -.36), (-2.34, -.20), (-1.98, .0), (-1.5, .11), (-1.1, .10), (-.78, .03), (-.42, .06), (-.10, .34), (.02, .86), (.20, .88), (.28, .30), (.27, -.8), (.20, -1.8), (.14, -2.9), (-.10, -2.9), (-.22, -2.0), (-.50, -1.62), (-1.0, -1.42), (-1.5, -1.16), (-2.05, -1.05), (-2.44, -1.0), (-2.58, -.78)]


def corte(per):
    """Corte de la cabeza por la mitad (plano x=0): tejido, labios sellados, paladar, nariz y mandíbula; la cavidad es un hueco de verdad. per(z) = perfil real de la cara."""
    st = .011 if not Q else .02; Y, Z = np.meshgrid(np.arange(-3.9, 1.3, st), np.arange(-3.5, 1.7, st), indexing='ij'); g = np.random.default_rng(8); n1 = gaussian_filter(g.standard_normal(Y.shape), .05 / st); n1 /= n1.std(); n2 = gaussian_filter(g.standard_normal(Y.shape), (.16 / st, .014 / st)); n2 /= n2.std()
    F = Y - per(Z) - .035; cav = dentro(CAV, Y, Z)
    cr = sum(.030 * np.exp(-((Y + 2.10 - .13 * k) / .030) ** 2) for k in range(5)); cav = cav + cr * (Z > -.25)      # crestas: solo en el paladar duro
    c = V(.80, .27, .155) * (1 + .05 * n1 + .05 * n2)[..., None]; al = .80 * np.ones(Y.shape)
    def pinta(m, col, a=None):
        nonlocal c, al
        m = np.clip(m, 0, 1); c = c * (1 - m[..., None]) + V(*col) * m[..., None]
        if a is not None: al = al * (1 - m) + a * m
    en = lambda d, w=.02: 1 - ss(d, -w, w)
    na = dentro([(-2.75, .30), (-2.2, .34), (-1.2, .40), (-.55, .42), (-.30, .75), (-.50, 1.15), (-1.4, 1.42), (-2.1, 1.30), (-2.6, .75)], Y, Z); pinta(en(na), (.40, .10, .07), .75)
    for a, b, w in (((-2.05, .58), (-.85, .56), .10), ((-1.95, .90), (-.85, .86), .11), ((-1.65, 1.20), (-.95, 1.14), .07)):
        t = np.clip((Y - a[0]) / (b[0] - a[0]), 0, 1); d = np.hypot(Y - a[0] - t * (b[0] - a[0]), Z - a[1] - t * (b[1] - a[1]) - .07 * np.sin(np.pi * t)) - w * (.6 + .4 * np.sin(np.pi * t)); pinta(en(d), (.72, .20, .13), .85); pinta(np.exp(-(d / .018) ** 2), (.90, .44, .30))
    hu = dentro([(-2.36, .10), (-2.32, -.06), (-1.95, .10), (-1.5, .20), (-1.0, .20), (-.80, .16), (-.82, .25), (-1.4, .31), (-2.0, .27)], Y, Z); pinta(en(hu), (.90, .76, .58), .95)
    mn = dentro([(-2.38, -1.12), (-2.24, -1.14), (-2.02, -1.28), (-2.00, -1.46), (-2.18, -1.52), (-2.36, -1.40)], Y, Z); pinta(.35 * en(mn, .06), (.88, .62, .44))   # hueso del mentón, apenas insinuado
    for sg in (1, -1):   # los dos labios, sellados y por delante de los dientes
        zl = -.655 + sg * .185; e = np.hypot((F - .10) / .20, (Z - zl) / .185) - 1; pinta(en(e * .18, .03) * (F > -.03), (.60, .07, .06), .97)
    pinta(np.exp(-((Z + .655 - .02 * np.sin(F * 9)) / .014) ** 2) * (F < .36), (.16, .015, .02), 1)
    pinta(np.exp(-((cav - .035) / .035) ** 2), (.66, .115, .08), .98); pinta(np.exp(-((F - .03) / .028) ** 2) * (np.abs(Z + .655) > .38), (.95, .52, .34), .95)
    al = al * ss(F, -.012, .012) * (1 - ss(Y, .45, 1.15)) * (1 - ss(Z, 1.35, 1.65)) * ss(Z, -3.4, -2.5); X = -.03 + .035 * (1 - np.exp(-np.clip(cav, 0, 9) / .05)) + .004 * n1 - .05 * en(na, .05)
    a, b = Y.shape; i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); f = np.stack([i * b + j, (i + 1) * b + j, (i + 1) * b + j + 1, i * b + j + 1], -1).reshape(-1, 4); f = f[(cav.ravel()[f] > 0).any(1) & (al.ravel()[f] > .01).any(1)]; us = np.unique(f); inv = np.zeros(a * b, int); inv[us] = np.arange(len(us))
    return np.stack([X, Y, Z], -1).reshape(-1, 3)[us], inv[f], c.reshape(-1, 3)[us], al.ravel()[us]


def alfa(m, attr=None, op=1.):
    """Transparencia por vértice (attr) o fija."""
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); antes = out.inputs[0].links[0].from_socket; x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = op
    if attr: a = N.new('ShaderNodeAttribute'); a.attribute_name = attr; L.new(a.outputs['Fac'], x.inputs[0])
    L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(antes, x.inputs[2]); L.new(x.outputs[0], out.inputs[0]); return m


def brazo(h, W, codo, dedos, mano, base):
    """Pose exacta del brazo derecho: muñeca en W, codo hacia `codo`, palma orientada por los nudillos `mano`; `dedos` = puntas."""
    h.poner(base); ix = h.hue.index; pt = lambda n: np.array(h.punto(n + '.R'), float); S, C, M = pt('upperarm01'), pt('lowerarm01'), pt('wrist'); W = V(*W)
    def gira(a, b):
        a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); c = np.cross(a, b); n = np.linalg.norm(c); return Ro.from_rotvec(c / (n + 1e-9) * math.atan2(n, a @ b)).as_matrix()
    l1, l2 = np.linalg.norm(C - S), np.linalg.norm(M - C); d = W - S; D = min(np.linalg.norm(d), (l1 + l2) * .995); d /= np.linalg.norm(d); x = (D * D + l1 * l1 - l2 * l2) / (2 * D); r = math.sqrt(max(0, l1 * l1 - x * x)); o = V(*codo) - S; o -= d * (o @ d); o /= np.linalg.norm(o)
    K = S + d * x + o * r; W = S + d * D; G1 = gira(C - S, K - S); G2 = gira(M - C, W - K); A = np.array([pt(n) - M for n in mano]); B = np.array([V(*mano[n]) - W for n in mano]); G3 = Ro.align_vectors(B, A)[0].as_matrix()
    q = Ro.from_matrix(G3 @ G2.T).as_quat(); a = (W - K) / np.linalg.norm(W - K); tw = (2 * math.atan2(q[:3] @ a, q[3]) + math.pi) % (2 * math.pi) - math.pi; G2 = Ro.from_rotvec(a * tw * .55).as_matrix() @ G2
    eu = lambda m: tuple(math.degrees(z) for z in Matrix(m.tolist()).to_euler('YXZ')); p = {**base, 'upperarm01.R': eu(G1), 'lowerarm01.R': eu(G2 @ G1.T), 'wrist.R': eu(G3 @ G2.T)}
    for n, q in dedos.items(): p[n + '-1.R'] = eu(gira(G3 @ (pt(n + '-3') - pt(n + '-1')), V(*q) - W - G3 @ (pt(n + '-1') - M)))
    return p


def construir():
    reset(**R); s_ = bpy.context.scene; s_.cycles.transparent_max_bounces = 14; world((1, .70, .48), .75)
    # --- fondo envolvente: amarillo mantequilla con luz de persiana que vira a melocotón
    v, f = ico(5); mf = bpy.data.materials.new('fondo'); mf.use_nodes = True; N, L = mf.node_tree.nodes, mf.node_tree.links; N.clear(); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Col'; a2 = N.new('ShaderNodeAttribute'); a2.attribute_name = 'Col2'
    vir = N.new('ShaderNodeValue'); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(vir.outputs[0], mx.inputs[0]); L.new(at.outputs['Color'], mx.inputs[6]); L.new(a2.outputs['Color'], mx.inputs[7]); e = N.new('ShaderNodeEmission'); L.new(mx.outputs[2], e.inputs[0]); L.new(e.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0])
    v, f = ico(6); z = v[:, 2:]; pers = (ss(np.sin(z * 34 + v[:, :1] * 9), -.2, .5) * np.exp(-((z - .12) / .30) ** 2)); y_ = V(.78, .43, .070) * (.85 + .25 * z) + V(.22, .17, .06) * pers; p_ = V(1.12, .47, .23) * (.86 + .28 * z) + V(.06, .08, .07) * np.exp(-((v[:, 1:2] + 1) / .5) ** 2)
    fo = mesh('fondo', v * 60, f, mf, attrs={'Col': y_, 'Col2': p_}); fo.visible_diffuse = False; fo.visible_shadow = False
    # --- Vera
    h = Humano(genero=0, edad=.2, tono='trigueno', pelo='recogido', color_pelo=(.040, .018, .009), ropa=(.17, .010, .028), centro='head', escala=E); D = humano._datos()
    for o, _ in h.partes:
        if o.name[:6] in ('diente', 'lengua', 'zapato', 'pantal'): o.hide_render = True
    piel, us = h.partes[0]; lab, par, ce = D['m_labios'][us], D['m_parpados'][us], h.v0[us]
    ih = [i for i, n in enumerate(h.hue) if n[:5] == 'wrist' or 'finger' in n or 'metacarpal' in n]; man = (h.w * np.isin(h.wi, ih)).sum(1)[us]; pc = (ce - h.cab[h.ic]) * E
    nar = np.exp(-(((pc - [0, -2.85, .25]) / [.42, .5, .6]) ** 2).sum(1)); cara = D['m_cara'][us]; ojs = sum(np.exp(-(np.linalg.norm(pc - (o - h.cab[h.ic]) * E, axis=1) / (h.ro * E * 1.35)) ** 4) for o in h.ojo)
    op = np.clip(.09 + .10 * cara + .20 * nar + .42 * lab + .40 * np.maximum(par, .25 * ojs) + .20 * man, 0, .92); tin = V(.74, .33, .20) * (1 - lab[:, None]) + V(.62, .11, .09) * lab[:, None]; tin = tin * (1 - .85 * man[:, None]) + V(.46, .11, .055) * .85 * man[:, None]
    piel.data.attributes.new('op', 'FLOAT', 'POINT').data.foreach_set('value', op.astype(np.float32)); a = piel.data.attributes.new('Vid', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[tin, np.ones(len(tin))].astype(np.float32).ravel())
    CM = V(1.42, -1.75, -.35)   # la mejilla: de ahí nace la ola
    r1 = ola(piel.data.materials[0], lambda N, L: vidrio(N, L, (.985, .945, .92), 'Vid', 'op', pot=1.7, fuerza=.95, fuera='fuera', cerca=1.3), CM)
    def nada(N, L): return N.new('ShaderNodeBsdfTransparent').outputs[0]
    piel_fuera = 1 - np.clip(D['m_boca'][us].astype(float) * 3, 0, 1)
    # del ojo solo queda el casquete de delante: enteros se ven como bolas saltonas a través del vidrio
    fr = ss(-h.vo[:, 1], .60, .74).astype(np.float32); mo = h.ojos[0].data.materials[0]
    for o in h.ojos: o.data.attributes.new('fr', 'FLOAT', 'POINT').data.foreach_set('value', fr)
    N, L = mo.node_tree.nodes, mo.node_tree.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); x = N.new('ShaderNodeMixShader'); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'fr'; L.new(a.outputs['Fac'], x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(out.inputs[0].links[0].from_socket, x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    per = bolas('perla', [(0, 0, 0, .20)], mat('perla', (.80, .74, .68), rough=.16, coat=1, rim=((1, .85, .8), .3, 2.5)), 4); per2 = inst(per.data, (0, 0, 0))
    # --- la boca por dentro
    hd = .018 if not Q else .024; md = mat('diente', (.84, .77, .68), rough=.24, coat=.6, rim=((1, .92, .85), .18, 3), emit=lambda N, L, co: (.13, (1, .84, .72))); me_ = mat('encia', (.60, .16, .115), bump=((26, .15, 'v'),), rough=.28, coat=.7, rim=((1, .5, .4), .18, 3)); infe = []; mh = md.copy(); velos = [velo(md), velo(me_)]
    (tv, tf), (gv, gf) = arcada(1, hd); mesh('d1', tv, tf, md); mesh('e1', gv, gf, me_)
    (tv, tf), (gv, gf) = arcada(-1, hd); infe += [mesh('d2', tv, tf, md), mesh('e2', gv, gf, me_)]
    op_piel = op; v, f, op, co = paladar();mesh('paladar', v, f, mat_vidrio('pal', tinte=(.985, .93, .90), cuerpo='Col', op='op', pot=2.0, fuerza=.6, atras=.8), attrs={'op': op, 'Col': co})
    lo = V(-.3, -.72, -.95); P = grid(lo, V(.3, -.10, -.10), .014); F = cadena(P, [(0, -.47, -.27), (0, -.43, -.45), (0, -.42, -.68)], [.13, .075, .085], 12, .04); mesh('uvula', *iso(F, lo, .014), mat('uvula', (.60, .13, .095), rough=.25, coat=.8, rim=((1, .5, .4), .3, 2.5)))
    # suelo de la boca (une encía y lengua)
    U, W = np.meshgrid(np.linspace(-1, 1, 60), np.linspace(0, 1, 60), indexing='ij'); y = -2.30 + 1.2 * W; wd = np.array([np.interp(b, [arco(d, .82, 1.2, -2.37)[0][1] for d in np.linspace(0, 2.2, 60)], [arco(d, .82, 1.2, -2.37)[0][0] for d in np.linspace(0, 2.2, 60)]) for b in y[0]]); sv = np.stack([U * wd[None], y, -.93 - .10 * (1 - U ** 2) * np.sin(np.pi * np.clip(W * 1.2, 0, 1)) + .05 * np.exp(-(U / .06) ** 2) * (W < .6)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(59), np.arange(59), indexing='ij'); infe.append(mesh('suelo', sv, np.stack([i * 60 + j, (i + 1) * 60 + j, (i + 1) * 60 + j + 1, i * 60 + j + 1], -1).reshape(-1, 4), mat('suelo', (.50, .11, .08), var=(4, .2), rough=.25, coat=.8)))
    # garganta: tubo de vidrio rosado detrás de la lengua; hioides
    c = curve([(0, -.30, .55), (0, -.24, -.2), (0, -.22, -.9), (0, -.35, -1.7), (0, -.30, -2.7), (0, -.1, -4.0)], 60); v, f = tube(c, np.interp(np.linspace(0, 1, 60), [0, .2, .45, 1], [.40, .46, .38, .30]), 40); mesh('garganta', v, f, mat_vidrio('gar', tinte=(.95, .80, .74), cuerpo=(.62, .19, .14), pot=1.6, fuerza=.5, atras=1, fuera='fuera', cerca=1.), attrs={'fuera': np.maximum(ss(v[:, 1], -.30, -.10), ss(-v[:, 2], .95, 1.3))})   # por delante está abierta a la boca
    a = np.linspace(-1.35, 1.35, 30); mesh('hioides', *tube(np.c_[.40 * np.sin(a), -.62 - .33 * np.cos(a), -1.66 + .06 * np.abs(a)], .062 + .02 * np.cos(a), 12), mh)
    def brillo(N, L, co): q = N.new('ShaderNodeValue'); q.name = 'BR'; q.outputs[0].default_value = 0; return q.outputs[0], (.85, .10, .05)
    ml = mat('goma', attr='Col', rough=.46, coat=.12, bump=((70, .35, 'v'),), sss=.10, sssr=(.10, .03, .02), rim=((1, .45, .32), .22, 2.6), emit=brillo); le = Lengua(ml)
    # --- el corte lateral (tomas 1 y 2): plano x=0 con la cavidad hueca, fondo ciruela y la otra media arcada detrás
    q = pc[(np.abs(pc[:, 0]) < .16) & (pc[:, 1] < -.6)]; zb = np.arange(-3.6, 1.8, .10); yb = np.array([q[np.abs(q[:, 2] - z) < .10, 1].min(initial=9) for z in zb]); ok = yb < 5; per_ = lambda z: np.interp(z, zb[ok], gaussian_filter(yb[ok], .5)); print('perfil', np.round(yb[::4], 2), 'ojo', np.round((h.ojo[0] - h.cab[h.ic]) * E, 2))
    def luz_col(N, L, c): a = N.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; return .26, a.outputs['Color']
    v, f, co, al = corte(per_); lados = [mesh('corte', v, f, alfa(mat('corte', attr='Col', rough=.34, coat=.35, bump=((40, .12, 'n'),), emit=luz_col), 'alfa'), attrs={'Col': co, 'alfa': al})]
    c = curve(CAV + [CAV[0]], 260)[:-1]; hondo = mesh('hondo', np.c_[np.zeros(len(c)), c], [tuple(range(len(c)))], plano('hondo', (.085, .012, .018)), False); lados.append(hondo)
    vel = mesh('velo', *tube(curve([(0, 0, 0), (0, 1, 0), (0, 2, 0)], 40), .1, 20), mat('velo', (.62, .12, .085), rough=.3, coat=.6, rim=((1, .5, .4), .25, 2.5), emit=lambda N, L, c: (.2, (.62, .12, .085)))); lados.append(vel); VR = [(-.86, .08), (-.52, -.0), (-.28, -.24), (-.21, -.52), (-.23, -.78)]; VL = [(-.86, .10), (-.46, .10), (-.12, .0), (.03, -.18), (.02, -.40)]
    def velo_en(k): c = curve([(0, a[0] * (1 - k) + b[0] * k, a[1] * (1 - k) + b[1] * k) for a, b in zip(VR, VL)], 40); v, _ = tube(c, np.interp(np.linspace(0, 1, 40), [0, .3, .6, .82, .95, 1], [.075, .105, .085, .062, .075, .02]), 20); v[:, 0] *= 1.6; setv(vel, v)
    # --- mano: palma sobre la boca, dedos hacia la otra mejilla, pulgar arriba
    lejos = {**POSES['de_pie']}
    nud = {'finger2-1': (-.62, -3.42, -.22), 'finger3-1': (-.62, -3.42, -.72), 'finger5-1': (-.95, -3.15, -1.60)}; pun = {'finger2': (.85, -3.0, -.05), 'finger3': (.92, -2.98, -.50), 'finger4': (.78, -2.92, -.93), 'finger5': (.42, -2.95, -1.32)}; base = {k: q for k, q in lejos.items() if k[-1] == 'L'}
    mano_en = lambda *d: brazo(h, V(-2.75, -3.15, -1.75) + V(*d), (-7.5, -3.5, -9), {k: V(*q) + V(*d) for k, q in pun.items()}, {k: V(*q) + V(*d) for k, q in nud.items()}, base); tapa, cerca = mano_en(0, 0, 0), mano_en(-.9, -1.5, -2.3)
    # --- luces: ventana cálida, relleno y una luz que atraviesa los labios
    area((-7, -13, 9), (0, 0, 0), 6, 2300, (1, .84, .66)); area((10, -5, 4), (0, -1, 0), 5, 1300, (1, .80, .70)); area((3, 9, 7), (0, 0, 1), 5, 1500, (1, .72, .52)); boc = area((0, -5.2, -.3), (0, -2, -.5), 1.2, 60, (1, .66, .42)); den = area((.2, -.8, .9), (0, -1.9, -.4), .8, 14, (1, .86, .74))
    LU = [(o, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT' and o is not den]
    for o, _ in LU: o.visible_glossy = False      # las ventanas grandes no se reflejan: dejaban manchas blancas en el vidrio
    den.visible_glossy = False; b1 = area((-9, -11, 10), (0, 0, 1), 1.6, 160, (1, .95, .88)); b2 = area((8, -9, 5), (0, 0, 0), 1.2, 70, (1, .92, .85))
    PO = dust(36, (-4, -7, -4), (4, 3, 5), .020, (1, .80, .55), 1.4)
    for o in bpy.data.objects:
        if o.name.split('.')[0] in ('paladar', 'garganta', 'corte', 'hondo', 'boca_oscura'): o.visible_shadow = False
    vis = {'t1': vista((9.6, -12.6, 1.9), (.1, -.9, .95), (9.6, -4.2, .2), (0, -1.45, -.35), foco=(.8, -1.9, .3), foco2=(.2, -1.4, -.5), lente=50, f=9),
           't2': vista((16.6, -1.75, -.62), (0, -1.52, -.70), (14.4, -1.20, -.62), (0, -1.36, -.70), foco=(.1, -1.5, -.6), lente=92, f=8),
           't3': vista((9.4, -10.6, .5), (-.25, -.9, .05), (8.7, -9.7, .3), (-.25, -.95, -.05), foco=(.4, -1.6, -.4), lente=50, f=16)}
    sil = silueta([(-.33, -.13, .10)])

    hioi = bpy.data.objects['hioides']; hioi.hide_render = True   # escondido: suelto bajo el labio parecía un pico blanco
    for n in ('paladar', 'uvula', 'garganta', 'suelo', 'e1', 'e2'): bpy.data.objects[n].hide_render = True   # los sustituye el corte
    mej = sum(np.exp(-(((pc - [s * 1.45, -1.75, -.55]) / [.75, .85, .80]) ** 2).sum(1)) * (pc[:, 0] * s > 0) for s in (1, -1)) * (1 - lab) * piel_fuera; dm = pc - V(0, -.9, -.4); dm = dm / (np.linalg.norm(dm, axis=1)[:, None] + 1e-9) * mej[:, None]   # mejillas infladas
    bl = np.exp(-(((pc - [0, -2.5, -.65]) / [1.05, 1.1, .75]) ** 2).sum(1)); cerca_ = ss(pc[:, 0], -.05, .25)
    op = op_piel; q = np.clip(op * (1 - .85 * cerca_ * ss(pc[:, 1], -3.2, -2.6)) * (1 - .6 * lab), 0, .5); ven = np.clip(1.5 * bl, 0, 1) * (pc[:, 1] < -.8)   # t3: rostro esmerilado con una ventana clara en la boca
    OP = {'t1': q, 't2': q, 't3': np.where(man > .3, .20, q)}

    def mover(t, u, toma):
        k = {'t1': 0., 't2': float(ss(u, .06, .92))}.get(toma, 1 - .72 * ss(t, 2.4, 2.95) + .76 * ss(t, 3.12, 3.50) + .05 * math.sin(max(0, t - 3.5) * 14) * math.exp(-max(0, t - 3.5) * 4));   # t3: la mano casi la frena y da otro tirón
        piel.visible_shadow =toma == 't1' and t < .45  # sombra solo mientras es piel
        piel.data.attributes['op'].data.foreach_set('value', OP[toma].astype(np.float32))
        for o in lados: o.hide_render = t < .28  # hasta que llega la ola todo está tras la piel
        velo_en(min(1, max(0, k)) if toma != 't1' else 0.); hondo.location = (-.97 if toma == 't2' else -.05, 0, 0); per.hide_render = toma == 't2'
        for q in velos: q(.62, 1)
        ml.node_tree.nodes['BR'].outputs[0].default_value = {'t1': .32, 't2': .22, 't3': .16}[toma]
        for o, w in LU: o.data.energy = w * {'t1': 1 - .45 * ss(t, .5, 1.1), 't2': .55, 't3': .62}[toma]
        ri = ss(t, 3.15, 3.75); ap = ss(t, 2.35, 2.75); baj = .02 + .05 * ss(t, 1.5, 2.2) + .03 * ss(t, 3.05, 3.4)
        r1.outputs[0].default_value = 9.5 * ss(t, .04, 1.05) ** 1.25 if toma == 't1' else 30
        vir.outputs[0].default_value = float(ss(t, .15, .95)); setv(le.o, le.forma(float(k), baj))
        for o in infe: o.location = (0, 0, -baj)
        p = mezclar(cerca, tapa, float(ap)) if toma == 't3' else lejos
        if toma == 't3':
            tm = math.sin(t * 46) * .25 * ap * (1 - ri); p = {**p, 'clavicle.L': (0, 9 * ri - 3 * ap * (1 - ri), 0), 'clavicle.R': (0, -(2 * ri) + tm, 0)}
        es = float(ap * (1 - .4 * ri)) if toma == 't3' else 0.
        g = {'eyebrows-left-inner-up': .35 + .4 * ri, 'eyebrows-right-inner-up': .35 + .4 * ri, 'eye-left-opened-up': .3 + .6 * es, 'eye-right-opened-up': .3 + .6 * es, 'eye-left-slit': .45 * ri, 'eye-right-slit': .45 * ri, 'mouth-compression': .25}
        h.poner(p, g, mirada=(0, -40, .8 - 5 * ri)); infl = {'t1': .50 * (1 - .35 * ss(t, .9, 1.4)), 't2': .30, 't3': .30 * (1 - ri)}[toma] + .04 * math.sin(t * 9)
        co = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co); setv(piel, co.reshape(-1, 3) + dm * infl)
        for q, l, s in ((per, 'L', 1), (per2, 'R', -1)): e = h.punto('oreja.' + l); q.location = (e[0] + .02 * s, e[1] - .30, e[2] - .82)
        c = bpy.context.scene.camera
        if c: c.data.shift_x = .0016 * math.sin(t * 41) * (toma == 't3'); c.data.shift_y = .0016 * math.sin(t * 33 + 1) * (toma == 't3')
        for o in PO: o.hide_render = toma == 't2'
        den.data.energy = {'t1': 8, 't2': 10, 't3': 16}[toma]; pega(sil, vis[toma], u, k=.55, tope=99); drift(PO, t)
    return mover, vis
