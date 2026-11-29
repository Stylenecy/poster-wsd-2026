"""Adegan 3D poster WSD 2026: buku tulis matematika di meja sekolah bercat biru, lampu meja kiri atas.

blender -b --factory-startup -P adegan.py -- --mode utuh|masker|meja [--skala 30] [--sampel 64] [--device CPU|GPU] [--out file.png] [--blend 1]
  utuh   : render lengkap (AgX, bloom lampu)
  masker : RGBA; benda depan alpha 1, meja holdout (alpha 0) -> diubah jadi putih/hitam di luar Blender
  meja   : adegan sama tanpa benda depan (lampu & cahaya tetap)
Tekstur dari tekstur.py (folder tex/). Satuan dunia = meter, meja di z = 0.
"""
import bpy, bmesh, json, math, sys, pathlib, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view

import random as _random


class Acak:
    """Pengganti generator acak numpy (DLL-nya diblokir kebijakan Windows di Python Blender)."""
    def __init__(self, seed):
        self.r = _random.Random(seed)

    def normal(self, mu=0.0, sd=1.0, size=None):
        if size is None:
            return self.r.gauss(mu, sd)
        return np.array([self.r.gauss(mu, sd) for _ in range(int(np.prod(size)))]).reshape(size)

    def uniform(self, a=0.0, b=1.0, size=None):
        if size is None:
            return self.r.uniform(a, b)
        return np.array([self.r.uniform(a, b) for _ in range(int(np.prod(size)))]).reshape(size)


ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(nama, bawaan):
    return ARGV[ARGV.index('--' + nama) + 1] if '--' + nama in ARGV else bawaan


HERE = pathlib.Path(__file__).resolve().parent
TEX = HERE / 'tex'
MODE = arg('mode', 'utuh')
SKALA = int(arg('skala', '30'))
SAMPEL = int(arg('sampel', '64'))
DEVICE = arg('device', 'CPU')
OUT = arg('out', str(HERE / f'pratinjau_{MODE}.png'))
SIMPAN_BLEND = arg('blend', '0') == '1'
W_IMG, H_IMG = int(arg('lebar', '3508')), 4961   # v8: --lebar 3970 = bingkai IG 4:5 (FOV vertikal sama)
t_mulai = time.time()

tata = json.loads((TEX / 'tata.json').read_text())
S = tata['mm_px'] / 1000.0            # meter per px hero
RW, RH = tata['halaman']
Wm, Hm = RW * S, RH * S               # halaman 0.232 x 0.1925 m
T_R, T_L = 0.0072, 0.0045             # tebal tumpukan kanan/kiri
ZF = 0.0016                           # tinggi lipatan tengah
ROT_BUKU = math.radians(float(arg('rot_buku', '-0.6')))


def px_ke_lokal(px, py):
    """px hero halaman kanan (x kanan, y ke bawah dari tepi atas) -> lokal buku (u, y_atas)."""
    return px * S, (RH - py) * S


# ---------------------------------------------------------------- bentuk halaman
def z_halaman(u, y, T, fase=0.0):
    u = np.asarray(u, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    dasar = ZF + (T - ZF) * (1 - np.exp(-u / 0.0045))
    A = 0.0020 * (1 + 0.14 * np.sin(y / Hm * math.pi * 1.3 + fase))
    punuk = A * (u / 0.012) * np.exp(1 - u / 0.012)
    kerut = (0.00022 * np.sin(u * 41 + 0.7 + fase) * np.sin(y * 33 + 1.9) + 0.00014 * np.sin(u * 17 + y * 23 + 2 * fase))
    kerut = kerut * np.clip(u / 0.03, 0, 1)
    return dasar + punuk + kerut


def angkat_kanan(u, y):
    a = np.clip((np.asarray(u) - (Wm - 0.075)) / 0.075, 0, 1)
    b = np.clip((0.055 - np.asarray(y)) / 0.055, 0, 1)
    return 0.0042 * (a * b) ** 1.6


def z_kanan_atas(u, y):
    return z_halaman(u, y, T_R) + angkat_kanan(u, y)


# ---------------------------------------------------------------- reset adegan
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
try:
    sc.render.engine = 'CYCLES'
except TypeError as e:
    print('engine?', e)
koleksi = sc.collection


def obj_baru(nama, data, induk=None):
    ob = bpy.data.objects.new(nama, data)
    koleksi.objects.link(ob)
    if induk is not None:
        ob.parent = induk
    return ob


buku = obj_baru('Buku', None)
buku.rotation_euler = (0, 0, ROT_BUKU)
DEPAN = []   # benda depan (untuk masker / meja)


# ---------------------------------------------------------------- utilitas node
def nd(nt, tipe, x=0, y=0, **kw):
    n = nt.nodes.new(tipe)
    n.location = (x, y)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def sambung(nt, a, b):
    nt.links.new(a, b)


def mth(nt, op, a, b=None, c=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def bahan(nama):
    m = bpy.data.materials.new(nama)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nd(nt, 'ShaderNodeOutputMaterial', 900, 0)
    return m, nt, out


def principled(nt, out, **nilai):
    p = nd(nt, 'ShaderNodeBsdfPrincipled', 500, 0)
    for k, v in nilai.items():
        p.inputs[k].default_value = v
    sambung(nt, p.outputs[0], out.inputs['Surface'])
    return p


def gambar(path, data=False, interp='Linear'):
    im = bpy.data.images.load(str(path), check_existing=True)
    if data:
        im.colorspace_settings.name = 'Non-Color'
    return im, interp


def tex_img(nt, path, data=False, interp='Linear', x=-600, y=0, vektor=None):
    n = nd(nt, 'ShaderNodeTexImage', x, y)
    n.image = bpy.data.images.load(str(path), check_existing=True)
    if data:
        n.image.colorspace_settings.name = 'Non-Color'
    n.interpolation = interp
    n.extension = 'EXTEND'
    if vektor is not None:
        sambung(nt, vektor, n.inputs['Vector'])
    return n


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (1.0,)


# ---------------------------------------------------------------- bahan kertas
def bahan_kertas(nama, albedo, tinggi, masker=None, kuat_bump=1.6):
    m, nt, out = bahan(nama)
    uv = nd(nt, 'ShaderNodeTexCoord', -1100, 0).outputs['UV']
    a = tex_img(nt, albedo, x=-700, y=300, vektor=uv)
    h = tex_img(nt, tinggi, data=True, interp='Cubic', x=-700, y=-300, vektor=uv)
    p = principled(nt, out, **{'Roughness': 0.86, 'Specular IOR Level': 0.45, 'Sheen Weight': 0.35, 'Sheen Roughness': 0.55})
    sambung(nt, a.outputs['Color'], p.inputs['Base Color'])
    bump = nd(nt, 'ShaderNodeBump', 200, -300)
    bump.inputs['Strength'].default_value = 1.0
    bump.inputs['Distance'].default_value = tata['um_range'] * 1e-6 * kuat_bump
    sambung(nt, h.outputs['Color'], bump.inputs['Height'])
    sambung(nt, bump.outputs['Normal'], p.inputs['Normal'])
    if masker is not None:
        mk = tex_img(nt, masker, data=True, x=-700, y=-650, vektor=uv)
        sep = nd(nt, 'ShaderNodeSeparateColor', -400, -650)
        sambung(nt, mk.outputs['Color'], sep.inputs[0])
        R, G, B = sep.outputs[0], sep.outputs[1], sep.outputs[2]
        tinta = mth(nt, 'MAXIMUM', R, G)
        r1 = mth(nt, 'MULTIPLY_ADD', G, -0.18, 0.88)                 # tinta merah: doff (revisi keterbacaan)
        r2 = mth(nt, 'MULTIPLY_ADD', B, 0.06, r1)                    # kertas berbulu bekas hapusan
        satu_min_R = mth(nt, 'SUBTRACT', 1.0, R)
        r3 = mth(nt, 'MULTIPLY_ADD', r2, satu_min_R, mth(nt, 'MULTIPLY', R, 0.62))   # grafit sedikit berkilap
        sambung(nt, r3, p.inputs['Roughness'])
        sambung(nt, mth(nt, 'MULTIPLY_ADD', tinta, -0.22, float(arg('kertas_spek', '0.35'))), p.inputs['Specular IOR Level'])
        sambung(nt, mth(nt, 'MULTIPLY_ADD', tinta, -0.25, 0.25), p.inputs['Sheen Weight'])
    return m


def bahan_tepi_kertas():
    m, nt, out = bahan('TepiKertas')
    tc = nd(nt, 'ShaderNodeTexCoord', -1100, 0).outputs['Object']
    mp = nd(nt, 'ShaderNodeMapping', -900, 0)
    mp.inputs['Scale'].default_value = (60, 60, 9000)
    sambung(nt, tc, mp.inputs['Vector'])
    gel = nd(nt, 'ShaderNodeTexWave', -700, 0, wave_type='BANDS', bands_direction='Z')
    gel.inputs['Scale'].default_value = 1.0
    gel.inputs['Distortion'].default_value = 3.0
    gel.inputs['Detail'].default_value = 3.0
    sambung(nt, mp.outputs[0], gel.inputs['Vector'])
    rmp = nd(nt, 'ShaderNodeValToRGB', -450, 0)
    rmp.color_ramp.elements[0].color = (0.50, 0.44, 0.34, 1)
    rmp.color_ramp.elements[1].color = (0.70, 0.64, 0.52, 1)
    sambung(nt, gel.outputs['Fac'], rmp.inputs[0])
    p = principled(nt, out, **{'Roughness': 0.9, 'Sheen Weight': 0.4})
    sambung(nt, rmp.outputs[0], p.inputs['Base Color'])
    return m


# ---------------------------------------------------------------- mesh halaman & tumpukan
def mesh_grid(nama, us, ys, zfun, uvfun, xsign=1, padat=False):
    nu, nv = len(us), len(ys)
    U, Y = np.meshgrid(us, ys)
    Z = zfun(U, Y)
    verts = np.stack([xsign * U.ravel(), Y.ravel(), Z.ravel()], 1)
    ii, jj = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1))
    a = (jj * nu + ii).ravel()
    b, c, d = a + 1, a + 1 + nu, a + nu
    faces = np.stack([a, b, c, d], 1) if xsign > 0 else np.stack([a, d, c, b], 1)
    me = bpy.data.meshes.new(nama)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    uvl = me.uv_layers.new(name='UVMap')
    Uu, Vv = uvfun(U, Y)
    uvv = np.stack([Uu.ravel(), Vv.ravel()], 1).astype(np.float32)
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', li)
    uvl.data.foreach_set('uv', uvv[li].ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    return me


def mesh_tumpukan(nama, us, ys, ztop, xsign, seed):
    """Balok tumpukan halaman: atas mengikuti ztop, bawah z=0, dinding berlapis dengan tepi kertas tak rata."""
    rng = Acak(seed)
    nu, nv = len(us), len(ys)
    U, Y = np.meshgrid(us, ys)
    Z = ztop(U, Y)
    bm = bmesh.new()
    top = [[bm.verts.new((xsign * U[j, i], Y[j, i], Z[j, i])) for i in range(nu)] for j in range(nv)]
    for j in range(nv - 1):
        for i in range(nu - 1):
            q = [top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]]
            bm.faces.new(q if xsign > 0 else q[::-1])
    # keliling: bawah (depan kamera), kanan/luar, atas, lipatan
    ring = [(0, i) for i in range(nu)] + [(j, nu - 1) for j in range(1, nv)] + [(nv - 1, i) for i in range(nu - 2, -1, -1)] + [(j, 0) for j in range(nv - 2, 0, -1)]
    arah = []
    for (j, i) in ring:
        if j == 0:
            arah.append((0, -1))
        elif i == nu - 1:
            arah.append((xsign, 0))
        elif j == nv - 1:
            arah.append((0, 1))
        else:
            arah.append((-xsign, 0))
    L = 9
    n = len(ring)
    # derau halus sepanjang keliling per lapis (halaman tidak rata sempurna)
    lapis = []
    for k in range(1, L + 1):
        f = 1 - k / L
        r_ = rng.normal(0, 1, n + 40)
        r_ = np.convolve(r_, np.ones(41) / 41 * 6.4, 'valid')[:n]
        off = 0.00018 * r_ * math.sin(math.pi * min(1.0, f + 0.08)) + 0.00006 * rng.normal(0, 1)
        vs = []
        for idx, (j, i) in enumerate(ring):
            dx, dy = arah[idx]
            if i == 0 and j not in (0, nv - 1):
                o = 0.0
            else:
                o = off[idx]
            vs.append(bm.verts.new((xsign * U[j, i] + dx * o, Y[j, i] + dy * o, Z[j, i] * f)))
        lapis.append(vs)
    prev = [top[j][i] for (j, i) in ring]
    for vs in lapis:
        for idx in range(n):
            a, b = prev[idx], prev[(idx + 1) % n]
            c, d = vs[(idx + 1) % n], vs[idx]
            try:
                bm.faces.new((a, b, c, d))
            except ValueError:
                pass
        prev = vs
    bm.faces.new(prev)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nama)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', [False] * len(me.polygons))
    return me


