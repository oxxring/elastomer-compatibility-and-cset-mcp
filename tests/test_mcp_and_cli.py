#!/usr/bin/env python3
"""Unit & live stdio JSON-RPC MCP tests for oxxring/elastomer-compatibility-and-cset-mcp."""

import json
import pathlib
import subprocess
import sys
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from seal_screen import (  # noqa: E402
    check_thermal_groove_lock,
    get_compression_set_benchmark,
    list_polarity_inversions,
    screen_elastomer_fluid,
)


class TestElastomerMcpAndCli(unittest.TestCase):
    def test_acetone_polarity_inversion_epdm_beats_fkm(self):
        res = screen_elastomer_fluid("acetone", temp_c=40)
        self.assertTrue(res["matched"])
        self.assertTrue(res["polarity_inversion"])
        self.assertEqual(res["family_evaluation"]["EPDM"]["chemical_rating"], "GOOD")
        self.assertEqual(res["family_evaluation"]["FKM"]["chemical_rating"], "NOT_RECOMMENDED")
        self.assertIn("EPDM", res["recommended_candidates"])
        self.assertNotIn("FKM", res["recommended_candidates"])

    def test_ffkm_exclusion_molten_sodium(self):
        res = screen_elastomer_fluid("molten sodium")
        self.assertTrue(res["matched"])
        self.assertEqual(res["family_evaluation"]["FFKM"]["chemical_rating"], "NOT_RECOMMENDED")
        self.assertEqual(res["recommended_candidates"], [])

    def test_compression_set_dispersion_matches_empirical_audit(self):
        res = get_compression_set_benchmark("FKM", temp_c=175, hours=22)
        self.assertTrue(res["found"])
        cohort = res["cohorts"][0]
        self.assertEqual(cohort["n"], 43)
        self.assertAlmostEqual(cohort["min"], 4.0)
        self.assertAlmostEqual(cohort["max"], 37.0)
        self.assertAlmostEqual(cohort["ratio"], 9.25)

    def test_coupled_thermal_groove_lock_as568_214_compact_hot_swell(self):
        res = check_thermal_groove_lock(
            cs_mm=3.53,
            groove_depth_mm=2.80,
            groove_width_mm=4.20,
            family="FKM",
            delta_t_c=100.0,
            fluid_swell_pct=15.0,
            stretch_pct=2.04,
            corner_radius_mm=0.43,
        )
        self.assertEqual(res["risk_status"], "GLAND_LOCK_RISK")
        self.assertAlmostEqual(res["coupled_rigorous_fill_pct"], 99.3, delta=0.4)

    def test_polarity_inversions_counts(self):
        res = list_polarity_inversions("all")
        self.assertEqual(res["epdm_beats_fkm"]["count"], 33)
        self.assertEqual(res["ffkm_exclusions"]["count"], 12)
        self.assertEqual(res["corpus_summary"]["unique_compounds_5fam"], 584)
        self.assertEqual(res["corpus_summary"]["total_chemical_pairings"], 7736)

    def test_live_stdio_mcp_server_roundtrip(self):
        proc = subprocess.Popen(
            [sys.executable, "-B", str(SCRIPTS_DIR / "mcp_server.py")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "screen_elastomer_fluid", "arguments": {"fluid_query": "phosphate ester", "temp_c": 80}},
            },
        ]
        stdin_payload = "\n".join(json.dumps(m) for m in messages) + "\n"
        stdout, stderr = proc.communicate(stdin_payload, timeout=10)
        self.assertEqual(proc.returncode, 0, f"stderr: {stderr}")
        lines = [json.loads(line) for line in stdout.strip().splitlines() if line.strip()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0]["id"], 1)
        self.assertEqual(lines[0]["result"]["serverInfo"]["name"], "oxxring-elastomer-compatibility-mcp")
        self.assertEqual(len(lines[1]["result"]["tools"]), 4)
        tool_out = json.loads(lines[2]["result"]["content"][0]["text"])
        self.assertTrue(tool_out["polarity_inversion"])
        self.assertIn("EPDM", tool_out["recommended_candidates"])

    def test_live_stdio_mcp_content_length_framing(self):
        proc = subprocess.Popen(
            [sys.executable, "-B", str(SCRIPTS_DIR / "mcp_server.py")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        msg = json.dumps({"jsonrpc": "2.0", "id": 9, "method": "tools/list"}).encode("utf-8")
        framed = f"Content-Length: {len(msg)}\r\n\r\n".encode("ascii") + msg
        stdout, stderr = proc.communicate(framed, timeout=10)
        self.assertEqual(proc.returncode, 0, f"stderr: {stderr}")
        self.assertTrue(stdout.startswith(b"Content-Length:"))
        _, body = stdout.split(b"\r\n\r\n", 1)
        parsed = json.loads(body.decode("utf-8"))
        self.assertEqual(parsed["id"], 9)
        self.assertEqual(len(parsed["result"]["tools"]), 4)


if __name__ == "__main__":
    unittest.main()
