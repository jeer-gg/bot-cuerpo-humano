from lib import *
from humano import *
import humano
from mathutils import Matrix, Euler, Vector

BURDEOS = (.17, .012, .028); GRIS = (.235, .245, .262); CREMA = (.74, .62, .42); CASTANO = (.050, .022, .010); AMARILLO = (.78, .50, .105); NOGAL = (.17, .062, .022); OLIVA = (.105, .115, .022)
S = 2.0; YD = .62; XC = .275; HC = .545    # metros a unidades; pared de la puerta; sillas a ±XC; altura de la cadera sentada


def giro3(g):
    a, b, c = (math.radians(x) for x in g); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ X @ Y
gr = lambda r: tuple(math.degrees(v) for v in Matrix(np.asarray(r).tolist()).to_euler('YXZ'))


class Persona(Humano):
    """Ropa de manga larga con solapas; pelo con raya al medio y moño bajo."""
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
    def vestir(self, ropa, blusa=CREMA, z0=.30, abre=.24, sol=.034):
        for o, B in self.partes:
            if not o.name.startswith('camiseta'): continue
            p = B @ self.v0; d = np.where(p[:, 1] < -.02, abre * (p[:, 2] - z0) - np.abs(p[:, 0]), -.3).astype(np.float32); a = o.data.attributes.new('dv', 'FLOAT', 'POINT'); a.data.foreach_set('value', d)
            G = o.vertex_groups.new(name='g'); q = np.round(.35 + .65 * ss(-d, -.012, .012) - .25 * ss(-d, sol - .008, sol + .008), 2)
            for x in np.unique(q): G.add([int(i) for i in np.where(q == x)[0]], float(x), 'REPLACE')
            o.modifiers['fuera'].vertex_group = 'g'; o.modifiers['arrugas'].strength *= .45
            m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; P = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); at_ = N.new('ShaderNodeAttribute'); at_.attribute_name = 'dv'
            r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; c = lambda k: (*[x * k for x in ropa], 1); u = lambda x: .5 + x * 5; L.new(nodo_mat(N, L, 'ADD', nodo_mat(N, L, 'MULTIPLY', at_.outputs['Fac'], 5), .5), r.inputs[0])
            e[0].position = u(-sol - .003); e[0].color = c(1); e[1].position = u(.0015); e[1].color = (*blusa, 1)
            for x, col in ((-sol - .0012, c(.25)), (-sol + .0012, c(.25)), (-sol + .003, c(1.35)), (-.003, c(1.35)), (-.001, c(.3))): q = e.new(u(x)); q.color = col
            L.new(r.outputs[0], P.inputs['Base Color'])
    def pecas(self):
        o, us = self.partes[0]; z = self.v0[us]; w = np.exp(-((z[:, 2] - .642) / .020) ** 2) * (z[:, 1] < -.095); o.data.attributes.new('peca', 'FLOAT', 'POINT').data.foreach_set('value', w.astype(np.float32))
        m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x); P = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); s = P.inputs['Base Color'].links[0].from_socket; f = None; co = N.new('ShaderNodeAttribute'); co.attribute_name = 'pos0'
        for esc, um in ((230, .32), (380, .26)):
            vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = esc; L.new(co.outputs['Vector'], vo.inputs['Vector']); q = N.new('ShaderNodeMapRange'); q.inputs[1].default_value = um; q.inputs[2].default_value = um * .5; L.new(vo.outputs['Distance'], q.inputs[0])
            se = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], se.inputs[0]); k = M('MULTIPLY', q.outputs[0], M('GREATER_THAN', se.outputs[0], .40)); f = k if f is None else M('MAXIMUM', f, k)
        pe = N.new('ShaderNodeAttribute'); pe.attribute_name = 'peca'; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(M('MULTIPLY', M('MULTIPLY', f, pe.outputs['Fac']), .75), x.inputs[0]); L.new(s, x.inputs[6]); x.inputs[7].default_value = (.15, .048, .020, 1); L.new(x.outputs[2], P.inputs['Base Color'])
    def fk(self, pose):
        R_ = np.zeros((len(self.hue), 3, 3)); t = np.zeros((len(self.hue), 3))
        for i, h in enumerate(self.hue):
            pa = self.pad[i]; A, b = (R_[pa], t[pa]) if pa >= 0 else (np.eye(3), np.zeros(3)); r = giro3(pose[h]) if h in pose else np.eye(3); R_[i] = r @ A; t[i] = A @ self.cab[i] + b - R_[i] @ self.cab[i]
        return R_, t, -(R_[self.ic] @ self.cab[self.ic] + t[self.ic])
    def donde(self, pose, hueso, fin=False):
        R_, t, d = self.fk(pose); i = self.hue.index(hueso); return R_[i] @ (self.cola if fin else self.cab)[i] + t[i] + d
    def alcanzar(self, pose, lado, muneca, codo, dire, palma, dobla, pulgar=None):
        """Muñeca y codo a un punto (metros desde el centro), mano orientada, dedos doblados y pulgar apuntando a `pulgar`."""
        from scipy.optimize import least_squares
        pose = dict(pose); a, b, w = f'upperarm01.{lado}', f'lowerarm01.{lado}', f'wrist.{lado}'; x0 = np.r_[pose.get(a, (0, 0, 0)), pose.get(b, (0, 0, 0))]; hu = self.hue
        def res(x):
            p = {**pose, a: tuple(x[:3]), b: tuple(x[3:])}; R_, t, d = self.fk(p); q = lambda n: (lambda i: R_[i] @ self.cab[i] + t[i] + d)(hu.index(n)); return np.r_[(q(w) - muneca) * 40, (q(b) - codo) * 2.5, (x - x0) * .0004]
        x = least_squares(res, x0, max_nfev=40).x; pose[a], pose[b] = tuple(x[:3]), tuple(x[3:]); print('error mano', np.linalg.norm(self.donde(pose, w) - muneca).round(3))
        c = lambda n: self.cab[hu.index(f'{n}.{lado}')]; un = lambda v: v / np.linalg.norm(v); marco = lambda d, n: (lambda d, n: np.stack([d, n, np.cross(d, n)], 1))(un(d), un(n - d * (n @ d) / (d @ d)))
        d0 = c('finger3-1') - c('wrist'); tr = c('finger2-1') - c('finger5-1'); n0 = np.cross(d0, tr); pu = self.cola[hu.index(f'finger3-3.{lado}')] - c('finger3-1'); n0 = n0 * np.sign(n0 @ (un(pu) - un(d0)))
        dire, palma = np.array(dire, float), np.array(palma, float); H = marco(dire, palma) @ marco(d0, n0).T; pose[w] = gr(H @ self.fk(pose)[0][hu.index(f'lowerarm02.{lado}')].T)
        d = un(dire); n = un(palma - d * (palma @ d)); eje = np.cross(d, n); rot = lambda g, e: np.array(Matrix.Rotation(math.radians(g), 3, Vector(e)))
        for k, f in enumerate((2, 3, 4, 5)):
            for j, g in enumerate(dobla[k] if np.ndim(dobla[0]) else dobla): pose[f'finger{f}-{j + 1}.{lado}'] = gr(rot(g, eje))
        if pulgar is not None:
            for j, k in ((1, .55), (2, 1.), (3, .6)):
                h = f'finger1-{j}.{lado}'; pose.pop(h, None); v = un(self.donde(pose, f'finger1-3.{lado}', True) - self.donde(pose, h)); q = Vector(v).rotation_difference(Vector(un(np.array(pulgar, float)))); e_, an = q.to_axis_angle(); pose[h] = gr(np.array(Matrix.Rotation(an * k, 3, e_)))
        return pose
    def padre(self, E):
        for o in [o for o, _ in self.partes] + self.ojos + [self.pelo]: o.parent = E


