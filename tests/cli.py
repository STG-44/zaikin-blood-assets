"""Run against the release binary from the repository root. Standard library only."""

from pathlib import Path
from subprocess import run


def check(name, data, code, stdout=b"", stderr=b""):
    result = run(["./obj-check"], input=data, capture_output=True, timeout=30)
    actual = result.returncode, result.stdout, result.stderr
    expected = code, stdout, stderr
    if actual != expected:
        raise AssertionError(f"{name}: expected {expected!r}, got {actual!r}")
    print(f"ok: {name}")


def counts(v, vt, vn, f, corners, bad=0):
    return (f"positions={v} uvs={vt} normals={vn} faces={f} "
            f"corners={corners} degenerate={bad}\n").encode()


def fixture(name, *args, **kwargs):
    check(name, (Path("fixtures") / f"{name}.obj").read_bytes(), *args, **kwargs)


def grid(n):
    # Adjacent quads share positions. All indices refer to the same vertex list.
    side = n + 1
    for y in range(side):
        for x in range(side):
            yield f"v {x} {y} 0\n"
    for y in range(n):
        for x in range(n):
            i = y * side + x + 1
            yield f"f {i} {i+1} {i+side+1} {i+side}\n"


if __name__ == "__main__":
    fixture("triangle", 0, counts(3, 0, 0, 1, 3))
    fixture("blender-shed", 0, counts(10, 15, 7, 7, 30))
    fixture("pyramid", 0, counts(5, 0, 0, 5, 16))
    fixture("thin", 0, counts(3, 0, 0, 1, 3))
    fixture("collinear-start", 0, counts(5, 5, 1, 1, 5))
    fixture("degenerate", 3, counts(4, 0, 0, 2, 6, 1),
            b"line 6: face has no geometric normal\n")
    fixture("bad-index", 2, stderr=b"line 4: invalid or out-of-range OBJ index\n")
    fixture("invalid-coordinate", 2, stderr=b"line 2: expected a finite coordinate\n")
    check("empty", b"", 2, stderr=b"OBJ: no faces in input\n")
    check("invalid encoding", b"# \xff\n", 2, stderr=b"input is not valid UTF-8\n")
    check("too large", b"#" * (2**24 + 1), 1,
          stderr=b"I/O error or input exceeds 16 MiB\n")
    check("bounded diagnostics", b"v 0 0 0\n" + b"f 1 1 1\n" * 12, 3,
          counts(1, 0, 0, 12, 36, 12),
          b"".join(f"line {i}: face has no geometric normal\n".encode()
                   for i in range(2, 12)))
    check("80x80 grid", "".join(grid(80)).encode(), 0, counts(6561, 0, 0, 6400, 25600))
    triangle = (Path("fixtures") / "triangle.obj").read_bytes()
    comment = b"#" * 16384 + b"\n"
    padding, tail = divmod(2**24 - len(triangle), len(comment))
    check("exact byte and line limits", comment * padding + triangle + b"#" * tail,
          0, counts(3, 0, 0, 1, 3))
    check("UTF-8 names and comments", "o Дом\n# крыша\n".encode() + triangle,
          0, counts(3, 0, 0, 1, 3))
