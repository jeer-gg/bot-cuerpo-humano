from lib import *
from humano import *
import humano
E = 4.                       # escala pequeña a propósito: así el desenfoque separa el cristal del ojo que hay detrás
RL = .0236                   # radio de cada lente (m)
BURDEOS = (.17, .012, .028); CREMA = (.74, .62, .42); CASTANO = (.050, .022, .010); AMARILLO = (.78, .50, .105); OLIVA = (.075, .088, .016)


class Vera(Humano):
    """Vera: chaqueta de manga larga y moño bajo con raya al medio (igual que en el resto del video)."""
    def _alturas(self): a = super()._alturas(); return (*a[:3], a[4] + (a[3] - a[4]) * 2.72, a[4])
    def _recogido(self, r, n, gro, g, ojo):
        from scipy.spatial.transform import Rotation
        fuera = self._choque(False); m = len(r); capa = (.0015 + .0050 * g.random(m))[:, None]; mono = np.array([0, ojo[1] + .172, ojo[2] - .012]); nn = 22; q = r; pt = [r]
        sg = np.where(r[:, 0] > .0, 1., -1.); de = ss(ojo[1] + .13 - r[:, 1], 0, .06) * ss(r[:, 2], ojo[2] + .03, ojo[2] + .07)
        paso = np.c_[sg * (.062 + .012 * g.random(m)), np.maximum(r[:, 1] + .055, ojo[1] + .075), np.full(m, ojo[2] + .048)]
        for i in range(nn - 1):
            k = (de * (1 - ss(i, 3, 11)))[:, None]; meta = paso * k + (mono + g.normal(0, .005, (m, 3))) * (1 - k); q = q + (meta - q) / (nn - 1 - i) * (1 + .8 * k)
            if i < nn - 3: q = fuera(q, capa * min(1, (i + 1) / 3), .4)
            pt.append(q)
        return self._cinta(np.stack(pt, 1), gro)


