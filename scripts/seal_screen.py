#!/usr/bin/env python3
"""
OXXRING Elastomer Chemical Compatibility, Compression-Set & Thermal Groove-Lock Engine.

Zero-dependency Python 3 library & CLI backed by anonymized empirical statistics across
584 unique commercial elastomer compounds and 7,736 multi-source chemical pairings.

License: MIT
Reference: https://oxxring.com/pages/chemical-compatibility
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from typing import Any, Dict, List, Optional

DATA_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "elastomer_empirical_summary_v1.json"


def load_dataset() -> Dict[str, Any]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def screen_elastomer_fluid(
    fluid_query: str,
    temp_c: Optional[float] = None,
    families: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Screen elastomer families (NBR, EPDM, FKM, VMQ, FFKM) against a fluid query and optional temperature."""
    ds = load_dataset()
    q = fluid_query.strip().lower()
    if not q:
        raise ValueError("fluid_query must not be empty")

    target_fams = [f.upper() for f in (families or ["NBR", "EPDM", "FKM", "VMQ", "FFKM"])]
    scored = []
    for item in ds["curated_fluid_screening_kb"]:
        haystack = [item["id"].lower(), item["name"].lower()] + [a.lower() for a in item["aliases"]]
        score = 0
        for h in haystack:
            if q == h:
                score = max(score, 100)
            elif q in h or h in q:
                score = max(score, 75)
            else:
                q_toks = set(q.replace("-", " ").replace("/", " ").split())
                h_toks = set(h.replace("-", " ").replace("/", " ").split())
                overlap = len(q_toks & h_toks)
                if overlap:
                    score = max(score, 20 * overlap)
        if score > 0:
            scored.append((score, item))

    scored.sort(key=lambda x: (-x[0], x[1]["name"]))
    if not scored:
        return {
            "matched": False,
            "query": fluid_query,
            "message": (
                "No direct fluid class matched in the curated screening index. "
                "Consult full multi-source chemical tables and conduct ASTM D471 immersion testing."
            ),
            "available_categories": sorted({i["category"] for i in ds["curated_fluid_screening_kb"]}),
            "reference_url": ds["reference_urls"]["chemical_compatibility"],
        }

    best_score, best = scored[0]
    profiles = ds["family_profiles"]
    evaluation = {}
    recommended = []

    for fam in target_fams:
        if fam not in profiles:
            continue
        rating = best["ratings"].get(fam, "UNKNOWN")
        prof = profiles[fam]
        temp_flag = "WITHIN_NOMINAL_RANGE"
        if temp_c is not None:
            if temp_c > prof["temp_max_c"]:
                temp_flag = f"EXCEEDS_MAX_TEMP ({temp_c} C > {prof['temp_max_c']} C nominal ceiling)"
            elif temp_c < prof["temp_min_c"]:
                temp_flag = f"BELOW_MIN_TEMP ({temp_c} C < {prof['temp_min_c']} C nominal floor)"
        evaluation[fam] = {
            "chemical_rating": rating,
            "temp_status": temp_flag,
            "nominal_temp_range_c": [prof["temp_min_c"], prof["temp_max_c"]],
            "corpus_good_share_pct": float(ds["chemical_family_shares"][fam]["pcts"]["GOOD"]),
        }
        if rating == "GOOD" and temp_flag == "WITHIN_NOMINAL_RANGE":
            recommended.append(fam)

    return {
        "matched": True,
        "match_confidence": "EXACT" if best_score >= 100 else ("HIGH" if best_score >= 75 else "PARTIAL"),
        "matched_fluid": best["name"],
        "category": best["category"],
        "polarity_inversion": best["polarity_inversion"],
        "operating_temp_c": temp_c,
        "recommended_candidates": recommended,
        "family_evaluation": evaluation,
        "engineering_notes": best["notes"],
        "alternate_matches": [m["name"] for _, m in scored[1:4]],
        "verification_protocol": (
            "Three-level verification: (1) chemical/thermal screening, (2) compound-specific ASTM D395 "
            "compression-set & ASTM D471 immersion validation, (3) coupled SI gland fill check."
        ),
        "reference_url": ds["reference_urls"]["chemical_compatibility"],
    }


