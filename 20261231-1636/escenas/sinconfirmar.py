from lib import *
from humano import *
import humano
from mathutils import Matrix
BURDEOS = (.17, .012, .028); CREMA = (.74, .62, .42); NOGAL = (.17, .062, .022); OLIVA = (.085, .098, .018)
TH, TL = .50, .70            # el sello toca la carpeta / se levanta
C1 = V(0, .55, 0); W1, H1 = 2.05, 1.62      # carpeta del enfriamiento: centro y medios lados
YS = -.58                    # altura del texto dentro de la carpeta
uni = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def rot(g, e): e = uni(e); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); w = math.radians(g); return np.eye(3) + math.sin(w) * K + (1 - math.cos(w)) * K @ K
def grados(R_):
    """Ángulos en el orden que usa humano.py."""
    return math.degrees(math.asin(np.clip(R_[2, 1], -1, 1))), math.degrees(math.atan2(-R_[2, 0], R_[2, 2])), math.degrees(math.atan2(-R_[0, 1], R_[1, 1]))
class Persona(Humano):
    """Vera: manga larga burdeos."""
    def _alturas(self): a = super()._alturas(); return (*a[:3], a[4] + (a[3] - a[4]) * 2.60, a[4])


def torno(perfil, m, c=(0, 0, 0), seg=64, n='torno'):
    p = np.asarray(perfil, float); a = np.arange(seg) * 2 * np.pi / seg; v = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], seg, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing='ij'); k = (j + 1) % seg
    o = mesh(n, v, np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1).reshape(-1, 4), m); o.location = c; return o
def caja3(c, b, m, r=.01, rot=None, n='caja'):
    bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.object; o.name = n; o.scale = b; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.location = c
    if rot: o.rotation_euler = rot
    k = o.modifiers.new('b', 'BEVEL'); k.width = min(r, min(b) * .9); k.segments = 3; o.data.materials.append(m); return o
def madera(n, c=NOGAL, eje=0, esc=1., rough=.32):
    m = mat(n, c, rough=rough, coat=.45); N, L = m.node_tree.nodes, m.node_tree.links; P = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); s = [5. * esc] * 3; s[eje] = .5 * esc; mp.inputs['Scale'].default_value = s; L.new(co.outputs['Object'], mp.inputs[0])
    t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 2.2; t.inputs['Detail'].default_value = 8; t.inputs['Distortion'].default_value = 1.2; L.new(mp.outputs[0], t.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .33; e[0].color = (*[x * .42 for x in c], 1); e[1].position = .68; e[1].color = (*[x * 1.7 for x in c], 1); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], P.inputs['Base Color']); return m
def metal(n, c, rough): m = mat(n, c, rough=rough); next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = 1; return m


