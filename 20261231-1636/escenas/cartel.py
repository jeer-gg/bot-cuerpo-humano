from lib import *
AMARILLO = (.78, .50, .105); NOGAL = (.17, .062, .022); OLIVA = (.105, .115, .022); BURDEOS = (.20, .010, .026)
AN, AL = 1.27, .93            # medio ancho y medio alto del cartel
ZN, OJ = 5.18, 1.07           # altura del clavo; distancia del ojal al centro del cartel
TR, TI = .44, .85             # se suelta / se estampa


def caja3(c, b, m, r=.01, rot=None, n='caja'):
    bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.object; o.name = n; o.scale = b; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.location = c
    if rot: o.rotation_euler = rot
    k = o.modifiers.new('b', 'BEVEL'); k.width = min(r, min(b) * .9); k.segments = 3; o.data.materials.append(m); return o
def torno(perfil, m, c=(0, 0, 0), seg=48, n='torno'):
    p = np.asarray(perfil, float); a = np.arange(seg) * 2 * np.pi / seg; v = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], seg, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing='ij'); k = (j + 1) % seg
    o = mesh(n, v, np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1).reshape(-1, 4), m); o.location = c; return o
def madera(n, c=NOGAL, eje=0):
    m = mat(n, c, rough=.38, coat=.35); N, L = m.node_tree.nodes, m.node_tree.links; P = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); s = [7.] * 3; s[eje] = .7; mp.inputs['Scale'].default_value = s; L.new(co.outputs['Object'], mp.inputs[0])
    t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 2.2; t.inputs['Detail'].default_value = 8; t.inputs['Distortion'].default_value = 1.2; L.new(mp.outputs[0], t.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .33; e[0].color = (*[x * .42 for x in c], 1); e[1].position = .68; e[1].color = (*[x * 1.7 for x in c], 1); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], P.inputs['Base Color']); return m
def metal(n, c, rough):
    m = mat(n, c, rough=rough); next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = 1; return m