m_kanan = bahan_kertas('HalamanKanan', TEX / 'kanan_albedo.png', TEX / 'kanan_tinggi.png', TEX / 'kanan_masker.png')
m_kiri = bahan_kertas('HalamanKiri', TEX / 'kiri_albedo.png', TEX / 'kiri_tinggi.png')
m_tepi = bahan_tepi_kertas()

us_halus = Wm * np.linspace(0, 1, 300) ** 1.55
ys_halus = np.linspace(0, Hm, 140)
me = mesh_grid('LembarKanan', us_halus, ys_halus, z_kanan_atas, lambda U, Y: (U / Wm, Y / Hm), 1)
lembar_kanan = obj_baru('LembarKanan', me, buku)
lembar_kanan.data.materials.append(m_kanan)
mod = lembar_kanan.modifiers.new('tebal', 'SOLIDIFY')
mod.thickness = 0.00008
mod.offset = -1
me = mesh_grid('LembarKiri', us_halus, ys_halus, lambda U, Y: z_halaman(U, Y, T_L, 1.7), lambda U, Y: (1 - U / Wm, Y / Hm), -1)
lembar_kiri = obj_baru('LembarKiri', me, buku)
lembar_kiri.data.materials.append(m_kiri)
mod = lembar_kiri.modifiers.new('tebal', 'SOLIDIFY')
mod.thickness = 0.00008
mod.offset = -1

us_kasar = Wm * np.linspace(0, 1, 120) ** 1.5
ys_kasar = np.linspace(0, Hm, 50)
tk = obj_baru('TumpukanKanan', mesh_tumpukan('TumpukanKanan', us_kasar, ys_kasar, lambda U, Y: z_halaman(U, Y, T_R) - 0.00012, 1, 7), buku)
tk.data.materials.append(m_tepi)
tkr = obj_baru('TumpukanKiri', mesh_tumpukan('TumpukanKiri', us_kasar, ys_kasar, lambda U, Y: z_halaman(U, Y, T_L, 1.7) - 0.00012, -1, 8), buku)
tkr.data.materials.append(m_tepi)
DEPAN += [lembar_kanan, lembar_kiri, tk, tkr]

# ---------------------------------------------------------------- secarik + staples
sk_ = tata['secarik']
SW_m, SH_m = sk_['ukuran'][0] * S, sk_['ukuran'][1] * S
SC_u, SC_y = px_ke_lokal(*sk_['pusat'])
SANG = math.radians(sk_['sudut'])
ca, sa = math.cos(SANG), math.sin(SANG)


def slip_ke_lokal(sx, sy):
    return SC_u + ca * sx - sa * sy, SC_y + sa * sx + ca * sy


def lengkung_slip(a, b):
    """a: 0 kiri -> 1 kanan, b: 0 atas -> 1 bawah. Sudut bebas sedikit melengkung."""
    d1 = np.clip((a + b - 1.2) / 0.8, 0, 1)
    d2 = np.clip((a - 0.72) / 0.28, 0, 1) * np.clip((0.32 - b) / 0.32, 0, 1)
    d3 = np.clip((0.35 - a) / 0.35, 0, 1) * np.clip((b - 0.7) / 0.3, 0, 1)
    bow = 0.00045 * np.sin(np.pi * a) * b
    return 0.0036 * d1 ** 2.2 + 0.0011 * d2 ** 2 + 0.0006 * d3 ** 2 + bow


def z_slip(sx, sy):
    a = (sx + SW_m / 2) / SW_m
    b = (SH_m / 2 - sy) / SH_m
    u, y = slip_ke_lokal(sx, sy)
    return z_halaman(u, y, T_R) + 0.00022 + lengkung_slip(a, b)


nsx, nsy = 130, 80
sxs = np.linspace(-SW_m / 2, SW_m / 2, nsx)
sys_ = np.linspace(-SH_m / 2, SH_m / 2, nsy)
SX, SY = np.meshgrid(sxs, sys_)
LU, LY = slip_ke_lokal(SX, SY)
LZ = z_slip(SX, SY)
verts = np.stack([LU.ravel(), LY.ravel(), LZ.ravel()], 1)
ii, jj = np.meshgrid(np.arange(nsx - 1), np.arange(nsy - 1))
a_ = (jj * nsx + ii).ravel()
faces = np.stack([a_, a_ + 1, a_ + 1 + nsx, a_ + nsx], 1)
me = bpy.data.meshes.new('Secarik')
me.from_pydata(verts.tolist(), [], faces.tolist())
uvl = me.uv_layers.new(name='UVMap')
uvv = np.stack([((SX + SW_m / 2) / SW_m).ravel(), ((SY + SH_m / 2) / SH_m).ravel()], 1).astype(np.float32)
li = np.empty(len(me.loops), np.int32)
me.loops.foreach_get('vertex_index', li)
uvl.data.foreach_set('uv', uvv[li].ravel())
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
secarik = obj_baru('Secarik', me, buku)
m_slip = bahan_kertas('Secarik', TEX / 'secarik_albedo.png', TEX / 'secarik_tinggi.png', TEX / 'secarik_masker.png', kuat_bump=1.2)
secarik.data.materials.append(m_slip)
mod = secarik.modifiers.new('tebal', 'SOLIDIFY')
mod.thickness = 0.00022
mod.offset = -1
DEPAN.append(secarik)

# staples: mahkota sejajar tepi atas secarik
m_logam = bahan('Staples')
p_ = principled(m_logam[1], m_logam[2], **{'Base Color': (0.86, 0.86, 0.88, 1), 'Metallic': 1.0, 'Roughness': 0.42, 'Anisotropic': 0.5})   # v8: tangkap cahaya lampu, terbaca logam
m_logam = m_logam[0]
cu = bpy.data.curves.new('Staples', 'CURVE')
cu.dimensions = '3D'
cu.bevel_depth = 0.0003
cu.bevel_resolution = 3
sp = cu.splines.new('POLY')
x0s, x1s = -SW_m / 2 + 0.10 * SW_m, -SW_m / 2 + 0.22 * SW_m
ys_st = SH_m / 2 - 0.0024
titik = []
rb = 0.00045
for t in np.linspace(math.pi, math.pi / 2, 6):
    titik.append((x0s + rb + rb * math.cos(t), rb * math.sin(t) - rb))
for t in np.linspace(0, 1, 6)[1:-1]:
    titik.append((x0s + rb + (x1s - x0s - 2 * rb) * t, 0.0))
for t in np.linspace(math.pi / 2, 0, 6):
    titik.append((x1s - rb + rb * math.cos(t), rb * math.sin(t) - rb))
titik = [(titik[0][0], -0.0009)] + titik + [(titik[-1][0], -0.0009)]
sp.points.add(len(titik) - 1)
for k, (sx, dz) in enumerate(titik):
    u, y = slip_ke_lokal(sx, ys_st)
    z = float(z_slip(sx, ys_st)) + 0.00026 + dz
    sp.points[k].co = (u, y, z, 1)
staples = obj_baru('Staples', cu, buku)
staples.data.materials.append(m_logam)
staples.scale = (1, 1, 1)
DEPAN.append(staples)
# dua lekuk tusukan kecil di kertas tidak dimodelkan (tertutup mahkota)