# ---------- la tapa: cartón con los dos dibujos, pintados punto a punto en una malla fina
def tapa():
    s = .0085; x, y = np.arange(-W1, W1 + s / 2, s), np.arange(-H1, H1 + s / 2, s); X, Y = np.meshgrid(x, y, indexing='ij'); g = lambda a, w: np.exp(-(a / w) ** 2)
    fib = noise3(X.shape, (6, 1.1), 3) * .022 + noise3(X.shape, 26, 4) * .035; col = V(*CREMA) * (1.05 + fib)[..., None]
    bo = np.minimum(W1 - np.abs(X), H1 - np.abs(Y)); col *= (1 - .30 * np.exp(-bo / .05))[..., None]                       # cantos usados
    def pinta(c, k): nonlocal col; col = col * (1 - k[..., None]) + V(*c) * k[..., None]
    # cerebro visto desde arriba: dos hemisferios separados por un surco central, pliegues curvos
    cx, cy = -.95, .70; x_, y_ = X - cx, Y - cy; ax = np.abs(x_); an = np.arctan2(y_, ax - .30); ro = .022 * np.sin(an * 11 + 1) + .012 * np.sin(an * 17)
    ov = np.hypot((ax - .17) / (.50 - .05 * ss(y_, 0, .7)), y_ / .79) - 1 - ro; d = np.maximum(ov * .44, .016 + .05 * ss(np.abs(y_), .55, .80) - ax); den = ss(-d, -.004, .008)
    n = noise3(X.shape, .052 / s, 21) - noise3(X.shape, .085 / s, 21) * .75; n /= n.std(); gr = np.hypot(*np.gradient(n, s)) + 2.; li = np.abs(n) / gr      # línea de grosor parejo: distancia al cero del ruido
    pinta((.56, .20, .30), den); pinta((.68, .34, .40), den * ss(n, .15, 1.1) * .75); pinta((.15, .010, .035), den * (1 - ss(li, .010, .020)) * ss(-d, .012, .035)); pinta((.15, .010, .035), 1 - ss(np.abs(d), .018, .027))
    # copo de nieve: un brazo y sus copias cada 60 grados, seis iguales
    x_, y_ = (X - .98) * 1.06, (Y - .72) * 1.06; r = np.hypot(x_, y_); a = np.arctan2(x_, y_); a = (a + np.pi / 6) % (np.pi / 3) - np.pi / 6; u, w = r * np.cos(a), np.abs(r * np.sin(a))
    def seg(p, q): p, q = V(*p), V(*q); e = q - p; t = np.clip(((u - p[0]) * e[0] + (w - p[1]) * e[1]) / (e @ e), 0, 1); return np.hypot(u - p[0] - t * e[0], w - p[1] - t * e[1])
    c6 = math.cos(math.pi / 3), math.sin(math.pi / 3); d = seg((0, 0), (.78, 0))
    for u0, l in ((.30, .17), (.48, .22), (.65, .13)): d = np.minimum(d, seg((u0, 0), (u0 + l * c6[0], l * c6[1])))
    hx = np.abs(u - .155 * 1.0); d = np.minimum(d, hx + 0); pinta((.030, .10, .26), 1 - ss(d, .030, .040)); pinta((.16, .38, .66), 1 - ss(d, .014, .023))
    v = np.stack([X, Y, .0025 * noise3(X.shape, 60, 9)], -1).reshape(-1, 3); nx, ny = X.shape; i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing='ij')
    return v, np.stack([i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1], -1).reshape(-1, 4), col.reshape(-1, 3)


