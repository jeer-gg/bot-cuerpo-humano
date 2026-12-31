"""Personas adultas para las escenas: cuerpo, cara con gestos, pelo, ropa y poses, animables cuadro a cuadro.
Malla, formas y pesos: MakeHuman / MPFB (CC0, uso libre). Solo adultos y siempre con ropa.

  h=Humano(genero=.3,edad=.2,tono='trigueno',pelo='corto',ropa=(.05,.2,.3),centro='head',escala=9)
  h.poner(pose=POSES['de_pie'],gesto={'susto':.8},mirada=(x,y,z))      # se puede llamar en cada cuadro dentro de mover
  h.punto('head')  ->  dónde está un hueso ahora (para apuntar la cámara o meterla por ahí)
"""
from pathlib import Path
import numpy as np, bpy, math
from mathutils import Matrix, Euler, Vector
import lib
from lib import mesh, setv, ico
_D = None
TONOS = {'claro': (.62, .33, .22), 'trigueno': (.42, .20, .115), 'moreno': (.24, .10, .055), 'oscuro': (.105, .042, .024)}
GESTOS = {  # mezclas de los músculos de la cara (0..1)
    'susto': {'eye-left-opened-up': 1, 'eye-right-opened-up': 1, 'eyebrows-left-up': .9, 'eyebrows-right-up': .9, 'eyebrows-left-inner-up': .5,
              'eyebrows-right-inner-up': .5, 'mouth-open': .75},
    'sonrisa': {'mouth-corner-puller': .9, 'eye-left-slit': .25, 'eye-right-slit': .25, 'mouth-parling': .3, 'mouth-part-later': .3},
    'cerrar_ojos': {'eye-left-closure': 1, 'eye-right-closure': 1},
    'esfuerzo': {'eyebrows-left-down': 1, 'eyebrows-right-down': 1, 'eye-left-slit': .7, 'eye-right-slit': .7, 'mouth-retraction': .7, 'nose-compression': .6},
    'asco': {'nose-left-elevation': 1, 'nose-right-elevation': 1, 'eyebrows-left-down': .7, 'eyebrows-right-down': .7, 'mouth-depression': .8},
    'boca_abierta': {'mouth-open': 1}, 'soplar': {'mouth-pursing': 1, 'mouth-protusion': .6},
    'duda': {'eyebrows-left-up': 1, 'eyebrows-right-down': .6, 'mouth-compression': .5},
    'triste': {'eyebrows-left-inner-up': 1, 'eyebrows-right-inner-up': 1, 'mouth-depression': .7}}
PEINADOS = {  # largo en metros, hebras, grosor
    'rapado': (.004, 16000, .00022), 'corto': (.034, 17000, .00030), 'largo': (.215, 17000, .00036), 'bob': (.100, 17000, .00034), 'flequillo': (.100, 17000, .00034),
    'recogido': (.1, 15000, .00032), 'rizado': (.042, 15000, .00030)}
_brazos = lambda a, b=0: {'upperarm01.L': (0, a, 0), 'upperarm01.R': (0, -a, 0), 'lowerarm01.L': (-b, 0, 0), 'lowerarm01.R': (-b, 0, 0)}
POSES = {  # grados alrededor de X (inclinar adelante/atrás), Y (de lado) y Z (girar), en ejes del mundo (primero Y, luego X, luego Z)
    'neutra': {}, 'de_pie': _brazos(38, 12),
    'manos_arriba': {'upperarm01.L': (0, -80, 0), 'upperarm01.R': (0, 80, 0), 'lowerarm01.L': (-25, -25, 0), 'lowerarm01.R': (-25, 25, 0)},
    'manos_cara': {'upperarm01.L': (-50, 36, 0), 'upperarm01.R': (-50, -36, 0), 'lowerarm01.L': (-92, 0, -14), 'lowerarm01.R': (-92, 0, 14)},
    'sentado': {**_brazos(32, 55), 'upperleg01.L': (-85, 0, 0), 'upperleg01.R': (-85, 0, 0), 'lowerleg01.L': (85, 0, 0), 'lowerleg01.R': (85, 0, 0)},
    'correr': {'spine03': (8, 0, 0), 'upperarm01.L': (-45, 38, 0), 'upperarm01.R': (45, -38, 0), 'lowerarm01.L': (-85, 0, 0), 'lowerarm01.R': (-85, 0, 0),
               'upperleg01.L': (35, 0, 0), 'upperleg01.R': (-60, 0, 0), 'lowerleg01.L': (55, 0, 0), 'lowerleg01.R': (70, 0, 0)},
    'mirar_abajo': {**_brazos(38, 12), 'neck01': (18, 0, 0), 'head': (18, 0, 0)}, 'mirar_arriba': {**_brazos(38, 12), 'neck01': (-15, 0, 0), 'head': (-18, 0, 0)}}


def _datos():
    global _D
    if _D is None:
        z = np.load(Path(__file__).resolve().parent / 'humano.npz'); _D = {k: z[k] for k in z.files}
    return _D


def mezclar(a, b, k):
    """Pose intermedia: k=0 es a, k=1 es b (para animar de una a otra)."""
    return {h: tuple((1 - k) * x + k * y for x, y in zip(a.get(h, (0, 0, 0)), b.get(h, (0, 0, 0)))) for h in {*a, *b}}


