#!/usr/bin/env python3
"""
Zero-Dependency Model Context Protocol (MCP) Server for OXXRING Elastomer Screening.

Speaks standard JSON-RPC 2.0 over stdio (newline-delimited JSON, MCP 2024-11-05)
with zero third-party packages required (Python 3.9+ stdlib only).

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
    "version": "1.1.0",
}

TOOLS = [
    {
        "name": "screen_elastomer_fluid",
        "description": (
            "Screen NBR, EPDM, FKM, VMQ, and FFKM O-ring elastomers against a fluid/chemical query "
            "and optional operating temperature (C), flagging polarity inversions and FFKM exclusions."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "fluid_query": {
                    "type": "string",
                    "description": "Fluid or chemical name (e.g. 'acetone', 'phosphate ester', 'mineral hydraulic oil', 'hot water steam', 'cnc coolant').",
                },
                "temp_c": {
                    "type": "number",
                    "description": "Optional continuous operating temperature in degrees Celsius.",
                },
                "families": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["NBR", "EPDM", "FKM", "VMQ", "FFKM"]},
                    "description": "Optional subset of elastomer families to evaluate.",
                },
            },
            "required": ["fluid_query"],
        },
    },
    {
        "name": "get_compression_set_benchmark",
        "description": (
            "Retrieve empirical ASTM D395 compression-set dispersion percentiles (n, min, p10, p25, "
            "median, p75, p90, max, max/min ratio) from 584 unique commercial compounds."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "family": {
                    "type": "string",
                    "enum": ["NBR", "EPDM", "FKM", "VMQ", "FFKM"],
                    "description": "Elastomer family code.",
                },
                "temp_c": {
                    "type": "integer",
                    "description": "Optional ASTM D395 test temperature in C (e.g. 70, 100, 125, 150, 175, 200).",
                },
                "hours": {
                    "type": "integer",
                    "description": "Optional ASTM D395 aging duration in hours (22 or 70).",
                },
            },
            "required": ["family"],
        },
    },
    {
        "name": "check_thermal_groove_lock",
        "description": (
            "Calculate coupled elastomer thermal expansion (3*alpha_L*dT) + fluid swell volumetric "
            "groove fill ratio (%) with fillet area correction to detect gland-lock risk (>=95%)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "cs_mm": {"type": "number", "description": "O-ring nominal cross-section d2 in mm."},
                "groove_depth_mm": {"type": "number", "description": "Machined gland depth H in mm."},
                "groove_width_mm": {"type": "number", "description": "Machined groove width G in mm."},
                "family": {
                    "type": "string",
                    "enum": ["NBR", "EPDM", "FKM", "VMQ", "FFKM"],
                    "default": "FKM",
                },
                "delta_t_c": {"type": "number", "default": 100.0, "description": "Temperature rise above ambient (K or C)."},
                "fluid_swell_pct": {"type": "number", "default": 15.0, "description": "Expected fluid volume swell (%)."},
                "stretch_pct": {"type": "number", "default": 2.0, "description": "Installed ID stretch (%)."},
                "corner_radius_mm": {"type": "number", "default": 0.43, "description": "Groove bottom corner fillet radius R1 (mm)."},
            },
            "required": ["cs_mm", "groove_depth_mm", "groove_width_mm"],
        },
    },
    {
        "name": "list_polarity_inversions",
        "description": (
            "List empirical polarity inversions (33 fluids where EPDM beats FKM) and 12 known "
            "FFKM non-good exclusions from the 7,736-pairing multi-source screening audit."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": ["all", "epdm_beats_fkm", "ffkm_exclusions", "hydrocarbon_dominance"],
                    "default": "all",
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
            # Consume remaining headers until blank line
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
