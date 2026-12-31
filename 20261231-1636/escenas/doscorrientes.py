from lib import *
from humano import *
import humano
BURDEOS = (.17, .012, .028); GRIS = (.215, .225, .245); CREMA = (.74, .62, .42); CASTANO = (.050, .022, .010); LILA = (.30, .045, .92); CIRUELA = (.13, .008, .045)
E = 27.; X0 = 3.42          # la cabeza mide unas 7 unidades; cada una a ±X0, con la nariz hacia la línea central
CANAL = [(0, .12, .75), (0, .30, .25), (0, .50, -.25), (0, .62, -1.0), (0, .80, -2.0), (0, 1.08, -3.0), (0, 1.36, -4.0), (0, 1.58, -5.0), (0, 1.68, -6.2), (0, 1.66, -8.0), (0, 1.5, -10.0)]
CEN = V(0, -.02, 1.86); RAD = V(1.56, 1.96, 1.54)


class Persona(Humano):
    """Vera: manga larga con solapas, raya al medio y moño bajo."""
    def _alturas(self):
        a = super()._alturas(); return (*a[:3], a[4] + (a[3] - a[4]) * 2.72, a[4])
    def _recogido(self, r, n, gro, g, ojo):
        from scipy.spatial.transform import Rotation
        r, n, gro = r[::2], n[::2], gro * 1.35; fuera = self._choque(False); m = len(r); capa = (.0015 + .0050 * g.random(m))[:, None]; mono = np.array([0, ojo[1] + .172, ojo[2] - .012]); nn = 22; q = r; pt = [r]
        sg = np.where(r[:, 0] > .0, 1., -1.); de = ss(ojo[1] + .13 - r[:, 1], 0, .06) * ss(r[:, 2], ojo[2] + .03, ojo[2] + .07); paso = np.c_[sg * (.062 + .012 * g.random(m)), np.maximum(r[:, 1] + .055, ojo[1] + .075), np.full(m, ojo[2] + .048)]   # menos hebras y algo más gruesas: se ven solo medio segundo
        for i in range(nn - 1):
            k = (de * (1 - ss(i, 3, 11)))[:, None]; meta = paso * k + (mono + g.normal(0, .005, (m, 3))) * (1 - k); q = q + (meta - q) / (nn - 1 - i) * (1 + .8 * k)
            if i < nn - 3: q = fuera(q, capa * min(1, (i + 1) / 3), .4)
            pt.append(q)
        P = [np.stack(pt, 1)]; mc = 3000; cen = mono + [0, .014, 0]; a0, b = g.uniform(0, 6.3, (2, mc, 1)); ra = .025 * np.sqrt(g.uniform(.55, 1, (mc, 1))); t = np.linspace(0, 2.6, nn)[None]
        tor = np.stack([(.022 + ra * np.cos(b + t * .8)) * np.cos(a0 + t), (.022 + ra * np.cos(b + t * .8)) * np.sin(a0 + t), ra * .95 * np.sin(b + t * .8)], -1); P.append(tor @ Rotation.from_euler('x', -85, degrees=True).as_matrix().T + cen); return self._cinta(np.concatenate(P), gro)
    def vestir(self, ropa, blusa=CREMA, z0=.30, abre=.24, sol=.034):
        """Solapas pintadas con la distancia al borde; la tela también puede volverse vidrio teñido (nodo RX)."""
        for o, B in self.partes:
            if not o.name.startswith('camiseta'): continue
            p = B @ self.v0; d = np.where(p[:, 1] < -.02, abre * (p[:, 2] - z0) - np.abs(p[:, 0]), -.3).astype(np.float32); o.data.attributes.new('dv', 'FLOAT', 'POINT').data.foreach_set('value', d); o.modifiers['arrugas'].strength *= .45; self.jac = o; zz = (p[:, 2] - self.cab[self.ic][2]) * self.s; o.data.attributes.new('opj', 'FLOAT', 'POINT').data.foreach_set('value', (.13 + .95 * ss(-zz, 3.0, 5.5) + .30 * (d > -sol) * (d < .002)).astype(np.float32))
            m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; P = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); at_ = N.new('ShaderNodeAttribute'); at_.attribute_name = 'dv'
            r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; c = lambda k: (*[x * k for x in ropa], 1); u = lambda x: .5 + x * 5; L.new(nodo_mat(N, L, 'ADD', nodo_mat(N, L, 'MULTIPLY', at_.outputs['Fac'], 5), .5), r.inputs[0])
            e[0].position = u(-sol - .003); e[0].color = c(1); e[1].position = u(.0015); e[1].color = (*blusa, 1)
            for x, col in ((-sol - .0012, c(.25)), (-sol + .0012, c(.25)), (-sol + .003, c(1.35)), (-.003, c(1.35)), (-.001, c(.3))): q = e.new(u(x)); q.color = col
            L.new(r.outputs[0], P.inputs['Base Color']); mezcla_rx(m, lambda N, L: vidrio(N, L, tinte=(.97, .97, .98), color=r.outputs[0], op='opj', pot=2.0, fuerza=.85, atras=.45, luz=.22))