def humo(n, col, fu, aditivo=False):
    """Bocanada: opacidad por vértice (atributo a)."""
    m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'a'; e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); t = N.new('ShaderNodeBsdfTransparent'); o = N.new('ShaderNodeOutputMaterial')
    if aditivo: L.new(nodo_mat(N, L, 'MULTIPLY', a.outputs['Fac'], fu), e.inputs[1]); s = N.new('ShaderNodeAddShader'); L.new(e.outputs[0], s.inputs[0]); L.new(t.outputs[0], s.inputs[1])
    else: e.inputs[1].default_value = fu; s = N.new('ShaderNodeMixShader'); L.new(a.outputs['Fac'], s.inputs[0]); L.new(t.outputs[0], s.inputs[1]); L.new(e.outputs[0], s.inputs[2])
    L.new(s.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def esmalte():
    """Chapa esmaltada crema con filete burdeos y desconchones oxidados en cantos y esquinas (medidos en el plano del cartel)."""
    m = mat('esmalte', (.80, .70, .47), rough=.16, coat=.9, bump=((3, .05, 'n'),)); N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x); P = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    d = M('MINIMUM', M('SUBTRACT', AN, M('ABSOLUTE', sp.outputs[0])), M('SUBTRACT', AL, M('ABSOLUTE', sp.outputs[2]))); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6; n.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], n.inputs['Vector'])
    fil = M('MULTIPLY', M('GREATER_THAN', d, .075), M('LESS_THAN', d, .115)); ox = M('GREATER_THAN', M('SUBTRACT', n.outputs[0], M('MULTIPLY', d, 2.6)), .53); bo = M('GREATER_THAN', M('SUBTRACT', n.outputs[0], M('MULTIPLY', d, 2.6)), .505)
    def mz(f, a, b):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(f, x.inputs[0]); x.inputs[7].default_value = (*b, 1)
        if isinstance(a, tuple): x.inputs[6].default_value = (*a, 1)
        else: L.new(a, x.inputs[6])
        return x.outputs[2]
    s = mz(ox, mz(bo, mz(fil, (.80, .70, .47), BURDEOS), (.30, .20, .11)), (.13, .035, .012)); L.new(s, P.inputs['Base Color']); return m


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 64; world((.70, .56, .32), .55); g = np.random.default_rng(3)
    # --- pared, zócalo de nogal y moqueta. La pared está en y=0
    pa = mat('pared', AMARILLO, var=(.45, .06), bump=((26, .06, 'n'),), rough=.9, spec=.1); no, nv = madera('nogal'), madera('nogal_v', eje=2); mo = mat('moqueta', OLIVA, var=(5, .28), bump=((110, .7, 'n'), (24, .4, 'n')), rough=1, spec=.05); la = metal('laton', (.60, .36, .10), .20)
    mesh('muro', [(-7, 0, 0), (7, 0, 0), (7, 0, 9), (-7, 0, 9)], [(0, 1, 2, 3)], pa, False); mesh('suelo', [(-7, -12, 0), (7, -12, 0), (7, 0, 0), (-7, 0, 0)], [(0, 1, 2, 3)], mo, False)
    caja3((0, -.02, 1.02), (7, .02, 1.02), no); caja3((0, -.06, 2.06), (7, .06, .045), no, .02); caja3((0, -.045, .13), (7, .045, .13), no, .02)
    for k in range(-5, 6): caja3((k * 1.05, -.05, 1.10), (.055, .03, .90), nv); caja3((k * 1.05 + .525, -.035, 1.10), (.36, .02, .74), nv, .03)
    zc0 = ZN - OJ; mc = mat('claro', (.88, .67, .24), rough=.9, spec=.1); ms = mat('cerco', (.50, .29, .055), rough=.95, spec=.05)      # huella clara con cerco de polvo
    for q, y, m_ in ((.035, -.002, ms), (0, -.004, mc)): mesh('huella', [(-AN - q, y, zc0 - AL - q), (AN + q, y, zc0 - AL - q), (AN + q, y, zc0 + AL + q), (-AN - q, y, zc0 + AL + q)], [(0, 1, 2, 3)], m_, False)
    fc = [];                                                                                        # grieta y agujero del clavo
    for k in range(6): a = k * 1.05 + g.uniform(-.2, .2); l = g.uniform(.10, .24); p = np.array([(math.cos(a) * l * s + g.normal(0, .012) * s, -.006, ZN + math.sin(a) * l * s + g.normal(0, .012) * s) for s in np.linspace(0, 1, 6)]); fc.append(tube(p, np.linspace(.011, .002, 6), 5))
    gri = mesh('grieta', *join(fc + [tube([(0, -.008, ZN), (0, .02, ZN)], .035, 14), ]), mat('agujero', (.07, .03, .012), rough=1))
    # sol de las 4 entre las lamas
    rv = [];
    for k in range(9): z0 = 2.35 + k * .40; rv.append((np.array([(-2.6, -.007, z0 - .35), (-.55, -.007, z0 + .25), (-.55, -.007, z0 + .47), (-2.6, -.007, z0 - .13)]), np.array([(0, 1, 2, 3)])))
    mesh('sol', *join(rv), humo('sol', (1, .70, .26), .32, True), False, attrs={'a': np.tile([.5, 1, 1, .5], 9)}).visible_shadow = False
    # --- perchero de pie, con sombrero, bufanda y paraguas
    xp, yp = 1.70, -.42; torno([(0, .0), (.30, .0), (.30, .04), (.10, .10), (.045, .20), (.040, 2.4), (.060, 2.45), (.040, 2.5), (.032, 4.75), (.055, 4.80), (.05, 4.9), (0, 4.95)], nv, (xp, yp, 0), 24); br = []
    for a in (.2, 1.77, 3.34, 4.91): d = V(math.cos(a), math.sin(a), 0); br.append(tube(curve([V(xp, yp, 4.35), V(xp, yp, 4.42) + d * .16, V(xp, yp, 4.62) + d * .30, V(xp, yp, 4.80) + d * .28], 16), np.linspace(.026, .018, 16), 10)); br.append(tube(curve([V(xp, yp, 4.0), V(xp, yp, 3.94) + d * .12, V(xp, yp, 4.02) + d * .20], 10), .015, 8))
    mesh('brazos', *join(br), nv); fie = mat('fieltro', (.060, .070, .020), bump=((60, .3, 'n'),), rough=.95); s = torno([(0, .30), (.10, .33), (.19, .30), (.215, .10), (.22, .06), (.36, .02), (.40, .05), (.36, .0), (.20, .0)], fie, (xp - .02, yp - .05, 4.80), 48); s.rotation_euler = (.10, -.10, 0); s.scale = (1, 1.12, 1); torno([(.219, .06), (.226, .07), (.224, .13), (.215, .14)], mat('cinta', BURDEOS, rough=.6), (xp - .02, yp - .05, 4.80), 48).rotation_euler = (.10, -.10, 0)
    ny, nx = 40, 9; U, W_ = np.meshgrid(np.linspace(0, 1, ny), np.linspace(-1, 1, nx), indexing='ij'); bu = np.stack([xp - .22 + W_ * (.045 + .10 * ss(U, 0, .35)) + .015 * np.sin(U * 6), yp - .14 + (.02 + .035 * U) * np.cos(W_ * 8 + U * 1.5), 4.05 - U * 1.65], -1); i, j = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing='ij'); mesh('bufanda', bu.reshape(-1, 3), np.stack([i * nx + j, (i + 1) * nx + j, (i + 1) * nx + j + 1, i * nx + j + 1], -1).reshape(-1, 4), mat('lana', attr='Col', bump=((40, .6, 'n'),), rough=1), attrs={'Col': np.where((np.sin(U * 42) > .55).reshape(-1, 1), V(.74, .55, .28), V(.17, .012, .028))})
    # --- cartel: chapa algo abombada + letras en relieve, todo cuelga de un vacío
    E = bpy.data.objects.new('E', None); sc.collection.objects.link(E); hh = .02; lo = V(-AN - .06, -.16, -AL - .06); P = grid(lo, V(AN + .06, .06, AL + .06), hh); ab = .05 * (1 - (P[..., 0] / AN) ** 2) * (1 - (P[..., 2] / AL) ** 2); q = P.copy(); q[..., 1] += ab.clip(0); v, f = iso(caja(q, (0, 0, 0), (AN, .035, AL), .034), lo, hh); ch = mesh('chapa', v, f, esmalte()); ch.parent = E; v0 = v
    ml = mat('letras', BURDEOS, rough=.16, coat=1, rim=((1, .35, .25), .10, 3)); sc.view_layers.update() if False else None
    for tx, z, an in (('FALTA', .33, 1.62), ('OXÍGENO', -.43, 2.12)):
        c = bpy.data.curves.new(tx, 'FONT'); c.body = tx; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.size = .8; c.extrude = .018; c.bevel_depth = .007; c.offset = .013; c.space_character = 1.06; o = bpy.data.objects.new('letras', c); sc.collection.objects.link(o); c.materials.append(ml); bpy.context.view_layer.update(); w = o.dimensions[0]; k = an / w; o.scale = (k, k * (1.10 if tx == 'FALTA' else 1.22), 1); o.rotation_euler = (math.pi / 2, 0, 0); bpy.context.view_layer.update()
        zz = np.array([b[:] for b in o.bound_box]); o.location = (-(zz[:, 0].min() + zz[:, 0].max()) / 2 * k, -.092, z - (zz[:, 1].min() + zz[:, 1].max()) / 2 * o.scale[1]); o.parent = E
    oj = [tube(np.c_[.055 * np.cos(np.linspace(0, 2 * np.pi, 25)), np.full(25, -.01), OJ - .035 + .055 * np.sin(np.linspace(0, 2 * np.pi, 25))], .016, 8)]; o = mesh('ojal', *join(oj), la); o.parent = E; caja3((0, -.01, AL + .025), (.07, .018, .06), la, .01).parent = E
    cla = torno([(0, 0), (.055, .0), (.060, -.012), (.050, -.025), (.016, -.028), (.015, -.20), (0, -.27)], la, n='clavo', seg=24)
    # --- planta de oficina, justo debajo
    PX, PY = 0., -.27; mt = mat('barro', (.50, .16, .06), bump=((30, .12, 'n'),), rough=.65); pot = torno([(0, 0), (.155, 0), (.195, .30), (.215, .30), (.22, .38), (.195, .38), (.185, .33), (0, .33)], mt, (PX, PY, 0), 48); tie = mesh('tierra', *(lambda a: (a[0] * [.186, .186, .03] + [0, 0, .335], a[1]))(ico(4)), mat('tierra', (.035, .016, .008), bump=((40, 1, 'v'),), rough=1)); tie.parent = pot
    NH, NS, NT = 26, 18, 7; ho = [(k * 2.39996 + g.uniform(-.2, .2), g.uniform(.95, 1.55) * (1 - .25 * (k / NH)), math.radians(86 - 38 * math.sqrt((k + .5) / NH) + g.uniform(-5, 5)), g.uniform(.6, 1.15), g.uniform(.10, .16), g.uniform(0, 1)) for k in range(NH)]; s_ = np.linspace(0, 1, NS); w_ = np.linspace(-1, 1, NT)
    def hojas(c, t):
        """c=0 planta erguida, c=1 aplastada: las hojas se doblan hacia los lados, algunas partidas."""
        out = []; tem = math.exp(-max(0, t - TI) * 5) * math.sin(max(0, t - TI) * 40) * .10
        for az, l, el, cae, an, r in ho:
            x = math.cos(az); lado = 1 if x >= 0 else -1; az1 = -math.pi / 2 + lado * (.25 + 1.15 * ((az * 2.7) % 1)); d = (az1 - az + math.pi) % (2 * math.pi) - math.pi; a = az + d * c; e0 = el * (1 - c) + (.18 + .55 * r + tem) * c; quie = c * (1.9 if r > .55 else .7); th = e0 - cae * s_ ** 1.6 * (1 - .4 * c) - quie * ss(s_, .35, .48) * (r > .3) + .02 * math.sin(t * 3 + az)
            ds = l / (NS - 1); u = np.r_[0, np.cumsum(np.cos(th))[:-1]] * ds; z = .33 + np.r_[0, np.cumsum(np.sin(th))[:-1]] * ds; z = np.maximum(z, .035 + .05 * r); pla = .33 * (1 - ss(u, .04, .30)) + .045 + (.05 + .16 * r) * ss(u, .55, 1.3) + max(0, tem) * .5; z = z * (1 - c) + pla * c; dr = V(math.cos(a), math.sin(a), 0); la_ = V(-math.sin(a), math.cos(a), 0); ce = V(PX, PY, 0) + dr * (.02 + u * (1 + .45 * c))[:, None] + V(0, 0, 1) * z[:, None]; ce[:, 1] = np.minimum(ce[:, 1], -.10)
            wi = an * np.sin(np.pi * np.clip(s_ * .94 + .03, 0, 1) ** .75) * ss(s_, .10, .32) + .010; nor = np.stack([-np.sin(th) * dr[0], -np.sin(th) * dr[1], np.cos(th)], 1); out.append((ce[:, None] + la_ * (w_[None, :, None] * wi[:, None, None]) + nor[:, None] * ((np.abs(w_) ** 1.5)[None, :, None] * wi[:, None, None] * .38 + .012 * np.sin(s_ * 22)[:, None, None] * (np.abs(w_) ** 2)[None, :, None])).reshape(-1, 3))
        q = np.concatenate(out); q[:, 1] = np.minimum(q[:, 1], -.06); q[:, 2] = np.maximum(q[:, 2], .02); return q
    i, j = np.meshgrid(np.arange(NS - 1), np.arange(NT - 1), indexing='ij'); f1 = np.stack([i * NT + j, (i + 1) * NT + j, (i + 1) * NT + j + 1, i * NT + j + 1], -1).reshape(-1, 4); ner = np.exp(-(np.linspace(-1, 1, NT) / .22) ** 2); ch_ = []
    for h in ho: b = V(.040, .125, .028) * (.7 + .7 * h[5]); ch_.append((b[None, None] * (1 - ner[None, :, None] * .7) + V(.20, .30, .07) * ner[None, :, None] * .7 + 0 * s_[:, None, None]).reshape(-1, 3))
    pl = mesh('hojas', hojas(0, 0), np.concatenate([f1 + k * NS * NT for k in range(NH)]), mat('hoja', attr='Col', rough=.30, coat=.45, bump=((22, .15, 'n'),), rim=((.7, .85, .25), .12, 3)), attrs={'Col': np.concatenate(ch_)}); pl.modifiers.new('s', 'SUBSURF').render_levels = 1
    tr = [];                                                                                          # trocitos de hoja y tierra que saltan
    for k in range(70):
        sx = g.choice([-1, 1]); tr.append((V(sx * g.uniform(.1, 1.1), PY - .15 - .2 * g.random(), .15), V(sx * g.uniform(.5, 3.0), -g.uniform(.4, 3.2), g.uniform(2.5, 7.0)), g.uniform(-9, 9, 3), g.uniform(.02, .055), k % 3))
    iv, if_ = ico(1); mh = [mat('t1', (.05, .15, .03), rough=.4), mat('t2', (.045, .020, .010), rough=1), mat('t3', (.05, .15, .03), rough=.4)]; tro = [mesh('trozo', iv * r * ([1.9, 1, .18] if m_ != 1 else [.7, .6, .6]), if_, mh[m_]) for _, _, _, r, m_ in tr]
    # --- nube de polvo dorado: discos difusos que ruedan hacia fuera + motas brillantes
    nr, ns = 7, 20; rr = np.linspace(0, 1, nr); aa = np.arange(ns) * 2 * np.pi / ns; dv = np.stack([rr[:, None] * np.cos(aa), 0 * rr[:, None] * aa, rr[:, None] * np.sin(aa)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(nr - 1), np.arange(ns), indexing='ij'); k = (j + 1) % ns; df = np.stack([i * ns + j, i * ns + k, (i + 1) * ns + k, (i + 1) * ns + j], -1).reshape(-1, 4); NB = 48; pb = []   # pocas capas: si se apilan más que transparent_max_bounces salen negras
    for k in range(NB):
        a = g.uniform(0, 2 * np.pi); sx = g.choice([-1, 1]); pb.append((V(sx * AN * g.random() ** .6, -.95 - .6 * g.random(), .05 + .12 * g.random()), V(sx * g.uniform(.5, 2.6), -g.uniform(.0, 1.3), g.uniform(.25, 2.8) * (1.6 if k % 4 == 0 else 1)), g.uniform(.38, .80), g.uniform(.10, .24), a))
    lob = 1 + .10 * np.sin(aa * 3) + .07 * np.sin(aa * 5 + 1); dv = dv * np.tile(lob, nr)[:, None]; al0 = np.repeat(np.exp(-(rr / .48) ** 2) - np.exp(-(1 / .48) ** 2), ns)
    nube = mesh('nube', np.zeros((NB * len(dv), 3)), (df[None] + np.arange(NB)[:, None, None] * len(dv)).reshape(-1, 4), humo('nube', (1, .60, .19), 1.1), attrs={'a': np.zeros(NB * len(dv))}); nube.visible_shadow = False; nube.visible_diffuse = False
    mo_ = [(V(g.uniform(-1.4, 1.4), -.5 - .6 * g.random(), .1), V(g.normal(0, 1.5), -g.uniform(.2, 2.6), g.uniform(1.0, 6.5)), g.uniform(.005, .013)) for _ in range(260)]; ivm, ifm = ico(1); mot = mesh('motas', np.zeros((260 * len(ivm), 3)), (ifm[None] + np.arange(260)[:, None, None] * len(ivm)).reshape(-1, 3), mat('mota', (1, .75, .3), emit=lambda N, L, c: (1.0, (1, .58, .14)))); mot.visible_shadow = False
    D = dust(60, (-1.9, -3, .5), (1.9, -.2, 6.5), .009, (1, .82, .45), 1.4)
    # --- luz: ventana de la tarde a la izquierda, relleno suave a la derecha
    area((-4.6, -5.2, 6.2), (0, -.2, 2.6), 2.2, 900, (1, .82, .56)); area((4.5, -7, 3.0), (0, 0, 2.2), 3.5, 260, (1, .90, .76)); area((-1, -5, -.0 + .6), (0, 0, 1.2), 2, 60, (1, .82, .55))
    esq = np.array([(x, y, z) for x in (-AN, AN) for y in (-.09, .035) for z in (-AL, AL)])

    def giro(ro, le):
        c, s = math.cos(ro), math.sin(ro); Ry = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); c, s = math.cos(le), math.sin(le); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]]) @ Ry
    phi = lambda t: -.30 * math.sin((t - .07) * 11.5) * float(ss(t, .07, .12)) if t > .07 else 0.
    def cartel(t):
        """Posición del centro, balanceo y caída de espaldas. Gira en el clavo, se suelta, cae y rebota; nunca entra en el suelo."""
        baja = .10 * float(ss(t, .07, .20)) + .05 * float(ss(t, .34, TR))
        if t <= TR:
            r = phi(t); Rg = giro(r, 0); return V(0, -.07, ZN - baja) - Rg @ V(0, 0, OJ - .02), r, 0.
        r0 = phi(TR); x = (t - TR) / (TI - TR); vr = (phi(TR) - phi(TR - .01)) / .01 * (TI - TR); r1 = .13
        if x < 1: h = x * x * (3 - 2 * x); r = r0 * (1 - h) + vr * x * (1 - x) ** 2 + r1 * h
        else: tt = t - TI; r = -.045 + (.13 + .045) * math.exp(-tt * 9) * math.cos(tt * 15)
        le = -.36 * float(ss(t, .64, .83)) + (.05 * math.exp(-(t - TI) * 7) * math.sin((t - TI) * 24) if t > TI else 0); Rg = giro(r, le); ce0 = V(0, -.07, ZN - .15) - giro(r0, 0) @ V(0, 0, OJ - .02); piso = -(esq @ Rg.T)[:, 2].min() + .012 + .07 * float(ss(t, .75, TI))
        z = ce0[2] - .6 * (t - TR) - (ce0[2] - 1.02 - .6 * (TI - TR)) * x * x if x < 1 else 0.
        tt = t - TI; hop = 0. if tt < 0 else (.26 * (1 - ((tt - .11) / .11) ** 2) if tt < .22 else (.07 * (1 - ((tt - .28) / .06) ** 2) if tt < .34 else 0)); z = max(z, piso + hop)
        fondo = (esq @ Rg.T)[:, 1].max(); return V(ce0[0] * (1 - min(1, x)) + .02, -.06 - max(0, fondo - .035), z), r, le

    def mover(t, u, toma):
        c, r, le = cartel(t); E.location = c; E.rotation_mode = 'XYZ'; E.rotation_euler = Matrix(giro(r, le).tolist()).to_euler('XYZ')
        im = max(0, t - TI); on = .035 * math.exp(-im * 8) * math.sin(im * 55) if t > TI else 0.; w = v0.copy(); w[:, 1] += on * np.cos(v0[:, 0] * 2.4) * np.cos(v0[:, 2] * 1.2); setv(ch, w)     # la chapa vibra
        # el clavo se dobla hacia abajo y sale con el cartel
        do = float(ss(t, .07, .20)) * .55 + float(ss(t, .34, TR)) * .55; tc = max(0, t - TR); zc = ZN - .06 * float(ss(t, .07, .20)); y = -.15 - 1.6 * tc; z = zc + 1.2 * tc - 17 * tc * tc; ti = (1.2 + math.sqrt(1.44 + 68 * (zc - .03))) / 34
        if tc > ti: b = tc - ti; z = .03 + max(0, .30 * (1 - ((b - .08) / .08) ** 2)) * (b < .16); y -= .4 * b
        cla.location = (.55 * tc, y, z); cla.rotation_euler = (math.pi / 2 + do - 14 * min(tc, ti), 0, 5 * tc); gri.scale = (1, 1, 1); gri.location = (0, 0 if t > .10 else .5, 0)
        co = float(ss(t, .70, TI + .02)); setv(pl, hojas(co, t)); pot.rotation_euler = (.10 * co, .10 * math.sin(im * 30) * math.exp(-im * 8), 0)
        for o, (p, vv, gi, _, _) in zip(tro, tr):
            q = p + vv * im + V(0, 0, -9.5) * im * im; q[2] = max(q[2], .025); o.location = q; o.rotation_euler = tuple(gi * min(im, .5)); o.scale = (1 if t > TI else 0,) * 3
        pv, pa_ = [], []; nube.hide_render = t <= TI
        for p, vv, r0, op, a in pb:
            fr = (1 - math.exp(-im * 4.2)) / 2.4; q = p + vv * fr * 1.5; R_ = r0 * (.35 + 2.0 * (1 - math.exp(-im * 4))); an = a + im * 1.5; c_, s_2 = math.cos(an), math.sin(an); pv.append(q + np.c_[dv[:, 0] * c_ - dv[:, 2] * s_2, dv[:, 1], dv[:, 0] * s_2 + dv[:, 2] * c_] * R_); pa_.append(al0 * op * float(ss(im, 0, .05)) * (1 - .35 * float(ss(im, .2, .6))))
        pv = np.concatenate(pv); bajo = ss(pv[:, 2], .0, .30); setv(nube, pv); nube.data.attributes['a'].data.foreach_set('value', (np.concatenate(pa_) * bajo).astype(np.float32))
        setv(mot, np.concatenate([p + vv * (1 - math.exp(-im * 2.6)) / 2.6 + V(0, 0, -1.6) * im * im + ivm * (r_ if t > TI else 0) for p, vv, r_ in mo_])); drift(D, t, (0, 0, -.05), .04)
        # la cámara cae con el cartel y rebota con él
        x = min(1, max(0, (t - TR - .02) / (TI - TR))); cz = -2.02 * x * x; tt = max(0, t - TI - .02); cz += .30 * math.exp(-tt * 7) * math.sin(tt * 21) * (tt > 0); K = sc.camera
        if K: K.delta_location = (.03 * math.exp(-tt * 9) * math.sin(tt * 60) * (tt > 0), 0, cz)
    return mover, {'t1': vista((0, -8.55, 3.45), (0, 0, 3.28), (0, -6.9, 3.72), (0, 0, 3.14), foco=(0, -.3, 3.3), foco2=(0, -.4, 3.2), lente=42, f=4)}