# ---------------------------------------------------------------- pensil kayu segi enam
def bahan_pensil():
    cat, nt, out = bahan('CatPensil')
    p = principled(nt, out, **{'Base Color': srgb('#d9a52c'), 'Roughness': 0.32, 'Coat Weight': 0.6, 'Coat Roughness': 0.12})
    tc = nd(nt, 'ShaderNodeTexCoord', -900, 0).outputs['Object']
    nz = nd(nt, 'ShaderNodeTexNoise', -700, 0)
    nz.inputs['Scale'].default_value = 900
    sambung(nt, tc, nz.inputs['Vector'])
    bp = nd(nt, 'ShaderNodeBump', 200, -300)
    bp.inputs['Strength'].default_value = 0.05
    sambung(nt, nz.outputs['Fac'], bp.inputs['Height'])
    sambung(nt, bp.outputs['Normal'], p.inputs['Normal'])
    kayu, nt, out = bahan('KayuPensil')
    tc = nd(nt, 'ShaderNodeTexCoord', -900, 0).outputs['Object']
    mp = nd(nt, 'ShaderNodeMapping', -750, 0)
    mp.inputs['Scale'].default_value = (40, 2500, 2500)
    sambung(nt, tc, mp.inputs['Vector'])
    nz = nd(nt, 'ShaderNodeTexNoise', -550, 0)
    nz.inputs['Scale'].default_value = 1.0
    nz.inputs['Detail'].default_value = 6
    sambung(nt, mp.outputs[0], nz.inputs['Vector'])
    rp = nd(nt, 'ShaderNodeValToRGB', -300, 0)
    rp.color_ramp.elements[0].color = srgb('#b98a5c')
    rp.color_ramp.elements[1].color = srgb('#e2bf92')
    sambung(nt, nz.outputs['Fac'], rp.inputs[0])
    p = principled(nt, out, **{'Roughness': 0.72})
    sambung(nt, rp.outputs[0], p.inputs['Base Color'])
    bp = nd(nt, 'ShaderNodeBump', 200, -300)
    bp.inputs['Strength'].default_value = 0.25
    bp.inputs['Distance'].default_value = 0.0001
    sambung(nt, nz.outputs['Fac'], bp.inputs['Height'])
    sambung(nt, bp.outputs['Normal'], p.inputs['Normal'])
    graf, nt, out = bahan('Grafit')
    principled(nt, out, **{'Base Color': (0.05, 0.05, 0.055, 1), 'Metallic': 0.55, 'Roughness': 0.34})
    return cat, kayu, graf


m_cat, m_kayu, m_grafit = bahan_pensil()
R_HEX = 0.0035 / math.cos(math.radians(30))   # 7 mm antar sisi datar
L_BADAN, L_RAUT = 0.098, 0.019
R_GRAF = 0.00105


def mesh_pensil():
    NA = 48
    sud = np.linspace(0, 2 * math.pi, NA, endpoint=False)
    # jari-jari batas segi enam (sudut pojok di 0,60,..., sisi datar atas/bawah)
    def r_hex(t):
        tt = (t + math.pi / 6) % (math.pi / 3) - math.pi / 6
        return R_HEX * math.cos(math.pi / 6) / math.cos(tt)
    rh = np.array([r_hex(t) for t in sud])
    xs = [0.0, 0.0006] + list(np.linspace(0.002, L_BADAN - 0.004, 12)) + list(np.linspace(L_BADAN - 0.003, L_BADAN + L_RAUT, 44))
    bm = bmesh.new()
    cincin = []
    jenis = []   # per cincin, per titik: 0 cat, 1 kayu, 2 grafit
    for x in xs:
        if x <= L_BADAN:
            rc = 1.0
        else:
            rc = R_HEX * (1 - (x - L_BADAN) / L_RAUT)
        rc = max(rc, 0.00028) if x > L_BADAN else rc
        ring, jn = [], []
        for k, t in enumerate(sud):
            r = min(rh[k], rc)
            if x == 0.0:
                r = rh[k] * 0.985
            ring.append(bm.verts.new((x, r * math.cos(t), r * math.sin(t))))
            jn.append(0 if rh[k] <= rc + 1e-7 else (2 if rc < R_GRAF else 1))
        cincin.append(ring)
        jenis.append(jn)
    for a in range(len(cincin) - 1):
        for k in range(NA):
            q = (cincin[a][k], cincin[a][(k + 1) % NA], cincin[a + 1][(k + 1) % NA], cincin[a + 1][k])
            f = bm.faces.new(q)
            jj_ = [jenis[a][k], jenis[a][(k + 1) % NA], jenis[a + 1][(k + 1) % NA], jenis[a + 1][k]]
            hit = [jj_.count(c_) for c_ in (0, 1, 2)]
            f.material_index = max(range(3), key=lambda c_: (hit[c_], c_))
            f.smooth = True
    ujung = bm.faces.new(cincin[0][::-1])
    ujung.material_index = 3
    ujung2 = bm.faces.new(cincin[-1])
    ujung2.material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Pensil')
    bm.to_mesh(me)
    bm.free()
    return me


def bahan_ujung_pensil():
    m, nt, out = bahan('UjungPensil')
    tc = nd(nt, 'ShaderNodeTexCoord', -900, 0).outputs['Object']
    sep = nd(nt, 'ShaderNodeSeparateXYZ', -700, 0)
    sambung(nt, tc, sep.inputs[0])
    r = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', sep.outputs[1], sep.outputs[1]), mth(nt, 'MULTIPLY', sep.outputs[2], sep.outputs[2])))
    graf = mth(nt, 'LESS_THAN', r, R_GRAF)
    catc = mth(nt, 'GREATER_THAN', r, R_HEX * 0.80)
    mix1 = nd(nt, 'ShaderNodeMix', 0, 0, data_type='RGBA')
    mix1.inputs['A'].default_value = srgb('#d2aa7c')
    mix1.inputs['B'].default_value = (0.05, 0.05, 0.055, 1)
    sambung(nt, graf, mix1.inputs['Factor'])
    mix2 = nd(nt, 'ShaderNodeMix', 200, 0, data_type='RGBA')
    mix2.inputs['B'].default_value = srgb('#d9a52c')
    sambung(nt, mix1.outputs['Result'], mix2.inputs['A'])
    sambung(nt, catc, mix2.inputs['Factor'])
    p = principled(nt, out, **{'Roughness': 0.6})
    sambung(nt, mix2.outputs['Result'], p.inputs['Base Color'])
    return m


m_ujung = bahan_ujung_pensil()
pensil = obj_baru('Pensil', mesh_pensil(), buku)
for mm in (m_cat, m_kayu, m_grafit, m_ujung):
    pensil.data.materials.append(mm)


def letak_pensil(p0, p1):
    """Pensil dari p0 (pangkal) ke ujung p1 (px halaman, boleh negatif = halaman kiri). Bersandar di permukaan."""
    u0, y0 = px_ke_lokal(*p0)
    u1, y1 = px_ke_lokal(*p1)
    d = np.array([u1 - u0, y1 - y0])
    L = np.linalg.norm(d)
    d /= L
    skala = (L_BADAN + L_RAUT) / L
    t = np.linspace(0, L_BADAN, 160)     # badan bersandar (ujung raut lebih kecil)
    pu = u0 + d[0] * t * 1 / skala * 1
    pu = u0 + d[0] * t
    py = y0 + d[1] * t
    zs = np.where(pu >= 0, z_halaman(np.abs(pu), py, T_R), z_halaman(np.abs(pu), py, T_L, 1.7)) + 0.0035
    # garis penyangga atas (pensil kaku): cari garis dengan semua titik di bawahnya, pusat massa di antara tumpuan
    c = len(t) // 2
    best = None
    for i in range(0, c):
        for j in range(c, len(t)):
            sl = (zs[j] - zs[i]) / (t[j] - t[i])
            line = zs[i] + sl * (t - t[i])
            if np.all(line >= zs - 1e-6):
                h = line[c]
                if best is None or h < best[0]:
                    best = (h, zs[i] - sl * t[i], sl)
    _, z0, sl = best
    ang_z = math.atan2(d[1], d[0])
    ang_y = -math.atan(sl)
    return (u0, y0, z0), ang_z, ang_y


P_PANGKAL = (-560, 1735)
P_UJUNG = (860, 1352)
lok, az, ay = letak_pensil(P_PANGKAL, P_UJUNG)
pensil.location = lok
pensil.rotation_mode = 'XYZ'
pensil.rotation_euler = (0.0, ay, az)
DEPAN.append(pensil)

# ---------------------------------------------------------------- penghapus aus + remah
def mesh_penghapus():
    Lx, Ly, Lz, r = 0.034, 0.0195, 0.0095, 0.0016
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=22, use_grid_fill=True)
    e = np.array([Lx / 2, Ly / 2, Lz / 2])
    b = e - r
    for v in bm.verts:
        p = np.array(v.co) * 2 * e
        q = np.clip(p, -b, b)
        dv = p - q
        n = np.linalg.norm(dv)
        if n > 1e-9:
            p = q + dv / n * r
        x, y, z = p
        # ujung kanan aus: miring dan membulat
        w = max(0.0, (x - (Lx / 2 - 0.009)) / 0.009)
        z_top_cut = Lz / 2 - 0.0042 * w ** 1.6
        if z > 0 and z > z_top_cut - (Lz / 2 - z) * 0.0:
            z = min(z, z_top_cut + (z - Lz / 2) * 0.2)
        x = x - 0.0012 * w ** 2 * (0.5 + z / Lz)
        # sedikit tak rata
        z += 0.00012 * math.sin(x * 900 + y * 500) * (z > 0)
        v.co = (x, y, z + Lz / 2)
    me = bpy.data.meshes.new('Penghapus')
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return me


