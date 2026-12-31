from lib import *
from humano import *
import humano
from mathutils import Matrix, Euler, Vector
BURDEOS = (.17, .012, .028); CREMA = (.74, .62, .42); CASTANO = (.050, .022, .010); AMARILLO = (.78, .50, .105); NOGAL = (.17, .062, .022); OLIVA = (.105, .115, .022)
S = 4.                      # metros a unidades


def giro3(g):
    a, b, c = (math.radians(x) for x in g); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ X @ Y
gr = lambda r: tuple(math.degrees(v) for v in Matrix(np.asarray(r).tolist()).to_euler('YXZ'))
un = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def at(N, n, s='Fac'): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs[s]
def tira(n, m): i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); return np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)


class Persona(Humano):
    """Vera: chaqueta de manga larga con solapas; aquí el moño bajo está medio deshecho."""
    def _alturas(self): a = super()._alturas(); return (*a[:3], a[4] + (a[3] - a[4]) * 2.72, a[4])
    def _recogido(self, r, n, gro, g, ojo):
        from scipy.spatial.transform import Rotation
        fuera = self._choque(False); m = len(r); capa = (.0018 + .0055 * g.random(m) + .010 * (g.random(m) > .975) * g.random(m))[:, None]; mono = np.array([0, ojo[1] + .168, ojo[2] - .038]); nn = 22; q = r; pt = [r]
        sg = np.where(r[:, 0] > .0, 1., -1.); de = ss(ojo[1] + .13 - r[:, 1], 0, .06) * ss(r[:, 2], ojo[2] + .03, ojo[2] + .07); paso = np.c_[sg * (.062 + .012 * g.random(m)), np.maximum(r[:, 1] + .055, ojo[1] + .075), np.full(m, ojo[2] + .044)]
        for i in range(nn - 1):
            k = (de * (1 - ss(i, 3, 11)))[:, None]; meta = paso * k + (mono + g.normal(0, .008, (m, 3))) * (1 - k); q = q + (meta - q) / (nn - 1 - i) * (1 + .8 * k)
            if i < nn - 3: q = fuera(q, capa * min(1, (i + 1) / 3), .4)
            pt.append(q)
        P = [np.stack(pt, 1)]; mc = 5600; cen = mono + [0, .016, -.004]; a0, b = g.uniform(0, 6.3, (2, mc, 1)); ra = .031 * np.sqrt(g.uniform(.30, 1, (mc, 1))); t = np.linspace(0, 2.8, nn)[None]; ab = 1 + .55 * (g.random((mc, 1)) > .90) * t / 2.8        # algunas hebras se abren
        tor = np.stack([(.024 + ra * ab * np.cos(b + t * .8)) * np.cos(a0 + t), (.024 + ra * ab * np.cos(b + t * .8)) * np.sin(a0 + t), ra * ab * .95 * np.sin(b + t * .8)], -1); P.append(tor @ Rotation.from_euler('x', -80, degrees=True).as_matrix().T + cen)
        su = []; u = np.linspace(0, 1, nn)[:, None]
        for s, x0, y0, z0, l, on, gr_ in ((-1, .066, .062, .040, .115, .010, 60), (1, .064, .062, .040, .098, .010, 50), (-1, .069, .085, .010, .080, .006, 34), (-1, .030, .172, -.050, .120, .016, 150), (-1, .012, .186, -.055, .095, .013, 120), (1, .022, .180, -.052, .110, .014, 120)):   # mechones escapados: sienes y nuca
            fa = g.uniform(0, 6)
            for _ in range(gr_): a = V(s * (x0 + g.normal(0, .0016)), ojo[1] + y0 + g.normal(0, .003), ojo[2] + z0 + g.normal(0, .002)); f = g.normal(0, .0035, 3); su.append(a + V(s * .016, -.012 if y0 < .1 else .016, 0) * np.sin(u * 2.4) + V(0, 0, -1) * u * l * g.uniform(.75, 1.1) + f * u ** 1.5 + V(s * on * .5, on * .3, 0) * np.sin(u * 8 + fa) * u)
        P.append(np.array(su)); return self._cinta(np.concatenate(P), gro)
    def pecas(self):
        for o, us in self.partes:
            if o.name.split('.')[0] != 'piel': continue
            z = self.v0[us]; w = np.exp(-((z[:, 2] - .642) / .020) ** 2) * (z[:, 1] < -.095); o.data.attributes.new('peca', 'FLOAT', 'POINT').data.foreach_set('value', w.astype(np.float32)); m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x); P = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); s = P.inputs['Base Color'].links[0].from_socket; f = None
            for esc, um in ((260, .34), (430, .27)):
                vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = esc; L.new(at(N, 'pos0', 'Vector'), vo.inputs['Vector']); q = N.new('ShaderNodeMapRange'); q.inputs[1].default_value = um; q.inputs[2].default_value = um * .5; L.new(vo.outputs['Distance'], q.inputs[0]); se = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], se.inputs[0]); k = M('MULTIPLY', q.outputs[0], M('GREATER_THAN', se.outputs[0], .42)); f = k if f is None else M('MAXIMUM', f, k)
            x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(M('MULTIPLY', M('MULTIPLY', f, at(N, 'peca')), .72), x.inputs[0]); L.new(s, x.inputs[6]); x.inputs[7].default_value = (.15, .048, .02, 1); L.new(x.outputs[2], P.inputs['Base Color'])
    def vestir(self, z0, abre, sol, zb):
        """Solapas, blusa y cierre. zb = altura del botón que falta: ahí la chaqueta se entreabre."""
        for o, B in self.partes:
            if not o.name.startswith('camiseta'): continue
            p = B @ self.v0; fr = p[:, 1] < -.02; d = np.where(fr, abre * (p[:, 2] - z0) - np.abs(p[:, 0]), -.3); hu = np.where(fr, (lambda k: .0125 * np.sign(k) * np.sqrt(np.abs(k)))(1 - ((p[:, 2] - zb) / .034) ** 2) - np.abs(p[:, 0]), -.3); ce = np.where(fr & (p[:, 2] < z0 + .004), np.abs(p[:, 0]), .3)
            for n, a in (('dv', d), ('hueco', hu), ('cierre', ce)): o.data.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32))
            G = o.vertex_groups.new(name='g'); q = np.round(.35 + .65 * ss(-d, -.012, .012) - .25 * ss(-d, sol - .008, sol + .008), 2)
            for x in np.unique(q): G.add([int(i) for i in np.where(q == x)[0]], float(x), 'REPLACE')
            o.modifiers['fuera'].vertex_group = 'g'; o.modifiers['arrugas'].strength *= .45; self.tela = p
            m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x); P = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; c = lambda k: (*[x * k for x in BURDEOS], 1); u = lambda x: .5 + x * 5; L.new(M('ADD', M('MULTIPLY', at(N, 'dv'), 5), .5), r.inputs[0])
            e[0].position = u(-sol - .003); e[0].color = c(1); e[1].position = u(.0015); e[1].color = (*CREMA, 1)
            for x, col in ((-sol - .0012, c(.25)), (-sol + .0012, c(.25)), (-sol + .003, c(1.35)), (-.003, c(1.35)), (-.001, c(.3))): q = e.new(u(x)); q.color = col
            def mz(f, a, b): x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(f, x.inputs[0]); L.new(a, x.inputs[6]); x.inputs[7].default_value = b; return x.outputs[2]
            s = mz(M('LESS_THAN', at(N, 'cierre'), .0011), r.outputs[0], c(.18)); s = mz(M('GREATER_THAN', at(N, 'hueco'), -.0016), s, c(.18)); s = mz(M('GREATER_THAN', at(N, 'hueco'), .0006), s, (*CREMA, 1)); L.new(s, P.inputs['Base Color'])
    def fk(self, pose):
        R_ = np.zeros((len(self.hue), 3, 3)); t = np.zeros((len(self.hue), 3))
        for i, h in enumerate(self.hue):
            pa = self.pad[i]; A, b = (R_[pa], t[pa]) if pa >= 0 else (np.eye(3), np.zeros(3)); r = giro3(pose[h]) if h in pose else np.eye(3); R_[i] = r @ A; t[i] = A @ self.cab[i] + b - R_[i] @ self.cab[i]
        return R_, t, -(R_[self.ic] @ self.cab[self.ic] + t[self.ic])
    def donde(self, pose, hueso, fin=False): R_, t, d = self.fk(pose); i = self.hue.index(hueso); return R_[i] @ (self.cola if fin else self.cab)[i] + t[i] + d
    def alcanzar(self, pose, lado, muneca, codo, dire, palma, dobla, pulgar=None):
        from scipy.optimize import least_squares
        pose = dict(pose); a, b, w = f'upperarm01.{lado}', f'lowerarm01.{lado}', f'wrist.{lado}'; x0 = np.r_[pose.get(a, (0, 0, 0)), pose.get(b, (0, 0, 0))]; hu = self.hue
        def res(x):
            p = {**pose, a: tuple(x[:3]), b: tuple(x[3:])}; R_, t, d = self.fk(p); q = lambda n: (lambda i: R_[i] @ self.cab[i] + t[i] + d)(hu.index(n)); return np.r_[(q(w) - muneca) * 40, (q(b) - codo) * 2.5, (x - x0) * .0004]
        x = least_squares(res, x0, max_nfev=40).x; pose[a], pose[b] = tuple(x[:3]), tuple(x[3:]); print('error mano', np.linalg.norm(self.donde(pose, w) - muneca).round(3))
        c = lambda n: self.cab[hu.index(f'{n}.{lado}')]; marco = lambda d, n: (lambda d, n: np.stack([d, n, np.cross(d, n)], 1))(un(d), un(n - d * (n @ d) / (d @ d)))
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
    k = o.modifiers.new('b', 'BEVEL'); k.width = min(r, min(b) * .9); k.segments = 2; o.data.materials.append(m); return o
