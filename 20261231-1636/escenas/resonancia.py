from lib import *
from humano import *
import humano
CREMA = (.70, .58, .38); NOGAL = (.17, .062, .022); OLIVA = (.105, .115, .022); AZUL = V(.115, .195, .315); LILA = (.30, .045, .92); U = 1 / 27.      # 1 unidad = 1 metro; U = unidad de las piezas de la cabeza
CANAL = [(0, .12, .75), (0, .30, .25), (0, .50, -.25), (0, .62, -1.0), (0, .80, -2.0), (0, 1.08, -3.0), (0, 1.36, -4.0), (0, 1.58, -5.0), (0, 1.68, -6.2), (0, 1.66, -8.0), (0, 1.5, -10.0)]
CEN = V(0, -.02, 1.86); RAD = V(1.56, 1.96, 1.54); ZB = 1.06    # altura del eje del túnel


class Larga(Humano):
    """Ropa de manga larga; `bajo` = cuánto baja el escote, para dejar el cuello de cristal a la vista."""
    bajo = 0.
    def _alturas(self):
        a = super()._alturas(); return (a[0] - self.bajo, a[1], a[2], a[4] + (a[3] - a[4]) * 2.72, a[4])


def caja3(c, b, m, r=.01, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.object; o.scale = b; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.location = c
    if rot: o.rotation_euler = rot
    k = o.modifiers.new('b', 'BEVEL'); k.width = min(r, min(b) * .95); k.segments = 4; bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o
def aro(perfil, m, c=(0, 0, 0), seg=112, cerrado=True):
    """Gira un perfil (radio, y) alrededor del eje Y: anillos, tapas, ribetes."""
    p = np.asarray(perfil, float); p = np.r_[p, p[:1]] if cerrado else p; a = np.arange(seg) * 2 * np.pi / seg; v = np.stack([p[:, :1] * np.cos(a), np.repeat(p[:, 1:], seg, 1), p[:, :1] * np.sin(a)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing='ij'); k = (j + 1) % seg
    o = mesh('aro', v, np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1).reshape(-1, 4), m); o.location = c; return o
def redondo(r0, r1, y0, y1, q, n=8):
    """Rectángulo de esquinas redondas en el plano (radio, y)."""
    t = np.linspace(0, np.pi / 2, n); out = []
    for cx, cy, a0 in ((r1 - q, y1 - q, 0), (r0 + q, y1 - q, 1), (r0 + q, y0 + q, 2), (r1 - q, y0 + q, 3)): a = t + a0 * np.pi / 2; out.append(np.c_[cx + q * np.cos(a), cy + q * np.sin(a)])
    return np.concatenate(out)
def madera(n, eje=0, c=NOGAL):
    m = mat(n, c, rough=.36, coat=.4); N, L = m.node_tree.nodes, m.node_tree.links; P = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); s = [14.] * 3; s[eje] = 1.4; mp.inputs['Scale'].default_value = s; L.new(co.outputs['Object'], mp.inputs[0])
    t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 2.2; t.inputs['Detail'].default_value = 8; t.inputs['Distortion'].default_value = 1.2; L.new(mp.outputs[0], t.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .33; e[0].color = (*[x * .42 for x in c], 1); e[1].position = .68; e[1].color = (*[x * 1.7 for x in c], 1); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], P.inputs['Base Color']); return m