def bahan_penghapus():
    m, nt, out = bahan('Penghapus')
    tc = nd(nt, 'ShaderNodeTexCoord', -900, 0).outputs['Object']
    sep = nd(nt, 'ShaderNodeSeparateXYZ', -700, 0)
    sambung(nt, tc, sep.inputs[0])
    kotor = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', sep.outputs[0], 0.009), 160.0, clamp=True)
    nz = nd(nt, 'ShaderNodeTexNoise', -700, -300)
    nz.inputs['Scale'].default_value = 400
    sambung(nt, tc, nz.inputs['Vector'])
    mix = nd(nt, 'ShaderNodeMix', 0, 0, data_type='RGBA')
    mix.inputs['A'].default_value = srgb('#ece6dc')
    mix.inputs['B'].default_value = srgb('#8f8b88')
    sambung(nt, mth(nt, 'MULTIPLY', kotor, mth(nt, 'MULTIPLY_ADD', nz.outputs['Fac'], 0.6, 0.55)), mix.inputs['Factor'])
    p = principled(nt, out, **{'Roughness': 0.62, 'Subsurface Weight': 0.25, 'Subsurface Radius': (0.002, 0.0018, 0.0015), 'Subsurface Scale': 1.0})
    sambung(nt, mix.outputs['Result'], p.inputs['Base Color'])
    bp = nd(nt, 'ShaderNodeBump', 200, -300)
    bp.inputs['Strength'].default_value = 0.08
    sambung(nt, nz.outputs['Fac'], bp.inputs['Height'])
    sambung(nt, bp.outputs['Normal'], p.inputs['Normal'])
    return m


P_HAPUS = (2090, 875)
SUDUT_HAPUS = math.radians(-22)
pu_, py_ = px_ke_lokal(*P_HAPUS)
penghapus = obj_baru('Penghapus', mesh_penghapus(), buku)
penghapus.location = (pu_, py_, float(z_halaman(pu_, py_, T_R)) + 0.00003)
penghapus.rotation_euler = (0, 0, SUDUT_HAPUS)
penghapus.data.materials.append(bahan_penghapus())
DEPAN.append(penghapus)

m_remah, nt, out = bahan('Remah')
principled(nt, out, **{'Base Color': srgb('#dccdc8'), 'Roughness': 0.85, 'Subsurface Weight': 0.2})   # v8: warna karet penghapus (abu merah muda), bukan bintik gelap
rng = Acak(2026)
REMAH_PX = []
for k in range(14):           # v8: mengumpul di dekat ujung aus penghapus, ukuran dan bentuk beragam
    ang = SUDUT_HAPUS + rng.normal(0, 0.45)
    rr = rng.uniform(262, 370)
    xx_, yy_ = P_HAPUS[0] + rr * math.cos(ang) * 1.0, P_HAPUS[1] - rr * math.sin(ang) * 1.0
    if yy_ < 1010 and len(REMAH_PX) < 9:   # jangan sampai ke sudut secarik
        REMAH_PX.append((xx_, yy_))
# v8: remah di dekat soal 2 dibuang (terbaca sebagai bintik kotor)
remah_obj = []
for k, (x_, y_) in enumerate(REMAH_PX):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
    sk_ = rng.uniform(0.45, 1.4)
    ln = rng.uniform(0.0018, 0.0034) * sk_
    rd = rng.uniform(0.00050, 0.00080) * (0.6 + 0.4 * sk_)
    lengk = rng.uniform(-0.9, 0.9)
    for v in bm.verts:
        x, y, z = v.co
        y = y + lengk * (x * x - 0.5) * 0.6   # gulungan karet melengkung, tidak seragam
        tw = x * 2.0
        v.co = (x * ln / 2, (y * math.cos(tw) - z * math.sin(tw)) * rd * rng.uniform(0.9, 1.1), (y * math.sin(tw) + z * math.cos(tw)) * rd * 0.85)
    me = bpy.data.meshes.new(f'Remah{k}')
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = obj_baru(f'Remah{k}', me, buku)
    u, y = px_ke_lokal(x_, y_)
    ob.location = (u, y, float(z_halaman(u, y, T_R)) + rd * 0.8)
    ob.rotation_euler = (0, 0, rng.uniform(0, math.pi))
    ob.data.materials.append(m_remah)
    ob.visible_shadow = False   # v8: tanpa bayangan jatuh, supaya tidak terbaca sebagai bintik gelap
    remah_obj.append(ob)
DEPAN += remah_obj

# ---------------------------------------------------------------- meja kayu bercat biru tua
def bahan_meja():
    """Papan kayu memanjang (arah x) bercat biru tua: serat, sambungan papan, cat aus, kilap halus."""
    m, nt, out = bahan('MejaCatBiru')
    tc = nd(nt, 'ShaderNodeTexCoord', -2000, 0).outputs['Object']   # objek di (0.1, 0.1): y_dunia = y_obj + 0.1
    xyz = nd(nt, 'ShaderNodeSeparateXYZ', -1800, 0)
    sambung(nt, tc, xyz.inputs[0])
    X, Y = xyz.outputs[0], xyz.outputs[1]
    LEBAR = float(arg('papan', '0.105'))
    q = mth(nt, 'DIVIDE', mth(nt, 'ADD', Y, 0.125), LEBAR)          # sambungan di y_dunia = -0.025 + k*LEBAR
    idx = mth(nt, 'FLOOR', q)
    fr = mth(nt, 'SUBTRACT', q, idx)
    dsam = mth(nt, 'MULTIPLY', mth(nt, 'MINIMUM', fr, mth(nt, 'SUBTRACT', 1.0, fr)), LEBAR)   # jarak ke sambungan (m)
    alur = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', dsam, 1 / 0.0011, clamp=True))        # alur sambungan ~2 mm
    tepi_papan = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', dsam, 1 / 0.010, clamp=True))  # 1 cm dekat sambungan
    wn = nd(nt, 'ShaderNodeTexWhiteNoise', -1500, 400, noise_dimensions='1D')
    sambung(nt, idx, wn.inputs['W'])
    acak = wn.outputs['Value']                                       # nada & fase per papan
    # koordinat serat: memanjang di x, fase acak per papan
    cv = nd(nt, 'ShaderNodeCombineXYZ', -1300, 200)
    sambung(nt, mth(nt, 'MULTIPLY', X, float(arg('serat_x', '0.07'))), cv.inputs[0])
    sambung(nt, mth(nt, 'ADD', Y, mth(nt, 'MULTIPLY', acak, 0.37)), cv.inputs[1])
    sambung(nt, mth(nt, 'MULTIPLY', acak, 3.0), cv.inputs[2])
    serat = nd(nt, 'ShaderNodeTexWave', -1100, 200, wave_type='BANDS', bands_direction='Y')
    serat.inputs['Scale'].default_value = float(arg('serat_skala', '55'))
    serat.inputs['Distortion'].default_value = float(arg('serat_distorsi', '3.5'))
    serat.inputs['Detail'].default_value = 6.0
    serat.inputs['Detail Scale'].default_value = float(arg('serat_ds', '3.0'))
    serat.inputs['Detail Roughness'].default_value = 0.7
    sambung(nt, cv.outputs[0], serat.inputs['Vector'])
    garis = mth(nt, 'POWER', serat.outputs['Fac'], 4.0)              # garis serat tipis lebih gelap
    cp = nd(nt, 'ShaderNodeCombineXYZ', -1300, -200)
    sambung(nt, mth(nt, 'MULTIPLY', X, 10.0), cp.inputs[0])
    sambung(nt, mth(nt, 'MULTIPLY', Y, 700.0), cp.inputs[1])
    pori = nd(nt, 'ShaderNodeTexNoise', -1100, -200)
    pori.inputs['Scale'].default_value = 1.0
    pori.inputs['Detail'].default_value = 4.0
    sambung(nt, cp.outputs[0], pori.inputs['Vector'])
    luas = nd(nt, 'ShaderNodeTexNoise', -1100, 600)
    luas.inputs['Scale'].default_value = 4.0
    luas.inputs['Detail'].default_value = 2.0
    sambung(nt, tc, luas.inputs['Vector'])
    # gores memanjang (cat aus), jarang
    cg = nd(nt, 'ShaderNodeCombineXYZ', -1300, -500)
    sambung(nt, mth(nt, 'MULTIPLY', X, 4.0), cg.inputs[0])
    sambung(nt, mth(nt, 'MULTIPLY', Y, 1400.0), cg.inputs[1])
    gn = nd(nt, 'ShaderNodeTexNoise', -1100, -500)
    gn.inputs['Scale'].default_value = 1.0
    gn.inputs['Detail'].default_value = 2.0
    sambung(nt, cg.outputs[0], gn.inputs['Vector'])
    gores_ = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', gn.outputs['Fac'], 0.66), 12.0, clamp=True)
    jarang = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', luas.outputs['Fac'], 0.5), 6.0, clamp=True)
    gores_ = mth(nt, 'MULTIPLY', gores_, jarang)
    # cat aus: dekat sambungan & bercak halus
    an = nd(nt, 'ShaderNodeTexNoise', -1100, 900)
    an.inputs['Scale'].default_value = 60.0
    an.inputs['Detail'].default_value = 8.0
    an.inputs['Roughness'].default_value = 0.7
    sambung(nt, tc, an.inputs['Vector'])
    aus = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', mth(nt, 'ADD', an.outputs['Fac'], mth(nt, 'MULTIPLY', tepi_papan, 0.06)), 0.72), 8.0, clamp=True)
    # warna
    t_ = mth(nt, 'ADD', mth(nt, 'MULTIPLY', luas.outputs['Fac'], 0.35), mth(nt, 'ADD', mth(nt, 'MULTIPLY', acak, 0.30), mth(nt, 'MULTIPLY', pori.outputs['Fac'], 0.20)))
    rp = nd(nt, 'ShaderNodeValToRGB', -500, 300)
    rp.color_ramp.elements[0].position = 0.15
    rp.color_ramp.elements[0].color = srgb(arg('meja_c0', '#0b1d4d'))
    rp.color_ramp.elements[1].position = 0.85
    rp.color_ramp.elements[1].color = srgb(arg('meja_c1', '#16306e'))
    sambung(nt, t_, rp.inputs[0])
    gelap = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'ADD', mth(nt, 'MULTIPLY', garis, float(arg('serat_gelap', '0.42'))), mth(nt, 'ADD', mth(nt, 'MULTIPLY', alur, 0.75), mth(nt, 'MULTIPLY', tepi_papan, 0.10))))
    m1 = nd(nt, 'ShaderNodeMix', -200, 300, data_type='RGBA', blend_type='MULTIPLY')
    m1.inputs['Factor'].default_value = 1.0
    sambung(nt, rp.outputs['Color'], m1.inputs['A'])
    cg_ = nd(nt, 'ShaderNodeCombineColor', -400, 0)
    for k_ in range(3):
        sambung(nt, gelap, cg_.inputs[k_])
    sambung(nt, cg_.outputs[0], m1.inputs['B'])
    m2 = nd(nt, 'ShaderNodeMix', 0, 300, data_type='RGBA')
    sambung(nt, mth(nt, 'MAXIMUM', mth(nt, 'MULTIPLY', aus, 0.35), mth(nt, 'MULTIPLY', gores_, 0.40)), m2.inputs['Factor'])
    sambung(nt, m1.outputs['Result'], m2.inputs['A'])
    m2.inputs['B'].default_value = srgb('#2c4783')                 # lapisan cat lama yang lebih terang
    p = principled(nt, out, **{'Specular IOR Level': 0.5})
    sambung(nt, m2.outputs['Result'], p.inputs['Base Color'])
    rough = mth(nt, 'ADD', mth(nt, 'MULTIPLY', luas.outputs['Fac'], 0.14), float(arg('meja_kasar', '0.28')))
    rough = mth(nt, 'ADD', rough, mth(nt, 'ADD', mth(nt, 'MULTIPLY', aus, 0.3), mth(nt, 'MULTIPLY', alur, 0.4)))
    rough = mth(nt, 'ADD', rough, mth(nt, 'MULTIPLY', garis, 0.08))
    sambung(nt, rough, p.inputs['Roughness'])
    tinggi = mth(nt, 'ADD', mth(nt, 'MULTIPLY', serat.outputs['Fac'], 0.35), mth(nt, 'MULTIPLY', pori.outputs['Fac'], 0.25))
    tinggi = mth(nt, 'SUBTRACT', tinggi, mth(nt, 'ADD', mth(nt, 'MULTIPLY', alur, 2.5), mth(nt, 'ADD', mth(nt, 'MULTIPLY', gores_, 0.4), mth(nt, 'MULTIPLY', aus, 0.3))))
    bp = nd(nt, 'ShaderNodeBump', 300, -300)
    bp.inputs['Strength'].default_value = float(arg('meja_bump', '0.35'))
    bp.inputs['Distance'].default_value = 0.0004
    sambung(nt, tinggi, bp.inputs['Height'])
    sambung(nt, bp.outputs['Normal'], p.inputs['Normal'])
    return m



