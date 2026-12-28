# Checking glTF 2.0 geometry

Use `gltf-check` before importing triangle meshes into a renderer. It checks the geometry it
reads and reports degenerate triangles by zero-based mesh and primitive number. It does not
check the entire glTF schema, scene graph or material data.

## Try the Linux binary

Use an x86-64-v3 machine. CI runs on Ubuntu 24.04. Sign in to GitHub and open a successful
[workflow run](https://github.com/STG-44/zaikin-blood-assets/actions) for a revision you trust.
Download the **gltf-check-linux-x86_64** artifact (14-day retention), unzip in a clean directory and run

```sh
sha256sum -c gltf-check-linux-x86_64.tar.gz.sha256
tar -xzf gltf-check-linux-x86_64.tar.gz
./gltf-check < fixtures/blender-shed.glb
./gltf-check < fixtures/blender-shed.gltf
```

Both examples should print the same summary.

```text
meshes=1 primitives=1 vertices=30 triangles=16 degenerate=0
```

For a Blender project, choose glTF Binary (.glb) in the glTF 2.0 exporter. Leave mesh compression off.
Run `./gltf-check < your-model.glb`. For a text .gltf with a separate .bin, use the library's
`decode_pair` entry point below. The CLI only reads standard input.

| Exit | Meaning |
| ---: | --- |
| 0 | All imported triangles have a geometric normal |
| 1 | I/O problem or more than 16 MiB on stdin |
| 2 | Decode error, unsupported input or a parser limit. The first diagnostic goes to stderr. |
| 3 | Geometry loaded with degenerate triangles. See the summary on stdout and affected primitives on stderr. |

## From a checkout

Use [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), Clang 16+, Git
and Python 3.10+ for the CLI tests. Run from the checkout root.

```sh
blood pkg fetch
blood check
blood test --engine vm
blood test --engine native --release
blood build --release gltfcheck.main -o ./gltf-check
python3 tests/gltf_cli.py
base64 -d fixtures/blender-shed.glb.b64 | ./gltf-check
```

## Import from Blood

The [standalone example](examples/gltf) computes the height of stored vertices in mesh-local coordinates.
Its [manifest](examples/gltf/package.blood) uses the following dependency. Add this to your package's
`deps` list and run `blood pkg lock` to pin it and its math dependency.

```blood
Dep {
    name: "zgltf"
    source: .Git {
        url: "https://github.com/STG-44/zaikin-blood-assets.git"
        rev: "6988276f0d6ab19665e25ad18441ae3016015f56"
        path: "gltf"
    }
}
```

Copy the sample outside the repository to test it as a separate project.

```sh
demo=$(mktemp -d)
cp -R examples/gltf "$demo/"
(cd "$demo/gltf" && blood pkg fetch && blood check && blood test --engine vm)
```

- `zgltf.decode(bytes: [u8])` accepts a GLB or embedded glTF.
- `zgltf.decode_pair(json: [u8], data: [u8])` takes a glTF and one separate binary buffer supplied
  by the caller. The application selects both files. The loader reads no paths or URLs, including
  the URI in the document. It checks the supplied length. The application must pair the right files.
- Both return `zgltf.Asset` or fail with `zgltf.Problem` containing a readable `reason`.
  The returned arrays own the geometry. The decoder requires no filesystem or network capabilities.
- `asset.primitives` is flat in mesh order. `mesh` and `number` identify the original mesh and
  primitive within it. Each primitive has its own `positions`, `normals`, `uvs` and `indices`.
  Missing optional attributes yield empty arrays. Every consecutive triple of indices is one
  triangle, in file order. Unindexed inputs acquire sequential indices.
- All mesh definitions are read once, including unreferenced meshes. Shared streams are decoded
  separately per primitive. `vertices` counts decoded positions, including duplicates at seams.
  Mesh-local coordinates keep their original axes, units and UV orientation. Scene transforms,
  instances, skin deformation and animations are not applied.

## Supported geometry and limits

This is a subset of the [Khronos glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html).
A successful check covers consumed geometry only. Metadata such as accessor bounds and the contents
of unused accessors and buffer views are not validated.

- GLB v2 with one JSON and one BIN chunk, in that order. Checks include file and chunk lengths,
  four-byte alignment, buffer length and zero BIN padding. Extra chunks are outside this subset.
- Text glTF 2.0 with one standard base64 data URI of type `application/octet-stream` or
  `application/gltf-buffer`, or an explicitly supplied buffer through `decode_pair`.
- TRIANGLES mode with FLOAT VEC3 positions, optional FLOAT VEC3 normals and FLOAT VEC2 TEXCOORD_0.
  Strided and tightly packed streams are supported. The decoder checks consumed ranges, alignment,
  component types, finite values and attribute counts. It checks unsigned 8/16/32-bit indices for
  bounds and reserved values. A face without a geometric normal stays in the mesh and increments
  `degenerate`. Coincident positions can have distinct indices.
- Required extensions, morph targets, sparse and normalized accessors on consumed streams are
  unsupported. Other attributes, materials, textures, optional extensions and scene data are ignored.
- Bounds are 16 MiB for the input file and 4 MiB for JSON, with nesting depth at most 48.
  For a separate pair the JSON and binary limits apply independently (4 MiB and 16 MiB).
  A model can have up to 1,024 meshes, 1,024 primitives total, 4,096 accessors, 4,096 buffer views,
  500,000 decoded vertices and 500,000 triangles. In-memory allocations require additional space.

## Fixture provenance

The original shed has the same profile as the OBJ example. [The export script](tools/export_gltf.py)
uses Blender 4.3.2 to write a binary export and a separate glTF, then embeds the latter's binary data
in the JSON. The repository stores the GLB as base64. The Linux archive contains the decoded GLB.

```sh
blender --background --factory-startup --python-exit-code 1 --python tools/export_gltf.py
```

This overwrites the two glTF fixtures. Blender is only needed to regenerate them.
