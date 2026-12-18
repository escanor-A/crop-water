# شرح بالعامية المصرية

## المشكلة ببساطة

الري في مصر بيتقرر بالعادة: كل كام يوم، عدد ساعات ثابت، مهما كان الجو عامل إيه. بس كمية المية اللي المحصول بيخسرها بتتغير كل يوم مع الشمس والريح والحرارة، وفي بلد بتستهلك مية أكتر من اللي النيل بيجيبه، العادة دي غالية.

الرقم اللي بيوصف الخسارة دي اسمه **reference evapotranspiration (ET0)**: قد إيه محصول مرجعي (نجيل) بيسيب مية للهوا في اليوم، بالمليمتر. ده أول رقم في أي حسابة ري محترمة، ومش حاجة تقدر تحسها وإنت واقف بره.

البرنامج ده بيجيب ET0 والمطر لمكانك، ويحوّلهم لمليمتر ومتر مكعب للأيام الجاية.

## من فين الأرقام

- **ET0 والمطر**: من [Open-Meteo](https://open-meteo.com/en/docs)، بحساب **FAO-56 Penman-Monteith**، وهو نفس المعيار اللي منظمة الأغذية والزراعة بتستخدمه في حسابات الري. مجاني ومش محتاج key.
- **الفدان**: 4,200.83 متر مربع. مصدرين مستقلين متفقين على القيمة، والمصادر في الـ README. لاحظ إنهم بيسموا قوانين مختلفة (1958 و1994)، فالـ README بيقول القيمة والمصادر مش رقم قانون مش متأكدين منه.
- **معامل المحصول (Kc)**: مش موجود في الـ repo عن قصد. FAO-56 Table 11 فيه Kc لكل محصول ولكل مرحلة نمو، وإنت اللي بتبعته بـ `--kc`. رقم نألفه هنا هيكون أسوأ من مفيش رقم.

## الحسبة (قبل الكود)

```
احتياج المحصول (مم) = ET0 × kc
الري (مم) = أكبر من صفر، احتياج المحصول - المطر
متر مكعب = مم × المساحة (م²) ÷ 1000      # 1 مم على 1 م² = 1 لتر
المساحة (م²) = عدد الأفدنة × 4200.83
```

## `water.py` سطر بسطر

### الاستيراد والثوابت

```python
import argparse, json, urllib.parse, urllib.request

API = "https://api.open-meteo.com/v1/forecast"
FEDDAN_M2 = 4200.83
```

- `urllib.parse.urlencode` بتبني الـ **query string** من dict، فمش بنجمّع URL بالجمع اليدوي ونتلغبط في علامات `&` و`?`.
- `FEDDAN_M2` ثابت مكتوب بحروف كبيرة لأنه **constant**، والـ tests بتتأكد منه.

### جلب البيانات

```python
def daily_weather(lat, lon, days=7):
    query = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon,
        "daily": "et0_fao_evapotranspiration,precipitation_sum",
        "timezone": "Africa/Cairo", "forecast_days": days,
    })
    data = fetch_json("{}?{}".format(API, query))
    daily = data["daily"]
    return [{"date": day, "et0_mm": et0, "rain_mm": rain}
            for day, et0, rain in zip(daily["time"], daily["et0_fao_evapotranspiration"], daily["precipitation_sum"])]
```

- الـ API بيرجّع 3 **lists** متوازية: التواريخ، وقيم ET0، وقيم المطر. `zip` بتمشي عليهم مع بعض في نفس الترتيب.
- بنحوّلهم لـ list من dicts، لأن الشكل ده أسهل في القراءة بعدين من 3 lists متوازية.
- `timezone=Africa/Cairo` مهم: من غيره التواريخ بتيجي بـ UTC، واليوم ممكن يزحلق.

### حسابات المية

```python
def crop_need_mm(et0_mm, kc=1.0):
    if kc <= 0:
        raise ValueError("the crop coefficient must be positive")
    return et0_mm * kc


def irrigation_mm(et0_mm, rain_mm, kc=1.0):
    return max(0.0, crop_need_mm(et0_mm, kc) - rain_mm)


def cubic_metres(mm, area_m2=FEDDAN_M2):
    if mm < 0 or area_m2 <= 0:
        raise ValueError("depth cannot be negative and area must be positive")
    return mm * area_m2 / 1000.0
```

- `crop_need_mm` بتحوّل ET0 (لمحصول مرجعي) لاحتياج محصولك بضربه في `kc`.
- `max(0.0, ...)` مهمة: لو نزل مطر أكتر من الاحتياج، النتيجة صفر مش رقم سالب، لأن الأرض مش هترجّع مية.
- `cubic_metres`: 1 مم على 1 متر مربع = 1 لتر بالتعريف، فبعد ما نضرب في المساحة بنقسم على 1000 علشان نطلع متر مكعب.
- الشروط في أول كل دالة هي **validation**: kc سالب أو مساحة صفر مالهمش معنى.

### الـ CLI

```python
parser.add_argument("--lat", type=float, required=True, ...)
parser.add_argument("--lon", type=float, required=True, ...)
parser.add_argument("--days", type=int, default=7, ...)
parser.add_argument("--kc", type=float, default=1.0, ...)
parser.add_argument("--feddan", type=float, default=1.0, ...)
```

- `required=True` على الإحداثيات لأن البرنامج مالوش معنى من غير مكان.
- فحص `1 <= args.days <= 16` مقصود: الـ API نفسه بيسمح بـ 16 يوم، فمنع أكبر من كده بيطلّع رسالة واضحة بدل رد ناقص.
- كل الصفوف بتتحسب مرة واحدة في `rows`، وبعدين تطلع JSON أو جدول. نفس الحسبة، شكلين.

```python
    print("Water the weather took from a reference crop, minus the rain. Soil moisture,")
    print("irrigation efficiency and the crop's growth stage are not included.")
```

- السطرين دول حد الأداة. الأداة بتحسب اللي الهوا خده، مش جدول ري. الفرق بين الاتنين هو رطوبة التربة وكفاءة الري ومرحلة النمو.

## الـ tests

`test_water.py` بيختبر من غير إنترنت:

- `kc = 1.0` بيرجّع نفس ET0، و`kc = 1.15` بيضرب في 1.15.
- مطر أقل من الاحتياج، ومطر أكتر (لازم صفر)، ومفيش مطر.
- 1 مم على فدان = 4.20083 متر مكعب، وضعف المساحة = ضعف الكمية.
- المدخلات الغلط: kc صفر أو سالب، عمق سالب.

## الفقرة اللي تقولها بصوت عالي

> الري في مصر بيتقرر بالعادة، بس كمية المية اللي المحصول بيخسرها بتتغير كل يوم مع الشمس والريح. البرنامج ده بيجيب reference evapotranspiration من Open-Meteo، وهي محسوبة بطريقة FAO-56، ويضربها في معامل المحصول اللي إنت بتبعته، ويطرح المطر، ويحوّل الناتج لمتر مكعب على مساحة بالفدان. الحسبة كلها ضرب وطرح، والفدان 4200.83 متر مربع بمصدر مكتوب. وفيها اختبارات من غير إنترنت، والأداة بتقول صريح إنها بتحسب اللي الهوا خده من الأرض مش جدول ري كامل.