def solo(n, fn):
    m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); s = fn(N, L); L.new(s, N.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; return m
def emision(N, L, col, fu, nodo=None):
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fu
    if nodo: v = N.new('ShaderNodeValue'); v.name = nodo; v.outputs[0].default_value = fu; L.new(v.outputs[0], e.inputs[1])
    return e.outputs[0]


def vidrio(N, L, tinte=(.975, .985, .99), color=None, cuerpo=None, objeto=False, op=None, base=0., pot=1.7, fuerza=.9, atras=.15, fuera=None, luz=.35, barniz=1., rug=.05):
    """Vidrio soplado grueso. objeto=True: el tinte es el color del objeto y su alfa lo enciende por dentro."""
    M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42; p = M('POWER', lw.outputs['Facing'], pot)
    ge = N.new('ShaderNodeNewGeometry'); cara = M('SUBTRACT', 1, M('MULTIPLY', ge.outputs['Backfacing'], 1 - atras)); fac = M('ADD', base, M('MULTIPLY', p, fuerza))
    if op: a = N.new('ShaderNodeAttribute'); a.attribute_name = op; fac = M('ADD', fac, a.outputs['Fac'])
    fac = M('MINIMUM', M('MULTIPLY', fac, cara), .95); f2 = M('MULTIPLY', M('ADD', .03, M('MULTIPLY', p, .10)), M('MULTIPLY', cara, barniz))
    if fuera: a = N.new('ShaderNodeAttribute'); a.attribute_name = fuera; fac = M('MULTIPLY', fac, a.outputs['Fac']); f2 = M('MULTIPLY', f2, a.outputs['Fac'])
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tinte, 1); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = .11 + rug; b.inputs['Coat Weight'].default_value = barniz; b.inputs['Coat Roughness'].default_value = rug; b.inputs['Emission Strength'].default_value = luz
    if cuerpo: c = N.new('ShaderNodeAttribute'); c.attribute_name = cuerpo; color = c.outputs['Color']
    if objeto:
        oi = N.new('ShaderNodeObjectInfo'); L.new(M('ADD', luz, M('MULTIPLY', oi.outputs['Alpha'], .75)), b.inputs['Emission Strength'])
        if color is None: color = oi.outputs['Color']
    if isinstance(color, tuple): b.inputs['Base Color'].default_value = b.inputs['Emission Color'].default_value = (*color, 1)
    else: L.new(color, b.inputs['Base Color']); L.new(color, b.inputs['Emission Color'])
    x = N.new('ShaderNodeMixShader'); L.new(fac, x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2])
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .10; gl.inputs[0].default_value = (.95, .97, 1, 1); y = N.new('ShaderNodeMixShader'); L.new(f2, y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(gl.outputs[0], y.inputs[2]); return y.outputs[0]
def liquido(N, L, objeto=False):
    """Capa lila, más densa en el canto. a = opacidad y b = brillo por vértice; o el alfa del objeto en las figuras de la grada."""
    M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
    if objeto: q = N.new('ShaderNodeObjectInfo').outputs['Alpha']; a, b = q, M('ADD', .5, M('MULTIPLY', q, .75))
    else: at = lambda n: (lambda q: (setattr(q, 'attribute_name', n), q.outputs['Fac'])[1])(N.new('ShaderNodeAttribute')); a, b = at('a'), at('b')
    f = M('MULTIPLY', a, M('ADD', .78 if objeto else .24, M('MULTIPLY', M('POWER', lw.outputs['Facing'], 1.5), 1.15))); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*LILA, 1); L.new(b, e.inputs[1]); x = N.new('ShaderNodeMixShader'); L.new(M('MINIMUM', f, .97), x.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); return x.outputs[0]
def capa(N, L, col):
    """Luz aditiva con opacidad por vértice (atributo a)."""
    a = N.new('ShaderNodeAttribute'); a.attribute_name = 'a'; v = N.new('ShaderNodeValue'); v.name = 'FU'; e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); L.new(nodo_mat(N, L, 'MULTIPLY', a.outputs['Fac'], v.outputs[0]), e.inputs[1]); s = N.new('ShaderNodeAddShader'); L.new(e.outputs[0], s.inputs[0]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], s.inputs[1]); return s.outputs[0]