def get_compression_set_benchmark(
    family: str,
    temp_c: Optional[int] = None,
    hours: Optional[int] = None,
) -> Dict[str, Any]:
    """Return empirical ASTM D395 compression-set dispersion percentiles for an elastomer family."""
    ds = load_dataset()
    fam = family.strip().upper()
    cohorts = []
    for key, c in ds["compression_set_cohorts"].items():
        if c["family"] != fam:
            continue
        if temp_c is not None and c["temp_c"] != int(temp_c):
            continue
        if hours is not None and c["hours"] != int(hours):
            continue
        cohorts.append({"cohort_id": key, **c})

    if not cohorts:
        available = [k for k, v in ds["compression_set_cohorts"].items() if v["family"] == fam]
        return {
            "found": False,
            "family": fam,
            "available_cohorts_for_family": available,
            "all_families": sorted({v["family"] for v in ds["compression_set_cohorts"].values()}),
        }

    max_ratio = max(c["ratio"] for c in cohorts)
    return {
        "found": True,
        "family": fam,
        "cohort_count": len(cohorts),
        "cohorts": cohorts,
        "dispersion_warning": (
            f"Within-family compression-set max/min ratio reaches {max_ratio:.2f}x. "
            "Do not specify by polymer family name alone; specify maximum allowable ASTM D395 "
            "compression set at target temperature and duration on the engineering drawing."
        ),
        "reference_url": ds["reference_urls"]["material_guide"],
    }


def check_thermal_groove_lock(
    cs_mm: float,
    groove_depth_mm: float,
    groove_width_mm: float,
    family: str = "FKM",
    delta_t_c: float = 100.0,
    fluid_swell_pct: float = 15.0,
    stretch_pct: float = 2.0,
    corner_radius_mm: float = 0.43,
) -> Dict[str, Any]:
    """Compute coupled thermal expansion + fluid swell groove fill ratio (ISO 3601 / SI model)."""
    if cs_mm <= 0 or groove_depth_mm <= 0 or groove_width_mm <= 0:
        raise ValueError("cs_mm, groove_depth_mm, and groove_width_mm must be positive")

    ds = load_dataset()
    fam = family.strip().upper()
    if fam not in ds["family_profiles"]:
        raise ValueError(f"Unsupported family '{family}'. Choose from {list(ds['family_profiles'])}")

    alpha_l = ds["family_profiles"][fam]["alpha_L_per_K"]
    alpha_v = 3.0 * alpha_l
    eps = stretch_pct / 100.0

    # Installed stretched cross-section (incompressible elastomer Poisson nu ~= 0.5)
    d2_eff = cs_mm / math.sqrt(1.0 + eps)
    squeeze_pct = (1.0 - groove_depth_mm / d2_eff) * 100.0

    # Cross-sectional areas
    a_ring_nom = math.pi * (cs_mm ** 2) / 4.0
    a_ring_str = a_ring_nom / (1.0 + eps)
    a_groove_rect = groove_depth_mm * groove_width_mm
    fillet_deduction = 2.0 * (1.0 - math.pi / 4.0) * (corner_radius_mm ** 2)
    a_groove_net = max(a_groove_rect - fillet_deduction, 1e-6)

    # Ambient & coupled hot+swell fill
    f0_rect_pct = (a_ring_nom / a_groove_rect) * 100.0
    thermal_dv_pct = alpha_v * delta_t_c * 100.0
    vol_factor = (1.0 + alpha_v * delta_t_c) * (1.0 + fluid_swell_pct / 100.0)

    f_mult_nom_pct = (a_ring_nom * vol_factor / a_groove_rect) * 100.0
    f_rigorous_pct = (a_ring_str * vol_factor / a_groove_net) * 100.0

    if f_rigorous_pct >= 95.0:
        status = "GLAND_LOCK_RISK"
        action = "Widen groove width G (or reduce swell/dT) so hot+swelled fill remains below 85-90%."
    elif f_rigorous_pct >= 85.0:
        status = "MARGINAL_HIGH_FILL"
        action = "Verify worst-case machining tolerances (min G, min H, max CS) before releasing drawing."
    else:
        status = "SAFE"
        action = "Coupled thermal + swell groove fill remains within safe volumetric headroom."

    return {
        "family": fam,
        "alpha_L_per_K": alpha_l,
        "delta_t_c": delta_t_c,
        "fluid_swell_pct": fluid_swell_pct,
        "installed_cs_mm": round(d2_eff, 3),
        "installed_squeeze_pct": round(squeeze_pct, 2),
        "thermal_volume_expansion_pct": round(thermal_dv_pct, 2),
        "ambient_rect_fill_pct": round(f0_rect_pct, 2),
        "coupled_nominal_fill_pct": round(f_mult_nom_pct, 2),
        "coupled_rigorous_fill_pct": round(f_rigorous_pct, 2),
        "risk_status": status,
        "recommended_action": action,
        "reference_url": ds["reference_urls"]["flagship_study"],
    }


