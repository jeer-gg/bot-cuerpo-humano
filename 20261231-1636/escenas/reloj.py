from lib import *
from humano import *
import humano


def torno(perfil, n=180):
    """Superficie de revolución alrededor de Y. perfil: (radio, y)."""
    p = np.asarray(perfil, float); a = np.arange(n) * 2 * np.pi / n; m = len(p)
    v = np.stack([p[:, 0, None] * np.sin(a), np.repeat(p[:, 1, None], n, 1), p[:, 0, None] * np.cos(a)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'); k = (j + 1) % n
    return v, np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4)


def construir():
    reset(**R); world((1, .80, .52), .42)
    C = V(0, 1.30, 1.62); RE = 1.62                      # centro y radio de la esfera
    # --- pared mantequilla con papel pintado de rayas anchas
    n = 700; x = np.linspace(-5, 5, n); ra = .5 + .5 * np.tanh(9 * np.sin(x * 2 * np.pi / .62)); fi = np.exp(-((np.abs(np.sin(x * np.pi / .62)) - 0) / .05) ** 2)
    col = V(.80, .50, .105) * (1 - ra[:, None]) + V(.86, .58, .16) * ra[:, None]; col = col * (1 - .22 * fi[:, None])
    v = np.concatenate([np.c_[x, 0 * x + 1.72, 0 * x - 7], np.c_[x, 0 * x + 1.72, 0 * x + 7]]); i = np.arange(n - 1)
    mesh('pared', v, np.stack([i, i + 1, i + 1 + n, i + n], -1), mat('pared', attr='Col', var=(1.2, .05), bump=((55, .12, 'n'),), rough=.85, spec=.2), False, {'Col': np.r_[col, col]})
    # --- marco de nogal torneado, con veta
    pr = curve([(RE - .02, -.06), (RE + .02, -.17), (RE + .10, -.25), (RE + .20, -.24), (RE + .27, -.15), (RE + .29, .02), (RE + .30, .40)], 40); v, f = torno(pr, 720)
    an = np.arctan2(v[:, 0], v[:, 2]); r = np.hypot(v[:, 0], v[:, 2]); g_ = np.sin(r * 95 + 2.2 * np.sin(an * 3 + 1) + 1.3 * np.sin(an * 7) + .5 * np.sin(an * 23)) * .5 + .5; g2 = np.sin(r * 260 + 5 * np.sin(an * 5)) * .5 + .5
    k = (.65 * g_ + .35 * g2)[:, None]; tr = (np.abs((an / (2 * np.pi) * 8) % 1 - .5) > .4965)[:, None]
    mesh('marco', v + C, f, mat('marco', attr='Col', rough=.32, coat=.55), attrs={'Col': (V(.055, .017, .006) * (1 - k) + V(.24, .085, .028) * k) * (1 - .6 * tr)})
    laton = mat('laton', (.62, .36, .10), rough=.22, coat=.5); laton.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .85
    v, f = torno([(RE - .075, -.03), (RE - .06, -.10), (RE - .02, -.115), (RE + .02, -.09)]); mesh('aro', v + C, f, laton)
    # --- esfera crema, algo abombada
    v, f = torno([(rr, -.03 + .012 * (rr / RE) ** 2) for rr in np.linspace(.001, RE, 30)]); mesh('esfera', v + C, f, mat('esfera', (.80, .70, .50), var=(2, .04), bump=((160, .05, 'n'),), rough=.5, coat=.25))
    # --- esfera de 60 segundos: 12 marcas grandes (cada cinco) y una fina por segundo, con un anillo que las une
    q = []
    for k in range(60):
        a = k * np.pi / 30; gr = k % 5 == 0; w, r0, r1 = (.040, 1.13, 1.46) if gr else (.011, 1.34, 1.46); d, l = V(np.sin(a), 0, np.cos(a)), V(np.cos(a), 0, -np.sin(a))
        b = [d * r0 - l * w, d * r0 + l * w, d * r1 + l * w, d * r1 - l * w]; q.append((np.array([p + [0, -.075, 0] for p in b] + [p + [0, -.03, 0] for p in b]), [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]))
    v, f = join(q); mesh('marcas', v + C, f, mat('marcas', (.045, .022, .016), rough=.4, coat=.3), False)
    v, f = torno([(1.485, -.045), (1.485, -.052), (1.497, -.052), (1.497, -.045)]); mesh('anillo', v + C, f, mat('ani', (.06, .03, .02)))
    # --- cuña lila: un sector que crece; cada segundo con un tono algo distinto para poder contarlos
    NA, NR = 196, 12; rr = np.linspace(.0, 1.47, NR); tt = np.linspace(0, 1, NA); J, I = np.meshgrid(np.arange(NR - 1), np.arange(NA - 1), indexing='ij')
    fc = np.stack([J * NA + I, J * NA + I + 1, (J + 1) * NA + I + 1, (J + 1) * NA + I], -1).reshape(-1, 4); s_ = np.tile(tt * 6.5, NR); R_ = np.repeat(rr / 1.47, NA)
    c = np.where((s_.astype(int) % 2 == 0)[:, None], V(.29, .075, .66), V(.40, .14, .80)) * (.72 + .45 * R_[:, None] ** 2)
    def luz_c(N, L, co):
        a = N.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; return .80, a.outputs['Color']
    cun = mesh('cuna', np.zeros((NA * NR, 3)), fc, mat('cuna', attr='Col', rough=.25, coat=.5, emit=luz_c), attrs={'Col': c})
    def pon_cuna(a):
        an = np.tile(tt * 6.5 * np.pi / 30, NR); an = np.minimum(an, a); r = np.repeat(rr, NA); setv(cun, np.stack([r * np.sin(an), np.full(len(r), -.058), r * np.cos(an)], -1) + C)
    # --- rótulo grande junto a la cuña
    tx = bpy.data.curves.new('rotulo', 'FONT'); tx.body = '6,5 s'; tx.size = .76; tx.align_x = 'CENTER'; tx.align_y = 'CENTER'; tx.extrude = .02; tx.bevel_depth = .006; tx.offset = .012
    tx.materials.append(mat('rotulo', (.075, .010, .24), rough=.4, coat=.3)); rot = bpy.data.objects.new('rotulo', tx); bpy.context.scene.collection.objects.link(rot); rot.rotation_euler = (math.pi / 2, 0, 0); rot.location = C + V(.20, -.10, -.45)
    # --- UNA aguja burdeos: nace en el centro exacto, sin cola
    L_ = 1.40; z = np.linspace(0, L_, 40); w = np.interp(z, [0, .15, 1.05, 1.12, L_], [.050, .062, .034, .075, .002]); w = np.where((z > 1.05) & (z < 1.4), np.interp(z, [1.05, 1.12, L_], [.034, .080, .002]), w)
    per = np.stack([np.stack([x * w, np.full(40, y), z], -1) for x, y in ((-1, -.10), (0, -.135), (1, -.10), (0, -.09))], 1); ag = per.reshape(-1, 3); i, j = np.meshgrid(np.arange(39), np.arange(4), indexing='ij'); k = (j + 1) % 4
    aguja = mesh('aguja', ag, np.stack([i * 4 + j, i * 4 + k, (i + 1) * 4 + k, (i + 1) * 4 + j], -1).reshape(-1, 4), mat('aguja', (.20, .008, .028), rough=.22, coat=.9), False); aguja.location = C
    v, f = torno([(.001, -.20), (.05, -.195), (.095, -.17), (.11, -.13), (.11, -.05)], 60); mesh('eje', v + C, f, laton)
    # --- Vera
    E = 11.; h = Humano(genero=0, edad=.32, rasgos=(.55, .25, .2), tono='trigueno', pelo='recogido', color_pelo=(.040, .018, .009), ropa=(.17, .010, .028), centro='head', escala=E)
    v0 = h.v0; bul = np.zeros_like(v0); ap = np.zeros_like(v0)          # aguanta el bostezo: mejillas de globo y labios en una línea
    for s in (-1, 1):
        w = np.exp(-(np.linalg.norm((v0 - [s * .045, -.122, .609]) * [1, .75, .92], axis=1) / .0205) ** 2); bul += w[:, None] * [s * .0135, -.0190, .0020]
    dz = v0[:, 2] - .603; pl = (1 - ss(np.abs(dz), .010, np.where(dz > 0, .021, .026))) * (1 - ss(np.abs(v0[:, 0]), .024, .036)) * (v0[:, 1] < -.105); ap[:, 2] = -dz * .66 * pl; ap[:, 1] = .0070 * pl * np.exp(-(dz / .012) ** 2)
    par = np.zeros_like(v0)                                             # párpados que se apartan del iris: ojos como platos
    for o_ in h.ojo:
        d_ = v0 - o_; w = np.exp(-((d_[:, 0] / .017) ** 2 + (d_[:, 2] / .012) ** 2) ** 1.5) * (v0[:, 1] < o_[1]); w[np.unique(humano._datos()['f_ojo_i']).astype(int)] = 0; w[np.unique(humano._datos()['f_ojo_d']).astype(int)] = 0; par[:, 2] += w * d_[:, 2] * .55; par[:, 1] += w * .0012
    h.x['platos'] = par.astype(np.float32); h.x['mofletes'] = bul.astype(np.float32); h.x['apretar'] = ap.astype(np.float32)
    for q_, _ in h.partes:
        if q_.name.startswith(('dientes', 'lengua')): q_.hide_render = True
    h.poner(POSES['de_pie']); o0 = h.punto('ojo'); o0 = V(0, o0[1], o0[2]); OJ = V(0, -1.0, -1.93); des = (OJ - o0) / E
    pe = bolas('perlas', [(0, 0, 0, .085)], mat('perla', (.80, .74, .68), rough=.16, coat=1, rim=((1, .85, .8), .3, 2.5)), 4); pe2 = inst(pe.data, (0, 0, 0))
    # --- sol de las 4 de la tarde a través de la persiana (listones fuera de cuadro)
    d = V(.62, .92, -.62); d /= np.linalg.norm(d); so = bpy.data.lights.new('sol', 'SUN'); so.energy = 3.6; so.angle = .035; so.color = (1, .80, .50); o = bpy.data.objects.new('sol', so); bpy.context.scene.collection.objects.link(o); look(o, -d * 10, (0, 0, 0))
    u = np.cross(d, [0, 0, 1]); u /= np.linalg.norm(u); w_ = np.cross(u, d); u, w_ = u * math.cos(.30) + w_ * math.sin(.30), w_ * math.cos(.30) - u * math.sin(.30); c0 = C - d * 6.2; q = []
    for k in range(-14, 15):
        b = c0 + w_ * k * .56; q.append((np.array([b - u * 5 - w_ * .115, b + u * 5 - w_ * .115, b + u * 5 + w_ * .115, b - u * 5 + w_ * .115]), [(0, 1, 2, 3)]))
    v, f = join(q); pers = mesh('persiana', v, f, mat('pers', (.5, .4, .2)), False); pers.visible_camera = False; pers.visible_glossy = False; pers.visible_diffuse = False
    # la sombra de la persiana cae en la pared y el reloj, no en la cara: Vera tiene su propio sol, sin listones
    vera = [q_ for q_, _ in h.partes] + h.ojos + [h.pelo, pe, pe2]; o2 = o.copy(); o2.data = so.copy(); o2.data.energy = 1.0; o2.data.angle = .25; o2.data.use_shadow = False; o2.data.specular_factor = 0; o2.visible_glossy = False; bpy.context.scene.collection.objects.link(o2)
    def grupo(n, obs, estado):
        c_ = bpy.data.collections.new(n)
        for q_ in obs: c_.objects.link(q_)
        for q_ in c_.collection_objects: q_.light_linking.link_state = estado
        return c_
    o.light_linking.receiver_collection = grupo('sin_vera', vera, 'EXCLUDE'); o2.light_linking.receiver_collection = grupo('vera', vera, 'INCLUDE'); o2.light_linking.blocker_collection = grupo('sin_pers', [pers], 'EXCLUDE')
    area((-3.4, -5.5, 1.5), (0, 0, -.6), 3, 190, (1, .86, .66)); area((3.8, -3.0, -.5), (0, -.5, -1.6), 2, 90, (1, .72, .62)); area((0, -4.5, -3.6), (0, -1, -1.9), 1.5, 26, (1, .82, .6))
    D = dust(70, (-1.8, .1, -2.6), (1.8, .95, 3.2), .010, (1, .82, .45), 1.6)

    salto = .355
    def segundos(t):
        """Segundo a segundo: quieta, tirón corto con un pelín de rebote; el último es medio salto y se queda en 6,5."""
        n = t / salto + .02; k = math.floor(n); f = n - k; e = ss(f, 0, .42); e = e + .10 * math.sin(min(1, f / .62) * math.pi) * e * (f < .62) if k < 6 else e
        return float(min(6.5, k + e)) if k < 6 else 6 + .5 * float(e) if k == 6 else 6.5

    def mover(t, u, toma):
        s = segundos(t); a = s * np.pi / 30; pon_cuna(a); e = ss(t, 2.02, 2.24); rot.scale = (max(.001, e * (1 + .18 * math.sin(e * math.pi))),) * 3; rot.hide_render = bool(e < .01)
        aguja.rotation_euler = (0, a, 0); k = s / 6.5; inf = (.35 + .65 * k) * (1 + .05 * math.sin(t * 25) * k); ti = math.exp(-((t / salto + .02) % 1) * 5)
        m = V(.5 * math.sin(a), -7.0, OJ[2] + 3.45)          # los dos ojos arriba, al reloj, toda la toma
        ab = -.05 + 1.0 * k; g = {'platos': 1.1 * k, 'mofletes': 1.08 * inf, 'apretar': 1., 'eye-left-closure': .10 - .52 * k, 'eye-right-closure': .10 - .52 * k, 'eye-left-opened-up': ab, 'eye-right-opened-up': ab, 'eyebrows-left-up': .1 + .9 * k, 'eyebrows-right-up': .1 + .9 * k, 'eyebrows-left-inner-up': .3 + .7 * k, 'eyebrows-right-inner-up': .3 + .7 * k, 'mouth-depression': .30 + .25 * k, 'mouth-compression': .35}
        h.poner({**POSES['de_pie'], 'head': (-3 - 2 * k, .5 * k * math.sin(t * 33), .5 * k * math.sin(t * 29))}, g, mirada=tuple(m), mover=tuple(des + [0, 0, .0022 * k + .0016 * ti]))
        for q, l in ((pe, 'L'), (pe2, 'R')): p = h.punto('oreja.' + l); q.location = (p[0] * 1.02, p[1] - .10, p[2] - .30)
        drift(D, t, (.05, 0, -.05))
    return mover, {'t1': vista((0, -9.7, .05), (0, 0, .05), (0, -9.05, .02), (0, 0, .02), foco=(0, .6, 1), lente=50, f=5)}
