from lib import *
from humano import *
import humano, bmesh
from scipy.interpolate import PchipInterpolator as PI
E = 27.   # la cara mide unas 6 unidades: un acantilado
CO = V(0, -.44, .26)


def vidrio(N, L, tinte, cuerpo, op=None, pot=1.8, fuerza=.8, atras=.25, fuera=None):
    """Vidrio soplado grueso: transparente en el centro, teñido y opaco en el canto, con reflejos."""
    M = lambda *x: nodo_mat(N, L, *x)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; p = M('POWER', lw.outputs['Facing'], pot)
    ge = N.new('ShaderNodeNewGeometry'); cara = M('SUBTRACT', 1, M('MULTIPLY', ge.outputs['Backfacing'], 1 - atras)); fac = M('MULTIPLY', p, fuerza)
    if op: a = N.new('ShaderNodeAttribute'); a.attribute_name = op; fac = M('ADD', fac, a.outputs['Fac'])
    fac = M('MINIMUM', M('MULTIPLY', fac, cara), .95); f2 = M('MULTIPLY', M('ADD', .03, M('MULTIPLY', p, .10)), cara)
    if fuera: a = N.new('ShaderNodeAttribute'); a.attribute_name = fuera; fac = M('MULTIPLY', fac, a.outputs['Fac']); f2 = M('MULTIPLY', f2, a.outputs['Fac'])
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tinte, 1)
    b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = .16; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .05; b.inputs['Emission Strength'].default_value = .22
    c = N.new('ShaderNodeAttribute'); c.attribute_name = cuerpo; L.new(c.outputs['Color'], b.inputs['Base Color']); L.new(c.outputs['Color'], b.inputs['Emission Color'])
    x = N.new('ShaderNodeMixShader'); L.new(fac, x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2])
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .10; gl.inputs[0].default_value = (1, .96, .92, 1); y = N.new('ShaderNodeMixShader'); L.new(f2, y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(gl.outputs[0], y.inputs[2]); return y.outputs[0]


def mat_vidrio(nombre, **k):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); L.new(vidrio(N, L, **k), out.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def plano(nombre, col, fuerza=1., attr=None):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fuerza
    if attr: a = N.new('ShaderNodeAttribute'); a.attribute_name = attr; L.new(a.outputs['Color'], e.inputs[0])
    L.new(e.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; return m


def silueta(luz, disco=(.95, .70, .48)):
    """Mini silueta de perfil, pegada a la cámara. luz = manchas (x,z,rx,rz,giro) encendidas."""
    pf = curve([(.10, .98), (-.22, .93), (-.42, .72), (-.47, .48), (-.50, .34), (-.66, .12), (-.53, .05), (-.55, -.06), (-.50, -.13), (-.53, -.22), (-.46, -.32), (-.44, -.44), (-.20, -.50), (-.12, -.62), (-.16, -.98), (.42, -.98), (.40, -.55), (.52, -.2), (.60, .25), (.72, .52), (.86, .62), (.84, .84), (.62, .86), (.40, .90), (.10, .98)], 120)[:-1] * .72
    a = np.linspace(0, 2 * np.pi, 72)[:-1]; ob = []; ci = np.c_[np.cos(a), np.sin(a)]
    for nom, p, z, m in (('aro', ci * 1.07, -.02, plano('s0', (.42, .13, .08))), ('disco', ci, 0, plano('s1', disco)), ('perfil', pf, .02, plano('s2', (.20, .045, .04)))): ob.append(mesh('sil_' + nom, np.c_[p, np.full(len(p), z)], [tuple(range(len(p)))], m, False))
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
    """Dientes y encía (sg=1 arriba, -1 abajo). Borde de mordida en z=-.60."""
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


def tira(n, m, cierra=True):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if cierra else m - 1), indexing='ij'); k = (j + 1) % m; return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