def anatomia(h, zmin=-8.):
    """Cerebro con cerebelo, tronco y médula, y la capa de líquido que lo envuelve y baja por el canal."""
    lo = V(-2.1, -2.5, zmin); P = grid(lo, V(2.1, 2.6, 4.0), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; A = P.copy(); A[..., 0] = np.abs(X)
    cer = ball(P, (0, -.05, 1.92), (1.38, 1.78, 1.36)); base = (1.02 - .24 * Y) - Z; cer = -smin(-cer, -base, .25); cer = smin(cer, ball(A, (.72, -.38, 1.02), (.56, 1.02, .46)), .14)
    cbl = ball(A, (.40, .98, .56), (.62, .62, .50)); tro = smin(cadena(P, CANAL[:4], [.36, .30, .20, .155], 14, .05), ball(P, (0, .02, .60), (.36, .38, .36)), .12); med = cadena(P, CANAL[3:-1], [.155, .13], 16, .02)
    sur = np.exp(-(banda(cer.shape, max(.115, h * 1.6), h, 5) / .26) ** 2); arr = ss(Z, .55, .9); B = cer + .13 * sur * arr + .16 * np.exp(-(X / .05) ** 2) * ss(Z, 1.2, 1.7); C = cbl + .030 * np.abs(np.sin(Z * 19 + Y * 5))
    v, f = iso(np.minimum(smin(B, C, .02), smin(tro, med, .04)), lo, h); a = (ss(samp(sur * arr, v, lo, h), .15, .8) * (samp(cer, v, lo, h) < .16))[:, None]; col = V(.80, .70, .72) * (1 - a) + V(.36, .20, .42) * a
    can = cadena(P, CANAL[2:-1], [.36, .34, .31, .29, .28], 18, .03); return (v, f, col), iso(smin(smin(smin(cer, cbl, .22), tro + .02, .2) - .27, can, .10), lo, h)


def pelo_sdf(tipo, h=.10):
    """Peinados de vidrio, pegados al cráneo."""
    lo = V(-3.2, -3.2, -4.2); P = grid(lo, V(3.2, 4.2, 5.4), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; A = P.copy(); A[..., 0] = np.abs(X); gor = {'rapado': .02, 'corto': .20, 'tupe': .22, 'rizo': .52}.get(tipo, .20)
    F = ball(P, (0, -.02, 1.86), V(1.90, 2.42, 2.06) + gor); cara = (Z - 2.55) * .80 + (Y + 1.55) * .60; bajo = np.where(Y > .2, Z + .1, 9.); corte = lambda F, lim: -smin(-F, smin(cara, lim, .1), .12)
    if tipo in ('melena', 'media'):
        lim = -3.3 if tipo == 'melena' else -1.05; F = smin(F, cadena(A, [(1.55, .15, 1.6), (1.80, .30, .2), (1.72, .55, lim + .4)], [.62, .62, .50], 12), .35); F = smin(F, cadena(P * np.float32([.55, 1, 1]), [(0, 1.7, 1.6), (0, 1.95, 0), (0, 2.05, lim + .4)], [.75, .70, .55], 12), .35); F = corte(F, np.where((Y < -.35) & (np.abs(X) < 1.5), -9., Z - lim) * .7 + np.minimum(0, Y + .75))
    else: F = corte(F, np.where(Y > .35, Z + .15, (Z - 1.0) * .8 + (Y - .15) * .6))
    if tipo == 'mono': F = smin(F, ball(P, (0, 1.75, 3.75), (.95, .95, .85)), .08)
    if tipo == 'bajo': F = smin(F, ball(P, (0, 2.75, .75), (.95, .70, .95)), .08)
    if tipo == 'cola': F = smin(F, cadena(P, [(0, 2.2, 2.6), (0, 3.2, 2.5), (0, 3.4, 1.0), (0, 3.0, -1.4)], [.42, .55, .50, .15], 16), .1)
    if tipo == 'tupe': F = smin(F, cadena(P, [(-1.0, -1.7, 3.35), (.2, -2.0, 3.75), (1.0, -1.5, 3.6)], [.35, .55, .35], 10), .3)
    if tipo == 'rizo': F = F + .20 * banda(F.shape, .30, h, 3)
    elif tipo != 'rapado': F = F + .035 * np.sin(np.arctan2(X, Y + .4) * 26) * ss(Z, -4, 3)
    return iso(F, lo, h)


def cabeza_op(h, piel):
    """Rasgos pintados en el vidrio para que la cara se lea."""
    o, us = h.partes[0]; D = humano._datos(); lab, par, cara, ore = (D['m_' + q][us].astype(float) for q in ('labios', 'parpados', 'cara', 'orejas')); pc = (h.v0[us] - h.cab[h.hue.index('head')]) / U; nar = np.exp(-(((pc - [0, -2.85, .25]) / [.5, .5, .6]) ** 2).sum(1))
    op = np.clip(.05 + .10 * cara + .20 * nar + .60 * lab + .30 * par + .10 * ore, 0, .9); tin = np.tile(V(.62, .72, .82), (len(us), 1)) * (1 - lab[:, None]) + V(.62, .13, .14) * lab[:, None]
    o.data.attributes.new('op', 'FLOAT', 'POINT').data.foreach_set('value', op.astype(np.float32)); o.data.attributes.new('Vid', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[tin, np.ones(len(tin))].astype(np.float32).ravel()); o.visible_shadow = False


def corte(m):
    """Abre el anillo como una maqueta: desaparece todo lo que quede a la izquierda del nodo CORTE (x del mundo), con un filo lila."""
    N, L = m.node_tree.nodes, m.node_tree.links; M = lambda *x: nodo_mat(N, L, *x); out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); s = out.inputs[0].links[0].from_socket; ge = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'], sp.inputs[0]); v = N.new('ShaderNodeValue'); v.name = 'CORTE'; v.outputs[0].default_value = -9
    d = M('SUBTRACT', sp.outputs[0], v.outputs[0]); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (.42, .14, 1, 1); e.inputs[1].default_value = 1.8; y = N.new('ShaderNodeMixShader'); L.new(M('LESS_THAN', d, .022), y.inputs[0]); L.new(s, y.inputs[1]); L.new(e.outputs[0], y.inputs[2]); x = N.new('ShaderNodeMixShader'); L.new(M('LESS_THAN', d, 0.), x.inputs[0]); L.new(y.outputs[0], x.inputs[1]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0]); return m


