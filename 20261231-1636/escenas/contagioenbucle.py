from lib import *
from humano import *
import humano
# El entrevistador se rinde: bosteza, se vuelve de cristal, su líquido lila baja y su boca acaba justo donde empieza la de Vera (compuerta.py, t=0).
E = 10.; VERDE = (.016, .060, .030); CREMA = (.74, .62, .42); LILA = (.30, .045, .92); AZUL = (.205, .325, .50)
PEN = (math.radians(0), 0)
CANAL = [(0, -3.4, 80.6), (0, -2.7, 78.6), (0, -2.1, 76), (0, -1.5, 73), (0, -1.0, 70), (0, -.5, 67), (0, .2, 64), (0, 1.0, 60.5), (0, 1.5, 57), (0, 1.8, 52)]   # siempre detrás de la garganta (y=-5)
T_ = lambda v: np.asarray(v) * [1.08, 1, 1] + [0, .85, 10.5]      # del modelo de Vera al suyo, en centímetros


# ---------- materiales
def salida(m): N, L = m.node_tree.nodes, m.node_tree.links; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); return N, L, o, o.inputs[0].links[0].from_socket
def at(N, n, s='Fac'): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs[s]
def val(N, n, x=0.): v = N.new('ShaderNodeValue'); v.name = n; v.outputs[0].default_value = x; return v.outputs[0]
def mezcla(N, L, k, a, b): x = N.new('ShaderNodeMixShader'); L.new(k, x.inputs[0]); L.new(a, x.inputs[1]); L.new(b, x.inputs[2]); return x.outputs[0]
def nuevo(n): m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); m.cycles.emission_sampling = 'NONE'; return m, N, L, N.new('ShaderNodeOutputMaterial')
def plano(n, col, fu=1.): m, N, L, o = nuevo(n); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = fu; L.new(e.outputs[0], o.inputs[0]); return m


def vidrio(N, L):
    """El mismo vidrio soplado de Vera: claro de frente, canto verdeagua oscuro y reflejos de ventana."""
    M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; F = lw.outputs['Facing']
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.94, .98, .96, 1)
    r = N.new('ShaderNodeValToRGB'); L.new(F, r.inputs[0]); e = r.color_ramp.elements; e[0].position = .0; e[0].color = (.80, .86, .80, 1); e[1].position = 1; e[1].color = (.70, .92, .88, 1)
    for x, c in ((.45, (.55, .76, .72, 1)), (.74, (.10, .36, .37, 1)), (.9, (.05, .20, .23, 1))): q = e.new(x); q.color = c
    la = at(N, 'labio'); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(la, mx.inputs[0]); L.new(r.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.62, .17, .17, 1)
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; L.new(M('MULTIPLY', at(N, 'parp'), .8), m2.inputs[0]); L.new(mx.outputs[2], m2.inputs[6]); m2.inputs[7].default_value = (.58, .27, .22, 1)      # párpados rosados: se lee que los cierra
    P = N.new('ShaderNodeBsdfPrincipled'); L.new(m2.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = .12; P.inputs['Coat Weight'].default_value = .2; P.inputs['Emission Color'].default_value = (.62, .70, .60, 1); P.inputs['Emission Strength'].default_value = .10
    op = M('ADD', M('ADD', M('ADD', .07, M('MULTIPLY', at(N, 'frente'), .16)), M('ADD', M('MULTIPLY', la, .80), M('MULTIPLY', at(N, 'parp'), 1.1))), M('MULTIPLY', M('POWER', F, 2.0), .80)); fu = at(N, 'fuera')
    x = mezcla(N, L, M('MINIMUM', M('MULTIPLY', op, fu), .96), tr.outputs[0], P.outputs[0]); gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .05
    return mezcla(N, L, M('MULTIPLY', M('ADD', .055, M('MULTIPLY', M('POWER', F, 3), .3)), fu), x, gl.outputs[0])
def liquido(n):
    """Lila luminoso: fino de frente, encendido en el canto. a = opacidad y b = brillo, por vértice."""
    m, N, L, o = nuevo(n); M = lambda *x: nodo_mat(N, L, *x); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
    f = M('MINIMUM', M('MULTIPLY', at(N, 'a'), M('ADD', .16, M('MULTIPLY', M('POWER', lw.outputs['Facing'], 1.6), 1.2))), .97)
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*LILA, 1); L.new(at(N, 'b'), e.inputs[1]); L.new(mezcla(N, L, f, N.new('ShaderNodeBsdfTransparent').outputs[0], e.outputs[0]), o.inputs[0]); return m


# ---------- dientes, mandíbula, maxilar y lengua: las mismas piezas de la boca de Vera (centímetros)
SUP = dict(a=2.80, b=4.80, y=-14.10, w=(.85, .65, .76, .70, .68, 1.0, .95), al=(1.05, .92, 1.05, .85, .82, .75, .70)); INF = dict(a=2.62, b=4.62, y=-13.78, w=(.53, .60, .70, .70, .71, 1.08, 1.02), al=(.90, .92, 1.05, .86, .82, .76, .70))
def arco(A, s):
    t = np.linspace(0, np.pi / 2, 500); x, y = A['a'] * np.sin(t), A['y'] + A['b'] * (1 - np.cos(t)); l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; s = np.asarray(s); q = np.interp(np.abs(s), l, t); ex = np.maximum(np.abs(s) - l[-1], 0)
    return A['a'] * np.sin(q) * np.sign(s), A['y'] + A['b'] * (1 - np.cos(q)) + ex, q
