from lib import *
from humano import *
import humano
S = 10.; C0 = V(0, -.05, .33)          # metros del cuerpo -> unidades de la escena
W = lambda p: (np.asarray(p, float) - C0) * S
BURDEOS = (.17, .012, .028); CASTANO = (.050, .022, .010)


class Persona(Humano):
    """Vera: chaqueta de manga larga y moño bajo con raya al medio (igual que en el resto del video)."""
    def _alturas(self):
        a = super()._alturas(); return (*a[:3], a[4] + (a[3] - a[4]) * 2.72, a[4])
    def _recogido(self, r, n, gro, g, ojo):
        from scipy.spatial.transform import Rotation
        fuera = self._choque(False); m = len(r); capa = (.0015 + .0050 * g.random(m))[:, None]; mono = np.array([0, ojo[1] + .172, ojo[2] - .012]); nn = 22; q = r; pt = [r]
        sg = np.where(r[:, 0] > .0, 1., -1.); de = ss(ojo[1] + .13 - r[:, 1], 0, .06) * ss(r[:, 2], ojo[2] + .03, ojo[2] + .07)
        paso = np.c_[sg * (.062 + .012 * g.random(m)), np.maximum(r[:, 1] + .055, ojo[1] + .075), np.full(m, ojo[2] + .048)]
        for i in range(nn - 1):
            k = (de * (1 - ss(i, 3, 11)))[:, None]; meta = paso * k + (mono + g.normal(0, .005, (m, 3))) * (1 - k); q = q + (meta - q) / (nn - 1 - i) * (1 + .8 * k)
            if i < nn - 3: q = fuera(q, capa * min(1, (i + 1) / 3), .4)
            pt.append(q)
        P = [np.stack(pt, 1)]; mc = 5200; cen = mono + [0, .014, 0]; a0, b = g.uniform(0, 6.3, (2, mc, 1)); ra = .025 * np.sqrt(g.uniform(.55, 1, (mc, 1))); t = np.linspace(0, 2.6, nn)[None]
        tor = np.stack([(.022 + ra * np.cos(b + t * .8)) * np.cos(a0 + t), (.022 + ra * np.cos(b + t * .8)) * np.sin(a0 + t), ra * .95 * np.sin(b + t * .8)], -1)
        P.append(tor @ Rotation.from_euler('x', -85, degrees=True).as_matrix().T + cen); return self._cinta(np.concatenate(P), gro)


# ---------- materiales
def at(N, n, s='Fac'): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs[s]
def cristal(N, L, col, op, tinte=(.97, .99, .98), pot=1.7, fuerza=.75, atras=.35, luz=.12, rough=.14, brillo=.05, coat=.8):
    """Vidrio soplado: transparente de frente, canto teñido y opaco. col = color o salida; op = opacidad extra (número o salida)."""
    M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; p = M('POWER', lw.outputs['Facing'], pot)
    ge = N.new('ShaderNodeNewGeometry'); ca = M('SUBTRACT', 1, M('MULTIPLY', ge.outputs['Backfacing'], 1 - atras)); fac = M('MINIMUM', M('MULTIPLY', M('ADD', M('MULTIPLY', p, fuerza), op), ca), .97)
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tinte, 1); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .06; b.inputs['Emission Strength'].default_value = luz
    for q in ('Base Color', 'Emission Color'):
        if isinstance(col, tuple): b.inputs[q].default_value = (*col, 1)
        else: L.new(col, b.inputs[q])
    x = N.new('ShaderNodeMixShader'); L.new(fac, x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2])
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .09; y = N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY', M('ADD', brillo, M('MULTIPLY', p, .10)), ca), y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(gl.outputs[0], y.inputs[2]); return y.outputs[0]
def nuevo(nombre):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); m.cycles.emission_sampling = 'NONE'; return m, N, L, N.new('ShaderNodeOutputMaterial')
def mat_cristal(nombre, col, op=0., attr=None, opa=None, **k):
    m, N, L, o = nuevo(nombre); L.new(cristal(N, L, at(N, attr, 'Color') if attr else col, at(N, opa) if opa else op, **k), o.inputs[0]); return m
def plano(nombre, col, fuerza=1.):
    m, N, L, o = nuevo(nombre); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fuerza; L.new(e.outputs[0], o.inputs[0]); return m


def silueta(luz):
    """Mini silueta de perfil pegada a la cámara, como en las otras escenas de cristal."""
    pf = curve([(.10, .98), (-.22, .93), (-.42, .72), (-.47, .48), (-.50, .34), (-.66, .12), (-.53, .05), (-.55, -.06), (-.50, -.13), (-.53, -.22), (-.46, -.32), (-.44, -.44), (-.20, -.50), (-.12, -.62), (-.16, -.98), (.42, -.98), (.40, -.55), (.52, -.2), (.60, .25), (.72, .52), (.86, .62), (.84, .84), (.62, .86), (.40, .90), (.10, .98)], 120)[:-1] * .46 + [0, .36]
    tr = curve([(-.06, -.06), (-.16, -.16), (-.36, -.34), (-.38, -.62), (-.28, -.92), (.30, -.92), (.36, -.6), (.36, -.3), (.22, -.12), (.18, -.06)], 60); a = np.linspace(0, 2 * np.pi, 72)[:-1]; ob = []; ci = np.c_[np.cos(a), np.sin(a)]
    for nom, p, z, m in (('aro', ci * 1.07, -.02, plano('s0', (.05, .20, .13))), ('disco', ci, 0, plano('s1', (.62, .88, .72))), ('perfil', pf, .02, plano('s2', (.16, .02, .04))), ('tronco', tr, .021, plano('s2b', (.16, .02, .04)))): ob.append(mesh('sil_' + nom, np.c_[p, np.full(len(p), z)], [tuple(range(len(p)))], m, False))
    for x, z, rx, rz in luz:
        for k, c, f, y in ((1.35, (.72, .12, .08), 1., .03), (1, (1, .93, .80), 1.6, .04)): ob.append(mesh('sil_luz', np.c_[ci * [rx * k, rz * k] + [x, z], np.full(len(a), y)], [tuple(range(len(a)))], plano('s3', c, f), False))
    for o in ob:
        for q in ('diffuse', 'glossy', 'shadow', 'transmission'): setattr(o, 'visible_' + q, False)
    return ob