def bahan_meja_v8():
    """v8: permukaan meja bercat biru tua, TANPA serat kayu dan tanpa papan. Variasi nada luas tak berpola,
    bintik halus acak, kilap tidak rata (bekas usap) supaya genangan cahaya lampu jatuh alami."""
    m, nt, out = bahan('MejaV8')
    tc = nd(nt, 'ShaderNodeTexCoord', -2000, 0).outputs['Object']
    luas = nd(nt, 'ShaderNodeTexNoise', -1400, 700)
    luas.inputs['Scale'].default_value = float(arg('m8_luas', '2.0'))
    luas.inputs['Detail'].default_value = 3.0
    luas.inputs['Roughness'].default_value = 0.55
    sambung(nt, tc, luas.inputs['Vector'])
    sedang = nd(nt, 'ShaderNodeTexNoise', -1400, 350)
    sedang.inputs['Scale'].default_value = 13.0
    sedang.inputs['Detail'].default_value = 5.0
    sedang.inputs['Roughness'].default_value = 0.6
    sambung(nt, tc, sedang.inputs['Vector'])
    halus = nd(nt, 'ShaderNodeTexNoise', -1400, 0)
    halus.inputs['Scale'].default_value = 1400.0
    halus.inputs['Detail'].default_value = 1.0
    sambung(nt, tc, halus.inputs['Vector'])
    usap = nd(nt, 'ShaderNodeTexNoise', -1400, -350)
    usap.inputs['Scale'].default_value = 5.0
    usap.inputs['Detail'].default_value = 6.0
    usap.inputs['Distortion'].default_value = 0.8
    sambung(nt, tc, usap.inputs['Vector'])
    kulit = nd(nt, 'ShaderNodeTexNoise', -1400, -700)
    kulit.inputs['Scale'].default_value = 420.0
    kulit.inputs['Detail'].default_value = 2.0
    sambung(nt, tc, kulit.inputs['Vector'])
    t_ = mth(nt, 'ADD', mth(nt, 'MULTIPLY', luas.outputs['Fac'], 0.7), mth(nt, 'MULTIPLY', sedang.outputs['Fac'], 0.3))
    rp = nd(nt, 'ShaderNodeValToRGB', -600, 500)
    rp.color_ramp.elements[0].position = 0.32
    rp.color_ramp.elements[0].color = srgb(arg('m8_c0', '#0a1a3e'))
    rp.color_ramp.elements[1].position = 0.70
    rp.color_ramp.elements[1].color = srgb(arg('m8_c1', '#14306a'))
    sambung(nt, t_, rp.inputs[0])
    bint = mth(nt, 'MULTIPLY_ADD', halus.outputs['Fac'], 0.16, 0.92)
    cb = nd(nt, 'ShaderNodeCombineColor', -400, 100)
    for k_ in range(3):
        sambung(nt, bint, cb.inputs[k_])
    mx = nd(nt, 'ShaderNodeMix', -200, 400, data_type='RGBA', blend_type='MULTIPLY')
    mx.inputs['Factor'].default_value = 1.0
    sambung(nt, rp.outputs['Color'], mx.inputs['A'])
    sambung(nt, cb.outputs[0], mx.inputs['B'])
    p = principled(nt, out, **{'Specular IOR Level': float(arg('m8_spek', '0.5'))})
    sambung(nt, mx.outputs['Result'], p.inputs['Base Color'])
    lic = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', usap.outputs['Fac'], 0.52), 3.5, clamp=True)
    rough = mth(nt, 'ADD', float(arg('m8_kasar', '0.40')), mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', sedang.outputs['Fac'], 0.5), 0.22))
    rough = mth(nt, 'SUBTRACT', rough, mth(nt, 'MULTIPLY', lic, 0.14))
    sambung(nt, rough, p.inputs['Roughness'])
    tinggi = mth(nt, 'ADD', mth(nt, 'MULTIPLY', halus.outputs['Fac'], 0.6), mth(nt, 'MULTIPLY', kulit.outputs['Fac'], 0.4))
    bp = nd(nt, 'ShaderNodeBump', 300, -300)
    bp.inputs['Strength'].default_value = float(arg('m8_bump', '0.10'))
    bp.inputs['Distance'].default_value = 0.0002
    sambung(nt, tinggi, bp.inputs['Height'])
    sambung(nt, bp.outputs['Normal'], p.inputs['Normal'])
    return m


def bahan_meja_v8b():
    """v8b (Dex: "the amazing texture is what makes a great picture"): meja sekolah bercat biru tua yang sudah dipakai.
    Semua dari noise prosedural 3D (tidak ada gambar, tidak berulang, tanpa serat kayu, tanpa kuas):
    - nada luas + sedang (cat tidak rata), - bekas aus (cat lebih muda/pudar di bercak acak),
    - kulit jeruk cat (bump halus), - goresan mikro ke banyak arah (noise yang direntang 4 arah acak, sangat tipis),
    - noda usap (kilap tidak rata), - debu halus terang yang jarang."""
    m, nt, out = bahan('MejaV8b')
    tc = nd(nt, 'ShaderNodeTexCoord', -2400, 0).outputs['Object']

    def noise(skala, detail=2.0, kasar=0.5, dist=0.0, vec=None, y=0):
        n = nd(nt, 'ShaderNodeTexNoise', -1800, y)
        n.inputs['Scale'].default_value = skala
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = kasar
        n.inputs['Distortion'].default_value = dist
        sambung(nt, vec if vec is not None else tc, n.inputs['Vector'])
        return n.outputs['Fac']

    luas = noise(1.6, 3, 0.55, y=900)
    sedang = noise(11.0, 5, 0.6, y=700)
    aus_n = noise(float(arg('m8_aus_sk', '22.0')), 6, 0.68, 0.5, y=500)
    usap = noise(4.0, 6, 0.6, 0.9, y=300)
    kulit = noise(900.0, 2, 0.5, y=100)
    debu_n = noise(2600.0, 0, 0.5, y=-100)
    # goresan mikro: noise direntang tajam di 4 arah acak, dijumlah (tidak ada satu arah dominan -> bukan serat)
    gores_tot = None
    for k_, ang in enumerate((0.35, 1.45, 2.3, 2.95)):
        mr = nd(nt, 'ShaderNodeMapping', -2200, -400 - k_ * 180)      # putar dulu ...
        mr.inputs['Rotation'].default_value = (0, 0, ang)
        mr.inputs['Location'].default_value = (k_ * 0.37, k_ * 0.91, k_ * 0.13)
        sambung(nt, tc, mr.inputs['Vector'])
        mp = nd(nt, 'ShaderNodeMapping', -2100, -400 - k_ * 180)      # ... baru direntang: arah goresan ikut berputar
        mp.inputs['Scale'].default_value = (4.0, 700.0, 1.0)
        sambung(nt, mr.outputs['Vector'], mp.inputs['Vector'])
        g = noise(1.0, 1, 0.5, vec=mp.outputs['Vector'], y=-400 - k_ * 180)
        jar = noise(float(arg('m8_gjar', '26.0')) + 3 * k_, 2, 0.5, y=-1200 - k_ * 120)   # potong goresan jadi pendek-pendek
        gk = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', g, 0.66), 9.0, clamp=True),
                 mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', jar, 0.60), 8.0, clamp=True))
        gores_tot = gk if gores_tot is None else mth(nt, 'MAXIMUM', gores_tot, gk)
    aus = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', mth(nt, 'ADD', aus_n, mth(nt, 'MULTIPLY', luas, 0.12)), float(arg('m8_aus_amb', '0.66'))), 16.0, clamp=True)   # serpihan cat bertepi tegas
    debu_kel = noise(9.0, 3, 0.6, y=-250)   # debu mengumpul di beberapa tempat saja
    debu = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', debu_n, float(arg('m8_debu_amb', '0.80'))), 14.0, clamp=True),
               mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', debu_kel, 0.55), 5.0, clamp=True))
    petak = noise(float(arg('m8_petak', '9.0')), 4, 0.55, y=1100)   # petak nada 4-12 cm
    t_ = mth(nt, 'ADD', mth(nt, 'MULTIPLY', luas, 0.45), mth(nt, 'ADD', mth(nt, 'MULTIPLY', sedang, 0.2), mth(nt, 'MULTIPLY', petak, 0.35)))
    rp = nd(nt, 'ShaderNodeValToRGB', -900, 600)
    rp.color_ramp.elements[0].position = 0.30
    rp.color_ramp.elements[0].color = srgb(arg('m8_c0', '#08152f'))
    rp.color_ramp.elements[1].position = 0.72
    rp.color_ramp.elements[1].color = srgb(arg('m8_c1', '#17367a'))
    sambung(nt, t_, rp.inputs[0])
    m1 = nd(nt, 'ShaderNodeMix', -600, 600, data_type='RGBA')
    sambung(nt, mth(nt, 'MULTIPLY', aus, float(arg('m8_aus', '0.55'))), m1.inputs['Factor'])
    sambung(nt, rp.outputs['Color'], m1.inputs['A'])
    m1.inputs['B'].default_value = srgb(arg('m8_aus_c', '#2c3e66'))   # serpihan: biru keabu, tidak kemerahan       # cat pudar/aus lebih muda
    m2 = nd(nt, 'ShaderNodeMix', -400, 600, data_type='RGBA')
    sambung(nt, mth(nt, 'MULTIPLY', gores_tot, float(arg('m8_gores', '0.7'))), m2.inputs['Factor'])
    sambung(nt, m1.outputs['Result'], m2.inputs['A'])
    m2.inputs['B'].default_value = srgb('#4a6aa8')                        # goresan memperlihatkan lapisan cat lebih terang
    m3 = nd(nt, 'ShaderNodeMix', -200, 600, data_type='RGBA')
    sambung(nt, mth(nt, 'MULTIPLY', debu, 0.45), m3.inputs['Factor'])
    sambung(nt, m2.outputs['Result'], m3.inputs['A'])
    m3.inputs['B'].default_value = srgb('#9aa6bd')                        # debu
    bint = mth(nt, 'MULTIPLY_ADD', kulit, 0.14, 0.93)
    cb = nd(nt, 'ShaderNodeCombineColor', -200, 300)
    for k_ in range(3):
        sambung(nt, bint, cb.inputs[k_])
    m4 = nd(nt, 'ShaderNodeMix', 0, 600, data_type='RGBA', blend_type='MULTIPLY')
    m4.inputs['Factor'].default_value = 1.0
    sambung(nt, m3.outputs['Result'], m4.inputs['A'])
    sambung(nt, cb.outputs[0], m4.inputs['B'])
    p = principled(nt, out, **{'Specular IOR Level': float(arg('m8_spek', '0.55'))})
    sambung(nt, m4.outputs['Result'], p.inputs['Base Color'])
    lic = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', usap, 0.48), 3.0, clamp=True)
    rough = mth(nt, 'ADD', float(arg('m8_kasar', '0.32')), mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', sedang, 0.5), 0.2))
    rough = mth(nt, 'SUBTRACT', rough, mth(nt, 'MULTIPLY', lic, float(arg('m8_lic', '0.20'))))
    rough = mth(nt, 'ADD', rough, mth(nt, 'ADD', mth(nt, 'MULTIPLY', aus, 0.22), mth(nt, 'MULTIPLY', debu, 0.3)))
    sambung(nt, rough, p.inputs['Roughness'])
    tinggi = mth(nt, 'ADD', mth(nt, 'MULTIPLY', kulit, 0.55), mth(nt, 'SUBTRACT', mth(nt, 'MULTIPLY', aus, 0.25), mth(nt, 'MULTIPLY', gores_tot, 0.6)))
    bp = nd(nt, 'ShaderNodeBump', 300, -300)
    bp.inputs['Strength'].default_value = float(arg('m8_bump', '0.14'))
    bp.inputs['Distance'].default_value = 0.0002
    sambung(nt, tinggi, bp.inputs['Height'])
    sambung(nt, bp.outputs['Normal'], p.inputs['Normal'])
    return m

bpy.ops.mesh.primitive_plane_add(size=2.4, location=(0.1, 0.1, 0.0))
meja = bpy.context.active_object
meja.name = 'Meja'
meja.data.materials.append({'v8': bahan_meja_v8, 'v8b': bahan_meja_v8b}.get(arg('meja', 'v8'), bahan_meja)())

# ---------------------------------------------------------------- kamera (dipecahkan supaya komposisi pas)
cam_d = bpy.data.cameras.new('Kamera')
cam = obj_baru('Kamera', cam_d)
sc.camera = cam
LENSA = float(arg('lensa', '80'))
TILT = math.radians(float(arg('tilt', '14')))
cam_d.lens = LENSA
cam_d.sensor_fit = 'AUTO'
cam_d.sensor_width = 36
cam_d.clip_start = 0.02
cam_d.clip_end = 20
sc.render.resolution_x = W_IMG
sc.render.resolution_y = H_IMG
sc.render.resolution_percentage = SKALA
sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1
bpy.context.view_layer.update()


def ke_dunia(u, y, z):
    return buku.matrix_world @ Vector((u, y, z))


def proyeksi(p):
    v = world_to_camera_view(sc, cam, p)
    return v.x * W_IMG, (1 - v.y) * H_IMG


def pasang_kamera(tx, ty, D):
    tx, ty, D = float(tx), float(ty), float(D)
    vd = Vector((0, math.sin(TILT), -math.cos(TILT)))
    cam.location = Vector((tx, ty, 0)) - D * vd
    cam.rotation_euler = (TILT, 0, 0)
    bpy.context.view_layer.update()


P_LIPAT = ke_dunia(0, Hm * 0.5, ZF + 0.0015)
P_BAWAH = ke_dunia(Wm * 0.55, 0, T_R)
P_ATAS = ke_dunia(Wm * 0.55, Hm, T_R)
TARGET = np.array([float(arg('lipat_x', '250')), float(arg('bawah_y', '2830')), float(arg('atas_y', '-24'))])


def galat(v):
    pasang_kamera(*v)
    return np.array([proyeksi(P_LIPAT)[0], proyeksi(P_BAWAH)[1], proyeksi(P_ATAS)[1]]) - TARGET


v = np.array([0.11, 0.03, 0.95])
for it in range(12):
    g = galat(v)
    J = np.zeros((3, 3))
    for k in range(3):
        dv = np.zeros(3)
        dv[k] = 1e-4
        J[:, k] = (galat(v + dv) - g) / 1e-4
    v = v - np.linalg.solve(J, g)
    if np.abs(g).max() < 0.5:
        break
pasang_kamera(*v)
print('KAMERA target/jarak', v, 'galat px', galat(v))
pasang_kamera(*v)

# fokus di soal 2 (88 / 68)
s2 = tata['soal']['1']
fu, fy = px_ke_lokal(s2[0] + s2[2] * 0.3, s2[1] - 35)
fokus = obj_baru('FokusSoal2', None, buku)
fokus.location = (fu, fy, float(z_halaman(fu, fy, T_R)))
cam_d.dof.use_dof = True
cam_d.dof.focus_object = fokus
cam_d.dof.aperture_fstop = float(arg('fstop', '16'))
cam_d.dof.aperture_blades = 7
cam_d.dof.aperture_rotation = math.radians(12)

# ---------------------------------------------------------------- lampu meja (kiri atas)
def bahan_lampu():
    luar, nt, out = bahan('KapLuar')
    p = principled(nt, out, **{'Base Color': (0.018, 0.019, 0.022, 1), 'Metallic': 0.85, 'Roughness': 0.33, 'Coat Weight': 0.4, 'Coat Roughness': 0.08})
    tc = nd(nt, 'ShaderNodeTexCoord', -900, 0).outputs['Object']
    nz = nd(nt, 'ShaderNodeTexNoise', -700, 0)
    nz.inputs['Scale'].default_value = 300
    sambung(nt, tc, nz.inputs['Vector'])
    bp = nd(nt, 'ShaderNodeBump', 200, -300)
    bp.inputs['Strength'].default_value = 0.03
    sambung(nt, nz.outputs['Fac'], bp.inputs['Height'])
    sambung(nt, bp.outputs['Normal'], p.inputs['Normal'])

    dalam, nt, out = bahan('KapDalam')
    bb = nd(nt, 'ShaderNodeBlackbody', -600, 200)
    bb.inputs['Temperature'].default_value = 2600
    em = nd(nt, 'ShaderNodeEmission', -200, 200)
    sambung(nt, bb.outputs[0], em.inputs['Color'])
    tcd = nd(nt, 'ShaderNodeTexCoord', -900, 0).outputs['Object']
    sepd = nd(nt, 'ShaderNodeSeparateXYZ', -700, 0)
    sambung(nt, tcd, sepd.inputs[0])
    gradd = mth(nt, 'MULTIPLY', sepd.outputs[2], 1 / 0.09, clamp=True)        # makin dalam makin terang (dekat bohlam)
    sambung(nt, mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY_ADD', mth(nt, 'POWER', gradd, 1.5), 0.85, 0.15), float(arg('dalam', '12'))), em.inputs['Strength'])
    df = nd(nt, 'ShaderNodeBsdfDiffuse', -200, -100)
    df.inputs['Color'].default_value = (0.8, 0.78, 0.72, 1)
    lp = nd(nt, 'ShaderNodeLightPath', -400, 500)
    mx = nd(nt, 'ShaderNodeMixShader', 300, 0)
    sambung(nt, lp.outputs['Is Camera Ray'], mx.inputs[0])
    sambung(nt, df.outputs[0], mx.inputs[1])
    sambung(nt, em.outputs[0], mx.inputs[2])
    sambung(nt, mx.outputs[0], out.inputs['Surface'])

    bibir, nt, out = bahan('KapBibir')
    bb = nd(nt, 'ShaderNodeBlackbody', -600, 200)
    bb.inputs['Temperature'].default_value = 2600
    em = nd(nt, 'ShaderNodeEmission', -200, 200)
    sambung(nt, bb.outputs[0], em.inputs['Color'])
    em.inputs['Strength'].default_value = float(arg('bibir', '8'))
    gl = nd(nt, 'ShaderNodeBsdfPrincipled', -200, -200)
    gl.inputs['Base Color'].default_value = (0.05, 0.05, 0.055, 1)
    gl.inputs['Metallic'].default_value = 0.9
    gl.inputs['Roughness'].default_value = 0.25
    lp = nd(nt, 'ShaderNodeLightPath', -400, 500)
    mx = nd(nt, 'ShaderNodeMixShader', 300, 0)
    sambung(nt, lp.outputs['Is Camera Ray'], mx.inputs[0])
    sambung(nt, gl.outputs[0], mx.inputs[1])
    sambung(nt, em.outputs[0], mx.inputs[2])
    sambung(nt, mx.outputs[0], out.inputs['Surface'])

    bohlam, nt, out = bahan('Bohlam')
    bb = nd(nt, 'ShaderNodeBlackbody', -600, 200)
    bb.inputs['Temperature'].default_value = 2900
    em = nd(nt, 'ShaderNodeEmission', -200, 200)
    sambung(nt, bb.outputs[0], em.inputs['Color'])
    em.inputs['Strength'].default_value = float(arg('bohlam', '60'))
    sambung(nt, em.outputs[0], out.inputs['Surface'])
    return luar, dalam, bibir, bohlam


m_luar, m_dalam, m_bibir, m_bohlam = bahan_lampu()
lampu = obj_baru('Lampu', None)
LAMPU_POS = Vector(tuple(float(v_) for v_ in arg('lampu_pos', '0.016,0.124,0.12').split(',')))
LAMPU_AIM = Vector(tuple(float(v_) for v_ in arg('lampu_aim', '0.114,0.153,0.0').split(',')))
arah_lampu = (LAMPU_AIM - LAMPU_POS).normalized()     # arah sorot cahaya sebenarnya (ke tengah halaman)
# kap diputar sedikit ke arah kamera supaya bagian dalam kap yang menyala terlihat sebagai sabit (kamera hampir tegak lurus)
_c = (cam.location - LAMPU_POS).normalized()
_w = (_c - arah_lampu.dot(_c) * arah_lampu).normalized()
_phi = math.acos(max(-1, min(1, arah_lampu.dot(_c)))) - math.acos(float(arg('lampu_hadap', '0.30')))
arah_kap = (math.cos(_phi) * arah_lampu + math.sin(_phi) * _w).normalized()
lampu.location = LAMPU_POS
lampu.rotation_mode = 'QUATERNION'
lampu.rotation_quaternion = arah_kap.to_track_quat('-Z', 'Y')
lampu.scale = (float(arg('lampu_skala', '0.5')),) * 3

# profil kap (r, z): bukaan di z=0, leher di atas
prof = [(0.0668, -0.0016), (0.0692, 0.0010), (0.0676, 0.0036), (0.0640, 0.0120), (0.0580, 0.0300), (0.0490, 0.0520),
        (0.0380, 0.0740), (0.0270, 0.0920), (0.0195, 0.1040), (0.0180, 0.1180)]
bm = bmesh.new()
NS = 72
ringv = []
for k in range(NS):
    t = 2 * math.pi * k / NS
    ringv.append([bm.verts.new((r * math.cos(t), r * math.sin(t), z)) for (r, z) in prof])
for k in range(NS):
    a, b = ringv[k], ringv[(k + 1) % NS]
    for j in range(len(prof) - 1):
        f = bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
        f.smooth = True
        f.material_index = 2 if j == 0 else 0
me = bpy.data.meshes.new('Kap')
bm.to_mesh(me)
bm.free()
kap = obj_baru('Kap', me, lampu)
for mm in (m_luar, m_dalam, m_bibir):
    kap.data.materials.append(mm)
mod = kap.modifiers.new('tebal', 'SOLIDIFY')
mod.thickness = float(arg('kap_tebal', '0.0012'))
mod.offset = -1.0
mod.material_offset = 1
mod.material_offset_rim = 2
mod.use_flip_normals = False
# arah normal kap: pastikan sisi luar memakai m_luar (cek: normal mesh menghadap luar setelah recalc)

bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.022)
bohlam = bpy.context.active_object
bohlam.name = 'Bohlam'
bohlam.parent = lampu
bohlam.location = (0, 0, float(arg('bohlam_z', '0.048')))
bohlam.scale = (1, 1, 1.1)
bohlam.data.materials.append(m_bohlam)
bohlam.visible_diffuse = False
bohlam.visible_shadow = False
bohlam.visible_transmission = False
bohlam.visible_volume_scatter = False
for poly in bohlam.data.polygons:
    poly.use_smooth = True

# lengan lampu keluar bingkai
leher = lampu.matrix_world @ Vector((0, 0, 0.118)) if False else None
bpy.context.view_layer.update()
leher = lampu.matrix_world @ Vector((0, 0, 0.12))
arah_lengan = Vector((-0.55, 0.45, 0.70)).normalized()
ujung_lengan = leher + arah_lengan * 0.40
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0065, depth=(ujung_lengan - leher).length, location=(leher + ujung_lengan) / 2)
lengan = bpy.context.active_object
lengan.name = 'Lengan'
lengan.rotation_mode = 'QUATERNION'
lengan.rotation_quaternion = (ujung_lengan - leher).normalized().to_track_quat('Z', 'Y')
lengan.data.materials.append(m_luar)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.012, location=leher)
sendi = bpy.context.active_object
sendi.name = 'Sendi'
sendi.data.materials.append(m_luar)
for o in (lengan, sendi):
    for poly in o.data.polygons:
        poly.use_smooth = True
