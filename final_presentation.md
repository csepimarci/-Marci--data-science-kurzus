# What will next year's cars cost to drive? — Final project

**Márton Csepregi** · Data Science workshop, final project · full analysis: `final_presentation.ipynb` ·
numbers: `results.json` · figures: `build_assets.py`

> **Result:** on the locked test (model years 2024–2025), the final **two-stage model** (stage 1: the car's measured cost
> in the previous model year, the "lag" of lesson 5; stage 2: a Random Forest for cars never sold before) prices a car's
> annual fuel cost with an average error of **$85** [95% CI: $75; $96], against $129 for XGBoost, $119 for a Random
> Forest alone and $270 for a linear model. Cross-validation had predicted $91.

## 1. Question and target

Every year hundreds of new car models come out. For each one: **what will it cost to drive for a year?** The target is
the EPA's **annual fuel cost** (USD per year: 15,000 miles at today's fuel prices), which is in the same unit for every
car, from gasoline to electric. The use case is pricing the cars of a **new model year** from their specification, using
only older model years. A buyer who is told a car is cheaper to run than it really is loses money, so besides the
error I also watch the **bias** (predicted total ÷ actual total).

Metrics, chosen in advance: **MAE** is the main one (average error per car, in dollars, easy to read), plus RMSE,
WAPE, R² and the bias.

