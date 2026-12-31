from lib import *
from humano import *
import humano
from mathutils import Matrix, Euler, Vector
BURDEOS = (.17, .012, .028); CREMA = (.74, .62, .42); CASTANO = (.050, .022, .010); AMARILLO = (.78, .50, .105); NOGAL = (.17, .062, .022); OLIVA = (.105, .115, .022)
S = 9.                      # la cara llena el cuadro; el origen es el hueso de la cabeza de Vera
XB, YB, RB = -5.45, .35, .86   # bombona


def giro3(g):
    a, b, c = (math.radians(x) for x in g); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ X @ Y
gr = lambda r: tuple(math.degrees(v) for v in Matrix(np.asarray(r).tolist()).to_euler('YXZ'))


class Persona(Humano):
    """Vera como en el resto del video: manga larga con solapas, moño bajo; aquí con mechones sueltos."""
    def _alturas(self):
        a = super()._alturas(); return (*a[:3], a[4] + (a[3] - a[4]) * 2.72, a[4])
    def _recogido(self, r, n, gro, g, ojo):
        from scipy.spatial.transform import Rotation
        fuera = self._choque(False); m = len(r); capa = (.0015 + .0050 * g.random(m) + .007 * (g.random(m) > .985) * g.random(m))[:, None]; mono = np.array([0, ojo[1] + .172, ojo[2] - .012]); nn = 22; q = r; pt = [r]
        sg = np.where(r[:, 0] > .0, 1., -1.); de = ss(ojo[1] + .13 - r[:, 1], 0, .06) * ss(r[:, 2], ojo[2] + .03, ojo[2] + .07)
        paso = np.c_[sg * (.062 + .012 * g.random(m)), np.maximum(r[:, 1] + .055, ojo[1] + .075), np.full(m, ojo[2] + .048)]
        for i in range(nn - 1):
            k = (de * (1 - ss(i, 3, 11)))[:, None]; meta = paso * k + (mono + g.normal(0, .007, (m, 3))) * (1 - k); q = q + (meta - q) / (nn - 1 - i) * (1 + .8 * k)
            if i < nn - 3: q = fuera(q, capa * min(1, (i + 1) / 3), .4)
            pt.append(q)
        P = [np.stack(pt, 1)]; mc = 5200; cen = mono + [0, .014, 0]; a0, b = g.uniform(0, 6.3, (2, mc, 1)); ra = .028 * np.sqrt(g.uniform(.45, 1, (mc, 1))); t = np.linspace(0, 2.6, nn)[None]
        tor = np.stack([(.022 + ra * np.cos(b + t * .8)) * np.cos(a0 + t), (.022 + ra * np.cos(b + t * .8)) * np.sin(a0 + t), ra * .95 * np.sin(b + t * .8)], -1); P.append(tor @ Rotation.from_euler('x', -85, degrees=True).as_matrix().T + cen)
        su = []                                                     # mechones que se han escapado por las sienes
        for s, x0, l in ((1, .064, .085), (-1, .066, .070), (1, .069, .060)):
            for _ in range(26): a = V(s * (x0 + g.normal(0, .0012)), ojo[1] + .062 + g.normal(0, .003), ojo[2] + .040); u = np.linspace(0, 1, nn)[:, None]; f = g.normal(0, .0022, 3); su.append(a + V(s * .013, -.010, 0) * np.sin(u * 2.6) + V(0, 0, -1) * u * l * g.uniform(.85, 1.1) + f * u + V(s * .003, 0, 0) * np.sin(u * 8))
        P.append(np.array(su)); return self._cinta(np.concatenate(P), gro)
    def vestir(self, ropa=BURDEOS, blusa=CREMA, z0=.30, abre=.24, sol=.034):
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


