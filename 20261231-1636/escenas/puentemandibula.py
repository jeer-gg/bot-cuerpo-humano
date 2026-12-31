from lib import *
from humano import *
import humano
E = 27.   # la cabeza mide unas 6 unidades: un edificio
CO = V(0, -.44, .26)   # eje de los cóndilos, justo delante del conducto del oído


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


def silueta(luz):
    """Mini silueta de perfil, pegada a la cámara. luz = manchas (x,z,rx,rz,giro) encendidas."""
    pf = curve([(.10, .98), (-.22, .93), (-.42, .72), (-.47, .48), (-.50, .34), (-.66, .12), (-.53, .05), (-.55, -.06), (-.50, -.13), (-.53, -.22), (-.46, -.32), (-.44, -.44), (-.20, -.50), (-.12, -.62), (-.16, -.98), (.42, -.98), (.40, -.55), (.52, -.2), (.60, .25), (.72, .52), (.86, .62), (.84, .84), (.62, .86), (.40, .90), (.10, .98)], 120)[:-1] * .72
    a = np.linspace(0, 2 * np.pi, 72)[:-1]; ob = []; ci = np.c_[np.cos(a), np.sin(a)]
    for nom, p, z, m in (('aro', ci * 1.07, -.02, plano('s0', (.42, .13, .08))), ('disco', ci, 0, plano('s1', (.95, .70, .48))), ('perfil', pf, .02, plano('s2', (.20, .045, .04)))): ob.append(mesh('sil_' + nom, np.c_[p, np.full(len(p), z)], [tuple(range(len(p)))], m, False))
    for x, z, rx, rz, gi in luz:
        G = np.array([[math.cos(gi), math.sin(gi)], [-math.sin(gi), math.cos(gi)]])
        for k, c, f, y in ((1.45, (.75, .12, .08), 1., .03), (1, (1, .55, .32), 2.2, .04)): ob.append(mesh('sil_luz', np.c_[(ci * [rx * k, rz * k]) @ G + [x, z], np.full(len(a), y)], [tuple(range(len(a)))], plano('s3', c, f), False))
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


def craneo(h):
    lo = V(-1.95, -2.75, -1.05); P = grid(lo, V(1.95, 2.35, 3.75), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); b = lambda c, r: ball(A, c, r); X, Y, Z = A[..., 0], A[..., 1], A[..., 2]
    F = smin(ball(P, (0, -.05, 1.80), (1.68, 2.10, 1.78)), b((0, -1.45, 1.55), (1.42, .82, .95)), .35)
    F = smin(F, b((.70, -2.02, 1.52), (.62, .26, .16)), .22)                                # arco de la ceja
    F = smin(F, b((1.12, -.35, .55), (.52, .85, .42)), .20); F = smin(F, cone(A, (1.36, .30, .25), (1.24, .22, -.55), .30, .15), .14)    # temporal y mastoides
    F = smin(F, b((0, -1.75, .12), (.86, .62, .52)), .18); F = smin(F, cone(A, (0, -2.22, 1.12), (0, -2.60, .66), .20, .13), .12)     # maxilar y huesos de la nariz
    F = smin(F, cadena(A, [(.70, -2.0, .20), (1.16, -1.90, .36), (1.46, -1.50, .46), (1.66, -1.0, .52), (1.66, -.60, .50), (1.50, -.28, .50)], [.20, .25, .19, .105, .10, .13], 20), .10)   # pómulo y arco cigomático
    F = smin(F, cone(A, (1.22, -1.80, .45), (1.30, -1.72, 1.28), .16, .13), .12); F = smin(F, b((.42, -.05, -.10), (.55, .7, .35)), .2)
    F = np.maximum(F, -smin(b((.78, -2.32, 1.00), (.47, .55, .42)), cone(A, (.74, -2.1, 1.0), (.42, -.9, .95), .34, .08), .15))   # órbitas
    F = np.maximum(F, -smin(b((.13, -2.62, .22), (.17, .48, .26)), b((0, -2.62, .48), (.14, .45, .24)), .08))                      # abertura de la nariz
    F = np.maximum(F, -(b((1.50, -.50, .30), (.36, .30, .24))))                                  # fosa donde encaja el cóndilo
    F = np.maximum(F, -cone(A, (2.2, .02, .42), (1.0, .02, .36), .13, .10))                       # conducto del oído
    F = F + noise3(F.shape, .25 / h, 3) * .012; v, f = iso(F, lo, h); y, z = v[:, 1], v[:, 2]
    on = .03 * np.sin(z * 34) + .02 * np.sin(z * 71 + 1); s1 = np.exp(-((y + .75 + on - .25 * (z - 2)) / .018) ** 2) * ss(z, 1.6, 1.9)
    rr = np.hypot((y + .10) / 1.05, (z - .75) / 1.0); s2 = np.exp(-((rr - 1 + .03 * np.sin(np.arctan2(z - .75, y + .1) * 40)) / .016) ** 2) * (z > .75); su = np.clip(s1 + s2, 0, 1)[:, None] * .6
    return v, f, V(.72, .60, .48) * (1 - su) + V(.38, .20, .13) * su


