"""Recreate the OBJ interoperability fixture using Blender 4.3.2.

Run from the repository root with --background --factory-startup.
Writes only the generated geometry to fixtures/blender-shed.obj.
"""
from pathlib import Path
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
profile = [(0, 0), (4, 0), (4, 2), (2, 3), (0, 2)]
vertices = [(x, y, z) for y in (0, 6) for x, z in profile]
faces = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)]
for i in range(5):
    j = (i + 1) % 5
    faces.append((i, i + 5, j + 5, j))

mesh = bpy.data.meshes.new("Shed")
mesh.from_pydata(vertices, [], faces)
mesh.update()
obj = bpy.data.objects.new("Shed", mesh)
bpy.context.collection.objects.link(obj)
uvs = mesh.uv_layers.new(name="UVMap")
for face in mesh.polygons:
    origin = mesh.vertices[face.vertices[0]].co
    u = (mesh.vertices[face.vertices[1]].co - origin).normalized()
    v = face.normal.cross(u)
    for index in face.loop_indices:
        delta = mesh.vertices[mesh.loops[index].vertex_index].co - origin
        uvs.data[index].uv = (delta.dot(u) / 6, delta.dot(v) / 6)

bpy.ops.wm.obj_export(
    filepath=str(Path("fixtures/blender-shed.obj").resolve()),
    export_materials=False,
    export_uv=True,
    export_normals=True,
    export_triangulated_mesh=False,
)