def tira(n, m, cierra=True): i, j = np.meshgrid(np.arange(n - 1), np.arange(m if cierra else m - 1), indexing='ij'); k = (j + 1) % m; return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)
def salida(m): N, L = m.node_tree.nodes, m.node_tree.links; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); return N, L, o, o.inputs[0].links[0].from_socket


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 40; world((.74, .60, .36), .42); g = np.random.default_rng(6)
    # --- pared amarillo mantequilla y respaldo de cuero oliva, desenfocados
    mesh('muro', [(-6, 2.6, -4), (6, 2.6, -4), (6, 2.6, 4), (-6, 2.6, 4)], [(0, 1, 2, 3)], mat('muro', AMARILLO, rough=.9, spec=.1, emit=lambda N, L, c: (.10, (1, .62, .14))), False)
    P = grid(V(-.62, .45, -1.4), V(.62, .85, .62), .022); F = caja(P, (0, .68, -.55), (.50, .11, 1.02), .10); q = np.zeros(F.shape, np.float32)
    for x in (-.25, 0, .25):
        for z in (-.5, -.2, .1, .36): q += np.exp(-((P[..., 0] - x) ** 2 + (P[..., 2] - z) ** 2) / .0022)
    cue = mat('cuero', OLIVA, var=(5, .15), bump=((60, .25, 'v'),), rough=.35, coat=.3); mesh('sillon', *iso(F + .045 * q, V(-.62, .45, -1.4), .022), cue)
    # --- el entrevistador
    h = Humano(genero=1, edad=1., rasgos=(1, 0, 0), peso=.25, tono=(.70, .42, .32), pelo=None, color_pelo=(.46, .44, .41), iris=(.085, .15, .20), ropa=(.016, .060, .030), centro='head', escala=E, detalle=3); D = humano._datos(); hz = h.cab[h.ic]; U = lambda p: (np.asarray(p) - hz) * E
    piel, us = h.partes[0]; fp = D['f_piel'].astype(int); h.poner({}); co0 = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co0); co0 = co0.reshape(-1, 3); arb = cKDTree(co0)
    m = piel.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'pos0'; sp = N.new('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'], sp.inputs[0]); M = lambda *x: nodo_mat(N, L, *x)
    zo = float(h.ojo[0][2]); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 22; L.new(at.outputs['Vector'], no.inputs['Vector']); zz = M('ADD', M('SUBTRACT', sp.outputs[2], zo), M('ADD', M('MULTIPLY', M('POWER', sp.outputs[0], 2), 2.2), M('MULTIPLY', no.outputs[0], .010)))   # arrugas de la frente
    on = M('POWER', M('ADD', .5, M('MULTIPLY', M('SINE', M('MULTIPLY', zz, 2 * np.pi / .0118)), .5)), 5); fr = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', zz, .044), 120), 0), 1), M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', .098, zz), 60), 0), 1)); b = N.new('ShaderNodeBump'); b.invert = True; b.inputs['Strength'].default_value = .75; b.inputs['Distance'].default_value = .0028 * E; L.new(M('MULTIPLY', on, fr), b.inputs['Height']); L.new(P_.inputs['Normal'].links[0].from_socket, b.inputs['Normal']); L.new(b.outputs[0], P_.inputs['Normal'])
    # cejas canosas tupidas y bigote: hebras que siguen a la piel
    pel = []; c = h.v0[fp].mean(1); cara = D['m_cara'].astype(float)[fp].mean(1)
    for zc, o in h._zona_ceja:
        s = math.copysign(1, o[0]); u = (c[:, 0] - o[0]) * s / .021 - .12; z = c[:, 2] - (zc[2] + .0015 - .0045 * u * u + .002 * u); w = np.exp(-(z / .0045) ** 2) * (np.abs(u) < 1.3) * (c[:, 1] < o[1] + .012) * (cara > .2) * (c[:, 2] > o[2] + h.ro)
        r, n = h._muestrear(fp, w + 1e-12, 1500, g); q = (r[:, 0] - o[0]) * s / .021 - .12; d = np.c_[s * np.ones(len(r)), -.25 * np.ones(len(r)), .75 - .9 * np.clip(q, -1, 1)] + g.normal(0, .24, (len(r), 3)); d /= np.linalg.norm(d, axis=1)[:, None]; pel.append(h._hebra(r, n * .55, d, g.uniform(.006, .012, len(r)), .00022, g))
    lz = h.v0[D['m_labios'] > .5]; zl = lz[:, 2].max(); w = (np.abs(c[:, 0]) < .034) * (c[:, 1] < lz[:, 1].min() + .030) * (c[:, 2] > zl - .004) * (c[:, 2] < zl + .013); r, n = h._muestrear(fp, w + 1e-12, 3400, g); s = np.sign(r[:, 0]); d = np.c_[s * (.35 + 18 * np.abs(r[:, 0])), -.10 + 0 * s, -.75 + 0 * s] + g.normal(0, .14, (len(r), 3)); d /= np.linalg.norm(d, axis=1)[:, None]; pel.append(h._hebra(r, n * .75, d, g.uniform(.008, .0125, len(r)), .00030, g))
    pv, pf = join(pel); pv = U(pv); raiz = arb.query(pv.reshape(-1, 15, 3)[:, :3].mean(1))[1]; big = (np.arange(len(raiz)) >= len(raiz) - len(pel[-1][0]) // 15).astype(float); tono = np.repeat(g.uniform(.35, 1.25, len(raiz)), 15)[:, None] * V(.62, .59, .55); canas = mesh('canas', pv, pf, mat('canas', attr='Col', rough=.45, spec=.4), attrs={'Col': tono})
    # --- gafas de carey: dos aros redondos, puente y patillas
    CL = [V(o[0], -.1175, o[2] - .0022) - [0, hz[1] * 0, 0] for o in h.ojo]; yl = float(h.ojo[0][1] - h.ro - .0165); CL = [V(o[0], yl, o[2] - .0022) for o in h.ojo]; a = np.linspace(0, 2 * np.pi, 129); gaf = []
    com = lambda x: .10 * x * x * 28      # los aros siguen la curva de la cara
    for c_ in CL:
        t_ = np.stack([c_[0] + (RL + .0016) * np.cos(a), np.full(129, c_[1]), c_[2] + (RL + .0016) * np.sin(a)], 1); s = np.arange(20) * 2 * np.pi / 20; sq = lambda v: np.sign(v) * np.abs(v) ** .75; ra = np.stack([np.cos(a), 0 * a, np.sin(a)], 1); v = (t_[:, None] + ra[:, None] * (sq(np.cos(s)) * .0026)[None, :, None] + V(0, 1, 0) * (sq(np.sin(s)) * .0030)[None, :, None]).reshape(-1, 3); gaf.append((v, tira(129, 20)))
    x0 = abs(CL[0][0]) - RL - .0014; zc = CL[0][2]; gaf.append(tube(curve([(-x0 - .0012, yl, zc + .0085), (-x0 * .45, yl - .0030, zc + .0125), (x0 * .45, yl - .0030, zc + .0125), (x0 + .0012, yl, zc + .0085)], 24), .0027, 14)); ox = np.abs(h.v0[D['m_orejas'] > .5][:, 0]).max()
    for c_ in CL:
        s = np.sign(c_[0]); gaf.append(tube(curve([(c_[0] + s * (RL + .002), yl + .0005, zc + .006), (c_[0] + s * (RL + .008), yl + .002, zc + .0075), (s * (ox - .010), yl + .040, zc + .008), (s * (ox - .008), yl + .100, zc + .004), (s * (ox - .010), yl + .122, zc - .020)], 40), .0024, 12))
    car = mat('carey', (.1, .04, .01), rough=.10, coat=1); N, L = car.node_tree.nodes, car.node_tree.links; P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); co = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 26; no.inputs['Detail'].default_value = 3; no.inputs['Distortion'].default_value = 1.4; L.new(co.outputs['Object'], no.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .42; e[0].color = (.016, .005, .002, 1); e[1].position = .66; e[1].color = (.46, .155, .018, 1); q = e.new(.53); q.color = (.12, .032, .006, 1); L.new(no.outputs[0], r.inputs[0]); L.new(r.outputs[0], P_.inputs['Base Color']); v, f = join(gaf); mesh('montura', U(v), f, car)
    # --- lo reflejado en cada cristal: la sala amarilla y Vera, idéntica en los dos, en la superficie
    PELO_V = []; OP = []   # mandos de opacidad del reflejo
    def lente_mask(N, L):
        M = lambda *x: nodo_mat(N, L, *x); ge = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'], s.inputs[0]); cx, cz = float(abs(U(CL[0])[0])), float(U(CL[0])[2])
        d = M('SQRT', M('ADD', M('POWER', M('SUBTRACT', M('ABSOLUTE', s.outputs[0]), cx), 2), M('POWER', M('SUBTRACT', s.outputs[2], cz), 2))); return M('LESS_THAN', d, (RL + .0004) * E), ge
    def reflejo(m, fuerza=1.):
        N, L, o, an = salida(m); M = lambda *x: nodo_mat(N, L, *x); k, ge = lente_mask(N, L); v = N.new('ShaderNodeValue'); OP.append((v.outputs[0], fuerza)); x = N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY', M('MULTIPLY', v.outputs[0], k), M('SUBTRACT', 1, ge.outputs['Backfacing'])), x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(an, x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m
    nr, na = 90, 128; r_, a_ = np.meshgrid(np.linspace(0, RL, nr), np.arange(na) * 2 * np.pi / na, indexing='ij'); X, Z = r_ * np.cos(a_), r_ * np.sin(a_); x, z = X / RL * (1 + .25 * (r_ / RL) ** 2), Z / RL * (1 + .25 * (r_ / RL) ** 2)   # la sala, abombada por el cristal
    col = V(1.25, .92, .36) * np.ones((nr, na, 1)); col = np.where((z < -.42)[..., None], V(.20, .072, .025), col); col = np.where((np.abs(z + .42) < .035)[..., None], V(.09, .03, .01), col); ve = (np.abs(x + .72) < .26) & (z > -.05) & (z < .78); col = np.where(ve[..., None], np.where((np.sin(z * 52) > -.55)[..., None], V(1.5, 1.25, .80), V(.66, .44, .15)), col); cu = (np.abs(x - .74) < .20) & (z > .02) & (z < .62); col = np.where(cu[..., None], V(.20, .072, .025), col); cu = (np.abs(x - .74) < .15) & (z > .07) & (z < .57); col = np.where(cu[..., None], np.where((z < .26)[..., None], V(.12, .14, .03), V(.80, .66, .40)), col)
    sala = bpy.data.materials.new('sala'); sala.use_nodes = True; N, L = sala.node_tree.nodes, sala.node_tree.links; N.clear(); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Col'; em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = .80; L.new(at.outputs['Color'], em.inputs[0]); L.new(em.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0]); sala.cycles.emission_sampling = 'NONE'; reflejo(sala, .86); OBR = []
    for c_ in CL: o = mesh('sala', U(np.stack([X + c_[0], -.0016 * (1 - (r_ / RL) ** 2) + c_[1], Z + c_[2]], -1).reshape(-1, 3)), tira(nr, na)[:, ::-1], sala, attrs={'Col': col.reshape(-1, 3)}); OBR.append(o)
    # el cristal: brillo de canto y un reflejo blanco de ventana
    vid = bpy.data.materials.new('vidrio'); vid.use_nodes = True; N, L = vid.node_tree.nodes, vid.node_tree.links; N.clear(); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'b'; em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, .96, .86, 1); em.inputs[1].default_value = 1.1; x_ = N.new('ShaderNodeMixShader'); L.new(at.outputs['Fac'], x_.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x_.inputs[1]); L.new(em.outputs[0], x_.inputs[2]); L.new(x_.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0]); vid.cycles.emission_sampling = 'NONE'
    k = r_ / RL; bri = .30 * ss(k, .86, .98) * (.4 + .6 * np.clip(np.cos(a_ - 2.3), 0, 1)) + .42 * ss(k, .72, .76) * (1 - ss(k, .84, .88)) * ss(np.cos(a_ - 2.25), .90, .95) + .22 * ss(k, .78, .81) * (1 - ss(k, .85, .88)) * ss(np.cos(a_ + .85), .955, .98)
    for c_ in CL: OBR.append(mesh('vidrio', U(np.stack([X + c_[0], -.0095 - .0016 * (1 - k ** 2) + c_[1], Z + c_[2]], -1).reshape(-1, 3)), tira(nr, na)[:, ::-1], vid, attrs={'b': bri.ravel().astype(np.float32)}))
    # Vera diminuta: se modela una vez y se copia en las dos lentes (misma malla: siempre en fase)
    EV = E * .142; v = Vera(genero=0, edad=.32, rasgos=(.55, .25, .2), tono='trigueno', pelo='recogido', color_pelo=CASTANO, iris=(.13, .06, .02), ropa=BURDEOS, centro='head', escala=EV, detalle=2)
    for o, B in v.partes:
        if o.name.startswith('camiseta'):
            p = B @ v.v0; dv = np.where(p[:, 1] < -.02, .24 * (p[:, 2] - .30) - np.abs(p[:, 0]), -.3); cc = np.where((dv > 0)[:, None], V(*CREMA), V(*BURDEOS) * 1.5); cc = np.where(((dv > -.004) & (dv <= 0) | (np.abs(dv + .036) < .003))[:, None], V(.04, .003, .008), cc); o.data.attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[cc, np.ones(len(cc))].astype(np.float32).ravel()); o.modifiers['arrugas'].strength *= .4; o.modifiers.remove(o.modifiers['tela'])
            m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Col'; L.new(at.outputs['Color'], next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    piezas = [o for o, _ in v.partes if not o.name.startswith(('pantalon', 'zapatos'))] + v.ojos + [v.pelo]; hechos = set()
    for o, _ in v.partes:
        if o.name.startswith(('pantalon', 'zapatos')): o.hide_render = True
    for o in piezas:
        m = o.data.materials[0]; B_ = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if o is v.partes[0][0]:       # el interior de la boca, casi negro: a este tamaño el bostezo se lee por su hueco
            N, L = m.node_tree.nodes, m.node_tree.links; at = N.new('ShaderNodeAttribute'); at.attribute_name = 'fuera'; vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; L.new(B_.inputs['Base Color'].links[0].from_socket, vm.inputs[0]); L.new(nodo_mat(N, L, 'ADD', .03, nodo_mat(N, L, 'MULTIPLY', at.outputs['Fac'], .97)), vm.inputs['Scale']); L.new(vm.outputs[0], B_.inputs['Base Color'])
            for q in B_.inputs['Subsurface Weight'].links: L.remove(q)
            B_.inputs['Subsurface Weight'].default_value = 0
        elif o.name.startswith('lengua') and B_:
            for q in B_.inputs['Base Color'].links: m.node_tree.links.remove(q)
            B_.inputs['Base Color'].default_value = (.075, .010, .010, 1)
        if m.name not in hechos: hechos.add(m.name); reflejo(m, .98 if o in (v.pelo, *v.ojos) else .97)
    for c_ in CL:
        q = U(c_) + V(0, -.0034 * E, .0015 * E);
        for o in piezas:
            k = o.copy() if c_ is CL[1] else o; k.location = q
            if k is not o: sc.collection.objects.link(k)
            k.scale = (1, .25, 1); OBR.append(k)
            if o in (v.pelo, *v.ojos) or o.name[:6] in ('diente', 'lengua'): PELO_V.append(k)
    for o in OBR:
        for q in ('shadow', 'diffuse', 'glossy', 'transmission'): setattr(o, 'visible_' + q, False)
    # --- blanco del ojo ligeramente rosado, con venitas finas hacia los ángulos (iris y pupila no se tocan)
    vo = h.vo / np.linalg.norm(h.vo, axis=1)[:, None]; an = np.degrees(np.arccos(np.clip(-vo[:, 1], -1, 1))); az = np.arctan2(vo[:, 2], vo[:, 0]); bl = ss(an, 29.5, 31.5)[:, None]
    ve = np.exp(-(np.sin(az * 9 + .5 * np.sin(an * .35) + .3 * np.sin(an * .9)) / .10) ** 2) * ss(an, 33, 52) * (.5 + .5 * np.sin(az * 5 + 1)); ros = V(.86, .67, .64) * (1 - ss(an, 34, 62)[:, None] * V(.03, .20, .20)) * (1 - ve[:, None] * V(.10, .50, .48))
    for o in h.ojos:
        q = o.data.attributes['Col'].data; cc = np.empty(len(q) * 4, np.float32); q.foreach_get('color', cc); cc = cc.reshape(-1, 4); cc[:, :3] = cc[:, :3] * (1 - bl) + ros * bl; q.foreach_set('color', cc.ravel())
    # --- lágrima: lámina de agua apoyada en el borde del párpado inferior que trepa por el ojo y se remansa junto a la nariz
    LG = []; pe = np.unique(D['f_pestanas']).astype(int); NX, NS = 110, 30; kn, ks = np.meshgrid(np.linspace(0, 1, NX), np.linspace(0, 1, NS), indexing='ij')      # kn: 0 ángulo de fuera, 1 junto a la nariz; ks: 0 párpado, 1 orilla sobre el ojo
    agua = bpy.data.materials.new('agua'); agua.use_nodes = True; N, L = agua.node_tree.nodes, agua.node_tree.links; N.clear(); aS, aL = N.new('ShaderNodeAttribute'), N.new('ShaderNodeAttribute'); aS.attribute_name = 'som'; aL.attribute_name = 'luz'
    tr = N.new('ShaderNodeBsdfTransparent'); gr = N.new('ShaderNodeCombineColor')
    for i, k in enumerate((.50, .56, .56)): L.new(nodo_mat(N, L, 'SUBTRACT', 1, nodo_mat(N, L, 'MULTIPLY', aS.outputs['Fac'], k)), gr.inputs[i])
    L.new(gr.outputs[0], tr.inputs[0]); gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .05; x_ = N.new('ShaderNodeMixShader'); x_.inputs[0].default_value = .10; L.new(tr.outputs[0], x_.inputs[1]); L.new(gl.outputs[0], x_.inputs[2])
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, .97, .92, 1); em.inputs[1].default_value = 2.6; y_ = N.new('ShaderNodeMixShader'); L.new(aL.outputs['Fac'], y_.inputs[0]); L.new(x_.outputs[0], y_.inputs[1]); L.new(em.outputs[0], y_.inputs[2]); L.new(y_.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0]); agua.cycles.emission_sampling = 'NONE'
    ga = lambda x, c, a: np.exp(-((x - c) / a) ** 2); pu = ss(kn, .02, .10) * (1 - ss(kn, .97, 1))
    luz = pu * (.62 * ga(ks, .74, .055) * (.12 + .88 * ga(kn, .27, .10) + .45 * ga(kn, .55, .06)) + .22 * ga(ks, .14, .05) * ga(kn, .45, .2)) + ss(1 - np.hypot((kn - .815) / .050, (ks - .56) / .21), 0, .3) + .8 * ss(1 - np.hypot((kn - .885) / .018, (ks - .36) / .10), 0, .4)
    som = pu * (.75 * ga(ks, .93, .07) + .45 * ga(ks, .03, .07) + .10); at_ = {'luz': np.clip(luz, 0, 1).ravel().astype(np.float32), 'som': np.clip(som, 0, 1).ravel().astype(np.float32)}
    for o, gl_ in zip(h.ojo, h.ojos):
        q = h.v0[pe]; q = q[q[:, 0] * o[0] > 0]; q = q[q[:, 2] <= np.median(q[:, 2])]; d = np.linalg.norm(q - o, axis=1); q = q[d < np.percentile(d, 45)]; q = q[np.argsort(q[:, 0] * -np.sign(o[0]))]; ii = arb.query(U(q))[1]; _, u = np.unique(ii, return_index=True); ii = ii[np.sort(u)]; w = mesh('lagrima', np.zeros((NX * NS, 3)), tira(NX, NS, False), agua, attrs=at_); w.visible_shadow = False; LG.append((w, ii, np.sign(o[0]), gl_))
    print('lente y', yl, 'nariz', h.v0[:13380][np.abs(h.v0[:13380, 0]) < .01][:, 1].min(), 'parpado', [len(x[1]) for x in LG])
    # --- luz: ventana cálida a la izquierda, contraluz y brillo para los ojos
    for x in (-.9, .5): area((x, -2.6, .95), (0, -.4, .15), .34, 7, (1, .97, .9))      # chispas nítidas en la lágrima y en el ojo
    area((-2.6, -2.8, 1.5), (0, -.3, .1), 1.5, 78, (1, .88, .68)); area((2.8, -2.2, .4), (0, -.3, .1), 1.6, 26, (1, .84, .62)); area((1.8, 1.7, 1.5), (0, 0, .2), 1., 70, (1, .90, .72)); area((0, 1.2, 2.4), (0, 1, 0), 1.4, 40, (1, .86, .6)); PO = dust(16, (-.45, -.9, -.4), (.45, .6, .6), .0022, (1, .88, .6), .8)
    a0, zm = U((0, 0, zo))[1], U((0, 0, zo))[2]; yo = U(h.ojo[0])[1] - h.ro * E; yL = U(CL[0])[1] - .004 * E

    def acorta(q):   # pestañas de hombre mayor: cortas, sobre todo las de abajo
        for a in (660, 930):
            for i, n, k in ((a, 190, .42), (a + 190, 80, .22)): w = q[i * 15:(i + n) * 15].reshape(n, 15, 3); r = w[:, :3].mean(1, keepdims=True); q[i * 15:(i + n) * 15] = (r + (w - r) * k).reshape(-1, 3)
    EJ = [U(o) for o in h.ojo]
    def aumenta(p):
        """Las lentes gruesas agrandan lo que hay detrás: piel, ojo, pestañas y lágrima se estiran juntos."""
        p = np.array(p, float)
        for c_ in EJ: d = p - c_; k = 1 + .42 * (1 - ss(np.hypot(d[:, 0], d[:, 2]), .45 * RL * E, 1.05 * RL * E)) * (d[:, 1] < .02 * E); p[:, 0] = c_[0] + d[:, 0] * k; p[:, 2] = c_[2] + d[:, 2] * k
        return p

    def alarma(p, k):
        """Susto: el párpado de arriba se retira y toda la ceja sube con la piel de la frente."""
        p = np.array(p, float)
        for c_ in EJ:
            d = (p - c_) / E; f = ss(-d[:, 1], -.004, .004); lid = np.exp(-((d[:, 2] - .0065) / .0055) ** 2 - (d[:, 0] / .0135) ** 4) * ss(d[:, 2], .0005, .004); cej = ss(d[:, 2], .010, .024) * (1 - ss(d[:, 2], .040, .085)) * np.exp(-(d[:, 0] / .026) ** 4)
            p[:, 2] += k * E * f * (.0030 * lid + .0095 * cej)
        return p

    def mover(t, u, toma):
        # Vera, por duplicado: abre la boca del todo en medio segundo
        ab = .55 + .45 * float(ss(t, -.05, .28)); v.poner({**POSES['de_pie'], 'jaw': (30 * ab, 0, 0), 'head': (-7 * ab, 0, 1.5 * math.sin(t * 3)), 'neck01': (-3 * ab, 0, 0)}, {'mouth-open': .30 * ab, 'eye-left-closure': .85 * ab, 'eye-right-closure': .85 * ab, 'eyebrows-left-inner-up': .7 * ab, 'eyebrows-right-inner-up': .7 * ab}, mover=(0, 0, .010 * ab))
        # él: ojos de alarma, se llenan de agua, parpadean y empiezan a entrecerrarse. La pupila no cambia nunca
        al = float(ss(t, .64, .82)); pa = math.exp(-((t - 1.0) / .045) ** 2); en = float(ss(t, .95, 1.25)); ll = float(ss(t, .74, 1.20)); g_ = {}
        for l in ('left', 'right'): g_ |= {f'eye-{l}-opened-up': 1.7 * al * (1 - pa), f'eye-{l}-closure': min(1, .95 * pa), f'eyebrows-{l}-up': 1.5 * al, f'eyebrows-{l}-inner-up': .8 * al, f'nose-{l}-dilatation': .7 * en}
        h.poner({**POSES['de_pie'], 'jaw': (5 * en, 0, 0)}, g_, mirada=(0, -9, zm - 1.15)); co = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        for o in (piel, h.pelo, *h.ojos): q = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', q); q = q.reshape(-1, 3); (acorta(q) if o is h.pelo else None); setv(o, aumenta(alarma(q, al * (1 - pa)) if o in (piel, h.pelo) else q))
        # el bigote tiembla: onda rápida que crece hacia las puntas de las hebras y hacia los extremos
        bx = pv[:, 0] / (.034 * E); am = np.repeat(big, 15) * np.tile(np.linspace(.35, 1, 15), len(raiz)) * float(ss(t, .84, 1.10)) * (.5 + .7 * np.abs(bx)) * E; on_ = np.sin(t * 52 + bx * 3.2)
        cs = alarma(co, al * (1 - .4 * pa)); setv(canas, pv + np.repeat((cs - co0)[raiz], 15, 0) + np.stack([.0009 * am * np.cos(t * 47 + bx * 2), 0 * am, .0026 * am * on_], 1))
        for w, ii, s, gl_ in LG:
            q = aumenta(co[ii]); x0_, x1_ = (q[:, 0].max(), q[:, 0].min()) if s > 0 else (q[:, 0].min(), q[:, 0].max()); n_ = kn[:, 0]; x_ = x0_ + (x1_ - x0_) * n_; w_ = (q[:, 0] - x0_) / (x1_ - x0_)      # curva suave del borde: del ángulo de fuera al de la nariz
            by, bz = (np.polyval(np.polyfit(w_, q[:, k], 3), n_) for k in (1, 2)); rem = np.exp(-((n_ - .82) / .085) ** 2); fin = np.sin(np.pi * np.clip(n_, 0, 1)) ** .45
            al_ = (.0004 + ll * (.0034 + .0026 * rem)) * E * fin; bz = bz + (.0002 - .0007 * ll * rem) * E * fin; Zs = bz[:, None] + al_[:, None] * ks * (1 + .03 * np.sin(n_ * 21 + t * 9))[:, None]; Xs = np.repeat(x_[:, None], NS, 1)
            e_ = np.empty(len(gl_.data.vertices) * 3, np.float32); gl_.data.vertices.foreach_get('co', e_); e_ = e_.reshape(-1, 3); e_ = e_[e_[:, 1] < np.median(e_[:, 1])]; d_, k_ = cKDTree(e_[:, [0, 2]]).query(np.c_[Xs.ravel(), Zs.ravel()], 4); pe_ = 1 / (d_ + 1e-5); ey = ((e_[k_, 1] * pe_).sum(1) / pe_.sum(1)).reshape(NX, NS)
            Ys = np.minimum(ey, by[:, None] + .0012 * E * ks) - (.0004 + ll * (.0010 + .0022 * rem[:, None]) * np.sin(np.pi * ks) ** .6) * E; setv(w, np.stack([Xs, Ys, Zs], -1).reshape(-1, 3))
        # el reflejo cede cuando el foco pasa al ojo
        fo = float(ss(t, .58, .80))
        pf_ = float(ss(fo, 0, .30))          # el pelo son muchas capas: se retira antes y cada una pesa menos, para no tapar la pupila
        for s, k in OP: s.default_value = (1 - (1 - .98 * (1 - pf_)) ** .2 if pf_ > 0 else 1.) if k == .98 else k * (1 - .997 * fo)
        for o in PELO_V: o.hide_render = pf_ >= 1
        b = float(ss(u, 0, 1)); d = 1.98 - .30 * b; mi = V(0, yo, zm - .02 - .010 * b); p = V(0, yo - d, zm + .02 - .02 * b); f = d - (yo - yL) * (1 - fo); vis['t1'] = ('', p, mi, p, mi, f, f, 70, .22 + .16 * fo); drift(PO, t, (0, 0, .02), .008)
    vis = {'t1': vista((0, -2.4, .1), (0, 0, .1), lente=70, f=.22)}
    return mover, vis
