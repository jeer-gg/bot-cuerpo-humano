from lib import *
from humano import *
import humano
E = 27.
CO = V(0, -.44, .26)   # eje de los cóndilos


def vidrio(N, L, tinte, cuerpo, op=None, pot=1.8, fuerza=.8, atras=.25, fuera=None):
    """Vidrio soplado grueso: transparente en el centro, teñido y opaco en el canto, con reflejos."""
    M = lambda *x: nodo_mat(N, L, *x)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; p = M('POWER', lw.outputs['Facing'], pot)
    ge = N.new('ShaderNodeNewGeometry'); cara = M('SUBTRACT', 1, M('MULTIPLY', ge.outputs['Backfacing'], 1 - atras)); fac = M('MULTIPLY', p, fuerza)
    if op: a = N.new('ShaderNodeAttribute'); a.attribute_name = op; fac = M('ADD', fac, a.outputs['Fac'])
    fac = M('MINIMUM', M('MULTIPLY', fac, cara), .95); f2 = M('MULTIPLY', M('ADD', .03, M('MULTIPLY', p, .10)), cara)
    if fuera: a = N.new('ShaderNodeAttribute'); a.attribute_name = fuera; fac = M('MULTIPLY', fac, a.outputs['Fac']); f2 = M('MULTIPLY', f2, a.outputs['Fac'])
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tinte, 1)
    b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = .16; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .05; b.inputs['Emission Strength'].default_value = .30
    c = N.new('ShaderNodeAttribute'); c.attribute_name = cuerpo; L.new(c.outputs['Color'], b.inputs['Base Color']); L.new(c.outputs['Color'], b.inputs['Emission Color'])
    x = N.new('ShaderNodeMixShader'); L.new(fac, x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2])
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .10; gl.inputs[0].default_value = (1, .96, .92, 1); y = N.new('ShaderNodeMixShader'); L.new(f2, y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(gl.outputs[0], y.inputs[2]); return y.outputs[0]


def mat_vidrio(nombre, **k):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); L.new(vidrio(N, L, **k), out.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def plano(nombre, col, fuerza=1., attr=None):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fuerza
    if attr: a = N.new('ShaderNodeAttribute'); a.attribute_name = attr; L.new(a.outputs['Color'], e.inputs[0])
    L.new(e.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def silueta(luz, disco=(.95, .70, .48)):
    """Mini silueta de perfil, pegada a la cámara. luz = manchas (x,z,rx,rz,giro) encendidas."""
    pf = curve([(.10, .98), (-.22, .93), (-.42, .72), (-.47, .48), (-.50, .34), (-.66, .12), (-.53, .05), (-.55, -.06), (-.50, -.13), (-.53, -.22), (-.46, -.32), (-.44, -.44), (-.20, -.50), (-.12, -.62), (-.16, -.98), (.42, -.98), (.40, -.55), (.52, -.2), (.60, .25), (.72, .52), (.86, .62), (.84, .84), (.62, .86), (.40, .90), (.10, .98)], 120)[:-1] * .72
    a = np.linspace(0, 2 * np.pi, 72)[:-1]; ob = []; ci = np.c_[np.cos(a), np.sin(a)]
    for nom, p, z, m in (('aro', ci * 1.07, -.02, plano('s0', (.42, .13, .08))), ('disco', ci, 0, plano('s1', disco)), ('perfil', pf, .02, plano('s2', (.20, .045, .04)))): ob.append(mesh('sil_' + nom, np.c_[p, np.full(len(p), z)], [tuple(range(len(p)))], m, False))
    for x, z, rx, rz, gi in luz:
        G = np.array([[math.cos(gi), math.sin(gi)], [-math.sin(gi), math.cos(gi)]])
        for k, c, f, y in ((1.35, (.75, .12, .08), 1., .03), (1, (1, .55, .32), 2.2, .04)): ob.append(mesh('sil_luz', np.c_[(ci * [rx * k, rz * k]) @ G + [x, z], np.full(len(a), y)], [tuple(range(len(a)))], plano('s3', c, f), False))
    for o in ob:
        for q in ('diffuse', 'glossy', 'shadow', 'transmission'): setattr(o, 'visible_' + q, False)
    return ob


def pega(ob, lente, px=-.355, py=.405, tam=.062, f=2.2):
    c = bpy.context.scene.camera
    if not c: return
    alto = f * 36 / lente
    for o in ob: o.parent = c; o.matrix_parent_inverse.identity(); o.location = (px * alto * 9 / 16, py * alto, -f); o.scale = (tam * alto,) * 3; o.rotation_euler = (0, 0, 0)


_t = np.linspace(0, np.pi / 2, 300)
def arco(d, ax, ay, y0):
    s = 1 if d >= 0 else -1; x = ax * np.sin(_t); y = y0 + ay * (1 - np.cos(_t)); x = np.r_[x, ax + .02]; y = np.r_[y, y0 + ay + .8]; l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    q = abs(d); p = V(np.interp(q, l, x), np.interp(q, l, y)); e = V(np.interp(q + .02, l, x), np.interp(q + .02, l, y)) - p; e /= np.linalg.norm(e); return V(p[0] * s, p[1]), V(e[0], e[1] * s)


def arcada(sg, h, corte=False):
    """Dientes y encía (sg=1 arriba, -1 abajo). Borde de mordida en z=-.60. corte: solo la mitad del fondo (x<0)."""
    lo = V(-1.25, -2.80, -.86 if sg > 0 else -1.30); P = grid(lo, V(1.25, -.45, .10 if sg > 0 else -.46), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; T = np.full(X.shape, 2., np.float32); G = T.copy()
    an = (.23, .175, .20, .19, .185, .27, .26) if sg > 0 else (.155, .165, .19, .19, .19, .28, .27); kw = dict(ax=.86, ay=1.24, y0=-2.45) if sg > 0 else dict(ax=.82, ay=1.20, y0=-2.37)
    for lado in (1, -1):
        s = 0
        for k, w in enumerate(an):
            c, tg = arco(lado * (s + w / 2), **kw); s += w; base = -.60 + (.02 if sg < 0 else 0); al = (.33, .30, .345, .28, .27, .25, .24)[k]; q = [X - c[0], Y - c[1]]
            M_ = (np.abs(q[0]) < .34) & (np.abs(q[1]) < .34); lx = q[0][M_] * tg[0] + q[1][M_] * tg[1]; ly = -q[0][M_] * tg[1] + q[1][M_] * tg[0]; z = (Z[M_] - base) * sg
            f = np.clip(z / al, 0, 1.4); an_ = w * .5 * (.965 - .20 * ss(f, .45, 1.2)); gr = (.030 + .075 * f ** .8) if k < 3 else (.105 + .035 * np.sin(np.clip(f, 0, 1) * 2.4) + .02 * (k > 4)); z0 = 0.
            if k == 2: z0 = .055 * np.clip(np.abs(lx) / (w * .5), 0, 1) - .035
            if k > 2: z0 = .032 * (np.exp(-(lx / .035) ** 2) + .8 * np.exp(-(ly / .035) ** 2)) - .012
            r = .035; a_ = np.abs(lx) - an_ + r; b_ = np.abs(ly) - gr + min(r, .028); c_ = np.maximum(z0 - z, z - al - .05) + r
            T[M_] = np.minimum(T[M_], np.sqrt(np.maximum(a_, 0) ** 2 + np.maximum(b_, 0) ** 2 + np.maximum(c_, 0) ** 2) + np.minimum(np.maximum(np.maximum(a_, b_), c_), 0) - r)
            e = np.sqrt((lx * .62) ** 2 + (ly * .95) ** 2 + ((z - al - .125) * .8) ** 2) - (.140 if k < 3 else .180); G[M_] = smin(G[M_], e.astype(np.float32), .06)
    if corte: T = np.maximum(T, X); G = np.maximum(G, X)
    G = np.maximum(G, -(T + .003)); return iso(T, lo, h), iso(G, lo, h)


def mandibula(h):
    """Mitad del fondo de la mandíbula: cuerpo, ángulo, rama, cóndilo y coronoides."""
    lo = V(-1.75, -2.55, -1.80); P = grid(lo, V(.1, -.15, .52), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); Q_ = A * np.array([1, 1, .52], np.float32); e = lambda p: (p[0], p[1], p[2] * .52)
    F = cadena(Q_, [e(p) for p in ((-.1, -2.22, -1.30), (.42, -2.10, -1.30), (.80, -1.62, -1.24), (1.10, -1.10, -1.14), (1.32, -.78, -1.02))], [.150, .150, .145, .140, .125], 18); F = smin(F, ball(A, (0, -2.24, -1.42), (.36, .17, .20)), .12)
    baj = [(1.36, -.50, -.98), (1.34, -.64, -1.02), (1.31, -.80, -1.00), (1.26, -.95, -.90), (1.20, -1.10, -.78)]; alt = [(1.48, -.47, .02), (1.46, -.62, -.16), (1.44, -.78, -.20), (1.42, -.93, -.05), (1.42, -1.02, .16)]
    for a, b, r1, r2 in zip(baj, alt, (.125, .10, .09, .09, .11), (.095, .07, .06, .065, .075)): F = smin(F, cone(A, a, b, r1, r2), .09)
    F = smin(F, cone(A, (1.42, -1.02, .10), (1.42, -1.05, .34), .085, .040), .05); F = smin(F, cone(A, (1.48, -.47, -.05), (1.49, -.45, .16), .085, .085), .05); F = smin(F, ball(A, (1.48, CO[1], CO[2] - .03), (.25, .125, .125)), .05)
    return iso(np.maximum(F, P[..., 0]) + noise3(F.shape, .18 / h, 5) * .006, lo, h)


def tiroides(h):
    """Mitad del fondo de la laringe: escudo tiroides con astas y anillo cricoides (alto por detrás)."""
    lo = V(-.85, -.75, -1.05); P = grid(lo, V(.06, .60, .92), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); X, Y, Z = A[..., 0], A[..., 1], A[..., 2]; Yf = Y + .10 * ss(Z, -.35, .30) * np.exp(-(X / .3) ** 2) - .03
    a = V(0, -.50); d = V(.60, .28) - a; s = np.clip(((X - a[0]) * d[0] + (Yf - a[1]) * d[1]) / (d @ d), 0, 1); r = np.hypot(X - a[0] - s * d[0], Yf - a[1] - s * d[1] + .05 * np.sin(np.pi * s))
    top = .40 - .34 * np.exp(-(X / .12) ** 2) + .05 * np.sin(np.pi * s); bot = -.42 + .06 * np.sin(s * 6); F = np.maximum(np.maximum(r - .055, Z - top), bot - Z) * .8
    F = smin(F, cone(A, (.60, .28, .30), (.57, .34, .74), .055, .035), .05); F = smin(F, cone(A, (.58, .26, -.36), (.47, .22, -.64), .05, .04), .05)
    q = np.hypot(X / .42, (Y + .02) / .42); al = .085 + .15 * ss(Y, -.2, .4); C = np.maximum(np.abs(q - 1) * .42 - .060, np.abs(Z + .66 - .12 * ss(Y, -.2, .4)) - al) * .8
    return iso(np.maximum(np.minimum(F, C), P[..., 0]) + noise3(X.shape, .07 / h, 8) * .004, lo, h)


def tira(n, m, cierra=True):
    """Caras de una malla de n filas por m columnas; cierra = la última columna se une a la primera."""
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if cierra else m - 1), indexing='ij'); k = (j + 1) % m; return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


def espira(pts, r, col, m=48, vueltas=1.):
    """Tubo hueco con pared (fuera, borde y dentro). col(s largo, ángulo) -> color."""
    n = len(pts); p = np.r_[pts, pts[::-1]]; rr = np.r_[r, np.asarray(r)[::-1] * .86]; v, _ = tube(pts, 1., m); c = np.repeat(pts, m, 0); d = v - c; d2 = d.reshape(n, m, 3)[::-1].reshape(-1, 3)
    vv = np.r_[c + d * np.repeat(r, m)[:, None], np.repeat(pts[::-1], m, 0) + d2 * np.repeat(np.asarray(r)[::-1] * .86, m)[:, None]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    a = np.tile(np.arange(m) * 2 * np.pi / m, 2 * n); s = np.repeat(np.r_[l, l[::-1]], m); c = col(s, a); c = c * np.r_[np.ones(n * m), np.full(n * m, .45)][:, None]; f = tira(2 * n, m); cierre = np.stack([(2 * n - 1) * m + np.arange(m), (2 * n - 1) * m + (np.arange(m) + 1) % m, (np.arange(m) + 1) % m, np.arange(m)], -1); return vv, np.r_[f, cierre], c


def construir():
    reset(**R); s_ = bpy.context.scene; s_.cycles.transparent_max_bounces = 14; world((1, .82, .66), .50); PEACH, BRICK = V(.92, .40, .20), V(.47, .085, .058)
    n0 = lambda: set(bpy.data.objects)
    # ============ TOMA 1: maqueta del cuello cortada por la mitad, vista de perfil (la cara mira a la izquierda) ============
    ant = n0(); ny, nz = 140, 140; y, z = np.meshgrid(np.linspace(-16, 16, ny), np.linspace(-18, 14, nz), indexing='ij'); q = np.exp(-(((y - .4) / 4.6) ** 2 + ((z + 1.8) / 6.) ** 2))[..., None]; es = (.5 + .5 * np.sin(y * 2.2))[..., None]
    fo = mesh('fondo', np.stack([np.full_like(y, -8.), y, z], -1).reshape(-1, 3), tira(ny, nz, False), plano('fondo', (1, 1, 1), 1., 'Col'), attrs={'Col': ((V(.86, .33, .15) * (1 - q) + V(1.10, .60, .35) * q) * (.93 + .09 * es)).reshape(-1, 3)}); fo.visible_diffuse = False; fo.visible_shadow = False
    h = Humano(genero=0, edad=.2, tono='trigueno', pelo='recogido', ropa=(.17, .010, .028), centro='head', escala=E); D = humano._datos(); hz = h.cab[h.ic]; oculto = [o for o, _ in h.partes if o.name[:6] in ('diente', 'lengua', 'zapato', 'pantal')] + h.ojos + [h.pelo]
    def alarga(p): w = np.clip((-p[:, 2] - 1.95) / 1.55, 0, 1); w = .4 * w + .6 * w * w * (3 - 2 * w); d = np.zeros_like(p); d[:, 2] = -2.0 * w; d[:, 1] = -.40 * np.exp(-(p[:, 0] / .85) ** 2) * ss(-p[:, 2], 1.9, 2.4) * (1 - ss(-p[:, 2], 3.2, 4.4)) * (p[:, 1] < .4) + .22 * ss(p[:, 1], .8, 1.6) * ss(-p[:, 2], 1., 2.); d[:, 2] -= 1.7 * ss(np.abs(p[:, 0]), .9, 2.6) * ss(-p[:, 2], 2.2, 3.2); return d
    piel, us = h.partes[0]; lab, cara = (D['m_' + q][us].astype(float) for q in ('labios', 'cara')); pc = (h.v0[us] - hz) * E; al_piel = alarga(pc); op = np.clip(.035 + .06 * cara + .55 * lab, 0, .9); tin = V(.60, .20, .10) * (1 - lab[:, None]) + V(.62, .10, .08) * lab[:, None]
    piel.data.materials[0] = mat_vidrio('piel_v', tinte=(.985, .965, .945), cuerpo='Vid', op='op', pot=1.6, fuerza=1.0, atras=.10, fuera='fuera'); piel.visible_shadow = False
    piel.data.attributes.new('op', 'FLOAT', 'POINT').data.foreach_set('value', op.astype(np.float32)); piel.data.attributes.new('Vid', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[tin, np.ones(len(tin))].astype(np.float32).ravel())
    des = [i for i in range(len(h.hue)) if h.hue.index('jaw') in _linaje(h.pad, i)]; wj = (h.w * np.isin(h.wi, des)).sum(1)[us][:, None]; cam_, B = next((o, b) for o, b in h.partes if o.name == 'camiseta'); pb = ((B @ h.v0) - hz) * E; al_cam = alarga(pb)
    def J(p, k): th = math.radians(25) * k; q = p - CO; c_, s__ = math.cos(th), math.sin(th); return np.stack([q[..., 0], q[..., 1] * c_ - q[..., 2] * s__, q[..., 1] * s__ + q[..., 2] * c_], -1) + CO + V(0, -.42, -.12) * k
    po = dict(bump=((9, .10, 'n'), (60, .06, 'n')), rough=.50, coat=.12, sss=.12, sssr=(.10, .07, .05), rim=((1, .90, .80), .16, 3)); mp = mat('porc2', (.74, .62, .50), **po); md = mat('diente', (.86, .81, .73), rough=.2, coat=.7, rim=((1, .95, .9), .15, 3)); me_ = mat('encia', (.60, .16, .115), bump=((26, .15, 'v'),), rough=.28, coat=.7, rim=((1, .5, .4), .18, 3))
    (tv, tf), (gv, gf) = arcada(1, .024, True); mesh('d1', tv, tf, md); mesh('a1', gv, gf, me_); mj = []; (tv, tf), (gv, gf) = arcada(-1, .024, True); mj += [(mesh('d2', tv, tf, md), tv), (mesh('a2', gv, gf, me_), gv)]; v, f = mandibula(.028); mj.append((mesh('mandibula', v, f, mp), v))
    q = []
    for i in range(9):   # columna, detrás del tubo
        c = V(0, 1.30, -.30 - .66 * i); P = grid(c - .95, c + V(.95, 1.2, .95), .05); B_ = P.copy(); B_[..., 0] = np.abs(B_[..., 0]); F = smin(ball(B_, c, (.42, .36, .25)), cone(B_, c + V(.2, .25, 0), c + V(.60, .32, -.05), .13, .10), .1); F = smin(F, cone(B_, c + V(0, .3, 0), c + V(0, .95, -.18), .12, .08), .1); q.append(iso(F, c - .95, .05))
    mesh('vertebras', *join(q), mp); mesh('discos', *tube(np.c_[np.zeros(40), np.full(40, 1.32), np.linspace(-.2, -6, 40)], .30, 20), mat('discos', (.45, .22, .20), rough=.4, coat=.3))
    goma = mat('goma', attr='Col', rough=.34, coat=.45, bump=((26, .16, 'n'), (70, .08, 'n')), rim=((1, .55, .40), .22, 2.6))
    # paladar duro y velo con la úvula: tubos aplastados
    def lamina(pts, r, ancho, col, nom, mt): c = curve([(0, *p) for p in pts], 50); v, f = tube(c, np.interp(np.linspace(0, 1, 50), np.linspace(0, 1, len(r)), r), 24); v[:, 0] = v[:, 0] * ancho - .16 * (ancho > 2); return mesh(nom, v, f, mt, attrs={'Col': np.tile(col, (len(v), 1))})
    lamina([(-2.42, -.18), (-1.9, .02), (-1.2, .10), (-.62, .06)], [.13, .09, .075, .07], 4., V(.74, .62, .50), 'paladar', mp); lamina([(-.74, .06), (-.30, .02), (.02, -.20), (.12, -.52), (.08, -.78)], [.075, .12, .13, .085, .07], 2.2, V(.62, .17, .12), 'velo', goma)
    # --- pared de la faringe: canal en C, abierto por delante; anillos musculares por detrás y por los lados
    NR, NT = 230, 26; zz = np.linspace(.46, -6.2, NR); th = np.linspace(0, 2.15, NT); an_ = np.clip(np.sin((zz + .1) * 2 * np.pi / .34) * 1.6, -1, 1) * .5 + .5; an_ = an_ * ss(-zz, -.45, -.2); yb = .82 - .62 * ss(zz, -.15, .70) ** 1.2
    def ancho(zn, K, ze): r = .21 * (1 - ss(zn, .2, .6) * .4) + .04 * ss(zn, -.6, .1); g = .80 - .16 * ss(zn, -.5, .3); w = r * (1 - K) + g * K; return w * (1 - ss(-zn, -ze - .55, -ze)) + .035
    co = np.concatenate([(V(.88, .33, .15)[None] * (1 - an_[:, None]) + V(.44, .06, .04)[None] * an_[:, None])[:, None].repeat(NT, 1), (V(.66, .22, .13)[None] * (1 - an_[:, None]) + BRICK[None] * an_[:, None])[:, None].repeat(NT, 1)], 1).reshape(-1, 3)
    def lum(N, L, co): a = N.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; return .30, a.outputs['Color']
    pared = mesh('pared', np.zeros((NR * NT * 2, 3)), tira(NR, 2 * NT), mat('pared', attr='Col', rough=.32, coat=.5, bump=((24, .14, 'n'),), rim=((1, .6, .42), .22, 2.6), emit=lum), attrs={'Col': co})
    # --- lengua cortada: cuerpo blando con fibras en abanico
    LA = curve([(-1.98, -1.50), (-1.55, -1.12), (-.85, -.93), (-.10, -.90), (.40, -1.12), (.60, -1.60), (.60, -2.15), (.40, -2.52), (-.05, -2.62), (-.85, -2.38), (-1.45, -2.08), (-1.85, -1.78), (-1.98, -1.50)], 151)[:-1]
    LB = curve([(-2.02, -1.60), (-1.68, -1.34), (-1.15, -1.24), (-.62, -1.27), (-.22, -1.50), (-.08, -1.95), (-.10, -2.50), (-.30, -2.98), (-.75, -3.12), (-1.25, -2.68), (-1.62, -2.25), (-1.88, -1.86), (-2.02, -1.60)], 151)[:-1]
    ro = np.r_[0, np.linspace(.12, 1, 22)]; NL = 150; ff = tira(len(ro) + 2, NL); g = np.random.default_rng(5); fib = gaussian_filter(g.standard_normal(NL), 1.0, mode='wrap'); fib /= fib.std(); RO = np.repeat(np.r_[ro, 1, 1], NL); FI = np.tile(fib, len(ro) + 2); k = np.clip(.5 + .3 * FI, 0, 1) * (1 - ss(RO, .84, .94)); bor = ss(RO, .86, .96)[:, None]
    cl = (V(.56, .125, .085) * (1 - k[:, None]) + V(.38, .058, .042) * k[:, None]) * (1 - bor) + V(.74, .26, .18) * bor; len_ = mesh('lengua', np.zeros((len(RO), 3)), ff, goma, attrs={'Col': cl})
    # --- hioides, laringe, epiglotis, tráquea
    P = grid(V(-.75, -.25, -.25), V(.1, .95, .35), .02); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); F = cadena(A * np.array([1, 1.2, .8], np.float32), [(-.05, 0, 0), (.28, .05, 0), (.50, .25, 0), (.60, .55, .02), (.56, .95, .06)], [.13, .12, .075, .055, .055], 18); hio = mesh('hioides', *iso(np.maximum(F, P[..., 0]), V(-.75, -.25, -.25), .02), mat('hueso', (.88, .82, .70), bump=((40, .12, 'n'),), rough=.4, coat=.3, rim=((1, .98, .9), .3, 2.6), emit=lambda N, L, c: (.15, (1, .94, .82))))
    mper = mat('perla', (.52, .64, .74), bump=((22, .08, 'n'),), rough=.22, coat=.8, rim=((.85, .95, 1), .35, 2.4), emit=lambda N, L, c: (.08, (.7, .85, 1))); lar = mesh('laringe', *tiroides(.022), mper)
    a = np.linspace(np.pi * 1.0, np.pi * 1.0 + 2.45, 26); anl = mesh('anillo', *tube(np.c_[.37 * np.sin(a), .37 * np.cos(a), np.zeros(26)], .060, 12), mper); anl.location = (0, 0, -999); anis = [inst(anl.data, (0, 0, 0), sc=(1, 1, 1.35)) for _ in range(9)]
    a = np.linspace(np.pi, 2 * np.pi, 30); tv = np.array([(.33 * math.sin(b), .33 * math.cos(b), z) for z in np.linspace(0, -1, 20) for b in a]); tra = mesh('traquea', tv, tira(20, 30, False), mat('tubo', (.70, .26, .18), rough=.35, coat=.5, rim=((1, .7, .55), .2, 2.6)))
    s = np.linspace(0, 1, 34); ce = curve([(-.40, .02), (-.22, .36), (-.02, .72), (.10, 1.08)], 34); an_e = .05 + .27 * np.sin(np.pi * np.clip(s * .80 + .12, 0, 1)) ** 1.2; tn = np.gradient(ce, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; no = np.c_[-tn[:, 1], tn[:, 0]]; b = np.linspace(0, 2 * np.pi, 21)[:-1]
    ev = np.stack([np.stack([-an_e * (.5 - .5 * np.cos(q)) * 1.0, ce[:, 0] + no[:, 0] * .075 * np.sin(q) * ss(1.02 - s, 0, .12), ce[:, 1] + no[:, 1] * .075 * np.sin(q) * ss(1.02 - s, 0, .12)], -1) for q in b], 1).reshape(-1, 3); epi = mesh('epiglotis', ev, tira(34, 20), mat('epi', (.86, .56, .30), rough=.25, coat=.7, rim=((1, .85, .6), .35, 2.5), emit=lambda N, L, c: (.10, (1, .7, .4)))); ari = mesh('aritenoides', *ico(4), goma, attrs={'Col': np.tile([.66, .20, .14], (len(ico(4)[0]), 1))})
    # --- aire: columna perla que llena el hueco
    maire = mat('aire', (.86, .85, .84), rough=.12, coat=1, rim=((1, 1, 1), .8, 2.0), emit=lambda N, L, c: (.55, (1, .97, .93))); N, L = maire.node_tree.nodes, maire.node_tree.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); an = out.inputs[0].links[0].from_socket; lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .45; x = N.new('ShaderNodeMixShader'); L.new(nodo_mat(N, L, 'ADD', .10, nodo_mat(N, L, 'MULTIPLY', nodo_mat(N, L, 'POWER', lw.outputs['Facing'], 1.8), .72)), x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(an, x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    NA = 120; air = mesh('aire', np.zeros((NA * 28, 3)), tira(NA, 28), maire); NB = 50; bo = mesh('aireboca', np.zeros((NB * 24, 3)), tira(NB, 24), maire); air.visible_shadow = bo.visible_shadow = False; v, f = ico(3); pe = mesh('perlita', v, f, mat('perlita', (1, 1, 1), rough=.2, emit=lambda N, L, c: (1.5, (1, .98, .95)))); pe.location = (0, 0, -999); g = np.random.default_rng(9); PE = [(inst(pe.data, (0, 0, 0), sc=float(g.uniform(.018, .042))), g.random(), g.uniform(0, 6.28), g.uniform(.1, .8), i % 3 == 0) for i in range(60)]
    for p, t_, e_, c_ in (((8, -7, 5), 4, 1500, (1, .88, .74)), ((9, 6, -1), 5, 560, (1, .78, .62)), ((-4, 4, 6), 4, 700, (1, .85, .7)), ((7, -3, -7), 3, 260, (1, .70, .55))): area(p, (0, 0, -1.6), t_, e_, c_).visible_glossy = False
    area((10, -4, 4), (0, .3, -1.6), 1.6, 90, (1, .97, .93)); G1 = [o for o in n0() - ant if o not in oculto]
    for o in oculto: o.hide_render = True
    # ============ TOMA 2: el mismo corte, medido con una pajita y una manguera de aspiradora ============
    # pajita de rayas rojas y blancas (origen en su punta de abajo)
    def sp(s, a): k = ss(np.sin(s * 11 + a), -.16, .16)[:, None]; return V(.88, .84, .78) * k + V(.50, .010, .018) * (1 - k)
    v, f, c = espira(np.c_[np.zeros(300), np.zeros(300), np.linspace(0, 3.75, 300)], np.full(300, .108), sp, 48); paj = mesh('pajita', v, f, mat('pajita', attr='Col', rough=.3, coat=.5, rim=((1, .9, .8), .12, 3)), attrs={'Col': c}); paj.rotation_mode = 'XYZ'
    # manguera de aspiradora gris: boquilla rígida cortada en bisel, collar y tubo ondulado
    zm = np.linspace(0, 7.5, 1500); on = ss(zm, 1.24, 1.30); col_ = ss(zm, .98, 1.0) * (1 - ss(zm, 1.22, 1.24)); rm = (.285 + .055 * ss(zm, 0, .85)) * (1 - on) + .040 * col_ + on * (.318 + .062 * (.5 + .5 * np.sin(zm * 2 * np.pi / .19)) ** .7)
    def gris(s, a): o = ss(s, 1.24, 1.30)[:, None]; r = (.5 + .5 * np.sin(s * 2 * np.pi / .19))[:, None]; b = ((s > .99) & (s < 1.235))[:, None]; return (V(.045, .048, .055) * (1 - b) + V(.42, .025, .03) * b) * (1 - o) + V(.30, .32, .35) * (.22 + .9 * r) * o
    v, f, c = espira(np.c_[np.zeros(1500), np.zeros(1500), zm], rm, gris, 56); v[:, 2] -= .9 * v[:, 1] * np.exp(-np.clip(v[:, 2], 0, 9) / .28); man = mesh('manguera', v, f, mat('manguera', attr='Col', rough=.30, coat=.5, rim=((.9, .95, 1), .25, 2.6)), attrs={'Col': c})
    PO = dust(36, (-3.5, -3.5, -5), (3.5, 3.5, 4), .016, (1, .90, .72), 1.3); sil = silueta([(.06, -.24, .055, .17, -.1)], (.97, .62, .40))
    vis = {'t1': vista((13.6, -3.4, -1.3), (0, -.45, -1.55), (8.6, -1.9, -1.5), (0, .16, -1.95), lente=50, f=4), 't2': vista((10.4, -1.1, -1.0), (0, .18, -1.35), (8.7, -.7, -1.0), (0, .24, -1.35), foco=(0, .5, -1.3), lente=50, f=5)}

    def mover(t, u, toma):
        mide = toma == 't2'; q2 = t - 2.708; paj.hide_render = man.hide_render = not mide
        for o in [air, bo] + [p[0] for p in PE]: o.hide_render = mide
        def Kz(z):   # t1: se despega de arriba abajo, en tres pulsos con un pequeño rebote. t2: un solo ensanche rápido
            d = .42 * np.clip((.5 - z) / 4.2, 0, 1); k = 0
            if mide: q = q2 - .92 - .5 * d; return ss(q, 0, .36) + .07 * np.sin(np.pi * np.clip((q - .24) / .34, 0, 1))
            for a in (.18, .82, 1.46): q = t - a - d; k = k + ss(q, 0, .36) / 3 + .055 * np.sin(np.pi * np.clip((q - .22) / .34, 0, 1))
            return k
        def anatomia(yb, ancho):   # coloca pared, lengua, hioides, laringe y mandíbula según lo abierto que esté el tubo
            kl =float(Kz(np.array([-2.9]))[0]); yl, zl = .20 - .50 * kl, -3.50 - .52 * kl; ze = zl - .78; ja = .84 + .16 * kl; zw = zz; K = Kz(zw); W = ancho(zw, K, ze); fu = 1 - ss(-zw, -ze - .5, -ze + .1); Lx = (.50 * W + .12) * fu + .20 * (1 - fu); gr = .085 + .050 * an_; yc = yb - W / 2
            C_, S_ = np.cos(th), np.sin(th); inn = np.stack([-(Lx[:, None] - .035 * an_[:, None] * fu[:, None]) * S_, yc[:, None] + (W[:, None] / 2 - .02 * an_[:, None] * fu[:, None]) * C_, zw[:, None] + 0 * C_], -1); ou = np.stack([-(Lx + gr)[:, None] * S_, yc[:, None] + (W / 2 + gr)[:, None] * C_, zw[:, None] + 0 * C_], -1); setv(pared, np.concatenate([inn, ou[:, ::-1]], 1).reshape(-1, 3))
            kk = Kz(LA[:, 1])[:, None]; Lc = LA * (1 - kk) + LB * kk; c = V(-1.32, -1.80 - .20 * kl); caps = [np.c_[np.full(NL, .10 * (1 - r ** 5) + .012 * fib * math.sin(math.pi * r)), c + (Lc - c) * r] for r in ro]; setv(len_, np.concatenate(caps + [np.c_[np.full(NL, -.12), c + (Lc - c) * 1.02], np.c_[np.full(NL, -.75), c + (Lc - c) * .92]]))
            hio.location = (0, yl - .28, zl + .78); lar.location = (0, yl, zl); setv(epi, ev * [1.05, 1, 1] + V(.03, yl, zl)); ari.location = (-.10, yl + .36, zl + .02); ari.scale = (.14, .095, .23); ta = zl - .84
            for n, o in enumerate(anis): o.location = (0, yl, ta - .06 - n * (.245 - .03 * kl))
            setv(tra, tv * [1, 1, 3.] + V(0, yl, ta + .15))
            zs = np.array([.45, .1, -.5, -1.1, -1.7, zl + 1.22]); Ws = ancho(zs, Kz(zs), ze); ys = .82 - .62 * ss(zs, -.15, .70) ** 1.2 - Ws / 2; pa = np.r_[np.c_[ys, zs], [(yl + .20, zl + .66), (yl + .02, zl + .15), (yl, zl - .4), (yl, zl - 1.4), (yl, -6.2)]]; ra = np.r_[Ws * .5 - .035, [.10 + .10 * kl, .09 + .07 * kl, .13 + .09 * kl, .13 + .12 * kl, .13 + .12 * kl]]
            s0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pa, axis=0), axis=1))]; from_ = np.linspace(0, s0[-1], NA); from scipy.interpolate import PchipInterpolator as PI; ca_ = np.c_[np.zeros(NA), PI(s0, pa[:, 0])(from_), PI(s0, pa[:, 1])(from_)]; rad = PI(s0, ra)(from_) * ss(from_, -.03, .25) ** .5; v, _ = tube(ca_, rad, 28); setv(air, v)
            kb = float(Kz(np.array([-.6]))[0]); cb = curve([(0, -3.2, -1.0), (0, -2.2, -.98 - .05 * kb), (0, -1.2, -.52 - .18 * kb), (0, -.45, -.62 - .22 * kb), (0, .05 + .25 * (1 - kb), -.95 - .25 * kb), (0, .82 - Ws[3] / 2, -1.45)], NB); rb = np.interp(np.linspace(0, 1, NB), [0, .2, .45, .7, .85, 1], np.array([.05, .20, .19, .12, .08, .05]) * (.35 + .75 * kb)); v, _ = tube(cb, rb, 24); setv(bo, v)
            for o, f0, a, r, b in PE:
                q = (f0 + t * .55) % 1; cc, rr = (cb, rb) if b else (ca_, rad); i = q * (len(cc) - 1.01); j = int(i); p = cc[j] + (cc[j + 1] - cc[j]) * (i - j); R_ = rr[j] * r; o.location = (p[0] + .02 + R_ * abs(math.cos(a + t * 3)), p[1] + R_ * math.sin(a + t * 3), p[2])
            for o, v0 in mj: setv(o, J(v0, ja))
            h.poner({**POSES['de_pie'], 'jaw': (25 * ja, 0, 0)}, {}); co = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co); setv(piel, co.reshape(-1, 3) + al_piel + wj * V(0, -.42, -.12) * ja); co = np.empty(len(pb) * 3, np.float32); cam_.data.vertices.foreach_get('co', co); setv(cam_, co.reshape(-1, 3) + al_cam)
        if not mide: anatomia(yb, ancho)
        else:
            anatomia(np.full(NR, .82), lambda zn, K, ze: (.21 * (1 - K) + .80 * K) * (1 - ss(-zn, -ze - .55, -ze)) + .035); q = q2
            # la pajita baja justa, el hueco se abre, baila contra las paredes y cae fuera de la maqueta
            baja = float(ss(q, -.25, .42)); ba = float(ss(q, 1.0, 1.25)); cae = max(0, q - 1.55); w_ = q - 1.0; yj = .82 - .1225 - .29 * ba + .25 * ba * math.sin(w_ * 15) * math.exp(-w_ * .5 * ba)
            paj.location = (.02 + 1.6 * cae, yj, -2.35 + 3.2 * (1 - baja) + .05 * math.sin(max(0, q - .42) * 40) * math.exp(-max(0, q - .42) * 12) - 9 * cae ** 2 - .8 * cae); paj.rotation_euler = (.075 * ba * math.sin(w_ * 15 + 1.2) + .5 * cae, .25 * cae, .4 * w_ * ba); paj.hide_render = q > 2.3
            # la manguera entra desde arriba y encaja
            en = float(ss(q, 1.72, 2.34)); reb = math.exp(-max(0, q - 2.34) * 7) * math.sin(max(0, q - 2.34) * 26); man.location = (0, .82 - .4175, -2.30 + 4.6 * (1 - en) + .07 * reb); man.hide_render = q < 1.70
        vv = vis[toma]; pega(sil, vv[7], f=(vv[5] * (1 - u) + vv[6] * u) * .45); drift(PO, t)
    return mover, vis


def _linaje(pad, i):
    while i >= 0: yield i; i = pad[i]