if arg('lampu', '0') == '1':
    DEPAN += [kap, bohlam, lengan, sendi]
else:
    # revisi 29 Nov: kepala lampu tidak meyakinkan dari sudut kamera hampir tegak -> geometri dikeluarkan, cahayanya tetap
    for o_ in (kap, bohlam, lengan, sendi):
        o_.hide_render = True

# lampu sorot = cahaya lampu meja. Diletakkan di atas sudut kiri-atas halaman (di gambar: arah lampu yang tampak
# di kiri atas), inti genangan diarahkan ke soal 1-3 dan nilai 40; ditambah limpahan lebar redup dari titik yang sama.
def lampu_spot(nama, daya, kerucut, sasaran, radius=0.016):
    d_ = bpy.data.lights.new(nama, 'SPOT')
    d_.energy = daya
    d_.spot_size = math.radians(kerucut)
    d_.spot_blend = 1.0
    d_.shadow_soft_size = radius
    try:
        d_.use_temperature = True
        d_.temperature = float(arg('kelvin', '3000'))
    except Exception:
        d_.color = (1.0, 0.54, 0.22)
    o_ = obj_baru(nama, d_)
    o_.location = SOROT_POS
    o_.rotation_mode = 'QUATERNION'
    o_.rotation_quaternion = (sasaran - SOROT_POS).normalized().to_track_quat('-Z', 'Y')
    return o_


