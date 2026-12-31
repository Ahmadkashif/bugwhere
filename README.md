# bugwhere

Someone reports a bug, and the first job is to find which of hundreds of files to open. bugwhere reads the report and your project and lists the files where the bug probably is, with the reason for each.

![The demo page](demo/screenshot.png)

## Quick start

```sh
uv run bugwhere demo                              # offline, writes demo/index.html
uv run bugwhere find report.txt --project ~/code/shop
pbpaste | uv run bugwhere find - --top 10         # paste a report in
uv run pytest
```

The first line of the report is its title. The demo's project and report are made up.

## How it works

Every code file gets eight clues, each from 0 to 1:

| Clue | Weight |
|---|---|
| Shares rare words with one block of 40 lines | 2.50 |
| The report names this file | 2.51 |
| It is in the error trace, the last project file counting most | 2.36 |
| Shares rare words, whole file | 2.27 |
| Similar past commits changed it | 1.93 |
| Shares words with the title | 1.71 |
| Shares words with the file's path | 1.19 |
| Changed often lately | 0.22 |

The score is the weighted sum. The weights are in `model.json`, and come from a small fit that takes seconds. Names such as `sendReceipts` are split into words. Test files are left out unless you pass `--tests`.

It uses no language model, sends nothing anywhere, and only reads your code. It never runs it.

## Measured results

The data is JetBrains' set of real bug reports with the fix for each one. For every report, bugwhere saw the project as it was just before the fix. A guess is right if the real fix changed that file. 13 projects (276 reports) were used to design the tool and fit the weights. The table is from 14 other projects with 289 reports, scored once at the end. Every project counts the same.

| Right file in the first | 1 | 3 | 5 | 10 |
|---|---|---|---|---|
| **bugwhere** | 66.5% | 86.5% | 92.1% | 95.7% |
| Files the report names, then the best block of 40 lines | 64.0% | 83.3% | 87.8% | 94.3% |
| Files the report names, then shared words | 59.3% | 83.1% | 87.3% | 93.0% |
| Shared words, whole file | 47.8% | 76.8% | 83.4% | 90.3% |

- **In the first five, it beats the best simple rule by 4.3 points** (95% interval 1.0 to 8.7).
- **In first place, it does not clearly beat it.** The lead is 2.4 points, and the interval runs from -4.3 to 8.7.
- **The gain comes from the harder reports.** In 99 reports the file's name is already written down, and there both reach 99.4% in the first five. In the other 190, bugwhere gets 88.5% and the simple rule 81.8%.
- **It is too modest when unsure.** In the quarter of reports where it was least sure, it gave its first five files a 59% chance, and they held a right file 81% of the time. In the surest quarter it said 99% and got 99%.

## Limits

- These projects are small or medium: half of the reports had 98 files or fewer to choose from. The two largest are conan-center-index (527 files) and netbox (498). On netbox it got 77%.
- Only Python projects were measured. It also reads Java, JavaScript, Go and other common languages, but how well it does there is unknown.
- If a fix changed several files, finding one of them counts as right.
- The reports are ones that led to a merged fix, so they are probably clearer than an average report.
- It finds files that talk about the same things as the report. If the cause is somewhere that shares no words with it, it will miss. The demo shows a mild case, where the right file comes second.
- Past commits that mention the report's own number were removed, since they could give the answer away.

Projects were picked by a fixed rule in `scripts/fetch.py`. Four projects that took more than 150 seconds to download were skipped.

To repeat it: put the dataset's `py/dev` file at `data/lists/py-dev.parquet`, then run `scripts/fetch.py` until it says all are done, `scripts/clues.py design`, `scripts/score.py fit`, `scripts/clues.py test` and `scripts/score.py test`, each with `uv run --group study python`.

## Data

[Long Code Arena, bug localization](https://huggingface.co/datasets/JetBrains-Research/lca-bug-localization) by JetBrains Research, Apache 2.0. No report and no project code is in this repo, only weights and scores. See [DATA_LICENSES.md](DATA_LICENSES.md). Code is MIT.
