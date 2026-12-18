"""How much water a field lost to the weather, in millimetres and cubic metres.

Reference evapotranspiration (ET0) is how much water a reference grass crop
gives up to the air in a day. Open-Meteo computes it with the FAO-56
Penman-Monteith method and publishes it per day, free and without a key.

    python water.py --lat 29.31 --lon 30.84
    python water.py --lat 29.31 --lon 30.84 --days 7 --kc 1.15 --feddan 2
    python water.py --lat 29.31 --lon 30.84 --json
"""

import argparse
import json
import urllib.parse
import urllib.request

API = "https://api.open-meteo.com/v1/forecast"
FEDDAN_M2 = 4200.83  # Egyptian feddan, weights and measures law; see README


def fetch_json(url, timeout=30):
    """GET a URL and return the decoded JSON body."""
    request = urllib.request.Request(url, headers={"User-Agent": "crop-water"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def daily_weather(lat, lon, days=7):
    """Daily reference evapotranspiration and rainfall for a point.

    Returns a list of dicts: date, et0_mm, rain_mm.
    """
    query = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "daily": "et0_fao_evapotranspiration,precipitation_sum",
            "timezone": "Africa/Cairo",
            "forecast_days": days,
        }
    )
    data = fetch_json("{}?{}".format(API, query))
    daily = data["daily"]
    return [
        {"date": day, "et0_mm": et0, "rain_mm": rain}
        for day, et0, rain in zip(
            daily["time"], daily["et0_fao_evapotranspiration"], daily["precipitation_sum"]
        )
    ]


def crop_need_mm(et0_mm, kc=1.0):
    """Water the crop used in a day, in mm: ET0 times the crop coefficient."""
    if kc <= 0:
        raise ValueError("the crop coefficient must be positive")
    return et0_mm * kc


def irrigation_mm(et0_mm, rain_mm, kc=1.0):
    """What the rain did not cover, in mm. Never negative."""
    return max(0.0, crop_need_mm(et0_mm, kc) - rain_mm)


def cubic_metres(mm, area_m2=FEDDAN_M2):
    """Millimetres over an area, in cubic metres. 1 mm over 1 m2 is 1 litre."""
    if mm < 0 or area_m2 <= 0:
        raise ValueError("depth cannot be negative and area must be positive")
    return mm * area_m2 / 1000.0


def main():
    parser = argparse.ArgumentParser(description="Daily water use of a field, from live weather.")
    parser.add_argument("--lat", type=float, required=True, help="latitude of the field")
    parser.add_argument("--lon", type=float, required=True, help="longitude of the field")
    parser.add_argument("--days", type=int, default=7, help="how many days ahead (1-16, default 7)")
    parser.add_argument("--kc", type=float, default=1.0,
                        help="crop coefficient; 1.0 is the reference crop (default 1.0)")
    parser.add_argument("--feddan", type=float, default=1.0, help="area in feddans (default 1)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    if not 1 <= args.days <= 16:
        raise SystemExit("--days must be between 1 and 16")
    if args.feddan <= 0:
        raise SystemExit("--feddan must be positive")

    area_m2 = args.feddan * FEDDAN_M2
    rows = []
    for day in daily_weather(args.lat, args.lon, args.days):
        need = irrigation_mm(day["et0_mm"], day["rain_mm"], args.kc)
        rows.append(
            {
                "date": day["date"],
                "et0_mm": round(day["et0_mm"], 2),
                "rain_mm": round(day["rain_mm"], 2),
                "crop_need_mm": round(crop_need_mm(day["et0_mm"], args.kc), 2),
                "irrigation_mm": round(need, 2),
                "irrigation_m3": round(cubic_metres(need, area_m2), 2),
            }
        )

    total_mm = round(sum(row["irrigation_mm"] for row in rows), 2)
    total_m3 = round(cubic_metres(total_mm, area_m2), 2)
    result = {
        "latitude": args.lat,
        "longitude": args.lon,
        "crop_coefficient": args.kc,
        "feddan": args.feddan,
        "days": rows,
        "total_irrigation_mm": total_mm,
        "total_irrigation_m3": total_m3,
    }

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print("Point {:.2f}, {:.2f}   crop coefficient {}   area {} feddan".format(
        args.lat, args.lon, args.kc, args.feddan))
    print()
    print("{:<12}{:>8}{:>8}{:>12}{:>12}".format("date", "ET0", "rain", "need mm", "m3"))
    for row in rows:
        print("{:<12}{:>8.2f}{:>8.2f}{:>12.2f}{:>12.2f}".format(
            row["date"], row["et0_mm"], row["rain_mm"], row["irrigation_mm"], row["irrigation_m3"]))
    print()
    print("Total: {:.2f} mm, {:.2f} m3 over {} feddan in {} days".format(
        total_mm, total_m3, args.feddan, args.days))
    print()
    print("Water the weather took from a reference crop, minus the rain. Soil moisture,")
    print("irrigation efficiency and the crop's growth stage are not included.")


if __name__ == "__main__":
    main()