def dientes(A, sup, z0):
    piezas = []; h = .035
    for lado in (-1, 1):
        s = .01
        for k, (w, al) in enumerate(zip(A['w'], A['al'])):
            x0, y0, q = arco(A, lado * (s + w / 2)); s += w + .012; P = grid((-.65, -.72, -.25), (.65, .72, 1.55), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
            cu = ss(Z, al * .45, al * 1.15); an = w / 2 * (1 - .26 * cu); mol = k > 2; gr = (.14 + .20 * ss(Z, 0, al)) if not mol else (.44 if k < 5 else .50) * (1 - .10 * cu); punta = 0 * X
            if k == 2: punta = .42 * np.abs(X)
            if k in (0, 1): punta = .05 * (X / w * 2) ** 2 + (.10 if k == 1 else .05) * ss(X * lado, .0, w * .5)
            if k in (3, 4): punta = .13 * (1 - np.exp(-((np.abs(Y) - .26) / .17) ** 2))
            if k > 4: punta = .13 * (1 - np.exp(-((np.abs(Y) - .27) / .16) ** 2) * np.exp(-((np.abs(X) - .24) / .16) ** 2))
            cx = Y + (.0 if mol else .10 * (X / w * 2) ** 2 * -1); a_ = np.abs(X) - an + .11; b_ = np.abs(cx) - gr + .11; c_ = np.maximum(punta - Z, Z - 1.35) + .11
            F = np.sqrt(np.maximum(a_, 0) ** 2 + np.maximum(b_, 0) ** 2 + np.maximum(c_, 0) ** 2) + np.minimum(np.maximum(np.maximum(a_, b_), c_), 0) - .11
            v, f = iso(F, (-.65, -.72, -.25), h); zz = z0 + (.06 if k == 1 else 0) * (1 if sup else -1)
            if not sup: v = v * [1, 1, -1]; f = f[:, ::-1]
            t = V(math.cos(q) * A['a'], lado * math.sin(q) * A['b']); t /= np.linalg.norm(t); piezas.append((np.c_[x0 + v[:, 0] * t[0] - v[:, 1] * t[1], y0 + v[:, 0] * t[1] + v[:, 1] * t[0], zz + v[:, 2]], f))
    return join(piezas)
def suave(P, A, B, r, k=.12):
    d = None
    for a, b in zip(A, B): q = cone(P, a, b, *r); d = q if d is None else smin(d, q, k)
    return d
def mandibula(h):
    lo = V(-6, -14.6, 55.6); P = grid(lo, V(6, -5.2, 65), h); s = np.linspace(-5.7, 5.7, 46); x, y, _ = arco(INF, s); u = np.abs(s) / 5.7
    al = np.c_[x, y + .05, np.full(46, 59.35)]; ba = np.c_[np.sign(s) * np.interp(u, [0, .2, .45, .75, 1], [0, 1.5, 2.9, 4.0, 4.6]), np.interp(u, [0, .2, .45, .75, 1], [-12.9, -12.4, -10.9, -8.8, -7.3]), np.interp(u, [0, .2, .45, .75, 1], [57.55, 57.6, 57.9, 58.3, 58.8])]
    F = suave(P, ba, al, (.40, .38), .2); F = smin(F, ball(P, (0, -13.1, 57.65), (.9, .40, .45)), .4)
    for sg in (-1, 1):
        q = np.linspace(0, 1, 11)[:, None]; A_ = V(sg * 4.55, -7.0, 58.9) * (1 - q) + V(sg * 3.7, -9.7, 59.4) * q; B_ = V(sg * 5.0, -6.9, 62.6) * (1 - q) + V(sg * 4.5, -9.0, 62.5) * q; B_[:, 2] -= .55 * np.sin(q[:, 0] * np.pi)
        r = suave(P, A_, B_, (.33, .24)); r = smin(r, cone(P, (sg * 5.0, -6.9, 62.4), (sg * 5.15, -6.75, 63.4), .26, .24), .2); r = smin(r, ball(P, (sg * 5.15, -6.75, 63.55), (.55, .32, .28)), .15); r = smin(r, cone(P, (sg * 4.5, -9.0, 62.3), (sg * 4.6, -8.9, 63.7), .26, .13), .2); F = smin(F, r, .35)
    return iso(F + noise3(F.shape, .25 / h, 3) * .012, lo, h)
def maxilar(h):
    lo = V(-3.9, -14.9, 60.2); P = grid(lo, V(3.9, -7.8, 65), h); s = np.linspace(-5.6, 5.6, 30); x, y, _ = arco(SUP, s); al = np.c_[x, y + .05, np.full(30, 61.5)]; su = np.c_[x * .90, y + .45, 63.0 + .0 * x]
    F = suave(P, al, su, (.44, .42)); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; dom = 63.05 - .28 * (X / 1.9) ** 2 - .5 * ss(-Y, 12.2, 13.4); hoja = np.maximum(np.abs(Z - dom) - .13, np.maximum((X / 2.3) ** 2 + ((Y + 9.6) / 3.9) ** 2 - 1, Y + 8.6)); return iso(smin(F, hoja, .2), lo, h)
def lengua(h):
    lo = V(-2.7, -13.9, 55.6); P = grid(lo, V(2.7, -5.8, 63), h); S = P.copy(); S[..., 0] *= .52; X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    F = cadena(S, [(0, -13.0, 59.85), (0, -12.2, 60.15), (0, -10.8, 60.55), (0, -9.2, 60.40), (0, -7.9, 59.3), (0, -7.6, 57.9), (0, -8.2, 56.4)], [.36, .72, 1.05, 1.20, 1.08, .90, .50], 26, .05); F = smin(F, cone(S, (0, -11.7, 58.9), (0, -9.0, 58.6), .75, 1.05), .35)
    F += .20 * np.exp(-(X / .15) ** 2) * ss(Z, 59.9, 60.6) * ss(Y, -13.0, -12.0) + .035 * np.exp(-(X / .45) ** 2) * ss(Z, 60, 60.8); return iso(F + noise3(F.shape, .10 / h, 4) * .012, lo, h)


# ---------- cabeza por dentro (centímetros del entrevistador: ojos en z=78.5, orejas hasta 79.5, coronilla en 89.1)
CB = V(0, -4.9, 80.2); RB = V(5.25, 7.9, 6.75)
def cerebro(h):
    """Dos hemisferios con surco central; base plana por encima de las cejas y las orejas. Devuelve cerebro y funda de líquido."""
    lo = V(-6.7, -13.6, 78.6); P = grid(lo, V(6.7, 4., 88.6), h); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; A = P.copy(); A[..., 0] = np.abs(X); ax = A[..., 0]
    B = ball(A, (2.15, CB[1], CB[2]), (3.10, 7.8, 6.65)); base = 80.35 - Z - .035 * (Y + 5); lisa = -smin(-B, -base, .9); f0 = lisa.copy()
    g = np.stack(np.gradient(lisa, h), -1); g /= np.linalg.norm(g, axis=-1, keepdims=True) + 1e-6; pie = P - g * (lisa + .1)[..., None]; n0 = banda(lisa.shape, .36, h, 5)
    n = map_coordinates(n0, ((pie - lo) / h).reshape(-1, 3).T, order=1, mode='nearest').reshape(lisa.shape); su = np.exp(-(n / .24) ** 2); F = np.maximum(lisa + .50 * su - .05, .24 - ax * 1.0)      # la fisura entre hemisferios
    v, f = iso(F, lo, h); s = np.clip(np.maximum(samp(su, v, lo, h), 1 - ss(np.abs(v[:, 0]), .30, .62)), 0, 1)
    k = 2; Fl = smin(f0, ball(P, (0, CB[1], CB[2]), (3.9, 7.6, 6.5)), .8)[::k, ::k, ::k]; Fl = gaussian_filter(np.maximum(Fl, 80.1 - Z[::k, ::k, ::k]) - .40, 1.2); return (v, f, s), iso(Fl, lo, h * k)
def craneo(h):
    """Porcelana: bóveda abierta por delante (se ve su grosor como un marco), órbitas, pómulos y nariz."""
    lo = V(-7.3, -14.3, 71.5); P = grid(lo, V(7.3, 5.4, 89.2), h); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); X, Y, Z = A[..., 0], A[..., 1], A[..., 2]
    r = np.where(Z > 80.6, 7.65, 9.)[..., None]; q = (P - V(0, -4.75, 80.6)) / np.concatenate([np.full(r.shape, 6.48), np.full(r.shape, 9.4), r], -1); bo = (np.linalg.norm(q, axis=-1) - 1) * 6.48; F = np.maximum(np.abs(bo + .28) - .28, np.maximum(-(Y + 5.4), 79.2 - Z - .25 * (Y + 5.4)))
    o = np.array([(2.93 + 2.02 * math.cos(a) * 1.06, -12.55 + .30 * max(0, math.cos(a)) * 4.2 + .1 * math.sin(a), 78.45 + 1.95 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 21)]); d = None
    for a, b in zip(o[:-1], o[1:]): c = cone(A, a, b, .33, .33); d = c if d is None else smin(d, c, .05)
    for pts, rr in (([(4.9, -11.3, 79.2), (6.0, -8.6, 80.2), (6.55, -5.3, 80.7)], [.42, .40, .42]), ([(4.8, -11.2, 77.5), (5.6, -9.2, 76.7), (6.35, -6.0, 76.6), (6.5, -4.4, 77.2)], [.50, .36, .30, .32]), ([(4.6, -11.5, 77.2), (4.0, -12.0, 75.6), (3.1, -12.2, 73.6)], [.52, .55, .42]), ([(1.0, -13.3, 78.0), (1.45, -13.2, 75.8), (1.55, -13.1, 73.4)], [.30, .30, .36]), ([(6.5, -4.6, 80.4), (6.5, -4.4, 77.0)], [.42, .42]), ([(2.6, -12.9, 80.35), (1.0, -13.5, 79.9), (0, -13.6, 79.6)], [.36, .42, .40]), ([(.25, -13.6, 79.5), (.35, -14.0, 78.0), (.4, -14.4, 77.0)], [.40, .32, .22])): d = smin(d, cadena(A, pts, rr, 12, .05), .28)
    F = smin(F, d.astype(np.float32), .35); return iso(F + noise3(F.shape, .45 / h, 9) * .015, lo, h)


