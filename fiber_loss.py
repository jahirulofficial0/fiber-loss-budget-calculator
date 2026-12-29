#!/usr/bin/env python3
"""Fiber optic loss budget calculator.

Estimates total optical loss on a fiber link and checks whether the
received power stays within the receiver sensitivity with a safety
margin. Dependency-free, works offline.

Developer: Md Jahirul Islam, Cloud Tech Digital
"""

import argparse
import json
import sys
from dataclasses import asdict, dataclass

# Typical attenuation (dB/km) for common wavelengths.
ATTENUATION_DB_PER_KM = {
    850: 3.0,    # multimode
    1300: 1.0,   # multimode / single-mode window
    1310: 0.35,  # single-mode
    1490: 0.25,  # GPON downstream
    1550: 0.22,  # single-mode
}

DEFAULT_CONNECTOR_LOSS_DB = 0.5   # per connector pair
DEFAULT_SPLICE_LOSS_DB = 0.1      # per fusion splice
DEFAULT_SPLITTER_LOSS_DB = {      # typical PLC splitter insertion loss
    2: 3.7, 4: 7.2, 8: 10.5, 16: 13.8, 32: 17.1, 64: 20.5, 128: 23.8,
}


@dataclass
class LossBudget:
    fiber_loss_db: float
    connector_loss_db: float
    splice_loss_db: float
    splitter_loss_db: float
    other_loss_db: float
    total_loss_db: float
    tx_power_dbm: float
    rx_power_dbm: float
    receiver_sensitivity_dbm: float
    margin_db: float
    safety_margin_db: float
    verdict: str  # PASS / MARGINAL / FAIL


def calculate(
    distance_km: float,
    wavelength_nm: int = 1310,
    connectors: int = 2,
    splices: int = 0,
    splitter_ratio: int = 0,
    other_loss_db: float = 0.0,
    tx_power_dbm: float = 0.0,
    receiver_sensitivity_dbm: float = -28.0,
    safety_margin_db: float = 3.0,
    attenuation_db_per_km: float | None = None,
) -> LossBudget:
    """Calculate a fiber loss budget. Raises ValueError on bad input."""
    if distance_km < 0:
        raise ValueError("distance_km must be >= 0")
    if connectors < 0 or splices < 0:
        raise ValueError("connectors and splices must be >= 0")
    if other_loss_db < 0 or safety_margin_db < 0:
        raise ValueError("loss and safety margin must be >= 0")
    if splitter_ratio not in (0, *DEFAULT_SPLITTER_LOSS_DB):
        raise ValueError(
            f"splitter_ratio must be 0 or one of {sorted(DEFAULT_SPLITTER_LOSS_DB)}"
        )
    if attenuation_db_per_km is None:
        if wavelength_nm not in ATTENUATION_DB_PER_KM:
            raise ValueError(
                f"unknown wavelength {wavelength_nm} nm; supported: "
                f"{sorted(ATTENUATION_DB_PER_KM)} (or pass attenuation_db_per_km)"
            )
        attenuation_db_per_km = ATTENUATION_DB_PER_KM[wavelength_nm]
    elif attenuation_db_per_km < 0:
        raise ValueError("attenuation_db_per_km must be >= 0")

    fiber = distance_km * attenuation_db_per_km
    connector = connectors * DEFAULT_CONNECTOR_LOSS_DB
    splice = splices * DEFAULT_SPLICE_LOSS_DB
    splitter = DEFAULT_SPLITTER_LOSS_DB.get(splitter_ratio, 0.0)
    total = fiber + connector + splice + splitter + other_loss_db
    rx = tx_power_dbm - total
    margin = rx - receiver_sensitivity_dbm

    if margin >= safety_margin_db:
        verdict = "PASS"
    elif margin >= 0:
        verdict = "MARGINAL"
    else:
        verdict = "FAIL"

    return LossBudget(
        fiber_loss_db=round(fiber, 3),
        connector_loss_db=round(connector, 3),
        splice_loss_db=round(splice, 3),
        splitter_loss_db=round(splitter, 3),
        other_loss_db=round(other_loss_db, 3),
        total_loss_db=round(total, 3),
        tx_power_dbm=tx_power_dbm,
        rx_power_dbm=round(rx, 3),
        receiver_sensitivity_dbm=receiver_sensitivity_dbm,
        margin_db=round(margin, 3),
        safety_margin_db=safety_margin_db,
        verdict=verdict,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Fiber optic loss budget calculator (offline, no dependencies)."
    )
    p.add_argument("--distance-km", type=float, required=True,
                   help="fiber length in kilometres")
    p.add_argument("--wavelength", type=int, default=1310,
                   choices=sorted(ATTENUATION_DB_PER_KM),
                   help="wavelength in nm (default: 1310)")
    p.add_argument("--connectors", type=int, default=2,
                   help="connector pairs (default: 2, 0.5 dB each)")
    p.add_argument("--splices", type=int, default=0,
                   help="fusion splices (default: 0, 0.1 dB each)")
    p.add_argument("--splitter", type=int, default=0,
                   choices=[0, *sorted(DEFAULT_SPLITTER_LOSS_DB)],
                   help="PLC splitter ratio, e.g. 32 for 1:32 (default: none)")
    p.add_argument("--other-loss-db", type=float, default=0.0,
                   help="extra loss in dB (bends, WDM, etc.)")
    p.add_argument("--tx-power-dbm", type=float, default=0.0,
                   help="transmitter launch power in dBm (default: 0)")
    p.add_argument("--sensitivity-dbm", type=float, default=-28.0,
                   help="receiver sensitivity in dBm (default: -28, GPON ONT)")
    p.add_argument("--safety-margin-db", type=float, default=3.0,
                   help="required safety margin in dB (default: 3)")
    p.add_argument("--json", action="store_true", help="print JSON output")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = calculate(
            distance_km=args.distance_km,
            wavelength_nm=args.wavelength,
            connectors=args.connectors,
            splices=args.splices,
            splitter_ratio=args.splitter,
            other_loss_db=args.other_loss_db,
            tx_power_dbm=args.tx_power_dbm,
            receiver_sensitivity_dbm=args.sensitivity_dbm,
            safety_margin_db=args.safety_margin_db,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(asdict(result), indent=2))
    else:
        print(f"Fiber loss      : {result.fiber_loss_db:.2f} dB")
        print(f"Connector loss  : {result.connector_loss_db:.2f} dB")
        print(f"Splice loss     : {result.splice_loss_db:.2f} dB")
        print(f"Splitter loss   : {result.splitter_loss_db:.2f} dB")
        print(f"Other loss      : {result.other_loss_db:.2f} dB")
        print(f"Total loss      : {result.total_loss_db:.2f} dB")
        print(f"TX power        : {result.tx_power_dbm:.2f} dBm")
        print(f"RX power        : {result.rx_power_dbm:.2f} dBm")
        print(f"Sensitivity     : {result.receiver_sensitivity_dbm:.2f} dBm")
        print(f"Margin          : {result.margin_db:.2f} dB "
              f"(safety margin required: {result.safety_margin_db:.2f} dB)")
        print(f"Verdict         : {result.verdict}")
    return 0 if result.verdict != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