def construir():
    reset(**R); s_ = bpy.context.scene; s_.cycles.transparent_max_bounces = 18; world((1, .80, .46), .55)
    # --- la sala al fondo, desenfocada: amarillo mantequilla y la ventana con persiana a contraluz
    nx, nz = 260, 260; x, z = np.meshgrid(np.linspace(-26, 26, nx), np.linspace(-26, 26, nz), indexing='ij'); ven = ss(x, -9.4, -8.4) * (1 - ss(x, -4.4, -3.4)) * ss(z, 3.6, 4.6) * (1 - ss(z, 14, 15)); lam = .72 + .28 * ss(np.sin(z * 5.2), -.5, .4); hal = np.exp(-(((x - 6) / 9) ** 2 + ((z - 6) / 10) ** 2))
    c = V(1.02, .63, .13) * (.82 + .012 * z)[..., None] + V(.38, .26, .10) * hal[..., None]; c = c * (1 - ven[..., None]) + V(1.55, 1.25, .80) * (ven * lam)[..., None] + V(.8, .5, .12) * (ven * (1 - lam))[..., None]
    fo = mesh('fondo', np.stack([x, np.full_like(x, 15.), z], -1).reshape(-1, 3), tira(nx, nz, False), plano('fondo', (1, 1, 1), 1., 'Col'), attrs={'Col': c.reshape(-1, 3)}); fo.visible_diffuse = False; fo.visible_shadow = False; fo.rotation_euler = (0, 0, math.radians(56)); fo.location = (0, 0, 0)   # de cara a la cámara
    # --- Vera de cristal
    h = Humano(genero=0, edad=.2, tono='trigueno', pelo='recogido', color_pelo=(.040, .018, .009), ropa=(.17, .010, .028), centro='head', escala=E); D = humano._datos(); hz = h.cab[h.ic]
    for o in [o for o, _ in h.partes if o.name[:6] in ('diente', 'lengua', 'zapato', 'pantal')]: o.hide_render = True
    piel, us = h.partes[0]; lab, par, cara, ore = (D['m_' + q][us].astype(float) for q in ('labios', 'parpados', 'cara', 'orejas')); pc = (h.v0[us] - hz) * E; nar = np.exp(-(((pc - [0, -2.85, .25]) / [.5, .6, .65]) ** 2).sum(1)); ojs = sum(np.exp(-(np.linalg.norm(pc - (o - hz) * E, axis=1) / (h.ro * E * 1.35)) ** 4) for o in h.ojo)
    cue = h._cuero(h.v0[us], np.mean(h.ojo, 0), None) * (ore < .1) * (pc[:, 2] > -.6); fos = sum(np.exp(-(((pc - [s * .20, -2.62, -.06]) / [.13, .22, .10]) ** 2).sum(1)) for s in (-1, 1))
    op = np.clip(.40 + .10 * cara + .18 * nar + .45 * lab + .15 * np.maximum(par, ojs * .5) + .45 * fos + .42 * ss(pc[:, 2], .95, 1.5), 0, .95); tin = V(.72, .33, .17) * (1 - lab[:, None]) + V(.62, .105, .085) * lab[:, None]; tin = tin * (1 - .85 * np.clip(fos, 0, 1)[:, None]); tin = tin * (1 - cue[:, None]) + V(.17, .055, .025) * cue[:, None]
    op = np.maximum(op, .86 * ss(pc[:, 2], -.35, .0)); al_v = -.05 - .62 * ss(pc[:, 1], -2.45, -1.95); nuca = ss(pc[:, 1], .05, .35); op = np.maximum(op, .86 * np.maximum(nuca, ss(pc[:, 2], al_v - .1, al_v + .1))); op = op * (1 - .93 * (1 - nuca) * ss(pc[:, 0], -.10, .25) * ss(pc[:, 1], -2.55, -2.05) * (1 - ss(pc[:, 2], al_v - .15, al_v + .15)))   # mejilla y cuello del lado de la cámara: casi invisibles, para ver bajar el aire
    piel.data.materials[0] = mat_vidrio('piel_v', tinte=(.985, .94, .90), cuerpo='Vid', op='op', pot=1.5, fuerza=.9, atras=.05, fuera='fuera')
    piel.data.attributes.new('op', 'FLOAT', 'POINT').data.foreach_set('value', op.astype(np.float32)); piel.data.attributes.new('Vid', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[tin, np.ones(len(tin))].astype(np.float32).ravel())
    des = [i for i in range(len(h.hue)) if h.hue.index('jaw') in _linaje(h.pad, i)]; wj = (h.w * np.isin(h.wi, des)).sum(1)[us][:, None]
    per = bolas('perla', [(0, 0, 0, .20)], mat('perla', (.80, .74, .68), rough=.16, coat=1, rim=((1, .85, .8), .3, 2.5)), 4); per2 = inst(per.data, (0, 0, 0))
    # traje: solapas burdeos y blusa crema
    cam_, B = next((o, b) for o, b in h.partes if o.name == 'camiseta'); pb = ((B @ h.v0) - hz) * E; dv = np.where(pb[:, 1] < .9, 1.50 + .42 * (pb[:, 2] + 3.2) - np.abs(pb[:, 0]), -3.).astype(np.float32); cam_.data.attributes.new('dv', 'FLOAT', 'POINT').data.foreach_set('value', dv); cam_.modifiers['arrugas'].strength *= .4
    m = cam_.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'dv'; r = N.new('ShaderNodeValToRGB'); mr = nodo_mat(N, L, 'MULTIPLY_ADD', at.outputs['Fac'], .25); N[-1].inputs[2].default_value = .5; L.new(mr, r.inputs[0]); e = r.color_ramp.elements; u_ = lambda x: .5 + x * .25; e[0].position = u_(-.98); e[0].color = (.15, .008, .022, 1); e[1].position = u_(.05); e[1].color = (.80, .68, .48, 1)
    for x_, c in ((-.95, (.04, .002, .006, 1)), (-.90, (.04, .002, .006, 1)), (-.87, (.24, .014, .036, 1)), (-.04, (.24, .014, .036, 1)), (-.01, (.05, .003, .01, 1))): q = e.new(u_(x_)); q.color = c
    L.new(r.outputs[0], P_.inputs['Base Color'])
    # --- la cueva: paredes, dientes, lengua baja, úvula y garganta con anillos en C
    def J(p, k): th = math.radians(32) * k; q = p - CO; c_, s__ = math.cos(th), math.sin(th); return np.stack([q[..., 0], q[..., 1] * c_ - q[..., 2] * s__, q[..., 1] * s__ + q[..., 2] * c_], -1) + CO + V(0, -.42, -.12) * k
    md = mat('diente', (.86, .80, .70), rough=.18, coat=.8, rim=((1, .95, .9), .15, 3), emit=lambda N, L, c: (.10, (1, .88, .74))); me_ = mat('encia', (.62, .16, .115), bump=((26, .15, 'v'),), rough=.28, coat=.7, rim=((1, .5, .4), .18, 3)); mj = []
    (tv, tf), (gv, gf) = arcada(1, .018 if not Q else .026); sub = V(0, -.03, -.17); mesh('d1', tv + sub, tf, md); mesh('e1', gv + sub, gf, me_); (tv, tf), (gv, gf) = arcada(-1, .018 if not Q else .026); sub = V(0, -.05, .17); mj += [(mesh('d2', tv, tf, md), tv + sub), (mesh('e2', gv, gf, me_), gv + sub)]   # asoman por dentro de los labios
    for o in [bpy.data.objects[n] for n in ('d1', 'e1', 'd2', 'e2')]:   # sin las muelas del lado de la cámara: taparían el aire
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all((q.co.x > .10 and (q.co.y > -2.16 or o.name[0] == 'e')) for q in f.verts)], context='FACES_ONLY'); bm.to_mesh(o.data); bm.free()
    NR, NM = 170, 96; eje = curve([(0, -2.20, -1.10), (0, -1.6, -1.12), (0, -1.0, -1.08), (0, -.50, -1.10), (0, .02, -1.30), (0, .28, -1.95), (0, .30, -3.0)], NR); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(eje, axis=0), axis=1))]; T = np.gradient(eje, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; a = np.arange(NM) * 2 * np.pi / NM
    rx = PI([0, .5, 1.15, 1.6, 2.0, 2.6, 3.9], [.66, .98, .86, .50, .44, .42, .40])(l); rz_ = PI([0, .5, 1.15, 1.6, 2.0, 2.6, 3.9], [.82, .82, .72, .50, .44, .42, .40])(l); an_ = (np.clip(np.sin(l * 2 * np.pi / .24) * 1.6, -1, 1) * .5 + .5) * ss(l, 1.55, 1.8); cabre = ss(np.sin(a), -.95, -.4); rf = 1 - .10 * an_[:, None] * cabre[None]; no = np.c_[np.zeros(NR), -T[:, 2], T[:, 1]]
    v = eje[:, None] + V(1, 0, 0) * (rx[:, None] * np.cos(a) * rf)[..., None] + no[:, None] * (rz_[:, None] * np.sin(a) * rf)[..., None]; k = (an_[:, None] * cabre[None])[..., None]; osc = (.30 + .70 * np.exp(-np.clip(l - 1.5, 0, 9) * .9))[:, None, None]; co = (V(.95, .40, .20) * (1 - k) + V(.52, .09, .055) * k) * osc
    def lum(N, L, co): a = N.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; return .42, a.outputs['Color']
    f = tira(NR, NM); f = f[(v.reshape(-1, 3)[f][:, :, 0] < .12).all(1)]   # solo la mitad del fondo: la garganta queda abierta hacia la cámara
    mesh('cueva', v.reshape(-1, 3), f, mat('cueva', attr='Col', rough=.28, coat=.6, bump=((14, .16, 'n'), (44, .12, 'v')), rim=((1, .6, .42), .2, 2.6), emit=lum), attrs={'Col': co.reshape(-1, 3)})
    lo = V(-.9, -2.35, -2.1); P = grid(lo, V(.9, -.3, -1.2), .022); F = smin(ball(P, (0, -1.45, -1.72), (.60, .72, .28)), ball(P, (0, -.80, -1.66), (.50, .42, .30)), .15) + .055 * np.exp(-(P[..., 0] / .07) ** 2) * ss(P[..., 2], -1.8, -1.5) + noise3(P.shape[:3], .035 / .022, 3) * .006; mesh('lengua', *iso(F, lo, .022), mat('lengua', (.52, .10, .07), var=(5, .2), bump=((34, .45, 'v'),), rough=.32, coat=.6, rim=((1, .5, .4), .25, 2.6)))
    lo = V(-.3, -1.0, -1.15); P = grid(lo, V(.3, -.2, -.3), .018); mesh('uvula', *iso(cadena(P, [(0, -.55, -.36), (0, -.52, -.52), (0, -.54, -.70)], [.13, .055, .070], 12, .04), lo, .018), mat('uvula', (.66, .15, .11), rough=.25, coat=.8, rim=((1, .5, .4), .3, 2.5)))
    # --- la corriente: cintas perla que giran en embudo y se estrechan hacia los labios
    ax_ = curve([(-1.2, -13, -5.2), (-.8, -10, -4.2), (-.4, -7.2, -3.0),(-.1, -5, -1.75), (0, -3.6, -1.22), (0, -2.35, -1.04), (0, -1.5, -1.04), (0, -.8, -1.04), (0, -.10, -1.18), (0, .24, -1.9), (0, .30, -3.0)], 700); la = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ax_, axis=0), axis=1))]; la /= la[-1]; s0 = np.linspace(0, 1, 700); AX = np.stack([np.interp(s0, la, ax_[:, i]) for i in range(3)], -1); RA = PI([-13, -10, -7.2, -5, -3.6, -2.35, -1.5, -.8, .31], [2.3, 1.9, 1.40, .92, .58, .37, .38, .28, .20])(np.clip(AX[:, 1], -13, .3)); TX = np.gradient(AX, axis=0); TX /= np.linalg.norm(TX, axis=1)[:, None]; E1 = np.cross(TX, V(0, 0, 1)); E1 /= np.linalg.norm(E1, axis=1)[:, None]; E2 = np.cross(E1, TX)
    def flujo(s, ang, fac):
        """Punto de la corriente: s = avance 0..1, ang = giro, fac = distancia al eje. Devuelve punto, radial y tangente del giro."""
        i = np.clip(s, 0, 1) * 699; j = np.minimum(i.astype(int), 698); w = (i - j)[..., None]; g = lambda A: A[j] * (1 - w) + A[j + 1] * w; r = RA[j] * (1 - w[..., 0]) + RA[j + 1] * w[..., 0]; e1, e2 = g(E1), g(E2); ca, sa = np.cos(ang)[..., None], np.sin(ang)[..., None]; er = e1 * ca + e2 * sa; return g(AX) + er * (r * fac)[..., None], er, e2 * ca - e1 * sa, r
    g = np.random.default_rng(12); frente = lambda t: .62 + .42 * min(1., t / .85)   # hasta dónde ha llegado el aire: cruza los labios y baja
    # cuerpo continuo: un solo cable de aire perlado, trenzado, que se estrecha hacia los labios
    NA, NB_ = 260, 56; sa = np.linspace(.0, 1, NA); aa = np.arange(NB_) * 2 * np.pi / NB_; cor = mesh('corriente', np.zeros((NA * NB_, 3)), tira(NA, NB_), mat_vidrio('corriente', tinte=(.99, .975, .95), cuerpo='Col', op='alfa', pot=1.5, fuerza=.55, atras=.5), attrs={'Col': np.tile([.92, .89, .84], (NA * NB_, 1)), 'alfa': np.zeros(NA * NB_)}); cor.visible_shadow = False
    def cuerpo(t):
        S, A = np.meshgrid(sa, aa, indexing='ij'); fin = 1 - ss(S, frente(t) - .05, frente(t)); fi = 4 * A - 30 * S + 0 * t; tren = .5 + .5 * np.cos(fi); G = A + 7.5 * S ** 1.5 + t * 5; p, *_ = flujo(S, G, (.74 + .15 * tren) * (.02 + .98 * fin) * (1 + .05 * np.sin(S * 40 - t * 14))); setv(cor, p.reshape(-1, 3)); cor.data.attributes['alfa'].data.foreach_set('value', ((.10 + .40 * tren ** 3) * fin).astype(np.float32).ravel())
    # perlas: miles de burbujas que viajan dentro y sobre ese cable
    NPe = 1500; qf, qa, qr, qt, qv = g.random(NPe), g.uniform(0, 6.28, NPe), np.sqrt(g.uniform(.05, 1.05, NPe)), g.uniform(.022, .062, NPe) * (1 + .8 * (g.random(NPe) < .1)), g.uniform(.40, .52, NPe); ev_, ef_ = ico(2); perlas = mesh('perlas', np.zeros((NPe * len(ev_), 3)), (ef_[None] + np.arange(NPe)[:, None, None] * len(ev_)).reshape(-1, 3), mat('perlas', (.86, .82, .76), rough=.15, coat=1, rim=((1, .93, .85), .5, 2.2), emit=lambda N, L, c: (.34, (1, .95, .88))))
    def pon_perlas(t):
        s = (qf + t * qv) % 1.; p, er, et, r = flujo(s, qa + 7.5 * s ** 1.5 + t * 5, qr); e = qt * (.42 + .75 * np.clip(r, 0, 1.1)) * ss(s, 0, .04) * (1 - ss(s, .95, 1)) * (1 - ss(s, frente(t) - .03, frente(t))); setv(perlas, (p[:, None] + ev_[None] * e[:, None, None]).reshape(-1, 3))
    # --- polvo: planetas dorados arrastrados por la corriente
    mo = [mat('oro' + str(i), c, var=(3, .35), bump=((5, .6, 'n'), (16, .4, 'v')), rough=.38, coat=.4, rim=((1, .55, .06), .55, 2.2), emit=lambda N, L, x: (.34, (1, .42, .015))) for i, c in enumerate(((.78, .36, .025), (.60, .23, .02), (.86, .50, .06)))]; pl = []
    for i in range(3): v, f = ico(4); n = 1 + .13 * np.sin(v @ V(3, 2 + i, 1)) + .08 * np.sin(v @ V(-5, 4, 6 + i)) + .04 * np.sin(v @ V(11, -9, 8)); o = mesh('planeta', v * n[:, None], f, mo[i]); o.location = (0, 0, -999); pl.append(o)
    NPo = 210; pf, pa_, pr, pt, pv = g.random(NPo), g.uniform(0, 6.28, NPo), g.uniform(.35, 1.5, NPo), g.uniform(.018, .062, NPo) * (1 + 1.6 * (g.random(NPo) < .12)), g.uniform(.24, .40, NPo); PO = [inst(pl[i % 3].data, (0, 0, 0)) for i in range(NPo)]
    # --- el pósit
    ng = 40; U, W = np.meshgrid(np.linspace(-1, 1, ng), np.linspace(-1, 1, ng), indexing='ij'); lado = .45; pcol = (V(.95, .66, .035)[None, None] * (1 - .16 * ss(W, .55, .62))[..., None]) * (1 - .10 * ss(-W, .3, 1))[..., None]; pos_ = mesh('posit', np.zeros((ng * ng, 3)), tira(ng, ng, False), mat('posit', attr='Col', bump=((60, .06, 'n'),), rough=.6, spec=.3, emit=lambda N, L, c: (.16, (1, .72, .06))), attrs={'Col': pcol.reshape(-1, 3)}); sm = pos_.modifiers.new('g', 'SOLIDIFY'); sm.thickness = .012
    TG = 1.22; VUE = curve([(.6, -5.9, -.9), (1.0, -5.1, -1.9), (.7, -4.3, -.9), (.3, -3.6, -.1), (.06, -3.03, .27)], 200)   # vuelo del pósit con la corriente hasta la nariz
    def posit(t):
        k = float(np.clip(t / TG, 0, 1)); gol = max(0, t - TG); am = math.exp(-gol * 5)
        ale = .10 * np.sin(t * 34 + W * 3) * (1 - W) * .5 * (.35 + .65 * am); x, zz = U * lado, W * lado; pega_ = np.stack([x, 1.15 * x ** 2 * (1 - .2 * W) - .20 * (1 - W) - ale * .8 - .03 * (1 - W) ** 2, zz], -1); vuelo = np.stack([x, .22 * np.sin(U * 2 + t * 9) + .12 * np.sin(W * 3 - t * 11), zz], -1)
        m = float(ss(k, .86, 1)); q = vuelo * (1 - m) + pega_ * m; gi = (1 - ss(k, .0, 1.0)); M = np.array(Euler((gi * 5.2, gi * -3.6 + .10, gi * 4.4)).to_matrix()); q = q.reshape(-1, 3) @ M.T; fin = V(0, -3.0, .27); R_ = np.array([[math.cos(.5 * m), -math.sin(.5 * m), 0], [math.sin(.5 * m), math.cos(.5 * m), 0], [0, 0, 1]])
        i = k ** 1.25 * 199; j = min(int(i), 198); c = VUE[j] + (VUE[j + 1] - VUE[j]) * (i - j); return q @ R_.T + c * (1 - m) + (fin + V(.06, -.03, 0)) * m
    # --- luces: ventana a contraluz, relleno cálido y una luz dentro de la cueva
    for p, m_, t_, e_, c_ in (((9, 10, 9), (0, 0, 0), 5, 2300, (1, .80, .46)), ((-9, 7, 6), (0, 0, 0), 5, 1000, (1, .76, .44)), ((-7, -13, 7), (0, -1, 0), 5, 1250, (1, .88, .70)), ((6, -11, -3), (0, -2, -.6), 5, 360, (1, .72, .50))): area(p, m_, t_, e_, c_).visible_glossy = False
    b1 = area((-8, -12, 8), (0, 0, 1), 1.5, 130, (1, .97, .9)); den = area((0, -1.5, -.62), (0, -.4, -1.4), .5, 9, (1, .80, .62)); den.visible_glossy = False; sil = silueta([(-.33, -.13, .10, .08, 0)], (.98, .74, .34)); LE = 50
    vis = {'t1': vista((9.5, -8.1, -1.5), (0, -1.95, -.60), (6.9, -7.3, -1.35), (0, -1.65, -.85), foco=(.3, -2.6, -.7), lente=LE, f=9)}

    def mover(t, u, toma):
        ab = .90 + .10 * float(ss(t, 0, .9)); go = float(ss(t, TG - .02, TG + .10)); cuerpo(t); pon_perlas(t); s = (pf + t * pv) % 1.0
        ang = pa_ + 7.5 * s ** 1.5 + t * 3.0;p, *_ = flujo(s, ang, pr * (1 - .35 * ss(s, .6, .8))); esc = pt * ss(s, 0, .05) * (1 - ss(s, .93, .99)) * (1 - .45 * ss(s, .55, .8))
        for i, o in enumerate(PO): o.location = p[i]; o.scale = (float(esc[i]) + 1e-5,) * 3; o.rotation_euler = (t * (1 + i % 3), t * 1.3 + i, i)
        setv(pos_, posit(t))
        for o, v0 in mj: setv(o, J(v0, ab))
        h.poner({**POSES['de_pie'], 'jaw': (32 * ab, 0, 0)}, {'eye-left-slit': .55 * (1 - go), 'eye-right-slit': .55 * (1 - go), 'eye-left-opened-up': .9 * go, 'eye-right-opened-up': .9 * go, 'eyebrows-left-inner-up': .6, 'eyebrows-right-inner-up': .6, 'eyebrows-left-up': .8 * go, 'eyebrows-right-up': .8 * go}, mirada=(0, -12 + 6.5 * go, .6)); co = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co); setv(piel, co.reshape(-1, 3) + wj * V(0, -.42, -.12) * ab)
        for q, l_, s in ((per, 'L', 1), (per2, 'R', -1)): e = h.punto('oreja.' + l_); q.location = (e[0] + .02 * s, e[1] - .25, e[2] - .82)
        pega(sil, LE, f=3.6)
    return mover, vis


def _linaje(pad, i):
    while i >= 0: yield i; i = pad[i]