def caja3(c, b, m, r=.01, n='caja', rot=None):
    bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.object; o.name = n; o.scale = b; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.location = c
    if rot: o.rotation_euler = rot
    k = o.modifiers.new('b', 'BEVEL'); k.width = min(r, min(b) * .9); k.segments = 2; o.data.materials.append(m); return o
def torno(perfil, m, c=(0, 0, 0), seg=48, n='torno'):
    p = np.asarray(perfil, float); a = np.arange(seg) * 2 * np.pi / seg; v = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], seg, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing='ij'); k = (j + 1) % seg
    o = mesh(n, v, np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1).reshape(-1, 4), m); o.location = c; return o
def madera(n, c=NOGAL, eje=0):
    m = mat(n, c, rough=.38, coat=.35); N, L = m.node_tree.nodes, m.node_tree.links; P = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); s = [9.] * 3; s[eje] = .8; mp.inputs['Scale'].default_value = s; L.new(co.outputs['Object'], mp.inputs[0])
    t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 2.2; t.inputs['Detail'].default_value = 8; t.inputs['Distortion'].default_value = 1.2; L.new(mp.outputs[0], t.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .33; e[0].color = (*[x * .42 for x in c], 1); e[1].position = .68; e[1].color = (*[x * 1.7 for x in c], 1); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], P.inputs['Base Color']); return m