def madera(n, c=NOGAL, eje=0):
    m = mat(n, c, rough=.38, coat=.35); N, L = m.node_tree.nodes, m.node_tree.links; co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); s = [5.] * 3; s[eje] = .5; mp.inputs['Scale'].default_value = s; L.new(co.outputs['Object'], mp.inputs[0])
    t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 2.2; t.inputs['Detail'].default_value = 8; t.inputs['Distortion'].default_value = 1.2; L.new(mp.outputs[0], t.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .33; e[0].color = (*[x * .42 for x in c], 1); e[1].position = .68; e[1].color = (*[x * 1.7 for x in c], 1); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], next(x for x in N if x.type == 'BSDF_PRINCIPLED').inputs['Base Color']); return m


def construir():
    reset(**R); sc = bpy.context.scene; world((.66, .50, .26), .42); sc.cycles.transparent_max_bounces = 12; g = np.random.default_rng(4)
    h = Persona(genero=0, edad=.32, rasgos=(.55, .25, .2), tono='trigueno', pelo='recogido', color_pelo=CASTANO, iris=(.13, .06, .02), ropa=BURDEOS, pantalon=BURDEOS, centro='spine05', escala=S); D = humano._datos(); c5 = h.cab[h.ic]; ZB = .262; h.vestir(.335, .27, .034, ZB); h.pecas(); hu = h.hue; ih = hu.index('head'); x0 = h.v0
    GI = 14; Ev = bpy.data.objects.new('Ev', None); sc.collection.objects.link(Ev); Ev.rotation_euler = (0, 0, math.radians(GI)); G3 = giro3((0, 0, GI)); hij = [o for o, _ in h.partes] + h.ojos + [h.pelo]; ojo = np.mean(h.ojo, 0); print('ojos', ojo.round(3))
    # --- gesto de triunfo: comisuras arriba, labios juntos, pómulos que suben
    dien = np.unique(np.r_[D['f_dientes_a'].ravel(), D['f_dientes_b'].ravel(), D['f_lengua'].ravel()]).astype(int); la = x0[D['m_labios'] > .5]; zc = (la[:, 2].min() + la[:, 2].max()) / 2; xc = la[:, 0].max(); son = np.zeros_like(x0)
    for s in (-1, 1):
        q = np.exp(-(np.linalg.norm((x0 - [s * xc, -.140, zc]) * [1, .7, 1], axis=1) / .013) ** 2); son += q[:, None] * [s * .0075, .0030, .0098]
        q = np.exp(-(np.linalg.norm((x0 - [s * .043, -.125, zc + .028]) * [1, .8, 1], axis=1) / .017) ** 2); son += q[:, None] * [s * .0030, -.0055, .0050]
    son[dien] = 0; h.x['sonrie'] = son.astype(np.float32)
    for o, _ in h.partes:
        if o.name.startswith(('dientes', 'lengua')): o.hide_render = True          # labios juntos: que no asome nada
    iv, if_ = ico(3); ore = [V(s * (np.abs(x0[D['m_orejas'] > .5][:, 0]).max() - .012), -.064, .609) for s in (-1, 1)]; per = [mesh('perla', iv, if_, mat('perla', (.86, .80, .70), rough=.16, coat=1)) for _ in ore]; hij += per
    # --- botones: quedan dos; del tercero solo hay hilos
    te = h.tela; te = te[(np.abs(te[:, 0]) < .05) & (te[:, 1] < -.02)]; a = np.linspace(0, 2 * np.pi, 33)[:-1]; pr = [(0, .0012), (.0075, .0010), (.0098, .0030), (.0118, .0030), (.0128, .0010), (.0118, -.0020), (0, -.0024)]; bv = np.concatenate([np.c_[r_ * np.cos(a), np.full(32, -z_), r_ * np.sin(a)] for r_, z_ in pr]); i, j = np.meshgrid(np.arange(6), np.arange(32), indexing='ij'); k = (j + 1) % 32; bf = np.stack([i * 32 + j, i * 32 + k, (i + 1) * 32 + k, (i + 1) * 32 + j], -1).reshape(-1, 4)
    mb = mat('nacar', (.33, .028, .045), rough=.15, coat=1, rim=((1, .6, .5), .35, 2)); mo = mat('ojal', (.03, .004, .006)); BO = []; fr_ = lambda z: te[cKDTree(te[:, [0, 2]]).query([0, z], 6)[1], 1].min() - .0165; is1 = hu.index('spine03')
    for z in (ZB + .062, ZB - .062):
        v = bv * 1.05 + [0, fr_(z), z]; BO.append((mesh('boton', v, bf, mb), v))
        for dx, dz in ((.0032, .0032), (-.0032, .0032), (.0032, -.0032), (-.0032, -.0032)): v = np.c_[.0014 * np.cos(a) + dx, np.full(32, fr_(z) - .0016), .0014 * np.sin(a) + z + dz]; BO.append((mesh('agujero', v, [tuple(range(32))], mo, False), v))
    hl = []
    for k in range(5): a_ = -2.0 + k * .42; hl.append(tube(curve([(.0135, fr_(ZB) + .004, ZB + .002), (.0135 + .007 * math.cos(a_), fr_(ZB) - .008, ZB + .004 + .003 * k), (.016 + .015 * math.cos(a_), fr_(ZB) - .010, ZB - .010 - .004 * (k % 3))], 10), .00075, 5))
    v, f = join(hl); BO.append((mesh('hilos', v, f, mat('hilo', (.80, .55, .40), rough=.7)), v)); hij += [o for o, _ in BO]
    for o in hij: o.parent = Ev
    # --- pósit
    ng = 26; U_, W_ = np.meshgrid(np.linspace(-1, 1, ng), np.linspace(-1, 1, ng), indexing='ij'); pcol = V(.82, .62, .006)[None, None] * (1 - .16 * ss(W_, .55, .62))[..., None]; pos_ = mesh('posit', np.zeros((ng * ng, 3)), tira(ng, ng), mat('posit', attr='Col', bump=((60, .06, 'n'),), rough=.6, spec=.3, emit=lambda N, L, c: (.16, (1, .80, .0))), attrs={'Col': pcol.reshape(-1, 3)}); k = pos_.modifiers.new('g', 'SOLIDIFY'); k.thickness = .004; LA = .0205
    ln = x0[:13380]; ln = ln[(np.abs(ln[:, 0]) < .005) & (ln[:, 1] < -.08)]; ln = ln[np.argsort(ln[:, 2])]; dorso = lambda z: np.interp(z, ln[:, 2], ln[:, 1]); zp = ojo[2] - .011; nz = V(0, dorso(zp) - .003, zp); perfil = np.minimum.accumulate((dorso(zp + (W_ - 1) * LA) - dorso(zp))[:, ::-1], 1)[:, ::-1] - .0035 * (1 - W_) / 2      # el papel sigue el lomo de la nariz
    # --- la sala: rincón con la ventana detrás y la pared del sol a la derecha
    zt = lambda z: (z - c5[2]) * S; YW, XD = 2.5, 1.12; pa = mat('pared', AMARILLO, var=(.5, .05), bump=((30, .05, 'n'),), rough=.9, spec=.1); bl = mat('blanco', (.80, .72, .55), rough=.5); no = madera('nogal'); xw, aw, z0, z1 = -.72, .98, zt(.30), zt(1.12); zm, hw = (z0 + z1) / 2, (z1 - z0) / 2
    def muro(x_0, x_1, a, b): mesh('muro', [(x_0, YW, a), (x_1, YW, a), (x_1, YW, b), (x_0, YW, b)], [(0, 1, 2, 3)], pa, False)
    muro(-16, xw - aw, -8, 14); muro(xw + aw, XD, -8, 14); muro(xw - aw, xw + aw, -8, z0); muro(xw - aw, xw + aw, z1, 14); mesh('lado', [(XD, -9, -8), (XD, YW, -8), (XD, YW, 14), (XD, -9, 14)], [(0, 1, 2, 3)], pa, False)
    ci = mesh('cielo', [(-9, 6.5, -6), (7, 6.5, -6), (7, 6.5, 9), (-9, 6.5, 9)], [(0, 1, 2, 3)], mat('cielo', (1, .8, .45), emit=lambda N, L, c: (3.0, (1, .78, .42))), False); ci.visible_shadow = False
    for s in (-1, 1): caja3((xw + s * (aw + .05), YW - .05, zm), (.075, .09, hw + .12), bl, .02); caja3((xw, YW - .06, zm + s * (hw + .04)), (aw + .15, .11 if s > 0 else .20, .065), bl, .02)
    caja3((xw, YW + .06, zm), (.030, .03, hw), bl); NL = 15; sep = 2 * hw / NL
    for k in range(NL): caja3((xw, YW - .02, z0 + sep * (k + .5)), (aw - .02, .095, .008), bl, .003, rot=(math.radians(16), 0, 0))
    for s in (-.6, .6): caja3((xw + s, YW - .09, zm), (.006, .004, hw), bl, .001)
    caja3((0, YW - .03, zt(.02)), (1.12, .04, .55), no, .01); caja3((0, YW - .06, zt(.02) + .57), (1.12, .07, .035), no, .01); caja3((XD - .03, -2, zt(.02)), (.04, 4.4, .55), no, .01); caja3((XD - .06, -2, zt(.02) + .57), (.07, 4.4, .035), no, .01)
    # sol de verdad: entra por las lamas y las dibuja, paralelas, en la pared de la derecha
    ds = V(.70, -.56, -.36); l = bpy.data.lights.new('sol', 'SUN'); l.energy = 17; l.color = (1, .74, .36); l.angle = math.radians(.35); so = bpy.data.objects.new('sol', l); sc.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector(ds.tolist()).to_track_quat('-Z', 'Y')
    # --- luces de Vera: contraluz dorado de la ventana, relleno suave de frente
    area((-1.9, 1.9, 2.9), (0, 0, 1.9), 1.0, 290, (1, .74, .38)); area((.35, 1.5, 3.6), (0, 0, 2.0), .6, 55, (1, .80, .48)); area((-3.6, -4.6, 2.8), (0, 0, 1.7), 2.4, 205, (1, .88, .70)).visible_glossy = False; area((1.0, -4.4, .4), (0, 0, 1.8), 1.8, 60, (1, .82, .60)).visible_glossy = False; area((-1.7, -2.6, 3.0), (0, -.3, 2.6), .5, 26, (1, .95, .86))
    PO = dust(170, (-1.6, -.9, .6), (1.0, 2.2, 3.6), .0068, (1, .62, .14), 1.5, seed=5)
    # --- poses: mano derecha en el moño -> solapa; la izquierda ya tira de la suya
    A = lambda *p: V(*p) - c5; base = {'upperleg01.L': (0, 0, 0)}; q0 = {**base, 'upperarm01.R': (-20, 40, 0), 'lowerarm01.R': (-60, 0, 30), 'upperarm01.L': (-30, 45, 0), 'lowerarm01.L': (-70, 0, -30)}; pu = ((52, 62, 30), (55, 64, 32), (58, 66, 34), (62, 66, 34))
    def solapa(p, dz=0, dx=0):
        for s, l in ((1, 'L'), (-1, 'R')): p = h.alcanzar(p, l, A(s * (.108 + dx), -.192, .338 + dz), A(s * .275, -.035, .285), (-s * .38, -.16, .92), (-s * .22, .98, .12), pu, (-s * .25, -.30, .92))
        return p
    kS = solapa(q0); kT = solapa(kS, -.020, .012); kM = h.alcanzar(kS, 'R', A(-.235, -.150, .520), A(-.300, -.020, .360), (.10, -.25, .95), (.75, .45, .1), (18, 22, 14), (.3, -.5, .8))
    mz = A(-.112, .030, .655); kN = h.alcanzar({**kM, 'upperarm01.R': (-30, 100, 0), 'lowerarm01.R': (-60, 0, 60)}, 'R', mz, A(-.300, -.075, .600), (.62, .74, -.10), (.70, -.60, .15), ((14, 24, 14), (18, 28, 16), (22, 30, 18), (26, 32, 18)), (.55, .45, -.65)); kN2 = h.alcanzar(kN, 'R', mz + [-.012, .008, .016], A(-.300, -.075, .620), (.62, .74, .05), (.70, -.60, .15), ((8, 16, 10), (10, 18, 10), (12, 20, 12), (16, 22, 12)), (.55, .45, -.65))
    lee = lambda o: (lambda q: (o.data.vertices.foreach_get('co', q), q.reshape(-1, 3))[1])(np.empty(len(o.data.vertices) * 3, np.float32)); cam0 = V(-1.36, -4.35, zt(.40)); cam1 = V(-1.12, -3.78, zt(.43)); m0, m1 = V(-.04, 0, zt(.495)), V(.05, 0, zt(.500))

    def mover(t, u, toma):
        a = float(ss(t, -.10, .13)); b = float(ss(t, .13, .38)); c = float(ss(t, .34, .56)); d = float(ss(t, .56, .74)); p = mezclar(kN2, kN, a) if b <= 0 else mezclar(kN, kM, b) if c <= 0 else mezclar(kM, kS, c) if d <= 0 else mezclar(kS, kT, d)
        if d <= 0:      # la izquierda da un primer tironcito
            e = .8 * math.exp(-((t - .22) / .10) ** 2)
            for n in ('upperarm01.L', 'lowerarm01.L', 'wrist.L'): p[n] = tuple((1 - e) * x + e * y for x, y in zip(kS[n], kT[n]))
        ba = float(ss(t, .32, .80)); so_ = float(ss(t, .02, .50)); gi = 1 - float(ss(t, .10, .45)); par = math.exp(-((t - .30) / .045) ** 2)
        p = {**p, 'neck01': (4 * (1 - ba) - 6 * ba, 0, 0), 'head': (5 * (1 - ba) - 9 * ba, 3 * gi, 7 * gi - 6 * (1 - gi)), 'spine01': (-2.5 * ba, 0, 0)}
        cm = cam0 * (1 - u) + cam1 * u; lo = G3.T @ cm; ge = {'sonrie': .35 + .75 * so_, 'mouth-corner-puller': .15 + .35 * so_, 'eye-left-slit': .32 * so_, 'eye-right-slit': .32 * so_, 'eyebrows-left-up': .55 * ba, 'eyebrows-right-up': .55 * ba, 'cerrar_ojos': .95 * par}
        h.poner(p, ge, mirada=tuple(lo * (1 - ba) + V(-1.0, -5.0, 3.15) * ba), mover=(0, 0, .006 * ba)); R_, T_, ds_ = h.R, h.t, h.des; H = lambda q, i: ((q @ R_[i].T + T_[i]) + ds_) * S
        for o, q in zip(per, ore): setv(o, H(q + iv * .0056, ih))
        for o, q in BO: setv(o, H(q, is1))
        # pósit: pegado por arriba al puente de la nariz, se levanta, se suelta y cae planeando
        tp = .36; al = float(ss(t, .16, tp)); dt = max(0., t - tp); x, w = U_ * LA, (W_ - 1) * LA            # w: 0 arriba .. -2LA abajo
        curva = np.stack([x, perfil - .009 * al * ((1 - W_) / 2) ** 2 * 2 + 6 * x ** 2 * (1 - dt / .6) + .0010 * np.sin(t * 40 + W_ * 1.6) * (1 - W_), w * (1 - .10 * al)], -1).reshape(-1, 3)
        if dt <= 0: q = (curva + nz) @ R_[ih].T + T_[ih] + ds_
        else:
            n0 = nz @ R_[ih].T + T_[ih] + ds_; ce = V(0, -.012, -LA); an = 1.05 * math.sin(dt * 8.5) * min(1, dt * 5); Q = giro3((16 * min(1, dt * 4.5) + 25 * math.sin(dt * 11), math.degrees(an) * .5, 60 * dt)); cc = n0 + ce @ R_[ih].T + V(.050 * math.sin(dt * 8.0) + .085 * dt, -.075 * min(1, dt * 4) - .03 * dt, -.10 * dt - .78 * dt * dt); q = (curva - ce + np.c_[0 * curva[:, :2], np.zeros(ng * ng)]) @ Q.T @ (R_[ih].T * 1.0) + cc
        setv(pos_, (q * S) @ G3.T); drift(PO, t, (.10, -.05, .16), .06)
    return mover, {'t1': vista(tuple(cam0), tuple(m0), tuple(cam1), tuple(m1), foco=(-.1, -.4, zt(.60)), foco2=(-.1, -.4, zt(.62)), lente=50, f=2.8)}