def mandibula(h):
    """Una sola pieza: cuerpo con los dientes, ángulo, rama, y arriba dos salientes: cóndilo (detrás) y coronoides (delante)."""
    lo = V(-1.75, -2.55, -1.80); P = grid(lo, V(1.75, -.15, .52), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); Q_ = A * np.array([1, 1, .52], np.float32); e = lambda p: (p[0], p[1], p[2] * .52)
    F = cadena(Q_, [e(p) for p in ((-.1, -2.22, -1.30), (.42, -2.10, -1.30), (.80, -1.62, -1.24), (1.10, -1.10, -1.14), (1.32, -.78, -1.02))], [.150, .150, .145, .140, .125], 18)
    F = smin(F, ball(A, (0, -2.24, -1.42), (.36, .17, .20)), .12)                                                       # mentón
    baj = [(1.36, -.50, -.98), (1.34, -.64, -1.02), (1.31, -.80, -1.00), (1.26, -.95, -.90), (1.20, -1.10, -.78)]; alt = [(1.48, -.47, .02), (1.46, -.62, -.16), (1.44, -.78, -.20), (1.42, -.93, -.05), (1.42, -1.02, .16)]
    for a, b, r1, r2 in zip(baj, alt, (.125, .10, .09, .09, .11), (.095, .07, .06, .065, .075)): F = smin(F, cone(A, a, b, r1, r2), .09)
    F = smin(F, cone(A, (1.42, -1.02, .10), (1.42, -1.05, .34), .085, .040), .05)                                          # coronoides
    F = smin(F, cone(A, (1.48, -.47, -.05), (1.49, -.45, .16), .085, .085), .05); F = smin(F, ball(A, (1.48, CO[1], CO[2] - .03), (.25, .125, .125)), .05)   # cuello y cóndilo
    F = F + noise3(F.shape, .18 / h, 5) * .008; return iso(F, lo, h)