def mir(p):
    """La misma pose vista en un espejo."""
    ca = {'L': 'R', 'R': 'L'}; return {(h[:-1] + ca[h[-1]] if h[-2:] in ('.L', '.R') else h): (a, -b, -c) for h, (a, b, c) in p.items()}


def silla(x, no, si):
    """Silla de nogal con respaldo de tres barrotes curvos y asiento oliva. Simétrica, girada hacia el centro."""
    E = bpy.data.objects.new('silla', None); bpy.context.scene.collection.objects.link(E); ob = []
    ob.append(caja3((0, 0, .455 * S), (.235 * S, .225 * S, .035 * S), si, .05)); ob.append(caja3((0, 0, .405 * S), (.225 * S, .215 * S, .025 * S), no, .02))
    for s in (-1, 1):
        ob.append(mesh('pata', *tube(curve(np.array([(s * .205, -.19, 0), (s * .200, -.185, .2), (s * .195, -.18, .42)]) * S, 10), np.linspace(.014, .024, 10) * S, 12), no))
        ob.append(mesh('montante', *tube(curve(np.array([(s * .215, .27, 0), (s * .21, .215, .25), (s * .21, .205, .46), (s * .215, .235, .72), (s * .218, .285, .99)]) * S, 26), np.linspace(.017, .019, 26) * S, 12), no))
    for z, h, y in ((.955, .040, .275), (.80, .026, .245), (.67, .026, .225)):
        a = np.linspace(-1, 1, 25); c = np.stack([a * .215, y + .030 * (1 - a * a), np.full(25, z) + .012 * (1 - a * a)], 1) * S; q = []
        for dy, dz in ((-.011, -1), (.011, -1), (.011, 1), (-.011, 1)): q.append(c + V(0, dy, dz * h) * S)
        v = np.stack(q, 1).reshape(-1, 3); i, j = np.meshgrid(np.arange(24), np.arange(4), indexing='ij'); o = mesh('barrote', v, np.stack([i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j], -1).reshape(-1, 4), no, False); k = o.modifiers.new('b', 'BEVEL'); k.width = .012; k.segments = 2; ob.append(o)
    for o in ob: o.parent = E
    E.location = (x * S, 0, 0); E.rotation_euler = (0, 0, math.radians(7) * (1 if x < 0 else -1)); return E