def silueta(luz, disco):
    """Mini silueta de perfil, la misma de todo el video."""
    pf = curve([(.10, .98), (-.22, .93), (-.42, .72), (-.47, .48), (-.50, .34), (-.66, .12), (-.53, .05), (-.55, -.06), (-.50, -.13), (-.53, -.22), (-.46, -.32), (-.44, -.44), (-.20, -.50), (-.12, -.62), (-.16, -.98), (.42, -.98), (.40, -.55), (.52, -.2), (.60, .25), (.62, .60), (.40, .90), (.10, .98)], 120)[:-1] * .72
    a = np.linspace(0, 2 * np.pi, 72)[:-1]; ob = []; ci = np.c_[np.cos(a), np.sin(a)]
    for nom, p, z, m in (('aro', ci * 1.07, -.02, plano('s0', (.42, .13, .08))), ('disco', ci, 0, plano('s1', disco)), ('perfil', pf, .02, plano('s2', (.20, .045, .04)))): ob.append(mesh('sil_' + nom, np.c_[p, np.full(len(p), z)], [tuple(range(len(p)))], m, False))
    for x, z, rx, rz in luz:
        for k, c, f, y in ((1.35, (.30, .12, .60), 1., .03), (1, (.62, .36, 1), 1.8, .04)): ob.append(mesh('sil_luz', np.c_[ci * [rx * k, rz * k] + [x, z], np.full(len(a), y)], [tuple(range(len(a)))], plano('s3', c, f), False))
    for o in ob:
        for q in ('diffuse', 'glossy', 'shadow', 'transmission'): setattr(o, 'visible_' + q, False)
    return ob
