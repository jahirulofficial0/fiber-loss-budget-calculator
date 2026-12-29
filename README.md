# Fiber Loss Budget Calculator

A small, dependency-free Python CLI that estimates the total optical loss
on a fiber link and tells you whether the received power stays within the
receiver sensitivity — with a safety margin. Built for ISP / FTTH field
planning: point-to-point links and GPON splitter trees.

## Features

- Wavelength-aware fiber attenuation: 850, 1300, 1310, 1490 (GPON), 1550 nm
- Connector pairs (0.5 dB each) and fusion splices (0.1 dB each)
- PLC splitter loss for 1:2 up to 1:128
- Extra loss input (bends, WDM filters, patch panels)
- PASS / MARGINAL / FAIL verdict against receiver sensitivity + safety margin
- Human-readable output or `--json` for scripts
- Exit code `0` on PASS/MARGINAL, `1` on FAIL, `2` on bad input

## Install / Run

No dependencies. Python 3.10+.

```bash
git clone https://github.com/jahirulofficial0/fiber-loss-budget-calculator.git
cd fiber-loss-budget-calculator
python3 fiber_loss.py --help
```

## Usage

GPON example — 5 km feeder, 1:32 splitter, OLT launch power +3 dBm:

```bash
python3 fiber_loss.py --distance-km 5 --wavelength 1490 \
  --connectors 4 --splices 4 --splitter 32 --tx-power-dbm 3
```

Example output:

```text
Fiber loss      : 1.25 dB
Connector loss  : 2.00 dB
Splice loss     : 0.40 dB
Splitter loss   : 17.10 dB
Other loss      : 0.00 dB
Total loss      : 20.75 dB
TX power        : 3.00 dBm
RX power        : -17.75 dBm
Sensitivity     : -28.00 dBm
Margin          : 10.25 dB (safety margin required: 3.00 dB)
Verdict         : PASS
```

JSON output for automation:

```bash
python3 fiber_loss.py --distance-km 10 --json
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Notes

Default loss values are typical planning figures (connector 0.5 dB,
fusion splice 0.1 dB, standard PLC splitter insertion loss). Always
confirm against your actual component datasheets and OTDR / power-meter
readings before committing a design.

## Developer

Md Jahirul Islam — Cloud Tech Digital

## License

MIT
