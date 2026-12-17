# mesh-print-check-mcp

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-stark-will-mesh-print-check-mcp-4c244c70/badge.svg)](https://www.tensorblock.co/mcp/servers/github-stark-will-mesh-print-check-mcp-4c244c70)

Zero-dependency **MCP server**, **CLI**, and **Blender 3.6 LTS / 4.x+ add-on** for auditing `.STL`, `.OBJ`, and `.GLB` 3D meshes before 3D printing or importing into game engines.

Built specifically to catch the common topology issues found in single-image AI 3D outputs (such as meshes generated with [Modelfy 3D](https://modelfy.art/), Meshy, Tripo, or photogrammetry tools): open boundary holes, non-manifold edges, degenerate zero-area triangles, loose vertices, and meter-vs-millimeter scale mismatches.

## Features

- **Pure Python standard library** — no heavy native dependencies (`trimesh` / `numpy` not required).
- **MCP Server (`stdio` JSON-RPC 2.0)** for Claude Desktop, Cursor, and Windsurf:
  - `inspect_mesh`: reports vertex/triangle counts, watertightness, open boundary edges, non-manifold edges, degenerate faces, bounding-box dimensions (`mm`), print-bed fit, and surface area/volume.
  - `estimate_filament`: estimates PLA, PETG, ABS, TPU, or resin weight in grams from mesh volume and infill ratio.
- **Blender 3.6 LTS / 4.x+ N-Panel Add-on** (`blender_addon/ai_mesh_prep.py`):
  - One-click mesh topology audit in the 3D Viewport sidebar (`N > AI Mesh Prep`).
  - One-click cleanup (`Merge by Distance` + `Delete Loose` + `Recalculate Outside Normals`).

## Quick Start

### 1. Install CLI & MCP Server

```bash
pip install git+https://github.com/Stark-Will/mesh-print-check-mcp.git
```

Inspect a local mesh from the terminal:

```bash
mesh-print-check inspect ./model.stl
mesh-print-check filament ./model.stl --material pla --infill 0.2
```

### 2. Configure as an MCP Server (Claude Desktop / Cursor)

```json
{
  "mcpServers": {
    "mesh-print-check": {
      "command": "mesh-print-check-mcp"
    }
  }
}
```

### 3. Install the Blender Add-on (Blender 3.6 LTS / 4.x+)

1. Download [`blender_addon/ai_mesh_prep.py`](blender_addon/ai_mesh_prep.py).
2. In Blender, go to **Edit → Preferences → Add-ons → Install...** and select `ai_mesh_prep.py`.
3. Enable **Mesh: AI Mesh Prep & Printability Checker**, then open the 3D Viewport sidebar (`N`) → **AI Mesh Prep**.

## Browser Preview Workflow

If you want to visually inspect `.STL` or `.GLB` files in the browser without opening a desktop slicer, you can pair local checks with a browser viewer such as the [Modelfy 3D Online STL Viewer](https://modelfy.art/online-viewer/stl) or generate base meshes from single reference photos on [Modelfy 3D](https://modelfy.art/) (exports `GLB`, `OBJ`, `STL`, and `USDZ`).

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Glama MCP Directory

[![mesh-print-check-mcp MCP server](https://glama.ai/mcp/servers/Stark-Will/mesh-print-check-mcp/badges/score.svg)](https://glama.ai/mcp/servers/Stark-Will/mesh-print-check-mcp)

Browse this server's tools, check its quality score, or try it via MCP Inspector on the [Glama MCP server listing](https://glama.ai/mcp/servers/Stark-Will/mesh-print-check-mcp).

## License

MIT © 2026 WillStark
