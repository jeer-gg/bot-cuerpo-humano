from lib import *
from humano import *
import humano
from mathutils import Matrix, Euler, Vector
E = 4.                      # metros a unidades; el origen es el hueso de la cabeza del entrevistador
RL = .0236                  # radio de cada lente (m)
AMARILLO = (.78, .50, .105); OLIVA = (.075, .088, .016); NOGAL = (.17, .062, .022); BOTELLA = (.016, .060, .030); CAMISA = (.72, .66, .52); MOSTAZA = (.56, .27, .018)


def giro3(g):
    a, b, c = (math.radians(x) for x in g); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ X @ Y
gr = lambda r: tuple(math.degrees(v) for v in Matrix(np.asarray(r).tolist()).to_euler('YXZ'))
un = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def tira(n, m, cierra=True): i, j = np.meshgrid(np.arange(n - 1), np.arange(m if cierra else m - 1), indexing='ij'); k = (j + 1) % m; return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)
def at(N, n, s='Fac'): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs[s]


class Persona(Humano):
    """Manga larga y brazos por objetivo."""
    def _alturas(self): a = super()._alturas(); return (*a[:3], a[4] + (a[3] - a[4]) * 2.72, a[4])
    def fk(self, pose):
        R_ = np.zeros((len(self.hue), 3, 3)); t = np.zeros((len(self.hue), 3))
        for i, h in enumerate(self.hue):
            pa = self.pad[i]; A, b = (R_[pa], t[pa]) if pa >= 0 else (np.eye(3), np.zeros(3)); r = giro3(pose[h]) if h in pose else np.eye(3); R_[i] = r @ A; t[i] = A @ self.cab[i] + b - R_[i] @ self.cab[i]
        return R_, t, -(R_[self.ic] @ self.cab[self.ic] + t[self.ic])
    def donde(self, pose, hueso, fin=False): R_, t, d = self.fk(pose); i = self.hue.index(hueso); return R_[i] @ (self.cola if fin else self.cab)[i] + t[i] + d
    def alcanzar(self, pose, lado, muneca, codo, dire, palma, dobla, pulgar=None):
        """Muñeca y codo a un punto (metros desde el centro), mano orientada, dedos doblados y pulgar apuntando a `pulgar`."""
        from scipy.optimize import least_squares
        pose = dict(pose); a, b, w = f'upperarm01.{lado}', f'lowerarm01.{lado}', f'wrist.{lado}'; x0 = np.r_[pose.get(a, (0, 0, 0)), pose.get(b, (0, 0, 0))]; hu = self.hue
        def res(x):
            p = {**pose, a: tuple(x[:3]), b: tuple(x[3:])}; R_, t, d = self.fk(p); q = lambda n: (lambda i: R_[i] @ self.cab[i] + t[i] + d)(hu.index(n)); return np.r_[(q(w) - muneca) * 40, (q(b) - codo) * 2.5, (x - x0) * .0004]
        x = least_squares(res, x0, max_nfev=40).x; pose[a], pose[b] = tuple(x[:3]), tuple(x[3:]); print('error mano', np.linalg.norm(self.donde(pose, w) - muneca).round(3))
        c = lambda n: self.cab[hu.index(f'{n}.{lado}')]; marco = lambda d, n: (lambda d, n: np.stack([d, n, np.cross(d, n)], 1))(un(d), un(n - d * (n @ d) / (d @ d)))
        d0 = c('finger3-1') - c('wrist'); tr = c('finger2-1') - c('finger5-1'); n0 = np.cross(d0, tr); pu = self.cola[hu.index(f'finger3-3.{lado}')] - c('finger3-1'); n0 = n0 * np.sign(n0 @ (un(pu) - un(d0)))
        dire, palma = np.array(dire, float), np.array(palma, float); H = marco(dire, palma) @ marco(d0, n0).T; pose[w] = gr(H @ self.fk(pose)[0][hu.index(f'lowerarm02.{lado}')].T)
        d = un(dire); n = un(palma - d * (palma @ d)); eje = np.cross(d, n); rot = lambda g, e: np.array(Matrix.Rotation(math.radians(g), 3, Vector(e)))
        for k, f in enumerate((2, 3, 4, 5)):
            for j, g in enumerate(dobla[k] if np.ndim(dobla[0]) else dobla): pose[f'finger{f}-{j + 1}.{lado}'] = gr(rot(g, eje))
        if pulgar is not None:
            for j, k in ((1, .55), (2, 1.), (3, .6)):
                h = f'finger1-{j}.{lado}'; pose.pop(h, None); v = un(self.donde(pose, f'finger1-3.{lado}', True) - self.donde(pose, h)); q = Vector(v).rotation_difference(Vector(un(np.array(pulgar, float)))); e_, an = q.to_axis_angle(); pose[h] = gr(np.array(Matrix.Rotation(an * k, 3, e_)))
        return pose


