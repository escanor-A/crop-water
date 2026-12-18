# crop-water

How much water a field in Egypt lost to the weather this week, in millimetres and in cubic metres.

```bash
python water.py --lat 29.31 --lon 30.84 --days 7
```

```
Point 29.31, 30.84   crop coefficient 1.0   area 1.0 feddan

date             ET0    rain     need mm          m3
2026-12-18      2.04    0.00        2.04        8.57
2026-12-19      2.66    0.00        2.66       11.17
2026-12-20      2.66    0.00        2.66       11.17
2026-12-21      2.72    0.00        2.72       11.43
2026-12-22      2.36    0.00        2.36        9.91
2026-12-23      1.77    0.00        1.77        7.44
2026-12-24      2.94    0.00        2.94       12.35

Total: 17.15 mm, 72.04 m3 over 1.0 feddan in 7 days
```

## The problem

Irrigation in Egypt is often decided by habit: every few days, for a set number of hours, whatever the weather is doing. But the amount of water a crop actually loses changes every day with sun, wind and heat, and in a country using more water than the Nile brings in each year, a habit is an expensive way to decide.

The number that describes that loss is **reference evapotranspiration (ET0)**: how much water a reference grass crop gives up to the air in a day, in millimetres. It is the starting point of every serious irrigation calculation, and it is not something you can feel by standing outside.

This tool fetches ET0 and rainfall for your field and turns them into millimetres and cubic metres for the days ahead.

## What it does

- Fetches daily ET0 and rainfall for a coordinate from Open-Meteo, 1 to 16 days ahead.
- Multiplies ET0 by a crop coefficient you supply (`--kc`, default 1.0, the reference crop) to get the crop's own demand.
- Subtracts the rain, and never goes below zero.
- Converts the remaining depth into cubic metres over a given area in feddans.

```bash
python water.py --lat 29.31 --lon 30.84 --days 3 --kc 1.15 --feddan 2
```

## Where the numbers come from

**ET0 and rain**: the [Open-Meteo forecast API](https://open-meteo.com/en/docs), daily `et0_fao_evapotranspiration` and `precipitation_sum`. Open-Meteo computes ET0 with the **FAO-56 Penman-Monteith** method, the same standard FAO uses in its irrigation manuals. Free, no key, no account. If the API is unreachable the program stops with the error instead of using a remembered number.

**The feddan**: 4,200.83 square metres, the Egyptian land unit. Two independent sources agree on the value: [Nawah's Egyptian land-area tool](https://nawahstudios.com/en/tools/egypt-land-area) and [EgyptVault's area calculator](https://www.egyptvault.com/), both of which cite the weights and measures legislation. They name different laws (1958 and 1994), so this README cites the value and the pages rather than a law number it has not read.

**The crop coefficient** is not in this repository. FAO-56 Table 11 lists Kc per crop and per growth stage, and the value for your crop and its current stage is the one to pass with `--kc`. A number invented here would be worse than no number.

## The arithmetic

```
crop need (mm)      = ET0 (mm) * kc
irrigation (mm)     = max(0, crop need - rain)
cubic metres        = mm * area (m2) / 1000        # 1 mm over 1 m2 is 1 litre
area (m2)           = feddans * 4200.83
```

## What this is not

- **Not a schedule.** It says how much water left the field, not when to open the pump. Soil type, rooting depth, how much water is already stored in the soil and the efficiency of the irrigation method all change the answer.
- **Not your crop** unless you pass `--kc`. The default 1.0 is the reference grass, which is not a crop anyone grows.
- **Not measured.** ET0 is a model output for the grid cell around your coordinate, not a reading from your field.

## Run it

Python 3.8 or newer, no packages.

```bash
git clone https://github.com/escanor-A/crop-water.git
cd crop-water
python water.py --lat 29.31 --lon 30.84
python water.py --lat 29.31 --lon 30.84 --days 10 --kc 1.15 --feddan 3
python water.py --lat 29.31 --lon 30.84 --json
```

## Tests

```bash
python -m unittest -v test_water
```

The tests cover the crop coefficient, rain above and below the need, the feddan conversion, the area scaling, and the rejected inputs. They need no network.

## Layout

```
water.py        fetch ET0 and rain, compute the deficit, convert to cubic metres
test_water.py   unit tests for the water maths
```

## Licence

MIT.
