"""Black-box tests for gltf-check. Run from the checkout root after a release build."""

import base64
import copy
import json
from pathlib import Path
import struct
import subprocess


SHED = json.loads(Path("fixtures/blender-shed.gltf").read_text())
GLB = base64.b64decode(Path("fixtures/blender-shed.glb.b64").read_bytes())
DATA = base64.b64decode(SHED["buffers"][0]["uri"].split(",")[1], validate=True)
TOTAL = 0


def check(name, data, code=2, reason="", counts=None):
    global TOTAL
    if isinstance(data, dict):
        data = json.dumps(data).encode()
    run = subprocess.run(["./gltf-check"], input=data, capture_output=True, timeout=10)
    out, err = run.stdout.decode(), run.stderr.decode()
    if run.returncode != code or reason not in err:
        raise AssertionError((name, run.returncode, out, err))
    if code in (0, 3):
        meshes, primitives, vertices, triangles, bad = counts
        expected = (f"meshes={meshes} primitives={primitives} vertices={vertices} "
                    f"triangles={triangles} degenerate={bad}\n")
        if out != expected or (code == 0 and err):
            raise AssertionError((name, out, err))
    elif out or not err or (code == 2 and not err.startswith("glTF: ")):
        raise AssertionError((name, out, err))
    TOTAL += 1


def edited(path, value):
    obj = copy.deepcopy(SHED)
    parent = obj
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = value
    return obj


def with_bytes(data):
    uri = "data:application/octet-stream;base64," + base64.b64encode(data).decode()
    return edited(["buffers", 0, "uri"], uri)


def changed_word(offset, value):
    result = bytearray(GLB)
    struct.pack_into("<I", result, offset, value)
    return result


def run_tests():
    expected = (1, 1, 30, 16, 0)
    check("binary export", GLB, 0, counts=expected)
    check("embedded export", SHED, 0, counts=expected)
    mesh = SHED["meshes"][0]
    pair = edited(["meshes"], [mesh, mesh])
    pair["meshes"][0] = {"primitives": mesh["primitives"] * 2}
    check("primitive-local indices", pair, 0, counts=(2, 3, 90, 48, 0))
    check("wrong version", changed_word(4, 1), reason="header")
    check("wrong length", changed_word(8, 20), reason="header")
    check("chunk overrun", changed_word(12, 0xfffffffc), reason="JSON chunk")
    check("JSON unaligned", changed_word(12, 1), reason="JSON chunk")
    check("wrong JSON tag", changed_word(16, 0), reason="JSON chunk")
    second = 20 + struct.unpack_from("<I", GLB, 12)[0]
    check("wrong BIN tag", changed_word(second + 4, 0), reason="BIN chunk")
    check("BIN overrun", changed_word(second, 0xfffffffc), reason="BIN chunk")
    check("extra bytes", changed_word(8, len(GLB) + 4) + bytes(4), reason="extra chunks")
    check("invalid UTF-8", b'{"name":"\xff"}', reason="invalid JSON")
    check("container limit", b" " * (2**24 + 1), 1, "16 MiB")
    check("JSON limit", b" " * (2**22 + 1), reason="4 MiB")
    check("NaN position", with_bytes(struct.pack("<f", float("nan")) + DATA[4:]),
          reason="non-finite")
    check("bad index", with_bytes(DATA[:-2] + struct.pack("<H", 30)), reason="index 30")
    check("degenerate", with_bytes(DATA[:960] + bytes(6) + DATA[966:]),
          3, "mesh 0 primitive 0: 1 degenerate", (1, 1, 30, 16, 1))

    # Distinct indices can still refer to the same position on a UV seam.
    seam = with_bytes(DATA[:960] + struct.pack("<3H", 2, 0, 1) + DATA[966:])
    check("coincident positions", seam, 3, "mesh 0 primitive 0: 1 degenerate",
          (1, 1, 30, 16, 1))

    prim = ["meshes", 0, "primitives", 0]
    variants = [
        (["asset", "version"], "1.0", "glTF 2.0"),
        (["extensionsRequired"], ["KHR_draco_mesh_compression"], "required extensions"),
        (["buffers", 0, "uri"], "../secret.bin", "external URIs"),
        (["buffers", 0, "uri"], "https://example.invalid/mesh.bin", "external URIs"),
        (["buffers", 0, "uri"], "data:application/octet-stream;base64,****", "base64"),
        (["buffers", 0, "byteLength"], 999, "length mismatch"),
        (["buffers", 0, "byteLength"], 2**63, "input limit"),
        (["bufferViews", 0, "buffer"], 1, "unknown buffer"),
        (["bufferViews", 1, "byteOffset"], 1056, "exceeds buffer"),
        (["bufferViews", 0, "byteLength"], 359, "exceeds bufferView"),
        (["bufferViews", 0, "byteStride"], 8, "byteStride"),
        (["bufferViews", 1, "byteStride"], 256, "byteStride"),
        (["bufferViews", 3, "byteStride"], 4, "byteStride"),
        (["accessors", 1, "count"], 29, "NORMAL count"),
        (["accessors", 2, "count"], 29, "TEXCOORD_0 count"),
        (["accessors", 3, "count"], 47, "incomplete triangle"),
        (["accessors", 0, "sparse"], {}, "sparse"),
        (["accessors", 0, "normalized"], True, "normalized"),
        (["accessors", 0, "bufferView"], 4, "array index"),
        (["accessors", 0, "byteOffset"], 2, "misaligned"),
        (["accessors", 0, "byteOffset"], -1, "unsigned integer"),
        (["accessors", 0, "componentType"], 5123, "FLOAT"),
        (["accessors", 3, "componentType"], 5126, "unsigned index"),
        (["accessors", 0, "type"], "VEC2", "VEC3"),
        (prim + ["mode"], 5, "TRIANGLES"),
        (prim + ["indices"], 100, "array index"),
        (prim + ["attributes"], {}, "POSITION"),
        (prim + ["targets"], [{}], "morph targets"),
    ]
    for path, value, message in variants:
        check(str(path), edited(path, value), reason=message)

    # Exercise all index widths, including the reserved restart values.
    for component, fmt in [(5121, "B"), (5123, "H"), (5125, "I")]:
        for bad in (False, True):
            indices = list(struct.unpack_from("<3H", DATA, 960))
            if bad:
                indices[0] = 2 ** (8 * struct.calcsize(fmt)) - 1
            packed = struct.pack("<3" + fmt, *indices)
            doc = with_bytes(DATA[:960] + packed)
            doc["buffers"][0]["byteLength"] = 960 + len(packed)
            doc["bufferViews"][3]["byteLength"] = len(packed)
            doc["accessors"][3].update(count=3, componentType=component)
            if bad:
                check(f"reserved index {fmt}", doc, reason="invalid triangle index")
            else:
                check(f"unsigned index {fmt}", doc, 0, counts=(1, 1, 30, 1, 0))

    print(f"{TOTAL} glTF checks passed")


if __name__ == "__main__":
    run_tests()