def pega(ob, lente, px=-.355, py=.405, tam=.062, f=2.2):
    c = bpy.context.scene.camera
    if not c: return
    alto = f * 36 / lente
    for o in ob: o.parent = c; o.matrix_parent_inverse.identity(); o.location = (px * alto * 9 / 16, py * alto, -f); o.scale = (max(1e-4, tam * alto),) * 3; o.rotation_euler = (0, 0, 0)


def construir():
    reset(**R); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 26; world((.62, .46, .20), .62); BG = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[0]; g = np.random.default_rng(4)
    h = Humano(genero=1, edad=1., rasgos=(1, 0, 0), peso=.25, tono=(.70, .42, .32), pelo=None, color_pelo=(.46, .44, .41), iris=(.085, .15, .20), ropa=VERDE, centro='head', escala=E); D = humano._datos(); v0 = h.v0; ij, ih = h.hue.index('jaw'), h.hue.index('head')
    for o, _ in h.partes:
        if o.name.startswith(('dientes', 'lengua', 'zapato', 'pantal')): o.hide_render = True
    # --- piel que una ola convierte en vidrio, desde la boca hacia arriba y hacia abajo
    piel, us = h.partes[0]; pv = v0[us]; boca = V(0, -.148, .711); lab = np.clip(D['m_labios'][us] * (1 - np.clip(D['m_boca'][us] * 2, 0, 1)), 0, 1)
    for n, a in (('labio', lab), ('dola', np.linalg.norm((pv - boca) * [1, .8, 1], axis=1) * 100), ('parp', np.clip(D['m_parpados'][us], 0, 1)), ('frente', 1.5 * ss(.640 - pv[:, 2], 0, .03) * (pv[:, 1] < .0) - .30 * ss(pv[:, 2], .80, .815))): piel.data.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32))
    m = piel.data.materials[0]; N, L, sal, an = salida(m); M = lambda *x: nodo_mat(N, L, *x); P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(at(N, 'pos0', 'Vector'), sp.inputs[0]); zz = M('ADD', M('SUBTRACT', sp.outputs[2], float(h.ojo[0][2])), M('MULTIPLY', M('POWER', sp.outputs[0], 2), 2.2)); on = M('POWER', M('ADD', .5, M('MULTIPLY', M('SINE', M('MULTIPLY', zz, 2 * np.pi / .0118)), .5)), 5)      # arrugas de la frente
    fr = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', zz, .044), 120), 0), 1), M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', .098, zz), 60), 0), 1)); b = N.new('ShaderNodeBump'); b.invert = True; b.inputs['Strength'].default_value = .75; b.inputs['Distance'].default_value = .0028 * E; L.new(M('MULTIPLY', on, fr), b.inputs['Height']); L.new(P_.inputs['Normal'].links[0].from_socket, b.inputs['Normal']); L.new(b.outputs[0], P_.inputs['Normal'])
    ola = M('SUBTRACT', val(N, 'OLA', -3), at(N, 'dola')); k = M('MINIMUM', M('MAXIMUM', M('MULTIPLY', ola, 1.3), 0), 1); x = mezcla(N, L, k, an, vidrio(N, L)); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (.80, .88, 1, 1); fil = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', M('SUBTRACT', ola, .4), .55), 2), -1)), M('MULTIPLY', .85, at(N, 'fuera'))); L.new(mezcla(N, L, fil, x, e.outputs[0]), sal.inputs[0]); m.cycles.emission_sampling = 'NONE'; OLA = N['OLA'].outputs[0]; piel.visible_shadow = False
    # --- la boca final tiene que ser la O de Vera: comisuras hacia dentro y labio de abajo más bajo
    ba = np.zeros_like(v0); ba[:, 2] = -.0100 * np.exp(-((v0[:, 2] - .702) / .012) ** 2 - (v0[:, 0] / .021) ** 2) * (v0[:, 1] < -.112); h.x['labio_baja'] = ba.astype(np.float32); co = np.zeros_like(v0)
    for sg in (-1, 1): co[:, 0] -= sg * .0036 * np.exp(-(np.linalg.norm((v0 - [sg * .025, -.130, .7115]) * [1, .7, .8], axis=1) / .015) ** 2)
    h.x['comisuras'] = co.astype(np.float32); la = np.exp(-((v0[:, 2] - .7115) / .0085) ** 2 - (v0[:, 0] / .028) ** 4) * (v0[:, 1] < -.122); ap = np.zeros_like(v0); ap[:, 1] = .005 * la; ap[:, 2] = -(v0[:, 2] - .7115) * .7 * la; h.x['apretar'] = ap.astype(np.float32)
    # --- chaleco verde botella con cuello en V sobre camisa crema
    for o, B in h.partes:
        if not o.name.startswith('camiseta'): continue
        p = B @ v0; dv = np.where(p[:, 1] < .0, .60 * (p[:, 2] - .560) - np.abs(p[:, 0]), -.3).astype(np.float32); o.data.attributes.new('dv', 'FLOAT', 'POINT').data.foreach_set('value', dv); o.modifiers['arrugas'].strength *= .45; m = o.data.materials[0]; N, L = m.node_tree.nodes, m.node_tree.links; P_ = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        r = N.new('ShaderNodeValToRGB'); L.new(nodo_mat(N, L, 'ADD', nodo_mat(N, L, 'MULTIPLY', at(N, 'dv'), 5), .5), r.inputs[0]); e = r.color_ramp.elements; c = lambda k: (*[x * k for x in VERDE], 1); u_ = lambda x: .5 + x * 5; e[0].position = u_(-.019); e[0].color = c(1); e[1].position = u_(.0015); e[1].color = (*CREMA, 1)
        for x, col in ((-.0165, c(.3)), (-.0145, c(1.9)), (-.010, c(1.9)), (-.0085, c(.8)), (-.007, c(1.9)), (-.0025, c(1.9)), (-.001, c(.3))): q = e.new(u_(x)); q.color = col
        L.new(r.outputs[0], P_.inputs['Base Color'])
    # --- cejas canosas y bigote; siguen a la piel
    fp = D['f_piel'].astype(int); pel = []; c = v0[fp].mean(1); cara = D['m_cara'].astype(float)[fp].mean(1); hz = h.cab[h.ic]
    for zc, o in h._zona_ceja:
        s = math.copysign(1, o[0]); u = (c[:, 0] - o[0]) * s / .021 - .12; z = c[:, 2] - (zc[2] + .0015 - .0045 * u * u + .002 * u); w = np.exp(-(z / .0045) ** 2) * (np.abs(u) < 1.3) * (c[:, 1] < o[1] + .012) * (cara > .2) * (c[:, 2] > o[2] + h.ro)
        r, n = h._muestrear(fp, w + 1e-12, 1500, g); q = (r[:, 0] - o[0]) * s / .021 - .12; d = np.c_[s * np.ones(len(r)), -.25 * np.ones(len(r)), .75 - .9 * np.clip(q, -1, 1)] + g.normal(0, .24, (len(r), 3)); d /= np.linalg.norm(d, axis=1)[:, None]; pel.append(h._hebra(r, n * .55, d, g.uniform(.005, .0095, len(r)), .00022, g))
    lz = v0[D['m_labios'] > .5]; zl = lz[:, 2].max(); w = (np.abs(c[:, 0]) < .034) * (c[:, 1] < lz[:, 1].min() + .030) * (c[:, 2] > zl + .0025) * (c[:, 2] < zl + .015); r, n = h._muestrear(fp, w + 1e-12, 3400, g); s = np.sign(r[:, 0]); d = np.c_[s * (.55 + 18 * np.abs(r[:, 0])), -.10 + 0 * s, -.20 - 11 * np.abs(r[:, 0])] + g.normal(0, .14, (len(r), 3)); d /= np.linalg.norm(d, axis=1)[:, None]; pel.append(h._hebra(r, n * .75, d, g.uniform(.007, .0115, len(r)), .00030, g))
    qv, qf = join(pel); raiz = cKDTree(pv).query(qv.reshape(-1, 15, 3)[:, :3].mean(1))[1]; tono = np.repeat(g.uniform(.30, 1.1, len(raiz)), 15)[:, None] * V(.40, .375, .34); mc = mat('canas', attr='Col', rough=.45, spec=.4); N, L, sal, an = salida(mc); L.new(mezcla(N, L, nodo_mat(N, L, 'MULTIPLY', val(N, 'FANT'), at(N, 'big')), an, N.new('ShaderNodeBsdfTransparent').outputs[0]), sal.inputs[0]); FANT = N['FANT'].outputs[0]; nb = 3400 * 15; big = np.r_[np.full(len(qv) - nb, 1.6), np.ones(nb)]; canas = mesh('canas', qv, qf, mc, attrs={'Col': tono, 'big': big}); canas.visible_shadow = False
    # --- gafas de carey, las mismas
    RL = .0236; yl = float(h.ojo[0][1] - h.ro - .0165); CL = [V(o[0], yl, o[2] - .0022) for o in h.ojo]; a = np.linspace(0, 2 * np.pi, 97); gaf = [tube(np.stack([c_[0] + (RL + .0016) * np.cos(a), np.full(97, yl), c_[2] + (RL + .0016) * np.sin(a)], 1), .0025, 14) for c_ in CL]; x0 = abs(CL[0][0]) - RL - .0014; zc = CL[0][2]; ox = np.abs(v0[D['m_orejas'] > .5][:, 0]).max()
    gaf.append(tube(curve([(-x0 - .0012, yl, zc + .0085), (-x0 * .45, yl - .0030, zc + .0125), (x0 * .45, yl - .0030, zc + .0125), (x0 + .0012, yl, zc + .0085)], 24), .0027, 14))
    for c_ in CL: s = np.sign(c_[0]); gaf.append(tube(curve([(c_[0] + s * (RL + .002), yl + .0005, zc + .006), (c_[0] + s * (RL + .008), yl + .002, zc + .0075), (s * (ox - .010), yl + .040, zc + .008), (s * (ox - .008), yl + .100, zc + .004), (s * (ox - .010), yl + .122, zc - .020)], 40), .0024, 12))
    car = mat('carey', (.1, .04, .01), rough=.10, coat=1); N, L = car.node_tree.nodes, car.node_tree.links; tc = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 10; no.inputs['Distortion'].default_value = 1.4; L.new(tc.outputs['Object'], no.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .42; e[0].color = (.016, .005, .002, 1); e[1].position = .66; e[1].color = (.46, .155, .018, 1); q = e.new(.53); q.color = (.12, .032, .006, 1); L.new(no.outputs[0], r.inputs[0]); L.new(r.outputs[0], next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    # --- piezas: (objeto, vértices en metros, hueso)
    piezas = []
    def pieza(n, vf, m, hue='head', mapa=True, attrs={}): v, f = vf; v = (T_(v) + [0, 0, .5 * (hue == 'jaw')] if mapa else np.asarray(v)) / 100; o = mesh(n, v, f, m, attrs=attrs); piezas.append((o, v, hue)); return o
    v, f = join(gaf); pieza('montura', (v * 100, f), car, 'head', False)
    por = lambda n, c: mat(n, c, var=(1.2, .06), bump=((26, .05, 'n'),), rough=.42, coat=.15, sss=.12, sssr=(.05, .04, .03), rim=((1, .93, .8), .12, 3)); q = .10 if not Q else .14; mp, mh = por('esmalte', (.90, .85, .72)), por('hueso', (.50, .38, .25)); mk = por('craneo', (.80, .70, .56)); mg = mat('goma', (.60, .070, .050), var=(3, .14), bump=((36, .30, 'v'), (11, .12, 'n')), rough=.30, coat=.55, sss=.14, sssr=(.08, .03, .02), rim=((1, .42, .32), .22, 2.6))
    pieza('di_a', dientes(SUP, True, 60.18), mp); pieza('di_b', dientes(INF, False, 60.42), mp, 'jaw'); pieza('mand', mandibula(q), mh, 'jaw'); pieza('maxi', maxilar(q), mh); pieza('hioides', tube(curve([(-2.0, -6.9, 56.5), (-1.5, -7.9, 56.0), (0, -8.7, 55.8), (1.5, -7.9, 56.0), (2.0, -6.9, 56.5)], 30), .22 + .10 * np.exp(-np.linspace(-2, 2, 30) ** 2), 12), mh)
    lv0, lf = lengua(q * .9); lv0 = lv0 / 100; lo_ = mesh('lengua1', lv0, lf, mg)
    P = grid(V(-2.4, -13.4, 55.6), V(2.4, -7.6, 59), .09); pieza('suelo', iso(cadena(P * np.float32([.27, 1, 1]), [(0, -12.7, 58.2), (0, -11.4, 58.1), (0, -9.8, 57.6), (0, -8.5, 56.4)], [.28, .42, .60, .45], 12), (-2.4, -13.4, 55.6), .09), mat('suelo', (.62, .30, .17), bump=((9, .2, 'n'),), rough=.4, coat=.3), 'jaw')
    # garganta melocotón: a la altura de la boca es opaca (el lila queda detrás y nunca asoma por ella); en el cuello, casi transparente
    eg = curve([(0, -6.7, 64.3), (0, -6.3, 62.4), (0, -6.0, 60), (0, -6.1, 58), (0, -6.6, 56), (0, -6.4, 53.5), (0, -5.8, 50)], 50); tv, tf = tube(eg, np.interp(np.linspace(0, 1, 50), [0, .3, .6, 1], [1.0, 1.05, .9, .75]), 30); eje = np.repeat(eg, 30, 0); tv = (tv - eje) * [1.35, .85, 1]; eje = eje + [0, -.2, 0]
    gm = mat('garganta', (.80, .30, .17), bump=((3, .15, 'n'),), rough=.35, coat=.4, rim=((1, .55, .35), .25, 2)); N, L, sal, an = salida(gm); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; L.new(mezcla(N, L, nodo_mat(N, L, 'MINIMUM', nodo_mat(N, L, 'ADD', at(N, 'opg'), nodo_mat(N, L, 'MULTIPLY', nodo_mat(N, L, 'POWER', lw.outputs['Facing'], 2), .6)), 1), N.new('ShaderNodeBsdfTransparent').outputs[0], an), sal.inputs[0]); gar = mesh('garganta', T_(tv + eje) / 100, tf, gm, attrs={'opg': .14 + .86 * ss(eje[:, 2], 57.2, 58.4)}); gar.visible_shadow = False
    P = grid(V(-2.2, -9.4, 59.6), V(2.2, -6, 63.6), .08); vel = np.minimum(cadena(P * np.float32([.35, 1, 1]), [(0, -8.9, 63.0), (0, -7.9, 62.8), (0, -7.3, 62.1)], [.20, .26, .20], 10), 9); vel = smin(vel, cadena(P, [(0, -7.4, 62.2), (0, -7.15, 61.5), (0, -7.1, 61.0)], [.30, .24, .20], 6), .15); pieza('velo', iso(vel, (-2.2, -9.4, 59.6), .08), mat('velo', (.62, .17, .12), rough=.3, coat=.5, rim=((1, .5, .4), .2, 2.5)))
    # --- cráneo, cerebro, líquido y columna
    (bv, bf, su), (fv, ff) = cerebro(.10 if not Q else .15); pieza('craneo', craneo(.13 if not Q else .18), mk, 'head', False).visible_shadow = False
    k = su[:, None]; pieza('cerebro', (bv, bf), mat('cerebro', attr='Col', var=(3, .07), bump=((40, .10, 'n'),), rough=.32, coat=.5, sss=.10, sssr=(.05, .03, .03), rim=((.70, .55, 1), .25, 3)), 'head', False, {'Col': V(.62, .34, .28) * (1 - k) + V(.13, .022, .035) * k})
    ml = liquido('lila'); fun = pieza('funda', (fv, ff), ml, 'head', False, {'a': np.zeros(len(fv)), 'b': np.zeros(len(fv))}); fun.visible_shadow = False; cc = curve(CANAL, 160); rc = np.interp(cc[:, 2], [52, 74, 78.5, 80.6], [.62, .72, 1.0, 1.9]); cv, cf = tube(cc, rc, 24); zz_ = np.repeat(cc[:, 2], 24); can = pieza('canal', (cv, cf), ml, 'head', False, {'a': np.zeros(len(cv)), 'b': np.zeros(len(cv))}); can.visible_shadow = False
    med = pieza('medula', tube(cc, rc * .42, 14), mat('medula', (.74, .54, .46), rough=.4, coat=.3), 'head', False); en = lambda z: V(0, np.interp(z, cc[::-1, 2], cc[::-1, 1]), z); ve = []       # vértebras abiertas por delante: el canal queda a la vista entre sus dos columnas
    for i, z in enumerate(np.arange(76.4, 55, -1.62)):
        c = en(z); lo = V(-3.4, -1.6, -1.1); P = grid(lo, V(3.4, 3.0, 1.0), .13); A = P.copy(); A[..., 0] = np.abs(A[..., 0]); F = ball(A, (1.55, -.1, 0), (.68, .80, .56)); F = smin(F, cone(A, (1.7, .1, 0), (2.65, .35, -.12), .36, .24), .25); F = smin(F, cadena(A, [(1.45, .4, 0), (.9, 1.2, -.05), (0, 1.6, -.1)], [.34, .30, .30], 8), .2); F = smin(F, cone(A, (0, 1.6, -.1), (0, 2.5, -.45), .28, .2), .2); v, f = iso(F, lo, .13); ve.append((v + c, f))
    pieza('vertebras', join(ve), mk, 'head', False)
    # gotas que caen: desde la coronilla resbalan por fuera del cerebro y siguen canal abajo
    iv, if_ = ico(2); NG = 90; ug = np.linspace(0, 1, NG, endpoint=False); lad = g.uniform(-1.25, 1.25, NG); fg_ = g.uniform(-1, 1, NG); tg = g.uniform(.10, .19, NG); got = mesh('gotas', np.zeros((NG * len(iv), 3)), (if_[None] + np.arange(NG)[:, None, None] * len(iv)).reshape(-1, 3), plano('gota', (.62, .34, 1), 2.1)); got.visible_shadow = False
    def ruta(s):
        th = np.radians(12 + 80 * np.minimum(s / .5, 1)); q = CB + (RB + .30) * np.stack([np.sin(lad) * np.sin(th), -np.cos(lad) * np.sin(th), np.cos(th)], -1); z = 79.6 - 25 * np.clip((s - .5) / .5, 0, 1); c = np.stack([.62 * fg_, np.interp(z, cc[::-1, 2], cc[::-1, 1]) - .72, z], -1); k = ss(s, .47, .56)[:, None]; return q * (1 - k) + c * k
    # --- lágrimas y sala
    ag = mat('agua', (.85, .95, 1), rough=.03, coat=1, emit=lambda N, L, c: (.06, (.8, .95, 1))); lag = [(mesh('lag', *ico(4), ag), o) for o in h.ojo]; iv4 = ico(4)[0]
    pa = mat('pared', (.78, .50, .105), var=(.25, .05), bump=((22, .05, 'n'),), rough=.9, spec=.1); N, L, sal, an = salida(pa); M = lambda *x: nodo_mat(N, L, *x); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); d = M('SQRT', M('ADD', M('POWER', sp.outputs[0], 2), M('POWER', M('SUBTRACT', sp.outputs[2], 1.1), 2))); az = M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', val(N, 'AZ', -1), d), .55), 0), 1); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*AZUL, 1); L.new(M('ADD', .82, M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', d, 2.3), 2), -1)), .55)), e.inputs[1]); L.new(mezcla(N, L, az, an, e.outputs[0]), sal.inputs[0]); AZ = N['AZ'].outputs[0]; pa.cycles.emission_sampling = 'NONE'
    mesh('p1', [(-14, 7, -9), (14, 7, -9), (14, 7, 12), (-14, 7, 12)], [(0, 1, 2, 3)], pa, False); mesh('p2', [(-8, -14, -9), (-8, 14, -9), (-8, 14, 12), (-8, -14, 12)], [(0, 1, 2, 3)], mat('pared2', (.78, .50, .105), rough=.9, spec=.1), False)
    area((-4.6, -4.2, 3.4), (0, 0, 0), 2.4, 430, (1, .84, .60)); area((4.4, -2.8, 1.0), (0, 0, .2), 1.6, 120, (.80, .92, 1)); area((2.6, 3.6, 2.8), (0, 0, .2), 1.6, 260, (1, .90, .72)); area((0, -6.5, -.6), (0, 0, -.3), 2, 55, (1, .93, .85)); area((-5, -1, 5), (-2, 7, 1), 2.5, 420, (1, .80, .50)); area((3.5, -4, 4), (-8, 0, 0), 2.5, 520, (1, .82, .52)); area((0, -3.4, -.5), (0, -.6, -.3), .4, 14, (1, .9, .8))      # la misma luz del fotograma 0
    po = dust(60, (-3, -2.6, -2), (3, 3, 3), .012, (1, .86, .55), 1.6); sil = silueta([(.02, .42, .34, .24)], (.60, .76, .95))
    pone = lambda p, i: (p @ h.R[i].T + h.t[i] + h.des) * h.s; fij = np.clip((-.066 - lv0[:, 1]) / .03, 0, 1)

    def cuerpo(jaw, tie, ges, cab, mv=(0, 0, 0)): h.poner({**POSES['de_pie'], 'jaw': (jaw, 0, 0), 'head': (cab, 0, 0)}, ges, mirada=(0, -9, .5), mover=mv)
    GF = {'mouth-pursing': .30, 'labio_baja': 1., 'comisuras': 1.}; JF = 30.5
    # --- cámara final: la que pone los labios donde los tiene Vera en el fotograma 0 (ancho .244, alto .360, centro +.003 de la altura del cuadro)
    cuerpo(JF, 0, GF, -3); co_ = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co_); LB = co_.reshape(-1, 3)[lab > .5]
    def proy(cz, cy=-3.15): c = V(0, cy, -.33 + cz); d = V(0, 0, -.36 + cz) - c; d /= np.linalg.norm(d); up = V(0, -d[2], d[1]); r = LB - c; k = 50 / 36 / (r @ d); return r[:, 0] * k, (r @ up) * k
    CZ = CY = 0.
    for _ in range(12): x, y = proy(CZ, -3.15 + CY); CZ += ((y.max() + y.min()) / 2 - .003) * 1.5; CY += (np.ptp(y) - .360) * -4.
    x, y = proy(CZ, -3.15 + CY); print('BOCA FINAL ancho', round(np.ptp(x), 3), 'alto', round(np.ptp(y), 3), 'centro', round((y.max() + y.min()) / 2, 3), 'CZ', round(CZ, 3), 'CY', round(CY, 3))
    def acorta(q):
        for a in (660, 930):
            for i, n, k in ((a, 190, .42), (a + 190, 80, .22)): w = q[i * 15:(i + n) * 15].reshape(n, 15, 3); r = w[:, :3].mean(1, keepdims=True); q[i * 15:(i + n) * 15] = (r + (w - r) * k).reshape(-1, 3)
    vis = {}

    def mover(t, u, toma):
        ret = float(ss(t, .02, .34)); ab = float(.60 * ss(t, .12, .66) + .40 * ss(t, .85, 1.75)); gar_ = float(ss(t, .40, 1.40)); des = 1 - float(ss(t, .04, .20)); fin = float(ss(t, 1.95, 2.35)); tem = float(ss(t, 1.5, 1.8)) * (1 - fin)
        apr = .80 * float(ss(t, .10, .55)) * (1 - fin); ge = {k: v * float(ss(ab, .05, .9)) for k, v in GF.items()}; ge |= {'apretar': des, 'mouth-compression': .8 * des}
        for l in ('left', 'right'): ge |= {f'eye-{l}-closure': 1.15 * apr,f'eyebrows-{l}-inner-up': .75 * float(ss(t, .0, .5)) * (1 - .4 * fin), f'eyebrows-{l}-up': .5 * des + .4 * fin, f'nose-{l}-dilatation': .6 * ab, f'eye-{l}-opened-up': .5 * des + .4 * fin}
        cuerpo(JF * ab + .35 * tem * math.sin(t * 34), 0, ge, -3 * ab); co = np.empty(len(us) * 3, np.float32); piel.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        q = np.empty(len(h.pelo.data.vertices) * 3, np.float32); h.pelo.data.vertices.foreach_get('co', q); q = q.reshape(-1, 3); acorta(q); setv(h.pelo, q); setv(canas, (qv - hz) * E + np.repeat((co - (pv - hz) * E)[raiz], 15, 0)); FANT.default_value = .35 * float(ss(t, .25, .6)) + .45 * float(ss(t, 1.2, 1.9))
        for o, v, b in piezas: setv(o, pone(v, ij if b == 'jaw' else ih))
        # la lengua se retira primero; luego baja con la mandíbula
        p = lv0.copy(); y, z = p[:, 1].copy(), p[:, 2].copy(); fr = ss(-y, .072, .128); sue = (1 - ss(.576 - z, 0, .012)) * (.72 + .28 * ss(z, .580, .602)); r_ = ret * (1 - .75 * float(ss(t, 1.5, 2.3))); p[:, 1] += r_ * (.006 + .016 * fr) * sue; p[:, 2] += r_ * sue * -.004; p = T_(p * 100) / 100; setv(lo_, pone(p, ij) * fij[:, None] + pone(p, ih) * (1 - fij[:, None]))
        setv(gar, pone(T_(tv * [1 + .32 * gar_, 1 + .25 * gar_, 1] + eje) / 100, ih))
        # ola de cristal y fondo: mantequilla -> azul alrededor de la cabeza -> mantequilla
        OLA.default_value = -2 + 29 * float(ss(t, .06, .60)) ** 1.2; az = 7.5 * float(ss(t, .08, .50)) * (1 - float(ss(t, 1.25, 2.05))); AZ.default_value = -2.5 + az * 1.35; k = min(1, az / 7.5); BG.default_value = (.62 - .28 * k, .46 + .02 * k, .20 + .46 * k, 1)
        # el líquido baja: se vacía la coronilla y el frente corre canal abajo
        niv = 90.5 - 9.0 * float(ss(t, .38, 2.0)); lit = ss(niv - fv[:, 2], -.5, 1.3); on = .5 + .5 * np.sin(2 * np.pi * (fv[:, 2] / 2.6 + t * 2.2)); at_ = fun.data.attributes; at_['a'].data.foreach_set('value', (.16 + .95 * lit).astype(np.float32)); at_['b'].data.foreach_set('value', (.45 + lit * (.60 + .55 * on)).astype(np.float32))
        fc = 80 - 27 * float(ss(t, .30, .86)); lit = ss(zz_ - fc, -.2, 1.2); on = .5 + .5 * np.sin(2 * np.pi * (zz_ / 3.2 + t * 2.6)); pun = np.exp(-((zz_ - fc - .8) / .8) ** 2); at_ = can.data.attributes; at_['a'].data.foreach_set('value', (.10 + 2.6 * lit).astype(np.float32)); at_['b'].data.foreach_set('value', (.4 + lit * (.55 + .55 * on) + .8 * pun).astype(np.float32))
        s = (ug + t * .42) % 1; p = ruta(s); zf = p[:, 2]; r = tg * ss(s, 0, .06) * ss(1 - s, 0, .05) * np.where(s < .5, ss(niv + .5 - zf, 0, .8), ss(zf - fc, 0, 1.)) * float(ss(t, .36, .55)); setv(got, pone(((p[:, None] + iv[None] * r[:, None, None] * [1, 1, 1.9]).reshape(-1, 3)) / 100, ih)); hu = .5 + .5 * float(ss(t, .1, .8))
        for o, c in lag: setv(o, pone(c + np.array([0, -h.ro * .90, -h.ro * (.52 - .06 * hu)]) + iv4 * [h.ro * .60, .0022, .0004 + .0012 * hu], ih))
        # cámara: avance continuo y, al final, un tirón que la mete hasta la O de Vera
        A0, A1, B1 = V(0, -7.4, -.10), V(0, -6.35, -.12), V(0, -3.15 + CY, -.33 + CZ); m0, m1, mf = V(0, 0, -.06), V(0, 0, -.10), V(0, 0, -.36 + CZ)
        if toma == 't1': p = A0 + (A1 - A0) * u; mi = m0 + (m1 - m0) * u; fo = -p[1] - .80
        else: k = min(1, u / .985); k = .22 * k + .78 * k ** 3.2; p = A1 + (B1 - A1) * k; mi = m1 + (mf - m1) * k; fo = -p[1] - .80 - .15 * k
        vis[toma] = ('', p, mi, p, mi, fo, fo, 50, 4); pega(sil, 50, tam=.062 * (1 - float(ss(t, 1.0, 1.3)))); drift(po, t)
        for o in sil: o.hide_render = t > 1.3
    vis.update(t1=vista((0, -7.4, 0), (0, 0, 0), lente=50, f=4), t2=vista((0, -6.3, 0), (0, 0, 0), lente=50, f=4)); return mover, vis
