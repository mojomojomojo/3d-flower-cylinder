#!/usr/bin/env python3
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MODELS_DIR = ROOT / "models"
OBJ_PATH = MODELS_DIR / "flower-cylinder.obj"
MTL_PATH = MODELS_DIR / "flower-cylinder.mtl"


PETAL_COUNT = 9
THETA_SEGMENTS = 216
OUTER_HEIGHT_SEGMENTS = 64
INNER_HEIGHT_SEGMENTS = 60

BODY_HEIGHT = 78.0
PETAL_LIFT = 20.0
BODY_RADIUS = 28.0
WALL_THICKNESS = 3.2
BASE_THICKNESS = 5.0
TOP_FLARE = 5.5
PETAL_BULGE = 9.5
FLUTE_COUNT = 36
FLUTE_AMPLITUDE = 0.9
VEIN_AMPLITUDE = 0.75


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 1.0 if x >= edge1 else 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def petal_profile(theta: float) -> float:
    return max(0.0, math.cos(PETAL_COUNT * theta)) ** 1.65


def top_height(theta: float) -> float:
    return BODY_HEIGHT + PETAL_LIFT * petal_profile(theta)


def outer_radius(theta: float, z: float, top_z: float) -> float:
    t = clamp(z / top_z, 0.0, 1.0)
    lower_body = 1.0 - smoothstep(0.62, 1.0, t)
    bloom = smoothstep(0.56, 0.98, t)
    petal = petal_profile(theta)

    flute = FLUTE_AMPLITUDE * math.sin(FLUTE_COUNT * theta + 0.25 * math.pi * t) * (0.2 + 0.8 * lower_body)
    flare = TOP_FLARE * bloom
    petal_bulge = PETAL_BULGE * petal * bloom
    vein_wave = math.sin((t - 0.56) * math.pi * 4.4)
    vein = VEIN_AMPLITUDE * petal * vein_wave * bloom * (1.0 - 0.35 * bloom)

    return BODY_RADIUS + flute + flare + petal_bulge + vein


@dataclass
class Mesh:
    vertices: list[tuple[float, float, float]]
    faces: list[tuple[int, int, int]]

    def __init__(self) -> None:
        self.vertices = []
        self.faces = []

    def add_vertex(self, x: float, y: float, z: float) -> int:
        self.vertices.append((x, y, z))
        return len(self.vertices)

    def add_face(self, a: int, b: int, c: int) -> None:
        self.faces.append((a, b, c))


def build_ring(mesh: Mesh, z_fn, radius_fn, segments: int) -> list[int]:
    ring: list[int] = []
    for i in range(segments):
        theta = (2.0 * math.pi * i) / segments
        z = z_fn(theta)
        radius = radius_fn(theta, z)
        ring.append(mesh.add_vertex(radius * math.cos(theta), radius * math.sin(theta), z))
    return ring