def numeros(txt, tam, m, c, ext=.03):
    k = bpy.data.curves.new('t', 'FONT'); k.body = txt; k.align_x = k.align_y = 'CENTER'; k.size = tam; k.extrude = ext; k.bevel_depth = .008; k.offset = .012 * tam; k.resolution_u = 6; o = bpy.data.objects.new('t', k); bpy.context.scene.collection.objects.link(o); k.materials.append(m); o.location = c; o.rotation_euler = (math.pi / 2, 0, 0); return o


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 24; world((.62, .74, .90), .34); g = np.random.default_rng(12); D = humano._datos(); iv, if_ = ico(3); W = bpy.data.objects.new
    cr = mat('crema', CREMA, rough=.22, coat=.8, bump=((3, .05, 'n'),)); no, nv = madera('nogal'), madera('nogal_v', 2); ol = mat('oliva', OLIVA, bump=((70, .3, 'n'),), rough=.65); la = mat('laton', (.55, .33, .09), rough=.2); next(x for x in la.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = 1
    azp = mat('pared', tuple(AZUL), var=(.6, .05), bump=((30, .05, 'n'),), rough=.9, spec=.1); az2 = mat('banda', tuple(AZUL * 1.45), rough=.9, spec=.1); suelo = mat('suelo', tuple(AZUL * .55), var=(2, .12), rough=.35, coat=.3); led = solo('led', lambda N, L: emision(N, L, (.42, .14, 1), .4, 'FU'))
    mb = mat('cerebro', attr='Col', rough=.28, coat=.6, sss=.1, sssr=(.01, .008, .01), rim=((.80, .72, 1), .25, 2.4)); ojo_m = mat('ojito', attr='Col', rough=.05, coat=1)
    mesh('suelo', [(-9, -20, 0), (9, -20, 0), (9, 6, 0), (-9, 6, 0)], [(0, 1, 2, 3)], suelo, False); marca = set(sc.objects)

    # ================= TOMA 1: escáner, camilla y persona de cristal
    YP = 2.3; mesh('muro', [(-7, YP, 0), (7, YP, 0), (7, YP, 7), (-7, YP, 7)], [(0, 1, 2, 3)], azp, False); caja3((0, YP - .02, .45), (7, .03, .45), no); caja3((0, YP - .04, .92), (7, .06, .03), no)
    for r, m in ((2.35, az2), (2.0, azp), (1.72, az2)): aro([(0, 0), (r, 0)], m, (0, YP - .012 - .004 * (2.4 - r), ZB), 96, False)
    luzv = solo('ventana', lambda N, L: emision(N, L, (1, .78, .42), 1.25)); caja3((2.05, YP - .03, 1.75), (.62, .02, .42), luzv); [caja3((2.05 + s * .66, YP - .07, 1.75), (.05, .07, .52), no) for s in (-1, 1)]; [caja3((2.05, YP - .07, 1.75 + s * .47), (.71, .07, .05), no) for s in (-1, 1)]; caja3((2.05, YP - .06, 1.40), (.45, .05, .10), mat('consola', (.05, .06, .05), rough=.4)); [caja3((x, YP - .08, 1.55), (.14, .03, .10), cr, .02) for x in (1.85, 2.25)]
    led1 = solo('led1', lambda N, L: emision(N, L, (.42, .14, 1), .4, 'FU')); MC = [corte(m) for m in (mat('crema1', CREMA, rough=.22, coat=.8, bump=((3, .05, 'n'),)), madera('nogal1', 2), mat('tunel', (.20, .30, .44), rough=.35, coat=.4), led1)]
    for q, m in ((redondo(.415, 1.12, -.36, .36, .20), 0), (redondo(1.085, 1.150, -.13, .13, .03), 1), (redondo(.80, .86, -.385, -.33, .02), 1), (redondo(.390, .425, -.27, .33, .015), 2), (redondo(.515, .550, -.352, -.310, .015), 3)): aro(q, MC[m], (0, 0, ZB))
    COR = [m.node_tree.nodes['CORTE'].outputs[0] for m in MC]; FL1 = led1.node_tree.nodes['FU'].outputs[0]; caja3((0, 0, .10), (.80, .40, .10), nv, .03)
    for k in range(3): o = mesh('piloto', iv * .022, if_, [la, led, la][k]); o.location = (.88 * math.cos(-.5 - .13 * k), -.355, ZB + .88 * math.sin(-.5 - .13 * k) + .02)
    caja3((0, -1.75, .33), (.20, 1.15, .33), cr, .06); caja3((0, -1.75, .04), (.27, 1.25, .04), nv, .02); caja3((0, -1.75, .70), (.24, 1.20, .035), nv, .02)
    CA = W('CA', None); sc.collection.objects.link(CA); zc = ZB - .135                                    # todo lo que se desliza cuelga de CA; su origen es la cabeza
    for c, b, m, r in (((0, -.82, zc - .035), (.225, 1.10, .035), ol, .03), ((0, -.82, zc - .085), (.235, 1.12, .018), nv, .01), ((0, .02, zc + .010), (.13, .13, .030), ol, .028)): caja3(c, b, m, r).parent = CA
    Bata = type('Bata', (Larga,), {'bajo': .062}); h = Bata(genero=.15, edad=.3, rasgos=(.5, .3, .2), pelo=None, ropa=(.62, .56, .44), pantalon=(.62, .56, .44), centro='head', escala=1., piel=solo('piel_v', lambda N, L: vidrio(N, L, cuerpo='Vid', op='op', fuera='fuera', atras=.12, luz=.36, fuerza=1.))); cabeza_op(h, None); PE = W('PE', None); sc.collection.objects.link(PE); PE.parent = CA; PE.location = (0, 0, ZB - .025); PE.rotation_euler = (-math.pi / 2, 0, 0)
    for o, _ in h.partes:
        if o.name.startswith('camiseta'):                         # la bata es de vidrio en el pecho y se vuelve tela hacia la cintura: así se ve bajar el lila por la columna
            B = next(b for q, b in h.partes if q is o); zz = -(B @ h.v0 - h.cab[h.ic])[:, 2] / U; o.data.attributes.new('opj', 'FLOAT', 'POINT').data.foreach_set('value', (.05 + .92 * ss(zz, 6.0, 14.0)).astype(np.float32)); o.visible_shadow = False
            o.data.materials[0] = solo('bata_v', lambda N, L: vidrio(N, L, color=(.66, .56, .40), op='opj', pot=1.8, fuerza=.75, atras=.35, luz=.22, barniz=.5, rug=.12))
        if o.name.startswith('zapato'): o.data.materials[0] = mat('calcetin', (.30, .33, .06), rough=.9)
    (bv, bf, bc), (lv, lf) = anatomia(.07 if not Q else .10); ce = mesh('cerebro', bv * U, bf, mb, attrs={'Col': bc}); li = mesh('lila', lv * U, lf, solo('lila', liquido), attrs={'a': np.zeros(len(lv)), 'b': np.zeros(len(lv))}); li.visible_shadow = False; can = curve(CANAL, 200)[::-1]; en = lambda z: np.stack([np.interp(z, can[:, 2], can[:, k]) for k in range(3)], -1); ve = []
    for z in np.arange(-.75, -5.6, -.62): P = grid(V(-.5, -1.05, -.35), V(.5, -.2, .35), .06); q, f = iso(caja(P, (0, -.62, 0), (.36, .26, .22), .10), V(-.5, -1.05, -.35), .06); ve.append((q + en(z), f))
    vv, vf = join(ve); ver = mesh('vertebras', vv * U, vf, mat('porcelana', (.80, .76, .72), rough=.45, coat=.2)); fr = ss(-h.vo[:, 1], .60, .74).astype(np.float32)
    w = ss(lv[:, 2], -.3, .4); d_ = lv - CEN; d_ /= np.linalg.norm(d_, axis=1)[:, None]; sl = (lv[:, 2] + 8) / 8 * (1 - w) + (1 + np.arccos(np.clip(d_ @ V(0, .33, -.944), -1, 1)) / np.pi) * w
    for o in [o for o, _ in h.partes] + h.ojos + [h.pelo, ce, li, ver]: o.parent = PE
    # gotas que bajan por el canal, con la punta hacia los pies
    qn = 10; ql = np.linspace(0, 1, 8); pr = np.sin(np.pi * ql ** .55) ** .9 * .5; ga = np.arange(qn) * 2 * np.pi / qn; go = np.stack([(pr[:, None] * np.cos(ga)).ravel(), (pr[:, None] * np.sin(ga)).ravel(), np.repeat((ql - .35) * 2.6, qn)], -1); i, j = np.meshgrid(np.arange(7), np.arange(qn), indexing='ij'); gf = np.stack([i * qn + j, (i + 1) * qn + j, (i + 1) * qn + (j + 1) % qn, i * qn + (j + 1) % qn], -1).reshape(-1, 4)
    NG = 70; ug = np.linspace(0, 1, NG, endpoint=False); fg_ = g.uniform(0, 6.283, NG); tg = g.uniform(.10, .16, NG); gg = mesh('gotas', np.zeros((NG * len(go), 3)), (gf[None] + np.arange(NG)[:, None, None] * len(go)).reshape(-1, 4), solo('gota', lambda N, L: emision(N, L, (.56, .24, 1), 2.2))); gg.parent = PE; gg.visible_shadow = False
    # barrido: disco de luz que recorre el túnel
    ns = 72; a = np.arange(ns) * 2 * np.pi / ns; rr = np.array([.0, .22, .33, .375, .388]); bm = solo('barrido', lambda N, L: capa(N, L, (.60, .32, 1))); bar = mesh('barrido', np.stack([rr[:, None] * np.cos(a), 0 * rr[:, None] * a, rr[:, None] * np.sin(a)], -1).reshape(-1, 3), np.concatenate([np.stack([k * ns + np.arange(ns), k * ns + (np.arange(ns) + 1) % ns, (k + 1) * ns + (np.arange(ns) + 1) % ns, (k + 1) * ns + np.arange(ns)], 1) for k in range(4)]), bm, attrs={'a': np.repeat([.06, .10, .30, 1., 1.], ns)}); bar.visible_shadow = False; FB = bm.node_tree.nodes['FU'].outputs[0]; FL = led.node_tree.nodes['FU'].outputs[0]
    G1 = [o for o in sc.objects if o not in marca]; marca |= set(G1)

    # ================= TOMA 2: grada de nogal, dos filas de 11, y contador redondo
    DX = .445; Y2 = 1.35; mesh('muro', [(-7, Y2, 0), (7, Y2, 0), (7, Y2, 10), (-7, Y2, 10)], [(0, 1, 2, 3)], azp, False); ZC = 3.62; quedan = set(sc.objects)
    for k, r in enumerate((4.6, 4.0, 3.4, 2.8, 2.2)): aro([(0, 0), (r, 0)], (az2, azp)[k % 2], (0, Y2 - .012 - .006 * k, ZC), 128, False)
    aro(redondo(1.08, 1.62, -.32, .05, .16), cr, (0, Y2, ZC)); aro(redondo(1.585, 1.665, -.20, .04, .03), nv, (0, Y2, ZC)); aro(redondo(1.06, 1.10, -.25, .02, .015), nv, (0, Y2, ZC)); aro([(0, -.05), (1.09, -.05)], mat('esfera', tuple(AZUL * .20), rough=.5), (0, Y2, ZC), 96, False); aro(redondo(1.215, 1.245, -.345, -.29, .012), led, (0, Y2, ZC))
    num = numeros('0', 1.05, solo('num', lambda N, L: emision(N, L, (.62, .36, 1), 1.7)), (0, Y2 - .12, ZC + .17)); per = numeros('personas', .36, solo('pal', lambda N, L: emision(N, L, (1, .86, .60), 1.0)), (0, Y2 - .12, ZC - .52), .015)
    for o in sc.objects:                                               # todo el contador, un poco más pequeño
        if o not in quedan and o not in (num, per): o.scale = (.80,) * 3
    num.data.size *= .80; per.data.size *= .80; num.location[2] = ZC + .14; per.location[2] = ZC - .42; AN = 11.6 * DX / 2 + .12
    for y, z, p in ((0, .40, .36), (.62, .86, .36)): caja3((0, y + .08, z / 2 - .02), (AN, p - .03, z / 2 - .02), no, .01); caja3((0, y + .06, z - .02), (AN + .02, p - .02, .022), nv, .01); caja3((0, y + .10, z + .022), (AN - .02, .26, .030), ol, .028)
    for k in range(13): caja3((-AN + .06 + k * (2 * AN - .12) / 12, -.285, .19), (.02, .015, .18), nv, .006)
    caja3((0, 1.22, 1.45), (AN + .04, .05, .72), madera('respaldo', 0, (.085, .032, .014)), .03); caja3((0, 1.19, 2.19), (AN + .07, .09, .03), nv, .012)      # respaldo oscuro: el vidrio se recorta contra él
    # cuatro cuerpos sentados (mujer y hombre, delgado y ancho) que se repiten con otro color y talla; la cabeza es distinta en las 22
    vc = solo('cuerpo_v', lambda N, L: vidrio(N, L, tinte=(.90, .92, .95), objeto=True, base=.74, pot=1.3, fuerza=.26, atras=.5, luz=.10, barniz=.18, rug=.38)); vm = solo('manos_v', lambda N, L: vidrio(N, L, color=(.62, .72, .82), base=.35, pot=1.5, fuerza=.6, luz=.35)); cuerpos = {}; ps = {**POSES['sentado'], 'upperarm01.L': (-24, 42, 0), 'upperarm01.R': (-24, -42, 0), 'lowerarm01.L': (-14, 0, 12), 'lowerarm01.R': (-14, 0, -12), 'upperleg01.L': (-85, 0, 4), 'upperleg01.R': (-85, 0, -4)}
    for ge in (0, 1):
        for pe in (0, 1):
            q = Larga(genero=ge, edad=.4, peso=(-.35, .55)[pe], pelo=None, centro='neck01', escala=1., detalle=1); q.poner(ps)
            for o, _ in q.partes:                                       # más ligeros: sin forro y con un tercio de las caras
                if o.name.startswith(('camiseta', 'pantalon')): o.modifiers['tela'].show_viewport = False; o.modifiers['suave'].iterations = 26; o.modifiers['fuera'].strength *= 2.0; k = o.modifiers.new('menos', 'DECIMATE'); k.ratio = .30
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); pz = []
            for o, _ in q.partes:
                if o.name.split('.')[0] not in ('camiseta', 'pantalon', 'zapatos', 'piel'): continue
                me = o.evaluated_get(dg).to_mesh(); vx = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', vx); vx = vx.reshape(-1, 3); me.calc_loop_triangles(); tr = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tr); tr = tr.reshape(-1, 3)
                if o.name.startswith('piel'): tr = tr[(vx[tr][:, :, 2] < -.10).all(1)]
                if o.name.startswith('piel'): ma = mesh('manos', vx.copy(), tr, vm)
                else: pz.append((vx.copy(), tr))
            cuerpos[ge, pe] = (mesh('cuerpo', *join(pz), vc), ma, q.punto('upperleg01.L')[2])
            for o in [o for o, _ in q.partes] + q.ojos + [q.pelo]: bpy.data.objects.remove(o)
    for o, m_, _ in cuerpos.values(): o.location = m_.location = (0, 0, -999)
    (bv, bf, bc), (l2, f2) = anatomia(.13 if not Q else .16, -3.2); ce2 = mesh('ce2', bv * U, bf, mb, attrs={'Col': bc}); li2 = mesh('li2', l2 * U, f2, solo('lila2', lambda N, L: liquido(N, L, True))); ce2.location = li2.location = (0, 0, -999)
    vp = solo('pelo_v', lambda N, L: vidrio(N, L, tinte=(.70, .62, .60), objeto=True, base=.66, pot=1.4, fuerza=.3, atras=.3, luz=.12)); tipos = {k: mesh('pelo_' + k, *(lambda q: (q[0] * U, q[1]))(pelo_sdf(k)), vp) for k in ('rapado', 'corto', 'tupe', 'rizo', 'melena', 'media', 'mono', 'bajo', 'cola')}
    for o in tipos.values(): o.location = (0, 0, -999)
    vh = solo('cabeza_v', lambda N, L: vidrio(N, L, cuerpo='Vid', objeto=True, op='op', fuera='fuera', base=.05, atras=.12, luz=.30)); ropas = [(.17, .012, .028), (.56, .36, .08), (.09, .11, .02), (.55, .47, .32), (.05, .12, .13), (.40, .13, .05), (.16, .17, .19), (.28, .10, .16)]; pelos = [(.035, .015, .008), (.10, .040, .015), (.26, .11, .03), (.40, .36, .32), (.018, .014, .016), (.24, .05, .015)]
    #      género y peinado de cada persona: 11 delante, 11 detrás; mujeres y hombres mezclados
    quien = [(0, 'media'), (1, 'corto'), (0, 'mono'), (1, None), (0, 'melena'), (1, 'rizo'), (0, 'corto'), (0, 'cola'), (1, 'tupe'), (0, 'rizo'), (1, 'rapado'), (1, 'tupe'), (0, 'melena'), (1, 'rapado'), (0, 'bajo'), (0, 'rizo'), (1, 'corto'), (0, 'media'), (1, None), (0, 'mono'), (1, 'rizo'), (0, 'melena')]
    fuerza = [1, .25, .9, 0, 1, .55, .85, 1, .15, .9, .4, .5, 1, 0, .8, 1, .3, .95, .2, 1, 0, .85]; abre = {1: 1.95, 4: 1.70, 7: 2.30, 9: 2.05, 12: 2.15, 14: 1.85, 16: 2.45, 19: 2.35, 21: 2.55}      # la corriente lila no se vio igual en todos: varía, y falta en algunos
    ic0 = humano.ico; humano.ico = lambda n: (iv, if_); GE = []
    try:
        for n, (ge, tp) in enumerate(quien):
            fi, co = divmod(n, 11); q = Humano(genero=ge * .85 + .08 * g.random(), edad=float(g.uniform(.05, .95)), peso=float(g.uniform(-.7, .8)), musculo=float(g.uniform(0, .8)), rasgos=tuple(g.dirichlet((.7, .7, .7)) + .03), pelo=None, color_pelo=(.05, .03, .02), iris=(.08, .05, .03), ropa=None, centro='neck01', escala=1., detalle=1, piel=vh); cabeza_op(q, None)
            pe = int(g.random() < .45); cu, ma, zcad = cuerpos[ge, pe]; ta = float(g.uniform(.95, 1.05)); E = W('E', None); sc.collection.objects.link(E); x = (co - 5) * DX + (DX / 4 if fi else -DX / 4); E.location = (x, (.12, .74)[fi], (.40, .86)[fi] + .05 + .095 - zcad * ta); E.scale = (ta,) * 3; E.rotation_euler = (0, 0, -.045 * (co - 5) + g.uniform(-.05, .05))
            i = inst(cu.data, (0, 0, 0)); i.color = (*ropas[(n * 5 + fi) % 8], 0); i.parent = E; i = inst(ma.data, (0, 0, 0)); i.parent = E; NE =W('NE', None); sc.collection.objects.link(NE); NE.parent = E; NE.scale = (1.20,) * 3; HE = W('HE', None); sc.collection.objects.link(HE); HE.parent = NE; hb = q.cab[q.hue.index('head')] - q.cab[q.ic]; HE.location = hb; ch = (q.v0[:13380] - q.cab[q.hue.index('head')]) / U; ch = ch[ch[:, 2] > 1.4]; ka = V(np.abs(ch[:, 0]).max() / 1.87, np.ptp(ch[:, 1]) / 4.98, ch[:, 2].max() / 4.02)
            c1 = inst(ce2.data, (0, 0, 0), sc=tuple(ka * .97)); l1 = inst(li2.data, (0, 0, 0), sc=tuple(ka * .97)); l1.visible_shadow = False; ob = [c1, l1]
            if tp: p = inst(tipos[tp].data, (0, 0, 0), sc=tuple(ka)); p.color = (*pelos[int(g.integers(0, 6)) if q else 0], 0); ob.append(p); p.visible_shadow = False
            for o in ob: o.parent = HE
            for o in [o for o, _ in q.partes] + q.ojos + [q.pelo]: o.parent = NE
            for o in q.ojos: o.data.materials[0] = ojo_m
            for o, _ in q.partes[1:]: o.hide_render = n not in abre
            q.poner({'head': (float(g.uniform(-4, 4)), float(g.uniform(-4, 4)), float(g.uniform(-9, 9)))} if n not in abre else {}, {'sonrisa': float(g.uniform(0, .5))}, mirada=(0, -9, .1)); GE.append(dict(h=q, piel=q.partes[0][0], li=l1, x=x + fi * .1, n=n, partes=[o for o, _ in q.partes[1:]]))
    finally: humano.ico = ic0
    G2 = [o for o in sc.objects if o not in marca]; orden = np.argsort([d['x'] for d in GE])
    for k, i in enumerate(orden): GE[i]['t'] = 1.24 + k * .058
    print('figuras', len(GE), 'mujeres', sum(1 - a for a, _ in quien))
    # --- luces tranquilas de lado
    L1 = [area((-3.6, -3.4, 3.6), (0, -.3, 1), 1.8, 210, (1, .92, .80)), area((3.4, -2.2, 3.0), (0, 0, 1), 2.0, 110, (.78, .88, 1)), area((0, -.05, ZB + .36), (0, 0, ZB - .1), .25, 2.2, (.86, .80, 1))]; L2 = [area((-6, -7, 6), (0, 0, 1.6), 3, 900, (1, .92, .80)), area((6, -6, 5), (0, 0, 1.6), 3, 420, (.78, .88, 1)), area((0, -2.5, 6.5), (0, .5, 1.8), 2, 160, (1, .95, .88))]; PW = [l.data.energy for l in L1 + L2]
    PO = dust(40, (-1.6, -3, .8), (1.6, 1.5, 2.8), .004, (1, .95, .9), .9); vis = {}
    for o in G1 + G2: vis[o.name] = o.hide_render

    def mover(t, u, toma):
        t1 = toma == 't1'
        for o in G1: o.hide_render = vis[o.name] or not t1
        for o in G2: o.hide_render = vis[o.name] or t1
        for k, l in enumerate(L1 + L2): l.data.energy = PW[k] if (k < 3) == t1 else 0
        for o in PO: o.hide_render = not t1
        if t1:
            CA.location = (0, -.95 * (1 - float(ss(t, -.25, .50))), 0); w = float(ss(t, .30, .80)); b_ = float(ss(t, .42, .88)); yb = .30 - .62 * b_
            h.poner({**POSES['de_pie'], 'upperarm01.L': (10, 46, 0), 'upperarm01.R': (10, -46, 0), 'lowerarm01.L': (22, 0, 0), 'lowerarm01.R': (22, 0, 0), 'neck01': (-5 * w, 0, 0), 'head': (-9 * w, 0, 0), 'jaw': (22 * w, 0, 0)}, {'mouth-open': .12 * w, 'cerrar_ojos': .75 * w, 'eyebrows-left-inner-up': .7 * w, 'eyebrows-right-inner-up': .7 * w}, mirada=(0, -9, .5))
            bar.location = (0, yb, ZB); FB.default_value = 2.6 * float(ss(t, .36, .46) * (1 - ss(t, .90, 1.05))); FL1.default_value = .5 + 2.0 * float(ss(t, .30, .5)); cx = -1.25 + 1.20 * float(ss(t, .46, .84))
            for q in COR: q.default_value = cx if t > .46 else -9
            pos = (lv[:, 2] * U + CA.location[1]); ilu = ss(pos - yb, -.03, .03) * float(ss(t, .38, .5)); ola = .5 + .5 * np.sin(2 * np.pi * (sl * 7 + t * 2.2)); des = ss(-pos, -.02, .10)
            lit = ilu * (.75 + .55 * des * float(ss(t, .75, 1.0))); li.data.attributes['a'].data.foreach_set('value', np.clip(.10 + .90 * lit, 0, 1).astype(np.float32)); li.data.attributes['b'].data.foreach_set('value', (.35 + lit * (.8 + .9 * ola)).astype(np.float32)); li.data.update()
            f = (ug + t * .55) % 1; z = .3 - 5.6 * f; p = en(z) + np.stack([.24 * np.cos(fg_), .24 * np.sin(fg_), 0 * z], -1); r = tg * ss(f, 0, .06) * ss(1 - f, 0, .1) * ss(z * U + CA.location[1] - yb, -.02, .02) * float(ss(t, .45, .6)); setv(gg, ((p[:, None] + go[None] * r[:, None, None]) * U).reshape(-1, 3))
        else:
            n_ = 0; FL.default_value = 1.6
            for d in GE:
                k = float(ss(t, d['t'], d['t'] + .10)); n_ += k > .4; fl = math.exp(-max(0, t - d['t'] - .06) * 5) * (k > .5); fz = fuerza[d['n']]
                d['piel'].color = (1, 1, 1, .35 * k + .6 * fl); d['li'].color = (1, 1, 1, min(1, k * (fz * (.82 + .18 * math.sin(t * 6 + d['n']))) + .25 * fl * (fz > 0)))
                if d['n'] in abre: b_ = float(ss(t, abre[d['n']], abre[d['n']] + .40)); d['h'].poner({'jaw': (21 * b_, 0, 0), 'head': (-5 * b_, 0, 0)}, {'mouth-open': .12 * b_, 'cerrar_ojos': .8 * b_, 'eyebrows-left-inner-up': .6 * b_, 'eyebrows-right-inner-up': .6 * b_}, mirada=(0, -9, .1))
            num.data.body = str(n_); s = 1 + .10 * math.exp(-max(0, t - GE[orden[-1]]['t'] - .05) * 7) * (n_ == 22); num.scale = (s, s, s); per.scale = (1, 1, 1)
        drift(PO, t, (0, 0, .03), .02)
    return mover, {'t1': vista((-2.55, -4.3, 2.45), (.12, -.50, .98), (-.68, -.27, 1.27), (0, -.075, 1.035), foco=(0, -.4, 1.1), foco2=(0, -.05, 1.1), lente=35, f=5),
                   't2': vista((-.30, -8.0, 1.9), (-.20, .3, 1.80), (0, -13.5, 2.3), (0, .3, 1.80), foco=(0, .2, 1.6), foco2=(0, .2, 1.6), lente=50, f=5)}