def emi(n, fn):
    m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); s = fn(N, L); L.new(s, N.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def construir():
    reset(**R); sc = bpy.context.scene; world((.60, .46, .24), .55); sc.cycles.transparent_max_bounces = 16; D = humano._datos(); G = []
    for col in (BURDEOS, GRIS):
        h = Persona(genero=0, edad=.32, rasgos=(.55, .25, .2), tono='trigueno', pelo='recogido', color_pelo=CASTANO, iris=(.13, .06, .02), ropa=col, pantalon=col, centro='spine05', escala=S); h.vestir(col); h.pecas(); G.append(h)
        for o, _ in h.partes:
            if o.name.startswith('zapatos'): o.data.materials[0] = mat('cuero', (.045, .018, .010), rough=.25, coat=.5)
        x0 = h.v0; zp = h.cab[h.hue.index('spine02')][2]                 # pecho que se hincha: costillas adelante y hacia arriba
        w = np.exp(-(np.abs(x0[:, 0]) / .15) ** 4 - ((x0[:, 2] - zp - .02) / .115) ** 2) * ss(-x0[:, 1], -.06, .06); h.x['pecho'] = np.c_[x0[:, 0] * .20 * w, -.052 * w, .024 * w].astype(np.float32)
    v, c = G; hu = v.hue; print([q for q in hu if 'clav' in q or 'should' in q or 'spine' in q], 'pecho z', zp)
    Es = []
    for h in G:
        E = bpy.data.objects.new('E', None); sc.collection.objects.link(E); h.padre(E); Es.append(E)
    ore = [V(s * (np.abs(v.v0[D['m_orejas'] > .5][:, 0]).max() - .012), -.064, .609) for s in (-1, 1)]; iv, if_ = ico(3); mp = mat('perla', (.86, .80, .70), rough=.16, coat=1); per = []
    for E in Es:
        per.append([mesh('perla', iv, if_, mp) for _ in ore])
        for o in per[-1]: o.parent = E
    # --- poses: sentada con las manos en los muslos; de pie; mano al pendiente; índice al pecho
    base = {k: x for k, x in POSES['sentado'].items() if 'arm' not in k}; base.update({'upperleg01.L': (-84, 0, 3), 'upperleg01.R': (-84, 0, -3)})
    sen = {**base, 'upperarm01.L': (-25, 40, 0), 'lowerarm01.L': (-40, 0, 0), 'upperarm01.R': (-25, -40, 0), 'lowerarm01.R': (-40, 0, 0)}
    for l, s in (('L', 1), ('R', -1)): sen = v.alcanzar(sen, l, V(s * .115, -.290, .115), V(s * .235, -.075, .130), (-s * .12, -1, -.10), (0, .05, -1), (12, 16, 10))
    pie = {'upperarm01.L': (0, 40, 0), 'upperarm01.R': (0, -44, 0), 'lowerarm01.L': (-12, 0, 0), 'lowerarm01.R': (-10, 0, 0)}
    iH = hu.index('head'); R0, t0, d0 = v.fk({}); eL = ore[1] + d0; print('oreja', eL.round(3), 'pecho', (V(0, 0, zp) + d0).round(3), 'hombro', v.donde({}, 'upperarm01.L').round(3), 'mano', np.linalg.norm(v.cola[hu.index('finger2-3.L')] - v.cab[hu.index('wrist.L')]).round(3))
    def oreja(p): return v.alcanzar({**p, 'upperarm01.L': (-50, 36, 0), 'lowerarm01.L': (-92, 0, -14)}, 'L', eL + V(.060, -.055, -.135), eL + V(.135, -.095, -.330), (-.22, .20, .95), (-.85, .45, .05), ((38, 40, 22), (28, 30, 20), (20, 24, 16), (14, 18, 12)), (-.35, .25, .9))
    sen_o = oreja(sen); pie_o = oreja(pie); zt = zp + d0[2] + .035
    pie_p = v.alcanzar({**pie_o, 'upperarm01.L': (-30, 40, 0), 'lowerarm01.L': (-80, 0, -30)}, 'L', V(.150, -.228, zt + .025), V(.275, -.075, zt - .100), (-.98, .16, .08), (-.10, .80, -.50), ((0, 3, 2), (62, 78, 45), (66, 80, 45), (66, 80, 45)), (-.75, .2, .6))
    # --- la sala: pared con hueco de puerta, zócalo de nogal, moqueta
    pa = mat('pared', AMARILLO, var=(.5, .05), bump=((30, .05, 'n'),), rough=.9, spec=.1); no = madera('nogal'); nv = madera('nogal_v', eje=2); mo = mat('moqueta', OLIVA, var=(6, .25), bump=((160, .6, 'n'), (30, .3, 'n')), rough=1, spec=.05); la_ = mat('laton', (.55, .33, .09), rough=.2); next(x for x in la_.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = 1; si = mat('tapizado', OLIVA, bump=((60, .3, 'n'),), rough=.7)
    Y = YD * S; AP, HP, XP = .475 * S, 2.06 * S, 3.4; mesh('suelo', [(-XP, -9, 0), (XP, -9, 0), (XP, 9, 0), (-XP, 9, 0)], [(0, 1, 2, 3)], mo, False)
    for s in (-1, 1):
        a, b = sorted((s * AP, s * XP)); mesh('muro', [(a, Y, 0), (b, Y, 0), (b, Y, 7), (a, Y, 7)], [(0, 1, 2, 3)], pa, False); m_ = (a + b) / 2; w = (b - a) / 2; caja3((m_, Y - .02, .95), (w, .02, .95), no); caja3((m_, Y - .05, 1.92), (w, .06, .035), no); caja3((m_, Y - .04, .12), (w, .05, .12), no)
        for k in range(4): caja3((s * (AP + .42 + k * .62), Y - .045, 1.05), (.20, .02, .66), nv, .03)
        caja3((s * (AP + .07), Y - .03, HP / 2 + .03), (.075, .10, HP / 2 + .05), nv, .02); caja3((s * (AP + .012), Y + .10, HP / 2), (.012, .16, HP / 2), nv)
        torno([(0, 0), (.10, 0), (.11, .02), (.03, .05), (0, .05)], la_, (s * 1.62, Y - .02, 3.02), 32).rotation_euler = (math.pi / 2, 0, 0); mesh('brazo', *tube(curve([(s * 1.62, Y - .05, 3.02), (s * 1.62, Y - .20, 3.0), (s * 1.62, Y - .24, 3.14)], 12), .018, 10), la_); torno([(.0, 0), (.07, .0), (.075, .03), (.05, .05)], la_, (s * 1.62, Y - .24, 3.13), 24)
        b_ = mesh('globo', iv, if_, mat('globo', (1, .9, .7), rough=.3, coat=.6, emit=lambda N, L, k: (1.0, (1, .80, .46)))); b_.location = (s * 1.62, Y - .24, 3.31); b_.scale = (.15,) * 3
    mesh('dintel', [(-AP, Y, HP), (AP, Y, HP), (AP, Y, 7), (-AP, Y, 7)], [(0, 1, 2, 3)], pa, False); caja3((0, Y - .035, HP + .075), (AP + .19, .12, .085), no, .02)
    # --- pasillo luminoso al otro lado
    zz = np.linspace(0, HP + .6, 24); xx = np.linspace(-3, 3, 31); X, Z = np.meshgrid(xx, zz, indexing='ij'); q = np.exp(-(X / 1.3) ** 2 - ((Z - 2.7) / 1.7) ** 2)[..., None]; col = V(1, .80, .50) * .62 * (1 - q) + V(1, .95, .84) * 1.25 * q; i, j = np.meshgrid(np.arange(30), np.arange(23), indexing='ij')
    def f_pas(N, L): a = N.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; e = N.new('ShaderNodeEmission'); L.new(a.outputs['Color'], e.inputs[0]); e.inputs[1].default_value = 1.7; return e.outputs[0]
    mesh('pasillo', np.stack([X, np.full_like(X, Y + 3.2), Z], -1).reshape(-1, 3), np.stack([i * 24 + j, (i + 1) * 24 + j, (i + 1) * 24 + j + 1, i * 24 + j + 1], -1).reshape(-1, 4), emi('pasillo', f_pas), attrs={'Col': col.reshape(-1, 3)})
    # --- hoja de la puerta: bisagra a la izquierda, abre hacia el pasillo
    PU = bpy.data.objects.new('PU', None); sc.collection.objects.link(PU); PU.location = (-AP + .02, Y + .06, 0); W = 2 * AP - .04; ho = []
    for x in (.09, W - .09): ho.append(caja3((x, 0, HP / 2), (.09, .035, HP / 2 - .01), nv, .015))
    for z, h_ in ((.20, .20), (1.55, .09), (HP - .11, .10)): ho.append(caja3((W / 2, 0, z), (W / 2 - .17, .033, h_), no, .015))
    ho.append(caja3((W / 2, 0, .92), (W / 2 - .17, .015, .56), nv))
    def f_esm(N, L):
        M = lambda *x: nodo_mat(N, L, *x); co = N.new('ShaderNodeTexCoord'); n = N.new('ShaderNodeTexVoronoi'); n.inputs['Scale'].default_value = 34; L.new(co.outputs['Object'], n.inputs['Vector']); bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .5; bu.inputs['Distance'].default_value = .02; L.new(n.outputs[0], bu.inputs['Height'])
        p = N.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.80, .74, .58, 1); p.inputs['Roughness'].default_value = .25; L.new(bu.outputs[0], p.inputs['Normal']); sp = N.new('ShaderNodeSeparateXYZ'); L.new(co.outputs['Object'], sp.inputs[0]); ra = M('SQRT', M('ADD', M('POWER', M('ABSOLUTE', sp.outputs[0]), 2), M('POWER', M('ABSOLUTE', M('SUBTRACT', sp.outputs[2], .22)), 2))); cr = N.new('ShaderNodeValToRGB'); L.new(ra, cr.inputs[0]); e = cr.color_ramp.elements; cr.color_ramp.interpolation = 'LINEAR'   # sol grabado al ácido
        e[0].position = 0; e[0].color = (1, .95, .82, 1); e[1].position = 1; e[1].color = (.95, .56, .16, 1)
        for x, k in ((.215, (1, .95, .82)), (.222, (.95, .62, .24)), (.345, (.95, .62, .24)), (.352, (1, .92, .74)), (.475, (1, .92, .74)), (.482, (1, .76, .40))): q = e.new(x); q.color = (*k, 1)
        L.new(cr.outputs[0], p.inputs['Base Color']); L.new(cr.outputs[0], p.inputs['Emission Color']); L.new(M('ADD', .42, M('MULTIPLY', n.outputs[0], .35)), p.inputs['Emission Strength']); t = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = .80; L.new(t.outputs[0], x.inputs[1]); L.new(p.outputs[0], x.inputs[2]); return x.outputs[0]
    vi = caja3((W / 2, 0, (1.64 + HP - .21) / 2), (W / 2 - .17, .010, (HP - .21 - 1.64) / 2), emi('esmerilado', f_esm), .002); vi.visible_shadow = False; ho.append(vi)
    for y in (-.09, .09): o = mesh('pomo', iv * [.055, .045, .055], if_, la_); o.location = (W - .09, y, 1.90); ho.append(o)
    ho.append(caja3((W - .09, 0, 1.90), (.035, .042, .12), la_, .01))
    for o in ho: o.parent = PU
    for x in (-XC, XC): silla(x, no, si)
    # --- hilo de perlas del aire, igual para las dos
    NP = 190; g = np.random.default_rng(4); iq, iqf = ico(2); u0 = np.linspace(0, 1, NP, endpoint=False); rp = g.uniform(.0018, .0042, NP) * S; jit = g.normal(0, .0050, (NP, 3)) * S; mh = mat('aire', (.88, .85, .80), rough=.12, coat=1, emit=lambda N, L, k: (.35, (1, .95, .88))); hil = [mesh('hilo', np.zeros((NP * len(iq), 3)), (iqf[None] + np.arange(NP)[:, None, None] * len(iq)).reshape(-1, 3), mh) for _ in G]
    # --- luces: ventana cálida desde la izquierda, relleno a la derecha, contraluz blanco de la puerta
    area((-3.6, -5.6, 4.6), (0, 0, 2.2), 2.8, 520, (1, .85, .62)); area((3.4, -5.8, 3.6), (0, 0, 2.1), 3.2, 330, (1, .91, .78)); area((0, Y + 1.9, 3.3), (0, 0, 2.3), 1.6, 330, (1, .97, .90)); area((-1.9, .8, 5.0), (-.6, 0, 2.3), .8, 60, (1, .92, .78)); area((1.9, .8, 5.0), (.6, 0, 2.3), .8, 60, (1, .92, .78))
    po = dust(60, (-1.6, -1.6, 1.0), (1.6, 1.0, 4.6), .006, (1, .88, .60), 1.5)
    z_pie = -(v.donde(pie, 'foot.L')[2] - .07); print('alto cadera de pie', z_pie)

    def poner_(h, E, pr, pose, gesto, mira, x, y, z, yaw=0., lado=0., baja=0.):
        E.location = (x * S, y * S, z * S); E.rotation_euler = (0, lado, yaw); h.poner(pose, gesto, mirada=mira, mover=(0, 0, baja))
        for o, q in zip(pr, ore): setv(o, ((q + iv * .0052) @ h.R[iH].T + h.t[iH] + h.des) * S)

    def mover(t, u, toma):
        t1 = toma == 't1'; par = lambda c_: math.exp(-((t - c_) / .055) ** 2)
        for o in hil: o.hide_render = t1
        if t1:
            PU.rotation_euler = (0, 0, math.radians(12 + 74 * float(ss(t, -.05, .42)) - 3 * math.exp(-max(0, t - .42) * 6) * math.sin(max(0, t - .42) * 20)))
            a = float(ss(t, .02, .50)); o1 = float(ss(t, .18, .52)); p1 = float(ss(t, .80, 1.06)); aj = math.sin((t - .5) * 26) * float(ss(t, .48, .55) * (1 - ss(t, .74, .84)))
            pose = mezclar(mezclar(pie, pie_o, o1), pie_p, p1); toque = 1.4 * math.sin(max(0, t - 1.02) * 22) * math.exp(-max(0, t - 1.02) * 3); q = pose['wrist.L']; pose['wrist.L'] = (q[0] + 3 * aj, q[1], q[2] + 4 * aj + 3 * toque)
            pose.update({'neck01': (0, 3 * (1 - p1), 0), 'head': (4 * p1, -7 * o1 * (1 - p1), -4 * (1 - p1))})
            poner_(c, Es[1], per[1], pose, {'sonrisa': .55, 'eyebrows-left-up': .8 * p1 + .2, 'eyebrows-right-up': .8 * p1 + .2, 'pecho': 1.1 * p1, 'cerrar_ojos': par(.62)}, (0, -9, 1.6), .64 * (1 - a) + .135 * a, YD + .13 - .16 * a, z_pie, 0, math.radians(-17 * (1 - a) - 3 * math.sin(a * math.pi)), .006 * p1)
            k = float(ss(t, .22, .62)); pv = mezclar(sen_o, sen, float(ss(t, .55, 1.0))); pv.update({'neck01': (0, 0, 12 * k), 'head': (0, 0, 34 * k)})
            poner_(v, Es[0], per[0], pv, {'eyebrows-left-up': .8 * k, 'eyebrows-right-up': .8 * k, 'mouth-compression': .3, 'cerrar_ojos': par(.30)}, (.3 + 5 * k, -5 + 6.5 * k, 1.8), -XC, -.02, HC, math.radians(7), 0)
        else:
            t_ = t - 1.375; s = float(ss(t_, -.06, .20)); k = 1 - float(ss(t_, .24, .48)); w = float(ss(t_, .42, .92)); w *= 1 + .03 * math.sin(max(0, t_ - .92) * 9); pe_ = float(ss(t_, .50, 1.25))
            p = {**sen, 'spine03': (7 * (1 - s) - 2 * w, 0, 0), 'neck01': (-2 * w, 0, 14 * k), 'head': (-2.5 * w, 0, 36 * k), 'jaw': (.4 + 24 * w, 0, 0)}
            ge = {'eyebrows-left-up': .5 * k + .3 * w, 'eyebrows-right-up': .5 * k + .3 * w, 'eyebrows-left-inner-up': .5 * w, 'eyebrows-right-inner-up': .5 * w, 'mouth-open': .12 * w, 'eye-left-slit': .45 * w, 'eye-right-slit': .45 * w, 'cerrar_ojos': par(1.375 + .36), 'pecho': 1.7 * pe_, 'sonrisa': .25 * k}
            for h, E, pr, sg in ((v, Es[0], per[0], 1), (c, Es[1], per[1], -1)):
                poner_(h, E, pr, p if sg > 0 else mir(p), ge, (sg * 9 * k, -9 + 7 * k, 1.35), -sg * XC, -.02, HC, math.radians(7) * sg, 0, .035 * (1 - s))
            PU.rotation_euler = (0, 0, 0)
            for h, E, o, sg in ((v, Es[0], hil[0], 1), (c, Es[1], hil[1], -1)):
                b = h.punto('boca'); a_ = math.radians(7) * sg; b = V(b[0] * math.cos(a_) - b[1] * math.sin(a_), b[0] * math.sin(a_) + b[1] * math.cos(a_), b[2]) + np.array(E.location) + V(0, 0, -.012 * S)
                cu = curve([b + V(-sg * q[0], q[1], q[2]) * S for q in ((.128, -.08, .56), (.134, -.11, .38), (.132, -.15, .20), (.108, -.17, .065), (.055, -.13, .004), (.010, -.05, .008), (0, .03, .020))], 60)      # cada una la suya: de arriba y de su lado de fuera
                x = (u0 + t_ * .9) % 1; f = x * 59; i0 = np.minimum(f.astype(int), 58); f = (f - i0)[:, None]; ce = cu[i0] * (1 - f) + cu[i0 + 1] * f + jit * [sg, 1, 1] * (.7 + 2.6 * (1 - x) ** 1.5)[:, None]; fr = 1.15 * float(ss(t_, .30, .80)); r = rp * 1.25 * ss(fr - x, 0, .06) * ss(x, 0, .15) * ss(1 - x, 0, .03); setv(o, (ce[:, None] + iq[None] * r[:, None, None]).reshape(-1, 3))
        drift(po, t, (.04, 0, .05), .03)
    return mover, {'t1': vista((.0, -4.6, 2.88), (.0, 0, 2.62), (.24, -2.75, 2.92), (.27, 0, 2.74), foco=(.2, .8, 2.9), foco2=(.2, .8, 2.9), lente=50, f=4),
                   't2': vista((0, -5.6, 2.42), (0, 0, 2.22), (0, -4.7, 2.42), (0, 0, 2.32), foco=(0, -.15, 2.2), foco2=(0, -.15, 2.2), lente=50, f=3.2)}