def caja3(c, b, m, r=.01, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.object; o.scale = b; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.location = c
    if rot: o.rotation_euler = rot
    k = o.modifiers.new('b', 'BEVEL'); k.width = min(r, min(b) * .9); k.segments = 4; bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o
def torno(perfil, m, c=(0, 0, 0), seg=64, rot=None, n='torno'):
    p = np.asarray(perfil, float); a = np.arange(seg) * 2 * np.pi / seg; v = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], seg, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing='ij'); k = (j + 1) % seg
    o = mesh(n, v, np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1).reshape(-1, 4), m); o.location = c
    if rot: o.rotation_euler = rot
    return o
def madera(n, c=NOGAL, eje=0):
    m = mat(n, c, rough=.38, coat=.35); N, L = m.node_tree.nodes, m.node_tree.links; P = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); s = [2.6] * 3; s[eje] = .3; mp.inputs['Scale'].default_value = s; L.new(co.outputs['Object'], mp.inputs[0])
    t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 2.2; t.inputs['Detail'].default_value = 8; t.inputs['Distortion'].default_value = 1.2; L.new(mp.outputs[0], t.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .33; e[0].color = (*[x * .42 for x in c], 1); e[1].position = .68; e[1].color = (*[x * 1.7 for x in c], 1); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], P.inputs['Base Color']); return m
def metal(n, c, rough, bump=()):
    m = mat(n, c, rough=rough, bump=bump); next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = 1; return m