def caja3(c, b, m, r=.01, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.object; o.scale = b; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.location = c
    if rot: o.rotation_euler = rot
    k = o.modifiers.new('b', 'BEVEL'); k.width = min(r, min(b) * .9); k.segments = 3; o.data.materials.append(m); return o


# ---------- dientes y mandíbula de porcelana (mismas piezas que la cabeza de cristal de Vera, en 1/27 de metro)
_t = np.linspace(0, np.pi / 2, 300)
def arco(d, ax, ay, y0):
    s = 1 if d >= 0 else -1; x = ax * np.sin(_t); y = y0 + ay * (1 - np.cos(_t)); x = np.r_[x, ax + .02]; y = np.r_[y, y0 + ay + .8]; l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    q = abs(d); p = V(np.interp(q, l, x), np.interp(q, l, y)); e = V(np.interp(q + .02, l, x), np.interp(q + .02, l, y)) - p; e /= np.linalg.norm(e); return V(p[0] * s, p[1]), V(e[0], e[1] * s)
def arcada(sg, h, cerca=False):
    lo = V(-1.25, -2.80, -.86 if sg > 0 else -1.30); P = grid(lo, V(1.25, -.45, .10 if sg > 0 else -.46), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; T = np.full(X.shape, 2., np.float32); G = T.copy()
    an = (.23, .175, .20, .19, .185, .27, .26) if sg > 0 else (.155, .165, .19, .19, .19, .28, .27); kw = dict(ax=.86, ay=1.24, y0=-2.45) if sg > 0 else dict(ax=.82, ay=1.20, y0=-2.37)
    for lado in (1, -1):
        s = 0
        for k, w in enumerate(an):
            c, tg = arco(lado * (s + w / 2), **kw); s += w; base = -.60 + (.02 if sg < 0 else 0); al = (.33, .30, .345, .28, .27, .25, .24)[k]; q = [X - c[0], Y - c[1]]
            M_ = (np.abs(q[0]) < .34) & (np.abs(q[1]) < .34); lx = q[0][M_] * tg[0] + q[1][M_] * tg[1]; ly = -q[0][M_] * tg[1] + q[1][M_] * tg[0]; z = (Z[M_] - base) * sg
            f = np.clip(z / al, 0, 1.4); an_ = w * .5 * (.965 - .20 * ss(f, .45, 1.2)); gro = (.030 + .075 * f ** .8) if k < 3 else (.105 + .035 * np.sin(np.clip(f, 0, 1) * 2.4) + .02 * (k > 4)); z0 = 0.
            if k == 2: z0 = .055 * np.clip(np.abs(lx) / (w * .5), 0, 1) - .035
            if k > 2: z0 = .032 * (np.exp(-(lx / .035) ** 2) + .8 * np.exp(-(ly / .035) ** 2)) - .012
            r = .035; a_ = np.abs(lx) - an_ + r; b_ = np.abs(ly) - gro + min(r, .028); c_ = np.maximum(z0 - z, z - al - .05) + r
            T[M_] = np.minimum(T[M_], np.sqrt(np.maximum(a_, 0) ** 2 + np.maximum(b_, 0) ** 2 + np.maximum(c_, 0) ** 2) + np.minimum(np.maximum(np.maximum(a_, b_), c_), 0) - r)
            e = np.sqrt((lx * .62) ** 2 + (ly * .95) ** 2 + ((z - al - .125) * .8) ** 2) - (.140 if k < 3 else .180); G[M_] = smin(G[M_], e.astype(np.float32), .06)
    G = np.maximum(G, -(T + .003)); T = np.maximum(T, .10 - X if cerca else X - .10); G = np.maximum(G, X - .10); return iso(T, lo, h), iso(G, lo, h)   # cortada por la mitad, como una maqueta
def mandibula(h):
    lo = V(-1.75, -2.55, -1.80); P = grid(lo, V(1.75, -.15, .52), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); Q_ = A * np.array([1, 1, .52], np.float32); e = lambda p: (p[0], p[1], p[2] * .52)
    F = cadena(Q_, [e(p) for p in ((-.1, -2.22, -1.24), (.42, -2.10, -1.24), (.80, -1.62, -1.20), (1.10, -1.10, -1.12), (1.32, -.78, -1.02))], [.140, .140, .140, .135, .125], 18); F = smin(F, ball(A, (0, -2.22, -1.34), (.34, .15, .18)), .12)
    baj = [(1.36, -.50, -.98), (1.34, -.64, -1.02), (1.31, -.80, -1.00), (1.26, -.95, -.90), (1.20, -1.10, -.78)]; alt = [(1.48, -.47, .02), (1.46, -.62, -.16), (1.44, -.78, -.20), (1.42, -.93, -.05), (1.42, -1.02, .16)]
    for a, b, r1, r2 in zip(baj, alt, (.125, .10, .09, .09, .11), (.095, .07, .06, .065, .075)): F = smin(F, cone(A, a, b, r1, r2), .09)
    F = F + noise3(F.shape, .18 / h, 5) * .008; return iso(np.maximum(F, P[..., 0] - .08), lo, h)


def fantasma(m, attr='gh', fino=.10):
    """La mitad cercana se vuelve casi invisible (solo el canto) para dejar ver la lengua."""
    N, L = m.node_tree.nodes, m.node_tree.links; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); s = o.inputs[0].links[0].from_socket; M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .45
    ge = N.new('ShaderNodeNewGeometry'); k = M('MULTIPLY', M('ADD', fino, M('MULTIPLY', M('POWER', lw.outputs['Facing'], 2.2), .55)), M('SUBTRACT', 1, ge.outputs['Backfacing'])); g = at(N, attr); f = M('ADD', M('SUBTRACT', 1, g), M('MULTIPLY', g, k))
    x = N.new('ShaderNodeMixShader'); L.new(f, x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(s, x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 32; world((.74, .60, .36), .42); g = np.random.default_rng(6)
    # ===== el entrevistador (mismos rasgos que en el resto del video)
    h = Persona(genero=1, edad=1., rasgos=(1, 0, 0), peso=.25, tono=(.70, .42, .32), pelo=None, color_pelo=(.46, .44, .41), iris=(.085, .15, .20), ropa=BOTELLA, pantalon=(.09, .075, .05), centro='head', escala=E, detalle=2); D = humano._datos(); hz = h.cab[h.ic]; U = lambda p: (np.asarray(p, float) - hz) * E
    for o, _ in h.partes:
        if o.name[:6] in ('diente', 'lengua', 'zapato', 'pantal'): o.hide_render = True
    piel, us = h.partes[0]; p0 = h.v0; fp = D['f_piel'].astype(int); dien = np.zeros(len(p0), bool); dien[np.unique(np.r_[D['f_dientes_a'].ravel(), D['f_dientes_b'].ravel(), D['f_lengua'].ravel()]).astype(int)] = 1
    # --- gestos propios: mofletes inflados y labios apretados en una línea
    mof, lin, tie = (np.zeros_like(p0) for _ in range(3)); boc = (D['m_boca'] > .3) | dien
    for s in (-1, 1):
        q = np.exp(-(np.linalg.norm((p0 - [s * .047, -.105, .712]) * [.9, .8, 1], axis=1) / .024) ** 2); mof += q[:, None] * [s * .0150, -.0085, .0005]
        q = np.exp(-(np.linalg.norm((p0 - [s * .026, -.136, .7105]) * [1, .7, 1], axis=1) / .010) ** 2); lin += q[:, None] * [s * .0035, .0015, .0002]
    la = p0[D['m_labios'] > .5]; zc = .7112; q = np.exp(-((p0[:, 2] - zc) / .0085) ** 2 - (p0[:, 0] / .028) ** 4) * (p0[:, 1] < -.115); lin[:, 2] += -.38 * (p0[:, 2] - zc) * q; lin[:, 1] += .0030 * q
    q = np.exp(-((p0[:, 2] - .7215) / .0075) ** 2 - (p0[:, 0] / .030) ** 4) * (p0[:, 1] < -.115); tie[:, 2] = .0032 * q; tie[:, 1] = -.0016 * q          # labio superior
    for nm, a in (('mofletes', mof), ('linea', lin), ('bigote', tie)): a[boc] = 0; h.x[nm] = a.astype(np.float32)
    h.poner({}); co0 = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co0); co0 = co0.reshape(-1, 3); arb = cKDTree(co0)
    # --- piel: arrugas de la frente + ventana de vidrio de la nariz al mentón
    m = piel.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x); P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(at(N, 'pos0', 'Vector'), sp.inputs[0]); X_, Y_, Z_ = sp.outputs
    zo = float(h.ojo[0][2]); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 22; L.new(at(N, 'pos0', 'Vector'), no.inputs['Vector']); zz = M('ADD', M('SUBTRACT', Z_, zo), M('ADD', M('MULTIPLY', M('POWER', X_, 2), 2.2), M('MULTIPLY', no.outputs[0], .010)))
    on = M('POWER', M('ADD', .5, M('MULTIPLY', M('SINE', M('MULTIPLY', zz, 2 * np.pi / .0118)), .5)), 5); fr = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', zz, .044), 120), 0), 1), M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', .098, zz), 60), 0), 1)); b = N.new('ShaderNodeBump'); b.invert = True; b.inputs['Strength'].default_value = .75; b.inputs['Distance'].default_value = .0028 * E; L.new(M('MULTIPLY', on, fr), b.inputs['Height']); L.new(P_.inputs['Normal'].links[0].from_socket, b.inputs['Normal']); L.new(b.outputs[0], P_.inputs['Normal'])
    v = p0[us]; x, y, z = v.T; arr = .7315 + .017 * ss(y, -.128, -.06); aba = .655 + .034 * ss(y, -.125, -.030); sd = smin(smin(arr - z, z - aba, .020), -.026 - y, .034)   # distancia al borde de la ventana (m)
    lejos = np.linalg.norm((v - [0, -.140, .705]) * [.8, 1, 1], axis=1)                                             # el vidrio nace en los labios y se extiende
    for n, a in (('sd', sd), ('lejos', lejos), ('labio', D['m_labios'][us])): piel.data.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32))
    ou = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); carne = ou.inputs[0].links[0].from_socket; KV = N.new('ShaderNodeValue'); KV.name = 'K'; KV.outputs[0].default_value = 0; su = lambda a, k: M('MINIMUM', M('MAXIMUM', M('MULTIPLY', a, k), 0), 1)
    dd = M('MINIMUM', at(N, 'sd'), M('SUBTRACT', KV.outputs[0], at(N, 'lejos'))); zona = su(dd, 900); canto = M('MULTIPLY', zona, M('SUBTRACT', 1, su(M('SUBTRACT', dd, .0004), 420)))
    ge = N.new('ShaderNodeNewGeometry'); bf = ge.outputs['Backfacing']; lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; pf = M('POWER', lw.outputs['Facing'], 1.7)
    def emi(col, fu): e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fu; return e.outputs[0]
    def mez(f, a, b): x = N.new('ShaderNodeMixShader'); L.new(f, x.inputs[0]); L.new(a, x.inputs[1]); L.new(b, x.inputs[2]); return x.outputs[0]
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (1, .985, .97, 1); cv = N.new('ShaderNodeBsdfPrincipled'); cv.inputs['Base Color'].default_value = (.80, .40, .24, 1); cv.inputs['Emission Color'].default_value = (.95, .50, .30, 1); cv.inputs['Emission Strength'].default_value = .30; cv.inputs['Roughness'].default_value = .12; cv.inputs['Coat Weight'].default_value = 1
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .07; vi = mez(M('MINIMUM', M('ADD', M('ADD', .03, M('MULTIPLY', pf, .70)), M('MULTIPLY', at(N, 'labio'), .34)), .95), tr.outputs[0], cv.outputs[0]); vi = mez(M('ADD', .075,M('MULTIPLY', pf, .16)), vi, gl.outputs[0]); vi = mez(M('MULTIPLY', canto, .80), vi, emi((1, .80, .58), 1.0))
    fondo = emi((1, .50, .27), .92); lejano = M('LESS_THAN', X_, -.002); den = mez(lejano, tr.outputs[0], fondo); vi = mez(bf, vi, den)                                   # el carrillo del fondo, por dentro, es melocotón luminoso
    dentro = M('SUBTRACT', 1, at(N, 'fuera')); vi = mez(dentro, vi, tr.outputs[0]); car = mez(bf, carne, emi((.95, .36, .17), .66)); car = mez(M('MULTIPLY', dentro, M('GREATER_THAN', KV.outputs[0], .01)), car, tr.outputs[0]); L.new(mez(zona, car, vi), ou.inputs[0])
    # --- cejas canosas y bigote (dos peinados: caído y erizado)
    c = p0[fp].mean(1); cara = D['m_cara'].astype(float)[fp].mean(1); pel, eri = [], []
    for zc_, o in h._zona_ceja:
        s = math.copysign(1, o[0]); u = (c[:, 0] - o[0]) * s / .021 - .12; z = c[:, 2] - (zc_[2] + .0015 - .0045 * u * u + .002 * u); w = np.exp(-(z / .0045) ** 2) * (np.abs(u) < 1.3) * (c[:, 1] < o[1] + .012) * (cara > .2) * (c[:, 2] > o[2] + h.ro)
        r, n = h._muestrear(fp, w + 1e-12, 1500, g); q = (r[:, 0] - o[0]) * s / .021 - .12; d = np.c_[s * np.ones(len(r)), -.25 * np.ones(len(r)), .75 - .9 * np.clip(q, -1, 1)] + g.normal(0, .24, (len(r), 3)); d /= np.linalg.norm(d, axis=1)[:, None]; a = h._hebra(r, n * .55, d, g.uniform(.006, .012, len(r)), .00022, g); pel.append(a); eri.append(a)
    zl = la[:, 2].max(); w = (np.abs(c[:, 0]) < .036) * (c[:, 1] < la[:, 1].min() + .032) * (c[:, 2] > zl - .0010) * (c[:, 2] < zl + .013); r, n = h._muestrear(fp, w + 1e-12, 3600, g); s = np.sign(r[:, 0]); lar = g.uniform(.0070, .0110, len(r)) * (1 + 10 * np.abs(r[:, 0])); al = g.normal(0, .14, (len(r), 3))
    d = np.c_[s * (.35 + 18 * np.abs(r[:, 0])), -.10 + 0 * s, -.62 + 0 * s] + al; d /= np.linalg.norm(d, axis=1)[:, None]; pel.append(h._hebra(r, n * .75, d, lar, .00030, g))
    d = np.c_[s * (.25 + 22 * np.abs(r[:, 0])), -1.0 + 0 * s, .15 + 40 * (r[:, 2] - zl - .005)] + al * 2.6; d /= np.linalg.norm(d, axis=1)[:, None]; eri.append(h._hebra(r, n * .9, d, lar * 1.35 * (1 - .40 * ss(np.abs(r[:, 0]), .018, .034)), .00030, g))
    pv, pfa = join(pel); pe_ = join(eri)[0]; pv, pe_ = U(pv), U(pe_); raiz = arb.query(pv.reshape(-1, 15, 3)[:, :3].mean(1))[1]; tono = np.repeat(g.uniform(.35, 1.25, len(raiz)), 15)[:, None] * V(.62, .59, .55); canas = mesh('canas', pv, pfa, mat('canas', attr='Col', rough=.45, spec=.4), attrs={'Col': tono})
    # --- gafas de carey
    a = np.linspace(0, 2 * np.pi, 97); yl = float(h.ojo[0][1] - h.ro - .0165); CL = [V(o[0], yl, o[2] - .0022) for o in h.ojo]; gaf = []; ox = np.abs(p0[D['m_orejas'] > .5][:, 0]).max()
    for c_ in CL:
        s = np.sign(c_[0]); gaf.append(tube(np.c_[c_[0] + (RL + .0016) * np.cos(a), np.full(97, yl), c_[2] + (RL + .0016) * np.sin(a)], .0025, 14))
        gaf.append(tube(curve([(c_[0] + s * (RL + .002), yl + .0005, c_[2] + .006), (c_[0] + s * (RL + .008), yl + .002, c_[2] + .0075), (s * (ox - .010), yl + .040, c_[2] + .008), (s * (ox - .008), yl + .100, c_[2] + .004), (s * (ox - .010), yl + .122, c_[2] - .020)], 40), .0024, 12))
    x0, zc2 = abs(CL[0][0]) - RL - .0014, CL[0][2]; gaf.append(tube(curve([(-x0 - .0012, yl, zc2 + .0085), (-x0 * .45, yl - .0030, zc2 + .0125), (x0 * .45, yl - .0030, zc2 + .0125), (x0 + .0012, yl, zc2 + .0085)], 24), .0027, 14))
    mc = mat('carey', (.1, .04, .01), rough=.10, coat=1); N, L = mc.node_tree.nodes, mc.node_tree.links; co = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 26; no.inputs['Detail'].default_value = 3; no.inputs['Distortion'].default_value = 1.4; L.new(co.outputs['Object'], no.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .42; e[0].color = (.016, .005, .002, 1); e[1].position = .66; e[1].color = (.46, .155, .018, 1); q = e.new(.53); q.color = (.12, .032, .006, 1); L.new(no.outputs[0], r.inputs[0]); L.new(r.outputs[0], next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']); v, f = join(gaf); mesh('montura', U(v), f, mc)
    # --- lágrimas: menisco en el párpado de abajo y gota que crece
    LG = []; pe = np.unique(D['f_pestanas']).astype(int); agua = bpy.data.materials.new('agua'); agua.use_nodes = True; N, L = agua.node_tree.nodes, agua.node_tree.links; N.clear(); t_ = N.new('ShaderNodeBsdfTransparent'); t_.inputs[0].default_value = (.90, .95, .97, 1); g_ = N.new('ShaderNodeBsdfGlossy'); g_.inputs['Roughness'].default_value = .04; lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; x_ = N.new('ShaderNodeMixShader'); L.new(nodo_mat(N, L, 'ADD', .34, nodo_mat(N, L, 'MULTIPLY', nodo_mat(N, L, 'POWER', lw.outputs['Facing'], 1.5), .6)), x_.inputs[0]); L.new(t_.outputs[0], x_.inputs[1]); L.new(g_.outputs[0], x_.inputs[2]); L.new(x_.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0])
    for o in h.ojo:
        q = p0[pe]; q = q[q[:, 0] * o[0] > 0]; q = q[q[:, 2] <= np.median(q[:, 2])]; d = np.linalg.norm(q - o, axis=1); q = q[d < np.percentile(d, 45)]; q = q[np.argsort(q[:, 0] * -np.sign(o[0]))]; ii = arb.query(U(q))[1]; _, u = np.unique(ii, return_index=True); ii = ii[np.sort(u)]; w = mesh('lagrima', np.zeros((44 * 14, 3)), tira(44, 14), agua); w.visible_shadow = False; go = mesh('gota', *ico(4), agua); go.visible_shadow = False; LG.append((w, ii, np.sign(o[0]), go))
    # ===== chaleco, camisa y corbata mostaza
    ib = [i for i, n in enumerate(h.hue) if n[:-2] in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist', 'shoulder01')]; br = (h.w * np.isin(h.wi, ib)).sum(1); ZV, AB = .365, .27
    for o, B in h.partes:
        if not o.name.startswith('camiseta'): continue
        p = B @ p0; dv = np.where(p[:, 1] < -.02, AB * (p[:, 2] - ZV) - np.abs(p[:, 0]), -.3); ho = .138 - np.abs(p[:, 0]) + .10 * np.clip(.50 - p[:, 2], 0, 1)   # sisa del chaleco
        for n, a in (('dv', dv), ('sisa', ho), ('px', p[:, 0]), ('pz', p[:, 2])): o.data.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32))
        o.modifiers['arrugas'].strength *= .5; m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x); dt = M('MINIMUM', M('MULTIPLY', at(N, 'dv'), -1), at(N, 'sisa')); r = N.new('ShaderNodeValToRGB'); L.new(M('ADD', M('MULTIPLY', dt, 20), .5), r.inputs[0]); e = r.color_ramp.elements; e[0].position = .49; e[0].color = (*CAMISA, 1); e[1].position = .53; e[1].color = (.006, .022, .011, 1)
        for x, k in ((.545, 1.7), (.60, 1.7), (.62, .4), (.64, 1.)): q = e.new(x); q.color = (*[c * k for c in BOTELLA], 1)
        L.new(r.outputs[0], next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']); ropa = p
    pr = ropa[(np.abs(ropa[:, 0]) < .09) & (ropa[:, 1] < 0)]; ar2 = cKDTree(pr[:, [0, 2]]); frente = lambda x, z: (lambda q: gaussian_filter(q, 1.5, mode='nearest') if q.ndim == 2 else q)(pr[ar2.query(np.stack([x, z], -1), 6)[1], 1].min(-1)) - .017
    zk = .604; s_ = np.linspace(0, 1, 40); an_ = np.where(s_ < .0, 0, .0085 + .019 * s_ ** .8); X, S_ = np.meshgrid(np.linspace(-1, 1, 15), s_, indexing='ij'); xx, zz = X * an_[None], zk - .006 - S_ * .32; yy = frente(xx, zz) - .004 * (1 - X ** 2) - .003; w_ = ss(S_, 0, .22); yy = yy * w_ + (1 - w_) * np.minimum(yy, -.108); ma = mat('corbata', MOSTAZA, var=(3, .1), bump=((70, .25, 'n'),), rough=.55, spec=.3); N, L = ma.node_tree.nodes, ma.node_tree.links; co = N.new('ShaderNodeTexCoord'); wa = N.new('ShaderNodeTexWave'); wa.inputs['Scale'].default_value = 5; mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, .7, 0); L.new(co.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], wa.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .86; e[0].color = (*MOSTAZA, 1); e[1].position = .92; e[1].color = (.20, .075, .006, 1); L.new(wa.outputs[0], r.inputs[0]); L.new(r.outputs[0], next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    TO = []; o = mesh('corbata', U(np.stack([xx, yy, zz], -1).reshape(-1, 3)), tira(15, 40, False)[:, ::-1], ma); q = o.modifiers.new('g', 'SOLIDIFY'); q.thickness = .012; TO.append(o)
    # cuello de la camisa: banda ceñida y dos picos
    cu = p0[us]; cu = cu[(cu[:, 2] > .598) & (cu[:, 2] < .636) & (np.abs(cu[:, 0]) < .10)]; cc = V(0, (cu[:, 1].min() + cu[:, 1].max()) / 2); th = np.linspace(-np.pi, np.pi, 161); tc = np.arctan2(cu[:, 0], -(cu[:, 1] - cc[1])); rc = np.hypot(cu[:, 0], cu[:, 1] - cc[1]); ra = np.array([rc[np.abs((tc - a + np.pi) % (2 * np.pi) - np.pi) < .22].max(initial=.055) for a in th]); ra = gaussian_filter(np.minimum(ra, .086), 5, mode='wrap') + .004; print('cuello', cc, ra.min().round(3), ra.max().round(3))
    pico = .036 * np.clip(1 - np.abs(np.abs(th) - .34) / .42, 0, 1) - .008; filas = []
    for dr, zz in ((0, .600 + 0 * th), (.001, .636 + .010 * (1 - np.cos(th)) / 2), (.005, .639 + .010 * (1 - np.cos(th)) / 2), (.012, .624 + 0 * th), (.021, .608 - pico)): filas.append(np.stack([(ra + dr) * np.sin(th), cc[1] - (ra + dr) * np.cos(th), zz - .008 * np.cos(th)], -1))
    cv_ = np.array(filas).transpose(1, 0, 2); ok = np.abs((th[:-1] + th[1:]) / 2) > .15; fa = tira(161, 5, False).reshape(160, 4, 4)[ok].reshape(-1, 4); o = mesh('cuello', U(cv_.reshape(-1, 3)), fa, mat('camisa', CAMISA, bump=((90, .15, 'n'),), rough=.8)); q = o.modifiers.new('g', 'SOLIDIFY'); q.thickness = .008; q = o.modifiers.new('s', 'SUBSURF'); q.levels = q.render_levels = 1; TO.append(o)
    yk = cc[1] - ra[80] - .021; P = grid(V(-.03, yk - .02, zk - .03), V(.03, yk + .02, zk + .025), .0016); q = P - np.array([0, yk, zk], np.float32); F = np.maximum(np.maximum(np.abs(q[..., 0]) - (.0105 + .32 * q[..., 2]), np.abs(q[..., 1]) - .0085), np.abs(q[..., 2]) - .0135); F = gaussian_filter(F, 1.8); v, f = iso(F, V(-.03, yk - .02, zk - .03), .0016); TO.append(mesh('nudo', U(v), f, ma))
    # ===== lo de dentro: dos arcadas, mandíbula y UNA lengua
    X27 = lambda v: U(np.asarray(v) / 27 * 1.08 + [0, hz[1] + .003, hz[2] - .036 + .0222 * 1.08]); DEN = []; md, mdc = (mat('diente', (.86, .81, .71), rough=.2, coat=.7, rim=((1, .95, .9), .15, 3)) for _ in (0, 1)); mdc = fantasma(mdc, fino=.07); mp = mat('porcelana', (.76, .64, .50), bump=((40, .08, 'n'),), rough=.5, coat=.12, rim=((1, .90, .80), .16, 3)); me_ = mat('encia', (.52, .13, .095), rough=.28, coat=.6, rim=((1, .5, .4), .15, 3))
    hh = .022 if not Q else .03
    for sg in (1, -1): (tv, tf), (gv, gf) = arcada(sg, hh); DEN += [(tv, tf, md), (gv, gf, me_), (*arcada(sg, hh, True)[0], mdc)]
    DEN.append((*mandibula(.03 if not Q else .04), mp)); INT = []
    for v, f, m in DEN: INT.append(mesh('hueso', X27(v), f, m, attrs={'gh': np.full(len(v), .30 if v[:, 2].mean() > -.60 else .80)}))
    lo = V(-.034, -.135, .668); P = grid(lo, V(.034, -.024, .742), .0011); A = P * np.array([.60, 1, 1], np.float32); F = cadena(A, [(0, -.1185, .7060), (0, -.108, .7085), (0, -.095, .7090), (0, -.078, .7085), (0, -.062, .704), (0, -.052, .692), (0, -.052, .680)], [.0042, .0066, .0092, .0118, .0135, .0135, .012], 26, .004); F = smin(F, cone(A, (0, -.119, .690), (0, -.055, .684), .0050, .0105), .009); F = F + .0011 * np.exp(-(P[..., 0] / .0016) ** 2) * (P[..., 2] > .705); F = F + noise3(F.shape, 1.6, 3) * .00012
    lv, lf = iso(F, lo, .0011); len_ = mesh('lengua', U(lv), lf, mat('goma', (.40, .070, .050), var=(6, .12), bump=((95, .45, 'v'), (190, .25, 'n')), rough=.33, coat=.5, sss=.12, sssr=(.06, .02, .02), rim=((1, .55, .42), .30, 2.4))); INT.append(len_)
    yv, zv = lv[:, 1], lv[:, 2]; wq = ss(zv, .688, .702) * (.40 + .60 * ss(-yv, .050, .108)); wd = np.exp(-((yv + .066) / .017) ** 2) * ss(zv, .696, .714); wt = np.exp(-((yv + .112) / .011) ** 2) * ss(zv, .698, .706)
    for o in INT: o.visible_shadow = False
    piel.visible_shadow = True
    # ===== el sillón de cuero oliva, alto, con capitoné y tachuelas de latón
    hs = .028 if not Q else .04; lo = V(-1.02, .36, -2.2); P = grid(lo, V(1.02, 1.02, 1.02), hs); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; tope = .80 - .55 * X ** 2; F = caja(P, (0, .72, -.75), (.86, .15, 1.7), .13); F = -smin(-F, -(Z - tope), .10); q = np.zeros(F.shape, np.float32); bt = []
    for k in range(8):
        for x in (np.arange(-3, 4) * .24 if k % 2 == 0 else np.arange(-3, 3) * .24 + .12):
            z = .56 - k * .21
            if abs(x) < .70 and z < .72 - .55 * x * x: bt.append((x, z)); q = np.maximum(q, np.exp(-((X - x) ** 2 + (Z - z) ** 2) / .0045) * .9)
    di = np.minimum(np.abs(((X / .24 + Z / .42) + 100) % 1 - .5 + 0), np.abs(((X / .24 - Z / .42) + 100) % 1 - .5)); z0 = .56; a_ = (X / .24 + (Z - z0) / .42) % 1; b_ = (X / .24 - (Z - z0) / .42) % 1; di = np.minimum(np.minimum(a_, 1 - a_), np.minimum(b_, 1 - b_)); F = F + (.075 * q + .035 * np.exp(-(di / .09) ** 2)) * (Y < .72) * (1 - ss(np.maximum(np.abs(X) - .70, Z - tope + .12), -.02, .04)); borde = smin(-(.80 - np.abs(X)), Z - tope + .06, .02); F = F + .018 * np.exp(-(borde / .02) ** 2) * (Y < .72)
    v, f = iso(F, lo, hs); mcu = mat('cuero', OLIVA, var=(5, .22), bump=((60, .25, 'v'), (9, .15, 'n')), rough=.30, coat=.4); mesh('sillon', v, f, mcu); la_ = mat('laton', (.55, .33, .09), rough=.22); next(n for n in la_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = 1; bolas('botones', [(x, .625, z, .026) for x, z in bt], mcu, 3)
    xs = np.linspace(-.83, .83, 41); bolas('tachuelas', [(x, .60, .80 - .55 * x * x - .035, .016) for x in xs] + [(s * .83, .60, .38 - k * .042, .016) for s in (-1, 1) for k in range(40)], la_, 2)
    # ===== pared amarilla con diplomas torcidos
    YW = 3.1; pa = mat('pared', AMARILLO, var=(.5, .05), bump=((30, .05, 'n'),), rough=.9, spec=.1, emit=lambda N, L, c: (.06, (1, .62, .14))); mesh('fondo', [(-7, YW, -5), (7, YW, -5), (7, YW, 6), (-7, YW, 6)], [(0, 1, 2, 3)], pa, False); XW = -4.2; mesh('lado', [(XW, -7, -5), (XW, YW, -5), (XW, YW, 6), (XW, -7, 6)], [(0, 1, 2, 3)], pa, False)
    nog = mat('nogal', NOGAL, var=(4, .35), rough=.35, coat=.4); pap = mat('papel_d', (.80, .70, .48), rough=.8); tin = mat('tinta_d', (.16, .09, .05), rough=.8); lac = mat('lacre', (.42, .03, .03), rough=.4, coat=.4); vir = mat('virola', (.60, .40, .10), rough=.4)
    def diploma(c, w, hh, gi, muro='y'):
        ob = [caja3((0, 0, 0), (w, .035, hh), nog, .02), caja3((0, -.03, 0), (w - .06, .012, hh - .06), vir, .004), caja3((0, -.036, 0), (w - .075, .012, hh - .075), pap, .002)]
        for k, (l, z, gr_) in enumerate(((.40, .46, .022), (.62, .16, .008), (.62, .02, .008), (.50, -.12, .008), (.20, -.50, .006))): xx = np.linspace(-l * w * .9, l * w * .9, 60) + (-.35 * w if k == 4 else 0); zz = z * hh + (.012 * np.sin(np.arange(60) * 1.3) if k in (0, 4) else 0 * xx); ob.append(mesh('raya', np.r_[np.c_[xx, np.full(60, -.052), zz - gr_], np.c_[xx, np.full(60, -.052), zz + gr_]], [(i, i + 1, i + 61, i + 60) for i in range(59)], tin, False))
        a = np.linspace(0, 2 * np.pi, 41)[:-1]; ob.append(mesh('sello', np.c_[w * .5 + (.075 + .008 * np.cos(a * 12)) * np.cos(a), np.full(40, -.056), -hh * .50 + (.075 + .008 * np.cos(a * 12)) * np.sin(a)], [tuple(range(40))], lac, False))
        e = bpy.data.objects.new('dip', None); sc.collection.objects.link(e); e.location = c; e.rotation_euler = (0, math.radians(gi), 0) if muro == 'y' else (0, math.radians(gi), math.radians(90))
        for o in ob: o.parent = e
    diploma((-.98, YW - .04, 1.32), .47, .36, -9); diploma((.10, YW - .04, 1.72), .42, .33, 4); diploma((1.04, YW - .04, 1.24), .45, .37, 11); diploma((-1.42, YW - .04, .30), .36, .46, 5); diploma((1.50, YW - .04, .22), .36, .44, -6)
    diploma((XW + .05, -.80, .95), .62, .46, -7, 'x'); diploma((XW + .05, .95, 1.35), .55, .44, 6, 'x')
    # ===== el currículum y las dos manos que lo suben
    sen = {**{k: v for k, v in POSES['sentado'].items() if 'arm' not in k}, 'neck01': (0, 0, 0)}; claves = []; YP = -.215; q = {**sen, 'upperarm01.L': (-35, 45, 0), 'upperarm01.R': (-35, -45, 0), 'lowerarm01.L': (-75, 0, -20), 'lowerarm01.R': (-75, 0, 20)}; alt = (-.245, -.115, .004)      # borde de arriba, metros desde la cabeza
    for zt in alt:
        for s, l in ((1, 'L'), (-1, 'R')): q = h.alcanzar(q, l, V(s * .170, YP - .020, zt - .262), V(s * .255, .0, zt * .4 - .40), (-s * .74, -.10, .66), (-s * .05, 1, .10), ((8, 20, 14), (8, 22, 14), (10, 24, 16), (14, 28, 18)), (-s * .55, .35, .75))
        claves.append(q)
    ni, nj = 25, 35; a, b = np.meshgrid(np.linspace(-.105, .105, ni), np.linspace(-.297, 0, nj), indexing='ij'); hoja0 = np.stack([a, YP - .030 * (a / .105) ** 2 * 1. + .012 * np.exp(-((b + .297) / .08) ** 2) + .016 * ss(b, -.12, 0) ** 2 * (1 - (a / .105) ** 2 * .4), b], -1).reshape(-1, 3); g2 = np.random.default_rng(3)
    tx = np.zeros((ni, nj)); hoja = mesh('hoja', hoja0 * E, tira(ni, nj, False)[:, ::-1], mat('papel', (.84, .78, .64), rough=.8, bump=((9, .1, 'n'),), emit=lambda N, L, c: (.07, (1, .90, .68))))
    N, L = hoja.data.materials[0].node_tree.nodes, hoja.data.materials[0].node_tree.links; M = lambda *x: nodo_mat(N, L, *x); hoja.data.attributes.new('hx', 'FLOAT', 'POINT').data.foreach_set('value', a.ravel().astype(np.float32)); hoja.data.attributes.new('hz', 'FLOAT', 'POINT').data.foreach_set('value', b.ravel().astype(np.float32))
    # renglones que se transparentan por detrás (solo rayas)
    rz = M('FLOOR', M('DIVIDE', at(N, 'hz'), .0135)); lar_ = M('ADD', .045, M('MULTIPLY', M('FRACT', M('MULTIPLY', M('SINE', M('MULTIPLY', rz, 12.9)), 43.7)), .035)); ra_ = M('MULTIPLY', M('GREATER_THAN', M('FRACT', M('DIVIDE', at(N, 'hz'), .0135)), .70), M('MULTIPLY', M('GREATER_THAN', at(N, 'hx'), M('MULTIPLY', lar_, -1)), M('LESS_THAN', at(N, 'hx'), .082))); ra_ = M('MULTIPLY', ra_, M('LESS_THAN', at(N, 'hz'), -.070)); mi = N.new('ShaderNodeMix'); mi.data_type = 'RGBA'; L.new(M('MULTIPLY', ra_, .30), mi.inputs[0]); mi.inputs[6].default_value = (.84, .78, .64, 1); mi.inputs[7].default_value = (.22, .15, .09, 1); L.new(mi.outputs[2], next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    # ===== luz de las cuatro de la tarde
    for x in (-.9, .5): area((x, -2.9, 1.0), (0, -.4, .15), .34, 7, (1, .97, .9))
    area((-3.0, -3.6, 1.9), (0, -.2, -.1), 1.7, 135, (1, .87, .66)); area((3.1, -3.0, .5), (0, -.2, -.1), 1.8, 42, (1, .84, .62)); area((1.9, 1.2, 2.2), (0, 0, .1), 1., 60, (1, .90, .72)); area((-.5, 1.2, 3.6), (0, 3, 1), 1.4, 60, (1, .86, .6)); lc = area((3.2, -2.6, 1.6), (0, -.2, 0), 1.2, 0, (1, .92, .80)); lb = area((1.5, -2.4, -.3), (0, -.35, -.15), .7, 0, (1, .86, .72)); PO = dust(26, (-1, -1.2, -1), (1, 1.6, 1.4), .0045, (1, .88, .6), 1.1)
    EJ = [U(o) for o in h.ojo]
    def acorta(q):
        for a in (660, 930):
            for i, n, k in ((a, 190, .42), (a + 190, 80, .22)): w = q[i * 15:(i + n) * 15].reshape(n, 15, 3); r = w[:, :3].mean(1, keepdims=True); q[i * 15:(i + n) * 15] = (r + (w - r) * k).reshape(-1, 3)
    def aumenta(p, f):
        p = np.array(p, float)
        for c_ in EJ: d = p - c_; k = 1 + f * (1 - ss(np.hypot(d[:, 0], d[:, 2]), .45 * RL * E, 1.05 * RL * E)) * (d[:, 1] < .02 * E); p[:, 0] = c_[0] + d[:, 0] * k; p[:, 2] = c_[2] + d[:, 2] * k
        return p
    lee = lambda o: (lambda q: (o.data.vertices.foreach_get('co', q), q.reshape(-1, 3))[1])(np.empty(len(o.data.vertices) * 3, np.float32))

    def mover(t, u, toma):
        t2 = toma == 't2'; sube = float(ss(t, .12, .66)); baja = float(ss(t, .86, 1.16)); hs_ = sube * (1 - baja); pose = mezclar(claves[0], claves[1], hs_ * 2) if hs_ < .5 else mezclar(claves[1], claves[2], hs_ * 2 - 1)
        # la lengua: dos tirones hacia la garganta; la mandíbula NO se abre
        k1 = float(ss(t, 1.36, 1.60)) * (1 - .62 * float(ss(t, 1.70, 1.92))); k = max(k1, float(ss(t, 1.96, 2.24))) + .05 * math.sin(t * 30) * float(ss(t, 2.24, 2.34)); er = max(.75 * float(ss(t, 1.38, 1.56)) * (1 - .6 * float(ss(t, 1.75, 1.95))), float(ss(t, 1.96, 2.16)))
        tiem = math.sin(t * 47) * (.35 + .45 * er) + .25 * math.sin(t * 71); inf = float(ss(t, -.05, .42)) * (1 - .75 * float(ss(t, .95, 1.35))); ll = .35 + .65 * float(ss(t, .10, .80)); al = float(ss(t, .25, .65)); ge = {'mouth-compression': .75, 'linea': 1.0, 'mofletes': inf * (1 + .05 * math.sin(t * 25)), 'bigote': .45 * tiem + .75 * er, 'nose-left-dilatation': .5 * er, 'nose-right-dilatation': .5 * er}
        pa = math.exp(-((t - 1.18) / .05) ** 2)
        for l in ('left', 'right'): ge |= {f'eye-{l}-opened-up': (.55 * al + .5 * er) * (1 - pa), f'eye-{l}-closure': .95 * pa, f'eyebrows-{l}-up': .55 * al + .3 * er, f'eyebrows-{l}-inner-up': 1.0 * al}
        h.poner(pose, ge, mirada=(0, -9, .4) if not t2 else (-.6, -9, -1.5), mover=(0, .0, .0006 * math.sin(t * 40) * al)); fa = 0. if t2 else .34; co = aumenta(lee(piel), fa); setv(piel, co)
        q = lee(h.pelo); acorta(q); setv(h.pelo, aumenta(q, fa))
        for o in h.ojos: setv(o, aumenta(lee(o), fa))
        setv(canas, pv * (1 - er) + pe_ * er + np.repeat((co - co0)[raiz], 15, 0))
        for w, ii, s, go in LG:
            q = co[ii]; x0_, x1_ = (q[:, 0].max(), q[:, 0].min()) if s > 0 else (q[:, 0].min(), q[:, 0].max()); x_ = np.linspace(x0_, x1_, 44); n_ = (x_ - x0_) / (x1_ - x0_); w_ = (q[:, 0] - x0_) / (x1_ - x0_); p = np.c_[x_, np.polyval(np.polyfit(w_, q[:, 1], 3), n_), np.polyval(np.polyfit(w_, q[:, 2], 3), n_)] + V(0, -.0004, .0004) * E
            kk = np.linspace(0, 1, 44); r = (.0005 + .0021 * ll * (1 + .9 * kk ** 4)) * E * np.sin(np.pi * np.clip(kk, .03, .97)) ** .5; setv(w, tube(p + V(0, 0, .5) * r[:, None], r, 14)[0]); q = p[30]; rg = (.0008 + .0040 * ll) * E * (.55 if t2 else 1); go.location = q + V(0, -.25 * rg, -.55 * rg * ll); go.scale = (rg * .9, rg * .7, rg * (1 + .45 * ll))
        # la hoja va con las muñecas
        mu = (h.punto('wrist.L') + h.punto('wrist.R')) / 2; vib = V(.004 * math.sin(t * 60), 0, .004 * math.sin(t * 43)) * al; setv(hoja, hoja0 * E + V(0, mu[1] - (YP - .020) * E, mu[2] + .262 * E) + vib)
        # vidrio y lengua
        KV.outputs[0].default_value = .150 * float(ss(t, .90, 1.36)) if t2 else 0.
        for o in INT: o.hide_render = not t2
        setv(len_, U(lv + np.c_[0 * yv, k * (.0235 * wq + .004 * wd), k * (.0050 * wd + .0030 * wt)]) * V(1 + .0 * k, 1, 1)); lb.data.energy = 16. if t2 else 0.; lc.data.energy = 85. if t2 else 0.; hoja.hide_render = t2 and t > 1.2; drift(PO, t, (0, 0, .03), .02)
    a = math.radians(74); c0 = V(0, -.21, -.02); c1 = V(0, -.25, -.05); D1, D2 = 4.3, 3.55; pos = lambda c, d, dz: tuple(c + V(d * math.sin(a), -d * math.cos(a), dz))
    return mover, {'t1': vista((0, -4.45, -.02), (0, 0, -.165), (0, -4.38, -.02), (0, 0, -.160), foco=(0, -.5, 0), foco2=(0, -.5, 0), lente=50, f=1.2), 't2': vista(pos(c0, D1, -.02), tuple(c0), pos(c1, D2, -.02), tuple(c1), foco=(.0, -.40, -.1), foco2=(0, -.40, -.1), lente=85, f=1.6)}
