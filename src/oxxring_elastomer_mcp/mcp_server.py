#!/usr/bin/env python3
"""
Zero-Dependency Model Context Protocol (MCP) Server for OXXRING Elastomer Screening.

Speaks standard JSON-RPC 2.0 over stdio (newline-delimited JSON or Content-Length
LSP framing, MCP 2024-11-05 / 2025-11-25) with zero third-party packages required
(Python 3.9+ stdlib only).

Tools exposed:
  1. screen_elastomer_fluid
  2. get_compression_set_benchmark
  3. check_thermal_groove_lock
  4. list_polarity_inversions

License: MIT
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, Optional

from .seal_screen import (
    check_thermal_groove_lock,
    get_compression_set_benchmark,
    list_polarity_inversions,
    screen_elastomer_fluid,
)

SERVER_INFO = {
    "name": "oxxring-elastomer-compatibility-mcp",
    "version": "1.1.2",
}

TOOLS = [
    {
        "name": "screen_elastomer_fluid",
        "title": "Screen O-Ring Elastomers by Fluid & Temperature",
        "description": (
            "Perform first-pass chemical compatibility and thermal envelope screening across generic "
            "ASTM D1418 O-ring elastomer families (NBR, EPDM, FKM, VMQ, FFKM) grounded in OXXRING's "
            "7,736-pairing multi-source audit (64.9% 3-source consensus, 35.1% 2-source consensus). "
            "Use when an engineer asks which elastomer resists a specific fluid, solvent, coolant, "
            "fuel, steam, acid, or alkali at a given continuous operating temperature. Automatically "
            "flags EPDM>FKM polarity inversions (e.g., ketones, phosphate esters, hot steam, caustic CIP) "
            "and known FFKM exclusions (molten alkali metals, PFPE fluids). "
            "Returns matched fluid metadata, per-family compatibility ratings (GOOD/CAUTION/POOR/"
            "NOT_RECOMMENDED), temperature checks, warnings, and triage guidance. "
            "Scope: preliminary engineering screening only; confirm compound-specific ASTM D471/D395 "
            "immersion data before safety-critical release."
        ),
        "annotations": {
            "title": "Screen O-Ring Elastomers by Fluid & Temperature",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "fluid_query": {
                    "type": "string",
                    "minLength": 1,
                    "description": (
                        "Generic chemical, process fluid, or industrial media name to screen "
                        "(case-insensitive substring or canonical fluid name)."
                    ),
                    "examples": [
                        "phosphate ester",
                        "acetone",
                        "mineral hydraulic oil",
                        "hot water steam",
                        "cnc coolant",
                    ],
                },
                "temp_c": {
                    "type": "number",
                    "minimum": -200,
                    "maximum": 400,
                    "description": (
                        "Optional continuous operating fluid temperature in degrees Celsius (°C) "
                        "used to check generic static elastomer thermal ceilings and cold limits."
                    ),
                    "examples": [80, 150, -40],
                },
                "families": {
                    "type": "array",
                    "minItems": 1,
                    "uniqueItems": True,
                    "items": {
                        "type": "string",
                        "enum": ["NBR", "EPDM", "FKM", "VMQ", "FFKM"],
                    },
                    "description": (
                        "Optional subset of ASTM D1418 elastomer family codes to restrict output "
                        "(NBR=nitrile, EPDM=ethylene-propylene, FKM=fluoroelastomer, VMQ=silicone, "
                        "FFKM=perfluoroelastomer). Omit to evaluate all 5 families."
                    ),
                    "examples": [["EPDM", "FKM", "FFKM"]],
                },
            },
            "required": ["fluid_query"],
        },
    },
    {
        "name": "get_compression_set_benchmark",
        "title": "Query Empirical ASTM D395 Compression-Set Dispersion",
        "description": (
            "Retrieve empirical ASTM D395 Method B compression-set dispersion percentiles (sample size n, "
            "min, p10, p25, median, p75, p90, max, CV%, and max/min spread ratio up to 9.3x) computed "
            "from 584 property-fingerprint deduplicated commercial elastomer compounds. "
            "Use when specifying procurement acceptance caps (e.g., max <=20% compression set) or "
            "diagnosing shutdown/cold-soak flange leaks caused by intra-family compound spread. "
            "Returns matching test cohorts (temperature/hours) with exact percentiles and mechanical "
            "property context. Scope: anonymized aggregate cohort benchmarks with zero vendor trademarks."
        ),
        "annotations": {
            "title": "Query Empirical ASTM D395 Compression-Set Dispersion",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "family": {
                    "type": "string",
                    "enum": ["NBR", "EPDM", "FKM", "VMQ", "FFKM"],
                    "description": (
                        "ASTM D1418 elastomer family code: NBR (nitrile), EPDM (ethylene-propylene), "
                        "FKM (fluoroelastomer), VMQ (silicone), or FFKM (perfluoroelastomer)."
                    ),
                    "examples": ["FKM", "EPDM"],
                },
                "temp_c": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 350,
                    "description": (
                        "Optional ASTM D395 aging test temperature in degrees Celsius (°C), such as "
                        "70, 100, 125, 150, 175, or 200. Omit to return all audited cohorts for the family."
                    ),
                    "examples": [175, 125, 200],
                },
                "hours": {
                    "type": "integer",
                    "enum": [22, 70],
                    "description": (
                        "Optional ASTM D395 aging soak duration in hours: 22 (standard screening) "
                        "or 70 (extended high-temperature FFKM/FKM qualification). Omit to return all durations."
                    ),
                    "examples": [22, 70],
                },
            },
            "required": ["family"],
        },
    },
    {
        "name": "check_thermal_groove_lock",
        "title": "Calculate Coupled Thermal Expansion & Swell Gland Fill",
        "description": (
            "Compute coupled elastomer volumetric thermal expansion (3 * alpha_L * delta_T) plus "
            "fluid volume swell against machined rectangular gland cross-sectional area (including "
            "bottom corner fillet R1 deduction and installed ID stretch thinning) in SI millimeters. "
            "Use when designing or troubleshooting high-temperature hydraulic, heat-exchanger, CIP/SIP "
            "steam, or chemical grooves where differential expansion (10-15x steel) can cause hydraulic "
            "gland lock (>=95% fill) and flange cracking. "
            "Returns ambient squeeze %, ambient fill %, hot+swollen fill %, status flag (SAFE <=85%, "
            "CAUTION 85-95%, GLAND_LOCK >=95%), and recommended groove width guidance."
        ),
        "annotations": {
            "title": "Calculate Coupled Thermal Expansion & Swell Gland Fill",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "cs_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "maximum": 30,
                    "description": "Nominal O-ring cross-section diameter d2 in millimeters (e.g., 1.78, 2.62, 3.53, 5.33, 6.99).",
                    "examples": [3.53, 5.33],
                },
                "groove_depth_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "maximum": 30,
                    "description": "Machined gland depth H in millimeters (typically 75-85% of cs_mm for static glands).",
                    "examples": [2.80, 4.25],
                },
                "groove_width_mm": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "maximum": 50,
                    "description": "Machined gland width G in millimeters (typically 1.3-1.6x cs_mm before backup rings).",
                    "examples": [4.80, 4.20],
                },
                "family": {
                    "type": "string",
                    "enum": ["NBR", "EPDM", "FKM", "VMQ", "FFKM"],
                    "default": "FKM",
                    "description": (
                        "Elastomer family controlling linear CTE alpha_L (1/K): NBR (1.12e-4), "
                        "EPDM (1.60e-4), FKM (1.80e-4), FFKM (2.40e-4), VMQ (2.50e-4). Defaults to FKM."
                    ),
                    "examples": ["FKM", "FFKM", "EPDM"],
                },
                "delta_t_c": {
                    "type": "number",
                    "minimum": -150,
                    "maximum": 350,
                    "default": 100.0,
                    "description": "Temperature change from 20 °C assembly ambient in K or °C (positive for heating, negative for cold-soak contraction). Defaults to 100.0.",
                    "examples": [100.0, 180.0, -75.0],
                },
                "fluid_swell_pct": {
                    "type": "number",
                    "minimum": -10,
                    "maximum": 100,
                    "default": 15.0,
                    "description": "Expected chemical volume swell percentage (%) from ASTM D471 screening (0 for dry air/vacuum, 5-20 for compatible fluids). Defaults to 15.0.",
                    "examples": [10.0, 15.0, 0.0],
                },
                "stretch_pct": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 15,
                    "default": 2.0,
                    "description": "Installed O-ring inside-diameter stretch (%) reducing effective cross-section via Poisson thinning. Defaults to 2.0.",
                    "examples": [2.0, 3.0],
                },
                "corner_radius_mm": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 5,
                    "default": 0.43,
                    "description": "Groove bottom corner fillet radius R1 in millimeters deducted from available gland cross-sectional area. Defaults to 0.43.",
                    "examples": [0.43, 0.80],
                },
            },
            "required": ["cs_mm", "groove_depth_mm", "groove_width_mm"],
        },
    },
    {
        "name": "list_polarity_inversions",
        "title": "List Chemical Polarity Inversions & FFKM Exclusions",
        "description": (
            "Return audited chemical compatibility edge cases from OXXRING's 7,736-pairing, "
            "529-shared-fluid multi-source elastomer screening dataset where intuitive 'upgrade to FKM "
            "or FFKM' assumptions fail catastrophically. "
            "Use when reviewing material substitutions, teaching chemical resistance boundaries, or "
            "preventing polar-fluid swelling (33 audited fluids where peroxide-cured EPDM outperforms "
            "standard bisphenol-cured FKM, such as ketones, phosphate esters, glycol brake fluids, "
            "hot steam, and caustic CIP) and 12 known FFKM non-good exclusions (e.g., molten alkali "
            "metals and perfluorinated PFPE heat-transfer fluids). "
            "Returns categorized fluid arrays with consensus ratings, chemical rationale, and "
            "recommended alternative elastomer guidance."
        ),
        "annotations": {
            "title": "List Chemical Polarity Inversions & FFKM Exclusions",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "category": {
                    "type": "string",
                    "enum": ["all", "epdm_beats_fkm", "ffkm_exclusions", "hydrocarbon_dominance"],
                    "default": "all",
                    "description": (
                        "Filter which audited chemical anomaly group to return: "
                        "'all' returns all three groups together (default); "
                        "'epdm_beats_fkm' returns the 33 polar-fluid polarity inversions where EPDM beats FKM; "
                        "'ffkm_exclusions' returns the 12 documented media where even FFKM is not rated GOOD; "
                        "'hydrocarbon_dominance' returns nonpolar hydrocarbon fluids where FKM/NBR decisively beat EPDM."
                    ),
                    "examples": ["all", "epdm_beats_fkm", "ffkm_exclusions"],
                }
            },
        },
    },
]


def handle_request(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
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
                "protocolVersion": params.get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "screen_elastomer_fluid":
                payload = screen_elastomer_fluid(**args)
            elif name == "get_compression_set_benchmark":
                payload = get_compression_set_benchmark(**args)
            elif name == "check_thermal_groove_lock":
                payload = check_thermal_groove_lock(**args)
            elif name == "list_polarity_inversions":
                payload = list_polarity_inversions(**args)
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {name}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=False)}
                    ],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def _write_message(payload: Dict[str, Any], framed: bool) -> None:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if framed:
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        sys.stdout.buffer.write(header + raw)
    else:
        sys.stdout.buffer.write(raw + b"\n")
    sys.stdout.buffer.flush()


def main() -> None:
    buf = sys.stdin.buffer
    while True:
        line = buf.readline()
        if not line:
            break
        stripped = line.strip()
        if not stripped:
            continue

        framed = False
        if stripped.lower().startswith(b"content-length:"):
            framed = True
            try:
                content_len = int(stripped.split(b":", 1)[1].strip())
            except ValueError as exc:
                _write_message(
                    {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Invalid Content-Length: {exc}"}},
                    framed=True,
                )
                continue
            while True:
                hdr = buf.readline()
                if not hdr or hdr.strip() == b"":
                    break
            body = buf.read(content_len)
            if not body:
                break
            raw_text = body.decode("utf-8", errors="replace")
        else:
            raw_text = stripped.decode("utf-8", errors="replace")

        try:
            req = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            _write_message(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
                framed=framed,
            )
            continue

        resp = handle_request(req)
        if resp is not None:
            _write_message(resp, framed=framed)


if __name__ == "__main__":
    main()