def _piel(nombre, brillo, fino, fog=None):
    """Piel: dispersión de luz, poros, manchas suaves y zonas grasas. `fino` = tamaño del detalle según la escala."""
    m = bpy.data.materials.new(nombre)
    try: m.use_nodes = True
    except Exception: pass
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    out, P = N.new('ShaderNodeOutputMaterial'), N.new('ShaderNodeBsdfPrincipled')
    co = N.new('ShaderNodeAttribute'); co.attribute_name = 'pos0'; co = co.outputs['Vector']
    c = N.new('ShaderNodeAttribute'); c.attribute_name = 'Col'
    def ruido(esc, det=4, tipo='ShaderNodeTexNoise'):
        n = N.new(tipo); n.inputs['Scale'].default_value = esc
        if det and 'Detail' in n.inputs: n.inputs['Detail'].default_value = det
        L.new(co, n.inputs['Vector']); return n.outputs[0]
    def rango(s, a, b, x, y):
        r = N.new('ShaderNodeMapRange')
        for i, v in enumerate((a, b, x, y)): r.inputs[i + 1].default_value = v
        L.new(s, r.inputs[0]); return r.outputs[0]
    v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; L.new(c.outputs['Color'], v.inputs[0]); L.new(rango(ruido(14, 6), .3, .7, .86, 1.12), v.inputs['Scale'])
    w = N.new('ShaderNodeVectorMath'); w.operation = 'SCALE'; L.new(v.outputs[0], w.inputs[0]); L.new(rango(ruido(260, 3), .28, .4, .86, 1), w.inputs['Scale'])
    L.new(w.outputs[0], P.inputs['Base Color'])
    P.inputs['Subsurface Weight'].default_value = .22; P.inputs['Subsurface Radius'].default_value = (1, .32, .16); P.inputs['Subsurface Scale'].default_value = fino * .006
    L.new(rango(ruido(30, 5), .3, .7, brillo - .07, brillo + .1), P.inputs['Roughness']); P.inputs['Specular IOR Level'].default_value = .45
    P.inputs['Coat Weight'].default_value = .08; P.inputs['Coat Roughness'].default_value = .3
    prev = None
    for s, f, d in ((ruido(700, 0, 'ShaderNodeTexVoronoi'), .22, .00035), (ruido(260, 5), .16, .0006), (ruido(45, 4), .08, .0022)):
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = f; b.inputs['Distance'].default_value = d * fino; L.new(s, b.inputs['Height'])
        if prev: L.new(prev, b.inputs['Normal'])
        prev = b.outputs[0]
    L.new(prev, P.inputs['Normal']); L.new(prev, P.inputs['Coat Normal']); sh = P.outputs[0]
    if fog: sh = _niebla(N, L, sh, fog)
    L.new(sh, out.inputs[0]); return m


def _niebla(N, L, sh, fog):
    cd = N.new('ShaderNodeCameraData'); r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
    r.inputs[1].default_value, r.inputs[2].default_value = fog[1], fog[2]; L.new(cd.outputs['View Distance'], r.inputs[0])
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*fog[0], 1); x = N.new('ShaderNodeMixShader')
    L.new(r.outputs[0], x.inputs[0]); L.new(sh, x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); return x.outputs[0]


