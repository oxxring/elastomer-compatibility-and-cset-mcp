# OXXRING Elastomer Chemical Compatibility, Compression-Set & MCP Server

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-oxxring-elastomer-compatibility-and-cset-mcp-c7f9a6ed/badge.svg)](https://www.tensorblock.co/mcp/servers/github-oxxring-elastomer-compatibility-and-cset-mcp-c7f9a6ed)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25460956.svg)](https://doi.org/10.5281/zenodo.25460956)
[![Kaggle Dataset DOI](https://img.shields.io/badge/Kaggle_DOI-10.34740%2Fkaggle%2Fdsv%2F24639097-20BEFF.svg)](https://doi.org/10.34740/kaggle/dsv/24639097)
[![Official MCP Registry](https://img.shields.io/badge/MCP_Registry-io.github.oxxring--ops%2Felastomer--compatibility--and--cset--mcp-111827.svg)](https://registry.modelcontextprotocol.io/v0/servers?search=oxxring)
[![Glama MCP Server](https://glama.ai/mcp/servers/oxxring/elastomer-compatibility-and-cset-mcp/badges/score.svg)](https://glama.ai/mcp/servers/oxxring/elastomer-compatibility-and-cset-mcp)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](scripts/mcp_server.py)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-059669.svg)](#quick-start)

An open-source, **zero-dependency Python CLI + Model Context Protocol (MCP) stdio server** giving mechanical engineers and AI coding agents direct access to anonymized empirical elastomer screening data across **584 unique commercial compounds** and **7,736 multi-source chemical pairings** (NBR, EPDM, FKM, VMQ, FFKM).

> **Interactive Reference Guides & Open Data:** [Chemical Compatibility Guide](https://oxxring.com/pages/chemical-compatibility) · [Elastomer Material Guide](https://oxxring.com/pages/material-guide) · [Empirical Failure Study](https://oxxring.com/blogs/knowledge-base/fkm-vs-epdm-vs-nbr-o-ring-selection-failure-guide) · [Kaggle Tabular Dataset (DOI)](https://www.kaggle.com/datasets/oxxringengineering/o-ring-elastomer-compression-set-and-chemical-584) · [OXXRING Engineering Portal](https://oxxring.github.io/)

## Why This Exists

Generic O-ring brochures often report a single "typical" number per polymer family and rank materials linearly (`NBR < EPDM < FKM < FFKM`). Our empirical audit of **584 unique compounds** and **7,736 multi-source chemical pairings** shows three critical failure modes that naive LLM prompts miss:

1. **Up to 9.3× intra-family compression-set spread**: Within FKM at 22 h / 175 °C (`n = 43`), ASTM D395 compression set spans **4.0% to 37.0%**.
2. **33 documented polarity inversions (`6.2%` of 529 shared fluids)**: Ketones (acetone, MEK), phosphate ester hydraulic fluids, glycol-ether DOT 3/4 brake fluids, hot caustic/steam, and cold ammonia favor **EPDM over standard FKM**.
3. **12 FFKM non-good exclusions (`0.6%` of 1,925 FFKM pairings)**: Molten alkali metals, ammonia/alkali-metal solutions, and perfluorinated heat-transfer fluids (PFPE) degrade or heavily swell FFKM.

## Exposed MCP Tools (JSON-RPC 2.0 over stdio)

| Tool Name | Purpose |
|---|---|
| `screen_elastomer_fluid` | Screen NBR/EPDM/FKM/VMQ/FFKM against a fluid + optional temperature (°C), flagging polarity inversions |
| `get_compression_set_benchmark` | Return ASTM D395 compression-set percentiles (`n, min, p10, p25, median, p75, p90, max, ratio`) |
| `check_thermal_groove_lock` | Coupled volumetric thermal expansion (`3·αL·ΔT`) + fluid swell groove fill check with corner-fillet correction |
| `list_polarity_inversions` | Summarize empirical EPDM>FKM inversions (`n=33`) and FFKM exclusions (`n=12`) by generic chemical class |

## Quick Start

### 1. Plug into Claude Desktop, Cursor, Windsurf, or Antigravity (MCP)

```json
{
  "mcpServers": {
    "oxxring-elastomer-screening": {
      "command": "python",
      "args": ["/absolute/path/to/elastomer-compatibility-and-cset-mcp/scripts/mcp_server.py"]
    }
  }
}
```

### 2. Command-Line Usage (Zero Packages Required)

```bash
# Screen fluid + temperature
python scripts/seal_screen.py screen --fluid "phosphate ester" --temp-c 80

# Query ASTM D395 dispersion percentiles
python scripts/seal_screen.py cset --family FKM --temp-c 175 --hours 22

# Check coupled thermal expansion + fluid swell gland-lock risk
python scripts/seal_screen.py thermal --cs 3.53 --depth 2.80 --width 4.20 --family FKM --delta-t 100 --swell-pct 15

# List empirical polarity inversions & FFKM exclusions
python scripts/seal_screen.py inversions --category all
```

### 3. Verify with Unit & Live MCP Subprocess Tests

```bash
python -B -m unittest discover -s tests -v
```

## Install from PyPI (`uvx` or `pip`)

```bash
# Zero-install MCP stdio launch (Claude Desktop, Cursor, Antigravity)
uvx oxxring-elastomer-mcp

# Or install CLI + MCP server permanently
pip install oxxring-elastomer-mcp
oxxring-seal screen --fluid "phosphate ester" --temp-c 80
```

- **PyPI Package:** https://pypi.org/project/oxxring-elastomer-mcp/
- **Hugging Face Dataset (584 Compounds · 7,736 Pairings):** https://huggingface.co/datasets/oxxring/oring-elastomer-compatibility-584
- **Kaggle Dataset (DOI `10.34740/kaggle/dsv/24639097`):** https://www.kaggle.com/datasets/oxxringengineering/o-ring-elastomer-compression-set-and-chemical-584

## Try Online on Glama

Browse exposed tools, inspect automated quality checks, or test this server directly in your browser before installing via our [Glama MCP Server listing](https://glama.ai/mcp/servers/oxxring/elastomer-compatibility-and-cset-mcp) and [MCP Inspector](https://glama.ai/mcp/inspector).

## Disclaimer & Scope

All statistics are fully anonymized cohort aggregates with zero proprietary compound identifiers or third-party trademarks. Screening outputs support preliminary engineering triage and do not replace compound-specific ASTM D471 immersion testing, ASTM D395 compression-set qualification, or ISO 3601 gland tolerance stack-up verification.

<!-- Official MCP Registry package ownership verification -->
mcp-name: io.github.oxxring-ops/elastomer-compatibility-and-cset-mcp
