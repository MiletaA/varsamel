# Varsamel

**English → Serbian machine translation, in Latin or Cyrillic script, trained from scratch on Serbian.**

[Srpski](README.sr.md) · [Results](#results) · [Quick start](#quick-start) · [How it was built](#how-it-was-built) · [Limitations](#limitations)

Varsamel translates English into standard (Ekavian) Serbian and writes either alphabet directly. It was built for [EBL](#about-ebl), a reading app, and runs offline on an ordinary laptop. It keeps software placeholders such as `%s` and `{name}` intact.

On the FLORES-200 benchmark Varsamel scores **61.97 chrF++**. That is the highest of the systems we tested, and clearly ahead of Meta's NLLB-200 (54.5 billion parameters), the earlier EBL translator and Helsinki's OPUS-MT. Its 0.38-point lead over Mozilla's Firefox translator is within the margin of error, so for now the two are level.

| English | Varsamel, Latin | Varsamel, Cyrillic |
| --- | --- | --- |
| The meeting with the mayor starts tomorrow at 10 o'clock. | Sastanak sa gradonačelnikom počinje sutra u 10 časova. | Састанак са градоначелником почиње сутра у 10 часова. |
| Could not open file %s: permission denied. | Ne mogu da otvorim datoteku „%s“: ovlašćenje je odbijeno. | Не могу да отворим датотеку „%s“: овлашћење је одбијено. |

---

## Quick start

Requires Python 3.10 or newer. A GPU is optional.

```bash
git clone https://github.com/MiletaA/varsamel.git
cd varsamel
pip install -r requirements.txt
```

Download **`varsamel-models.zip`** (1.08 GB) from the [Releases](https://github.com/MiletaA/varsamel/releases) page and unzip it inside the `varsamel` folder, so that a `models/` folder appears next to `translate.py`.

```bash
python translate.py "The meeting with the mayor starts tomorrow at 10 o'clock."
```

```
latin    Sastanak sa gradonačelnikom počinje sutra u 10 časova.
cyrillic Састанак са градоначелником почиње сутра у 10 часова.
```

| Option | Meaning |
| --- | --- |
| `--script latin` or `--script cyrillic` | Only one alphabet (default: both) |
| `--model varsamel` | Teacher and small model together: the best results, needs a GPU (default) |
| `--model teacher` | The best single model; works on a processor too |
| `--model small` | The fastest model |
| `--cpu` | Run on the processor even when a GPU is present |

Run `python translate.py` without text to paste whole paragraphs; an empty line translates them. A text file works the same way: `python translate.py --model teacher < chapter.txt`.

### From Python

```python
from varsamel import Translator

translator = Translator('models', model='teacher')
translator.translate('Sublimation of the instincts lends an aid in this.')
translator.translate('Remove profile “%s”', script='cyrillic')
```

Text is split into sentences and each sentence is translated on its own.

### Models

All three use the same 32,000-piece vocabulary. Speeds were measured on a laptop with an NVIDIA RTX 5060 Laptop GPU and an AMD Ryzen 7 260 processor, with 4-beam search.

| Model | Parameters | Download | GPU, sentences per second | Processor, seconds per sentence | FLORES-200 chrF++ |
| --- | ---: | ---: | ---: | ---: | ---: |
| `varsamel` (teacher 0.8 + small 0.2) | 271 M | both | 5.8 | not recommended | **61.97** |
| `teacher` | 210 M | 837 MB | 41.6 | 1.9 | 61.58 |
| `small` | 61 M | 242 MB | 81.5 | 0.8 | 61.29 |

`varsamel` combines the two models at every word: each proposes the next word piece, and their log-probabilities are averaged with weights 0.8 and 0.2 before beam search continues.

---

## Results

All systems translated the same English sentences, and every output was scored with the same code: **chrF++** (sacreBLEU 2.5.1, character order 6, word order 2). Serbian is mapped to Latin on both sides first, so Latin and Cyrillic systems are compared fairly. The 95% intervals come from a paired bootstrap that resamples whole documents (1,000 draws). If an interval includes zero, the difference could be chance. Full numbers are in [`results/benchmarks.json`](results/benchmarks.json).

### FLORES-200 (devtest, 1,012 sentences from Wikinews, Wikivoyage and Wikibooks)

| System | Parameters | chrF++ | Varsamel minus system, 95% interval |
| --- | ---: | ---: | --- |
| **Varsamel** | 271 M | **61.97** | – |
| Mozilla Firefox Translations | 31 M | 61.59 | +0.38 (−0.08 to +0.83): level |
| Varsamel teacher | 210 M | 61.58 | |
| Varsamel small | 61 M | 61.29 | |
| Meta NLLB-200 (mixture of experts) | 54,500 M | 60.14 | +1.83 (+1.07 to +2.61): Varsamel better |
| Old EBL (OPUS-MT + EBL fine-tuning) | 77 M | 59.53 | +2.44 (+1.90 to +2.94): Varsamel better |
| Helsinki-NLP OPUS-MT `opus-mt-tc-base-en-sh` | 74 M | 57.86 | +4.10 (+3.47 to +4.74): Varsamel better |
| Google MADLAD-400 | 3,000 M | 57.23 | +4.74 (+3.95 to +5.53): Varsamel better |

**Cyrillic output, scored in Cyrillic:** Varsamel 61.05, teacher 60.52, small 60.46. Meta NLLB-200 scores 59.70.

NLLB-200's numbers come from Meta's official FLORES translations. Before scoring Varsamel, the test script rescored the archived outputs of every other system and reproduced each previously published number exactly.

### EBL public test set (1,753 English inputs in ten domains)

| Domain | Inputs | Old EBL | **Varsamel** | Difference, 95% interval |
| --- | ---: | ---: | ---: | --- |
| All | 1,753 | 60.05 | **63.05** | +2.99 (+2.51 to +3.49) |
| FLORES-200 | 1,012 | 59.53 | **61.97** | +2.44 (+1.90 to +2.94) |
| General web text | 300 | 64.54 | **67.46** | +2.91 (+1.66 to +4.22) |
| Software localization | 192 | 47.07 | **53.12** | +6.05 (+4.64 to +8.57) |
| News | 50 | 60.15 | 59.94 | −0.21 (−2.51 to +2.19): level |
| Public administration | 46 | 56.61 | **64.00** | +7.38 (+4.51 to +8.69) |
| Municipal documents | 39 | 57.64 | **62.84** | +5.20 (+2.27 to +8.73) |
| Public information | 32 | 67.78 | **72.64** | +4.86 (+1.23 to +8.78) |
| Regional public services | 32 | 64.92 | **72.24** | +7.33 (+4.18 to +10.31) |
| Engineering and business | 32 | 61.36 | 63.16 | +1.80 (−0.70 to +4.20): level |
| Public procurement | 18 | 66.84 | **74.85** | +8.01 (+4.83 to +11.35) |

### Software messages with placeholders

These are 240 messages from 16 programs (120 in Latin, 120 in Cyrillic). The programs were held out of training as whole programs. A message counts as correct only if every placeholder survives exactly, in the required order.

| | Placeholders kept, Latin | Placeholders kept, Cyrillic | chrF++, Latin | chrF++, Cyrillic |
| --- | ---: | ---: | ---: | ---: |
| Old EBL | 119 / 120 | 120 / 120 | 56.30 | 58.79 |
| **Varsamel** | **120 / 120** | **120 / 120** | **63.13** | **63.88** |

### Books, idioms and fiction

| Test | What was measured | Old EBL | Firefox | Varsamel teacher | **Varsamel** |
| --- | --- | ---: | ---: | ---: | ---: |
| 20 sentences from Freud's *Civilization and Its Discontents* and Eliade's *The Sacred and the Profane* | Key meaning fully kept | 6 | 8 | 11 | **14** |
| 42 sentences with "at bottom", "province", "solution of continuity" in literal and figurative uses | Intended sense | **28** | 18 | 20 | 20 |
| 104 sentences from short stories and Serbian folk tales | chrF++ against Serbian references | 44.26 | 43.35 | 44.51 | **44.57** |

- **Books:** Varsamel was better than Old EBL on 10 of the 20 sentences and worse on 2 (sign test p = 0.039). Against Firefox it was better on 6 and worse on none (p = 0.031).
- **Idioms:** Old EBL is clearly better. Varsamel usually translates these expressions literally (see [Limitations](#limitations)).
- **Fiction:** no difference in this row is statistically clear. On the folk tales Old EBL scores higher: their references are Vuk Karadžić's 19th-century Ijekavian originals.
- **References:** 36 of the 104 fiction references were written by an AI assistant. The other 68 are human: LIDA story translations and Vuk Karadžić's originals.
- **How the books and idioms were graded:** the translations were judged by Claude, an AI reviewer, against written criteria. System names were hidden until all grades were written down. This is not an independent human evaluation.

### How the tests were kept fair

- **No test sentences in training:** every test sentence (FLORES-200 dev and devtest, the 1,753 inputs, all development and test files) was removed from the training data. A pair was removed if either side matched a test sentence exactly, or if its English shared ten consecutive words with one. A final scan of all 12.7 million training pairs found no exact overlap.
- **Choices made on development data:** the best checkpoints, the 0.8/0.2 weighting and the placeholder check were chosen on development data only: FLORES-200 dev, and 100 software messages from five other programs. Each test set was run once, at the end.

---

## How it was built

### Training data

The data was collected from public parallel corpora, the curated sets of the earlier EBL translator, and specialist glossaries and dictionaries. It was then filtered:

1. **Serbian only:** pairs whose Serbian side is not standard Ekavian Serbian, or is not Serbian at all, were removed.
2. **Test protection and deduplication:** test sentences were removed as described above, and duplicates were dropped by 64-bit fingerprints.
3. **Meaning check:** each web-collected pair was scored by how well its Serbian side matches its English side, measured as the average log-probability under the OPUS-MT English→Serbian model. A pair was kept only if it scored at least as well as the weakest tenth of the hand-curated pairs. OPUS-MT served only as this filter; Varsamel contains none of its weights.
4. **Alignment threshold:** CCMatrix pairs were also required to have an alignment (LASER) score of 1.08 or higher.
5. **Script balance:** part of the Cyrillic pairs (32.7%) was transliterated to Latin, which is exact in Serbian, so that each alphabet makes up about half of the data.

| Source | Pairs kept |
| --- | ---: |
| HPLT v3 | 6,477,233 |
| CCMatrix | 4,935,016 |
| SETIMES, Tatoeba and MaCoCu (earlier EBL dataset) | 699,061 |
| WikiMatrix | 251,989 |
| GoURMET | 208,952 |
| Wikimedia | 119,069 |
| EBL curated sets (administration, municipal, theses, Global Voices, dictionary examples, fiction) | 26,501 |
| Specialist glossaries and dictionaries | 10,001 |
| PaSaz thesis titles | 7,030 |
| **Total** | **12,734,852** |

For placeholders, 300,000 general pairs were copied with a number that appears on both sides replaced by a software placeholder (printf, Qt, named, brace or shell style). In addition, 4,600 software messages from GNU, GNOME, KDE and Django catalogs were added in Latin, and 4,488 of them in the catalogs' own Cyrillic translations.

### Vocabulary and architecture

- **Vocabulary:** a SentencePiece unigram vocabulary of 32,000 pieces with byte fallback, learned from equal shares of English, Serbian Latin and Serbian Cyrillic. It includes two script tags, `>>srp_Latn<<` and `>>srp_Cyrl<<`. The English input starts with the tag of the alphabet to write.
- **Architecture:** Transformer encoder–decoders in the Marian layout of Hugging Face `transformers`, with shared embeddings and sinusoidal positions.

| | Layers (encoder + decoder) | Width | Attention heads | Feed-forward | Parameters |
| --- | --- | ---: | ---: | ---: | ---: |
| small | 6 + 6 | 512 | 8 | 2,048 | 61,046,784 |
| teacher | 6 + 6 | 1,024 | 16 | 4,096 | 210,173,952 |

### Training

Both models were trained from random weights on one NVIDIA H100. They used label smoothing 0.1, AdamW, bf16 arithmetic and an inverse-square-root learning rate, with about 24,000 Serbian word pieces per update.

- **small:** 200,000 updates at a peak learning rate of 7·10⁻⁴, in 4.3 hours (about 12 passes over the data). The best checkpoint on FLORES-200 dev was at update 190,000. It was then trained for 8,000 more updates, at learning rate 2·10⁻⁴, on 3.4 million pairs mixed with the placeholder and software data.
- **teacher:** trained from the start on the full data plus the placeholder and software data (13.3 million pairs). It ran 170,750 updates at a peak learning rate of 5·10⁻⁴ until a six-hour limit; the best checkpoint was at update 170,000.
- **varsamel:** the 0.8 / 0.2 weighting was chosen on FLORES-200 dev. The two scripts' average rose from 61.60 (teacher alone) to 62.00.

All training took about 10.5 H100 hours, $47.55 in cloud credits.

### Placeholders

Training taught the models to copy placeholders. When they are run, a small check (`varsamel.py`) also looks at beam search's candidates. It takes the first one that keeps every placeholder, or restores the exact placeholders when the damaged and missing ones match one to one. On the 240 test messages the trained models kept every placeholder on their own, and the check did not have to change anything.

---

## Limitations

- **Figurative idioms:** expressions such as *at bottom* (fundamentally), *within our province* (within our scope) and *a solution of continuity* (a break) are often translated literally.
- **One sentence at a time:** each sentence is translated without its neighbours, so gender or reference that depends on an earlier sentence can be wrong.
- **Very long sentences:** a single sentence longer than about 250 word pieces (roughly 150 words) is cut.
- **Old texts:** archaic and dialect texts, such as 19th-century folk tales, are translated into modern standard Serbian.
- **Speed:** `varsamel` combines two models and is about seven times slower than `teacher`. Use `teacher` or `small` on a processor or for large volumes.
- **Review:** like any machine translation, it can produce fluent sentences with a wrong meaning. Review the output before using it for anything important.

## About EBL

EBL is a flashcard reading app for language learners. Varsamel replaces the app's earlier translator, which was Helsinki-NLP's OPUS-MT with EBL's own fine-tuning (called *Old EBL* above).

## Credits

- **FLORES-200:** Meta AI, CC BY-SA 4.0. NLLB-200 outputs are Meta's official FLORES-200 translations.
- **Systems compared:** Helsinki-NLP OPUS-MT (CC BY 4.0); Mozilla Firefox Translations; Google MADLAD-400.
- **Training corpora** (licences of the collections; the rights to individual web texts vary):
  - HPLT, MaCoCu and GoURMET: CC0
  - CCMatrix: ODC-By
  - WikiMatrix, Wikimedia and SETIMES: CC BY-SA
  - Tatoeba: CC BY 2.0 FR
  - PaSaz thesis titles: CC BY 4.0
  - Global Voices: under its own terms
- **Software message catalogs:** GNU, GNOME, KDE and Django, under their respective free-software licences.
- **Specialist glossaries and dictionaries:** used with the rights of the project owner.

## License

- **Code** (`varsamel.py`, `translate.py`): [MIT](LICENSE).
- **Models** (`varsamel-models.zip`): [CC BY-SA 4.0](LICENSE-MODEL.md). You may use, share and adapt them, also commercially, if you credit "Varsamel by MiletaA" and release adapted models under the same licence.
