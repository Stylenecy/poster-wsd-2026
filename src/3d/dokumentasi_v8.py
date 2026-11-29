"""Dokumentasi adegan v8: aset terpisah (PNG transparan + bayangan), render tanah liat, wireframe, tampilan studio,
dan bidikan di balik layar. Adegan dibangun persis seperti poster (adegan_v8.py --mode bangun), lalu dirender ulang
per kelompok benda.

blender -b --factory-startup -P dokumentasi_v8.py -- <argumen adegan yang sama dengan poster> --dok_out <folder> [--dok_skala 40]
"""
import sys, pathlib, math
import bpy
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg_d(nama, bawaan):
    return ARGV[ARGV.index('--' + nama) + 1] if '--' + nama in ARGV else bawaan


DOK = pathlib.Path(arg_d('dok_out', str(HERE.parent / 'v8' / 'dok')))
DOK.mkdir(parents=True, exist_ok=True)
SK = int(arg_d('dok_skala', '40'))
# bangun adegan poster tanpa render
if '--mode' in ARGV:
    ARGV[ARGV.index('--mode') + 1] = 'bangun'
else:
    ARGV += ['--mode', 'bangun']
sys.argv = sys.argv[:sys.argv.index('--') + 1] + ARGV
exec(compile((HERE / 'adegan_v8.py').read_text(encoding='utf-8'), str(HERE / 'adegan_v8.py'), 'exec'))

sc = bpy.context.scene
sc.render.resolution_percentage = SK
sc.render.use_compositing = False
sc.cycles.samples = 96
sc.cycles.use_denoising = True
semua = [o for o in sc.objects if o.type in ('MESH', 'CURVE')]
meja_ob = bpy.data.objects['Meja']


def kelompok(prefiks):
    return [o for o in semua if any(o.name.startswith(p) for p in prefiks)]


KELOMPOK = {
    'buku': kelompok(['Lembar', 'Tumpukan']),
    'secarik-hasil-skrining': kelompok(['Secarik', 'Staples']),
    'pensil': kelompok(['Pensil']),
    'penghapus-dan-remah': kelompok(['Penghapus', 'Remah']),
    'lampu': kelompok(['Kap', 'Bohlam', 'Lengan', 'Sendi']),
}
print('KELOMPOK', {k: [o.name for o in v][:6] for k, v in KELOMPOK.items()})


def tampil_hanya(daftar, meja_catcher=True):
    for o in semua:
        o.hide_render = o not in daftar and o is not meja_ob
    meja_ob.hide_render = False
    meja_ob.is_shadow_catcher = meja_catcher


def render_ke(nama):
    sc.render.filepath = str(DOK / f'{nama}.png')
    bpy.ops.render.render(write_still=True)
    print('DOK', nama)


# 1. aset satu per satu: latar transparan, meja jadi penangkap bayangan (bayangan aset ikut di alpha)
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.color_depth = '8'
lampu_tampak = {o.name: o.hide_render for o in KELOMPOK['lampu']}
for nama, daftar in KELOMPOK.items():
    tampil_hanya(daftar)
    render_ke(f'aset-{nama}')

# 2. meja saja (tanpa benda, cahaya sama): latar polos untuk Canva
for o in semua:
    o.hide_render = o is not meja_ob
meja_ob.is_shadow_catcher = False
sc.render.film_transparent = False
sc.render.image_settings.color_mode = 'RGB'
render_ke('aset-meja')

# 3. semua benda tanpa meja (transparan, dengan bayangan): satu lapisan "adegan" untuk Canva
tampil_hanya([o for o in semua if o is not meja_ob])
sc.render.film_transparent = True
sc.render.image_settings.color_mode = 'RGBA'
render_ke('aset-semua-benda-tanpa-meja')
meja_ob.is_shadow_catcher = False
for o in semua:
    o.hide_render = False
for n_, h_ in lampu_tampak.items():
    bpy.data.objects[n_].hide_render = h_

