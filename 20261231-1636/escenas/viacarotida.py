from lib import *
from humano import *
import humano
E = 27.
CO = V(0, -.44, .26)   # eje de los cóndilos


# ---------- materiales
def at(N, n, s='Fac'): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs[s]
def nuevo(nombre):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); m.cycles.emission_sampling = 'NONE'; return m, N, L, N.new('ShaderNodeOutputMaterial')
def mat_cristal(nombre, col, op=0., attr=None, opa=None, tinte=(.97, .99, .98), pot=1.7, fuerza=.75, atras=.3, luz=.2, brillo=.05, fuera=None):
    """Vidrio soplado: transparente de frente, canto teñido y opaco."""
    m, N, L, o = nuevo(nombre); M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; p = M('POWER', lw.outputs['Facing'], pot)
    ge = N.new('ShaderNodeNewGeometry'); ca = M('SUBTRACT', 1, M('MULTIPLY', ge.outputs['Backfacing'], 1 - atras))
    if fuera: ca = M('MULTIPLY', ca, at(N, fuera))
    fac = M('MINIMUM', M('MULTIPLY', M('ADD', M('MULTIPLY', p, fuerza), at(N, opa) if opa else op), ca), .97)
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tinte, 1); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = .15; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .05; b.inputs['Emission Strength'].default_value = luz
    for q in ('Base Color', 'Emission Color'):
        if attr: L.new(at(N, attr, 'Color'), b.inputs[q])
        else: b.inputs[q].default_value = (*col, 1)
    x = N.new('ShaderNodeMixShader'); L.new(fac, x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2]); gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .09
    y = N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY', M('ADD', brillo, M('MULTIPLY', p, .10)), ca), y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(gl.outputs[0], y.inputs[2]); L.new(y.outputs[0], o.inputs[0]); return m
def plano(nombre, col, fuerza=1.):
    m, N, L, o = nuevo(nombre); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fuerza; L.new(e.outputs[0], o.inputs[0]); return m


def silueta(luz, disco):
    """Mini silueta de perfil, pegada a la cámara (la misma de todo el video)."""
    pf = curve([(.10, .98), (-.22, .93), (-.42, .72), (-.47, .48), (-.50, .34), (-.66, .12), (-.53, .05), (-.55, -.06), (-.50, -.13), (-.53, -.22), (-.46, -.32), (-.44, -.44), (-.20, -.50), (-.12, -.62), (-.16, -.98), (.42, -.98), (.40, -.55), (.52, -.2), (.60, .25), (.72, .52), (.86, .62), (.84, .84), (.62, .86), (.40, .90), (.10, .98)], 120)[:-1] * .72
    a = np.linspace(0, 2 * np.pi, 72)[:-1]; ob = []; ci = np.c_[np.cos(a), np.sin(a)]
    for nom, p, z, m in (('aro', ci * 1.07, -.02, plano('s0', (.42, .13, .08))), ('disco', ci, 0, plano('s1', disco)), ('perfil', pf, .02, plano('s2', (.20, .045, .04)))): ob.append(mesh('sil_' + nom, np.c_[p, np.full(len(p), z)], [tuple(range(len(p)))], m, False))
    for x, z, rx, rz in luz:
        for k, c, f, y in ((1.35, (.75, .12, .08), 1., .03), (1, (1, .55, .32), 2.2, .04)): ob.append(mesh('sil_luz', np.c_[ci * [rx * k, rz * k] + [x, z], np.full(len(a), y)], [tuple(range(len(a)))], plano('s3', c, f), False))
    for o in ob:
        for q in ('diffuse', 'glossy', 'shadow', 'transmission'): setattr(o, 'visible_' + q, False)
    return ob
def pega(ob, lente, px=-.355, py=.405, tam=.062, f=2.2):
    c = bpy.context.scene.camera
    if not c: return
    alto = f * 36 / lente
    for o in ob: o.parent = c; o.matrix_parent_inverse.identity(); o.location = (px * alto * 9 / 16, py * alto, -f); o.scale = (tam * alto,) * 3; o.rotation_euler = (0, 0, 0)


# ---------- hueso y cartílago
_t = np.linspace(0, np.pi / 2, 300)
def arco(d, ax, ay, y0):
    s = 1 if d >= 0 else -1; x = ax * np.sin(_t); y = y0 + ay * (1 - np.cos(_t)); x = np.r_[x, ax + .02]; y = np.r_[y, y0 + ay + .8]; l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    q = abs(d); p = V(np.interp(q, l, x), np.interp(q, l, y)); e = V(np.interp(q + .02, l, x), np.interp(q + .02, l, y)) - p; e /= np.linalg.norm(e); return V(p[0] * s, p[1]), V(e[0], e[1] * s)
