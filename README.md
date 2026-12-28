# ZAIKIN Blood Assets

Check a model before importing it into a renderer, or use the Blood packages directly.
Both command-line tools read stdin, report broken geometry and work without a GPU.

| Format | Library | Tool | Start here |
| --- | --- | --- | --- |
| Wavefront OBJ | `zobj` | `obj-check` | [OBJ quick start](#check-an-obj-without-installing-blood) |
| glTF 2.0 / GLB | `zgltf` | `gltf-check` | [glTF guide and sample](GLTF.md) |

Experimental, independent community project. The packages load static geometry in local coordinates.

## Check an OBJ without installing Blood

Use a Linux x86-64-v3 machine. CI builds and runs the executable on Ubuntu 24.04.
Sign in to GitHub, open a successful [Actions run](https://github.com/STG-44/zaikin-blood-assets/actions)
for a revision you trust and download the **obj-check-linux-x86_64** artifact. It expires after 14 days.
Unzip it in an empty directory, then run the following commands.

```sh
sha256sum -c obj-check-linux-x86_64.tar.gz.sha256
tar -xzf obj-check-linux-x86_64.tar.gz
./obj-check < fixtures/blender-shed.obj
```

```text
positions=10 uvs=15 normals=7 faces=7 corners=30 degenerate=0
```

For your own file, run `./obj-check < model.obj`. Only standard input is read.
For example, `./obj-check < fixtures/degenerate.obj` reports `line 6: face has no geometric normal`
on stderr and exits with code 3. The summary on stdout still counts both faces.

| Exit | Meaning | Output |
| ---: | --- | --- |
| 0 | All faces have a geometric normal | Summary on stdout |
| 1 | I/O failure or input larger than 16 MiB | Diagnostic on stderr |
| 2 | Invalid UTF-8, malformed or unsupported OBJ, no faces or a parser limit | First diagnostic on stderr |
| 3 | One or more faces have no geometric normal | Summary plus up to 10 line diagnostics on stderr |

For a Bash build step, check every OBJ under a directory, print its path and fail if any check fails.

```bash
set -o pipefail
find ./models -type f -iname '*.obj' -print0 |
(
  failed=0
  while IFS= read -r -d '' path; do
    printf '%s\n' "$path"
    ./obj-check < "$path" || failed=1
  done
  exit "$failed"
)
```

## Build from a checkout

Install [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), Clang 16+ and Git.
From the repository root, fetch the pinned math dependency and build the command.

```sh
blood pkg fetch
blood check
blood build --release inspect.main -o ./obj-check
./obj-check < fixtures/pyramid.obj
```

## Use zobj from Blood

In your package manifest, add the following entry to `deps`. The `path` selects the library
inside this workspace. Run `blood pkg lock` when you first add it and commit your lockfile.

```blood
Dep {
    name: "zobj"
    source: .Git {
        url: "https://github.com/STG-44/zaikin-blood-assets.git"
        rev: "7ad3141d53548afa56c260ae3f538fd147bde1c0"
        path: "obj"
    }
}
```

[The consumer example](examples/consumer/direction.blood) counts faces pointing toward +Z and
skips faces with no geometric normal. To try it as a standalone project with its own lockfile,
copy it outside this workspace.

```sh
demo=$(mktemp -d)
cp -R examples/consumer "$demo/"
(cd "$demo/consumer" && blood pkg fetch && blood check && blood test --engine vm)
```

- `zobj.decode(text: str) -> Mesh fails { Problem }` takes UTF-8 text and needs no host capabilities.
  On failure, `Problem.line` is one-based, or zero for a whole-file error. `Problem.reason` explains the failure.
- Positions, texture coordinates and supplied normals are stored in separate arrays of f32 vectors.
  Units, axes, handedness, UV orientation and face order stay as authored.
- Each `Face` has a source `line` and a range `mesh.corners[face.first..face.first + face.count]`.
  `Corner.v` is a zero-based position index. `vt` and `vn` are optional zero-based indices.
  Reusing a position with different UVs or normals preserves seams.
- `Face.geometric_normal` comes from the full polygon contour using
  [zmath](https://github.com/STG-44/zaikin-blood-math/tree/34827f6b19c31c0261d9b92c7ac79513a6d49710)
  with wider intermediate arithmetic. A counterclockwise XY face viewed from +Z points toward +Z.
  The source `vn` values are retained independently. Faces with zero net area vector remain in the mesh
  with `.None`. Self-intersections can also cause cancellation. Rounding during f32 input conversion is irreversible.

## Supported OBJ subset

| Record | Accepted form |
| --- | --- |
| Position or supplied normal | `v x y z` or `vn x y z`, three finite f32 coordinates |
| Texture coordinate | `vt u v`, two finite f32 coordinates |
| Polygon | At least three corners, all using the same layout within a face |
| Corner | `v`, `v/vt`, `v//vn` or `v/vt/vn`. Positive indices start at 1. A negative index counts backward from its own stream at the face line. Zero and forward references fail. |
| Metadata | `o`, `g`, `s`, `usemtl` and `mtllib` are ignored. No material or texture path is opened. |
| Whitespace | LF or CRLF, spaces, tabs, blank lines and comments beginning with `#` |

The decoder requires at least one face. Unknown records, lines, points, vertex colors, homogeneous
positions, 3D texture coordinates and line continuations are outside the subset. Polygons remain
polygons. There is no triangulation, planarity, manifold, self-intersection or authored-normal check.
An exit code of zero covers only the checks above.

Input limits are 16 MiB total, 16,384 bytes per line before LF (including a CR if present),
64 bytes per coordinate and 96 bytes per corner token. Each attribute stream can hold 500,000
entries. Each face allows 1,024 corners, with 1,500,000 corners total. These are input bounds.
The decoded arrays and intermediate buffers require additional memory.

## Reproduce the OBJ tests

Run from the root after building the CLI. The command-line tests need Python 3.10+ and use its standard library.
The [workflow](.github/workflows/obj.yml) sets `BLOOD_CPU=x86-64-v3` and verifies the package lockfiles. See the [glTF guide](GLTF.md) for its CLI tests.

```sh
blood test --engine vm
blood test --engine native --release
python3 tests/cli.py
```

The [fixtures](fixtures) include a tiny triangle whose determinant can disappear in f32 arithmetic,
a polygon with three collinear starting vertices, a pyramid, deliberately broken inputs and an original
shed exported from Blender 4.3.2. Regenerate the shed with
`blender --background --factory-startup --python-exit-code 1 --python tools/export_shed.py`.
This overwrites only the shed fixture. Blender is optional for normal tests.

## Contributing

A useful bug report includes a minimal redistributable OBJ, the exporter and version, the expected
result and the exact diagnostic. Remove confidential geometry and paths before sharing. For new formats,
please include valid and invalid files with their expected behavior. The [glTF subset](GLTF.md) lists the current geometry limits.

[ZAIKIN Blood Math](https://github.com/STG-44/zaikin-blood-math) · [ZAIKIN Blood Benchmarks](https://github.com/STG-44/zaikin-blood-benchmarks) · [ZAIKIN Blood ECS](https://github.com/STG-44/zaikin-blood-ecs) · [ZAIKIN Blood Vulkan](https://github.com/STG-44/zaikin-blood-vulkan) · [ZAIKIN Blood Physics](https://github.com/STG-44/zaikin-blood-physics) · [ZAIKIN Blood Engine](https://github.com/STG-44/zaikin-blood-engine).

## License

[MIT](LICENSE). The binary archive includes the [Blood and zmath notices](THIRD_PARTY).