def letrero(tx, ancho, alto, m):
    """Texto plano, legible desde arriba, con la tinta algo comida."""
    c = bpy.data.curves.new(tx, 'FONT'); c.body = tx; c.size = 1; c.offset = .022; c.space_character = 1.08; c.resolution_u = 6; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    p = np.array([w.co[:] for w in me.vertices]); me.calc_loop_triangles(); f = [tuple(q.vertices) for q in me.loop_triangles]; p -= (p.max(0) + p.min(0)) / 2; e = np.ptp(p, axis=0); p = p * [ancho / e[0], alto / e[1], 0]; return p, f


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 12; world((.60, .50, .28), .55); g = np.random.default_rng(4)
    la = metal('laton', (.62, .37, .10), .20); nog = madera('nogal'); nv = madera('nogal_v', (.22, .080, .028), 2, 1.2)
    # --- mesa de nogal con tapete verde oliva
    mesh('mesa', [(-12, -12, -.06), (12, -12, -.06), (12, 14, -.06), (-12, 14, -.06)], [(0, 1, 2, 3)], nog, False); fie = mat('fieltro', OLIVA, var=(1.4, .20), bump=((150, .6, 'n'), (34, .25, 'n')), rough=1, spec=.05); caja3((0, .4, -.04), (3.35, 6.1, .045), fie, .03); caja3((0, .4, -.045), (3.47, 6.22, .042), mat('ribete', (.10, .035, .016), rough=.4, coat=.3), .03)
    G = []   # objetos que saltan con el golpe: (vacío, lugar, giro, altura del salto, retraso)
    def grupo(c, rz, alto, ret): E = bpy.data.objects.new('G', None); sc.collection.objects.link(E); G.append((E, V(*c), rz, alto, ret)); return E
    def cuelga(E, *obs):
        for o in obs: o.parent = E
    # --- carpeta principal, gruesa: hojas que asoman, contratapa, solapa y tapa dibujada
    E1 = grupo(C1, 0, .20, 0); car = mat('carton', CREMA, var=(6, .10), bump=((60, .15, 'n'),), rough=.85, spec=.2); pap = mat('papel', (.84, .80, .70), rough=.8)
    cuelga(E1, caja3((.03, -.03, .03), (W1 + .02, H1 + .02, .018), car, .01)); cuelga(E1, *[caja3((.02 + g.uniform(-.03, .05), g.uniform(-.05, .03), .06 + .022 * k), (W1 - .03, H1 - .03, .009), pap, .004, (0, 0, g.uniform(-.018, .018))) for k in range(5)])
    ZT = .200; v, f, c = tapa(); t_ = mesh('tapa', v, f, mat('tapa', attr='Col', bump=((90, .12, 'n'),), rough=.80, spec=.25), attrs={'Col': c}); t_.location = (0, 0, ZT); cuelga(E1, t_, caja3((0, 0, ZT - .024), (W1, H1, .012), car, .008), caja3((-1.25, H1 + .10, ZT - .03), (.55, .15, .012), car, .03))
    # --- la tinta: texto y marco, girados un pelo, como un sello de verdad
    ti = mat('tinta', (.20, .004, .020), rough=.16, coat=.8, spec=.6); N, L = ti.node_tree.nodes, ti.node_tree.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); an = out.inputs[0].links[0].from_socket; co = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 13; no.inputs['Detail'].default_value = 7; no.inputs['Roughness'].default_value = .72; L.new(co.outputs['Object'], no.inputs['Vector'])
    x = N.new('ShaderNodeMixShader'); k = N.new('ShaderNodeMapRange'); k.inputs[1].default_value = .60; k.inputs[2].default_value = .66; k.inputs[4].default_value = .80; L.new(no.outputs[0], k.inputs[0]); L.new(k.outputs[0], x.inputs[0]); L.new(an, x.inputs[1]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    p, f = letrero('SIN CONFIRMAR', 3.08, .50, ti); GI = math.radians(3.0); LX, LY = 1.80, .47
    def marco(a, b, w): q = lambda a, b, r: np.array([(sx * (a - r) + r * math.cos(t), sy * (b - r) + r * math.sin(t)) for sx, sy, t0 in ((1, 1, 0), (-1, 1, np.pi / 2), (-1, -1, np.pi), (1, -1, 1.5 * np.pi)) for t in np.linspace(t0, t0 + np.pi / 2, 8)]); A, B = q(a, b, .10), q(a - w, b - w, .10 - w * .8); n = len(A); i = np.arange(n); return np.c_[np.r_[A, B], np.zeros(2 * n)], np.stack([i, (i + 1) % n, (i + 1) % n + n, i + n], 1)
    tin = [mesh('texto', p, f, ti, False), mesh('marco', *marco(LX, LY, .055), ti, False), mesh('marco2', *marco(LX - .085, LY - .085, .018), ti, False)]
    for o in tin: o.location = (0, YS, ZT + .022); o.rotation_euler = (0, 0, GI); cuelga(E1, o)
    # --- segunda carpeta, más delgada: atada con cordel burdeos y cerrada con lacre
    E2 = grupo((1.02, 3.55, 0), -.12, .26, .03); ma = mat('manila', (.56, .36, .145), var=(6, .12), bump=((60, .15, 'n'),), rough=.85, spec=.2); cuelga(E2, caja3((0, 0, .025), (1.50, 1.02, .014), ma, .01), caja3((.02, -.02, .045), (1.46, .99, .008), pap, .004), caja3((0, 0, .068), (1.50, 1.02, .013), ma, .01), caja3((.7, 1.10, .066), (.42, .12, .012), ma, .03))
    cor = mat('cordel', (.26, .012, .035), bump=((90, .5, 'n'),), rough=.7)
    def cuerda(c, r=.026):   # dos hebras torcidas
        c = np.asarray(c, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T, [0, 0, 1.]); u /= np.linalg.norm(u, axis=1)[:, None] + 1e-9; w = np.cross(u, T); a = l * 26; return join([tube(c + r * .62 * s * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), r * .78, 7) for s in (1, -1)])
    for q in ([(-1.53, 0, .05), (-1.49, 0, .10), (0, .0, .105), (1.49, 0, .10), (1.53, 0, .05)], [(0, -1.05, .05), (.0, -1.01, .10), (0, 0, .11), (0, 1.01, .10), (0, 1.05, .05)]): cuelga(E2, mesh('atado', *cuerda(np.array([np.interp(np.linspace(0, 1, 260), np.linspace(0, 1, 5), np.array(q)[:, k]) for k in range(3)]).T), cor))
    P = grid(V(-.6, -.6, -.1), V(.6, .6, .22), .016); r = np.hypot(P[..., 0], P[..., 1]); a = np.arctan2(P[..., 1], P[..., 0]); R0 = .37 + .030 * np.sin(a * 3 + 1) + .018 * np.sin(a * 5) + .010 * np.sin(a * 9); F = np.maximum(r - R0, 0) ** 1; F = np.sqrt(np.maximum(r - R0 + .06, 0) ** 2 + np.maximum(P[..., 2] - .03, 0) ** 2) - .06; F = np.maximum(F, -np.maximum(r - .25, .055 - P[..., 2])); F = np.maximum(F, -.05 - P[..., 2]); hue = np.minimum(np.abs(r - .19) - .012, np.hypot(np.abs(P[..., 0]) - .06, P[..., 1]) * 1. - .07); F = smin(F, np.maximum(hue, np.abs(P[..., 2] - .055) - .018), .012)
    o = mesh('lacre', *iso(F, V(-.6, -.6, -.1), .016), mat('lacre', (.22, .006, .020), rough=.24, coat=.7, rim=((1, .3, .3), .12, 3))); o.location = (0, 0, .12); cuelga(E2, o)
    # --- lámpara de latón (pantalla vista desde arriba, brazo y pie), lupa, cordel suelto, pluma y chinchetas
    E3 = grupo((-1.72, 3.75, 0), 0, .16, .02); torno([(0, .52), (.10, .52), (.13, .46), (.16, .38), (.30, .33), (.55, .18), (.78, -.12), (.84, -.30), (.87, -.31), (.86, -.34), (.80, -.33), (.72, -.12)], la, (0, 0, 1.55), 96, 'pantalla').parent = E3; torno([(0, .62), (.05, .61), (.07, .56), (.04, .50)], la, (0, 0, 1.55), 24).parent = E3
    cuelga(E3, mesh('brazo', *tube(curve([(-.95, .75, .1), (-.93, .72, 1.4), (-.62, .5, 2.25), (0, 0, 2.05)], 40), .045, 12), la), torno([(0, .14), (.12, .13), (.40, .09), (.46, .04), (.46, 0)], la, (-.95, .75, 0), 48))
    E4 = grupo((-1.18, -2.62, 0), .55, .42, .05); a = np.linspace(0, 2 * np.pi, 81); cuelga(E4, mesh('aro', *tube(np.c_[.72 * np.cos(a), .72 * np.sin(a), np.full(81, .10)], .062, 14), la))
    mg = madera('mango', (.20, .06, .02), 0, 1.4); q = torno([(0, 0), (.06, .0), (.065, .16), (.085, .20), (.075, .30), (.105, .55), (.115, .95), (.095, 1.25), (.06, 1.33), (0, 1.35)], mg, (0, -.76, .10), 32, 'mango'); q.rotation_euler = (math.pi / 2, 0, 0); cuelga(E4, q); q = torno([(.09, 0), (.095, .03), (.095, .15), (.08, .18)], la, (0, -.80, .10), 32); q.rotation_euler = (math.pi / 2, 0, 0); cuelga(E4, q)
    m = bpy.data.materials.new('vidrio'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.93, .97, .95, 1); gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .05; fr = N.new('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.7; x = N.new('ShaderNodeMixShader'); L.new(fr.outputs[0], x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(gl.outputs[0], x.inputs[2]); L.new(x.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0])
    vi, fi = ico(5); o = mesh('lente', vi * [.70, .70, .11] + [0, 0, .12], fi, m); o.visible_shadow = False; cuelga(E4, o)
    E5 = grupo((0, 0, 0), 0, .30, .06); s = np.linspace(0, 1, 500); an = s * 6 * np.pi; ra = .30 + .36 * s; ro = np.c_[1.25 + ra * np.cos(an) * 1.15, -2.75 + ra * np.sin(an), .035 + .03 * (np.sin(an * 1.7) + 1)]; co_ = curve([ro[-1], (2.25, -2.2, .03), (2.75, -1.2, .03), (2.55, .2, .03), (2.75, 1.6, .03), (2.55, 2.35, .03), (2.0, 2.52, .03)], 400); cuelga(E5, mesh('cordel', *cuerda(np.r_[ro, co_[1:]], .030), cor)); rj = mat('chinche', (.55, .27, .03), rough=.2, coat=.8)
    E6 = grupo((1.05, -4.05, 0), 1.35, .34, .04); q = torno([(0, 0), (.02, .03), (.05, .32), (.085, .36), (.10, .9), (.105, 1.5), (.11, 1.52), (.11, 1.62), (.10, 1.64), (.095, 2.4), (.05, 2.5), (0, 2.51)], mat('pluma', (.10, .006, .018), rough=.12, coat=1), (0, -1.2, .11), 28); q.rotation_euler = (-math.pi / 2, 0, 0); cuelga(E6, q); q = torno([(.112, 0), (.118, .02), (.118, .10), (.112, .12)], la, (0, .30, .11), 28); q.rotation_euler = (-math.pi / 2, 0, 0); cuelga(E6, q)
    # --- el sello gigante: base de nogal, goma y mango torneado
    SE = bpy.data.objects.new('sello', None); sc.collection.objects.link(SE); cuelga(SE, caja3((0, 0, .06), (LX, LY, .06), mat('goma', (.16, .008, .022), rough=.5), .02), caja3((0, 0, .33), (LX + .07, LY + .07, .22), nv if 0 else madera('base', (.26, .095, .032), 0, 1.), .08), torno([(.34, 0), (.36, .05), (.30, .10), (.17, .22), (.135, .50), (.15, .85), (.24, 1.10), (.36, 1.30), (.40, 1.52), (.36, 1.74), (.22, 1.88), (0, 1.93)], nv, (0, 0, .54), 72, 'mango'), torno([(.35, 0), (.39, .015), (.39, .075), (.35, .09)], la, (0, 0, .54), 72), torno([(.16, 0), (.18, .02), (.18, .08), (.16, .10)], la, (0, 0, 1.0), 48))
    # --- la mano de Vera, palma abajo, con puño burdeos
    EM = 10.8; h = Persona(genero=0, edad=.32, rasgos=(.55, .25, .2), tono='trigueno', pelo=None, ropa=BURDEOS, centro='finger3-1.R', escala=EM); hu = h.hue; cc = lambda n: h.cab[hu.index(n + '.R')]; ib = [i for i, x in enumerate(hu) if x.endswith('.R') and (x[:-2] in ('lowerarm01', 'lowerarm02', 'wrist') or 'finger' in x or 'metacarpal' in x)]; br = (h.w * np.isin(h.wi, ib)).sum(1)
    for o, us in h.partes:
        if o.name.split('.')[0] not in ('piel', 'camiseta'): o.hide_render = True; continue
        w = br[us] if us.ndim == 1 else us @ br; vg = o.vertex_groups.new(name='brazo'); vg.add([int(i) for i in np.where(w > .5)[0]], 1., 'REPLACE'); k = o.modifiers.new('solo', 'MASK'); k.vertex_group = 'brazo'; o.modifiers.move(len(o.modifiers) - 1, 0)
    for o in h.ojos + [h.pelo]: o.hide_render = True
    d0 = uni(cc('finger3-1') - cc('wrist')); tr_ = cc('finger2-1') - cc('finger5-1'); n0 = np.cross(d0, tr_); n0 = uni(n0 * np.sign(n0 @ (uni(h.cola[hu.index('finger3-3.R')] - cc('finger3-1')) - d0))); eje = np.cross(d0, n0)
    mano = {}   # dedos casi juntos y algo doblados
    def abre(f): v = uni(h.cola[hu.index(f'finger{f}-1.R')] - cc(f'finger{f}-1')); return math.degrees(math.atan2(np.cross(d0, v) @ n0, v @ d0))
    for f in (2, 3, 4, 5):
        for j, x in enumerate((6, 16, 12)): mano[f'finger{f}-{j + 1}.R'] = grados(rot(x, eje) @ rot(-.72 * abre(f), n0))
    for j in (1, 2, 3): mano[f'finger1-{j}.R'] = grados(rot(-.38 * abre(1), n0))
    dT = uni((-.56, .82, -.10)); nT = V(0, 0, -1.); nT = uni(nT - dT * (nT @ dT)); Rm = np.stack([dT, nT, np.cross(dT, nT)], 1) @ np.stack([d0, n0, np.cross(d0, n0)], 1).T; Em = bpy.data.objects.new('Em', None); sc.collection.objects.link(Em); Em.rotation_euler = Matrix(Rm.tolist()).to_euler()
    for o, _ in h.partes: o.parent = Em
    h.poner(mano)
    # --- nubecilla de polvo que sale de debajo del sello
    vi, fi = ico(2); mo = mesh('mota', vi, fi, mat('mota', (.8, .7, .5), rough=.9, emit=lambda N, L, c: (.35, (1, .82, .5)))); mo.location = (0, 0, -999); MO = []
    for k in range(90): a = g.uniform(0, 2 * np.pi); MO.append((inst(mo.data, (0, 0, -999), sc=float(g.uniform(.008, .022))), V(math.cos(a) * LX * 1.02, YS + C1[1] + math.sin(a) * LY * 1.1, .28), V(math.cos(a) * g.uniform(.5, 1.5), math.sin(a) * g.uniform(.5, 1.6), g.uniform(.4, 1.6))))
    # --- luz: círculo cálido de lámpara y un resto de ventana
    l = bpy.data.lights.new('foco', 'SPOT'); l.energy = 3300; l.color = (1, .80, .52); l.spot_size = math.radians(54); l.spot_blend = .45; l.shadow_soft_size = .55; o = bpy.data.objects.new('foco', l); sc.collection.objects.link(o); look(o, (-1.6, 2.6, 9.5), (.05, .25, 0)); area((-7, 1, 5), (0, 0, 0), 2.6, 260, (1, .88, .66)); area((5, -5, 7), (0, 0, 0), 3, 170, (1, .85, .62)); PO = dust(26, (-2.4, -4, 1.4), (2.4, 4, 5), .012, (1, .88, .6), .9)
    vis = {}

    def salto(q, alto):   # bote con un segundo rebote pequeño
        if q <= 0: return 0.
        T1 = .30 * math.sqrt(alto / .25)
        if q < T1: return 4 * alto * (q / T1) * (1 - q / T1)
        q -= T1; T2 = T1 * .5; return 4 * alto * .22 * (q / T2) * (1 - q / T2) if q < T2 else 0.

    def mover(t, u, toma):
        q = t - TH; em = float(ss(t, 1.24, 1.80)); emp = V(-.54 * em, .10 * em, 0)
        for k, (E, c, rz, al, re) in enumerate(G):
            z = salto(q - re, al) if k else (0. if t < TL else 0.); gi = .10 * salto(q - re, al) / max(al, .01) * (1 if k % 2 else -1); E.location = c + V(0, 0, z) + (emp if k == 0 else V(0, 0, 0)); E.rotation_euler = (.10 * z * (-1) ** k, .12 * z, rz + gi * (k > 0) + .05 * em * (k == 0) + (.03 * float(ss(q - re, 0, .4)) * (-1) ** k if k in (1, 3, 5) else 0))
        for o in tin: o.hide_render = t < TH
        # el sello: cae a plomo, aplasta, se despega y se va por la derecha
        b = min(1, max(0, (t + .06) / (TH + .06))); z = 4.8 * (1 - b ** 2.3) if t < TL else 0; k = max(0, t - TL); z = z + 3.2 * float(ss(k, 0, .26)); x = 7.5 * float(ss(k, .14, .46)) ** 1.3; ap = 1 - .05 * math.exp(-((t - TH - .03) / .035) ** 2)
        SE.location = V(C1[0] + x, C1[1] + YS + .8 * float(ss(k, .14, .46)), ZT + .03 + z); SE.rotation_euler = (0, -.35 * float(ss(k, .10, .40)), GI); SE.scale = (1, 1, ap);
        for o in SE.children: o.hide_render = k > .60
        for o, p0, v in MO: s = max(0, q); d = (1 - math.exp(-s * 4)) / 1.6; o.location = p0 + v * V(d, d, d * .8) + V(0, 0, -.35 * s * s) if 0 < s < .9 else (0, 0, -999)
        # la mano entra por la derecha, se apoya en el margen y empuja
        en = float(ss(t, .98, 1.22)); po = V(2.28, -.05, .56) + V(1.5, -2.2, .9) * (1 - en) + emp; Em.location = po
        # cámara cenital: cae con el sello, frena en seco y vibra
        b = min(1, max(0, t / TH)); d = 9.7 + 3.1 * (1 - b ** 2.0) - .30 * float(ss(t, 1.0, 1.92)); vb = math.exp(-max(0, q) * 9) * (q > 0); mi = V(.05 * vb * math.sin(q * 70), .10 + .10 * vb * math.sin(q * 58), 0); p = mi + V(0, -.04, d + .12 * vb * math.sin(q * 64)); vis['t1'] = ('', p, mi, p, mi, d - .2, d - .2, 35, 3.2)   # el pelo de inclinación fija qué lado es arriba; drift(PO, t)
    vis['t1'] = vista((0, .06, 9.7), (0, .1, 0), lente=35, f=3.2)
    return mover, vis