class Humano:
    def __init__(self, genero=.5, edad=.2, musculo=.3, peso=0., rasgos=(.4, .3, .3), tono='trigueno', pelo='corto', color_pelo=(.018, .010, .006),
                 iris=(.16, .07, .025), ropa=(.04, .10, .16), pantalon=(.03, .035, .05), piel=None, centro='spine03', escala=1.6, fog=None, detalle=2, rayosx=False):
        """genero 0 mujer..1 hombre; edad 0 joven..1 mayor; peso -1..1; pelo 'corto','rapado','rizado','largo','bob','flequillo','recogido' o None; piel = otro material (p. ej. cristal);
        centro = hueso que siempre queda en el origen, sea cual sea la pose; escala = metros a unidades (1.6 cuerpo entero, 4 busto, 9 cara, 20 un ojo); ropa=None deja solo cabeza y cuello;
        rayosx=True permite volverla transparente con h.rayosx(0..1) para ver lo que pongas dentro."""
        d = _datos(); self.s = escala; nom = list(d['nombres']); v = d['v'].copy(); F = d['formas']
        genero, edad = min(1, max(0, genero)), min(1, max(0, edad)); r = np.array(rasgos, float) / sum(rasgos)
        for sx, a in (('female', 1 - genero), ('male', genero)):
            for ed, b in (('young', 1 - edad), ('old', edad)):
                if a * b < 1e-4: continue
                for n, x in zip(('caucasian', 'african', 'asian'), r): v += a * b * x * F[nom.index(f'{n}-{sx}-{ed}')]
                mu, pe = max(0, min(1, musculo)), max(-1, min(1, peso)); k = max(0, 1 - mu - abs(pe))
                tot = mu + abs(pe) + k
                for n, x in (('averagemuscle-averageweight', k), ('maxmuscle-averageweight', mu), ('averagemuscle-maxweight', max(0, pe)), ('averagemuscle-minweight', max(0, -pe))):
                    if x: v += a * b * x / tot * F[nom.index(f'universal-{sx}-{ed}-{n}')]
        self.v0 = v / 10  # metros
        self.v0[np.unique(d['f_dientes_a']).astype(int)] += [0, -.003, -.0055]  # los de arriba asoman al sonreír o hablar, como en una boca real
        self.x = {n[2:]: F[i].astype(np.float32) / 10 for i, n in enumerate(nom) if n[:2] == 'x:'}
        self.hue = list(d['huesos']); self.pad = d['padre']; self.cab = self.v0[d['cab'].astype(int)].mean(1); self.cola = self.v0[d['cola'].astype(int)].mean(1)
        self.wi, self.w = d['wi'].astype(int), d['w'].astype(np.float32); self.ic = self.hue.index(centro)
        self.partes = []; tinte = np.array(TONOS.get(tono, tono), float); g = np.random.default_rng(5)
        cara, lab, par, ore, un, boc = (d['m_' + k].astype(float) for k in ('cara', 'labios', 'parpados', 'orejas', 'unas', 'boca'))
        col = np.tile(tinte, (len(v), 1)); p = self.v0
        ojo = [p[np.unique(d['f_ojo_' + k])] for k in 'id']; self.ojo = [(o.min(0) + o.max(0)) / 2 for o in ojo]; self.ro = float(np.ptp(ojo[0][:, 0]) / 2)
        nariz = p[np.where(cara > .5)[0]][np.argmin(p[np.where(cara > .5)[0]][:, 1])]
        rojo = lambda c, rad: np.exp(-(np.linalg.norm((p - c) * [1, .6, 1], axis=1) / rad) ** 2)
        rub = .8 * rojo(nariz, .018) + sum(.65 * rojo(o + np.array([math.copysign(.012, o[0]), -.02, -.038]), .024) for o in self.ojo) + .6 * ore
        col *= 1 + np.clip(rub, 0, 1)[:, None] * [.12, -.10, -.11]
        for m, c in ((lab, tinte * [1.0, .56, .62]), (par, tinte * [.86, .74, .74]), (un, tinte * .55 + [.36, .20, .17]), (boc, (.30, .05, .045))): col = col * (1 - m[:, None]) + m[:, None] * c
        # cejas: base pintada y pelos encima
        n = 13380; fp = d['f_piel'].astype(int)
        largo = np.zeros(n)
        self._zona_ceja = [(o + np.array([0, 0, self.ro * 1.75]), o) for o in self.ojo]
        for c, o in self._zona_ceja:
            s = math.copysign(1, o[0]); u = (p[:, 0] - o[0]) * s / .021 - .12; z = p[:, 2] - (c[2] - .0045 * u * u + .002 * u)
            m = np.exp(-(z / .0042) ** 2) * (np.abs(u + .1) < .9) * (p[:, 1] < o[1] + .012) * (cara > .2); col *= 1 - .45 * m[:, None]
        if pelo:
            m = self._cuero(p, np.mean(self.ojo, 0), None) * (np.arange(len(p)) < n) * (ore < .1) * (p[:, 2] > self.cab[self.hue.index('head')][2] - .03)
            col = col * (1 - .93 * m[:, None]) + .93 * m[:, None] * (np.array(color_pelo) * .8 + (.25 * tinte if pelo == 'rapado' else 0))
        if ropa is None:  # solo cabeza y cuello
            corte = self.cab[self.hue.index('neck01')][2] - .02; fp = fp[(p[fp][:, :, 2] > corte).all(1)]
        elif not rayosx:  # debajo de la ropa no hay cuerpo
            fp = fp[~self._tapado(fp, d)]
        self._malla('piel', fp, piel or _piel('piel', .42, escala, fog), detalle, col)
        op = lib.mat('ojo', attr='Col', rough=.04, coat=1, sss=0, fog=fog); vo, fo = ico(6); self.vo = vo
        ang = np.degrees(np.arccos(np.clip(-vo[:, 1], -1, 1))); az = np.arctan2(vo[:, 2], vo[:, 0])
        ray = .72 + .28 * np.sin(az * 47 + 2 * np.sin(az * 9)) * np.sin(az * 23 + 1); co_ = np.tile([.72, .64, .60], (len(vo), 1)).astype(float)
        ven = np.clip(ang - 38, 0, 40)[:, None] / 40; co_ = co_ * (1 - ven * [.05, .4, .4])
        ir = np.array(iris) * (ray * (1.5 - 1.0 * (ang / 29) ** 2))[:, None]; ir[ang > 25.5] *= .35
        a = np.clip((30 - ang) / 2, 0, 1)[:, None]; co_ = co_ * (1 - a) + ir * a; b = np.clip((12.5 - ang) / 1.2, 0, 1)[:, None]; co_ = co_ * (1 - b) + .002 * b
        self.vo = vo * (1 + .055 * np.exp(-(ang / 24) ** 2))[:, None]
        self.ojos = [mesh('ojo', self.vo, fo, op, attrs={'Col': co_}) for _ in self.ojo]
        for k, c in (('dientes_a', (.62, .56, .46)), ('dientes_b', (.62, .56, .46)), ('lengua', (.34, .07, .06))):
            self._malla(k, d['f_' + k].astype(int), lib.mat(k, c, rough=.2, coat=.6, fog=fog, emit=lambda N, L, co, c=c: (.10, c)), 1)
        self.mpelo = lib.mat('pelo', color_pelo, attr='Col', rough=.34, spec=.6, fog=fog)
        self._pelos(d, g, pelo, np.array(color_pelo, float), cara)
        if ropa is not None: self._ropa(d, ropa, pantalon, fog)
        self._rx = []
        if rayosx: self._preparar_rx()
        self.poner(POSES['de_pie'])

    def _preparar_rx(self):
        bpy.context.scene.cycles.transparent_max_bounces = 16
        for o in [o for o, _ in self.partes] + self.ojos + [self.pelo]:
            m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; piel = o.name.startswith('piel')
            if piel: k = o.modifiers.new('neutro', 'SMOOTH'); k.factor = .5; k.iterations = 0; self._neutro = k
            if 'RX' in N: self._rx.append((o, m)); continue
            out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); antes = out.inputs[0].links[0].from_socket
            v = N.new('ShaderNodeValue'); v.name = 'RX'; v.outputs[0].default_value = 0; tr = N.new('ShaderNodeBsdfTransparent'); vid = tr.outputs[0]
            if piel:  # vidrio azulado con el borde encendido
                lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.7; L.new(lw.outputs['Facing'], pw.inputs[0])
                e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (.25, .62, 1, 1); e.inputs[1].default_value = .9; e.name = 'BORDE'
                x = N.new('ShaderNodeMixShader'); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .75; L.new(pw.outputs[0], mu.inputs[0])
                fu = N.new('ShaderNodeAttribute'); fu.attribute_name = 'fuera'; m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(mu.outputs[0], m2.inputs[0]); L.new(fu.outputs['Fac'], m2.inputs[1])  # sin el interior de la boca
                L.new(m2.outputs[0], x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); vid = x.outputs[0]
            y = N.new('ShaderNodeMixShader'); L.new(v.outputs[0], y.inputs[0]); L.new(antes, y.inputs[1]); L.new(vid, y.inputs[2]); L.new(y.outputs[0], out.inputs[0]); self._rx.append((o, m))

    def rayosx(self, k, color=None):
        """k=0 persona normal; k=1 cuerpo de cristal. Llámalo en cada cuadro (necesita rayosx=True al crearla)."""
        k = min(1, max(0, float(k))); self._neutro.iterations = 12 if k > 0 else 0
        for o, m in self._rx:
            m.node_tree.nodes['RX'].outputs[0].default_value = k; o.hide_render = k > .97 and not o.name.startswith('piel')
            if color and 'BORDE' in m.node_tree.nodes: m.node_tree.nodes['BORDE'].inputs[0].default_value = (*color, 1)

    def _alturas(self):
        z = lambda h: self.cab[self.hue.index(h)]
        return z('neck01')[2], z('upperleg01.L')[2], z('foot.L')[2], z('lowerarm01.L'), z('upperarm01.L')

    def _ropa(self, d, ropa, pantalon, fog):
        from scipy.sparse import csr_matrix, identity, vstack
        cu, ca, to, codo, hom = self._alturas(); N = len(self.v0); brazo = np.zeros(N)
        ib = [i for i, h in enumerate(self.hue) if h[:-2] in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist')]
        for k in range(self.wi.shape[1]): brazo += self.w[:, k] * np.isin(self.wi[:, k], ib)
        eje = np.array([abs(codo[0]) - abs(hom[0]), codo[1] - hom[1], codo[2] - hom[2]]); l2 = eje @ eje; cy = self.cab[self.hue.index('neck01')][1]
        q = np.abs(self.v0) * [1, 0, 0] + self.v0 * [0, 1, 1]; man = ((q - np.abs(hom) * [1, 0, 0] - hom * [0, 1, 1]) @ eje) / l2 * np.sqrt(l2)
        cuello = cu + .004 - .055 * np.clip(1.12 - np.hypot(self.v0[:, 0], .028) / .085, 0, 1) * lib.ss(-self.v0[:, 1], -cy - .02, -cy + .05)
        z = self.v0[:, 2]; manga = np.where(brazo > .35, .62 * np.sqrt(l2) - man, 1.)
        campos = {'camiseta': np.minimum(np.minimum(cuello - z, z - (ca - .06)), manga), 'pantalon': np.minimum(ca + .06 - z, z - (to + .035)) - 9 * (brazo > .35)}
        for nom, c, gros in (('camiseta', ropa, .011), ('pantalon', pantalon, .006)):
            f = d['f_traje'].astype(int); F = campos[nom]; f = f[(F[f] > -.03).any(1)]; B = identity(N, format='csr', dtype=np.float32)
            for _ in range(2):  # más caras, para cortar limpio
                n0 = B.shape[0]; e = np.sort(np.stack([f, np.roll(f, -1, 1)], -1).reshape(-1, 2), 1); u, iv = np.unique(e, axis=0, return_inverse=True); iv = iv.reshape(-1, 4); m, k = len(u), len(f)
                S = csr_matrix((np.full(2 * m, .5), (np.repeat(np.arange(m), 2), u.ravel())), (m, n0)); C = csr_matrix((np.full(4 * k, .25), (np.repeat(np.arange(k), 4), f.ravel())), (k, n0))
                B = vstack([B, S @ B, C @ B]).tocsr(); ce = n0 + m + np.arange(k); iv = iv + n0
                f = np.concatenate([np.stack([f[:, i], iv[:, i], ce, iv[:, i - 1]], 1) for i in range(4)])
            G = B @ F; f = f[(G[f] > 0).sum(1) >= 2]; us = np.unique(f); inv = np.zeros(us.max() + 1, int); inv[us] = np.arange(len(us)); f = inv[f]; B = B[us]; G = G[us]
            # los puntos que sobran por fuera se llevan justo al borde
            v = B @ self.v0; fuera = G < 0; e = np.concatenate([np.stack([f[:, i], f[:, (i + 1) % 4]], 1) for i in range(4)]); e = np.r_[e, e[:, ::-1]]; e = e[fuera[e[:, 0]] & ~fuera[e[:, 1]]]
            ult = np.full(len(us), -1); ult[e[:, 0]] = e[:, 1]; k = np.where(ult >= 0)[0]; a = (G[ult[k]] / (G[ult[k]] - G[k]))[:, None]
            I = B.tolil(); X = B[k].multiply(a) + B[ult[k]].multiply(1 - a); D = csr_matrix((np.ones(len(k)), (k, np.arange(len(k)))), (len(us), len(k))); queda = np.ones(len(us)); queda[k] = 0
            B = (csr_matrix((queda, (np.arange(len(us)), np.arange(len(us)))), (len(us),) * 2) @ B + D @ X.tocsr()).astype(np.float32); v = B @ self.v0
            m = lib.mat(nom, c, var=(9 / self.s, .15), bump=((700 / self.s, .25, 'n'), (14 / self.s, .3, 'n')), rough=.85, spec=.2, fog=fog); o = mesh(nom, v, f, m); self.partes.append((o, B))
            k = o.modifiers.new('suave', 'SMOOTH'); k.factor = .5; k.iterations = 6
            k = o.modifiers.new('fuera', 'DISPLACE'); k.strength = gros * self.s; k.mid_level = 0
            x = bpy.data.textures.new('arruga', 'CLOUDS'); x.noise_scale = .09 * self.s; x.noise_depth = 2
            a = o.modifiers.new('arrugas', 'DISPLACE'); a.texture = x; a.strength = .018 * self.s; a.mid_level = .4
            h = o.modifiers.new('tela', 'SOLIDIFY'); h.thickness = .003 * self.s
        fp = d['f_piel'].astype(int); o = self._malla('zapatos', fp[(self.v0[fp][:, :, 2] < to + .015).all(1)], lib.mat('zapato', (.75, .73, .70), bump=((60 / self.s, .2, 'n'),), rough=.5, fog=fog), 1)
        k = o.modifiers.new('suave', 'SMOOTH'); k.factor = .5; k.iterations = 40; k = o.modifiers.new('fuera', 'DISPLACE'); k.strength = .014 * self.s; k.mid_level = 0

    def _tapado(self, f, d):
        cu, ca, to, _, _ = self._alturas(); p = self.v0[f]; x, z = np.abs(p[..., 0]), p[..., 2]
        ib = [i for i, h in enumerate(self.hue) if h[:-2] in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist') or 'finger' in h or 'metacarpal' in h]
        br = (self.w * np.isin(self.wi, ib)).sum(1)[f]
        return ((z < cu - .075) & (z > to + .07) & (br < .1)).all(1) | (z < to - .01).all(1)

    def _malla(self, nombre, f, m, sub, col=None):
        us = np.unique(f); inv = np.zeros(us.max() + 1, int); inv[us] = np.arange(len(us))
        at = {'pos0': np.zeros((1, 3))}; o = mesh(nombre, self.v0[us], inv[f], m, attrs={} if col is None else {'Col': col[us]})
        a = o.data.attributes.new('pos0', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', self.v0[us].astype(np.float32).ravel())
        a = o.data.attributes.new('fuera', 'FLOAT', 'POINT'); a.data.foreach_set('value', 1 - np.clip(_datos()['m_boca'][us].astype(np.float32) * 3, 0, 1))
        if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
        self.partes.append((o, us)); return o

    def _hebra(self, raices, normales, caidas, largo, grosor, g, n=5):
        """Hebras de 3 lados: raíz, sale por la normal y se dobla hacia `caidas`."""
        t = np.linspace(0, 1, n)[None, :, None]; l = largo[:, None, None]
        pt = raices[:, None] + l * (normales[:, None] * (t - .45 * t ** 2) + caidas[:, None] * (.25 * t + .75 * t ** 2))
        lado = np.cross(caidas + normales * .3 + 1e-4, normales); lado /= np.linalg.norm(lado, axis=1)[:, None] + 1e-9; otro = np.cross(lado, normales)
        a = np.arange(3) * 2 * np.pi / 3; gr = (grosor * (1 - .75 * np.linspace(0, 1, n) ** 2))[None, :, None, None]
        v = pt[:, :, None] + gr * (np.cos(a)[None, None, :, None] * lado[:, None, None] + np.sin(a)[None, None, :, None] * otro[:, None, None])
        m = len(raices); b = (np.arange(m)[:, None, None] * n + np.arange(n - 1)[None, :, None]) * 3; j = np.arange(3)[None, None]
        return v.reshape(-1, 3), np.stack([b + j, b + (j + 1) % 3, b + 3 + (j + 1) % 3, b + 3 + j], -1).reshape(-1, 4)

    def _muestrear(self, f, peso, cuantas, g):
        p = self.v0; a, b, c, e = (p[f[:, i]] for i in range(4)); nor = np.cross(c - a, e - b); area = np.linalg.norm(nor, axis=1); q = area * peso
        i = g.choice(len(f), cuantas, p=q / q.sum()); u, w = g.random((2, cuantas, 1)); nor = nor / (area[:, None] + 1e-12)
        return (a[i] * (1 - u) + b[i] * u) * (1 - w) + (e[i] * (1 - u) + c[i] * u) * w, nor[i]

    def _cuero(self, q, cen, tapa):
        """0..1: dónde nace el pelo, con un borde irregular y suave."""
        x, y, z = q[:, 0], q[:, 1], q[:, 2]; ss = lib.ss; nu = self.cab[self.hue.index('head')][2]
        linea = cen[2] + .066 - .9 * np.clip(np.abs(x) - .035, 0, .03) + .0025 * np.sin(x * 310) + .002 * np.sin(x * 130 + 1)
        sien = cen[1] + .052 + .25 * np.clip(cen[2] + .02 - z, 0, .06) + .002 * np.sin(z * 260)
        arriba, lado = ss(z, linea - .004, linea + .008), ss(y, sien - .004, sien + .010) * ss(z, nu - .008 + .2 * np.clip(cen[1] + .12 - y, 0, .2), nu + .02 + .2 * np.clip(cen[1] + .12 - y, 0, .2))
        return np.maximum(arriba, lado)

    def _pelos(self, d, g, estilo, color, cara):
        p, f = self.v0, d['f_piel'].astype(int); c = p[f].mean(1); tapa = p[np.unique(d['f_pelo'])]; piezas, tonos = [], []
        def suma(v, fa, por=15): piezas.append((v, fa)); k = -(-len(v) // por); tonos.append(np.repeat(color * g.uniform(.6, 1.7, (k, 1)), por, 0)[:len(v)])  # un tono por hebra
        cen = np.mean(self.ojo, 0); alto = p[f[:, 0]][:, 2].max()
        for zc, o in self._zona_ceja:  # cejas
            s = math.copysign(1, o[0]); u = (c[:, 0] - o[0]) * s / .021 - .12; z = c[:, 2] - (zc[2] - .0045 * u * u + .002 * u)
            w = np.exp(-(z / .006) ** 2) * (np.abs(u) < 1.25) * (c[:, 1] < o[1] + .012) * (cara[f].mean(1) > .2) * (c[:, 2] > o[2] + self.ro * .8)
            if w.sum() > 0:
                r, n = self._muestrear(f, w, 9000, g); q = (r[:, 0] - o[0]) * s / .021 - .12; z = r[:, 2] - (zc[2] - .0045 * q * q + .002 * q)
                ok = np.where((q > -1) & (q < .82) & (np.abs(z) < .0036 * (1 - .45 * np.clip(q, 0, 1)) * g.uniform(.4, 1.1, len(q))))[0][:330]; ok = np.resize(ok, 330); r, n, q = r[ok], n[ok], q[ok]
                dir_ = np.c_[s * np.ones(len(r)), np.zeros(len(r)), .55 - .8 * np.clip(q, -1, 1)] + g.normal(0, .14, (len(r), 3)); dir_ -= n * ((dir_ * n).sum(1) - .12)[:, None]; dir_ /= np.linalg.norm(dir_, axis=1)[:, None]
                suma(*self._hebra(r, n * .3, dir_, g.uniform(.005, .009, len(r)), .00016, g))
        us = np.unique(d['f_pestanas']); 
        for lado in (1, -1):  # pestañas: salen del borde de cada párpado
            o = self.ojo[0] if self.ojo[0][0] * lado > 0 else self.ojo[1]; q = p[us]; q = q[q[:, 0] * lado > 0]; arr = q[q[:, 2] > np.median(q[:, 2])]
            for grupo, sg, cu, lar in ((arr, 1, 190, .0085), (q[q[:, 2] <= np.median(q[:, 2])], -1, 80, .005)):
                dist = np.linalg.norm(grupo - o, axis=1); borde = grupo[dist < np.percentile(dist, 45)]
                if len(borde) < 3: continue
                borde = borde[np.argsort(borde[:, 0])]; k = np.sort(g.uniform(0, len(borde) - 1.001, cu)); i = k.astype(int); r = borde[i] + (borde[i + 1] - borde[i]) * (k - i)[:, None]
                n = np.c_[(r[:, 0] - o[0]) * 28, -np.ones(cu) , np.full(cu, -.15 * sg)]; n /= np.linalg.norm(n, axis=1)[:, None]
                suma(*self._hebra(r, n, np.tile([0, -.35, .75 * sg], (cu, 1)) + n * .2, g.uniform(.7, 1.1, cu) * lar, .00013, g))
        if estilo:
            zona = lambda q: self._cuero(q, cen, tapa)
            w = (zona(c) > .02) & (d['m_orejas'][f].mean(1) < .1)
            peinado = estilo if estilo in PEINADOS else 'corto'; lar, cu, gro = PEINADOS[peinado]
            r, n = self._muestrear(f, w.astype(float) + 1e-12, int(cu * 1.5), g); ok = np.where(zona(r) > g.uniform(.15, .75, len(r)))[0][:cu]; r, n, cu = r[ok], n[ok], len(ok)
            cor = np.array([.012, cen[1] + .125, alto])  # remolino de la coronilla: de ahí sale el pelo hacia todos lados
            rad = r - cor; rad[:, 2] = 0; rad /= np.linalg.norm(rad, axis=1)[:, None] + .02; por = 15
            if peinado in ('largo', 'bob', 'flequillo'):
                self._estilo = peinado; v, fa = self._largo(r, n, rad, np.full(cu, lar), gro, g, cen); por = getattr(self, '_por_hebra', 15)
            elif peinado == 'recogido':
                v, fa = self._recogido(r, n, gro, g, cen); por = self._por_hebra
            elif peinado == 'rizado':
                v, fa = self._rizado(r, n, lar, gro, g); por = self._por_hebra
            else:  # corto y rapado: peinado desde la coronilla, arriba más largo que a los lados
                frente = np.clip((cen[1] + .07 - r[:, 1]) / .06, 0, 1)[:, None]; dir_ = rad + frente * [.75, .25, .10] + [0, 0, -.35] * (1 - np.clip(n[:, 2:], 0, 1)) + np.sin(r[:, :1] * 95) * [.10, .06, .08] + g.normal(0, .12, (cu, 3))
                dir_ -= n * (dir_ * n).sum(1)[:, None]; dir_ /= np.linalg.norm(dir_, axis=1)[:, None] + 1e-9
                alt = np.clip((r[:, 2] - cen[2] - .02) / .09, .3, 1); v, fa = self._hebra(r, n * .55, dir_ * .95 + g.normal(0, .09, (cu, 3)), lar * alt * g.uniform(.65, 1.1, cu), gro, g)
            suma(v, fa, por)
        v, fa = lib.join(piezas); self.vpelo = v; self.pelo = mesh('pelo', v, fa, self.mpelo, attrs={'Col': np.concatenate(tonos)})
        self.n_cejas = None

    def _cinta(self, P, gro):
        """Hebras de 3 lados a partir de sus puntos P (hebra, punto, xyz)."""
        m, nn = P.shape[:2]; T = np.gradient(P, axis=1); T /= np.linalg.norm(T, axis=2)[..., None] + 1e-9
        s = np.cross(T, [.3, .9, .2]); s /= np.linalg.norm(s, axis=2)[..., None] + 1e-9; o = np.cross(T, s); a = np.arange(3) * 2 * np.pi / 3
        gr = (gro * (1 - .7 * np.linspace(0, 1, nn) ** 4))[None, :, None, None]
        v = P[:, :, None] + gr * (np.cos(a)[None, None, :, None] * s[:, :, None] + np.sin(a)[None, None, :, None] * o[:, :, None])
        b = (np.arange(m)[:, None, None] * nn + np.arange(nn - 1)[None, :, None]) * 3; j = np.arange(3)[None, None]
        self._por_hebra = nn * 3; self.hebras = (m, nn); return v.reshape(-1, 3), np.stack([b + j, b + (j + 1) % 3, b + 3 + (j + 1) % 3, b + 3 + j], -1).reshape(-1, 4)

    def _mechones(self, r, P, g, cuantos, fuerza):
        """Junta las hebras en mechones hacia la punta: así se lee como pelo y no como alambres."""
        from scipy.spatial import cKDTree
        guia = g.choice(len(r), cuantos, replace=False); x = np.c_[r, .5 * P[:, -1]]; k = guia[cKDTree(x[guia]).query(x)[1]]  # raíz y punta cercanas: nunca cruza la raya
        s = np.linspace(0, 1, P.shape[1])[None, :, None] ** 1.3 * fuerza * g.uniform(.5, 1, (len(r), 1, 1)); return P * (1 - s) + P[k] * s, k

    def _choque(self, ropa=True):
        """Superficie de la cabeza (y de los hombros) con sus normales, para que el pelo resbale por fuera."""
        from scipy.spatial import cKDTree
        D = _datos(); fp, ft = D['f_piel'].astype(int), D['f_traje'].astype(int); us = np.r_[np.arange(13380), np.unique(ft)] if ropa else np.arange(13380); nv = np.zeros_like(self.v0)
        for fa in (fp, ft):
            a, b, c, e = (self.v0[fa[:, i]] for i in range(4)); x = np.cross(c - a, e - b)
            for i in range(4): np.add.at(nv, fa[:, i], x)
        nv /= np.linalg.norm(nv, axis=1)[:, None] + 1e-9; q0 = self.v0[us]; nv = nv[us]; ar = cKDTree(q0)
        def fuera(q, capa, pega=0):  # pega > 0: además lo acerca, para que no salga disparado de la cabeza
            m = ar.query(q)[1]; h = ((q - q0[m]) * nv[m]).sum(1)[:, None]; return q + nv[m] * np.clip(capa - h, -.02 * pega, .04)
        return fuera

    def _largo(self, r, n, rad, l, gro, g, ojo):
        """Melena: sale de la raya y de la coronilla, resbala por el cráneo, deja libre la cara y cae por detrás de los hombros.
        r, n = raíces y normales; rad = hacia afuera desde la coronilla; l = largo; ojo = punto entre los ojos."""
        estilo = getattr(self, '_estilo', 'largo'); m = len(r); fuera = self._choque(); capa = (.003 + .012 * g.random(m) ** 1.4)[:, None]
        raya = .018 if estilo != 'flequillo' else 0; sg = np.where(r[:, 0] > raya, 1., -1.); at = lib.ss(r[:, 1], ojo[1] + .085, ojo[1] + .15)[:, None]  # 0 delante, 1 detrás de la coronilla
        fle = (estilo == 'flequillo') & (r[:, 1] < ojo[1] + .085) & (np.abs(r[:, 0]) < .046) & (r[:, 2] > ojo[2] + .035)
        ob = np.c_[sg, .30 + 0 * sg, -.12 + 0 * sg] * (1 - at) + (rad + [0, 0, -.1]) * at; ob = np.where(fle[:, None], np.c_[r[:, 0] * 3, -np.ones(m), -.15 * np.ones(m)], ob)
        corte = np.where(fle, ojo[2] + .024, ojo[2] - l) + g.normal(0, .0015 if estilo != 'largo' else .012, m) + (.35 * np.clip(np.abs(r[:, 0]), 0, .07) if estilo == 'largo' else 0)
        d_ = ob * .8 + n * .5; pt = [r]; paso = .0085; K = int((l.max() + .20) / paso); lat = ~fle; hombro = self.cab[self.hue.index('neck01')]
        for i in range(K - 1):
            q = pt[-1]; baja = np.maximum(np.clip((r[:, 2] - q[:, 2]) / .05, 0, 1), lib.ss(ojo[2] + .055 - q[:, 2], 0, .05))[:, None]; cae = np.c_[0 * sg, np.where(lat, np.clip((hombro[1] + .015 - q[:, 1]) * 9, 0, .5) * (q[:, 2] < ojo[2] - .05), 0), -np.ones(m)]
            obj = ob * (1 - baja) + cae * baja; obj /= np.linalg.norm(obj, axis=1)[:, None] + 1e-9; d_ = d_ * .6 + obj * .4; d_[:, 2] -= .08
            q = q + paso * d_ / (np.linalg.norm(d_, axis=1)[:, None] + 1e-9)
            for _ in range(2): q = fuera(q, capa * min(1, (i + 1) / 4) + (.010 * lib.ss(ojo[2] - .10 - q[:, 2:], 0, .04)), lib.ss(q[:, 2:], ojo[2] - .03, ojo[2] + .03))
            c = lat & (q[:, 1] < ojo[1] + .085) & (q[:, 2] < ojo[2] + .045); k = lib.ss(ojo[2] + .045 - q[c, 2], 0, .03)  # la cara queda libre
            q[c, 0] += k * (sg[c] * np.maximum(np.abs(q[c, 0]), .070 + .5 * capa[c, 0]) - q[c, 0]); q[c, 1] += k * (np.maximum(q[c, 1], ojo[1] + .020 + .8 * capa[c, 0]) - q[c, 1])
            if fle.any() and i > 9: q[fle, 1] = np.minimum(q[fle, 1], ojo[1] + .004)
            d_ = (q - pt[-1]) / paso; pt.append(q)
        P = np.stack(pt, 1); z = np.minimum.accumulate(P[..., 2], 1); fin = np.argmax(z < corte[:, None], 1).astype(float); fin[fin == 0] = K - 1; nn = 20
        s = np.linspace(0, 1, nn)[None] * fin[:, None]; j = np.minimum(s.astype(int), K - 2); x = (s - j)[..., None]; I = np.arange(m)[:, None]; P = P[I, j] * (1 - x) + P[I, j + 1] * x
        P, k = self._mechones(r, P, g, 420, .55 if estilo == 'largo' else .35); on = {'largo': .0055, 'bob': .002}.get(estilo, 0); f = g.uniform(0, 6.3, m)[k] + g.normal(0, .25, m)
        t = np.linspace(0, 1, nn)[None]; amp = on * lib.ss(t, .3, .8) * np.sin(t * (13 if estilo == 'largo' else 8) + f[:, None]); P[..., 0] += amp * np.where(np.abs(P[..., 1] - ojo[1]) < .1, .5, 1); P[..., 1] += amp * .8
        self.fle = fle; return self._cinta(P, gro)

    def _recogido(self, r, n, gro, g, ojo):
        """Pelo estirado hacia atrás y moño en la coronilla."""
        from scipy.spatial.transform import Rotation
        fuera = self._choque(False); m = len(r); capa = (.0015 + .0045 * g.random(m))[:, None]; mono = np.array([0, ojo[1] + .178, ojo[2] + .072]); nn = 16; pt = [r]; q = r
        for i in range(nn - 1):
            q = q + (mono + g.normal(0, .006, (m, 3)) - q) / (nn - 1 - i); q = fuera(q, capa * min(1, (i + 1) / 3)) if i < nn - 3 else q; pt.append(q)
        P = [np.stack(pt, 1)]; mc = 5200; cen = mono + [0, .020, .010]; a0, b = g.uniform(0, 6.3, (2, mc, 1)); ra = .024 * np.sqrt(g.uniform(.55, 1, (mc, 1))); t = np.linspace(0, 2.6, nn)[None]
        tor = np.stack([(.024 + ra * np.cos(b + t * .8)) * np.cos(a0 + t), (.024 + ra * np.cos(b + t * .8)) * np.sin(a0 + t), ra * .95 * np.sin(b + t * .8)], -1)
        P.append(tor @ Rotation.from_euler('x', -55, degrees=True).as_matrix().T + cen); return self._cinta(np.concatenate(P), gro)

    def _rizado(self, r, n, lar, gro, g):
        """Rizos: cada mechón es un muelle que sale de la raíz; volumen redondo."""
        m = len(r); nn = 20; t = np.linspace(0, 1, nn)[None, :, None]; cen = r.mean(0) - [0, 0, .02]; ha = r - cen; ha /= np.linalg.norm(ha, axis=1)[:, None]; ha = ha * .75 + n * .35 + [0, 0, -.12]
        from scipy.spatial import cKDTree
        guia = g.choice(m, 900, replace=False); k = cKDTree(r[guia]).query(r)[1]; ha = ha * .35 + ha[guia][k] * .65 + g.normal(0, .16, (900, 3))[k]; u = np.cross(ha, [.2, .5, .8]); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(ha, u); w /= np.linalg.norm(w, axis=1)[:, None]
        fa = (g.uniform(0, 6.3, 900)[k] + g.normal(0, .35, m))[:, None, None]; vu = g.uniform(2.2, 3.4, 900)[k][:, None, None] * 6.283; ll = (lar * g.uniform(.6, 1.15, 900)[k] * g.uniform(.9, 1.05, m))[:, None, None]; ro = (.0042 + g.normal(0, .0006, m))[:, None, None] * np.minimum(1, t * 5)
        ju = (r[guia][k] - r)[:, None] * .6 * np.minimum(1, t * 3); return self._cinta(r[:, None] + ju + ha[:, None] * t * ll + ro * (np.cos(vu * t + fa) * u[:, None] + np.sin(vu * t + fa) * w[:, None]), gro)

    def poner(self, pose=None, gesto=None, mirada=None, mover=(0, 0, 0)):
        """pose = {'hueso': (gradosX, gradosY, gradosZ)}; gesto = {'susto': .8, 'mouth-open': .3}; mirada = punto que mira; mover = desplazar todo."""
        v = self.v0.copy(); q = {}
        for k, x in (gesto or {}).items():
            for m, y in GESTOS.get(k, {k: 1}).items(): q[m] = q.get(m, 0) + x * y
        for l in ('left', 'right'):  # mirada despierta: en reposo la malla trae los párpados caídos
            q[f'eye-{l}-opened-up'] = q.get(f'eye-{l}-opened-up', 0) + .4 * max(0, 1 - q.get(f'eye-{l}-closure', 0) - q.get(f'eye-{l}-slit', 0))
        if 'mouth-corner-puller' in q: q['mouth-corner-puller'] = min(q['mouth-corner-puller'], 1.05 - .9 * min(1, q.get('mouth-open', 0)))  # muy abierta y sonriendo a tope se rompía la comisura
        for m, x in q.items():
            if m not in self.x: raise KeyError(f"gesto desconocido: {m}. Hay: {', '.join(GESTOS)} o {', '.join(self.x)}")
            v += np.float32(min(1.2, x)) * self.x[m]
        R = np.zeros((len(self.hue), 3, 3)); t = np.zeros((len(self.hue), 3)); pose = pose or {}
        malos = set(pose) - set(self.hue)
        if malos: raise KeyError(f"hueso desconocido: {malos}. Hay: {', '.join(self.hue)}")
        for i, h in enumerate(self.hue):
            pa = self.pad[i]; A, b = (R[pa], t[pa]) if pa >= 0 else (np.eye(3), np.zeros(3))
            r = np.array(Euler([math.radians(x) for x in pose[h]], 'YXZ').to_matrix()) if h in pose else np.eye(3)
            R[i] = r @ A; t[i] = A @ self.cab[i] + b - R[i] @ self.cab[i]
        self.R, self.t = R, t; self.des = np.array(mover, float) - (R[self.ic] @ self.cab[self.ic] + t[self.ic])
        fin = np.einsum('nk,nkij,nj->ni', self.w, R[self.wi], v) + np.einsum('nk,nki->ni', self.w, t[self.wi])
        for o, us in self.partes: setv(o, ((fin[us] if us.ndim == 1 else us @ fin) + self.des) * self.s)
        i = self.hue.index('head'); H = lambda p: (p @ R[i].T + t[i] + self.des) * self.s
        # cejas y pestañas siguen los gestos: cada hebra copia el movimiento de la piel más cercana
        if not hasattr(self, '_cerca'):
            from scipy.spatial import cKDTree
            ra = self.vpelo[: (2 * 330 + 2 * 270) * 15:15]; ps = np.unique(_datos()['f_pestanas']).astype(int)
            self._cerca = np.r_[cKDTree(self.v0[:13380]).query(ra[:660])[1], ps[cKDTree(self.v0[ps]).query(ra[660:])[1]]] if len(ra) > 660 else cKDTree(self.v0[:13380]).query(ra)[1]
        dv = (v - self.v0)[self._cerca]; pel = self.vpelo.copy(); m = min(len(dv) * 15, len(pel)); pel[:m] += np.repeat(dv, 15, 0)[:m]
        for a in range(660, len(dv), 270):  # las pestañas de arriba bajan y apuntan hacia abajo al cerrar el ojo
            izq = pel[a * 15, 0] > 0; c = min(1, q.get('eye-left-closure' if izq else 'eye-right-closure', 0)); h = pel[a * 15:(a + 190) * 15].reshape(190, 15, 3); r0 = h[:, :3].mean(1, keepdims=True)
            d = h - r0; d[..., 2] *= 1 - 1.55 * c; d[..., 1] *= 1 + .25 * c; pel[a * 15:(a + 190) * 15] = (r0 + d).reshape(-1, 3)
        if not hasattr(self, '_wcae'):  # la melena cuelga: lo que baja del mentón sigue al torso, no gira tieso con la cabeza
            zt = self.cab[self.hue.index('neck01')][2]; self._wcae = lib.ss(zt + .075 - self.vpelo[:, 2:], 0, .11)
        it = self.hue.index('spine01') if 'spine01' in self.hue else self.hue.index('neck01'); T_ = lambda p: (p @ R[it].T + t[it] + self.des) * self.s
        setv(self.pelo, H(pel) if self._wcae.max() < .01 else H(pel) * (1 - self._wcae) + T_(pel) * self._wcae)
        for o, c in zip(self.ojos, self.ojo):
            c2 = H(c); G = R[i]
            if mirada is not None:
                u = np.array(mirada, float) - c2; u /= np.linalg.norm(u); G = np.array(Vector(u).to_track_quat('-Y', 'Z').to_matrix())
            setv(o, c2 + (self.vo * self.ro * self.s * .985) @ G.T)

    def punto(self, hueso, extremo=False):
        """Posición actual de un hueso ('head', 'hand' = 'wrist.L', 'finger2-3.R'…); extremo=True da la punta. También 'ojo', 'boca', 'oreja.L' y 'oreja.R'."""
        i = self.hue.index({'boca': 'jaw', 'ojo': 'head', 'oreja.L': 'head', 'oreja.R': 'head'}.get(hueso, hueso)); p = (self.cola if extremo else self.cab)[i]
        if hueso == 'ojo': p = self.ojo[0]
        if hueso in ('oreja.L', 'oreja.R'):
            m = _datos()['m_orejas'] > .5; p = self.v0[np.where(m & ((self.v0[:, 0] > 0) == (hueso[-1] == 'L')))[0]].mean(0)
        if hueso == 'boca': p = self.v0[np.where(_datos()['m_labios'] > .5)[0]].mean(0)
        return (self.R[i] @ p + self.t[i] + self.des) * self.s
