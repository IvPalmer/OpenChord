"""Cenas do manual de montagem no Blender. Uso:
    Blender -b -P cena.py -- <pecas.npz> <pecas.json> <passos.json> <saída> [ids...] [--rapido]
Cada passo diz o que aparece, o deslocamento do que entra e a câmera. Sai um PNG transparente por passo e
pontos.json com a posição (em % da imagem) das etiquetas e das guias, que a página desenha por cima."""
import json, math, sys
import bpy, numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1:]
rapido = "--rapido" in a
a = [x for x in a if x != "--rapido"]
npz, meta, passos, saida = np.load(a[0]), json.load(open(a[1])), json.load(open(a[2])), a[3]
so = a[4:]
E = 0.1  # 1 mm = 0,1 unidade

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
pref = bpy.context.preferences.addons["cycles"].preferences
try:
    pref.compute_device_type = "METAL"; pref.get_devices()
    for d in pref.devices: d.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("sem GPU", e)
sc.cycles.samples = 24 if rapido else 110
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = (800, 600) if rapido else (1600, 1200)
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.color_mode = "RGBA"

def lin(c): return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)
mats = {}
def material(m, fantasma=False):
    k = (tuple(m["rgb"]), m["cor"], fantasma)
    if k in mats: return mats[k]
    r = bpy.data.materials.new(str(len(mats))); r.use_nodes = True
    b = next(n for n in r.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    cor = lin(m["rgb"][:3])
    b.inputs["Base Color"].default_value = (*cor, 1)
    metal = any(s in m["cor"] for s in ("metal", "gold", "steel", "pin"))
    b.inputs["Roughness"].default_value = 0.35 if metal else 0.55
    b.inputs["Metallic"].default_value = 0.6 if metal else 0
    if fantasma: b.inputs["Alpha"].default_value = 0.16
    mats[k] = r
    return r

objs = []
for m in meta["meta"]:
    me = bpy.data.meshes.new(m["k"])
    v = npz[m["k"] + "v"] * E
    me.from_pydata(v.tolist(), [], npz[m["k"] + "t"].tolist()); me.update()
    o = bpy.data.objects.new(m["obj"] + "." + m["item"], me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material(m))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    try:
        me.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    objs.append((m, o))

# furos da placa perfurada (passo 2,54; a grade passa pelo centro da tecla 1): discos escuros nas duas faces
def grade():
    o = next(o for m, o in objs if (m["obj"], m["item"]) == ("placa_teclas", "placa")); b = next(m["bb"] for m, _ in objs if m["item"] == "placa")
    v, f = [], []
    for i in range(60):
        for j in range(60):
            x, y = 45.08 + (i - 20) * 2.54, 28.64 + (j - 20) * 2.54
            if not all(o.ray_cast(Vector((x + dx, y + dy, b[5] + 5)) * E, Vector((0, 0, -1)))[0] for dx in (-1, 1) for dy in (-1, 1)): continue
            for z, s in ((b[5] + 0.02, 1), (b[2] - 0.02, -1)):
                k = len(v); v += [(E * (x + 0.5 * math.cos(s * t * math.pi / 6)), E * (y + 0.5 * math.sin(s * t * math.pi / 6)), E * z) for t in range(12)]
                f.append(list(range(k, k + 12)))
    me = bpy.data.meshes.new("grade"); me.from_pydata(v, [], f); me.update()
    g = bpy.data.objects.new("placa_teclas.grade", me); bpy.context.collection.objects.link(g)
    m = {"k": "grade", "obj": "placa_teclas", "item": "grade", "cor": "furo", "rgb": [0.42, 0.24, 0.1], "tampa": True, "bb": b}
    me.materials.append(material(m)); objs.append((m, g))
bpy.context.view_layer.update(); grade()

# chão que só recebe a sombra
bpy.ops.mesh.primitive_plane_add(size=400); chao = bpy.context.object; chao.is_shadow_catcher = True
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1, 0.97, 0.93, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
def luz(loc, e, tam):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = tam
    o = bpy.data.objects.new("l", l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((7, 5.5, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
luz((-10, -12, 26), 2600, 12); luz((26, 2, 18), 900, 16)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; co = bpy.data.objects.new("c", cam); bpy.context.collection.objects.link(co); sc.camera = co

CT = Vector((meta["inner"][0] / 2, meta["inner"][1] / 2, meta["inner"][2] / 2)) * E
VIRA = Matrix.Translation(CT) @ Matrix.Rotation(math.pi, 4, "X") @ Matrix.Translation(-CT)

def dentro(m, mv):
    """`caixa`: [x0, y0, x1, y1] em mm; só vale para o que tem o centro ali."""
    if "caixa" not in mv: return True
    x, y = (m["bb"][0] + m["bb"][3]) / 2, (m["bb"][1] + m["bb"][4]) / 2
    q = mv["caixa"]
    return q[0] <= x <= q[2] and q[1] <= y <= q[3]

def casa(m, filtros):
    for f in filtros:
        ob, _, it = f.partition(".")
        ok = ob == "*" or m["obj"].startswith(ob[:-1]) if ob.endswith("*") else m["obj"] == ob
        if ok and (not it or m["item"].startswith(it.rstrip("*")) if it.endswith("*") else (not it or m["item"] == it)): return True
    return False

pontos = {}
tubos = []
for p in passos:
    if so and p["id"] not in so: continue
    for t in tubos: bpy.data.objects.remove(t)
    tubos = []
    base = VIRA if p.get("vira") else Matrix.Identity(4)
    zmin = 1e9; visiveis = []
    movs = p.get("move", [])
    mundo = {}
    piso = {}  # `apoia`: objetos (sem o item) postos no chão, cada um pelo seu ponto mais baixo
    for m, _ in objs:
        if casa(m, p.get("apoia", [])) and casa(m, p["mostra"]) and not casa(m, p.get("esconde", [])):
            piso[m["obj"]] = min(piso.get(m["obj"], 1e9), m["bb"][2])
    for m, o in objs:
        vis = casa(m, p["mostra"]) and not casa(m, p.get("esconde", []))
        o.hide_render = not vis
        if not vis: continue
        d = Vector((0, 0, -piso[m["obj"]] * E if m["obj"] in piso else 0))
        for mv in movs:
            if casa(m, mv["de"]) and dentro(m, mv): d += Vector(mv["d"]) * E
        giro = Matrix.Identity(4)
        for mv in p.get("gira", []):
            if casa(m, mv["de"]):
                c = Vector(mv["c"]) * E
                giro = Matrix.Translation(c) @ Euler([math.radians(x) for x in mv["r"]]).to_matrix().to_4x4() @ Matrix.Translation(-c)
        o.matrix_world = Matrix.Translation(d) @ base @ giro
        mundo[(m["obj"], m["item"])] = o.matrix_world.copy()
        mundo.setdefault(m["obj"], o.matrix_world.copy())
        o.data.materials[0] = material(m, casa(m, p.get("fantasma", [])))
        for c in o.bound_box:
            q = o.matrix_world @ Vector(c); visiveis.append(q); zmin = min(zmin, q.z)
    for f in p.get("fios", []):  # [cor, [pontos em mm]] no referencial do modelo
        cu = bpy.data.curves.new("f", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.07; cu.bevel_resolution = 4; cu.resolution_u = 24
        s = cu.splines.new("NURBS"); s.points.add(len(f["p"]) - 1); s.use_endpoint_u = True; s.order_u = 4 if len(f["p"]) > 3 else 3
        for k, q in enumerate(f["p"]): s.points[k].co = (*((base @ (Vector(q) * E))), 1)
        ob = bpy.data.objects.new("f", cu); bpy.context.collection.objects.link(ob)
        rgb = [int(f["cor"][i:i + 2], 16) / 255 for i in (1, 3, 5)]
        cu.materials.append(material({"rgb": rgb, "cor": "fio"})); tubos.append(ob)
    for c in p.get("cilindros", []):  # {x, y, z0, z1, d, cor}
        bpy.ops.mesh.primitive_cylinder_add(radius=c["d"] / 2 * E, depth=(c["z1"] - c["z0"]) * E, vertices=64)
        ob = bpy.context.object
        ob.matrix_world = base @ Matrix.Translation(Vector((c["x"], c["y"], (c["z0"] + c["z1"]) / 2)) * E)
        ob.data.polygons.foreach_set("use_smooth", [len(q.vertices) == 4 for q in ob.data.polygons])
        rgb = [int(c["cor"][i:i + 2], 16) / 255 for i in (1, 3, 5)]
        ob.data.materials.append(material({"rgb": rgb, "cor": "extra"})); tubos.append(ob)
    chao.location.z = zmin - 0.005
    az, el = math.radians(p.get("az", -125)), math.radians(p.get("el", 42))
    dire = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    rot = (-dire).to_track_quat("-Z", "Y"); co.rotation_euler = rot.to_euler()
    ux, uy = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
    if "foco" in p:
        c = base @ (Vector(p["foco"]) * E); cx, cy, larg = c.dot(ux), c.dot(uy), p["larg"] * E
    else:
        xs, ys = [q.dot(ux) for q in visiveis], [q.dot(uy) for q in visiveis]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        larg = max(max(xs) - min(xs), (max(ys) - min(ys)) * 4 / 3) * p.get("folga", 1.22)
    co.location = ux * cx + uy * cy + dire * 120; cam.ortho_scale = larg; cam.clip_end = 400
    bpy.context.view_layer.update()
    def tela(q):
        r = world_to_camera_view(sc, co, q); return [round(r.x * 100, 2), round((1 - r.y) * 100, 2)]
    def centro(alvo, cx=None):
        ob, _, it = alvo.partition("."); ps = []
        for m, o in objs:
            if m["obj"] == ob and (not it or m["item"] == it) and not o.hide_render and dentro(m, {"caixa": cx} if cx else {}): ps += [o.matrix_world @ Vector(c) for c in o.bound_box]
        if not ps: raise SystemExit(f"{p['id']}: etiqueta sem peça: {alvo}")
        lo = Vector([min(q[i] for q in ps) for i in range(3)]); hi = Vector([max(q[i] for q in ps) for i in range(3)])
        return Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z))
    et = []
    for e in p.get("etiquetas", []):
        q = base @ (Vector(e["p"]) * E) if "p" in e else centro(e["em"], e.get("caixa"))
        et.append(tela(q))
    gu = []
    for g in p.get("guias", []):
        if "p" in g: gu.append([tela(base @ (Vector(q) * E)) for q in g["p"]]); continue
        q = centro(g["em"], g.get("caixa")); gu.append([tela(q), tela(q - Vector(g["d"]) * E)])
    pontos[p["id"]] = {"etiquetas": et, "guias": gu, "cotas": [[tela(base @ (Vector(q) * E)) for q in c["p"]] for c in p.get("cotas", [])]}
    if "proporcao" in p: sc.render.resolution_y = int(sc.render.resolution_x * p["proporcao"])
    else: sc.render.resolution_y = int(sc.render.resolution_x * 3 / 4)
    sc.render.filepath = f"{saida}/{p['id']}.png"
    bpy.ops.render.render(write_still=True)
    json.dump(pontos[p["id"]], open(f"{saida}/{p['id']}.json", "w"))
