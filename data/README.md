# Data

Raw data is git-ignored. To reproduce the analysis:

1. Download the private passenger auto file from the CAS Loss Reserving Database:
   <https://www.casact.org/publications-research/research/research-resources/loss-reserving-data-pulled-naic-schedule-p>
   (direct link: <https://www.casact.org/sites/default/files/2021-04/ppauto_pos.csv>)

   ```bash
   curl -L -o data/raw/ppauto_pos.csv https://www.casact.org/sites/default/files/2021-04/ppauto_pos.csv
   ```

2. Keep it as `data/raw/ppauto_pos.csv` (about 1 MB, 14,600 rows).
3. Run `notebooks/01_triangles.ipynb`, then `notebooks/02_reserves.ipynb`. No cleaning step writes to `data/processed/`; `src/data.py` builds the triangles straight from the raw file.

## Source and licence

- **Publisher:** Casualty Actuarial Society (CAS), compiled by Glenn Meyers and Peng Shi from US NAIC Schedule P annual statements.
- **Licence:** the CAS publishes it free for research and education. It has no formal open-data licence, so this repo links to it rather than redistributing it.
- **Coverage:** accident years 1988–1997, ten development years each (to 2006), for about 150 US insurer groups. Amounts are in US$ thousands.

## What's used

One company: **United Services Automobile Asn Grp (USAA), GRCODE 2003**, the second-largest private passenger auto writer in the file. It's big and stable, so the triangles aren't dominated by noise.

| Column | Meaning | How it's used |
| --- | --- | --- |
| `AccidentYear` | Year the accident happened | Triangle origin |
| `DevelopmentYear`, `DevelopmentLag` | Calendar year of valuation, and years since the accident year (1 = same year) | Triangle development |
| `CumPaidLoss_B` | Cumulative paid losses, net of reinsurance | Paid triangle |
| `IncurLoss_B` | Paid + case reserves + bulk/IBNR reserves | Minus `BulkLoss_B` to get case incurred |
| `BulkLoss_B` | Company's own bulk and IBNR reserves | Removed, so the IBNR is ours, not the company's |
| `EarnedPremNet_B` | Net earned premium | Exposure for loss ratios and Bornhuetter–Ferguson |

## Why this dataset

Each accident year has a full ten years of development. The analysis only uses what was known at 31 December 1997 (the upper triangle). The later diagonals, 1998–2006, show what was actually paid, so the 1997 reserve estimates can be checked against reality.
