"""CLI entrypoint for mesh-print-check."""

from __future__ import annotations

import argparse
import json

from .core import estimate_filament, inspect_mesh
from .mcp_server import main as mcp_main


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect STL/OBJ/GLB 3D meshes for printability or run MCP server.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect a mesh file")
    p_ins.add_argument("file", help="Path to .stl, .obj, or .glb file")

    p_fil = sub.add_parser("filament", help="Estimate filament usage")
    p_fil.add_argument("file", help="Path to .stl, .obj, or .glb file")
    p_fil.add_argument("--material", default="pla", choices=["pla", "petg", "abs", "tpu", "resin"])
    p_fil.add_argument("--infill", type=float, default=0.2)

    sub.add_parser("mcp", help="Run stdio MCP server")

    args = parser.parse_args()
    if args.cmd == "inspect":
        print(json.dumps(inspect_mesh(args.file), indent=2))
    elif args.cmd == "filament":
        print(json.dumps(estimate_filament(args.file, args.material, args.infill), indent=2))
    elif args.cmd == "mcp":
        mcp_main()


if __name__ == "__main__":
    main()