def plastico(nombre, borde, pot=1.5, fuerza=.7, vaho=False, brillo=.045, base=.03):
    """Plástico transparente: canto teñido, reflejos y, si vaho, empañado blanco por vértice."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; p = M('POWER', lw.outputs['Facing'], pot); ge = N.new('ShaderNodeNewGeometry'); ca = M('SUBTRACT', 1, M('MULTIPLY', ge.outputs['Backfacing'], .6)); fac = M('MULTIPLY', M('ADD', M('MULTIPLY', p, fuerza), base), ca)
    b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = .15; b.inputs['Base Color'].default_value = (*borde, 1); b.inputs['Emission Color'].default_value = (*borde, 1); b.inputs['Emission Strength'].default_value = .15; t = N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.97, .985, .975, 1); x = N.new('ShaderNodeMixShader'); L.new(fac, x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2]); s = x.outputs[0]
    if vaho:
        a = N.new('ShaderNodeAttribute'); a.attribute_name = 'vaho'; co = N.new('ShaderNodeTexCoord'); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5; n.inputs['Detail'].default_value = 6; L.new(co.outputs['Object'], n.inputs['Vector']); f = M('MINIMUM', M('MULTIPLY', a.outputs['Fac'], M('ADD', .35, M('MULTIPLY', n.outputs[0], 1.2))), .88); d = N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.86, .88, .84, 1); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (.95, .96, .90, 1); e.inputs[1].default_value = .30; ad = N.new('ShaderNodeAddShader'); L.new(d.outputs[0], ad.inputs[0]); L.new(e.outputs[0], ad.inputs[1]); y = N.new('ShaderNodeMixShader'); L.new(f, y.inputs[0]); L.new(s, y.inputs[1]); L.new(ad.outputs[0], y.inputs[2]); s = y.outputs[0]
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .07; z = N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY', M('ADD', brillo, M('MULTIPLY', p, .15)), ca), z.inputs[0]); L.new(s, z.inputs[1]); L.new(gl.outputs[0], z.inputs[2]); L.new(z.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def rotulo(txt, alto, x, z, m):
    """Texto envuelto sobre la bombona; x, z = centro; alto = altura real de las letras."""
    c = bpy.data.curves.new('r', 'FONT'); c.body = txt; c.extrude = .010; c.offset = .012; c.size = 1; c.resolution_u = 6; o = bpy.data.objects.new('r', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); k = alto / np.ptp(v[:, 1]); xx = (v[:, 0] - (v[:, 0].min() + v[:, 0].max()) / 2) * k + x; zz = (v[:, 1] - (v[:, 1].min() + v[:, 1].max()) / 2) * k + z; r = RB + .020 + v[:, 2]; a = xx / RB; me.vertices.foreach_set('co', np.c_[r * np.sin(a), -r * np.cos(a), zz].astype(np.float32).ravel()); me.materials.clear(); me.materials.append(m); me.update(); q = bpy.data.objects.new('rotulo', me); bpy.context.scene.collection.objects.link(q); q.location = (XB, YB, 0); return np.ptp(xx)


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 20; world((.66, .52, .29), .55); D = humano._datos(); g = np.random.default_rng(5)
    # --- Vera sentada
    v = Persona(genero=0, edad=.32, rasgos=(.55, .25, .2), tono='trigueno', pelo='recogido', color_pelo=CASTANO, iris=(.13, .06, .02), ropa=BURDEOS, pantalon=BURDEOS, centro='head', escala=S); v.vestir()
    base = {**POSES['sentado'], 'upperarm01.L': (-20, 40, 0), 'lowerarm01.L': (-70, 0, 0)}; pu, la_ = (86, 102, 62), (0, 0, 1)
    # pulgar: el puño mira a cámara a la altura del hombro; todo el gesto es un giro del antebrazo (arriba -> adentro -> abajo)
    dm = V(-.42, -.90, .06); dm /= np.linalg.norm(dm); zm_ = V(0, 0, 1) - dm * dm[2]; zm_ /= np.linalg.norm(zm_); im = np.cross(dm, zm_); im *= -np.sign(im[0]); GI = (0, 35, 70, 105, 138); kP = []; q = base
    for a in GI: b = math.radians(a); q = v.alcanzar(q, 'L', V(.172 - .014 * b, -.205, -.150 + .010 * b), V(.262, -.030, -.370), dm, im * math.cos(b) - zm_ * math.sin(b), pu, zm_ * math.cos(b) + im * math.sin(b) - dm * .05); kP.append(q)
    kA = kP[0]; k0 = v.alcanzar(kA, 'L', V(.200, -.125, -.400), V(.262, .010, -.470), dm, im, pu, zm_)
    def gesto_p(a): i = min(int(np.searchsorted(GI, a, 'right')) - 1, len(GI) - 2); return mezclar(kP[i], kP[i + 1], (a - GI[i]) / (GI[i + 1] - GI[i]))
    iv, if_ = ico(3); ih = v.hue.index('head'); ore = [V(s * (np.abs(v.v0[D['m_orejas'] > .5][:, 0]).max() - .019), -.064, .612) for s in (-1, 1)]; per = [mesh('perla_o', iv, if_, mat('perla_o', (.86, .80, .70), rough=.16, coat=1)) for _ in ore]
    # --- técnico: solo entra su mano por la izquierda
    rueda = V(XB, YB, 1.02); T = Persona(genero=1, edad=.35, rasgos=(1, 0, 0), tono='claro', pelo=None, ropa=(.70, .64, .50), pantalon=OLIVA, centro='spine02', escala=S); T.vestir((.70, .64, .50)); ho_ = T.donde({}, 'upperarm01.R'); kt = []; q = {'upperarm01.R': (-60, -20, 0), 'lowerarm01.R': (-30, 0, 0), 'upperarm01.L': (55, 40, 0)}; wr0 = ho_ + V(.03, -.405, -.085)
    for an in (-20, 24): a = math.radians(an); c = wr0 + V(0, -.105, 0); G = lambda p: V(p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a), p[2]); q = T.alcanzar(q, 'R', c + G(V(0, .105, 0)), ho_ + V(-.05, -.20, -.17), G(V(0, -1, -.22)), (0, -.15, -1), (30, 48, 34), G(V(.75, -.62, -.40))); kt.append(q)
    ET = bpy.data.objects.new('ET', None); sc.collection.objects.link(ET); ET.rotation_euler = (0, 0, math.pi / 2); c = (wr0 + V(0, -.105, 0)) * S; ET.location = rueda + V(0, 0, .40) - V(-c[1], c[0], c[2]); obT = [o for o, _ in T.partes] + T.ojos + [T.pelo]
    for o in obT: o.parent = ET
    # --- bombona esmaltada, válvula de latón, manómetro
    es = mat('crema', (.78, .66, .42), rough=.16, coat=.9, bump=((1.6, .06, 'n'),)); LA = metal('laton', (.66, .40, .11), .16); LB = metal('laton_mate', (.58, .34, .09), .34, bump=((14, .1, 'n'),)); bu = mat('burdeos', BURDEOS, rough=.2, coat=.8); a = np.linspace(0, np.pi / 2, 18)
    torno([(RB, -7), (RB, -.62)] + [(.24 + (RB - .24) * math.cos(x), -.62 + .56 * math.sin(x)) for x in a[1:]] + [(.24, .02), (.0, .02)], es, (XB, YB, 0), 96); torno([(.30, -.09), (.33, -.05), (.33, .06), (.28, .10), (0, .10)], LB, (XB, YB, 0)); torno([(RB + .004, -.80), (RB + .012, -.79), (RB + .012, -.70), (RB + .004, -.69)], bu, (XB, YB, 0), 96); torno([(RB + .004, -2.52), (RB + .012, -2.51), (RB + .012, -2.42), (RB + .004, -2.41)], bu, (XB, YB, 0), 96)
    mr = mat('rotulo', (.21, .010, .026), rough=.2, coat=.8); w1 = rotulo('O', .56, -.17, -1.24, mr); rotulo('2', .30, .24, -1.44, mr); w2 = rotulo('100 %', .36, 0, -2.02, mr); print('ancho rótulo', w1, w2)
    torno([(0, .06), (.20, .06), (.20, .16), (.16, .20), (.16, .62), (.19, .64), (.19, .74), (.10, .78), (.07, .80), (.07, 1.02), (0, 1.02)], LA, (XB, YB, 0)); zt = .40; hor = (0, math.pi / 2, 0)
    torno([(0, 0), (.13, 0), (.13, .28), (.18, .30), (.18, .44), (.12, .46), (.12, .92), (.17, .94), (.17, 1.08), (.10, 1.12), (.085, 1.30), (.105, 1.31), (.085, 1.36), (.105, 1.38), (.08, 1.44), (0, 1.44)], LA, (XB + .10, YB, zt), 48, hor); torno([(0, 0), (.055, 0), (.055, .30), (0, .30)], LA, (XB + .82, YB, zt), 24)
    # volante con lóbulos: gira con la mano
    an = np.arange(96) * 2 * np.pi / 96; RV = bpy.data.objects.new('RV', None); sc.collection.objects.link(RV); RV.location = rueda; ro = .40 + .030 * np.cos(an * 8); c = np.c_[ro * np.cos(an), ro * np.sin(an), 0 * an]; pv, pf = tube(np.r_[c, c[:2]], .075, 14); o = mesh('volante', pv, pf, mat('baquelita', (.20, .012, .024), rough=.18, coat=.9)); o.parent = RV; o = mesh('radios', *join([tube([(0, 0, 0), (.37 * math.cos(b), .37 * math.sin(b), 0)], .045, 10) for b in (0, 1.571, 3.142, 4.712)]), LA); o.parent = RV; torno([(0, -.08), (.12, -.08), (.12, .07), (.07, .11), (0, .11)], LA).parent = RV
    # manómetro: esfera con rayas, sin números
    GM = V(XB + .82, YB - .20, zt + .62); fr = (math.pi / 2, 0, 0); torno([(0, -.16), (.38, -.16), (.40, .0), (.44, .02), (.44, .08), (.385, .09), (.37, .04)], LA, GM, 64, fr); torno([(0, .035), (.375, .035)], mat('esfera', (.80, .74, .58), rough=.5), GM, 64, fr); ry = []; co = []
    for k in range(25): b = math.radians(225 - k * 270 / 24); l = .10 if k % 4 == 0 else .055; w = .013 if k % 4 == 0 else .007; d, n = V(math.cos(b), 0, math.sin(b)), V(-math.sin(b), 0, math.cos(b)); ry.append((np.array([d * (.335 - l) - n * w, d * .335 - n * w, d * .335 + n * w, d * (.335 - l) + n * w]) + GM + [0, -.040, 0], np.array([(0, 1, 2, 3)])))
    mesh('rayas', *join(ry), mat('tinta', (.05, .025, .02), rough=.6), False); b = np.radians(np.linspace(35, -45, 20)); mesh('zona', *(lambda p: (p + GM + [0, -.038, 0], [(i, i + 1, i + 21, i + 20) for i in range(19)]))(np.r_[np.c_[.20 * np.cos(b), 0 * b, .20 * np.sin(b)], np.c_[.235 * np.cos(b), 0 * b, .235 * np.sin(b)]]), mat('zona', (.10, .22, .04), rough=.6), False)
    AG = mesh('aguja', [(-.030, -.05, -.09), (.030, -.05, -.09), (.007, -.05, .30), (-.007, -.05, .30)], [(0, 1, 2, 3)], mat('aguja', (.50, .02, .02), rough=.4), False); AG.location = GM; torno([(0, .075), (.035, .075), (.045, .05)], LA, GM, 24, fr); torno([(0, .10), (.20, .098), (.375, .088)], plastico('cristal_m', (.5, .5, .45), base=0., brillo=.05), GM, 64, fr).visible_shadow = False
    # --- mascarilla: sello que apoya en la cara, del puente de la nariz al mentón, y copa transparente
    us = v.partes[0][1]; pc = (v.v0[us] - v.cab[v.ic]) * S; ca_ = pc[:, 1] < -.15; tr = cKDTree(pc[ca_][:, [0, 2]]); yc = pc[ca_][:, 1]
    def cara(x, z): dd, k = tr.query(np.c_[x, z], 6); w = 1 / (dd + .02) ** 2; return (yc[k] * w).sum(1) / w.sum(1)
    NF, NVv = 72, 22; fi = np.arange(NF) * 2 * np.pi / NF; cf = np.cos(fi); ZT, ZB = .23, -.76; zr = (ZT + ZB) / 2 + (ZT - ZB) / 2 * np.sign(cf) * np.abs(cf) ** .92; hw = np.interp(zr, [ZB, -.62, -.40, -.18, .02, .16, ZT], [.0, .27, .44, .46, .36, .25, .0]); xr = np.sign(np.sin(fi)) * np.where(np.abs(cf) > .93, .55 * np.abs(np.sin(fi)) * 1.05, hw); xr = gaussian_filter(xr, 1.2, mode='wrap'); zr = gaussian_filter(zr, 1.0, mode='wrap'); yr = gaussian_filter(cara(xr, zr), 1.5, mode='wrap') - .015; yr = np.where(zr < -.60, np.minimum(yr, -.62), yr)
    vv = np.linspace(0, 1, NVv); rho = np.cos(vv * np.pi / 2) ** .62; ele = np.sin(vv * np.pi / 2) ** .85; CX = V(0, -1.36, -.27); copa = np.stack([CX[0] + (xr - CX[0]) * rho[:, None], yr * (1 - ele[:, None]) + CX[1] * ele[:, None], CX[2] + (zr - CX[2]) * rho[:, None]], -1)
    i, j = np.meshgrid(np.arange(NVv - 1), np.arange(NF), indexing='ij'); k = (j + 1) % NF; mf = np.stack([i * NF + j, i * NF + k, (i + 1) * NF + k, (i + 1) * NF + j], -1).reshape(-1, 4); copa = copa.reshape(-1, 3); mas = mesh('copa', copa, mf, plastico('pvc', (.42, .60, .50), pot=1.6, fuerza=.75, vaho=True), attrs={'vaho': np.zeros(len(copa))}); mas.visible_shadow = False; mas.data.update()
    nz = np.empty(len(mas.data.polygons) * 3, np.float32); mas.data.polygons.foreach_get('normal', nz); nz = nz.reshape(-1, 3)
    if nz[:, 1].mean() > 0: mas.data.flip_normals()
    boca0 = np.exp(-(((copa - [0, -1.25, -.33]) / [.42, .6, .40]) ** 2).sum(1)); sello0 = np.c_[xr * 1.02, yr - .012, zr]; sel = mesh('sello', *tube(np.r_[sello0, sello0[:2]], .040, 12), mat('silicona', (.42, .60, .50), rough=.25, coat=.6, sss=.1)); lin = [int(np.argmin(np.abs(np.linalg.norm(copa.reshape(NVv, NF, 3)[:, 0] - copa.reshape(NVv, NF, 3)[0, 0], axis=1) - q))) for q in (.16,)]
    # cinta elástica: rodea la cabeza por detrás
    hv = pc[(pc[:, 2] > -.10) & (pc[:, 2] < .40)]; hv = hv[np.abs(hv[:, 0]) < .72]; th = np.linspace(-1, 1, 64); lad = [int(np.argmin(np.hypot(xr - s * .42, zr + .10))) for s in (1, -1)]; A0, B0 = sello0[lad[0]], sello0[lad[1]]
    ce_y = (hv[:, 1].max() - .55) / 2; ct = []
    for h in np.linspace(0, 1, 60): b = math.pi * h; ct.append((.80 * math.cos(b), .02 + 1.02 * math.sin(b), .46 + .06 * math.sin(b)))
    cin0 = np.r_[[A0], [A0 * .5 + V(.80, -.24, .36) * .5 + V(.05, 0, 0)], np.array(ct)[3:-3], [B0 * .5 + V(-.80, -.24, .36) * .5 - V(.05, 0, 0)], [B0]]; cin0 = curve(cin0, 120)
    def cinta(c): n = c - [0, .1, 0]; n[:, 2] = 0; n /= np.linalg.norm(n, axis=1)[:, None]; return np.concatenate([np.stack([c + [0, 0, .062], c + n * .022 + [0, 0, .055], c + n * .022 - [0, 0, .055], c - [0, 0, .062]], 1)]).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(119), np.arange(3), indexing='ij'); cin = mesh('cinta', cinta(cin0), np.stack([i * 4 + j, i * 4 + j + 1, (i + 1) * 4 + j + 1, (i + 1) * 4 + j], -1).reshape(-1, 4), mat('elastico', (.62, .56, .40), bump=((26, .3, 'n'),), rough=.7)); clips = [mesh('clip', iv * [.055, .05, .10], if_, LA) for _ in (0, 1)]
    ip = 12 * NF + NF // 2; bo0 = copa[ip]                          # boquilla: abajo, para no tapar la boca
    rac = mesh('racor', *tube([(0, 0, 0), (0, -.10, -.14)], .115, 20), mat('racor', (.40, .56, .48), rough=.2, coat=.7))
    # --- tubo transparente y chorro de perlas
    NT = 150; tub = mesh('tubo', *tube(np.linspace((0, 0, 0), (1, 0, 0), NT), .12, 18), plastico('tubo', (.40, .56, .50), pot=1.1, fuerza=.62, brillo=.09)); tub.visible_shadow = False; NP = 520; iq, iqf = ico(2); u0 = np.sort(g.random(NP)); an_, ra_ = g.uniform(0, 6.283, NP), .066 * np.sqrt(g.random(NP)); rp = g.uniform(.024, .046, NP); PE = mesh('perlas', np.zeros((NP * len(iq), 3)), (iqf[None] + np.arange(NP)[:, None, None] * len(iq)).reshape(-1, 3), mat('perla', (.88, .84, .76), rough=.12, coat=1, rim=((1, .88, .86), .35, 2), emit=lambda N, L, c: (.22, (1, .95, .86)))); PE.visible_shadow = False
    ini = V(XB + 1.44, YB, zt)
    def camino(fin): return curve([ini, ini + [.10, 0, -.01], ini + [.75, -.10, -.32], (-2.55, -.55, -.92), (-1.35, -1.25, -1.28), (-.55, -1.62, -1.42), (-.10, -1.72, -1.25), fin + [0, -.12, -.17], fin + [0, -.07, -.10]], NT)
    # --- sala al fondo: pared, zócalo, ventana y butaca, desenfocados
    pa = mat('pared', AMARILLO, var=(.2, .05), rough=.9, spec=.1); no, nv = madera('nogal'), madera('nogal_v', eje=2); mesh('muro', [(-22, 7, -12), (16, 7, -12), (16, 7, 14), (-22, 7, 14)], [(0, 1, 2, 3)], pa, False); caja3((-3, 6.9, -6.6), (19, .1, 4.4), no); caja3((-3, 6.7, -2.2), (19, .28, .16), no, .06)
    for k in range(-7, 5): caja3((k * 2.6, 6.74, -6.4), (.16, .10, 3.9), nv)
    cie = mat('cielo', (1, .85, .55), emit=lambda N, L, c: (1.9, (1, .78, .42))); bl = mat('blanco', (.80, .72, .55), rough=.5)
    for xw in (-9.0, 3.9):
        mesh('cielo', [(xw - 1.9, 6.9, .6), (xw + 1.9, 6.9, .6), (xw + 1.9, 6.9, 7.4), (xw - 1.9, 6.9, 7.4)], [(0, 1, 2, 3)], cie, False)
        for s in (-1, 1): caja3((xw + s * 2.05, 6.7, 4), (.18, .25, 3.6), bl, .04)
        for z in (.5, 7.5): caja3((xw, 6.7, z), (2.2, .28, .18), bl, .04)
        for k in range(17): caja3((xw, 6.6, 7.1 - k * .39), (1.86, .14, .02), bl, .01, (math.radians(38), 0, 0))
    si = mat('tapizado', OLIVA, bump=((14, .3, 'n'),), rough=.7); caja3((0, 1.95, -2.6), (1.9, .32, 1.75), si, .30)
    # --- luz de ventana a las 4 de la tarde
    area((-5.5, -7.0, 5.5), (-1.5, 0, 0), 4.5, 1150, (1, .85, .62)); area((5.5, -7.5, 2.5), (0, 0, -.3), 4, 420, (1, .90, .76)); area((3.6, 3.6, 3.2), (0, 0, .3), 2, 420, (1, .80, .50)); area((-8.6, -3.5, 3.5), (XB, YB, 0), 1.6, 260, (1, .93, .82)); po = dust(70, (-6.5, -2.6, -1.8), (2.2, 3, 2.6), .011, (1, .86, .55), 1.4)

    def mover(t, u, toma):
        t2 = toma == 't2'; R0 = V(0, 0, 0)
        # la mano gira el volante, la aguja salta
        k = float(ss(t, .05, .42)); T.poner(mezclar(kt[0], kt[1], k)) if not t2 else None
        for o in obT: o.hide_render = t2
        RV.rotation_euler = (0, 0, math.radians(-20 + 44 * k)); sa = float(ss(t, .24, .40)); osc = math.exp(-max(0, t - .38) * 7) * math.sin(max(0, t - .38) * 38) * 16; AG.rotation_euler = (0, math.radians(-135 + 205 * sa + osc + 1.5 * math.sin(t * 40) * sa), 0)
        # Vera: convencida, y el bostezo vuelve
        w = float(ss(t, 1.80, 2.40)); w = w * .97 + .03 * math.sin(max(0, t - 2.40) * 9); par = math.exp(-((t - .98) / .06) ** 2); baja = float(ss(t, 1.95, 2.86)); sube = float(ss(t, .94, 1.30)); pose = mezclar(k0, kA, sube) if t < 1.6 else gesto_p(137.9 * baja); con = (1 - w)
        cab = {'neck01': (-1 - 3 * w, 0, 0), 'head': (2 * con - 5 * w + 1.2 * math.sin(t * 2.2) * con, 2.0 * con * float(ss(t, 1.1, 1.5)), 0), 'jaw': (.5 + 24 * w, 0, 0)}
        v.poner({**pose, **cab}, {'sonrisa': .55 * con * float(ss(t, 1.0, 1.4)), 'cerrar_ojos': min(1, par + .62 * float(ss(t, 1.95, 2.55))), 'eyebrows-left-up': .55 * con + .15 * w, 'eyebrows-right-up': .55 * con + .15 * w, 'eyebrows-left-inner-up': .65 * w, 'eyebrows-right-inner-up': .65 * w, 'nose-compression': .25 * w, 'mouth-open': .12 * w}, mirada=(-2.6 * (1 - float(ss(t, .9, 1.2))), -12, .2))
        G = v.R[ih]; al = lambda p: p @ G.T
        for o, c in zip(per, ore): setv(o, ((c + iv * .0052) @ G.T + v.t[ih] + v.des) * S)
        # la mascarilla sigue a la cabeza; la mitad de abajo cede con el mentón
        def est(p): b = ss(-p[:, 2], .20, .78); return p + np.stack([p[:, 0] * -.06 * b * w, .03 * b * w, -.21 * b * w], 1)
        resp = .008 * math.sin(t * 3.2); setv(mas, al(est(copa * [1 + resp, 1, 1 + resp]))); s_ = est(sello0); setv(sel, al(tube(np.r_[s_, s_[:2]], .040, 12)[0])); setv(cin, al(cinta(cin0.copy())))
        for o, q in zip(clips, (A0, B0)): setv(o, al(iv * [.055, .05, .10] + q + [0, -.02, 0]))
        va = .12 * float(ss(t, 1.35, 1.6)) * con + .72 * float(ss(t, 2.02, 2.70)); mas.data.attributes['vaho'].data.foreach_set('value', (va * np.clip(boca0 * 1.25 - .22 * (1 - float(ss(t, 2.0, 2.9))), 0, 1) * (1 - .93 * np.exp(-(((copa[:, [0, 2]] - [0, -.36]) / [.25, .27]) ** 4).sum(1)))).astype(np.float32))
        fin = al(est(bo0[None]))[0]; di = al(V(0, -.55, -.83)[None])[0]; setv(rac, tube([fin - di * .04, fin + di * .06, fin + di * .20], .125, 20)[0])
        cu = camino(fin); setv(tub, tube(cu, .12, 18)[0]); fr_ = float(ss(t, .28, 1.22)) * 1.04; Tg = np.gradient(cu, axis=0); Tg /= np.linalg.norm(Tg, axis=1)[:, None]; s = (u0 + t * .62) % 1; f = s * (NT - 1); i0 = np.minimum(f.astype(int), NT - 2); x = (f - i0)[:, None]; c = cu[i0] * (1 - x) + cu[i0 + 1] * x; tg = Tg[i0]; n1 = np.cross(tg, [.1, .3, 1]); n1 /= np.linalg.norm(n1, axis=1)[:, None]; n2 = np.cross(tg, n1); a_ = an_ + t * 5; c = c + (n1 * np.cos(a_)[:, None] + n2 * np.sin(a_)[:, None]) * ra_[:, None]; r = rp * ss(fr_ - s, 0, .03) * ss(s, 0, .01) * ss(1 - s, 0, .015); setv(PE, (c[:, None] + iq[None] * r[:, None, None]).reshape(-1, 3))
        drift(po, t, (.05, 0, .04), .05); K = sc.camera
        if K: q = float(ss(t, .46, 1.24)); K.delta_location = (0, 0, 0) if t2 else (5.02 * q, .15 * q, -.12 * math.sin(q * math.pi))
    return mover, {'t1': vista((XB + .22, -6.4, .15), (XB + .22, 0, -.12), (XB + .22, -5.9, .10), (XB + .22, 0, -.20), foco=(XB, -.45, 0), foco2=(XB, -.9, 0), lente=48, f=3.2), 't2': vista((.50, -8.3, -.10), (.50, 0, -.32), (.50, -7.6, -.16), (.50, 0, -.42), foco=(0, -.85, -.2), foco2=(0, -.85, -.2), lente=50, f=3.0)}