def list_polarity_inversions(category: str = "all") -> Dict[str, Any]:
    """Return empirical polarity-inversion & FFKM-exclusion summaries from the 7,736-pairing audit."""
    ds = load_dataset()
    inv = ds["polarity_inversions_summary"]
    cat = category.strip().lower()
    result: Dict[str, Any] = {
        "corpus_summary": ds["corpus_summary"],
        "reference_url": ds["reference_urls"]["flagship_study"],
    }
    if cat in ("all", "epdm_beats_fkm"):
        result["epdm_beats_fkm"] = {
            "count": inv["epdm_good_fkm_fail_n"],
            "share_of_529_shared_fluids_pct": inv["epdm_good_fkm_fail_pct"],
            "generic_chemical_classes": inv["epdm_good_fkm_fail_generic_classes"],
        }
    if cat in ("all", "ffkm_exclusions"):
        result["ffkm_exclusions"] = {
            "count": inv["ffkm_non_good_n"],
            "share_of_1925_ffkm_pairings_pct": inv["ffkm_non_good_pct"],
            "generic_chemical_classes": inv["ffkm_non_good_generic_classes"],
        }
    if cat in ("all", "hydrocarbon_dominance"):
        result["hydrocarbon_dominance"] = {
            "fkm_good_epdm_fail_n": inv["fkm_good_epdm_fail_n"],
            "fkm_good_epdm_fail_pct": inv["fkm_good_epdm_fail_pct"],
            "nbr_good_epdm_fail_n": inv["nbr_good_epdm_fail_n"],
            "nbr_good_epdm_fail_pct": inv["nbr_good_epdm_fail_pct"],
        }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="OXXRING Elastomer Screening & Empirical Benchmark CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("screen", help="Screen elastomer families for a fluid and optional temperature")
    p1.add_argument("--fluid", required=True)
    p1.add_argument("--temp-c", type=float, default=None)

    p2 = sub.add_parser("cset", help="Query ASTM D395 compression-set dispersion benchmarks")
    p2.add_argument("--family", required=True)
    p2.add_argument("--temp-c", type=int, default=None)
    p2.add_argument("--hours", type=int, default=None)

    p3 = sub.add_parser("thermal", help="Check coupled thermal expansion + fluid swell groove fill")
    p3.add_argument("--cs", type=float, required=True)
    p3.add_argument("--depth", type=float, required=True)
    p3.add_argument("--width", type=float, required=True)
    p3.add_argument("--family", default="FKM")
    p3.add_argument("--delta-t", type=float, default=100.0)
    p3.add_argument("--swell-pct", type=float, default=15.0)
    p3.add_argument("--stretch-pct", type=float, default=2.0)
    p3.add_argument("--corner-r", type=float, default=0.43)

    p4 = sub.add_parser("inversions", help="List empirical polarity inversions and FFKM exclusions")
    p4.add_argument("--category", default="all", choices=["all", "epdm_beats_fkm", "ffkm_exclusions", "hydrocarbon_dominance"])

    args = parser.parse_args()
    if args.cmd == "screen":
        out = screen_elastomer_fluid(args.fluid, temp_c=args.temp_c)
    elif args.cmd == "cset":
        out = get_compression_set_benchmark(args.family, temp_c=args.temp_c, hours=args.hours)
    elif args.cmd == "thermal":
        out = check_thermal_groove_lock(
            cs_mm=args.cs,
            groove_depth_mm=args.depth,
            groove_width_mm=args.width,
            family=args.family,
            delta_t_c=args.delta_t,
            fluid_swell_pct=args.swell_pct,
            stretch_pct=args.stretch_pct,
            corner_radius_mm=args.corner_r,
        )
    else:
        out = list_polarity_inversions(category=args.category)

    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
