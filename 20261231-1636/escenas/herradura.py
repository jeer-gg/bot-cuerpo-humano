from lib import *
from humano import *
import humano
E = 27.   # la cabeza mide unas 6 unidades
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


def arcada(sg, h):
    """Dientes y hueso alveolar (sg=1 arriba, -1 abajo). Borde de mordida en z=-.60."""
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
    G = np.maximum(G, -(T + .003)); return iso(T, lo, h), iso(G, lo, h)


def maxilar(h):
    """Hueso de la cara sobre los dientes de arriba: de ahí cuelga todo por el borde superior del cuadro."""
    lo = V(-1.95, -2.75, -.45); P = grid(lo, V(1.95, .8, 1.3), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); F = ball(P, (0, -1.75, .22), (.86, .62, .52))
    F = smin(F, cadena(A, [(.70, -2.0, .20), (1.16, -1.90, .36), (1.46, -1.50, .46), (1.66, -1.0, .52), (1.66, -.60, .50), (1.50, -.28, .50)], [.20, .25, .19, .105, .10, .13], 20), .10); F = smin(F, ball(A, (1.2, .1, .7), (.6, .6, .5)), .2)
    F = np.maximum(F, -smin(ball(A, (.13, -2.62, .22), (.17, .48, .26)), ball(A, (0, -2.62, .48), (.14, .45, .24)), .08)); return iso(F, lo, h)


def mandibula(h):
    """Una sola pieza: cuerpo, ángulo, rama, cóndilo y coronoides."""
    lo = V(-1.75, -2.55, -1.80); P = grid(lo, V(1.75, -.15, .52), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); Q_ = A * np.array([1, 1, .52], np.float32); e = lambda p: (p[0], p[1], p[2] * .52)
    F = cadena(Q_, [e(p) for p in ((-.1, -2.22, -1.30), (.42, -2.10, -1.30), (.80, -1.62, -1.24), (1.10, -1.10, -1.14), (1.32, -.78, -1.02))], [.150, .150, .145, .140, .125], 18); F = smin(F, ball(A, (0, -2.24, -1.42), (.36, .17, .20)), .12)
    baj = [(1.36, -.50, -.98), (1.34, -.64, -1.02), (1.31, -.80, -1.00), (1.26, -.95, -.90), (1.20, -1.10, -.78)]; alt = [(1.48, -.47, .02), (1.46, -.62, -.16), (1.44, -.78, -.20), (1.42, -.93, -.05), (1.42, -1.02, .16)]
    for a, b, r1, r2 in zip(baj, alt, (.125, .10, .09, .09, .11), (.095, .07, .06, .065, .075)): F = smin(F, cone(A, a, b, r1, r2), .09)
    F = smin(F, cone(A, (1.42, -1.02, .10), (1.42, -1.05, .34), .085, .040), .05); F = smin(F, cone(A, (1.48, -.47, -.05), (1.49, -.45, .16), .085, .085), .05); F = smin(F, ball(A, (1.48, CO[1], CO[2] - .03), (.25, .125, .125)), .05)
    F = F + noise3(F.shape, .18 / h, 5) * .008; return iso(F, lo, h)


