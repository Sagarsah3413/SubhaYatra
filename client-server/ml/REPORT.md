# Road-status classifier: data and evaluation

The classifier reads one sentence from a Nepali English-language news report and says what
it tells a traveller about a road right now.

| Label | Meaning | Example from the data |
|---|---|---|
| `blocked` | The road is closed, obstructed or cut off | "The Prithvi Highway has been completely blocked by a landslide at Phisling." |
| `one_way` | Traffic is moving, but only one lane or alternately | "The BP Highway is operating with one-way traffic due to a landslide in Roshi." |
| `resumed` | The road has reopened, or traffic moves normally | "Two-way traffic resumed on the BP Highway to the eastern Tarai on Tuesday." |
| `irrelevant` | Anything else: background, quotes, history, bylines | "The section first suffered a major landslide in 1999." |

## Data

- **589 sentences** from **37 real road-update articles** (The Kathmandu Post and The
  Himalayan Times, 2024–2026). The URLs are listed in `article_urls.txt`.
- `collect_sentences.py` fetches the articles with the same polite fetcher and sentence
  splitter the live pipeline uses (`app/conditions/sources/news.py`), so training text and
  production text go through identical preprocessing.
- Class counts: 187 `blocked`, 56 `one_way`, 53 `resumed`, 293 `irrelevant`.
- **Labelling status:** every label is a draft (`labeled_by=draft`, `reviewed=0`). The
  drafts were written by Claude and will be reviewed by the project owner; reviewed rows
  get `labeled_by=human`, `reviewed=1`. Reviewed rows so far: **0**.

Labelling rules used for the drafts:

1. A sentence that mixes states takes the most severe one: blocked > one_way > resumed.
   For example, "Shahid Highway blocked, while Ghorahi–Tulsipur is one-way" is `blocked`.
2. Sentences reporting a blockage in the past tense inside a current news story (for
   example "had been blocked since Friday") are `blocked`. The pipeline then dates the
   alert by the article's publish time and expires it.
3. History ("in 1999 …"), forecasts, damage with no traffic consequence, and quotes
   about policy are `irrelevant`.

## Model

`train_road_model.py`: a TF-IDF FeatureUnion followed by logistic regression.

- **Word 1–2-grams:** these pick up phrases such as "completely blocked", "one-way basis"
  and "resumed two-way".
- **Character 3–5-grams (`char_wb`):** these make the model robust to transliteration
  variants such as Muglin/Mugling, Arniko/Araniko and Narayangadh/Narayanghat.
- **Logistic regression:** `class_weight="balanced"` and `C=10`, so the small `one_way`
  and `resumed` classes are not swamped. `C` was chosen by 5-fold CV over {1, 3, 10, 30};
  a linear SVM and word-only features were also tried and did no better.

Prediction runs in milliseconds on a CPU and needs no network or GPU. The saved model is
about 0.6 MB.

## Results

`evaluate.py` reproduces every number below.

| | blocked F1 | macro F1 |
|---|---|---|
| Keyword rules (block/obstruct/close → blocked, one-way → one_way, resum/reopen → resumed) | 0.791 | 0.770 |
| **This model, stratified 5-fold CV (gated metric)** | **0.818** | **0.815** |
| This model, single 25% hold-out (seed 42) | 0.745 | 0.768 |

Per-class results on the hold-out split (148 sentences):

| Label | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| blocked | 0.745 | 0.745 | 0.745 | 47 |
| irrelevant | 0.778 | 0.851 | 0.813 | 74 |
| one_way | 1.000 | 0.786 | 0.880 | 14 |
| resumed | 0.778 | 0.538 | 0.636 | 13 |

Why the gate uses CV: with about 47 `blocked` sentences in a 25% split, the F1 moves by
roughly ±0.06 between random seeds. The 5-fold score uses every sentence once as test data,
so it is the steadier number. Both figures are reported, so neither hides the other.

## Error analysis

- **Most confusions are `blocked` vs `irrelevant`.** Typical cases are damage reports with
  no explicit traffic verb ("the flood washed away 10 metres of the approach road"),
  stranded-traveller colour ("many have been left stranded overnight"), and timed closures
  ("traffic will be halted from 11am to 1pm").
- **`resumed` recall is the weakest (0.54).** Reopenings are often phrased indirectly
  ("vehicles stranded … had since departed", "operating smoothly").
- **What the pipeline does about it:**
  - A prediction below 0.6 confidence never produces a `blocked` verdict. It shows as
    `caution` instead.
  - An unconfirmed `resumed` can only clear an alert on the same corridor, never create
    one.

## How the classifier fits the pipeline

The classifier is one step in the road-alert pipeline:

1. News article.
2. Sentences.
3. **The classifier (this report).**
4. Gazetteer place matching, using rapidfuzz.
5. Highway corridor snapping, with a 5 km buffer.
6. A `RoadAlert` with a confidence score and an expiry time.
7. "Can I still do this trip?" verdicts.

## Next steps

- The project owner reviews the draft labels. Then retrain, and add the reviewed-only
  scores to this report.
- Add sentences from Nepal Police daily road bulletins, which are terse and list-like,
  to improve `one_way` and `blocked` recall on that style.
