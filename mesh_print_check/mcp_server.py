"""Minimal stdio JSON-RPC 2.0 MCP server for local 3D mesh printability checks."""

from __future__ import annotations

import json
import sys
from typing import Any, Dict

from . import __version__
from .core import estimate_filament, inspect_mesh

TOOLS = [
    {
        "name": "inspect_mesh",
        "description": "Inspect a local STL, OBJ, or GLB 3D mesh for watertightness, non-manifold edges, degenerate triangles, bounding-box dimensions, and 3D-print readiness.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to a local .stl, .obj, or .glb mesh file."},
                "bed_x_mm": {"type": "number", "default": 256.0},
                "bed_y_mm": {"type": "number", "default": 256.0},
                "bed_z_mm": {"type": "number", "default": 256.0},
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "estimate_filament",
        "description": "Estimate 3D-printing filament or resin weight in grams from a local STL, OBJ, or GLB mesh.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to a local .stl, .obj, or .glb mesh file."},
                "material": {"type": "string", "enum": ["pla", "petg", "abs", "tpu", "resin"], "default": "pla"},
                "infill_ratio": {"type": "number", "default": 0.2},
            },
            "required": ["file_path"],
        },
    },
]


def handle_request(req: Dict[str, Any]) -> Dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "mesh-print-check-mcp", "version": __version__},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "inspect_mesh":
                bed = (
                    float(args.get("bed_x_mm", 256.0)),
                    float(args.get("bed_y_mm", 256.0)),
                    float(args.get("bed_z_mm", 256.0)),
                )
                out = inspect_mesh(args["file_path"], bed_mm=bed)
            elif name == "estimate_filament":
                out = estimate_filament(
                    args["file_path"],
                    material=str(args.get("material", "pla")),
                    infill_ratio=float(args.get("infill_ratio", 0.2)),
                )
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {name}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