SOROT_POS = Vector(tuple(float(v_) for v_ in arg('sorot_pos', '0.005,0.165,0.19').split(',')))
spot = lampu_spot('LampuSorot', float(arg('daya', '2.4')), float(arg('kerucut', '105')), LAMPU_AIM)
limpah = lampu_spot('LampuLimpah', float(arg('limpah', '1.6')), float(arg('kerucut_limpah', '150')),
                    Vector(tuple(float(v_) for v_ in arg('limpah_aim', '0.11,-0.04,0').split(','))), 0.03)
for o in (kap, lengan, sendi):
    o.visible_shadow = False     # kap tidak memotong cahaya

# penyorot hangat kecil untuk tepi tumpukan halaman (light linking: hanya mengenai tumpukan, meja tidak)
tepi_d = bpy.data.lights.new('PenyorotTepi', 'AREA')
tepi_d.shape = 'RECTANGLE'
tepi_d.size, tepi_d.size_y = 0.6, 0.05
tepi_d.energy = float(arg('tepi', '0.35'))
try:
    tepi_d.use_temperature = True
    tepi_d.temperature = 3200
except Exception:
    tepi_d.color = (1.0, 0.7, 0.45)
tepi_l = obj_baru('PenyorotTepi', tepi_d)
tepi_l.location = ke_dunia(Wm * 0.45, -0.22, 0.03) if False else (buku.matrix_world @ Vector((Wm * 0.45, -0.22, 0.035)))
tepi_l.rotation_mode = 'QUATERNION'
tepi_l.rotation_quaternion = ((buku.matrix_world @ Vector((Wm * 0.45, 0.0, 0.004))) - tepi_l.location).normalized().to_track_quat('-Z', 'Y')
kol_tepi = bpy.data.collections.new('PenerimaTepi')
for o_ in (tk, tkr):
    kol_tepi.objects.link(o_)
try:
    tepi_l.light_linking.receiver_collection = kol_tepi
    print('light linking tepi ok')
except Exception as e:
    print('light linking gagal', e)
    tepi_d.energy = 0.0

# cahaya biru lembut khusus meja (light linking: hanya meja) supaya serat kayu tetap samar terlihat di zona teks
mj_d = bpy.data.lights.new('CahayaMeja', 'AREA')
mj_d.shape = 'DISK'
mj_d.size = 1.2
mj_d.energy = float(arg('cahaya_meja', '3.2'))
mj_d.color = (0.62, 0.74, 1.0)
mj_l = obj_baru('CahayaMeja', mj_d)
mj_l.location = Vector(tuple(float(v_) for v_ in arg('meja_l_pos', '0.10,-0.02,1.4').split(',')))
mj_l.rotation_mode = 'QUATERNION'
mj_l.rotation_quaternion = (Vector((0.10, -0.08, 0.0)) - mj_l.location).normalized().to_track_quat('-Z', 'Y')
kol_meja = bpy.data.collections.new('PenerimaMeja')
kol_meja.objects.link(meja)
try:
    mj_l.light_linking.receiver_collection = kol_meja
    # limpahan hangat dari lampu yang sama, khusus meja: gradasi hangat di bawah buku yang meredup panjang ke bawah
    limpah_meja = lampu_spot('LimpahMeja', float(arg('limpah_meja', '2.2')), 150.0, Vector((0.11, -0.06, 0.0)), 0.03)
    limpah_meja.light_linking.receiver_collection = kol_meja