def vidrio(N, L, tinte, color=None, cuerpo=None, op=None, base=0., pot=1.8, fuerza=.8, atras=.25, fuera=None, luz=.30):
    """Vidrio soplado grueso: transparente en el centro, teñido y opaco en el canto, con reflejos."""
    M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; p = M('POWER', lw.outputs['Facing'], pot)
    ge = N.new('ShaderNodeNewGeometry'); cara = M('SUBTRACT', 1, M('MULTIPLY', ge.outputs['Backfacing'], 1 - atras)); fac = M('ADD', base, M('MULTIPLY', p, fuerza))
    if op: a = N.new('ShaderNodeAttribute'); a.attribute_name = op; fac = M('ADD', fac, a.outputs['Fac'])
    fac = M('MINIMUM', M('MULTIPLY', fac, cara), .95); f2 = M('MULTIPLY', M('ADD', .03, M('MULTIPLY', p, .10)), cara)
    if fuera: a = N.new('ShaderNodeAttribute'); a.attribute_name = fuera; fac = M('MULTIPLY', fac, a.outputs['Fac']); f2 = M('MULTIPLY', f2, a.outputs['Fac'])
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tinte, 1); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = .16; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .05; b.inputs['Emission Strength'].default_value = luz
    if cuerpo: c = N.new('ShaderNodeAttribute'); c.attribute_name = cuerpo; color = c.outputs['Color']
    if isinstance(color, tuple): b.inputs['Base Color'].default_value = b.inputs['Emission Color'].default_value = (*color, 1)
    else: L.new(color, b.inputs['Base Color']); L.new(color, b.inputs['Emission Color'])
    x = N.new('ShaderNodeMixShader'); L.new(fac, x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2])
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .10; gl.inputs[0].default_value = (.95, .97, 1, 1); y = N.new('ShaderNodeMixShader'); L.new(f2, y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(gl.outputs[0], y.inputs[2]); return y.outputs[0]


def mezcla_rx(m, fn, nombre='RX'):
    """Nodo RX: 0 = material de siempre, 1 = lo que devuelva fn (vidrio o nada)."""
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); s = out.inputs[0].links[0].from_socket; v = N.new('ShaderNodeValue'); v.name = nombre; x = N.new('ShaderNodeMixShader'); L.new(v.outputs[0], x.inputs[0]); L.new(s, x.inputs[1]); L.new(fn(N, L), x.inputs[2]); L.new(x.outputs[0], out.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def solo(n, fn):
    m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); s = fn(N, L); L.new(s, N.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; return m
def emision(N, L, col, fu, attr=None, nodo=None):
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fu
    if attr: a = N.new('ShaderNodeAttribute'); a.attribute_name = attr; L.new(a.outputs['Color'], e.inputs[0])
    if nodo: v = N.new('ShaderNodeValue'); v.name = nodo; v.outputs[0].default_value = fu; L.new(v.outputs[0], e.inputs[1])
    return e.outputs[0]
def liquido(N, L):
    """Capa lila: se enciende más en el canto (donde el líquido se ve de perfil). a = opacidad, b = brillo, por vértice."""
    M = lambda *x: nodo_mat(N, L, *x); at = lambda n: (lambda q: (setattr(q, 'attribute_name', n), q.outputs['Fac'])[1])(N.new('ShaderNodeAttribute')); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; f = M('MULTIPLY', at('a'), M('ADD', .17, M('MULTIPLY', M('POWER', lw.outputs['Facing'], 1.5), 1.15)))
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*LILA, 1); L.new(at('b'), e.inputs[1]); x = N.new('ShaderNodeMixShader'); L.new(M('MINIMUM', f, .97), x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); return x.outputs[0]


