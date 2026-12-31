from lib import *
from mathutils import Matrix, Euler, Vector
OLIVA = (.105, .118, .022); LATON = (.62, .37, .09); CREMA = (.80, .70, .48); MANTEQUILLA = (1.0, .67, .15)
W, H = 1.50, .78                # ancho y alto de un cajón
XP, ZS = 2.75, -3.3             # medio pasillo y suelo
LC = 3.5                        # largo del cajón del centro
un = lambda v: np.asarray(v, float) / np.linalg.norm(v)


class Pieza:
    """Malla con varios materiales: 0 pintura oliva, 1 latón, 2 cartulina, 3 hueco oscuro, 4 chapa clara de dentro."""
    def __init__(s): s.v, s.f, s.m, s.s, s.n = [], [], [], [], 0
    def suma(s, v, f, m, liso=False): v = np.asarray(v, float); f = np.asarray(f); s.v.append(v); s.f.append(f + s.n); s.m.append(np.full(len(f), m)); s.s.append(np.full(len(f), liso)); s.n += len(v)
    def caja(s, c, b, m): v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * b + c; s.suma(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
    def placa(s, c, w, h, d, b, m):
        """Chapa con canto biselado, de cara a -Y."""
        x, y, z = c; q = lambda w, h, y: [(x - w, y, z - h), (x + w, y, z - h), (x + w, y, z + h), (x - w, y, z + h)]; v = q(w, h, y) + q(w, h, y - d * .55) + q(w - b, h - b, y - d); f = [(8, 9, 10, 11)] + [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for k in (0, 4) for i in range(4)]; s.suma(v, f, m)
    def frente(s, x, z, carta=True, w=W, h=H, y=0.):
        s.placa((x, y, z), w / 2 - .022, h / 2 - .022, .05, .022, 0); s.placa((x, y - .048, z), w / 2 - .085, h / 2 - .085, .018, .012, 0)
        zt = z + .125; a = .30 if carta else .56; b = .085 if carta else .150; yy = y - .066
        for sx in (-1, 1): s.caja((x + sx * a, yy - .012, zt), (.016, .014, b + .016), 1)
        for sz in (-1, 1): s.caja((x, yy - .012, zt + sz * b), (a + .016, .014, .016), 1)
        s.caja((x, yy - .004, zt), (a, .004, b), 2); zm = z - .175; t = np.linspace(0, np.pi, 11 if not carta else 7); L = .20 if carta else .26   # tirador de media luna
        v, f = tube(np.c_[x + L * np.cos(t), yy - .015 - .115 * np.sin(t) ** .7, np.full(len(t), zm)], .024 if carta else .032, 6 if carta else 10); s.suma(v, f, 1, True)
        for sx in (-1, 1): s.caja((x + sx * L, yy - .008, zm), (.045, .010, .045), 1)
    def cuerpo(s, w, h, L, y=0., m=4):
        """Caja abierta por arriba que sale recta por sus guías."""
        a, zb, zt = w / 2 - .09, -h / 2 + .08, h / 2 - .14
        for sx in (-1, 1): s.caja((sx * a, y + L / 2, (zb + zt) / 2), (.022, L / 2, (zt - zb) / 2), m); s.caja((sx * a, y + L / 2, zt), (.034, L / 2, .016), 0)
        s.caja((0, y + L / 2, zb), (a, L / 2, .018), m); s.caja((0, y + L - .02, (zb + zt) / 2), (a, .022, (zt - zb) / 2), m)
    def obj(s, nombre, mats):
        o = mesh(nombre, np.concatenate(s.v), np.concatenate([np.c_[f, f[:, -1:]] if f.shape[1] == 3 else f for f in s.f]), None, False); o.data.polygons.foreach_set('material_index', np.concatenate(s.m).astype(np.int32)); o.data.polygons.foreach_set('use_smooth', np.concatenate(s.s).astype(bool))
        for m in mats: o.data.materials.append(m)
        o.data.update(); return o


def rotulo(txt, ancho, alto, m):
    c = bpy.data.curves.new('r', 'FONT'); c.body = txt; c.extrude = .02; c.offset = .014; c.size = 1; c.space_character = 1.06; o = bpy.data.objects.new('r', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); a, b = v.min(0), v.max(0); k = min(ancho / (b[0] - a[0]), alto / (b[1] - a[1])); p = (v - (a + b) / 2) * k; print('rotulo', (b - a) * k); me.vertices.foreach_set('co', np.c_[p[:, 0], -p[:, 2] * .35, p[:, 1]].astype(np.float32).ravel()); me.materials.clear(); me.materials.append(m); me.update(); q = bpy.data.objects.new('rotulo', me); bpy.context.scene.collection.objects.link(q); return q


def construir():
    reset(**R); sc = bpy.context.scene; world((.80, .66, .38), .95); g = np.random.default_rng(8); fg = (MANTEQUILLA, 15, 58)
    met = lambda m: (setattr(next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'], 'default_value', 1), m)[1]
    MA = [mat('pintura', OLIVA, var=(1.3, .16), bump=((38, .05, 'n'),), rough=.33, coat=.35, fog=fg), met(mat('laton', LATON, rough=.24, fog=fg)), mat('carta', CREMA, rough=.8, fog=fg), mat('hueco', (.010, .011, .004), rough=.9, fog=fg), mat('chapa', (.21, .22, .075), rough=.38, coat=.2, fog=fg)]
    # ===== paredes de archivadores: un módulo de 4 x 6 cajones, repetido hasta perderse
    nx, nz = 4, 6; P = Pieza(); P.caja((0, .10, 0), (nx * W / 2, .08, nz * H / 2), 3)
    for i in range(nx):
        for k in range(nz): P.frente((i - (nx - 1) / 2) * W, (k - (nz - 1) / 2) * H)
    for i in range(nx + 1): P.caja(((i - nx / 2) * W, -.012, 0), (.014, .05, nz * H / 2), 0)
    mod = P.obj('modulo', MA); mod.location = (0, 0, -999); MW, MH = nx * W, nz * H
    for s in (-1, 1):
        for i in range(17):
            for k in range(5 if i > 3 else 4): inst(mod.data, (s * XP, -21 + MW * i, ZS + MH * (k + .5)), (0, 0, -s * math.pi / 2))
    # escaleras de biblioteca, para que se sientan altos como edificios
    for s, y in ((-1, -9.4), (1, 6.5), (-1, 17)):
        q = []
        for d in (-.33, .33): q.append(tube([(s * (XP - .95), y + d, ZS), (s * (XP - .14), y + d, ZS + 9.6)], .035, 8))
        for k in range(24): f_ = (k + .7) / 25; x = s * (XP - .95 + .81 * f_); q.append(tube([(x, y - .33, ZS + 9.6 * f_), (x, y + .33, ZS + 9.6 * f_)], .024, 6))
        mesh('escalera', *join(q), MA[1])
    # suelo de linóleo con una franja central y el resplandor amarillo del fondo
    su = mat('suelo', (.085, .080, .018), var=(.8, .2), rough=.16, coat=.6, fog=fg); mesh('suelo', [(-XP, -30, ZS), (XP, -30, ZS), (XP, 95, ZS), (-XP, 95, ZS)], [(0, 1, 2, 3)], su, False)
    for s in (-1, 1): mesh('raya', [(s * 1.35 - .05, -30, ZS + .004), (s * 1.35 + .05, -30, ZS + .004), (s * 1.35 + .05, 95, ZS + .004), (s * 1.35 - .05, 95, ZS + .004)], [(0, 1, 2, 3)], MA[1], False)
    mesh('final', [(-30, 90, -30), (30, 90, -30), (30, 90, 60), (-30, 90, 60)], [(0, 1, 2, 3)], mat('final', (0, 0, 0), rough=1, spec=0, emit=lambda N, L, c: (1.0, MANTEQUILLA)), False); mesh('techo', [(-XP - 1, -30, 24), (XP + 1, -30, 24), (XP + 1, 95, 24), (-XP - 1, 95, 24)], [(0, 1, 2, 3)], mat('techo', (.4, .3, .1), fog=fg, emit=lambda N, L, c: (.5, MANTEQUILLA)), False)
    # ===== el mueble del centro: columna baja; el cajón de arriba es EL cajón
    WC, HC = 1.62, .92; zf = -HC / 2; P = Pieza(); prof = LC + .25
    for s in (-1, 1): P.caja((s * (WC / 2 + .05), prof / 2, (HC / 2 + ZS) / 2), (.05, prof / 2 + .02, (HC / 2 - ZS) / 2 + .02), 0)
    P.caja((0, prof / 2, HC / 2 + .05), (WC / 2 + .13, prof / 2 + .06, .05), 0); P.caja((0, prof, 0), (WC / 2, .03, HC / 2), 3); P.caja((0, prof / 2, zf - .02), (WC / 2, prof / 2, .02), 3); P.caja((0, prof / 2 + .05, (zf + ZS) / 2 - .02), (WC / 2, prof / 2, (zf - ZS) / 2 - .02), 3)
    for s in (-1, 1): P.caja((s * (WC / 2 + .13), -.03, HC / 2 + .05), (.012, .012, .055), 1)
    hz = (zf - ZS) / 3
    for k in range(3): P.frente(0, zf - hz * (k + .5), w=WC, h=hz, y=.02)
    P.obj('mueble', MA)
    CJ = bpy.data.objects.new('CJ', None); sc.collection.objects.link(CJ); P = Pieza(); P.frente(0, 0, carta=False, w=WC, h=HC); P.cuerpo(WC, HC, LC); caj = P.obj('cajon', MA); caj.parent = CJ
    LU = mat('carta_luz', (.86, .74, .50), rough=.8, emit=lambda N, L, c: (.34, (1, .80, .46))); o = mesh('carta', [(-.555, -.077, -.02), (.555, -.077, -.02), (.555, -.077, .27), (-.555, -.077, .27)], [(0, 1, 2, 3)], LU, False); o.parent = CJ
    ro = rotulo('¿POR QUÉ?', 1.00, .215, mat('tinta', (.045, .018, .012), rough=.6)); ro.parent = CJ; ro.location = (0, -.081, .125)
    # guías: el tramo intermedio sale a la mitad de velocidad y nunca suelta el cajón
    P = Pieza()
    for s in (-1, 1): P.caja((s * (WC / 2 - .035), LC * .36, -.02), (.018, LC * .36, .045), 1)
    gui = P.obj('guias', MA)
    # ===== una sola carpeta, abierta como un libro y vacía
    n, m = 30, 24; a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m), indexing='ij'); x = a * .62; z = .012 + .27 * np.abs(a) ** 1.25 + .16 * b; y = 1.02 + b * 1.15; tab = (np.abs(a - .55) < .30); y = y + np.where(b > .98, .10 * ss(.30 - np.abs(a - .55), 0, .05), 0); i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    cc = V(.50, .235, .028) * np.ones((n, m, 1)); cc = cc * (1 - .45 * np.exp(-(a / .028) ** 2))[..., None] * (1 - .16 * np.exp(-((np.abs(a) - .10) / .012) ** 2))[..., None]; bor = np.minimum(np.minimum(b, 1 - b) * 1.0, (1 - np.abs(a)) * .6); cc = cc * (1 - .30 * (1 - ss(bor, .0, .035)))[..., None]
    ca = mesh('carpeta', np.stack([x, y, z + zf + .105], -1).reshape(-1, 3), np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], -1).reshape(-1, 4), mat('manila', attr='Col', bump=((60, .10, 'n'),), rough=.8, spec=.15), attrs={'Col': cc.reshape(-1, 3)}); k = ca.modifiers.new('g', 'SOLIDIFY'); k.thickness = .012; ca.parent = CJ
    # ===== cajones de los lados que se abren y se cierran al pasar
    P = Pieza(); P.frente(0, 0); P.cuerpo(W, H, 1.5); mv = P.obj('mv', MA); mv.location = (0, 0, -999); AB = []
    for s, col, fil, t0 in ((-1, 9, 5, -.12), (1, 10, 6, -.10), (1, 9, 3, -.06), (-1, 11, 7, -.05), (1, 12, 4, -.02), (-1, 10, 3, .00), (-1, 12, 5, .05), (1, 13, 7, .05), (1, 11, 5, .08), (-1, 13, 3, .10), (-1, 13, 8, .13), (1, 14, 5, .14), (1, 13, 3, .18), (-1, 15, 6, .17), (-1, 14, 4, .20), (1, 15, 8, .20), (-1, 17, 7, .25), (1, 17, 6, .27), (-1, 16, 3, .28), (1, 18, 4, .30), (-1, 18, 5, .32)):
        y = -24 + W * (col + .5); z = ZS + H * (fil + .5); AB.append((inst(mv.data, (s * XP, y, z), (0, 0, -s * math.pi / 2)), s, t0))
    # ===== la polilla lila: cuatro alas, cuerpo peludo y antenas
    def ala(pts):
        c = curve(pts, 60); r = np.linspace(0, 1, 12); v = (r[:, None, None] * c[None]).reshape(-1, 2); i, j = np.meshgrid(np.arange(11), np.arange(59), indexing='ij'); rr = np.repeat(r, 60); an = np.tile(np.linspace(0, 1, 60), 12); q = V(.25, .040, .60) * np.ones((len(v), 1)); q = q * (.75 + .5 * (.5 + .5 * np.sin(an * 62)))[:, None]; q = q * (1 - .60 * np.exp(-((rr - .80) / .05) ** 2))[:, None] + V(.75, .55, 1.0) * np.exp(-((rr - .92) / .06) ** 2)[:, None] * .7; e = np.exp(-(((rr - .60) / .11) ** 2 + ((an - .45) / .055) ** 2))[:, None]; q = q * (1 - e) + V(1.0, .88, 1.0) * e; return v, np.stack([i * 60 + j, (i + 1) * 60 + j, (i + 1) * 60 + j + 1, i * 60 + j + 1], -1).reshape(-1, 4), q
    a1 = ala([(.02, .03), (.22, .22), (.55, .40), (.80, .43), (.80, .28), (.66, .08), (.42, -.05), (.20, -.07), (.02, -.03)]); a2 = ala([(.02, -.02), (.26, -.05), (.52, -.10), (.60, -.26), (.48, -.44), (.28, -.46), (.12, -.30), (.02, -.10)]); am = mat('alas', attr='Col', rough=.7, emit=lambda N, L, c: (.50, (lambda q: (setattr(q, 'attribute_name', 'Col'), q.outputs['Color'])[1])(N.new('ShaderNodeAttribute')))); AL = []
    for v, f, q in (a1, a2):
        for s in (-1, 1): AL.append((mesh('ala', np.c_[v, 0 * v[:, 0]], f, am, attrs={'Col': q}), v, s))
    iv, if_ = ico(4); r_ = 1 + .10 * np.sin(iv @ V(31, 17, 23)) * np.sin(iv @ V(-19, 37, 11)); cu = mat('cuerpo', (.55, .38, .82), rough=.9, bump=((60, .8, 'n'),), emit=lambda N, L, c: (.45, (.62, .42, 1))); BP = [(iv * r_[:, None] * V(.058, .17, .058) + V(0, -.10, 0)), (iv * r_[:, None] * V(.072, .095, .072) + V(0, .07, .01)), iv * V(.045, .042, .045) + V(0, .185, .012)]; v, f = join([(q, if_) for q in BP] + [tube(curve([(s * .02, .21, .03), (s * .08, .32, .06), (s * .17, .39, .07)], 10), np.linspace(.010, .004, 10), 6) for s in (-1, 1)] if False else [(q, if_) for q in BP]); cp = mesh('cuerpo', v, f, cu); bv = v
    av, af = join([tube(curve([(s * .02, .21, .03), (s * .08, .32, .06), (s * .17, .39, .07)], 10), np.linspace(.013, .005, 10), 6) for s in (-1, 1)]); an_ = mesh('antenas', av, af, cu); PM = [o for o, _, _ in AL] + [cp, an_]
    NE = 34; es = np.c_[g.uniform(0, 1, NE), g.normal(0, 1, (NE, 3))]; ev, ef = ico(1); est = mesh('estela', np.zeros((NE * len(ev), 3)), (ef[None] + np.arange(NE)[:, None, None] * len(ev)).reshape(-1, 3), mat('polvillo', (.6, .4, 1), emit=lambda N, L, c: (2.2, (.55, .30, 1))))
    l = bpy.data.lights.new('lila', 'POINT'); l.color = (.55, .30, 1); l.shadow_soft_size = .15; ll = bpy.data.objects.new('lila', l); sc.collection.objects.link(ll)
    # ===== luz: penumbra dorada del fondo, linterna que busca y se queda en el cajón
    for y in (-13, -4, 5, 15): area((0, y, 10), (0, y, -3), 3.5, 900, (1, .86, .60))
    for y in (-19, -9): area((0, y, 1.5), (0, y + 9, 1.0), 2.6, 230, (1, .88, .64))
    area((0, 22, 7), (0, 0, 0), 5.0, 2000, (1, .74, .34)).visible_glossy = False; area((0, -12, 13), (0, -8, -2), 5, 900, (1, .82, .52)); area((0, 6, 12), (0, 4, -2), 5, 700, (1, .80, .46)).visible_glossy = False; foco = area((0, -3.0, 5.2), (0, -1.4, 0), .8, 0, (1, .86, .60)); foco.visible_glossy = False
    l = bpy.data.lights.new('linterna', 'SPOT'); l.color = (1, .84, .54); l.spot_size = math.radians(30); l.spot_blend = .35; l.shadow_soft_size = .10; li = bpy.data.objects.new('linterna', l); sc.collection.objects.link(li); PO = dust(110, (-2.4, -14, -1.6), (2.4, 3, 3.4), .011, (1, .80, .42), 1.4, seed=4)
    vis = {'t1': vista((0, -16, 1.4), (0, 0, .3), lente=30, f=5)}

    def fuera(t):
        """Cuánto ha salido el cajón: latigazo, tope seco y un rebote pequeño."""
        a = float(ss(t, .44, .74)); return LC * .955 * (a - .035 * math.exp(-max(0, t - .74) * 9) * math.sin(max(0, t - .74) * 38) * (t > .74))
    def mover(t, u, toma):
        s = fuera(t); CJ.location = (0, -s, 0); gui.location = (0, -s * .5 + .06, 0)
        for o, sg, t0 in AB: k = float(ss(t, t0, t0 + .13) * (1 - ss(t, t0 + .17, t0 + .32))); o.location[0] = sg * (XP - .012 - 1.15 * k)
        # cámara: carrera, frenazo y picado
        r = 1 - (1 - float(np.clip(t / .50, 0, 1))) ** 2.2; y = -17.5 + 11.6 * r + .22 * math.exp(-max(0, t - .5) * 9) * math.sin(max(0, t - .5) * 22) * (t > .5); pi = float(ss(t, .50, .98)); av_ = float(ss(t, .95, 1.4)); c = V(0, y - .15 * pi + .55 * av_, 1.05 + 1.70 * pi - .10 * av_); m = V(0, -1.0, .10) * (1 - pi) + V(0, -2.15, .10) * pi; temb = .035 * math.exp(-max(0, t - .74) * 12) * math.sin(t * 90) * (t > .74); m = m + V(0, 0, temb)
        d = float(np.linalg.norm(c - V(0, -s * .75, .1))); vis['t1'] = ('', tuple(c), tuple(m), tuple(c), tuple(m), d, d, 30, 5)
        # linterna: barre los lados y se clava en el cajón
        b = float(ss(t, .22, .42)); p = c + V(.35, .2, -.45); bl = V(2.6 * math.sin(t * 17 + .6), y + 6.5, .5 + .9 * math.sin(t * 11)) * (1 - b) + V(0, -s * .72, .02) * b; look(li, p, bl); li.data.energy = 5200 * (1 - b) + (620 - 270 * pi) * b; foco.data.energy = 110 + 10 * b
        # polilla
        k = float(np.clip((t - .80) / .55, 0, 1)); h = 1 - (1 - k) ** 1.5; on = t > .72; na = float(ss(t, .72, .84)); pos = V(.10 + .34 * math.sin(h * 4.4), -s + 1.45 + .15 * h, zf + .35 + 1.40 * h); fr = un(V(.45 * math.cos(h * 4.4), .55, .75)); n = un(c - pos); n = un(n - fr * (n @ fr) + V(.12, 0, 0)); fr = un(fr - n * (fr @ n)); la = np.cross(fr, n); B = np.stack([la, fr, n], 1); E = (.44 + .06 * h) * na; fl = .28 + .62 * math.sin(t * 46)
        for o, v, sg in AL: w = np.stack([sg * v[:, 0] * math.cos(fl), v[:, 1], np.abs(v[:, 0]) * math.sin(fl) + .015], -1); setv(o, w * E @ B.T + pos)
        setv(cp, bv * E @ B.T + pos); setv(an_, av * E @ B.T + pos)
        for o in PM + [est]: o.hide_render = not on
        hh = np.clip(h - es[:, 0] * .55, 0, 1); q = np.c_[.10 + .34 * np.sin(hh * 4.4), -s + 1.45 + .15 * hh, zf + .35 + 1.40 * hh] + es[:, 1:] * .055 * (.3 + es[:, :1]) - V(0, 0, .12) * es[:, :1]; rr = .013 * (1 - .7 * es[:, 0]) * (hh > .01) * na; setv(est, (q[:, None] + ev[None] * rr[:, None, None]).reshape(-1, 3)); ll.location = pos + n * .15; ll.data.energy = 12 * na; drift(PO, t, (0, 0, .05), .05)
        for o in PO: o.hide_render = bool((Vector(o.location) - Vector(c)).length < 3.2 or (abs(o.location[0]) < .9 and o.location[1] > c[1] - .5))     # ni motas gigantes ni delante del rótulo
    return mover, vis
