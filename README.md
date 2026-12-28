# ZAIKIN Blood Assets

An independent 3D asset loading library for Blood, intended for tools and runtime use.

**Status: planning / pre-alpha.** Implementation and performance are not yet verified; this repository establishes the design and initial backlog. This is an independent community project, not an official Blood project.

## Planned scope

- Start with documented, limited glTF 2.0/GLB and Wavefront OBJ subsets; clearly report unsupported features.
- Validate file bounds, integer arithmetic, buffer views, indices, paths and declared sizes.
- Provide renderer-independent meshes, attributes, node transforms and material descriptions.

## Roadmap

- [ ] Define an asset representation and resource-limit/error policy; create original tiny fixtures.
- [ ] Implement a minimal OBJ mesh decoder and glTF/GLB container validation.
- [ ] Support indexed glTF primitives, accessors, transforms and basic PBR material metadata.
- [ ] Add textures, animation and skinning only after parser fuzzing and conformance tests.

## First milestone: Define the mesh format and implement a minimal OBJ loader

- [ ] Document coordinate conventions, index representation and maximum input sizes.
- [ ] Create an original triangle fixture and parse positions/faces into a mesh.
- [ ] Reject malformed indices, unsupported records, excessive sizes and invalid values gracefully.
- [ ] Add positive and negative fixtures; document the supported subset and run tests.

## Boundaries

No full glTF conformance, external URI fetching, or arbitrary third-party asset redistribution in the first release.

## Ecosystem

Planned dependencies or comparison partners: [ZAIKIN Blood Math](https://github.com/STG-44/zaikin-blood-math).

Other projects: [ZAIKIN Blood Math](https://github.com/STG-44/zaikin-blood-math) · [ZAIKIN Blood Benchmarks](https://github.com/STG-44/zaikin-blood-benchmarks) · [ZAIKIN Blood ECS](https://github.com/STG-44/zaikin-blood-ecs) · [ZAIKIN Blood Vulkan](https://github.com/STG-44/zaikin-blood-vulkan) · [ZAIKIN Blood Physics](https://github.com/STG-44/zaikin-blood-physics) · [ZAIKIN Blood Engine](https://github.com/STG-44/zaikin-blood-engine).

## Development and contributing

- English documentation and issue discussions are preferred for international contributors.
- Linux x86-64 is the first target; other platforms are goals, not confirmed support.
- Pin and document the actual Blood toolchain before introducing code. Keep source, tests, examples and benchmark results reproducible.
- Every change should include tests or a clear validation plan. Report compiler bugs with minimal reproductions and version information; do not publish secrets or third-party code without permission.
- Prefer simple, measurable implementations and small reviewed commits. Track experimental API changes explicitly.

## License

MIT — see [LICENSE](LICENSE).