def construir():
    reset(**R); s_ = bpy.context.scene; s_.cycles.transparent_max_bounces = 12; world((1, .84, .70), .42)
    # --- fondo: melocotón a la altura de la cara que vira a verde menta en el cuello, con anchas estrías verticales de vidrio
    ny, nz = 160, 130; y, z = np.meshgrid(np.linspace(-18, 18, ny), np.linspace(-16, 28, nz), indexing='ij'); k = ss(-z, -.4, 4.2)[..., None]; es = (.5 + .5 * np.sin(y * 2.1))[..., None]
    c = (V(1.02, .47, .24) * (1 - k) + V(.30, .66, .40) * k) * (.90 + .12 * es) * (.95 + .10 * ss(z, -3, 9)[..., None]); i, j = np.meshgrid(np.arange(ny - 1), np.arange(nz - 1), indexing='ij')
    fo = mesh('fondo', np.stack([np.full_like(y, -7.5), y, z], -1).reshape(-1, 3), np.stack([i * nz + j, (i + 1) * nz + j, (i + 1) * nz + j + 1, i * nz + j + 1], -1).reshape(-1, 4), plano('fondo', (1, 1, 1), 1., 'Col'), attrs={'Col': c.reshape(-1, 3)}); fo.visible_diffuse = False; fo.visible_shadow = False
    # --- Vera de cristal
    h = Humano(genero=0, edad=.2, tono='trigueno', pelo='recogido', color_pelo=(.040, .018, .009), ropa=(.17, .010, .028), centro='head', escala=E); D = humano._datos()
    for o, _ in h.partes:
        if o.name[:6] in ('diente', 'lengua', 'zapato', 'pantal'): o.hide_render = True
    piel, us = h.partes[0]; h.pelo.hide_render = True; lab, par, cara, ore = (D['m_' + q][us].astype(float) for q in ('labios', 'parpados', 'cara', 'orejas')); pc = (h.v0[us] - h.cab[h.ic]) * E
    cue = h._cuero(h.v0[us], np.mean(h.ojo, 0), None) * (ore < .1) * (pc[:, 2] > -.6); nar = np.exp(-(((pc - [0, -2.85, .25]) / [.5, .5, .6]) ** 2).sum(1))
    op = np.clip(.07 + .09 * cara + .22 * nar + .55 * lab + .30 * par + .08 * ore + .13 * cue, 0, .9); verde = ss(-pc[:, 2], 1.2, 2.6)[:, None]; tin = V(.66, .24, .13) * (1 - verde) + V(.10, .33, .20) * verde; tin = tin * (1 - lab[:, None]) + V(.60, .10, .08) * lab[:, None]; tin = tin * (1 - cue[:, None]) + V(.34, .11, .055) * cue[:, None]
    m = mat_vidrio('piel_v', tinte=(.985, .955, .935), cuerpo='Vid', op='op', pot=1.25, fuerza=1.0, atras=.15, fuera='fuera'); piel.data.materials[0] = m; piel.visible_shadow = False
    for nom, q in (('op', op),): piel.data.attributes.new(nom, 'FLOAT', 'POINT').data.foreach_set('value', q.astype(np.float32))
    piel.data.attributes.new('Vid', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[tin, np.ones(len(tin))].astype(np.float32).ravel())
    ij = [i for i, n in enumerate(h.hue) if n == 'jaw' or n.startswith(('tongue', 'oris04', 'oris06', 'oris07', 'special04'))]
    pj = h.pad; des = [i for i in range(len(h.hue)) if any(a == h.hue.index('jaw') for a in _linaje(pj, i))]; wj = (h.w * np.isin(h.wi, des)).sum(1)[us][:, None]
    fr = ss(-h.vo[:, 1], .60, .74).astype(np.float32); mo = h.ojos[0].data.materials[0]
    for o in h.ojos: o.data.attributes.new('fr', 'FLOAT', 'POINT').data.foreach_set('value', fr)
    N, L = mo.node_tree.nodes, mo.node_tree.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); x = N.new('ShaderNodeMixShader'); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'fr'; L.new(a.outputs['Fac'], x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(out.inputs[0].links[0].from_socket, x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    nc = (2 * 330 + 2 * 270) * 15; fp = np.array([p.vertices[:] for p in h.pelo.data.polygons if max(p.vertices) < nc]); cej = mesh('cejas', np.zeros((nc, 3)), fp, mat('cej', (.10, .035, .018), rough=.4))
    # moño de vidrio: rosca de mechones
    hz = .05; lo = V(-1.4, .7, 2.0); P = grid(lo, V(1.4, 3.7, 4.9), hz); cm = V(0, 2.16, 3.42); q = P - cm.astype(np.float32); eje = V(0, .62, .78); al = q @ eje.astype(np.float32); ra = np.linalg.norm(q - al[..., None] * eje.astype(np.float32), axis=-1); an = np.arctan2(q[..., 0], q @ np.array([0, .78, -.62], np.float32))
    d = np.sqrt((ra - .52) ** 2 + al ** 2) - .50 - .035 * np.sin(an * 5 + 6 * np.arctan2(al, ra - .52)); v, f = iso(d.astype(np.float32), lo, hz); mono = mesh('mono', v, f, mat_vidrio('mono', tinte=(.95, .84, .76), cuerpo='Col', op='op', pot=1.6, fuerza=.7, atras=.1), attrs={'op': np.full(len(v), .30), 'Col': np.tile([.34, .11, .055], (len(v), 1))}); mono.visible_shadow = False
    per = bolas('perla', [(0, 0, 0, .20)], mat('perla', (.80, .74, .68), rough=.16, coat=1, rim=((1, .85, .8), .3, 2.5)), 4)
    # --- porcelana
    po = dict(bump=((9, .10, 'n'), (60, .06, 'n')), rough=.50, coat=.12, sss=.12, sssr=(.10, .07, .05), rim=((1, .90, .80), .16, 3)); hh = .040 if not Q else .05
    v, f, c = craneo(hh); mesh('craneo', v, f, mat('porc', attr='Col', **po), attrs={'Col': c}); mp = mat('porc2', (.76, .64, .51), **po); md = mat('diente', (.86, .81, .73), rough=.2, coat=.7, rim=((1, .95, .9), .15, 3))
    (tv, tf), (gv, gf) = arcada(1, .02); mesh('d1', tv, tf, md); mesh('a1', gv, gf, mp); mj = []
    (tv, tf), (gv, gf) = arcada(-1, .02); mj += [(mesh('d2', tv, tf, md), tv), (mesh('a2', gv, gf, mp), gv)]; v, f = mandibula(.024 if not Q else .035); mj.append((mesh('mandibula', v, f, mp), v))
    P = grid(V(-.8, -2.3, -1.3), V(.8, -.5, -.4), .03); v, f = iso(ball(P, (0, -1.42, -.86), (.62, .80, .27)) + .04 * np.exp(-(P[..., 0] / .06) ** 2), V(-.8, -2.3, -1.3), .03); mj.append((mesh('lengua', v, f, mat('len', (.46, .09, .065), rough=.4, coat=.3, bump=((40, .3, 'v'),))), v))
    q = []
    for i in range(7):   # columna del cuello, para que el cráneo se apoye en algo
        c = V(0, .34 + .085 * i - .02 * (i - 3) ** 2 * .3, -.62 - .56 * i); P = grid(c - .9, c + .9, .05); B = P.copy(); B[..., 0] = np.abs(B[..., 0]); F = smin(ball(B, c, (.36, .30, .22)), cone(B, c + V(.2, .25, 0), c + V(.58, .32, -.05), .13, .10), .1); F = smin(F, cone(B, c + V(0, .3, 0), c + V(0, .78, -.16), .12, .07), .1); q.append(iso(F, c - .9, .05))
    mesh('vertebras', *join(q), mp); mesh('discos', *tube(curve([(0, .22, -.25)] + [(0, .34 + .085 * i - .006 * (i - 3) ** 2, -.62 - .56 * i) for i in range(7)], 40), .27, 20), mat('discos', (.16, .36, .26), rough=.35, coat=.5))
    # disco articular: una almohadilla entre el cóndilo y la fosa; sigue la mitad del deslizamiento
    a = np.linspace(-1.35, 1.35, 24); bl = []
    for sg in (1, -1): bl.append(np.stack([np.stack([np.full(24, sg * (1.48 + dx)), CO[1] + r * np.sin(a), CO[2] - .02 + r * np.cos(a)], -1) for dx, r in ((-.22, .15), (-.22, .205), (.22, .205), (.22, .15))], 1).reshape(-1, 3))
    dv = np.concatenate(bl); i, j = np.meshgrid(np.arange(23), np.arange(4), indexing='ij'); f = np.stack([i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j], -1).reshape(-1, 4); disco = mesh('disco', dv, np.r_[f, f + 96], mat('disco', (.20, .42, .46), rough=.25, coat=.7))
    # --- músculos: bandas de goma satinada con extremos claros (tendón)
    mg = mat('goma', attr='Col', rough=.30, coat=.45, bump=((26, .10, 'n'),), rim=((1, .50, .36), .28, 2.6)); NS, NC = 34, 12
    def crx(y, z): return 1.68 * np.sqrt(np.clip(1 - ((y + .05) / 2.10) ** 2 - ((z - 1.80) / 1.78) ** 2, .0, 1))
    lt = curve([(-1.62, 1.18), (-1.52, 1.75), (-1.12, 2.38), (-.40, 2.72), (.42, 2.62), (1.02, 2.12), (1.22, 1.45)], 17); TE = [(p, V(1.42, -1.13 + .20 * k / 16, .30 - .10 * abs(k / 16 - .4))) for k, p in enumerate(lt)]
    MA = [(V(1.70, -1.52 + .112 * k, .36 + .03 * min(k, 4)), V(1.50, -1.16 + .078 * k, -.92 - .05 * math.sin(k / 7 * 3.1))) for k in range(8)]
    aa = np.arange(NC) * 2 * np.pi / NC; s = np.linspace(0, 1, NS)
    def J(p, k):
        """Mandíbula: gira sobre el cóndilo y a la vez el cóndilo se desliza hacia delante y un poco hacia abajo."""
        th = math.radians(25) * k; q = p - CO; c_, s__ = math.cos(th), math.sin(th); return np.stack([q[..., 0], q[..., 1] * c_ - q[..., 2] * s__, q[..., 1] * s__ + q[..., 2] * c_], -1) + CO + V(0, -.42, -.12) * k
    def banda_(c, w, g):   # tira aplanada a lo largo de la línea c
        T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.tile([1., 0, 0], (NS, 1)); n -= T * (n * T).sum(1)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(T, n); return (c[:, None] + b[:, None] * np.cos(aa)[None, :, None] * w[:, None, None] + n[:, None] * np.sin(aa)[None, :, None] * g[:, None, None]).reshape(-1, 3)
    LT = [np.linalg.norm(V(crx(*p), *p) - q) for p, q in TE]; LM = [np.linalg.norm(p - q) for p, q in MA]
    def musculos(k):
        out = []
        for (p, q), l0 in zip(TE, LT):
            q = J(q, k); yz = p[None] * (1 - s[:, None]) + q[None, 1:] * s[:, None]; x = crx(yz[:, 0], yz[:, 1]); o_ = V(crx(*p), *p); fl = math.sqrt(l0 / np.linalg.norm(o_ - q)); g = .10 * np.sin(np.pi * np.clip(s * .93 + .07, 0, 1)) ** .7 * fl * ss(s, -.02, .16) + .012
            xx = np.maximum(x + .04, 1.42) * (1 - ss(s, .62, .98)) + q[0] * ss(s, .62, .98); xx = np.minimum(xx, 1.68); w = (.150 * (1 - s) + .030 * s) * (1 - .10 * np.sin(np.pi * s)) * fl * (.35 + .65 * ss(s, 0, .09)); out.append(banda_(np.c_[xx, yz], w, g))
        for (p, q), l0 in zip(MA, LM):
            q = J(q, k); fl = math.sqrt(l0 / np.linalg.norm(p - q)); c = p[None] * (1 - s[:, None]) + q[None] * s[:, None]; c[:, 0] += .16 * np.sin(np.pi * s) * fl ** 2; out.append(banda_(c, (.066 - .016 * s) * (.85 + .15 * np.sin(np.pi * s)) * fl, (.045 + .085 * np.sin(np.pi * s)) * fl))
        return [np.concatenate(out), np.concatenate([o * [-1, 1, 1] for o in out])]
    i, j = np.meshgrid(np.arange(NS - 1), np.arange(NC), indexing='ij'); f1 = np.stack([i * NC + j, i * NC + (j + 1) % NC, (i + 1) * NC + (j + 1) % NC, (i + 1) * NC + j], -1).reshape(-1, 4); nb = len(TE) + len(MA); fb = np.concatenate([f1 + b * NS * NC for b in range(nb)]); g = np.random.default_rng(6); cb = []
    for b in range(nb):
        te = (np.maximum(1 - ss(s, 0, .10), ss(s, .80, .97)) if b < len(TE) else np.maximum(1 - ss(s, .03, .14), ss(s, .88, .98)))[:, None]; cb.append(np.repeat((V(.44, .082, .058) * g.uniform(.85, 1.15)) * (1 - te) + V(.74, .46, .36) * te, NC, 0))
    cb = np.concatenate(cb); mus = [mesh('mus', q, fb if n == 0 else fb[:, ::-1], mg, attrs={'Col': cb}) for n, q in enumerate(musculos(0))]
    # --- luz lateral suave
    area((6, -8, 7), (0, -.6, .2), 4, 1500, (1, .88, .72)); area((6, 7, 1), (0, 0, .5), 5, 340, (.72, 1, .86)); area((-3, -8, -1), (0, -1.5, -.5), 4, 560, (1, .74, .58)); area((-2, 3, 9), (0, 0, 2), 4, 700, (1, .9, .8))
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.visible_glossy = False
    area((10, -5, 7), (0, 0, 1), 2.4, 90, (1, .96, .9)); PO = dust(40, (.5, -4, -4), (5, 4, 5), .020, (1, .86, .62), 1.3); sil = silueta([(-.21, -.215, .16, .055, -.25), (.02, -.02, .05, .13, .1)]); LE = 27

    def mover(t, u, toma):
        k = float(ss(t, .28, 1.72)); k = k * .97 + .10 * float(ss(t, .24, .40)) * (1 - k) + .03 * math.exp(-((t - 1.80) / .10) ** 2); cr = float(ss(t, .22, .34) * (1 - ss(t, .34, .62)))
        for o, v0 in mj: setv(o, J(v0, k))
        setv(disco, dv + V(0, -.42, -.12) * k * .55)
        for o, q in zip(mus, musculos(k)): setv(o, q)
        h.poner({**POSES['de_pie'], 'jaw': (25 * k, 0, 0)}, {'mouth-parling': .5 * cr, 'eye-left-slit': .5 * k, 'eye-right-slit': .5 * k, 'eyebrows-left-inner-up': .7 * k, 'eyebrows-right-inner-up': .7 * k}, mirada=(0, -40, 4))
        co = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co); setv(piel, co.reshape(-1, 3) + wj * V(0, -.42, -.12) * k)
        co = np.empty(len(h.pelo.data.vertices) * 3, np.float32); h.pelo.data.vertices.foreach_get('co', co); setv(cej, co.reshape(-1, 3)[:nc])
        e = h.punto('oreja.L'); per.location = (e[0] + .02, e[1] - .12, e[2] - .84); pega(sil, LE); drift(PO, t)
    return mover, {'t1': vista((8.7, -.12, -1.3), (0, -.12, 1.0), (8.1, -.36, -2.7), (0, -.36, .02), foco=(1.6, -.8, 0), lente=LE, f=3)}


def _linaje(pad, i):
    while i >= 0: yield i; i = pad[i]
