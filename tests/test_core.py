import json
import pathlib
import struct
import tempfile
import unittest

from mesh_print_check.core import estimate_filament, inspect_mesh
from mesh_print_check.mcp_server import handle_request


def write_binary_cube_stl(path: pathlib.Path, size: float = 20.0, drop_last_tri: bool = False) -> None:
    s = size
    v = [
        (0, 0, 0), (s, 0, 0), (s, s, 0), (0, s, 0),
        (0, 0, s), (s, 0, s), (s, s, s), (0, s, s),
    ]
    tris = [
        (0, 2, 1), (0, 3, 2),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (2, 3, 7), (2, 7, 6),
        (1, 2, 6), (1, 6, 5),
        (3, 0, 4), (3, 4, 7),
    ]
    if drop_last_tri:
        tris = tris[:-1]
    buf = bytearray(b"mesh-print-check-test".ljust(80, b" "))
    buf += struct.pack("<I", len(tris))
    for a, b, c in tris:
        buf += struct.pack("<12fH", 0.0, 0.0, 0.0, *v[a], *v[b], *v[c], 0)
    path.write_bytes(bytes(buf))


class TestMeshPrintCheck(unittest.TestCase):
    def test_watertight_stl_cube(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "cube.stl"
            write_binary_cube_stl(p, size=20.0)
            rep = inspect_mesh(p)
            self.assertTrue(rep["watertight"])
            self.assertTrue(rep["print_ready"])
            self.assertEqual(rep["triangles"], 12)
            self.assertAlmostEqual(rep["volume_cm3"], 8.0, places=3)
            fil = estimate_filament(p, material="pla", infill_ratio=0.2)
            self.assertGreater(fil["estimated_weight_g"], 3.0)

    def test_open_stl_detected(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "open.stl"
            write_binary_cube_stl(p, size=20.0, drop_last_tri=True)
            rep = inspect_mesh(p)
            self.assertFalse(rep["watertight"])
            self.assertEqual(rep["boundary_edges"], 3)

    def test_mcp_protocol_end_to_end(self):
        init = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init["result"]["serverInfo"]["name"], "mesh-print-check-mcp")
        tools = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(tools["result"]["tools"]), 2)
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "cube.stl"
            write_binary_cube_stl(p, size=20.0)
            call = handle_request({
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "inspect_mesh", "arguments": {"file_path": str(p)}},
            })
            payload = json.loads(call["result"]["content"][0]["text"])
            self.assertTrue(payload["watertight"])


if __name__ == "__main__":
    unittest.main()