def pega(ob, lente, px=-.355, py=.405, tam=.062, f=2.2):
    c = bpy.context.scene.camera
    if not c: return
    alto = f * 36 / lente
    for o in ob: o.parent = c; o.matrix_parent_inverse.identity(); o.location = (px * alto * 9 / 16, py * alto, -f); o.scale = (tam * alto,) * 3; o.rotation_euler = (0, 0, 0)


# ---------- respiración: UN solo campo mueve costillas, esternón, músculos, pulmones y chaqueta, así nada se despega
def campo(p, k, peso=1.):
    p = np.asarray(p, float); x, y, z = p.T; f = np.clip((.012 - y) / .13, 0, 1.1); l = np.clip(np.abs(x) / .11, 0, 1.2); g = ss(z, .08, .20) * (1 - ss(z, .47, .57)) * k * peso; baja = ss(.475 - z, 0, .14)
    return p + np.stack([x * .19 * baja * g, -.022 * f * g, g * (.013 * f + .012 * l + .10 * (z - .30))], 1)
AX, YC, BY = .101, -.052, .060
def cupula(x, y, k):
    """Altura del diafragma: borde fijo al reborde de las costillas y dos cúpulas (la derecha de Vera, x<0, más alta)."""
    r = np.hypot(x / AX, (y - YC) / BY); psi = np.abs(np.arctan2(x / AX, -(y - YC) / BY)); zr = np.interp(psi, [0, .22, .5, .9, 1.57, 3.15], [.292, .283, .252, .224, .205, .195]); m = np.clip(r, 0, 1) ** 4.5
    c, a, b = .314 - .054 * k, .036 - .024 * k, .021 - .014 * k; d = c + a * np.exp(-((x + .053) / .038) ** 2) + b * np.exp(-((x - .055) / .036) ** 2) - .25 * (y - YC) ** 2 * 10
    return zr * m + d * (1 - m)
def llenar(p, k):
    """Pulmones y bronquios: la base sigue al diafragma y todo sigue a la caja."""
    p = np.asarray(p, float); z0 = cupula(p[:, 0], p[:, 1], 0.); w = np.clip((.465 - p[:, 2]) / (.465 - z0), 0, 1) ** 1.25; q = p.copy(); q[:, 2] += w * (cupula(p[:, 0], p[:, 1], k) - z0); return campo(q, k)


def costillas():
    """12 pares: hueso, cartílago y fibras intercostales. Coordenadas en metros, lado de x>0; el otro es su espejo."""
    a = [.054, .076, .091, .100, .106, .109, .110, .110, .108, .104, .098, .084]; yf = [-.084, -.101, -.108, -.113, -.117, -.118, -.118, -.117, -.115, -.112, -.108, -.10]; yb = [.012, .017, .020, .022, .022, .021, .019, .017, .015, .014, .013, .012]
    te = np.radians([122, 137, 143, 145, 142, 137, 130, 121, 112, 103, 74, 46]); zp = [.474 - .0245 * i for i in range(12)]; ze = [.441, .402, .372, .343, .315, .288, .263, .242, .224, .209, .196, .192]; ns = [.446, .410, .388, .368, .349, .333, .320]
    def rib(i, th):
        s = np.clip(th / te[i], 0, 1.); return np.stack([a[i] * np.sin(th), (yf[i] + yb[i]) / 2 + (yb[i] - yf[i]) / 2 * np.cos(th), zp[i] + (ze[i] - zp[i]) * s ** 1.25], -1)
    hu, ca, fi, fa = [], [], [], []; cart = []
    for i in range(12):
        th = np.linspace(.16, te[i], 46); p = rib(i, th); p = np.r_[[(.013, -.004, zp[i] + .004)], p]; T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; up = np.tile([0, 0, 1.], (len(p), 1)); up -= T * (up * T).sum(1)[:, None]; up /= np.linalg.norm(up, axis=1)[:, None]; n = np.cross(T, up)
        an = np.arange(12) * 2 * np.pi / 12; s = np.linspace(0, 1, len(p)); alto = (.0056 if i else .0062) * (.80 + .25 * ss(s, .1, .5)) * (1 - (.55 if i > 9 else .0) * ss(s, .85, 1)); gr = .0030 * np.ones(len(p))
        v = (p[:, None] + up[:, None] * (np.cos(an)[None, :, None] * alto[:, None, None]) + n[:, None] * (np.sin(an)[None, :, None] * gr[:, None, None])).reshape(-1, 3); _, f = tube(p, .001, 12); v = np.r_[v, [p[-1] + T[-1] * .002]]; m = len(p) - 1; f = np.r_[f, [(m * 12 + j, m * 12 + (j + 1) % 12, len(v) - 1, len(v) - 1) for j in range(12)]]; hu.append((v, f))
        if i < 10:   # cartílago: continúa la costilla y sube al esternón (1-7) o al cartílago de arriba (8-10)
            e, t0 = p[-1], T[-1]; q = V(.0125, -.088 - .030 * i / 6 * 1.05, ns[i]) if i < 7 else cart[i - 1][int(len(cart[i - 1]) * (.40 if i == 7 else .34))] - [0, 0, .003]; l = np.linalg.norm(q - e); t1 = V(-1, -.12, .15 + .10 * i) if i < 7 else V(-.45, -.25, 1.); t1 /= np.linalg.norm(t1); u = np.linspace(0, 1, 26)[:, None]
            c = (2 * u ** 3 - 3 * u ** 2 + 1) * e + (u ** 3 - 2 * u ** 2 + u) * t0 * l * .9 + (3 * u ** 2 - 2 * u ** 3) * q + (u ** 3 - u ** 2) * t1 * l * 1.1; cart.append(c); ca.append(tube(c, np.linspace(.0050, .0043, 26), 10))
    g = np.random.default_rng(8)
    for i in range(11):
        m = 62 if i < 9 else 44; fin = min(te[i], te[i + 1]); th = np.linspace(.22, fin * .985, m)
        for k, h in enumerate(th):
            d = .055 + .02 * g.random(); A = rib(i, np.array([h]))[0] - [0, 0, .0045]; B = rib(i + 1, np.array([min(h + d, te[i + 1])]))[0] + [0, 0, .0045]; M_ = (A + B) / 2 + (A - [0, YC, A[2]]) * [.02, .02, 0]; de = float(1 - .32 * ss(h, 1.35, 2.0)); fi.append(tube(curve([A, M_, B], 6), V(.8, 1, 1.12, 1.12, 1, .8) * .00165 * de, 6)); fa.append(np.full(36, g.uniform(.8, 1.2)))
    esp = lambda L_: join(L_ + [(v * [-1, 1, 1], np.asarray(f)[:, ::-1]) for v, f in L_]); return esp(hu), esp(ca), esp(fi), np.tile(np.concatenate(fa), 2)