def flecha(m, alto, ancho, sube, n='flecha'):
    """Flecha plana con grosor, apuntando arriba o abajo."""
    a, w, c = alto / 2, ancho / 2, ancho * .21; p = np.array([(-c, -a), (c, -a), (c, a - ancho * .80), (w, a - ancho * .80), (0, a), (-w, a - ancho * .80), (-c, a - ancho * .80)]) * [1, 1 if sube else -1]; k = len(p); v = np.r_[np.c_[p[:, 0], np.full(k, -.16), p[:, 1]], np.c_[p[:, 0], np.full(k, .16), p[:, 1]]]
    f = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]; me = bpy.data.meshes.new(n); me.from_pydata(v.tolist(), [], f); me.update(); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); b = o.modifiers.new('b', 'BEVEL'); b.width = .10; b.segments = 3; o.visible_shadow = False; return o


def anatomia(h):
    """Vista de perfil: cerebro con cerebelo, tronco y médula; la capa de líquido que lo envuelve todo; y el cráneo por fuera."""
    lo = V(-2.1, -2.5, -8.0); P = grid(lo, V(2.1, 2.6, 4.0), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; A = P.copy(); A[..., 0] = np.abs(X)
    cer = ball(P, (0, -.05, 1.92), (1.38, 1.78, 1.36)); base = (1.02 - .24 * Y) - Z; cer = -smin(-cer, -base, .25); cer = smin(cer, ball(A, (.72, -.38, 1.02), (.56, 1.02, .46)), .14)
    cbl = ball(A, (.40, .98, .56), (.62, .62, .50)); tro = smin(cadena(P, CANAL[:4], [.36, .30, .20, .155], 14, .05), ball(P, (0, .02, .60), (.36, .38, .36)), .12); med = cadena(P, CANAL[3:-1], [.155, .13], 16, .02)
    n = banda(F_ := cer.shape, .115, h, 5); sur = np.exp(-(n / .26) ** 2); arr = ss(Z, .55, .9)
    B = cer + .13 * sur * arr + .16 * np.exp(-(X / .05) ** 2) * ss(Z, 1.2, 1.7); C = cbl + .030 * np.abs(np.sin(Z * 19 + Y * 5)); cuerpo = np.minimum(smin(B, C, .02), smin(tro, med, .04))
    sup = P[:, :, P[0, 0, :, 2] > -.35 - h]; k0 = cer.shape[2] - sup.shape[2]
    v, f = iso(cuerpo, lo, h); a = ss(samp(sur * arr, v, lo, h), .15, .8) * (samp(cer, v, lo, h) < .16); e = (samp(cbl, v, lo, h) < .05) * (samp(cer, v, lo, h) > .06)
    col = V(.80, .70, .72) * (1 - a[:, None]) + V(.36, .20, .42) * a[:, None]; r = (.5 + .5 * np.sin(v[:, 2] * 38 + v[:, 1] * 10))[:, None] * e[:, None]; col = col * (1 - e[:, None]) + (V(.74, .58, .64) * (1 - .55 * r) + V(.36, .20, .42) * .55 * r) * e[:, None]; m_ = (v[:, 2] < .75) & ~e & (np.abs(v[:, 0]) < .42); col[m_] = V(.82, .74, .66)
    ce = (v, f, col); todo = smin(smin(cer, cbl, .22), tro + .02, .2)
    can = cadena(P, CANAL[2:-1], [.36, .34, .31, .29, .28], 18, .03); L_ = smin(todo - .27, can, .10); cr = todo - .45; cr = np.maximum(cr, -(Z - .02 + .0 * Y)); return ce, iso(L_, lo, h), iso(cr[:, :, k0:], lo + V(0, 0, k0 * h), h)


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 30; world((.62, .76, .92), .34); D = humano._datos(); g = np.random.default_rng(8); iv, if_ = ico(3)
    # --- fondo azul empolvado con arcos retro alrededor de cada cabeza; cada mitad se aviva cuando le toca
    FO = []
    for s in (-1, 1):
        nx, nz = 180, 560; x, z = np.meshgrid(np.linspace(0, 12, nx) * s, np.linspace(-19, 22, nz), indexing='ij'); r = np.hypot(x - s * 4.6, z - 1.9); q = r / 1.55; esc = np.floor(q) + ss(q % 1, .91, 1.0); k = (.5 + .5 * np.cos(esc * np.pi))[..., None]; c = V(.112, .188, .300) * (1 - k) + V(.150, .240, .365) * k; c = c * (1.25 - .45 * ss(r, 2, 15))[..., None]
        i, j = np.meshgrid(np.arange(nx - 1), np.arange(nz - 1), indexing='ij'); m = solo('fondo', lambda N, L: emision(N, L, (1, 1, 1), 1, 'Col', 'FU')); o = mesh('fondo', np.stack([x, np.full_like(x, 9), z], -1).reshape(-1, 3), np.stack([i * nz + j, (i + 1) * nz + j, (i + 1) * nz + j + 1, i * nz + j + 1], -1).reshape(-1, 4), m, attrs={'Col': c.reshape(-1, 3)}); o.visible_diffuse = o.visible_shadow = False; FO.append(m.node_tree.nodes['FU'])
    ra = mesh('raya', [(-.045, -6, -30), (.045, -6, -30), (.045, -6, 30), (-.045, -6, 30)], [(0, 1, 2, 3)], solo('raya', lambda N, L: emision(N, L, (1, 1, 1), 1.6)), False); ra.visible_shadow = ra.visible_diffuse = False
    # --- piezas comunes de las dos cabezas
    hh = .055 if not Q else .08; (bv, bf, bc), (lv, lf), (kv, kf) = anatomia(hh); w = ss(lv[:, 2], -.3, .4); d_ = (lv - CEN); d_ /= np.linalg.norm(d_, axis=1)[:, None]; an = np.arccos(np.clip(d_ @ (V(0, .33, -.944)), -1, 1)); sl = (lv[:, 2] + 8) / 8 * (1 - w) + (1 + an / np.pi) * w       # camino: 0 pecho, 1 base del cráneo, 2 frente
    can = curve(CANAL, 200)[::-1]; zc = can[:, 2]; en = lambda z: np.stack([np.interp(z, zc, can[:, k]) for k in range(3)], -1)
    mb = mat('cerebro', attr='Col', var=(1.5, .06), bump=((7, .10, 'n'),), rough=.28, coat=.6, sss=.15, sssr=(.12, .10, .14), rim=((.80, .72, 1), .25, 2.4)); por = mat('porcelana', (.80, .76, .72), bump=((9, .08, 'n'),), rough=.45, coat=.2, rim=((1, 1, 1), .20, 2.6))
    vk = solo('craneo', lambda N, L: vidrio(N, L, tinte=(.985, .985, .985), color=(.88, .87, .86), base=.02, pot=2.4, fuerza=.95, atras=.0, luz=.45)); vt = solo('garganta', lambda N, L: vidrio(N, L, tinte=(.98, .97, .96), color=(.85, .42, .28), base=.20, pot=1.5, fuerza=.7, atras=.2, luz=.35))
    ve = []                                                                                          # vértebras partidas por la mitad: cuerpo delante, apófisis detrás; el canal queda a la vista
    for z in np.arange(-.75, -7.6, -.62):
        c = en(z); s_ = 1 + .05 * abs(z); t_ = (en(z - .2) - en(z + .2)); in_ = math.atan2(t_[1], -t_[2]); G = np.array([[1, 0, 0], [0, math.cos(in_), math.sin(in_)], [0, -math.sin(in_), math.cos(in_)]])
        P = grid(V(-.55, -1.05, -.4), V(.55, 1.25, .4), .06); F = caja(P, (0, -.62, 0), (.36, .26, .22), .10); F2 = cone(P, (0, .44, .02), (0, .56 + .30 * float(ss(-z, 2.2, 4.0)), -.16), .12, .08); q, f = iso(np.minimum(F, F2), V(-.55, -1.05, -.4), .06); ve.append(((q * s_) @ G + c, f))
    ve = join(ve); tr = curve([(0, -1.35, -.35), (0, -1.0, -.75), (0, -.72, -1.4), (0, -.50, -2.1), (0, -.20, -3.0), (0, .05, -4.0), (0, .30, -5.2), (0, .42, -7.0)], 90); rt = .27 + .035 * np.sin(np.arange(90) * .95) * (np.arange(90) > 26); tq = tube(tr, rt, 20)
    VE = curve([(.80, .95, .75), (.88, .55, .32), (.86, .22, -.10), (.90, .02, -.75), (.93, -.02, -1.6), (.90, .08, -2.5), (.76, .30, -3.5), (.60, .48, -4.8), (.45, .52, -7.5)], 130); rv = np.interp(np.linspace(0, 1, 130), [0, .10, .25, 1], [.13, .20, .235, .25])
    # gota con cola: la punta redonda va delante
    qn = 14; ql = np.linspace(0, 1, 9); pr = np.sin(np.pi * ql ** .55) ** .9 * .5; ga = np.arange(qn) * 2 * np.pi / qn; go = np.stack([(pr[:, None] * np.cos(ga)).ravel(), (pr[:, None] * np.sin(ga)).ravel(), np.repeat((.35 - ql) * 2.6, qn)], -1); i, j = np.meshgrid(np.arange(8), np.arange(qn), indexing='ij'); gf = np.stack([i * qn + j, (i + 1) * qn + j, (i + 1) * qn + (j + 1) % qn, i * qn + (j + 1) % qn], -1).reshape(-1, 4)
    mg = solo('gota', lambda N, L: emision(N, L, (.56, .24, 1), 1.9)); ms = mat('gota_s', (.50, .06, .17), rough=.2, coat=1, emit=lambda N, L, c: (.55, (.80, .12, .30))); NG, NS = 150, 26; ug = np.linspace(0, 1, NG, endpoint=False); bg = np.radians(np.where(g.random(NG) < .35, g.uniform(-4, 8, NG), g.uniform(18, 68, NG))); fg_ = g.uniform(-1.3, 1.3, NG); tg = g.uniform(.075, .125, NG); us_ = np.linspace(0, 1, NS, endpoint=False); fs = g.uniform(-.9, .9, NS)
    def colocar(p, q, r):
        """Gotas en p mirando hacia q."""
        T = q - p; T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; a = np.cross(T, [1, .01, .02]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(T, a); return (p[:, None] + r[:, None, None] * (go[None, :, :1] * a[:, None] + go[None, :, 1:2] * b[:, None] + go[None, :, 2:] * T[:, None])).reshape(-1, 3)
    def ruta(s, sd):
        """Punto del recorrido: s<1 canal de la columna, s>1 sobre el cerebro (nuca, coronilla, frente)."""
        c = en(-8 + 8 * np.minimum(s, 1.0)) + np.stack([sd * .27 * np.cos(fg_), .27 * np.sin(fg_), 0 * s], -1); th = np.radians(17 + np.maximum(s - 1, 0) * 235); q = CEN + RAD * np.stack([sd * np.sin(bg), np.cos(bg) * np.sin(th), -np.cos(bg) * np.cos(th)], -1); k = ss(s, .94, 1.12)[:, None]; return c * (1 - k) + q * k
    P2 = []
    for col, sg, sd in ((BURDEOS, -1, -1), (GRIS, 1, 1)):        # sg = mitad de la pantalla; sd = lado del cuerpo que mira a la cámara
        h = Persona(genero=0, edad=.32, rasgos=(.55, .25, .2), tono='trigueno', pelo='recogido', color_pelo=CASTANO, iris=(.13, .06, .02), ropa=col, pantalon=col, centro='head', escala=E); h.vestir(col)
        EO = bpy.data.objects.new('EO', None); sc.collection.objects.link(EO); EO.location = (sg * X0, 0, 0); EO.rotation_euler = (0, 0, -sg * math.pi / 2); di = dict(h=h, sg=sg, sd=sd, rx=[], fijo=[])
        piel, us = h.partes[0]; lab, par, cara, ore, boc = (D['m_' + q][us].astype(float) for q in ('labios', 'parpados', 'cara', 'orejas', 'boca')); pc = (h.v0[us] - h.cab[h.ic]) * E; cue = h._cuero(h.v0[us], np.mean(h.ojo, 0), None) * (ore < .1) * (pc[:, 2] > -.6); nar = np.exp(-(((pc - [0, -2.85, .25]) / [.5, .5, .6]) ** 2).sum(1))
        op = np.clip(.045 + .05 * cara + .16 * nar + .50 * lab + .25 * par + .12 * ore + .13 * cue, 0, .9); tin = np.tile(V(.62, .72, .82), (len(us), 1)); tin = tin * (1 - lab[:, None]) + V(.62, .16, .17) * lab[:, None]; tin = tin * (1 - .8 * cue[:, None]) + V(.30, .20, .22) * .8 * cue[:, None]
        for nm, q in (('op', op),): piel.data.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', q.astype(np.float32))
        piel.data.attributes.new('Vid', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[tin, np.ones(len(tin))].astype(np.float32).ravel()); mezcla_rx(piel.data.materials[0], lambda N, L: vidrio(N, L, tinte=(.975, .985, .99), cuerpo='Vid', op='op', pot=1.7, fuerza=1.0, atras=.12, fuera='fuera', luz=.42)); piel.visible_shadow = False; h.jac.visible_shadow = False
        nada = lambda N, L: N.new('ShaderNodeBsdfTransparent').outputs[0]; mezcla_rx(h.pelo.data.materials[0], nada); h.pelo.visible_shadow = False
        fr = ss(-h.vo[:, 1], .60, .74).astype(np.float32)
        def cap(N, L): a = N.new('ShaderNodeAttribute'); a.attribute_name = 'fr'; x = N.new('ShaderNodeMixShader'); L.new(a.outputs['Fac'], x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(next(n for n in N if n.type == 'BSDF_PRINCIPLED').outputs[0], x.inputs[2]); return x.outputs[0]
        for o in h.ojos: o.data.attributes.new('fr', 'FLOAT', 'POINT').data.foreach_set('value', fr)
        mezcla_rx(h.ojos[0].data.materials[0], cap); di['rx'] = [o.data.materials[0].node_tree.nodes['RX'] for o in (piel, h.jac, h.pelo, h.ojos[0])]
        for o, _ in h.partes:
            if o.name.startswith(('zapato', 'pantal')): o.hide_render = True
        nc = (2 * 330 + 2 * 270) * 15; fp = np.array([p.vertices[:] for p in h.pelo.data.polygons[:nc] if max(p.vertices) < nc]); cej = mesh('cejas', np.zeros((nc, 3)), fp, mat('cej', (.10, .045, .03), rough=.4)); di['cej'] = cej; di['nc'] = nc
        per = mesh('perla', iv * .17, if_, mat('perla', (.86, .80, .72), rough=.16, coat=1)); di['per'] = per; mono = np.mean(h.ojo, 0) - h.cab[h.ic] + V(0, .163, -.008)
        lo = V(-1.5, -.9, -1.5); P = grid(lo, V(1.5, .95, 1.5), .06); rh = np.hypot(P[..., 0], P[..., 2]); az = np.arctan2(P[..., 2], P[..., 0]); Fm = np.sqrt((rh - .60) ** 2 + P[..., 1] ** 2) - .66 - .04 * np.sin(az * 5 + 6 * np.arctan2(P[..., 1], rh - .60)); mv, mf = iso(Fm.astype(np.float32), lo, .06); mo = mesh('mono', mv + mono * E, mf, solo('mono', lambda N, L: vidrio(N, L, tinte=(.80, .60, .50), color=(.16, .060, .030), base=.62, pot=1.4, fuerza=.35, atras=.2, luz=.35))); di['mono'] = mo; fij = [mo, cej, per]
        sx = V(sd, 1, 1); vuel = (lambda f: f if sd > 0 else f[:, ::-1])
        for nm, q, f, m, at in (('cerebro', bv, bf, mb, {'Col': bc}), ('craneo', kv, kf, vk, {}), ('vertebras', *ve, por, {}), ('traquea', *tq, vt, {})): fij.append(mesh(nm, q * sx, vuel(f), m, attrs=at)); di['fijo'].append(fij[-1])
        di['fijo'][1].visible_shadow = di['fijo'][3].visible_shadow = False
        li = mesh('lila', lv * sx, vuel(lf), solo('lila', liquido), attrs={'a': np.zeros(len(lv)), 'b': np.zeros(len(lv))}); li.visible_shadow = False; mvn = mat('vena', CIRUELA, rough=.18, coat=1, var=(1.5, .2), rim=((.75, .15, .38), .45, 2.2), emit=pulso(1.5, 5, .0, (.75, .05, .22))); q, f = tube(VE * sx, rv, 20); vn = mesh('vena', q, f, mvn, attrs={'dist': np.repeat(np.linspace(0, 9.5, 130), 20)}); vn.visible_shadow = False
        gg = mesh('gotas', np.zeros((NG * len(go), 3)), (gf[None] + np.arange(NG)[:, None, None] * len(go)).reshape(-1, 4), mg); gs = mesh('gotas_s', np.zeros((NS * len(go), 3)), (gf[None] + np.arange(NS)[:, None, None] * len(go)).reshape(-1, 4), ms); gg.visible_shadow = False; di.update(li=li, vn=vn, gg=gg, gs=gs); di['fijo'] += [li, vn, gg, gs]
        for o in [o for o, _ in h.partes] + h.ojos + [h.pelo] + fij + [li, vn, gg, gs]: o.parent = EO
        fl = flecha(solo('fl', lambda N, L: emision(N, L, (.36, .09, .95), 1.15)), 3.9, 1.75, sd > 0); fl.location = (sg * 5.20, -7.2, -2.60); fs_ = flecha(mat('fls', (.20, .012, .07), rough=.25, coat=.8, emit=lambda N, L, c: (.35, (.42, .02, .13))), 2.1, 1.05, False); fs_.location = (sg * .98, -4.5, -4.5); di.update(fl=fl, fs=fs_); P2.append(di)
    # --- luz limpia y simétrica
    area((0, -20, 13), (0, 0, 0), 9, 3900, (1, .95, .90)); area((0, -16, -9), (0, 0, -1), 8, 1100, (.80, .88, 1))
    for s in (-1, 1): area((s * 13, 5, 5), (s * 3.4, 0, .5), 4, 1500, (.85, .93, 1))
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.visible_glossy = False
    for s in (-1, 1): area((s * 12, -13, 10), (s * 3.4, 0, 1), 2.6, 260, (1, 1, 1))
    PO = dust(40, (-7, -4, -8), (7, 4, 9), .030, (1, 1, 1), .9); poA = {**POSES['de_pie']}

    def mover(t, u, toma):
        k = float(ss(t, .10, .50)); temb = .35 * math.sin(t * 5.2)
        gC = float(ss(t, .45, .85)); gV = float(ss(t, 2.30, 2.75)); fin = float(ss(t, 3.3, 3.9))
        for di in P2:
            h, sg, sd = di['h'], di['sg'], di['sd']; vera = sg < 0; on = gV if vera else gC * (1 - .30 * gV * (1 - fin))
            h.poner({**poA, 'jaw': (21.5 + temb, 0, 0)}, {'mouth-open': .10, 'eye-left-slit': .55, 'eye-right-slit': .55, 'eyebrows-left-inner-up': .6, 'eyebrows-right-inner-up': .6, 'eyebrows-left-up': .3, 'eyebrows-right-up': .3}, mirada=(0, -60, 2))
            for r in di['rx']: r.outputs[0].default_value = k
            op = k > .985; h.pelo.hide_render = op; di['cej'].hide_render = not op; di['mono'].hide_render = k < .45
            for o in di['fijo']: o.hide_render = k < .02
            co = np.empty(len(h.pelo.data.vertices) * 3, np.float32); h.pelo.data.vertices.foreach_get('co', co); setv(di['cej'], co.reshape(-1, 3)[:di['nc']]); e = h.punto('oreja.R' if vera else 'oreja.L'); di['per'].location = (e[0] + sd * .05, e[1] - .10, e[2] - .72)
            # el líquido: en la Copia un frente sube desde el pecho y envuelve el cerebro; en Vera la cabeza se vacía hacia el cuello
            if vera: top = 2.20 - 1.02 * float(ss(t, 2.7, 4.75)); lit = ss(top - sl, -.10, .18) * on; ola = .5 + .5 * np.sin(2 * np.pi * (sl * 7 + t * 1.5))
            else: fr_ = .30 + 1.85 * float(ss(t, .50, 2.35)); lit = ss(fr_ - sl, -.02, .16) * on; ola = .5 + .5 * np.sin(2 * np.pi * (sl * 7 - t * 1.5)); lit = lit + .5 * np.exp(-((fr_ - .06 - sl) / .05) ** 2) * on
            a = np.clip(.20 + .80 * lit, 0, 1); b = .38 + lit * (.75 + .75 * ola); di['li'].data.attributes['a'].data.foreach_set('value', a.astype(np.float32)); di['li'].data.attributes['b'].data.foreach_set('value', b.astype(np.float32)); di['li'].data.update()
            f = (ug + t * .19) % 1; s = .22 + 1.68 * f if not vera else 1.90 - 1.68 * f; p = ruta(s, sd); q = ruta(s + (.02 if not vera else -.02), sd); r = tg * ss(f, 0, .05) * ss(1 - f, 0, .05) * on
            r = r * (ss(fr_ - s, 0, .05) if not vera else ss(top + .12 - s, 0, .12)); setv(di['gg'], colocar(p, q, r * 1.25))
            # la sangre venosa baja en las dos; en Vera se aviva cuando le toca
            vs = max(.45 * gC, 0) if not vera else .30 * gC * (1 - fin) + 1.0 * fin; x = ((us_ + t * .24) % 1); y = x * 129; i0 = np.minimum(y.astype(int), 127); y = (y - i0)[:, None]; c = VE[i0] * (1 - y) + VE[i0 + 1] * y; ta = VE[i0 + 1] - VE[i0]; c = (c + np.stack([.20 * np.cos(fs), .20 * np.sin(fs), 0 * fs], -1)) * V(sd, 1, 1); setv(di['gs'], colocar(c, c + ta * V(sd, 1, 1), .16 * (.55 + .45 * vs) * ss(x, .04, .10) * ss(1 - x, 0, .05) * (k > .3)))
            di['fl'].scale = (max(1e-3, (float(ss(t, 2.75, 3.0)) if vera else float(ss(t, .95, 1.2))) * (1 + .05 * math.sin(t * 7))),) * 3; di['fl'].location[2] = -2.60 + .22 * sd * math.sin(t * 5); di['fs'].scale = (max(1e-3, float(ss(t, 3.5, 3.75)) if vera else float(ss(t, 3.7, 3.95)) * .72),) * 3; di['fs'].location[2] = -4.5 - .14 * math.sin(t * 5)
        FO[0].outputs[0].default_value = 1.0 - .16 * gC * (1 - gV) + .06 * gV; FO[1].outputs[0].default_value = 1.0 + .06 * gC * (1 - gV) - .08 * gV * (1 - fin); drift(PO, t, (0, 0, .15), .1)
    return mover, {'t1': vista((0, -45.4, .55), (0, 0, .55), (0, -43.4, .45), (0, 0, .45), lente=60, f=8)}