# 4. tanah liat: semua bahan diganti abu-abu polos (memperlihatkan geometri + cahaya + bayangan saja)
clay = bpy.data.materials.new('TanahLiat')
clay.use_nodes = True
bsdf = next(n for n in clay.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs['Base Color'].default_value = (0.62, 0.62, 0.62, 1)
bsdf.inputs['Roughness'].default_value = 0.6
vl = bpy.context.view_layer
vl.material_override = clay
sc.render.film_transparent = False
sc.render.image_settings.color_mode = 'RGB'
render_ke('proses-tanah-liat')

# 5. wireframe: modifier Wireframe di semua mesh, garis bercahaya di latar gelap
garis = bpy.data.materials.new('Garis')
garis.use_nodes = True
nt = garis.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
em = nt.nodes.new('ShaderNodeEmission')
em.inputs['Color'].default_value = (0.75, 0.95, 0.25, 1)
em.inputs['Strength'].default_value = 3.0
oo = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(em.outputs[0], oo.inputs['Surface'])
vl.material_override = garis
for o in semua:
    if o.type == 'MESH' and o is not meja_ob:
        w = o.modifiers.new('wire', 'WIREFRAME')
        w.thickness = 0.00018
        w.use_replace = True
meja_ob.hide_render = True
dunia_bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
warna_lama = tuple(dunia_bg.inputs['Color'].default_value)
dunia_bg.inputs['Color'].default_value = (0.004, 0.008, 0.02, 1)
render_ke('proses-wireframe')
for o in semua:
    if o.type == 'MESH':
        for m_ in [m_ for m_ in o.modifiers if m_.name == 'wire']:
            o.modifiers.remove(m_)
meja_ob.hide_render = False
dunia_bg.inputs['Color'].default_value = warna_lama
vl.material_override = None

# 6. di balik layar: kamera kedua dari samping-atas, memperlihatkan buku, lampu lengkap, dan posisi kamera poster
for o in (bpy.data.objects.get(n) for n in ('Kap', 'Bohlam', 'Lengan', 'Sendi')):
    if o is not None:
        o.hide_render = False
cam_poster = sc.camera
cd2 = bpy.data.cameras.new('KameraBTS')
cd2.lens = 28
c2 = bpy.data.objects.new('KameraBTS', cd2)
sc.collection.objects.link(c2)
c2.location = Vector((0.62, -0.55, 0.55))
c2.rotation_mode = 'QUATERNION'
c2.rotation_quaternion = (Vector((0.1, 0.08, 0.06)) - c2.location).normalized().to_track_quat('-Z', 'Y')
# penanda kamera poster: piramida kawat kecil
import bmesh
bm = bmesh.new()
pos = cam_poster.matrix_world.translation
arah = cam_poster.matrix_world.to_3x3() @ Vector((0, 0, -1))
kanan = cam_poster.matrix_world.to_3x3() @ Vector((1, 0, 0))
atas = cam_poster.matrix_world.to_3x3() @ Vector((0, 1, 0))
puncak = bm.verts.new(pos)
sudut = [bm.verts.new(pos + arah * 0.08 + kanan * sx * 0.035 + atas * sy * 0.05) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
for v in sudut:
    bm.edges.new((puncak, v))
for i in range(4):
    bm.edges.new((sudut[i], sudut[(i + 1) % 4]))
me = bpy.data.meshes.new('PenandaKamera')
bm.to_mesh(me)
bm.free()
pk = bpy.data.objects.new('PenandaKamera', me)
sc.collection.objects.link(pk)
wm = pk.modifiers.new('w', 'WIREFRAME')
wm.thickness = 0.002
pk.data.materials.append(garis)
sc.camera = c2
sc.render.resolution_x, sc.render.resolution_y = 3000, 2000
sc.render.resolution_percentage = 50
render_ke('proses-di-balik-layar')

# 7. tampilan studio (mirip viewport Blender, mesin Workbench)
try:
    sc.render.engine = 'BLENDER_WORKBENCH'
except TypeError as e:
    print('workbench?', e)
sh = sc.display.shading
sh.light = 'STUDIO'
sh.color_type = 'MATERIAL'
sh.show_shadows = True
sh.show_cavity = True
render_ke('proses-tampilan-studio')
print('DOK SELESAI')