def velo(m):
    """Deja que un material se vuelva translúcido: devuelve el mando de opacidad."""
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); antes = out.inputs[0].links[0].from_socket
    o = N.new('ShaderNodeValue'); o.outputs[0].default_value = 1; x = N.new('ShaderNodeMixShader'); L.new(o.outputs[0], x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(antes, x.inputs[2]); L.new(x.outputs[0], out.inputs[0]); return o.outputs[0]


# contorno común: el hioides y la herradura de hierro comparten esta línea (abertura hacia +Y)
UU = curve([(-.56, 1.06, 0), (-.645, .74, 0), (-.61, .40, 0), (-.47, .135, 0), (-.24, .02, 0), (0, 0, 0), (.24, .02, 0), (.47, .135, 0), (.61, .40, 0), (.645, .74, 0), (.56, 1.06, 0)], 61)


def manchas(v): return .35 + .5 * np.sin(v[:, 0] * 17 + 3 * np.sin(v[:, 1] * 11)) * np.sin(v[:, 2] * 23 + 2 * np.sin(v[:, 0] * 9 + 1))


def hioides(h):
    """Un solo hueso: cuerpo en barra curva, dos astas mayores hacia atrás y dos menores, cortas, hacia arriba."""
    lo = V(-.95, -.28, -.35); P = grid(lo, V(.95, 1.32, .55), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); X, Y, Z = A[..., 0], A[..., 1], A[..., 2]; cu = UU[30:41]; F = None; k_ = np.array([1, 1.35, 1], np.float32)
    for a, b in zip(cu[:-1], cu[1:]): r = .165 - .05 * ss(a[0], .30, .5); q = cone(A * k_, a * k_, b * k_, r, r); F = q if F is None else smin(F, q, .03)
    F = smin(F, ball(A, (0, -.10, .02), (.30, .07, .055)), .06); F = smin(F, ball(A, (.20, -.03, -.10), (.13, .07, .05)), .05)
    a = (UU[38:] + np.c_[np.zeros((23, 2)), .10 * np.linspace(0, 1, 23) ** 1.5]) * [1, 1, .72]; B = A * np.array([1, 1, .72], np.float32); r = np.interp(np.linspace(0, 1, 23), [0, .15, .5, .85, 1], [.088, .072, .056, .052, .062]); G = None
    for i in range(22): q = cone(B, a[i], a[i + 1], r[i], r[i + 1]); G = q if G is None else smin(G, q, .02)
    G = smin(G, ball(A, (.56, 1.07, .10), (.085, .10, .09)), .04); F = smin(F, G, .035); F = smin(F, cone(A, (.475, .15, .06), (.50, .24, .36), .070, .030), .05)
    F = F + .012 * np.exp(-((X - .43 - .02 * np.sin(Z * 30)) / .012) ** 2) * (Y < .3) + noise3(F.shape, .05 / h, 2) * .0055
    v, f = iso(F, lo, h); g = np.exp(-((np.abs(v[:, 0]) - .43) / .02) ** 2) * (v[:, 1] < .3); k = np.clip(manchas(v), 0, 1); return v, f, V(.86, .79, .66) * (1 - .28 * g[:, None]) * (1 - .22 * k[:, None] * V(.6, 1, 1.5))


def herradura(S, h):
    """Herradura de hierro forjado: banda plana, ranura, ocho agujeros para clavos, talones y pestaña."""
    U_ = UU * S; lo = V(-1.65, -.55, -.22); P = grid(lo, V(1.65, 2.35, .30), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; XY = P[:, :, 0, :2].reshape(-1, 2); pts = curve(U_, 481); i = cKDTree(pts[:, :2]).query(XY)[1]
    T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; r = XY - pts[i, :2]; sg = r[:, 0] * T[i, 1] - r[:, 1] * T[i, 0]; d = np.linalg.norm(r, axis=1)   # sg + = lado de fuera
    n = X.shape; d, i, sg = (q.reshape(n[0], n[1], 1).astype(np.float32) for q in (d, i / 480, sg)); w = .215 - .045 * np.abs(2 * i - 1) ** 2; q1 = np.abs(d) - w + .03; q2 = np.abs(Z) - .085 + .03
    F = np.sqrt(np.maximum(q1, 0) ** 2 + np.maximum(q2, 0) ** 2) + np.minimum(np.maximum(q1, q2), 0) - .03; F = np.maximum(F, -np.maximum(np.maximum(np.abs(sg - .055) - .034, .040 - Z), np.abs(np.abs(i - .5) - .235) - .165))
    for k in (.105, .20, .29, .375):
        for s in (-1, 1): j = int(round((.5 + s * k) * 480)); e = T[j]; c = pts[j] + .055 * V(e[1], -e[0], 0); u = (X - c[0]) * e[0] + (Y - c[1]) * e[1]; w_ = (X - c[0]) * e[1] - (Y - c[1]) * e[0]; F = np.maximum(F, -np.maximum(np.abs(u) - .058, np.abs(w_) - .040))
    F = F + noise3(n, .06 / h, 9) * .003 + noise3(n, .16 / h, 4) * .005; v, f = iso(F, lo, h); i = cKDTree(pts[:, :2]).query(v[:, :2])[1]; r = v[:, :2] - pts[i, :2]; sg = r[:, 0] * T[i, 1] - r[:, 1] * T[i, 0]
    return v, f, np.exp(-((sg - .055) / .036) ** 4) * (np.abs(np.abs(i / 480 - .5) - .235) < .17) * (v[:, 2] < .072) * (v[:, 2] > -.078)   # sombra de la ranura y los agujeros


def tiroides(h):
    """Cartílago tiroides (escudo con muesca y astas) y cricoides (anillo de sello)."""
    lo = V(-.85, -.75, -1.05); P = grid(lo, V(.85, .60, .92), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); X, Y, Z = A[..., 0], A[..., 1], A[..., 2]; Yf = Y + .10 * ss(Z, -.35, .30) * np.exp(-(X / .3) ** 2) - .03
    a = V(0, -.50); d = V(.60, .28) - a; s = np.clip(((X - a[0]) * d[0] + (Yf - a[1]) * d[1]) / (d @ d), 0, 1); r = np.hypot(X - a[0] - s * d[0], Yf - a[1] - s * d[1] + .05 * np.sin(np.pi * s))
    top = .40 - .34 * np.exp(-(X / .12) ** 2) + .05 * np.sin(np.pi * s); bot = -.42 + .06 * np.sin(s * 6); F = np.maximum(np.maximum(r - .050, Z - top), bot - Z) * .8
    F = smin(F, cone(A, (.60, .28, .30), (.57, .34, .74), .055, .035), .05); F = smin(F, cone(A, (.58, .26, -.36), (.47, .22, -.64), .05, .04), .05); F = smin(F, cone(A, (.50, .02, .28), (.36, -.18, -.36), .035, .03), .06)
    q = np.hypot(X / .42, (Y + .02) / .42); al = .085 + .13 * ss(Y, -.2, .4); C = np.maximum(np.abs(q - 1) * .42 - .055, np.abs(Z + .66 - .10 * ss(Y, -.2, .4)) - al) * .8
    F = np.minimum(F, C) + noise3(X.shape, .07 / h, 8) * .005; return iso(F, lo, h)


def construir():
    reset(**R); s_ = bpy.context.scene; s_.cycles.transparent_max_bounces = 14; world((.72, 1, .84), .48)
    # --- fondo verde menta con reflejo de ventana y estrías anchas de vidrio
    nx, nz = 150, 170; x, z = np.meshgrid(np.linspace(-17, 17, nx), np.linspace(-24, 14, nz), indexing='ij'); q = np.exp(-(((x + 1.2) / 5) ** 2 + ((z + 3.2) / 6.5) ** 2))[..., None]; es = (.5 + .5 * np.sin(x * 2.3))[..., None]
    c = (V(.15, .44, .27) * (1 - q) + V(.33, .72, .46) * q) * (.93 + .09 * es); i, j = np.meshgrid(np.arange(nx - 1), np.arange(nz - 1), indexing='ij')
    fo = mesh('fondo', np.stack([x, np.full_like(x, 9.), z], -1).reshape(-1, 3), np.stack([i * nz + j, (i + 1) * nz + j, (i + 1) * nz + j + 1, i * nz + j + 1], -1).reshape(-1, 4), plano('fondo', (1, 1, 1), 1., 'Col'), attrs={'Col': c.reshape(-1, 3)}); fo.visible_diffuse = False; fo.visible_shadow = False
    # --- Vera de cristal, con el cuello alargado como una columna
    h = Humano(genero=0, edad=.2, tono='trigueno', pelo='recogido', ropa=(.17, .010, .028), centro='head', escala=E); D = humano._datos(); hz = h.cab[h.ic]
    for o in [o for o, _ in h.partes if o.name[:6] in ('diente', 'lengua', 'zapato', 'pantal')] + h.ojos + [h.pelo]: o.hide_render = True
    def alarga(p):   # desplazamiento según la posición en reposo: el cuello crece hacia abajo
        w = np.clip((-p[:, 2] - 1.95) / 1.55, 0, 1); w = .4 * w + .6 * w * w * (3 - 2 * w); d = np.zeros_like(p); d[:, 2] = -2.1 * w; d[:, 1] = -.24 * np.exp(-(p[:, 0] / .85) ** 2) * ss(-p[:, 2], 1.9, 2.4) * (1 - ss(-p[:, 2], 3.2, 4.2)) * (p[:, 1] < .4); return d
    piel, us = h.partes[0]; lab, cara = (D['m_' + q][us].astype(float) for q in ('labios', 'cara')); pc = (h.v0[us] - hz) * E; al_piel = alarga(pc)
    op = np.clip(.05 + .07 * cara + .60 * lab, 0, .9); ve = ss(-pc[:, 2], .9, 2.2)[:, None]; tin = V(.50, .30, .20) * (1 - ve) + V(.045, .24, .16) * ve; tin = tin * (1 - lab[:, None]) + V(.60, .10, .08) * lab[:, None]
    piel.data.materials[0] = mat_vidrio('piel_v', tinte=(.965, .99, .975), cuerpo='Vid', op='op', pot=1.7, fuerza=1.05, atras=.12, fuera='fuera'); piel.visible_shadow = False
    piel.data.attributes.new('op', 'FLOAT', 'POINT').data.foreach_set('value', op.astype(np.float32)); piel.data.attributes.new('Vid', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[tin, np.ones(len(tin))].astype(np.float32).ravel())
    des = [i for i in range(len(h.hue)) if h.hue.index('jaw') in _linaje(h.pad, i)]; wj = (h.w * np.isin(h.wi, des)).sum(1)[us][:, None]
    # blusa crema con solapas burdeos (borde pintado con la distancia a la V)
    cam_, B = next((o, b) for o, b in h.partes if o.name == 'camiseta'); pb = ((B @ h.v0) - hz) * E; al_cam = alarga(pb); dv = np.where(pb[:, 1] < .9, 1.62 + .46 * (pb[:, 2] + 3.2) - np.abs(pb[:, 0]), -3.).astype(np.float32); cam_.data.attributes.new('dv', 'FLOAT', 'POINT').data.foreach_set('value', dv)
    G = cam_.vertex_groups.new(name='g'); gr = np.round(.25 + .75 * ss(-dv, -.10, .10), 1)
    for w in np.unique(gr): G.add([int(i) for i in np.where(gr == w)[0]], float(w), 'REPLACE')
    cam_.modifiers['fuera'].vertex_group = 'g'; cam_.modifiers['fuera'].strength *= 1.5; cam_.modifiers['arrugas'].strength *= .35; m = cam_.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'dv'
    r = N.new('ShaderNodeValToRGB'); mr = nodo_mat(N, L, 'MULTIPLY_ADD', at.outputs['Fac'], .25); N[-1].inputs[2].default_value = .5; L.new(mr, r.inputs[0]); e = r.color_ramp.elements; u_ = lambda x: .5 + x * .25; e[0].position = u_(-.98); e[0].color = (.15, .008, .022, 1); e[1].position = u_(.05); e[1].color = (.80, .68, .48, 1)
    for x, c in ((-.95, (.04, .002, .006, 1)), (-.90, (.04, .002, .006, 1)), (-.87, (.24, .014, .036, 1)), (-.04, (.24, .014, .036, 1)), (-.01, (.05, .003, .01, 1))): q = e.new(u_(x)); q.color = c
    L.new(r.outputs[0], P_.inputs['Base Color'])
    cam_.data.attributes.new('atr', 'FLOAT', 'POINT').data.foreach_set('value', (1 - ss(pb[:, 1], .55, .75)).astype(np.float32)); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'atr'; vc = velo(m); L.new(at.outputs['Fac'], next(l.to_socket for l in L if l.from_socket == vc))   # la espalda de la blusa no se ve a través del cuello
    # --- porcelana: maxilar, dientes, mandíbula y columna
    po = dict(bump=((9, .10, 'n'), (60, .06, 'n')), rough=.50, coat=.12, sss=.12, sssr=(.10, .07, .05), rim=((.85, 1, .88), .14, 3)); mp = mat('porc2', (.70, .60, .48), **po); md = mat('diente', (.86, .81, .73), rough=.2, coat=.7, rim=((1, .95, .9), .15, 3)); mesh('maxilar', *maxilar(.05), mp)
    (tv, tf), (gv, gf) = arcada(1, .024); mesh('d1', tv, tf, md); mesh('a1', gv, gf, mp); mj = []
    (tv, tf), (gv, gf) = arcada(-1, .024); mj += [(mesh('d2', tv, tf, md), tv), (mesh('a2', gv, gf, mp), gv)]; v, f = mandibula(.028); mj.append((mesh('mandibula', v, f, mp), v))
    P = grid(V(-.8, -2.3, -1.3), V(.8, -.5, -.4), .03); v, f = iso(ball(P, (0, -1.42, -.86), (.62, .80, .27)) + .04 * np.exp(-(P[..., 0] / .06) ** 2), V(-.8, -2.3, -1.3), .03); mj.append((mesh('lengua', v, f, mat('len', (.46, .09, .065), rough=.4, coat=.3, bump=((40, .3, 'v'),))), v)); q = []
    for i in range(9):
        c = V(0, .92, -.75 - .78 * i); P = grid(c - .9, c + .9, .05); B_ = P.copy(); B_[..., 0] = np.abs(B_[..., 0]); F = smin(ball(B_, c, (.40, .32, .29)), cone(B_, c + V(.2, .20, 0), c + V(.68, .26, -.05), .15, .11), .1); q.append(iso(F, c - .9, .05))
    mv = mat('columna', (.17, .29, .20), rough=.6, rim=((.7, 1, .8), .12, 3)); mesh('vertebras', *join(q), mv); mesh('discos', *tube(np.c_[np.zeros(40), np.full(40, .94), np.linspace(-.5, -7.6, 40)], .27, 20), mat('discos', (.12, .30, .21), rough=.4, coat=.3))
    # --- hioides, laringe, tráquea
    v, f, c = hioides(.013 if not Q else .02); hio = mesh('hioides', v, f, mat('hueso', attr='Col', bump=((46, .16, 'n'), (130, .10, 'n')), rough=.42, coat=.30, sss=.10, sssr=(.10, .07, .05), rim=((1, .98, .90), .30, 2.6), emit=lambda N, L, co: (.24, (1, .94, .82))), attrs={'Col': c}); hio.rotation_mode = 'QUATERNION'
    mper = mat('perla', (.50, .62, .72), bump=((22, .10, 'n'),), rough=.22, coat=.8, sss=.10, sssr=(.05, .07, .09), rim=((.85, .95, 1), .35, 2.4)); v, f = tiroides(.022); lar = mesh('laringe', v, f, mper); a = np.linspace(-2.45, 2.45, 34); an_ = mesh('anillo', *tube(np.c_[.375 * np.sin(a), -.375 * np.cos(a), np.zeros(34)], .062, 12), mper); an_.location = (0, 0, -999); anis = [inst(an_.data, (0, 0, 0)) for _ in range(11)]
    tv, tf = tube(np.c_[np.zeros(30), np.zeros(30), np.linspace(0, -1, 30)], .335, 28); tra = mesh('traquea', tv, tf, mat('tubo', (.36, .13, .10), rough=.35, coat=.5, rim=((1, .7, .55), .2, 2.6)))
    aa = np.linspace(-1.9, 1.9, 40); mem = mesh('membrana', np.zeros((80, 3)), np.array([(k, k + 1, 41 + k, 40 + k) for k in range(39)]), mat_vidrio('mem', tinte=(.95, .97, .97), cuerpo='Col', op='op', pot=1.4, fuerza=.5, atras=1), attrs={'Col': np.tile([.45, .58, .64], (80, 1)), 'op': np.full(80, .30)}); mem.visible_shadow = False   # une el hueso con el escudo
    # --- cintas de goma
    NS, NC = 44, 20; sc = np.arange(NC) * 2 * np.pi / NC; s = np.linspace(0, 1, NS); est = 1 + .10 * np.cos(sc * 10)
    def goma(n):
        def e(N, L, co): a = N.new('ShaderNodeAttribute'); a.attribute_name = 'ten'; return nodo_mat(N, L, 'MULTIPLY', a.outputs['Fac'], .55), (1, .16, .08)
        m = mat(n, attr='Col', rough=.30, coat=.45, bump=((30, .10, 'n'),), rim=((1, .50, .36), .25, 2.6), emit=e); return m, velo(m)
    def cinta(pts, w, g, ten, nor=V(0, -1, 0)):   # ten 0 = floja y ondulada; 1 = tensa, recta y gruesa
        c = curve(pts, NS); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; b = np.cross(T, nor); b /= np.linalg.norm(b, axis=1)[:, None]; n = np.cross(b, T); fl = 1 - ten
        c = c + b * (.055 * fl * np.sin(s * 9.4) * np.sin(np.pi * s))[:, None] + n * (.06 * fl * np.sin(s * 6.3 + 1) * np.sin(np.pi * s))[:, None]; pr = .55 + .45 * np.sin(np.pi * np.clip(s, .04, .96)) ** .6
        pg = pr * (.12 + .88 * np.sin(np.pi * np.clip(s, .0, 1)) ** .5)   # los extremos acaban en lámina: tendón
        return (c[:, None] + b[:, None] * (np.cos(sc) * est)[None, :, None] * (w * pr * (.82 + .30 * ten))[:, None, None] + n[:, None] * (np.sin(sc) * est)[None, :, None] * (g * pg * (.65 + .65 * ten))[:, None, None]).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(NS - 1), np.arange(NC), indexing='ij'); f1 = np.stack([i * NC + j, i * NC + (j + 1) % NC, (i + 1) * NC + (j + 1) % NC, (i + 1) * NC + j], -1).reshape(-1, 4)
    def juego(nom, n):
        m, o_ = goma(nom); te = np.repeat(np.maximum(1 - ss(s, .02, .10), ss(s, .90, .98)), NC)[:, None]; g = np.random.default_rng(3); ray = np.tile(1 + .22 * np.cos(sc * 10), NS)[:, None]
        cb = np.concatenate([(V(.42, .078, .055) * g.uniform(.88, 1.12) * (1 - te) + V(.76, .50, .38) * te) * ray for _ in range(n)]); return mesh(nom, np.zeros((n * NS * NC, 3)), np.concatenate([f1 + b * NS * NC for b in range(n)]), m, attrs={'Col': cb, 'ten': np.zeros(len(cb))}), o_
    abajo, _o = juego('abajo', 8); arriba, op_arr = juego('arriba', 6)
    def J(p, k):
        th = math.radians(25) * k; q = p - CO; c_, s__ = math.cos(th), math.sin(th); return np.stack([q[..., 0], q[..., 1] * c_ - q[..., 2] * s__, q[..., 1] * s__ + q[..., 2] * c_], -1) + CO + V(0, -.42, -.12) * k
    # --- herradura de hierro y destellos del tintineo
    v, f, su = herradura(1.50, .016 if not Q else .024); g = np.clip(manchas(v * 1.3), 0, 1)[:, None]; mi = mat('hierro', attr='Col', bump=((9, .15, 'n'), (55, .12, 'n')), rough=.30, coat=.25, rim=((.80, .95, 1), .30, 3)); next(n for n in mi.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = .72
    her = mesh('herradura', v, f, mi, attrs={'Col': (V(.10, .115, .145) * (1 - .22 * g) + V(.22, .10, .05) * .22 * g) * (1 - .92 * su[:, None])}); her.rotation_mode = 'QUATERNION'; ra = []
    Tn = np.gradient(UU, axis=0); Tn /= np.linalg.norm(Tn, axis=1)[:, None]
    for k, n in enumerate(np.linspace(9, 51, 11).round().astype(int)): d = V(Tn[n, 1], -Tn[n, 0], 0); ra.append(tube(UU[n] * 1.5 + d * (np.linspace(0, 1, 6)[:, None] * (.18 if k % 2 else .30) + .25), [.003, .013, .017, .015, .009, .002], 8))
    des_ = mesh('destello', *join(ra), plano('destello', (1, .60, .06), 1.7)); des_.rotation_mode = 'QUATERNION'
    # --- luces
    area((-6, -11, 5), (0, 0, -3.5), 4, 1450, (1, .90, .76)); area((7, -6, -1), (0, 0, -3.6), 4, 620, (.74, 1, .86)); area((3, 6, 2), (0, 0, -3), 4, 900, (.80, 1, .92))
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.visible_glossy = False
    area((-6, -10, 3), (0, 0, -3.5), 1.6, 130, (1, .97, .9)); PO = dust(40, (-3.5, -4, -8), (3.5, 4, 0), .018, (1, .95, .72), 1.3); sil = silueta([(.10, -.50, .15, .11, 0)], (.55, .86, .66))
    vis = {'t1': vista((0, -10.6, -3.9), (0, 0, -3.25), (0, -9.3, -4.15), (0, 0, -3.46), foco=(0, -.6, -3.4), foco2=(0, -.6, -4.1), lente=50, f=1.6),
           't2': vista((-6.4, -10.4, -3.5), (0, -.5, -3.85), (1.6, -12.5, -2.2), (0, -.5, -4.0), foco=(0, -.7, -3.7), foco2=(0, -1.0, -4.0), lente=85, f=.17)}

    def mover(t, u, toma):
        ten = [float(ss(t, a, a + .22)) for a in (.02, .16, .32, .48)]; k = float(.24 * ss(t, .08, .38) + .28 * ss(t, .30, .66) + .48 * ss(t, .56, 1.22)); k += .05 * math.sin(max(0, t - 1.2) * 26) * math.exp(-max(0, t - 1.2) * 9)
        zh = -3.02 - 1.0 * k; ja = .82 + .18 * float(ss(t, .1, 1.1)); giro = math.radians(66) * float(ss(t, 1.40, 2.10)); ch = 2.42; tin_ = math.exp(-max(0, t - ch) * 6) * (t > ch); vib = math.radians(5.5) * math.sin((t - ch) * 55) * tin_
        q = Matrix.Rotation(giro + vib * .6, 3, 'X') @ Matrix.Rotation(vib, 3, 'Y'); M = np.array(q); pos = V(0, -.62, zh); eje = V(0, .10, 0); H = lambda p: M @ (V(*p) - eje) + pos + eje
        hio.rotation_quaternion = q.to_quaternion(); hio.location = pos + eje - M @ eje; zl = zh - .92; lar.location = (0, .02, zl); ta = zl - .82
        for n, o in enumerate(anis): o.location = (0, .02, ta - .06 - (8.0 + ta) * n / 11); o.scale = (1, 1, 1.35)
        setv(tra, tv * [1, 1, 8.0 + ta] + V(0, .02, ta + .10))
        up = np.array([H((.52 * math.sin(a), .52 - .52 * math.cos(a), -.10)) if abs(a) < 1.2 else H((.60 * np.sign(a), .33 + .85 * (abs(a) - 1.2), -.06)) for a in aa]); lo_ = np.c_[.56 * np.sin(np.clip(aa, -1.5, 1.5)), -.42 + .70 * (np.abs(aa) / 1.9) ** 1.3, zl + .37 - .30 * np.exp(-(aa / .28) ** 2)]; setv(mem, np.r_[up, lo_])
        cin, tn = [], []
        for sg in (-1, 1):   # infrahioideos: esternohioideo, omohioideo, tirohioideo y esternotiroideo
            m = V(sg, 1, 1); a, b, c, d = ten if sg < 0 else (ten[1], ten[0], ten[3], ten[2]); tn += [a, c, b, d]
            cin += [cinta([H((.31 * sg, -.03, -.13)), V(.50, -.60, zl + .1) * m, V(.52, -.62, (zl - 6.6) / 2) * m, V(.40, -.70, -6.9) * m], .135, .062, a), cinta([H((.47 * sg, .10, -.10)), V(.80, -.36, zl + .15) * m, V(.98, -.18, -5.55) * m, V(2.0, .30, -6.4) * m], .100, .058, c),
                    cinta([H((.60 * sg, .42, -.06)), V(.62, .02, zl + .52) * m, V(.45, -.02, zl + .02) * m], .110, .05, b, V(.6, -.8, 0) * m), cinta([V(.40, -.06, zl - .02) * m, V(.52, -.20, zl - .8) * m, V(.50, -.42, -6.9) * m], .085, .05, d, V(.6, -.8, 0) * m)]
        setv(abajo, np.concatenate(cin)); fl = [x * (1 - .55 * float(ss(t, 1.5, 2.0))) for x in tn]; abajo.data.attributes['ten'].data.foreach_set('value', np.repeat(np.array(fl, np.float32), NS * NC)); cin = []
        for sg in (-1, 1):   # suprahioideos: al mentón y a la base del cráneo; estos se estiran
            m = V(sg, 1, 1); cin += [cinta([J(V(.16, -2.05, -1.30) * m, ja), J(V(.20, -1.45, -1.62) * m, ja), H((.13 * sg, -.02, .13))], .105, .045, .75), cinta([J(V(.40, -2.02, -1.40) * m, ja), J(V(.50, -1.35, -1.75) * m, ja), H((.40 * sg, .06, .09))], .080, .045, .75), cinta([V(1.36, .30, -.60) * m, V(1.05, -.02, -1.9) * m, H((.52 * sg, .20, .16))], .075, .048, .75)]
        setv(arriba, np.concatenate(cin)); op_arr.default_value = 1 - .86 * float(ss(t, 1.45, 1.85))
        for o, v0 in mj: setv(o, J(v0, ja))
        h.poner({**POSES['de_pie'], 'jaw': (25 * ja, 0, 0)}, {}); co = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co); setv(piel, co.reshape(-1, 3) + al_piel + wj * V(0, -.42, -.12) * ja); co = np.empty(len(pb) * 3, np.float32); cam_.data.vertices.foreach_get('co', co); setv(cam_, co.reshape(-1, 3) + al_cam)
        # la herradura llega desde abajo a la derecha, girando, y abraza al hueso en su misma postura
        ll = float(ss(t, 1.62, ch)) ** 1.3; reb = .10 * tin_ * abs(math.sin((t - ch) * 13)); g2 = math.radians(66); Rh = Matrix.Rotation(g2 + (1 - ll) * .9, 3, 'X') @ Matrix.Rotation(-(1 - ll) * 2.6 - vib * .35, 3, 'Z'); fin = V(0, -1.35, -4.38); her.hide_render = t < 1.60
        her.rotation_quaternion = Rh.to_quaternion(); her.location = fin + V(3.6, -1.6, -2.0) * (1 - ll) + V(0, -.3, -.9) * reb
        kd = float(ss(t, ch - .02, ch + .07) * (1 - ss(t, ch + .22, ch + .42))); des_.hide_render = kd < .02; des_.rotation_quaternion = Matrix.Rotation(g2, 3, 'X').to_quaternion(); des_.location = fin + V(0, -.05, 0); des_.scale = (.94 + .06 * kd,) * 3
        vv = vis[toma]; pega(sil, vv[7], f=(vv[5] * (1 - u) + vv[6] * u) * (.70 if toma == 't1' else .93)); drift(PO, t)
    return mover, vis


def _linaje(pad, i):
    while i >= 0: yield i; i = pad[i]