def pulmon(s, h):
    """s=-1 derecho de Vera (3 lóbulos), s=1 izquierdo (2 lóbulos y muesca del corazón)."""
    lo = V(-.112 if s < 0 else .004, -.125, .20); P = grid(lo, V(-.004 if s < 0 else .112, .025, .505), h); X, Y, Z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    ax = np.interp(Z, [.19, .24, .30, .345, .385, .42, .45, .475, .492, .50], [.094, .099, .101, .097, .087, .073, .058, .043, .024, .012]); yf = np.interp(Z, [.2, .3, .36, .42, .46, .495], [-.107, -.109, -.102, -.083, -.062, -.036]); yb = np.interp(Z, [.2, .40, .46, .495], [.010, .013, .006, -.012]); c, b = (yf + yb) / 2, (yb - yf) / 2
    F = (np.hypot(X / ax, (Y - c) / b) - 1) * np.minimum(ax, b) * .85; mx = lambda a, b_, k: -smin(-a, -b_, k)
    med = np.interp(Z, [.2, .30, .40, .46, .50], [.019, .019, .017, .015, .014]); F = mx(F, med - X, .014)
    if s > 0: F = mx(F, -ball(P, (.020, -.088, .318), (.047, .055, .048)), .008)
    F = mx(F, cupula(P[..., 0], Y, 0.) + .004 - Z, .006)
    obl = Z - (.408 + 1.0 * Y + .55 * (X - .05)); hor = Z - (.374 + .10 * (X - .05)); L_ = np.where(obl < 0, 2, 0)
    cor = np.abs(obl) * .66
    if s < 0: cor = np.minimum(cor, np.where(obl > 0, np.abs(hor), 9)); L_ = np.where((obl > 0) & (hor < 0), 1, L_)
    F = mx(F, .0022 - cor, .0035); F = F + banda(F.shape, .0050, h, 3) * .00022
    v, f = iso(F.astype(np.float32), lo, h); return v, f, samp(L_.astype(np.float32), v, lo, h)


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 28; hh = .0019 if not Q else .0026
    # fondo: menta muy pálido con centro blanco perla, siempre detrás (por pantalla); la luz ambiente es aparte
    world((.80, .92, .84), .55); T = sc.world.node_tree; N, L = T.nodes, T.links; bg = next(n for n in N if n.type == 'BACKGROUND'); M = lambda *x: nodo_mat(N, L, *x); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sp.inputs[0])
    d = M('SQRT', M('ADD', M('POWER', M('SUBTRACT', sp.outputs[0], .5), 2), M('MULTIPLY', M('POWER', M('SUBTRACT', sp.outputs[1], .56), 2), 1.5))); r = N.new('ShaderNodeValToRGB'); L.new(d, r.inputs[0]); e = r.color_ramp.elements; e[0].position = .06; e[0].color = (.95, 1.0, .90, 1); e[1].position = .72; e[1].color = (.14, .42, .27, 1); q = e.new(.36); q.color = (.42, .76, .56, 1)
    b2 = N.new('ShaderNodeBackground'); L.new(r.outputs[0], b2.inputs[0]); b2.inputs[1].default_value = .95; lp = N.new('ShaderNodeLightPath'); x = N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], x.inputs[0]); L.new(bg.outputs[0], x.inputs[1]); L.new(b2.outputs[0], x.inputs[2]); L.new(x.outputs[0], next(n for n in N if n.type == 'OUTPUT_WORLD').inputs[0])
    # --- Vera
    h = Persona(genero=0, edad=.32, rasgos=(.55, .25, .2), tono='trigueno', pelo='recogido', color_pelo=CASTANO, iris=(.13, .06, .02), ropa=BURDEOS, pantalon=BURDEOS, centro='spine05', escala=S); D = humano._datos(); fijo = h.cab[h.ic] - C0
    piel, us = h.partes[0]; z = h.v0[us][:, 2]; ch, B = next((o, u) for o, u in h.partes if o.name.startswith('camiseta')); pc = B @ h.v0
    ib = [i for i, n in enumerate(h.hue) if n[:-2] in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist')]; br = B @ (h.w * np.isin(h.wi, ib)).sum(1); quieto = 1 - ss(br, .25, .9)
    for o, _ in h.partes:
        if o.name.startswith(('pantalon', 'zapato')): o.hide_render = True
    cer = lambda o, n, a: o.data.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32))
    cer(piel, 'vid', 1 - ss(z, .505, .570)); cer(piel, 'ope', .04 * ss(z, .42, .47)); cer(piel, 'hay', ss(z, .425, .455) * (1 - ss(np.abs(h.v0[us][:, 0]), .070, .100)))
    m = piel.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; o_ = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); carne = o_.inputs[0].links[0].from_socket; vi = cristal(N, L, (.09, .30, .25), at(N, 'ope'), pot=1.5, fuerza=.8)
    y0 = N.new('ShaderNodeMixShader'); L.new(at(N, 'hay'), y0.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], y0.inputs[1]); L.new(vi, y0.inputs[2]); y1 = N.new('ShaderNodeMixShader'); L.new(at(N, 'vid'), y1.inputs[0]); L.new(carne, y1.inputs[1]); L.new(y0.outputs[0], y1.inputs[2]); L.new(y1.outputs[0], o_.inputs[0]); piel.visible_shadow = False
    P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); P_.inputs['Coat Weight'].default_value = .14; P_.inputs['Coat Roughness'].default_value = .22
    # chaqueta de cristal burdeos: solo el borde (solapas) es casi opaco; la abertura en V se abre cuando salta el botón
    for k in [k for k in ch.modifiers if k.name.startswith(('tela', 'arrugas'))]: ch.modifiers.remove(k)
    for n, a in (('px', np.abs(pc[:, 0])), ('pz', pc[:, 2]), ('fr', (pc[:, 1] < -.03) * (1 - ss(br, .3, .6)))): cer(ch, n, a)
    m, N, L, o_ = nuevo('chaqueta'); M = lambda *x: nodo_mat(N, L, *x); va = lambda n, v: (lambda q: (setattr(q, 'name', n), setattr(q.outputs[0], 'default_value', v), q.outputs[0])[2])(N.new('ShaderNodeValue')); Z0, AB = va('Z0', .19), va('AB', .5)
    dv = M('SUBTRACT', M('MINIMUM', M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', at(N, 'pz'), Z0), 0), AB), M('ADD', .064, M('MULTIPLY', M('SUBTRACT', at(N, 'pz'), .20), .13))), at(N, 'px')); den = M('MULTIPLY', M('GREATER_THAN', dv, 0), at(N, 'fr')); ba = M('MULTIPLY', M('MULTIPLY', M('GREATER_THAN', dv, -.027), M('LESS_THAN', dv, 0)), at(N, 'fr')); filo = M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', M('ADD', dv, .0262)), .0012), at(N, 'fr')); f2 = M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', M('ADD', dv, .0015)), .0016), at(N, 'fr'))
    opa = M('ADD', M('ADD', .40, M('MULTIPLY', ba, .30)), M('MULTIPLY', M('ADD', filo, f2), .5)); vc = cristal(N, L, (.20, .008, .026), opa, tinte=(1, .90, .91), pot=1.25, fuerza=.95, atras=.22, luz=.10, brillo=.012, rough=.38, coat=.12); cl = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeMixShader'); L.new(den, x.inputs[0]); L.new(vc, x.inputs[1]); L.new(cl.outputs[0], x.inputs[2]); L.new(x.outputs[0], o_.inputs[0]); ch.data.materials[0] = m; ch.visible_shadow = False; nch = N
    # --- huesos de porcelana mate
    po = dict(bump=((7, .10, 'n'), (45, .07, 'n')), rough=.50, coat=.15, sss=.10, sssr=(.10, .07, .05), rim=((1, .90, .78), .14, 3)); MP = mat('porcelana', (.74, .63, .48), var=(3, .08), **po); MC = mat('cartilago', (.42, .60, .56), rough=.22, coat=.7, rim=((.8, 1, .92), .30, 2.4)); mov = []
    (hv, hf), (cv, cf), (iv, if_), tn = costillas(); mov += [(mesh('costillas', W(hv), hf, MP), hv), (mesh('cartilagos', W(cv), cf, MC), cv)]
    MG = mat('goma', attr='Col', rough=.30, coat=.45, rim=((1, .45, .32), .22, 2.6)); mov.append((mesh('intercostales', W(iv), if_, MG, attrs={'Col': V(.46, .085, .062) * tn[:, None]}), iv))
    lo = V(-.03, -.14, .275); P = grid(lo, V(.03, -.06, .475), .0016); e_ = np.array([1, 1.9, 1], np.float32); Pq = P * e_; F = cadena(Pq, [V(*p) * e_ for p in ((0, -.088, .448), (0, -.096, .424), (0, -.103, .404), (0, -.112, .37), (0, -.118, .332), (0, -.118, .312))], [.0175, .0165, .0110, .0115, .0135, .0085], 22, .006); F = smin(F, cone(Pq, V(0, -.118, .315) * e_, V(0, -.116, .290) * e_, .006, .0035), .005)
    for s in (1, -1): F = smin(F, cone(Pq, V(s * .008, -.088, .447) * e_, V(s * .017, -.088, .449) * e_, .009, .008), .006)
    ev, ef = iso(F.astype(np.float32), lo, .0016); mov.append((mesh('esternon', W(ev), ef, mat_cristal('est', (.74, .63, .48), op=.24, pot=1.3, fuerza=.62, luz=.10, rough=.4, brillo=.01)), ev))
    ve = []
    for i in range(20):   # columna
        c = V(0, -.006 - .020 * max(0, (.50 - .47) * 0 + (i < 6) * (6 - i) / 6), .600 - .0235 * i); g_ = .0026; l_ = c - [.036, .03, .018]; P = grid(l_, c + [.036, .045, .018], g_); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); F = np.maximum(ball(A, c, (.0150, .0135, .03)), np.abs(P[..., 2] - c[2]) - .0088); F = smin(F, cone(A, c + V(.008, .014, 0), c + V(.027, .022, .002), .0052, .0036), .004); F = smin(F, cone(A, c + V(0, .02, 0), c + V(0, .036, -.010), .005, .003), .004); ve.append(iso(F.astype(np.float32), l_, g_))
    vv, vf = join(ve); mesh('vertebras', W(vv), vf, MP); mesh('discos', *tube(W([(0, -.008 - .020 * max(0, (.5 - .0235 * i / .1175 * .1 - .36)) * 0, .600 - .0235 * i) for i in range(20)][5:]), .115, 16), mat('discos', (.18, .38, .28), rough=.35, coat=.4))
    pose0 = {**POSES['sentado'], 'upperarm01.L': (6, 40, 0), 'upperarm01.R': (6, -40, 0), 'lowerarm01.L': (-45, 10, 0), 'lowerarm01.R': (-45, -10, 0)}; h.poner(pose0, mover=fijo); hb = []; cb = []
    for s, l in ((1, 'L'), (-1, 'R')):
        a, b = h.punto(f'upperarm01.{l}') / S + C0, h.punto(f'lowerarm01.{l}') / S + C0; a = a + [s * .006, 0, .004]; lo = np.minimum(a, b) - .035; P = grid(lo, np.maximum(a, b) + .035, .0035); F = smin(smin(cone(P, a, b, .0085, .0080), ball(P, a, .0185), .012), ball(P, b, (.021, .011, .013)), .012); hb.append(iso(F.astype(np.float32), lo, .0035))
        acr = a + [s * .004, .008, .028]; cb.append(tube(curve([(s * .014, -.088, .463), (s * .050, -.090, .466), (s * .095, -.062, .474), acr], 30), np.interp(np.linspace(0, 1, 30), [0, .12, .5, .9, 1], [.0085, .0062, .0052, .0062, .0075]), 12))
        lo = V(min(s * .03, s * .18), .0, .28); P = grid(lo, V(max(s * .03, s * .18), .06, .50), .0035); u_ = V(s * .055, .034, .430), V(s * .066, .034, .305), V(s * .135, .010, .425); F = None   # escápula: lámina triangular
        for p0, p1 in ((u_[0], u_[1]), (u_[1], u_[2]), (u_[0], u_[2]), ((u_[0] + u_[2]) / 2, u_[1]), ((u_[0] * .7 + u_[1] * .3), u_[2]), ((u_[0] * .4 + u_[1] * .6), (u_[2] * .5 + u_[1] * .5))): q = cone(P, p0, p1, .006, .0055); F = q if F is None else smin(F, q, .010)
        F = smin(F, cone(P, (s * .06, .040, .425), acr + [0, .006, -.002], .005, .0065), .006); hb.append(iso(F.astype(np.float32), lo, .0035))
    mesh('hombros', *(lambda q: (W(q[0]), q[1]))(join(hb)), MP); q = join(cb); mov.append((mesh('claviculas', W(q[0]), q[1], MP), q[0]))
    # --- pulmones de vidrio fino: rosa grisáceo que se vuelve perla cuando llega el aire
    gan = np.random.default_rng(4); pul = []; per = []; tono = V((.50, .19, .20), (.60, .30, .27), (.36, .13, .17)); hil = {-1: V(-.030, -.047, .375), 1: V(.034, -.047, .370)}
    m, N, L, o_ = nuevo('pulmon'); M = lambda *x: nodo_mat(N, L, *x); FR = N.new('ShaderNodeValue'); FR.name = 'FR'; mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = -.10; mr.inputs[2].default_value = .22; L.new(M('SUBTRACT', FR.outputs[0], at(N, 'dist')), mr.inputs[0])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 95; L.new(at(N, 'rest', 'Vector'), vo.inputs['Vector']); re = N.new('ShaderNodeMapRange'); re.inputs[1].default_value = .0; re.inputs[2].default_value = .10; re.inputs[3].default_value = .62; re.inputs[4].default_value = 1.; L.new(vo.outputs[0], re.inputs[0])
    mi = N.new('ShaderNodeMix'); mi.data_type = 'RGBA'; L.new(mr.outputs[0], mi.inputs[0]); L.new(at(N, 'Col', 'Color'), mi.inputs[6]); mi.inputs[7].default_value = (.92, .78, .70, 1); vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L.new(mi.outputs[2], vm.inputs[0]); L.new(re.outputs[0], vm.inputs['Scale'])
    L.new(cristal(N, L, vm.outputs[0], M('ADD', .40, M('MULTIPLY', mr.outputs[0], -.08)), tinte=(1, .95, .93), pot=1.3, fuerza=.65, atras=.15, luz=.22, rough=.22), o_.inputs[0]); mpu = m
    for s in (-1, 1):
        v, f, lob = pulmon(s, hh); di = np.linalg.norm((v - hil[s]) * [1.1, .7, 1], axis=1) / .15; o = mesh('pulmon', W(v), f, mpu, attrs={'Col': tono[np.clip(np.round(lob).astype(int), 0, 2)], 'dist': di}); o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype(np.float32).ravel()); o.visible_shadow = False; pul.append((o, v))
        nv = np.zeros((len(v), 3), np.float32); o.data.vertices.foreach_get('normal', nv.ravel()) if False else None; nn_ = np.empty(len(v) * 3, np.float32); o.data.vertices.foreach_get('normal', nn_); nv = nn_.reshape(-1, 3); fue = ((v - v.mean(0)) * nv).sum(); print('normales hacia fuera:', bool(fue > 0)); nv = nv * np.sign(fue); cand = gan.permutation(len(v))[:9000]; q = v[cand] - nv[cand] * gan.uniform(.0050, .015, (len(cand), 1)); ok = []; arb = {}
        q = q[(q[:, 2] > cupula(q[:, 0], q[:, 1], 0.) + .007) & (np.hypot(q[:, 0] / AX, (q[:, 1] - YC) / BY) < .96)]   # en el borde fino de la base se salían por debajo del diafragma
        for i, p in enumerate(q):   # perlas que no se pisan
            c = tuple((p // .0074).astype(int))
            if c in arb: continue
            arb[c] = 1; ok.append(i)
        q = q[ok]; per.append(np.c_[q, np.linalg.norm((q - hil[s]) * [1.1, .7, 1], axis=1) / .15, gan.uniform(.0022, .0038, len(q))])
    per = np.concatenate(per); iv_, if2 = ico(2); npe = len(per); MPE = mat('perla', (.86, .82, .74), rough=.14, coat=1, rim=((1, .88, .86), .35, 2), emit=lambda N, L, c: (.20, (1, .93, .84))); operl = mesh('perlas', np.zeros((npe * len(iv_), 3)), (if2[None] + np.arange(npe)[:, None, None] * len(iv_)).reshape(-1, 3), MPE); operl.visible_shadow = False
    # --- tráquea, dos bronquios y ramas a cada lóbulo
    ca = V(0, -.047, .404); tra = curve([(0, -.062, .612), (0, -.060, .56), (0, -.052, .48), ca], 60); ram = [(tra, .0088, .0082)]; dest = {-1: [(-.055, -.066, .418), (-.056, -.086, .356), (-.062, -.012, .345)], 1: [(.053, -.068, .418), (.064, -.012, .340)]}; rutas = []
    for s in (-1, 1):
        ram.append((curve([ca + [0, 0, .004], ca * .5 + hil[s] * .5 + [s * -.001, 0, .001], hil[s]], 16), .0070 if s < 0 else .0062, .0056 if s < 0 else .0052))
        for q in dest[s]:
            q = V(*q); c = curve([hil[s], (hil[s] + q) / 2 + [s * .004, 0, .003], q], 14); ram.append((c, .0050, .0034)); rutas.append(np.r_[tra, ram[-1][0] * 0 + c] if False else np.r_[tra, curve([ca, hil[s]], 12), c])
            for j in range(4): e1 = q + V(s * gan.uniform(-.004, .026), gan.uniform(-.018, .018), gan.uniform(-.026, .024)); e1[2] = max(e1[2], float(cupula(e1[:1], e1[1:2], 0.)[0]) + .012); ram.append((curve([q, (q + e1) / 2 + gan.normal(0, .002, 3), e1], 8), .0030, .0014))
    av, af = join([tube(c, np.linspace(a, b, len(c)), 16) for c, a, b in ram]); via = mesh('via', W(av), af, mat_cristal('via', (.10, .36, .34), op=.16, pot=1.3, fuerza=.9, luz=.10)); via.visible_shadow = False; pul.append((via, av))
    an = np.linspace(-2.35, 2.35, 22); ar = []
    for i in range(17): c = tra[3 + int(i * 3.35)]; ar.append(tube(np.c_[c[0] + .0094 * np.sin(an), c[1] - .0094 * np.cos(an), np.full(22, c[2])], .0019, 8))
    q = join(ar); pul.append((mesh('anillos', W(q[0]), q[1], mat_cristal('ani', (.55, .72, .64), op=.55, luz=.12)), q[0]))
    rl = [(lambda s_: (c, s_ / s_[-1], s_[-1]))(np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]) for c in rutas]; NF = 330; fl = np.c_[np.arange(NF) % len(rl), gan.random(NF), gan.normal(0, 1, (NF, 2)), gan.uniform(.0019, .0032, NF)]; ofl = mesh('flujo', np.zeros((NF * len(iv_), 3)), (if2[None] + np.arange(NF)[:, None, None] * len(iv_)).reshape(-1, 3), MPE); ofl.visible_shadow = False
    # --- corazón de cristal cereza en su muesca y esternocleidomastoideos de goma
    lo = V(-.03, -.115, .275); P = grid(lo, V(.066, -.03, .395), .0022); F = smin(ball(P, (.012, -.078, .340), (.031, .024, .030)), cone(P, (.012, -.080, .335), (.040, -.092, .312), .024, .011), .012); F = smin(F, cone(P, (.002, -.072, .355), (-.002, -.066, .388), .011, .009), .008); F = smin(F, cone(P, (.012, -.080, .36), (.022, -.070, .384), .010, .008), .008); v, f = iso(F.astype(np.float32), lo, .0022); co = mesh('corazon', W(v), f, mat_cristal('cora', (.42, .012, .022), op=.50, pot=1.3, fuerza=.6, luz=.12)); pul.append((co, v)); co.visible_shadow = False
    # --- diafragma: lámina de goma con centro tendinoso claro
    nr, nf = 44, 140; rr, ff = np.meshgrid(np.linspace(0, 1, nr) ** .8, np.arange(nf) * 2 * np.pi / nf, indexing='ij'); dx, dy = rr * AX * np.sin(ff), YC - rr * BY * np.cos(ff); i, j = np.meshgrid(np.arange(nr - 1), np.arange(nf), indexing='ij'); k = (j + 1) % nf; df = np.stack([i * nf + j, (i + 1) * nf + j, (i + 1) * nf + k, i * nf + k], -1).reshape(-1, 4)
    ten = 1 - ss(rr + .07 * np.sin(ff * 3 + 1.57), .34, .52); est = .80 + .28 * (.5 + .5 * np.sin(ff * 70 + 2 * np.sin(ff * 9))) ; col = (V(.52, .062, .045) * est[..., None]) * (1 - ten[..., None]) + V(.78, .44, .33) * ten[..., None]; dia = mesh('diafragma', np.zeros((nr * nf, 3)), df, mat('dia', attr='Col', rough=.28, coat=.5, bump=((30, .08, 'n'),), rim=((1, .55, .38), .30, 2.2)), attrs={'Col': col.reshape(-1, 3)}); so = dia.modifiers.new('g', 'SOLIDIFY'); so.thickness = .045
    pil = mesh('pilares', *(lambda q: (W(q[0]), q[1]))(join([tube(curve([(s * .020, .000, .232), (s * .013, -.018, .205), (s * .009, -.021, .150)], 16), np.linspace(.0075, .0035, 16), 10) for s in (1, -1)])), MG if False else mat('pilar', (.50, .07, .05), rough=.3, coat=.4))
    ecm = mesh('ecm', *(lambda q: (W(q[0]), q[1]))(join([tube(np.zeros((24, 3)) + np.linspace(0, 1, 24)[:, None], .05, 12)] * 2)), mat('ecm', (.46, .085, .062), rough=.3, coat=.45, rim=((1, .45, .32), .22, 2.6)))
    # --- botón de nácar y borlitas de hilo
    a = np.linspace(0, 2 * np.pi, 49)[:-1]; pr = [(0, .012), (.075, .010), (.098, .030), (.118, .030), (.128, .010), (.118, -.020), (0, -.024)]; bv = np.concatenate([np.c_[r_ * np.cos(a), np.full(48, -z_), r_ * np.sin(a)] for r_, z_ in pr]); i, j = np.meshgrid(np.arange(len(pr) - 1), np.arange(48), indexing='ij'); k = (j + 1) % 48; bf = np.stack([i * 48 + j, i * 48 + k, (i + 1) * 48 + k, (i + 1) * 48 + j], -1).reshape(-1, 4); bot = mesh('boton', bv, bf, mat('nacar', (.30, .020, .035), rough=.18, coat=1, rim=((1, .6, .5), .35, 2)))
    for x_, z_ in ((.032, .032), (-.032, .032), (.032, -.032), (-.032, -.032)): o = mesh('ojal', *tube([(0, -.020, 0), (0, -.0135, 0)], .0135, 12), mat('oj', (.03, .004, .006))); w_ = mesh('oj2', np.c_[.014 * np.cos(a) + x_, np.full(48, -.0135), .014 * np.sin(a) + z_], [tuple(range(48))], o.data.materials[0], False); w_.parent = bot; bpy.data.objects.remove(o)
    hil_ = mesh('hilo', *tube(np.zeros((14, 3)) + np.linspace(0, 1, 14)[:, None], .009, 6), mat('hilo', (.45, .05, .06), rough=.7))
    # --- lágrima de vidrio
    gv, gf = ico(4); gv = gv * [1, .72, 1]; gv[:, 2] = np.where(gv[:, 2] > 0, gv[:, 2] * 1.55, gv[:, 2]); gv[:, :2] *= (1 - .42 * ss(gv[:, 2], .1, 1.5))[:, None]; lag = mesh('lagrima', gv, gf, mat_cristal('lag', (.12, .42, .52), op=.20, tinte=(.86, .97, 1), pot=1.1, fuerza=.75, luz=.35, rough=.05, brillo=.16)); est_ = mesh('estela', *tube(np.zeros((26, 3)) + np.linspace(0, 1, 26)[:, None], .02, 10), mat_cristal('estl', (.75, .92, .95), op=.18, luz=.35, rough=.05, brillo=.2))
    ojo = h.ojo[0]; cam_ = curve([(ojo[0] + .010, -.118, ojo[2] - .013), (ojo[0] + .014, -.120, ojo[2] - .030), (ojo[0] + .015, -.118, ojo[2] - .048), (ojo[0] + .012, -.115, ojo[2] - .066)], 26); from_ = cKDTree(h.v0[us][:, [0, 2]][(h.v0[us][:, 1] < -.07)]); idx = np.where(h.v0[us][:, 1] < -.07)[0]; dd, kk = from_.query(cam_[:, [0, 2]], 5); kk = idx[kk]; pw = 1 / (dd + .002) ** 2; pw /= pw.sum(1)[:, None]
    # --- luces: ventana de las 4 de la tarde, contraluz que recorta en la cima
    area((-4.5, -6.5, 4.5), (0, 0, .5), 3.4, 430, (1, .88, .70)); area((4.8, -5, 1.0), (0, 0, 0), 3, 230, (.86, 1, .93)); area((0, -4.5, -4), (0, 0, .5), 3, 70, (1, .86, .76)); k1 = area((-3.2, 4.2, 4.0), (0, 0, 1.6), 1.6, 300, (1, .80, .50)); k2 = area((3.6, 3.6, 3.2), (0, 0, 1.6), 1.6, 300, (1, .88, .66))
    vm_, N, L, o_ = nuevo('ventana'); M = lambda *x: nodo_mat(N, L, *x); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); X_, Y_ = M('ABSOLUTE', sp.outputs[0]), M('ABSOLUTE', sp.outputs[1]); su = lambda a, k: M('MINIMUM', M('MAXIMUM', M('MULTIPLY', a, k), 0), 1); dentro = M('MULTIPLY', M('MULTIPLY', su(M('SUBTRACT', 1.05, X_), 2.6), su(M('SUBTRACT', 1.65, Y_), 2.6)), M('MULTIPLY', su(M('SUBTRACT', X_, .02), 6), su(M('SUBTRACT', M('PINGPONG', M('ADD', sp.outputs[1], .8), .8), .02), 6))); e1 = N.new('ShaderNodeEmission'); e1.inputs[0].default_value = (1, .74, .34, 1); e1.inputs[1].default_value = 1.15; ta = N.new('ShaderNodeBsdfTransparent'); vf_ = N.new('ShaderNodeValue'); vf_.name = 'K'; x = N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY', dentro, vf_.outputs[0]), x.inputs[0]); L.new(ta.outputs[0], x.inputs[1]); L.new(e1.outputs[0], x.inputs[2]); L.new(x.outputs[0], o_.inputs[0])
    ven = mesh('ventana', [(-1.1, -1.7, 0), (1.1, -1.7, 0), (1.1, 1.7, 0), (-1.1, 1.7, 0)], [(0, 1, 2, 3)], vm_, False); ven.visible_shadow = False; ven.scale = (4.4,) * 3; look(ven, (-3.6, 13, 9.5), (0, -4, 0)); po_ = dust(60, (-2.4, -2.5, -2.5), (2.4, 2.5, 5), .010, (1, .90, .62), 1.4); sil = silueta([(0, -.50, .26, .28)]); ih = h.hue.index('head')

    def mover(t, u, toma):
        t1 = toma == 't1'; k = float(ss(t, .06, .98)); k = k + .03 * math.sin(t * 26) * float(ss(t, .75, 1.0)) * (1 - float(ss(t, 1.0, 1.6))) + .012 * math.sin(t * 9) * float(ss(t, 1.05, 1.2)); ab = float(ss(t, .15, 1.0)); fr = -.10 + 1.55 * float(ss(t, -.05, .92))
        for o, v in mov: setv(o, W(campo(v, k)))
        for o, v in pul: setv(o, W(llenar(v, k)))
        mpu.node_tree.nodes['FR'].outputs[0].default_value = fr
        r = per[:, 4] * ss(fr - per[:, 3], -.06, .10) * (1 + .12 * k); c = W(llenar(per[:, :3] + .0006 * np.stack([np.sin(t * 7 + per[:, 0] * 900), np.cos(t * 6 + per[:, 1] * 700), np.sin(t * 8 + per[:, 2] * 800)], 1), k)); setv(operl, (c[:, None] + iv_[None] * (r * S)[:, None, None]).reshape(-1, 3))
        s = (fl[:, 1] + t * (1.15 if t1 else 1.15)) % 1; pt = np.empty((NF, 3))
        for n, (c, s_, l) in enumerate(rl):
            q = fl[:, 0] == n; pt[q] = np.stack([np.interp(s[q], s_, c[:, d]) for d in range(3)], 1)
        rf = fl[:, 4] * ss(s, 0, .05) * (1 - ss(s, .9, 1)) * (1 - .3 * ss(s, .5, .9)) * (1 - float(ss(t, .95, 1.35))); pt += np.c_[fl[:, 2] * .0024, fl[:, 3] * .0022, 0 * s] * (1 - .5 * ss(s, .55, .8))[:, None]; setv(ofl, (W(llenar(pt, k))[:, None] + iv_[None] * (rf * S)[:, None, None]).reshape(-1, 3))
        dz = cupula(dx.ravel(), dy.ravel(), k); setv(dia, W(campo(np.c_[dx.ravel(), dy.ravel(), dz], k)))
        # cara: bostezo hasta el límite, ojos apretados
        ap = float(ss(t, .5, 1.25)); tem = float(ss(t, 1.0, 1.2)) * math.sin(t * 31) * .25; h.poner({**pose0, 'neck01': (-3 - 9 * ab, 0, 0), 'head': (-2 - 11 * ab + tem, 0, tem), 'jaw': (11 + 12 * ab, 0, 0)}, {'eye-left-closure': .35 + .65 * ap, 'eye-right-closure': .35 + .65 * ap, 'eyebrows-left-down': ap, 'eyebrows-right-down': ap, 'nose-compression': .55 * ap, 'nose-left-elevation': .5 * ap, 'nose-right-elevation': .5 * ap, 'mouth-open': .18 * ab}, mirada=(0, -40, 6), mover=fijo)
        co_ = np.empty(len(pc) * 3, np.float32); ch.data.vertices.foreach_get('co', co_); q = co_.reshape(-1, 3) / S + C0; setv(ch, W(campo(q, k * 1.04, quieto)))
        co_ = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co_); q = co_.reshape(-1, 3) / S + C0; pz = campo(q, k, 1 - ss(z, .47, .55)); setv(piel, W(pz))
        # músculos del cuello: de detrás de la oreja al esternón, estirados
        tv = []
        for sg in (1, -1):
            a_ = V(sg * .047, -.008, .625); a_ = h.R[ih] @ a_ + h.t[ih] + h.des + C0; b_ = campo([(sg * .011, -.090, .458)], k)[0]; c = curve([a_, a_ * .5 + b_ * .5 + [-sg * .002, .004, 0], b_], 24); tv.append(tube(W(c), np.interp(np.linspace(0, 1, 24), [0, .2, .55, .9, 1], [.05, .085, .098 - .02 * ab, .05, .035]), 12)[0])
        setv(ecm, np.concatenate(tv))
        # botón: aguanta, se separa la chaqueta y sale disparado hacia arriba y hacia la cámara
        tp = .30; so_ = float(ss(t, tp, tp + .32)); nch['Z0'].outputs[0].default_value = .185 - .13 * so_; nch['AB'].outputs[0].default_value = .50 + .16 * so_; b0 = W(campo([(0, -.158, .178)], k)[0][None])[0]; dt = max(0, t - tp); te_ = float(ss(t, .12, tp)) * (t < tp); bot.scale = (1.35,) * 3; bot.location = b0 + V(1.0 * dt, -4.4 * dt, 5.0 * dt - 4.0 * dt * dt) + V(.012 * math.sin(t * 90), -.03, 0) * te_; bot.rotation_euler = (.9 * math.sin(dt * 7), 7 * dt, .7 * math.sin(dt * 5)); bot.hide_render = not t1
        for o in bot.children: o.hide_render = not t1
        p1 = V(*bot.location); lar = min(1, dt / .25); setv(hil_, tube(curve([p1 + [0, .05, 0], p1 + [-.10 * lar - .01, .20 * lar + .06, -.14 * lar], p1 + [-.03 * lar - .02, .42 * lar + .08, -.24 * lar], p1 + [-.20 * lar - .02, .55 * lar + .10, -.36 * lar - .01]], 14), .010, 6)[0]); hil_.hide_render = not t1
        # lágrima
        cr = (pz[kk] * pw[..., None]).sum(1); cr = gaussian_filter(cr, (1.2, 0), mode='nearest') + [.0, -.0014, 0]; a_ = float(ss(t, 1.10, 2.05)); fi_ = a_ * .93; ii = np.linspace(0, 1, 26); pos = V(*[np.interp(fi_, ii, cr[:, d]) for d in range(3)]); cre = .55 + .45 * float(ss(t, 1.05, 1.5)); cu = .10 * math.sin(max(0, t - 2.0) * 22) * math.exp(-max(0, t - 2.0) * 4)
        setv(lag, W(pos + [0, -.0012, -.001])[None] + gv * .075 * cre * [1 - cu, 1, 1 + cu + .25 * float(ss(t, 1.9, 2.2))]); q = np.stack([np.interp(ii * fi_, ii, cr[:, d]) for d in range(3)], 1) + np.linspace(0, 1e-5, 26)[:, None]; setv(est_, tube(W(q), np.linspace(.010, .040, 26), 10)[0])
        for o in (lag, est_): o.hide_render = t1
        e = 0. if t1 else 1.; k1.data.energy = 300 + 900 * float(ss(t, .7, 1.2)); k2.data.energy = 260 + 500 * float(ss(t, .7, 1.2)); vm_.node_tree.nodes['K'].outputs[0].default_value = .85 * e; ven.hide_render = t1
        pega(sil, 50); drift(po_, t, (0, 0, .05), .04)
    return mover, {'t1': vista((0, -8.6, 1.9), (0, 0, 1.25), (0, -7.5, .3), (0, 0, .22), foco=(0, -.6, .8), foco2=(0, -.6, 0), lente=50, f=5), 't2': vista((1.15, -6.0, -.25), (0, -.3, 2.55), (.85, -5.3, .0), (.05, -.3, 2.85), foco=(0, -.9, 3), foco2=(0, -.9, 3.1), lente=50, f=3.2)}