def arcada(sg, h):
    """Dientes y encía (sg=1 arriba, -1 abajo). Borde de mordida en z=-.60."""
    lo = V(-1.25, -2.80, -.86 if sg > 0 else -1.30); P = grid(lo, V(1.25, -.45, .10 if sg > 0 else -.46), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; T = np.full(X.shape, 2., np.float32); G = T.copy()
    an = (.23, .175, .20, .19, .185, .27, .26) if sg > 0 else (.155, .165, .19, .19, .19, .28, .27); kw = dict(ax=.86, ay=1.24, y0=-2.45) if sg > 0 else dict(ax=.82, ay=1.20, y0=-2.37)
    for lado in (1, -1):
        s = 0
        for k, w in enumerate(an):
            c, tg = arco(lado * (s + w / 2), **kw); s += w; base = -.60 + (.02 if sg < 0 else 0); al = (.33, .30, .345, .28, .27, .25, .24)[k]; q = [X - c[0], Y - c[1]]
            M_ = (np.abs(q[0]) < .34) & (np.abs(q[1]) < .34); lx = q[0][M_] * tg[0] + q[1][M_] * tg[1]; ly = -q[0][M_] * tg[1] + q[1][M_] * tg[0]; z = (Z[M_] - base) * sg
            f = np.clip(z / al, 0, 1.4); an_ = w * .5 * (.965 - .20 * ss(f, .45, 1.2)); gr = (.030 + .075 * f ** .8) if k < 3 else (.105 + .035 * np.sin(np.clip(f, 0, 1) * 2.4) + .02 * (k > 4)); r = .035
            a_ = np.abs(lx) - an_ + r; b_ = np.abs(ly) - gr + min(r, .028); c_ = np.maximum(-z, z - al - .05) + r
            T[M_] = np.minimum(T[M_], np.sqrt(np.maximum(a_, 0) ** 2 + np.maximum(b_, 0) ** 2 + np.maximum(c_, 0) ** 2) + np.minimum(np.maximum(np.maximum(a_, b_), c_), 0) - r)
            e = np.sqrt((lx * .62) ** 2 + (ly * .95) ** 2 + ((z - al - .125) * .8) ** 2) - (.140 if k < 3 else .180); G[M_] = smin(G[M_], e.astype(np.float32), .06)
    G = np.maximum(G, -(T + .003)); return iso(T, lo, h), iso(G, lo, h)
def mandibula(h):
    lo = V(-1.75, -2.55, -1.80); P = grid(lo, V(1.75, -.15, .52), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); Q_ = A * np.array([1, 1, .52], np.float32); e = lambda p: (p[0], p[1], p[2] * .52)
    F = cadena(Q_, [e(p) for p in ((-.1, -2.22, -1.30), (.42, -2.10, -1.30), (.80, -1.62, -1.24), (1.10, -1.10, -1.14), (1.32, -.78, -1.02))], [.150, .150, .145, .140, .125], 18); F = smin(F, ball(A, (0, -2.24, -1.42), (.36, .17, .20)), .12)
    baj = [(1.36, -.50, -.98), (1.34, -.64, -1.02), (1.31, -.80, -1.00), (1.26, -.95, -.90), (1.20, -1.10, -.78)]; alt = [(1.48, -.47, .02), (1.46, -.62, -.16), (1.44, -.78, -.20), (1.42, -.93, -.05), (1.42, -1.02, .16)]
    for a, b, r1, r2 in zip(baj, alt, (.125, .10, .09, .09, .11), (.095, .07, .06, .065, .075)): F = smin(F, cone(A, a, b, r1, r2), .09)
    F = smin(F, cone(A, (1.42, -1.02, .10), (1.42, -1.05, .34), .085, .040), .05); F = smin(F, cone(A, (1.48, -.47, -.05), (1.49, -.45, .16), .085, .085), .05); return iso(F + noise3(F.shape, .18 / h, 5) * .007, lo, h)
def tiroides(h):
    """Escudo tiroides con muesca y astas, y anillo cricoides."""
    lo = V(-.85, -.75, -1.05); P = grid(lo, V(.85, .60, .92), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); X, Y, Z = A[..., 0], A[..., 1], A[..., 2]; Yf = Y + .10 * ss(Z, -.35, .30) * np.exp(-(X / .3) ** 2) - .03
    a = V(0, -.50); d = V(.60, .28) - a; s = np.clip(((X - a[0]) * d[0] + (Yf - a[1]) * d[1]) / (d @ d), 0, 1); r = np.hypot(X - a[0] - s * d[0], Yf - a[1] - s * d[1] + .05 * np.sin(np.pi * s))
    top = .40 - .34 * np.exp(-(X / .12) ** 2) + .05 * np.sin(np.pi * s); bot = -.42 + .06 * np.sin(s * 6); F = np.maximum(np.maximum(r - .050, Z - top), bot - Z) * .8
    F = smin(F, cone(A, (.60, .28, .30), (.57, .34, .74), .055, .035), .05); F = smin(F, cone(A, (.58, .26, -.36), (.47, .22, -.64), .05, .04), .05); F = smin(F, cone(A, (.50, .02, .28), (.36, -.18, -.36), .035, .03), .06)
    q = np.hypot(X / .42, (Y + .02) / .42); al = .085 + .13 * ss(Y, -.2, .4); C = np.maximum(np.abs(q - 1) * .42 - .055, np.abs(Z + .66 - .10 * ss(Y, -.2, .4)) - al) * .8
    return iso(np.minimum(F, C) + noise3(X.shape, .07 / h, 8) * .005, lo, h)


# ---------- cerebro
CB = V(0, -.05, 1.75)
def cerebro(h):
    """Dos hemisferios, lóbulos temporales, cerebelo y tronco. Devuelve malla, zona de surco y la base lisa para apoyar arterias."""
    lo = V(-1.95, -2.45, -.55); P = grid(lo, V(1.95, 2.35, 3.60), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; A = P.copy(); A[..., 0] = np.abs(X); ax = A[..., 0]
    B = ball(A, (.62, -.05, 2.0), (.98, 2.10, 1.42)); B = -smin(-B, Z - 1.18, .22); te = ball(A, (.98, -.28, 1.12), (.56, 1.12, .50)); B = smin(B, te, .07); lisa = smin(B, .10 - ax, .02) * 0 + B
    B = np.maximum(B, .035 + .02 * np.sin(Y * 9) * 0 - ax * 1.0)             # la fisura que separa los hemisferios
    # el ruido de los pliegues se lee al pie de la normal: así las paredes de los surcos bajan rectas
    g = np.stack(np.gradient(lisa, h), -1); g /= np.linalg.norm(g, axis=-1, keepdims=True) + 1e-6; pie = P - g * (lisa + .02)[..., None]; n0 = banda(lisa.shape, .098, h, 5)
    n = map_coordinates(n0, ((pie - lo) / h).reshape(-1, 3).T, order=1, mode='nearest').reshape(lisa.shape); su = np.exp(-(n / .23) ** 2); F = B + .125 * su - .012
    si = np.exp(-((Z - (1.42 + .30 * (Y + .9) * .9)) / .05) ** 2) * ss(ax, 1.0, 1.2) * ss(-Y, -.75, -.4); F = F + .13 * si            # cisura de Silvio
    ce = ball(A, (.50, 1.22, .72), (.74, .64, .50)) + .022 * np.abs(np.sin(Z * 21 + Y * 5)); st = cadena(P, [(0, .15, 1.2), (0, .28, .75), (0, .45, .25), (0, .62, -.5)], [.30, .36, .23, .17], 14)
    G = np.minimum(F, smin(ce, st, .05)); v, f = iso(G, lo, h); cor = samp(F, v, lo, h) < samp(np.minimum(ce, st), v, lo, h); s = np.maximum(samp(su, v, lo, h), samp(si, v, lo, h)) * cor; return v, f, np.clip(s, 0, 1), cor, lisa, lo


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 20
    # --- fondo: verde menta (cuello) que se funde en azul empolvado (cabeza), según la altura en pantalla
    world((.74, .95, .90), .50); T = sc.world.node_tree; N, L = T.nodes, T.links; bg = next(n for n in N if n.type == 'BACKGROUND'); M = lambda *x: nodo_mat(N, L, *x); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sp.inputs[0])
    sube = N.new('ShaderNodeValue'); r = N.new('ShaderNodeValToRGB'); L.new(M('ADD', sp.outputs[1], sube.outputs[0]), r.inputs[0]); e = r.color_ramp.elements; e[0].position = .22; e[0].color = (.17, .47, .30, 1); e[1].position = .78; e[1].color = (.24, .40, .66, 1); q = e.new(.5); q.color = (.22, .46, .47, 1)
    d = M('SQRT', M('ADD', M('POWER', M('SUBTRACT', sp.outputs[0], .5), 2), M('MULTIPLY', M('POWER', M('SUBTRACT', sp.outputs[1], .62), 2), 1.2))); luz_ = M('ADD', .82, M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', d, .36), 2), -1)), .85))
    b2 = N.new('ShaderNodeBackground'); L.new(r.outputs[0], b2.inputs[0]); L.new(luz_, b2.inputs[1]); lp = N.new('ShaderNodeLightPath'); x = N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], x.inputs[0]); L.new(bg.outputs[0], x.inputs[1]); L.new(b2.outputs[0], x.inputs[2]); L.new(x.outputs[0], next(n for n in N if n.type == 'OUTPUT_WORLD').inputs[0])
    # --- Vera de cristal, bostezando
    h = Humano(genero=0, edad=.2, tono='trigueno', pelo='recogido', color_pelo=(.040, .018, .009), ropa=(.17, .010, .028), centro='head', escala=E); D = humano._datos(); hz = h.cab[h.ic]
    for o in [o for o, _ in h.partes if o.name[:6] in ('diente', 'lengua', 'zapato', 'pantal')] + h.ojos: o.hide_render = True
    def alarga(p): w = np.clip((-p[:, 2] - 1.95) / 1.55, 0, 1); w = .4 * w + .6 * w * w * (3 - 2 * w); d = np.zeros_like(p); d[:, 2] = -1.5 * w; d[:, 1] = -.20 * np.exp(-(p[:, 0] / .85) ** 2) * ss(-p[:, 2], 1.9, 2.4) * (1 - ss(-p[:, 2], 3.2, 4.2)) * (p[:, 1] < .4); return d
    piel, us = h.partes[0]; lab, cara, par = (D['m_' + q][us].astype(float) for q in ('labios', 'cara', 'parpados')); pc = (h.v0[us] - hz) * E; al_piel = alarga(pc)
    op = np.clip(.05 + .24 * cara * (1 - .55 * ss(pc[:, 2], 1.3, 2.0)) + .50 * lab + .25 * par, 0, .9); ve = ss(pc[:, 2], -2.6, .4)[:, None]; tin = V(.045, .24, .16) * (1 - ve) + (V(.13, .17, .42) * (1 - cara[:, None]) + V(.36, .27, .42) * cara[:, None]) * ve; tin = tin * (1 - lab[:, None]) + V(.55, .10, .10) * lab[:, None]
    piel.data.materials[0] = mat_cristal('piel_v', None, attr='Vid', opa='op', tinte=(.975, .985, .99), pot=1.7, fuerza=.95, atras=.10, luz=.32, fuera='fuera'); piel.visible_shadow = False
    piel.data.attributes.new('op', 'FLOAT', 'POINT').data.foreach_set('value', op.astype(np.float32)); piel.data.attributes.new('Vid', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[tin, np.ones(len(tin))].astype(np.float32).ravel())
    fv = piel.data.attributes['fuera']; fu0 = np.empty(len(us), np.float32); fv.data.foreach_get('value', fu0); cue = ss(-pc[:, 2], 1.3, 2.0) * ss(pc[:, 1], -2.0, -1.4)
    des = [i for i in range(len(h.hue)) if h.hue.index('jaw') in _linaje(h.pad, i)]; wj = (h.w * np.isin(h.wi, des)).sum(1)[us][:, None]
    # del pelo solo quedan cejas y pestañas (la cabeza es de cristal); el moño, de vidrio castaño
    nv = (660 + 540) * 15; po = h.pelo.data; fa = np.array([p.vertices[:] for p in po.polygons if p.vertices[0] < nv]); vh = h.vpelo[:nv]; ceja = mesh('cejas', vh, fa, mat('ceja', (.030, .012, .010), rough=.4)); h.pelo.hide_render = True
    vi, fi = ico(5); mo = V(0, 2.18, .55); an = np.arctan2(vi[:, 0], vi[:, 2]); w = .03 * np.sin(an * 3 + 14 * np.hypot(vi[:, 0], vi[:, 2])); mono = mesh('mono', vi * (1 + w)[:, None] * [.92, .62, .92] + mo, fi, mat_cristal('mono', (.16, .055, .03), op=.30, pot=1.2, fuerza=.6, atras=.2, luz=.25)); mono.visible_shadow = False
    # chaqueta burdeos y blusa crema
    cam_, B = next((o, b) for o, b in h.partes if o.name == 'camiseta'); pb = ((B @ h.v0) - hz) * E; al_cam = alarga(pb); dv = np.where(pb[:, 1] < .9, 1.62 + .46 * (pb[:, 2] + 3.2) - np.abs(pb[:, 0]), -3.).astype(np.float32); cam_.data.attributes.new('dv', 'FLOAT', 'POINT').data.foreach_set('value', dv)
    cam_.modifiers['arrugas'].strength *= .35; m = cam_.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); r = N.new('ShaderNodeValToRGB'); L.new(nodo_mat(N, L, 'ADD', nodo_mat(N, L, 'MULTIPLY', at(N, 'dv'), .25), .5), r.inputs[0]); e = r.color_ramp.elements; u_ = lambda x: .5 + x * .25
    e[0].position = u_(-.98); e[0].color = (.15, .008, .022, 1); e[1].position = u_(.05); e[1].color = (.80, .68, .48, 1)
    for x, c in ((-.95, (.04, .002, .006, 1)), (-.90, (.04, .002, .006, 1)), (-.87, (.24, .014, .036, 1)), (-.04, (.24, .014, .036, 1)), (-.01, (.05, .003, .01, 1))): q = e.new(u_(x)); q.color = c
    L.new(r.outputs[0], P_.inputs['Base Color']); cam_.modifiers.remove(cam_.modifiers['tela']); out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); an = out.inputs[0].links[0].from_socket; x = N.new('ShaderNodeMixShader'); L.new(N.new('ShaderNodeNewGeometry').outputs['Backfacing'], x.inputs[0]); L.new(an, x.inputs[1]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0])   # el forro no se ve a través del cuello
    # --- porcelana y cartílago
    po = dict(bump=((9, .10, 'n'), (60, .06, 'n')), rough=.50, coat=.12, rim=((.85, .95, 1), .14, 3)); mp = mat('porc2', (.70, .61, .50), **po); md = mat('diente', (.86, .81, .73), rough=.2, coat=.7, rim=((1, .95, .9), .15, 3)); mj = []
    (tv, tf), (gv, gf) = arcada(1, .030); mesh('d1', tv, tf, md); mesh('a1', gv, gf, mp); (tv, tf), (gv, gf) = arcada(-1, .030); mj += [(mesh('d2', tv, tf, md), tv), (mesh('a2', gv, gf, mp), gv)]; v, f = mandibula(.032); mj.append((mesh('mandibula', v, f, mp), v))
    q = []
    for i in range(9):
        c = V(0, .98, -.35 - .74 * i); P = grid(c - .9, c + .9, .055); B_ = P.copy(); B_[..., 0] = np.abs(B_[..., 0]); q.append(iso(smin(ball(B_, c, (.38, .30, .27)), cone(B_, c + V(.2, .20, 0), c + V(.62, .28, -.05), .13, .10), .1), c - .9, .055))
    mesh('vertebras', *join(q), mat('columna', (.22, .33, .27), rough=.6, rim=((.7, 1, .85), .12, 3))); mesh('discos', *tube(np.c_[np.zeros(40), np.full(40, 1.0), np.linspace(-.1, -7.2, 40)], .26, 20), mat('discos', (.15, .30, .24), rough=.4))
    KL, ZL = .88, -3.42; mper = mat('perla', (.30, .44, .54), bump=((22, .10, 'n'),), rough=.22, coat=.8, rim=((.85, .95, 1), .35, 2.4)); v, f = tiroides(.024); mesh('laringe', v * KL + [0, .02, ZL], f, mper)
    a = np.linspace(-2.45, 2.45, 34); ani = mesh('anillo', *tube(np.c_[.265 * np.sin(a), -.265 * np.cos(a), np.zeros(34)], .042, 12), mper); ani.location = (0, 0, -999)   # tráquea: 18 mm de ancho, casi tres veces una carótida
    for i in range(18): inst(ani.data, (0, .02, ZL - .80 - .165 * i), sc=(1, 1, 1.25))
    mesh('traquea', *tube(np.c_[np.zeros(30), np.full(30, .02), np.linspace(ZL - .68, -7.4, 30)], .235, 28), mat('tubo', (.42, .17, .13), rough=.35, coat=.5, rim=((1, .7, .55), .2, 2.6)))
    a = np.linspace(-2.2, 2.2, 40); uu = np.c_[.52 * np.sin(a), .30 - .50 * np.cos(a * .72), .04 * np.abs(a)]; mesh('hioides', *tube(uu + [0, 0, ZL + .72], .052 + .035 * np.exp(-(a / .8) ** 2), 14), mp)
    # --- cerebro lechoso
    hb = .036 if not Q else .055; v, f, su, cor, lisa, lo = cerebro(hb); bv = v
    def brilla(N, L, co):
        c = at(N, 'calor'); r = N.new('ShaderNodeValToRGB'); L.new(c, r.inputs[0]); e = r.color_ramp.elements; e[0].position = .05; e[0].color = (.36, .46, .80, 1); e[1].position = .95; e[1].color = (1., .19, .0, 1); q = e.new(.45); q.color = (.80, .40, .28, 1)
        P = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); mz = N.new('ShaderNodeMix'); mz.data_type = 'RGBA'; mz.blend_type = 'MULTIPLY'; L.new(c, mz.inputs[0]); L.new(P.inputs['Base Color'].links[0].from_socket, mz.inputs[6]); mz.inputs[7].default_value = (1., .46, .04, 1); L.new(mz.outputs[2], P.inputs['Base Color'])   # caliente = ámbar; fresco = leche
        M = lambda *x: nodo_mat(N, L, *x); return M('MULTIPLY', M('ADD', .10, M('MULTIPLY', M('POWER', c, 1.5), .85)), M('SUBTRACT', 1, M('MULTIPLY', at(N, 'surco'), .75))), r.outputs[0]
    k = su[:, None]; col = V(.52, .42, .42) * (1 - k) + V(.15, .035, .06) * k; ce = mesh('cerebro', v, f, mat('cerebro', attr='Col', bump=((26, .12, 'n'),), rough=.34, coat=.45, rim=((.55, .28, 1), .38, 3.2), emit=brilla), attrs={'Col': col, 'calor': np.ones(len(v)), 'surco': su})
    # el líquido lila: una funda de vidrio alrededor del cerebro, que sigue bajando por el centro de la columna
    hf = hb * 2; Fl = lisa[::2, ::2, ::2]; Pl = grid(lo, lo + np.array(lisa.shape) * hb, hf)[:Fl.shape[0], :Fl.shape[1], :Fl.shape[2]]; Fl = smin(Fl[:Pl.shape[0], :Pl.shape[1], :Pl.shape[2]], ball(Pl, (0, 1.2, .72), (1.2, .68, .52)), .25) - .10; Fl = gaussian_filter(Fl, 1.6); v, f = iso(Fl, lo, hf)
    fu = mesh('liquido', v, f, mat_cristal('liquido', (.44, .16, .95), op=.03, tinte=(.975, .965, 1), pot=2.6, fuerza=.62, atras=.0, luz=.8, brillo=.02)); fu.visible_shadow = False
    # --- arterias. 'dist' = longitud recorrida desde el pecho; el frente T enciende la sangre extra
    def baja(q, sg, fuera=.045):   # apoya un punto en la superficie lisa del cerebro, siguiendo el rayo desde su centro
        c = CB + V(.35 * sg, 0, 0); u = np.asarray(q, float) - c; u /= np.linalg.norm(u); s = np.linspace(.3, 2.9, 260); pp = c + u * s[:, None]; w = samp(lisa, pp, lo, hb); k = np.where(w < 0)[0]; return c + u * (s[k[-1]] + fuera)
    g = np.random.default_rng(11); arbol = []; fuera_ = []; eje = {}; CIMA = []
    def rama(p, r0, r1, d0, n=26, m=10, cer=False):
        c = curve(p, n); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))] + d0; (arbol if cer else fuera_).append((*tube(c, np.linspace(r0, r1, n), m), np.repeat(l, m)))
        if cer: CIMA.append(np.c_[c, l])
        return c, l
    for sg in (1, -1):
        S = V(sg, 1, 1); com = [(.62, .46, -7.3), (.66, .40, -6.2), (.72, .34, -5.0), (.75, .30, -3.8), (.75, .28, -3.08)]
        ica = com + [(.86, .42, -2.45), (.88, .42, -1.6), (.82, .26, -.6), (.70, .04, .10), (.62, -.12, .42), (.42, -.42, .52), (.32, -.70, .68), (.36, -.72, .92), (.42, -.56, 1.06)]
        eje[sg] = curve(np.array(ica) * S, 700); lar = np.r_[0, np.cumsum(np.linalg.norm(np.diff(eje[sg], axis=0), axis=1))]; ib = int(np.argmin(np.linalg.norm(eje[sg] - np.array(com[-1]) * S, axis=1))); sb, sf = lar[ib], lar[-1]
        fx = eje[sg][ib]; ec, el = rama([fx - [0, .0, .12], fx + V(-.05 * sg, -.20, .32), V(.86 * sg, -.22, -2.0), V(1.22 * sg, -.18, -1.2), V(1.58 * sg, -.26, -.3)], .080, .052, sb, 40, 12)
        rama([ec[-1], V(1.82 * sg, -.40, .35), V(1.86 * sg, -.50, 1.0), V(1.84 * sg, -.85, 1.6)], .044, .012, el[-1], 40)
        rama([ec[-1], V(1.35 * sg, -1.0, -.25), V(.95 * sg, -1.6, -.05)], .040, .015, el[-1]); rama([ec[12], V(.95 * sg, -.9, -1.75), V(1.22 * sg, -1.35, -1.35), V(.90 * sg, -2.1, -.45), V(.48 * sg, -2.42, .35)], .042, .015, el[12], 40)
        rama([ec[3], V(.62 * sg, -.28, -3.0), V(.48 * sg, -.42, -3.4)], .034, .014, sb); rama([ec[14], V(1.05 * sg, .45, -1.5), V(1.25 * sg, 1.1, -.6), V(1.2 * sg, 1.75, .6)], .036, .014, el[14], 34); rama([ec[9], V(.55 * sg, -.6, -2.05), V(.22 * sg, -1.3, -1.75)], .034, .014, el[9])
        # cerebral media: sale hacia fuera, aparece en la cisura de Silvio y se abre en abanico; cerebral anterior: por la línea media
        fin = eje[sg][-1]; j0 = int(np.searchsorted(lar, sf - 2.6)); arbol.append((*tube(eje[sg][j0::12], .052, 10), np.repeat(lar[j0::12], 10))); en = baja((1.7 * sg, -1.0, 1.42), sg); c, l = rama([fin, V(.80 * sg, -.72, 1.12), V(1.22 * sg, -.95, 1.26), en, baja((1.7 * sg, -.55, 1.52), sg)], .062, .050, sf, 30, 12, True); tr = l[-1]; b0 = c[-1]
        for k, pts in enumerate(([(1.6, -1.05, 1.9), (1.25, -1.6, 2.4), (.75, -1.75, 2.9)], [(1.7, -.62, 2.05), (1.45, -.85, 2.7), (.85, -.95, 3.3)], [(1.7, -.10, 2.0), (1.5, -.05, 2.75), (.80, -.10, 3.4)], [(1.7, .30, 1.85), (1.55, .75, 2.5), (.85, .85, 3.2)], [(1.6, .75, 1.75), (1.4, 1.45, 2.1), (.8, 1.7, 2.6)], [(1.7, -.2, 1.15), (1.5, .35, 1.05), (1.3, .75, 1.1)])):
            p = [b0] + [baja(V(x * sg, y, z) + g.normal(0, .05, 3), sg) for x, y, z in pts]; p = np.array(p); pm = [p[0]]
            for a_, b_ in zip(p[:-1], p[1:]): pm += [baja((a_ + b_) / 2 + g.normal(0, .10, 3), sg), b_]
            c, l = rama(pm, .040, .014, tr, 44, 8, True)
            for j in (14, 24, 33):
                q = c[j]; dr = c[j + 4] - c[j]; dr /= np.linalg.norm(dr); no = q - CB; no /= np.linalg.norm(no); la = np.cross(dr, no) * (1 if j % 2 else -1); rama([q, baja(q + dr * .22 + la * .16, sg), baja(q + dr * .40 + la * .42, sg), baja(q + dr * .72 + la * .55, sg)], .022, .008, l[j], 18, 6, True)
        p = [fin, V(.20 * sg, -1.0, 1.16), V(.09 * sg, -1.55, 1.22), V(.075 * sg, -2.02, 1.55)] + [V(.075 * sg, *q) for q in ((-2.16, 2.1), (-1.86, 2.75), (-1.25, 3.18), (-.40, 3.42), (.5, 3.36), (1.25, 2.98), (1.75, 2.35))]
        c, l = rama(p, .050, .016, sf, 80, 10, True)
        for j in (30, 38, 46, 54, 62):
            q = c[j]; rama([q, baja(q + V(.26 * sg, -.06, .05), sg), baja(q + V(.55 * sg, .08, -.02), sg), baja(q + V(.85 * sg, .02, -.18), sg)], .024, .009, l[j], 18, 6, True)
    def mat_art():
        """Antes del frente, sangre apagada bajo pared blanquecina; detrás, cereza encendida."""
        def e(N, L, co): t = N.new('ShaderNodeValue'); t.name = 'T'; M = lambda *x: nodo_mat(N, L, *x); k = M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', t.outputs[0], at(N, 'dist')), 3.), 0), 1); k.node.name = 'K'; return M('MULTIPLY', k, .30), (1, .006, .02)
        m = mat('arteria', (.5, .1, .1), rough=.22, coat=.8, rim=((1, .55, .5), .22, 2.6), emit=e); N, L = m.node_tree.nodes, m.node_tree.links; P = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(N['K'].outputs[0], x.inputs[0]); x.inputs[6].default_value = (.36, .075, .08, 1); x.inputs[7].default_value = (.55, .006, .018, 1); L.new(x.outputs[2], P.inputs['Base Color']); return m
    Va, Fa = join([(a, b) for a, b, _ in arbol]); Mart = mat_art(); mesh('ramas', Va, Fa, Mart, attrs={'dist': np.concatenate([c for *_, c in arbol])}); TT = Mart.node_tree.nodes['T'].outputs[0]; Va, Fa = join([(a, b) for a, b, _ in fuera_]); mesh('externas', Va, Fa, mat('externa', (.40, .035, .04), rough=.22, coat=.8, rim=((1, .55, .5), .16, 2.6)))   # la externa: cara y cuero cabelludo, nunca el cerebro
    # carótida común e interna: tubo de vidrio con pared blanquecina y anillos, como una vía con traviesas
    tu, an_ = [], []
    for sg in (1, -1):
        c = eje[sg]; i = np.linspace(0, len(c) - 1, 260).astype(int); s_ = lar[i]; rr = np.interp(s_, [0, sb - .35, sb - .02, sb + .30, sf - 1.6, sf], [.112, .112, .135, .092, .086, .064]); tu.append(tube(c[i], rr, 24))
        for s in np.arange(.1, sf - 2.2, .19): j = int(np.searchsorted(lar, s)); r_ = np.interp(s, s_, rr); q = c[j - 1:j + 2]; n = q[2] - q[0]; n /= np.linalg.norm(n); u = np.cross(n, [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(n, u); a = np.linspace(0, 2 * np.pi, 25); an_.append(tube(c[j] + r_ * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), .0085, 6))
    vt = mesh('via', *join(tu), mat_cristal('via', (.62, .05, .06), op=.02, tinte=(1, .93, .92), pot=1.6, fuerza=.62, atras=.25, luz=.30, brillo=.07)); vt.visible_shadow = False; mesh('traviesas', *join(an_), mat('traviesa', (.80, .66, .60), rough=.3, coat=.6, rim=((1, .9, .85), .2, 2.5)))
    # --- vagones: cápsulas de vidrio cereza con franja y ventanillas crema, y enganche de latón
    LV, RV = .345, .083; z = np.linspace(-1, 1, 33); pr = RV * (1 - np.abs(z) ** 5.) ** (1 / 2.2); a = np.arange(28) * 2 * np.pi / 28; v = np.stack([pr[:, None] * np.cos(a), pr[:, None] * np.sin(a), np.repeat(z[:, None] * LV / 2, 28, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(32), np.arange(28), indexing='ij'); ff = np.stack([i * 28 + j, i * 28 + (j + 1) % 28, (i + 1) * 28 + (j + 1) % 28, (i + 1) * 28 + j], -1).reshape(-1, 4)
    vag = mesh('vagon', v, ff, mat('vagon', (.50, .002, .010), rough=.12, coat=1, rim=((1, .10, .10), .22, 2.4), emit=lambda N, L, c: (.12, (1, .004, .02)))); cre = mat('crema', (.88, .74, .52), rough=.3, coat=.6, emit=lambda N, L, c: (.35, (1, .85, .6))); piezas = []
    vi, fi = ico(2)
    for zz in (-.27, .27):
        for k in range(7): b = k * 2 * np.pi / 7; piezas.append((vi * .021 + [RV * .985 * math.cos(b), RV * .985 * math.sin(b), zz * LV * .62], fi))
    a = np.linspace(0, 2 * np.pi, 33); piezas.append(tube(np.c_[RV * np.cos(a), RV * np.sin(a), 0 * a], .010, 6)); piv = [(a_, np.c_[b_, b_[:, -1]] if b_.shape[1] == 3 else b_) for a_, b_ in piezas]; ven = mesh('ventanas', *join(piv), cre); lat = mat('laton', (.60, .33, .07), rough=.22, coat=.6); next(n for n in lat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = .8; eng = mesh('enganche', *tube(np.c_[np.zeros(6), np.zeros(6), np.linspace(-.07, .07, 6)], [.012, .02, .013, .013, .02, .012], 10), lat)
    for o in (vag, ven, eng): o.location = (0, 0, -999)
    PASO = .425; V_ = [(sg, n, k, [inst(o.data, (0, 0, -999)) for o in (vag, ven)], inst(eng.data, (0, 0, -999))) for sg in (1, -1) for n in range(4) for k in range(4)]
    fl = [mesh('chispa', *join([tube(np.array([(math.cos(b) * r_, 0, math.sin(b) * r_) for r_ in np.linspace(.17, .30 + .06 * (k % 2), 5)]), [.002, .011, .013, .008, .001], 6) for k, b in enumerate(np.linspace(0, 2 * np.pi, 11)[:-1])]), plano('chispa', (1, .80, .35), 2.2)) for _ in (0, 1)]
    # --- termómetro retro de esmalte crema: disco con «?» y rayitas sin números
    ter = []
    def pon(o): ter.append(o); o.visible_shadow = False; return o
    def placa(w, y0, y1, rd, zc, esp, y): a = np.linspace(0, 2 * np.pi, 61)[:-1]; P = grid(V(-1.1, -.2, -3.0), V(1.1, .2, 1.8), .03); X, Z = P[..., 0], P[..., 2]; d1 = np.hypot(np.maximum(np.abs(X) - w + .15, 0), np.maximum(np.abs(Z - (y0 + y1) / 2) - (y1 - y0) / 2 + .15, 0)) - .15; d2 = np.hypot(X, Z - zc) - rd; F = np.maximum(smin(d1, d2, .12), np.abs(P[..., 1] - y) - esp); return iso(F, V(-1.1, -.2, -3.0), .03)
    esm = mat('esmalte', (.80, .68, .46), rough=.25, coat=.8, emit=lambda N, L, c: (.10, (1, .85, .6))); bur = mat('burdeos', (.17, .010, .028), rough=.3, coat=.6); pon(mesh('marco', *placa(.47, -2.62, .8, .80, .92, .06, .06), lat)); pon(mesh('placa', *placa(.41, -2.55, .8, .73, .92, .06, .0), esm))
    ZT = [-1.55 + .24 * k for k in range(7)]
    for k, z in enumerate(ZT):
        for s in (-1, 1): pon(mesh('raya', *tube([(s * .19, -.075, z), (s * .27, -.075, z), (s * (.36 if k % 2 == 0 else .32), -.075, z)], .017, 6), bur))
    vi, fi = ico(4); vid = mat_cristal('vidrio_t', (.55, .62, .70), op=.03, pot=1.8, fuerza=.5, luz=.1, brillo=.05); pon(mesh('tubo_t', *tube(np.c_[np.zeros(20), np.full(20, -.10), np.linspace(-2.05, .12, 20)], [.085] * 18 + [.07, .03], 18), vid)); amb = mat('ambar', (.70, .10, .0), rough=.2, coat=.8, emit=lambda N, L, c: (.30, (1, .16, .0))); pon(mesh('bulbo', vi * .185 + [0, -.12, -2.12], fi, amb))
    liq = pon(mesh('nivel', *tube(np.c_[np.zeros(4), np.full(4, -.11), np.linspace(0, 1, 4)], .058, 14), amb)); liq.location.z = -2.05; hue_ = pon(mesh('hueco', *tube([(0, -.115, ZT[4]), (0, -.115, ZT[4] + .12), (0, -.115, ZT[5])], .062, 14), plano('hueco', (.60, .42, 1), 1.0)))
    c = bpy.data.curves.new('i', 'FONT'); c.body = '?'; c.extrude = .035; c.bevel_depth = .015; c.offset = .035; c.size = 1.55; c.align_x = 'CENTER'; o = bpy.data.objects.new('i', c); sc.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    co = np.array([w.co[:] for w in me.vertices]); co = (co - (co.max(0) + co.min(0)) / 2) @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]); int_ = pon(mesh('interroga', co, (me.calc_loop_triangles(), [tuple(p.vertices) for p in me.loop_triangles])[1], bur, False)); int_.location = (0, -.10, .92)
    TE = bpy.data.objects.new('termo', None); sc.collection.objects.link(TE)
    for o in ter: o.parent = TE
    # calor: cada punto del cerebro sabe cuándo le llega la sangre extra
    ci = np.concatenate(CIMA); ci = ci[::2]; dd, ii = cKDTree(ci[:, :3]).query(bv, k=6); lle = (ci[ii, 3] + dd * 2.6).min(1); man = np.clip(1 - .16 * (.5 + .5 * np.sin(bv[:, 0] * 3 + 2 * np.sin(bv[:, 1] * 2.2) + bv[:, 2] * 2)), 0, 1) * np.where(cor, 1, .55); print('sb', sb, 'sf', sf, 'llegada', lle.min(), lle.max())
    # --- luces
    for p, m_, t_, e_, c_ in (((-6, -11, 4), (0, 0, -1), 4, 1250, (1, .90, .76)), ((8, -6, 0), (0, 0, -1), 4, 560, (.80, .95, 1)), ((3, 7, 4), (0, 0, 0), 4, 950, (.80, .85, 1)), ((0, -6, -10), (0, 0, -3.5), 3, 420, (.85, 1, .90))): area(p, m_, t_, e_, c_).visible_glossy = False
    area((-6, -10, 5), (0, 0, -1), 1.6, 130, (1, .97, .9)); area((5, -7, -5), (0, 0, -3.5), 1., 60, (1, 1, 1)); PO = dust(40, (-3.5, -4, -7), (3.5, 3, 4), .018, (1, .95, .80), 1.2); si1 = silueta([(.10, -.52, .12, .20)], (.55, .86, .66)); si2 = silueta([(.02, .42, .34, .26)], (.60, .76, .95))
    def J(p, k): th = math.radians(25) * k; q = p - CO; c_, s__ = math.cos(th), math.sin(th); return np.stack([q[..., 0], q[..., 1] * c_ - q[..., 2] * s__, q[..., 1] * s__ + q[..., 2] * c_], -1) + CO + V(0, -.42, -.12) * k
    TG = .40
    def frente(t): q = max(0, t - TG); a = min(q, .56); return 2.78 + .8 * t + 2.2 * a ** 2 + 1.4 * a ** 3 + 4.6 * (q - a) + .05 * math.sin(q * 40) * math.exp(-q * 14)
    vis = {}

    def mover(t, u, toma):
        t2 = toma == 't2'; f = frente(t); ja = .90 + .10 * float(ss(t, 0, .9))
        for o, v0 in mj: setv(o, J(v0, ja))
        ci_ = {'eye-left-closure': .92, 'eye-right-closure': .92, 'eyebrows-left-inner-up': .7, 'eyebrows-right-inner-up': .7}; h.poner({**POSES['de_pie'], 'jaw': (25 * ja, 0, 0)}, ci_); co = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co); setv(piel, co.reshape(-1, 3) + al_piel + wj * V(0, -.42, -.12) * ja)
        co = np.empty(len(pb) * 3, np.float32); cam_.data.vertices.foreach_get('co', co); setv(cam_, co.reshape(-1, 3) + al_cam); cam_.hide_render = not t2; co = np.empty(len(h.vpelo) * 3, np.float32); h.pelo.data.vertices.foreach_get('co', co); setv(ceja, co.reshape(-1, 3)[:nv])
        for sg, n, k, ob, en in V_:
            s = f - .18 - PASO * k - 2.55 * n if not t2 else f % 2.55 + 7.0 - PASO * k - 2.55 * n
            if n == 0 and k == 3: s -= 2.1 * (1 - min(1, t / TG)) ** .8 if t < TG else 0
            ver_ = (n == 0 or t2) and .05 < s < sf - 1.0; q = float(1 - ss(s, sf - 2.4, sf - 1.1)); es = (np.interp(s, [sb - .1, sb + .3], [1, .80])) * (.35 + .65 * q)
            if ver_:
                j = min(int(np.searchsorted(lar, s)), len(lar) - 3); c = eje[sg]; p = c[j] + (c[j + 1] - c[j]) * np.clip((s - lar[j]) / (lar[j + 1] - lar[j]), -1, 1); T = c[min(j + 14, 699)] - c[max(j - 14, 0)]; ro = Vector(T).to_track_quat('Z', 'Y')
            for o in ob:
                o.hide_render = not ver_
                if ver_: o.location = p; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = ro; o.scale = (es,) * 3
            en.hide_render = not ver_ or k == 0 or (n == 0 and k == 3 and t < TG)
            if not en.hide_render: T = T / np.linalg.norm(T); en.location = p + T * PASO / 2; en.rotation_mode = 'QUATERNION'; en.rotation_quaternion = ro; en.scale = (es,) * 3
        q = (t - TG) / .16
        for o, sg in zip(fl, (1, -1)):
            o.hide_render = not 0 <= q < 1 or t2; j = int(np.searchsorted(lar, f - .18 - PASO * 2.5)); o.location = eje[sg][min(j, 699)]; o.scale = (.6 + .9 * max(0, min(q, 1)),) * 3
        F = float(np.interp(t, [.96, 1.22, 2.38], [6.2, 9.3, 14.6])); TT.default_value = F if t2 else f - .1
        fr = ss(F - lle, .1, 1.5) * ss(3.9 - np.maximum(lle - F, 0) - .0, 0, 1); du = .88 + .12 * math.sin(t * 13); cal = man * (1 - .92 * fr * du) * (.94 + .06 * math.sin(t * 5)); ce.data.attributes['calor'].data.foreach_set('value', cal.astype(np.float32)); ce.data.update()
        # cámara y termómetro (siempre de cara a la cámara, junto a la sien)
        if t2:
            a = .42 + .55 * u; di = 20.2 - 2.0 * u; c = V(0, .1, .25); de = V(math.cos(a), math.sin(a), 0); mi = c + de * (.66 - .30 * u); p = mi + V(math.sin(a) * di, -math.cos(a) * di, -1.4 + 1.6 * u); vis['t2'] = ('', p, mi, p, mi, di - 1.0, di - 1.0, 50, 2.2)
            TE.location = V(0, -.5, 1.75) + de * (3.15 - .10 * u) - V(-math.sin(a), math.cos(a), 0) * 1.6; TE.rotation_euler = (0, 0, a); en = 1 + .10 * math.sin(max(0, t - 1.05) * 22) * math.exp(-max(0, t - 1.05) * 6); TE.scale = (1.06 * en,) * 3
            b = float(ss(t, 1.80, 1.98)) + .12 * math.sin(max(0, t - 1.98) * 30) * math.exp(-max(0, t - 1.98) * 9); liq.scale = (1, 1, ZT[5] - .24 * b + 2.05); hue_.hide_render = b < .15; int_.rotation_euler = (0, .16 * math.sin(t * 9), 0)
        else:
            zc = -7.3 + f - .80; k = float(np.interp(u, [0, .45, 1], [0, .62, 1])); p0 = V(.55 + .75 * k, -5.6 + 3.2 * k, zc - 1.9 + .25 * k); mi = V(.02 + .56 * k,-.10 + .2 * k, zc + .75 - .50 * k); fo = float(np.linalg.norm(p0 - V(.72, .3, zc))); vis['t1'] = ('', p0, mi, p0, mi, fo, fo, 34, 2.8)
        for o in ter: o.hide_render = (not t2) or (o is hue_ and hue_.hide_render)
        fv.data.foreach_set('value', (fu0 * (1 if t2 else 1 - .88 * cue)).astype(np.float32))   # en la toma pegada, el cristal del cuello casi desaparece
        for o in si1: o.hide_render = t2
        for o in si2: o.hide_render = not t2
        fu.hide_render = False; sube.outputs[0].default_value = .16 if t2 else -.22; vv = vis[toma]; pega(si2 if t2 else si1, vv[7], f=vv[5] * .5); drift(PO, t)
    vis.update(t1=vista((1, -4.5, -7), (0, 0, -4), lente=40), t2=vista((8, -17, 0), (0, 0, 0)))
    return mover, vis
def _linaje(pad, i):
    r = []
    while i >= 0: r.append(i); i = pad[i]
    return r
