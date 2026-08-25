# 3d-flower-cylinder

A 3D model of an elegant flower-like cylinder for rendering and visualization.

## Files

- `/home/runner/work/3d-flower-cylinder/3d-flower-cylinder/models/flower-cylinder.obj` - generated 3D mesh
- `/home/runner/work/3d-flower-cylinder/3d-flower-cylinder/models/flower-cylinder.mtl` - material definition
- `/home/runner/work/3d-flower-cylinder/3d-flower-cylinder/index.html` - Three.js viewer
- `/home/runner/work/3d-flower-cylinder/3d-flower-cylinder/generate_flower_cylinder.py` - procedural mesh generator

## Regenerate the model

```bash
python3 /home/runner/work/3d-flower-cylinder/3d-flower-cylinder/generate_flower_cylinder.py
```

## View the model locally

```bash
cd /home/runner/work/3d-flower-cylinder/3d-flower-cylinder
python3 -m http.server 8000
```

Then open `http://127.0.0.1:8000/`.
