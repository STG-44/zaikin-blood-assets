"""Regenerate the embedded glTF and base64-wrapped GLB fixtures with Blender 4.3.2."""
import base64
import tempfile
import json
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

with tempfile.TemporaryDirectory() as folder:
    for fmt, ext in (("GLB", "glb"), ("GLTF_SEPARATE", "gltf")):
        target = Path(folder) / f"shed.{ext}"
        bpy.ops.export_scene.gltf(filepath=str(target), export_format=fmt, export_materials="NONE")
        out = Path("fixtures") / f"blender-shed.{ext}"
        if fmt == "GLB":
            out.with_suffix(".glb.b64").write_bytes(base64.encodebytes(target.read_bytes()))
        else:
            # Inline Blender's separate .bin to create one portable test input.
            model = json.loads(target.read_text())
            entry = model["buffers"][0]
            payload = (target.parent / entry["uri"]).read_bytes()
            entry["uri"] = "data:application/octet-stream;base64," + base64.b64encode(payload).decode()
            out.write_text(json.dumps(model, indent=2) + "\n")