def build_model() -> Mesh:
    mesh = Mesh()

    outer_rings: list[list[int]] = []
    for level in range(OUTER_HEIGHT_SEGMENTS + 1):
        t = level / OUTER_HEIGHT_SEGMENTS
        outer_rings.append(
            build_ring(
                mesh,
                lambda theta, t=t: top_height(theta) * t,
                lambda theta, z: outer_radius(theta, z, top_height(theta)),
                THETA_SEGMENTS,
            )
        )

    inner_rings: list[list[int]] = []
    for level in range(INNER_HEIGHT_SEGMENTS + 1):
        t = level / INNER_HEIGHT_SEGMENTS
        inner_rings.append(
            build_ring(
                mesh,
                lambda theta, t=t: BASE_THICKNESS + (top_height(theta) - BASE_THICKNESS) * t,
                lambda theta, z: outer_radius(theta, z, top_height(theta)) - WALL_THICKNESS,
                THETA_SEGMENTS,
            )
        )

    for level in range(OUTER_HEIGHT_SEGMENTS):
        current_ring = outer_rings[level]
        next_ring = outer_rings[level + 1]
        for i in range(THETA_SEGMENTS):
            ni = (i + 1) % THETA_SEGMENTS
            a, b, c, d = current_ring[i], current_ring[ni], next_ring[ni], next_ring[i]
            mesh.add_face(a, b, c)
            mesh.add_face(a, c, d)

    for level in range(INNER_HEIGHT_SEGMENTS):
        current_ring = inner_rings[level]
        next_ring = inner_rings[level + 1]
        for i in range(THETA_SEGMENTS):
            ni = (i + 1) % THETA_SEGMENTS
            a, b, c, d = current_ring[i], current_ring[ni], next_ring[ni], next_ring[i]
            mesh.add_face(a, c, b)
            mesh.add_face(a, d, c)

    bottom_outer_ring = outer_rings[0]
    bottom_center = mesh.add_vertex(0.0, 0.0, 0.0)
    for i in range(THETA_SEGMENTS):
        ni = (i + 1) % THETA_SEGMENTS
        mesh.add_face(bottom_center, bottom_outer_ring[ni], bottom_outer_ring[i])

    inner_bottom_ring = inner_rings[0]
    inner_center = mesh.add_vertex(0.0, 0.0, BASE_THICKNESS)
    for i in range(THETA_SEGMENTS):
        ni = (i + 1) % THETA_SEGMENTS
        mesh.add_face(inner_center, inner_bottom_ring[i], inner_bottom_ring[ni])

    outer_top_ring = outer_rings[-1]
    inner_top_ring = inner_rings[-1]
    for i in range(THETA_SEGMENTS):
        ni = (i + 1) % THETA_SEGMENTS
        a, b, c, d = outer_top_ring[i], outer_top_ring[ni], inner_top_ring[ni], inner_top_ring[i]
        mesh.add_face(a, b, c)
        mesh.add_face(a, c, d)

    return mesh


def compute_vertex_normals(mesh: Mesh) -> list[tuple[float, float, float]]:
    normals = [[0.0, 0.0, 0.0] for _ in mesh.vertices]

    for a, b, c in mesh.faces:
        ax, ay, az = mesh.vertices[a - 1]
        bx, by, bz = mesh.vertices[b - 1]
        cx, cy, cz = mesh.vertices[c - 1]

        abx, aby, abz = bx - ax, by - ay, bz - az
        acx, acy, acz = cx - ax, cy - ay, cz - az

        nx = aby * acz - abz * acy
        ny = abz * acx - abx * acz
        nz = abx * acy - aby * acx

        normals[a - 1][0] += nx
        normals[a - 1][1] += ny
        normals[a - 1][2] += nz
        normals[b - 1][0] += nx
        normals[b - 1][1] += ny
        normals[b - 1][2] += nz
        normals[c - 1][0] += nx
        normals[c - 1][1] += ny
        normals[c - 1][2] += nz

    normalized: list[tuple[float, float, float]] = []
    for nx, ny, nz in normals:
        length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        normalized.append((nx / length, ny / length, nz / length))
    return normalized


def write_material() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    MTL_PATH.write_text(
        "\n".join(
            [
                "newmtl FlowerCylinder",
                "Ka 0.35 0.33 0.30",
                "Kd 0.97 0.95 0.90",
                "Ks 0.28 0.28 0.25",
                "Ns 120.0",
                "d 1.0",
                "illum 2",
                "",
            ]
        ),
        encoding="utf-8",
    )


def write_obj(mesh: Mesh) -> None:
    normals = compute_vertex_normals(mesh)

    with OBJ_PATH.open("w", encoding="utf-8") as handle:
        handle.write("# Flower cylinder generated mesh\n")
        handle.write(f"mtllib {MTL_PATH.name}\n")
        handle.write("o FlowerCylinder\n")
        for x, y, z in mesh.vertices:
            handle.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
        for nx, ny, nz in normals:
            handle.write(f"vn {nx:.6f} {ny:.6f} {nz:.6f}\n")
        handle.write("usemtl FlowerCylinder\n")
        handle.write("s 1\n")
        for a, b, c in mesh.faces:
            handle.write(f"f {a}//{a} {b}//{b} {c}//{c}\n")


def main() -> None:
    write_material()
    write_obj(build_model())


if __name__ == "__main__":
    main()