**Data.** The official US fuel economy database ([fueleconomy.gov](https://www.fueleconomy.gov/feg/download.shtml),
public domain): 50,647 lab-tested car variants, 1984–2027, 84 columns. After cleaning: **48,656 cars, 1984–2025**.

## 2. EDA

![The electric wave](assets/fp_mix.png)

- **The electric wave hits exactly the test years:** electric cars are 26% of the 2025 models, but only 1% of all the
  older data. The test is therefore harder than any validation year.
- An electric car costs **$800 a year** to drive, a gasoline car **$3,450**, a hybrid $2,750.
- For gasoline cars, engine size alone correlates 0.78 with the cost.
- **Diesels look the most expensive ($4,100)**, but in the US they are mostly big pickups. The vehicle class matters.

![The target](assets/fp_cost.png)

## 3. Cleaning: columns that know the answer

![Columns that know the answer](assets/fp_leaks.png)

With every column, XGBoost misses by **$5 per car (R² = 0.999)**. Without the leaks, $131. **21 columns** are the
target in another unit: miles per gallon (city, highway, combined), CO₂, barrels of oil per year, "you save/spend vs. an
average car", the EPA scores, the electric range. All of them are measured in the same lab test as the cost, so a new
car does not have them before it is priced. Dropped. Only the spec sheet stays: year, engine size, cylinders, turbo,
supercharger, transmission, gears, electric motor power, fuel kind, vehicle class, drive, make, fuel type.

| Decision | Why |
|---|---|
| drop 45 cars with a cost of 0 | hydrogen and natural-gas cars the EPA does not price |
| drop 1,951 cars of model years 2026–27 | preliminary data |
| electric cars: engine size and cylinders → missing, plus an "electric" flag | they have no engine; it is not an error (all 1,116 electric cars) |
| electric motor power (kW) parsed from the text column `evMotor` | the only power figure for electric cars |
| vehicle class without "2WD/4WD" | the drive is a separate column |
| linear model: median + "was missing" flag; trees: missing stays missing | the flag lets the linear model tell electric cars apart |
| 4,964 near-duplicates (same model, year, engine, transmission) kept | they are real variants; the split is by time, so a later year never leaks into an earlier one |

**Audit of the cleaning** (done after the test, so nothing below changed the model):
- **Names that change over time.** The EPA renamed its classes in 2013 ("Sport Utility Vehicle" became "Small" and
  "Standard Sport Utility Vehicle") and its drive labels around 2010 ("4-Wheel or All-Wheel Drive" split into two).
  Merging these and adding a common body type (car, SUV, pickup, van, wagon…) changes the CV error by
  **+$0.1 ± 1.3** (2/5 folds better): the trees already cope, so I left them as they are.
- **2,058 exact duplicates** (every column and the cost identical): variants that differ only in columns I do not use.
  They are kept; under a time split they cannot leak.
- **1,661 groups of cars with identical specs but different costs:** the spec sheet cannot tell them apart. This is a
  floor that no model can go below.
- **The extremes are real:** the most expensive car is the 1988–90 Lamborghini Countach (12 cylinders, $11,050 a year);
  the priciest electric car is the 1998 Chevrolet S10 Electric ($2,700), an early lead-acid EV. Nothing was dropped
  as an outlier.

## 4. Split first

**Dev: 1984–2023 (46,114 cars). Test: model years 2024–2025 (2,542 cars), locked.** The split is by time, because
the model must price *future* model years: a random split would let it learn from the very years it predicts.
Cross-validation is **walk-forward**: validate on 2019, 2020, 2021, 2022 and 2023 (1,254–1,343 cars each), each
time training only on the years before. Every model gets the **same five folds**. The test runs the same way: 2024 is
predicted from ≤2023, and 2025 from ≤2024.

## 5–6. Baseline models and metrics

![Model ladder](assets/fp_ladder.png)

| Walk-forward CV (2019–2023) | MAE | RMSE | R² | bias | vs. XGBoost (MAE, paired) |
|---|---|---|---|---|---|
| mean | $900 | $1,154 | −0.13 | 1.124 | +$769 ± 71 |
| naive: median by fuel kind × class | $633 | $833 | 0.41 | 0.987 | +$501 ± 25 |
| linear (log cost, one-hot, missing flags) | $278 | $381 | 0.88 | 0.975 | +$147 ± 13 |
| decision tree | $146 | $239 | 0.95 | 0.994 | +$15 ± 7 |
| XGBoost | $131 | $199 | 0.97 | 0.997 | – |
| **Random Forest** | **$122** | **$198** | **0.97** | **0.996** | **−$10 ± 6 (5/5 folds better)** |

**Is the problem linear?** The feedback on my exploration suggested it is. In R² it almost is: the linear model explains
88% of the variance. But it misses by **more than twice as much** as the trees, in all 5 folds, and prices 2.5% too
low. Even a single decision tree beats it by $132. Section 7 shows why.

## 7. Feedback loop

![Carry-overs vs. new configurations](assets/fp_seen_new.png)

**Where the models go wrong.** I split the validation cars by whether their exact configuration (make, model, engine,
transmission, drive, fuel, class) was already sold in an earlier model year. **82% of a new model year are
carry-overs.** On those, the naive rule **"same car, last year's cost" misses by only $67**, better than every model
(Random Forest $104, XGBoost $116, linear $267). On the 18% truly new cars, the trees miss by ~$200 and the linear
model by $331. (For new *electric* cars the linear model, $150, beats XGBoost, $188.)

**Hypothesis:** the models do not remember what the same car cost last year. **New feature:** last year's cost of the
same configuration, and how many years ago it was. It uses strictly earlier model years only, which are always known
when a new year is priced, so it does not leak. I also gave the linear model **interactions** (engine size × big
vehicle, × all-wheel drive, × turbo; year × fuel kind), to test whether it can catch up.

![Feedback loop](assets/fp_feedback.png)

**Result, paired on the same 5 folds:** last year's cost helps every model: XGBoost **−$24.0 ± 5.1**, Random Forest
−$16.4 ± 5.1, linear −$28.5 ± 4.0 (all 5/5 folds better). The interactions add only **−$4.3 ± 4.0** to the linear
model, about the size of the noise, and it stays **$138 ± 11 behind** XGBoost with the same feature. The best of all is
a **two-stage model: if the configuration is known, take last year's cost; if it is new, ask the Random Forest:**
**$91 per car**, −$14.0 ± 1.5 against the best single model (5/5 folds). The models with the new feature still do not
match the plain lookup on carry-overs ($81–87 vs. $67), so the rule wins.

## 8. Tuning

The rule leaves the model only the **new** configurations, so I tuned it on those: 12 random XGBoost settings and 5
Random Forest settings, scored on 2019–2021, then checked on 2022–2023, which the search never saw. The best XGBoost
($190 vs. $200 for the default in the search) **did not hold up**: on the unseen folds it was better in one year and
worse in the other ($189 / $218 vs. $196 / $215). The default Random Forest was best there ($177 / $202). So the
simpler model stays.

**The final model, fixed before the test — a two-stage model:**
1. **Stage 1, carry-over cars (≈80%):** the configuration's measured cost in its most recent earlier model year. This is
   the lag feature of lesson 5 ("same hour last week"), used directly, because section 7 showed that no model beats it
   on these cars.
2. **Stage 2, new cars (≈20%):** a Random Forest (300 trees, min. 2 cars per leaf, half the features per split) trained
   on all earlier years, from the spec sheet alone. This is where the machine learning does the work: it misses by
   ~$180 here, a linear model by ~$270.

## 9. The test set, once

![Final test](assets/fp_test.png)

| 2024–2025 (2,542 cars) | MAE [95% bootstrap CI] | RMSE | R² | bias |
|---|---|---|---|---|
| **final model** | **$85 [$75; $96]** | **$170** | **0.984** | **0.997** |
| Random Forest | $119 [$106; $133] | $195 | 0.978 | 0.999 |
| XGBoost | $129 [$114; $144] | $198 | 0.978 | 1.001 |
| naive: same car last year | $153 [$130; $179] | $390 | 0.914 | 0.992 |
| linear + last year's cost | $248 [$224; $273] | $359 | 0.927 | 0.963 |
| linear (log cost) | $270 [$240; $301] | $396 | 0.911 | 0.958 |
| naive: median by fuel kind × class | $557 [$506; $614] | $773 | 0.661 | 0.987 |

**Paired differences** (final minus the other, 95% CI from the same resamples): vs. XGBoost **−$43 [−$56; −$33]**,
vs. Random Forest −$34 [−$44; −$26], vs. "same car last year" −$68 [−$88; −$49], vs. linear −$185 [−$211; −$160]. No
interval touches 0. The bootstrap resamples **car models** (338 make–model groups), not single rows, so the variants of
one model stay together.

**Where the errors are:** on the 2,039 carry-overs the final model misses by $62, on the 503 new configurations by
$179, the same as XGBoost ($176), and on the 592 electric cars by $66 (XGBoost $81, linear $111). The test confirms the
CV ($91 → $85). 2024: $81, 2025: $90.

### Is the model overfitted? Is it biased?

| Average error per car | on its own training data | walk-forward CV | locked test |
|---|---|---|---|
| **final model** | $78 | $91 | **$85** |
| Random Forest | $74 | $122 | $119 |
| XGBoost | $109 | $131 | $129 |
| linear | $236 | $278 | $270 |

**No sign of overfitting.** The final model's error grows only 1.2× from its training data to unseen years, it is
stable over the 5 folds ($77–103), and the test ($85) is in line with the CV ($91). The Random Forest alone memorises
more (1.6×), which is one more reason why the lookup rule beats it on carry-over cars.

**No systematic bias** (predicted total ÷ actual total on the test, 1 = no bias):

| Group | bias | | Group | bias |
|---|---|---|---|---|
| gasoline (1,393) | 0.995 | | carry-over cars (2,039) | 0.997 |
| hybrid (429) | 1.008 | | new configurations (503) | 0.995 |
| electric (592) | 0.989 | | cheapest 20% of predictions | 0.992 |
| SUV / pickup / van (1,500) | 0.996 | | priciest 20% of predictions | 0.996 |
| cars (1,042) | 0.998 | | 2024 / 2025 | 0.993 / 1.002 |

Every group is within ±1.1%. The largest gaps are by make: Mercedes-Benz is priced 2.5% too low, Mazda 2.1% too high.
On average the model misses by **3.8% of a car's cost** (new configurations: 8.6%, electric cars: 7.3%).

**Honesty note:** the test ran once. Before that, the test code was tried on the dev years 2022–2023 only (a dry run),
so that a bug could not force a second look. One earlier notebook run stopped on a timeout in the baseline section,
long before the test, when the computer went to sleep.

## 10. Limitations

1. **Fuel only, not the full cost of owning a car.** Service, repairs, insurance and depreciation are not in the EPA
   data, and every variant counts once, however many were sold. The cost also uses today's fuel prices, so it compares
   the cars' technology, not what owners paid in their year.
2. **A "configuration" is matched by text** (make, model name, engine, transmission…): a renamed model looks new and is
   priced by the Random Forest, so the carry-over share may be understated.
3. **New electric cars are few** (137 new electric configurations in all five validation years), so the results for
   them are the least certain, and the EPA's lab cycle is not real-world driving.
