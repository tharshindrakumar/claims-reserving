# How much should a motor insurer hold for claims it hasn't paid yet?

> **Question:** At 31 December 1997, how much should USAA have reserved for unpaid private passenger auto claims, and how uncertain was that number?
> **Answer:** The paid chain ladder gives US$1.96bn (Mack standard error US$149m; bootstrap 75th percentile US$2.05bn). Ten years later, actual payments came to US$1.75bn. The paid chain ladder over-reserved by 13% because claims were being settled faster. The incurred chain ladder came within 3%.

This project estimates outstanding claims reserves for a large US motor insurer using the standard actuarial toolkit: chain ladder, Bornhuetter–Ferguson, Mack and a bootstrap. The data is real Schedule P filings that also include what was paid later, so each method can be checked against what actually happened. The paid chain ladder overstated the reserve: claims were being paid faster than in earlier years, and the method assumes they weren't. The incurred chain ladder, which relies on case estimates, held up best. Bornhuetter–Ferguson did worst, because its prior loss ratio came from older, more expensive years. Both uncertainty models placed the actual outcome near their 3rd percentile. Models that assume a stable development pattern understate risk when that pattern changes.

## Data

- **Source:** [CAS Loss Reserving Database](https://www.casact.org/publications-research/research/research-resources/loss-reserving-data-pulled-naic-schedule-p) (Meyers & Shi, from US NAIC Schedule P). Free for research and education, not redistributed here.
- **Subset:** private passenger auto, United Services Automobile Asn Grp (USAA). Accident years 1988–1997, 10 development years each (to 2006), net of reinsurance, in US$ thousands.
- **Preparation:** case incurred = reported incurred − the company's bulk/IBNR reserve, so the IBNR is estimated here rather than taken from the company. Only data up to calendar year 1997 is used to fit the models. Calendar years 1998–2006 are held back for the back-test.

Raw data isn't committed. See [`data/README.md`](data/README.md) for how to download it.

## Method

1. **Triangles** ([`01_triangles.ipynb`](notebooks/01_triangles.ipynb)): cumulative paid and case-incurred triangles, age-to-age factors, development patterns, and a paid-to-incurred check that shows settlement speeding up.
2. **Reserves** ([`02_reserves.ipynb`](notebooks/02_reserves.ipynb)):
   - Volume-weighted chain ladder on paid and incurred (no tail; data stops at 120 months).
   - Bornhuetter–Ferguson on paid. The a-priori loss ratio is 75.8%, the premium-weighted chain ladder loss ratio of mature accident years 1988–1993 (at least 95% paid by 1997, so barely dependent on projection).
   - Mack (1993) standard error for the paid chain ladder.
   - Over-dispersed Poisson bootstrap (England & Verrall), 5,000 simulations, seed fixed in `src/config.py`.
   - Back-test: actual unpaid = paid at 120 months − paid at end-1997.

## Results

Total unpaid at 31 December 1997, US$ thousands:

| Method | Reserve | Error vs actual |
| --- | ---: | ---: |
| Chain ladder (paid) | 1,964,890 | +12.5% |
| Chain ladder (incurred) | 1,694,541 | −2.9% |
| Bornhuetter–Ferguson (a-priori LR 75.8%) | 2,138,907 | +22.5% |
| Bootstrap ODP mean | 1,966,865 | +12.7% |
| Bootstrap ODP 75th percentile | 2,049,382 | +17.4% |
| **Actual (emerged 1998–2006)** | **1,745,835** | |

Paid chain ladder uncertainty: Mack standard error 148,923 (CV 7.6%); bootstrap standard deviation 120,915. Actual falls at about the 3rd percentile of the bootstrap distribution.

![Bootstrap distribution vs actual](reports/figures/bootstrap_vs_actual.png)

## Limitations and next steps

- One US company and one line. Results show method behaviour, not an industry view.
- No tail factor, inflation adjustment or calendar-year effects.
- Paid at 120 months still includes a few thousand of open case reserves, so "actual" is very slightly understated.
- Next: Berquist–Sherman adjustment for the settlement-speed change, Cape Cod with a trended a-priori, and repeating the back-test across all companies in the database to see how often each method wins.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Download the data (see [`data/README.md`](data/README.md)), then run the notebooks in `notebooks/` in order. Every random step uses the seed in `src/config.py`, so results reproduce exactly.

## Repository layout

```
data/raw/          downloaded data (git-ignored)
data/processed/    unused; triangles are built directly from the raw file
notebooks/         01_triangles.ipynb, 02_reserves.ipynb
src/               config (seed, paths) and data.py (loads triangles)
reports/figures/   charts saved by the notebooks
```