except Exception as e:
    print('light linking meja gagal', e)
    mj_d.energy = 0.0

# isian biru dingin, sangat redup (dari kanan atas, jauh)
isi_d = bpy.data.lights.new('IsianBiru', 'AREA')
isi_d.shape = 'DISK'
isi_d.size = 1.0
isi_d.energy = float(arg('isian', '0.9'))
isi_d.color = (0.42, 0.60, 1.0)
isi = obj_baru('IsianBiru', isi_d)
isi.location = (0.45, -0.55, 0.55)
isi.rotation_mode = 'QUATERNION'
isi.rotation_quaternion = (Vector((0.1, 0.05, 0)) - isi.location).normalized().to_track_quat('-Z', 'Y')

dunia = bpy.data.worlds.new('Dunia')
sc.world = dunia
try:
    dunia.use_nodes = True
except Exception:
    pass
bg = next(n for n in dunia.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.006, 0.010, 0.024, 1)
bg.inputs['Strength'].default_value = float(arg('dunia', '0.8'))

# ---------------------------------------------------------------- laporan posisi
bpy.context.view_layer.update()


def titik_halaman(px, py, T=T_R):
    u, y = px_ke_lokal(px, py)
    return ke_dunia(u, y, float(z_halaman(u, y, T)))


info = {}
info['soal2_88'] = proyeksi(titik_halaman(s2[0] + 60, s2[1] - 35))
info['soal1_awal'] = proyeksi(titik_halaman(tata['xL'], tata['soal']['0'][1] - 30))
info['nilai40'] = proyeksi(titik_halaman(tata['nilai40'][0], tata['nilai40'][1]))
kt = tata['kurang_teliti']
info['kurang_teliti_kiri_bawah'] = proyeksi(titik_halaman(kt[0], kt[3]))
info['kurang_teliti_kanan_atas'] = proyeksi(titik_halaman(kt[2], kt[1]))
info['secarik_kepala'] = proyeksi(ke_dunia(*slip_ke_lokal(-SW_m / 2 + 0.01, SH_m / 2 - 0.006), float(z_slip(-SW_m / 2 + 0.01, SH_m / 2 - 0.006))))
info['tepi_bawah_kiri'] = proyeksi(ke_dunia(0.002, 0, ZF))
info['tepi_bawah_tengah'] = proyeksi(ke_dunia(Wm * 0.5, 0, T_R))
info['tepi_bawah_kanan'] = proyeksi(ke_dunia(Wm * 0.95, 0, T_R))
info['tepi_bawah_dasar_tengah'] = proyeksi(ke_dunia(Wm * 0.5, 0, 0))
info['ujung_pensil'] = proyeksi(titik_halaman(*P_UJUNG))
info['penghapus'] = proyeksi(titik_halaman(*P_HAPUS))
info['bohlam'] = proyeksi(bohlam.matrix_world.translation)
info['bibir_kap_pusat'] = proyeksi(lampu.matrix_world.translation)
info['halaman_kanan_atas_kanan'] = proyeksi(ke_dunia(Wm, Hm, T_R))
for k_, v_ in info.items():
    print('POS', k_, [round(c, 1) for c in v_])
# arah cahaya untuk komposit judul: dari titik meja di zona teks menuju lampu
cam_inv = cam.matrix_world.inverted()


def sinar_ke_meja(px, py):
    """Titik di meja (z=0) yang terlihat pada piksel (px, py)."""
    f = cam_d.lens / cam_d.sensor_width   # sensor_fit AUTO: sisi terpanjang (tinggi) = 36 mm
    nx = (px / W_IMG - 0.5) * (W_IMG / H_IMG)
    ny = (0.5 - py / H_IMG)
    d_cam = Vector((nx / f, ny / f, -1.0))
    d = (cam.matrix_world.to_3x3() @ d_cam).normalized()
    o = cam.matrix_world.translation
    t = -o.z / d.z
    return o + d * t


pos_lampu = spot.matrix_world.translation
for (px, py) in ((1754, 3300), (1754, 3900), (600, 3500), (2900, 3500)):
    P = sinar_ke_meja(px, py)
    Lv = (pos_lampu - P).normalized()
    Lc = cam_inv.to_3x3() @ Lv
    print('CAHAYA titik_img', (px, py), 'dunia', [round(c, 4) for c in P], 'arah_ke_lampu_dunia', [round(c, 3) for c in Lv],
          'arah_ke_lampu_kamera(x kanan,y atas,z ke kamera)', [round(c, 3) for c in Lc], 'elevasi_deg', round(math.degrees(math.asin(Lv.z)), 1))
print('LAMPU_TAMPAK img', [round(c, 1) for c in proyeksi(lampu.matrix_world.translation)], 'LAMPU posisi_dunia', [round(c, 4) for c in pos_lampu], 'arah_sorot', [round(c, 3) for c in (LAMPU_AIM - pos_lampu).normalized()], 'arah_kap', [round(c, 3) for c in arah_kap], 'img', [round(c, 1) for c in proyeksi(pos_lampu)])
print('KAMERA lokasi', [round(c, 4) for c in cam.location], 'tilt', math.degrees(TILT), 'lensa', LENSA, 'f/', cam_d.dof.aperture_fstop,
      'jarak_fokus', round((fokus.matrix_world.translation - cam.location).length, 4))

# ---------------------------------------------------------------- render
cy = sc.cycles
if DEVICE == 'GPU':
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'HIP'
    pr.refresh_devices()
    for d in pr.devices:
        d.use = d.type == 'HIP'
    cy.device = 'GPU'
    print('GPU', [(d.name, d.use) for d in pr.devices])
else:
    cy.device = 'CPU'
sc.render.threads_mode = 'FIXED'
sc.render.threads = 20
cy.samples = SAMPEL
cy.use_adaptive_sampling = True
cy.adaptive_threshold = float(arg('ambang', '0.015'))
cy.adaptive_min_samples = min(32, SAMPEL)
cy.use_denoising = MODE != 'masker'
try:
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    cy.denoising_prefilter = 'ACCURATE'
    cy.denoising_quality = 'HIGH'
except Exception as e:
    print('denoise opt', e)
cy.max_bounces = 8
cy.diffuse_bounces = 3
cy.glossy_bounces = 3
cy.transmission_bounces = 4
cy.transparent_max_bounces = 8
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.sample_clamp_indirect = 4.0
cy.blur_glossy = 1.0
cy.filter_width = float(arg('filter', '1.0'))
cy.seed = 7
sc.render.film_transparent = MODE == 'masker'
sc.render.use_persistent_data = False

vs = sc.view_settings
try:
    vs.view_transform = arg('vt', 'AgX')
except Exception as e:
    print('VT', e)
for look in (arg('look', 'AgX - High Contrast'), 'Medium High Contrast', 'AgX - High Contrast', 'High Contrast'):
    try:
        vs.look = look
        break
    except Exception:
        continue
vs.exposure = float(arg('eksposur', '-0.6'))
try:
    vs.use_white_balance = True
    vs.white_balance_temperature = float(arg('wb', '4300'))
    vs.white_balance_tint = float(arg('tint', '0'))
except Exception as e:
    print('WB', e)
vs.gamma = 1.0
print('WARNA', vs.view_transform, '|', vs.look, '| eksposur', vs.exposure, '| wb', getattr(vs, 'white_balance_temperature', None))

ims = sc.render.image_settings
ims.file_format = 'PNG'
if MODE == 'masker':
    ims.color_mode = 'RGBA'
    ims.color_depth = '8'
else:
    ims.color_mode = 'RGB'
    ims.color_depth = arg('bit', '16')
    ims.compression = 40

if arg('exr', '0') == '1':
    ims.file_format = 'OPEN_EXR'
    ims.color_depth = '32'
    sc.render.use_compositing = False
if MODE == 'masker':
    meja.is_holdout = True
elif MODE == 'meja':
    for o in DEPAN:
        o.hide_render = True

# kompositor: bloom lampu (hanya render utuh)
sc.render.use_compositing = MODE == 'utuh'
if MODE == 'utuh':
    try:
        ng = bpy.data.node_groups.new('Komposit', 'CompositorNodeTree')
        sc.compositing_node_group = ng
        rl = ng.nodes.new('CompositorNodeRLayers')
        gl = ng.nodes.new('CompositorNodeGlare')
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Quality'].default_value = 'High'
        gl.inputs['Threshold'].default_value = float(arg('bloom_ambang', '2.0'))
        gl.inputs['Strength'].default_value = float(arg('bloom_kuat', '0.4'))
        gl.inputs['Size'].default_value = float(arg('bloom_ukuran', '0.6'))
        try:
            ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        except Exception as e:
            print('iface', e)
        go = ng.nodes.new('NodeGroupOutput')
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs['Image'], go.inputs[0])
        print('kompositor bloom ok')
    except Exception as e:
        print('KOMPOSITOR GAGAL', e)
        sc.render.use_compositing = False

print('siap render', MODE, 'skala', SKALA, 'sampel', SAMPEL, 'bangun', round(time.time() - t_mulai, 1), 's')
if SIMPAN_BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'poster.blend'))
    print('blend disimpan')
if arg('border', ''):
    bx0, by0, bx1, by1 = [float(v_) for v_ in arg('border', '').split(',')]   # pecahan gambar, y dari atas
    sc.render.use_border = True
    sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = bx0, bx1
    sc.render.border_min_y, sc.render.border_max_y = 1 - by1, 1 - by0
if MODE != 'bangun':
    sc.render.filepath = OUT
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print('RENDER selesai', OUT, round(time.time() - t0, 1), 's')
