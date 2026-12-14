# MM-CML: A Comprehensive Benchmark for Chinese Minority Languages and Cultural Knowledge in Multimodal Large Language Models

**Accepted to AAAI 2027**

Jing Yu, Zhipeng Ru, Xuan Zhou, Heye Wu, and Minggang Gan

This repository accompanies the MM-CML paper and provides evaluation code, sample data, and the supplementary appendix.

[Supplementary appendix (PDF)](MM-CML_AAAI2027_appendix.pdf) · [Evaluation code](code/) · [Sample data](data/) · [Data card](DATA_CARD.md)

![MM-CML benchmark overview with the General and Culture categories and example questions in four languages](assets/mm-cml-overview.png)

## 📝 Abstract

MM-CML evaluates multimodal large language models in **Tibetan, Uyghur, Kazakh, and Mongolian**. The benchmark contains **7,200 examples across 19 domains**, covering multiple-choice, true/false, and open-ended visual question answering.

- **General** uses parallel questions with matched images and task semantics to measure how visual perception, reasoning, and knowledge transfer across languages.
- **Culture** uses independently curated examples for each language community, covering material culture and heritage, customs and traditions, and humanities and arts.

In our evaluation of 11 models, the average General score dropped from **69.45** in English to **41.98** across the four target languages.

## 🚦 Project status

| Component | Status |
| --- | --- |
| Paper | Accepted to AAAI 2027 |
| Supplementary appendix | Included as a PDF |
| Evaluation code | Initial release with four language adapters and shared scoring code |
| Sample data | 24 items across four languages and six categories |
| Full dataset | 7,200 items, currently withheld |

The sample includes one item per language and category for inspecting the data format and trying the adapters. The appendix provides dataset distributions, adaptation settings, inference and scoring prompts, and additional examples.

## 📂 Repository structure

```text
MM-CML/
├── MM-CML_AAAI2027_appendix.pdf
├── assets/
│   └── mm-cml-overview.png
├── code/        # Language adapters and shared scoring code
├── data/        # Four CSV files with six samples each
├── DATA_CARD.md
└── README.md
```

## 🧪 Inference and evaluation with VLMEvalKit

1. Copy the five Python files from `code/` into the `vlmeval/dataset/` directory of your VLMEvalKit checkout. In that checkout's `vlmeval/dataset/__init__.py`, import the adapters and register the classes with the image dataset registry (`IMAGE_DATASET` in layouts that construct `DATASET_CLASSES` from multiple lists).

   ```python
   from .kk_MM_CML import KkMMCML
   from .mo_MM_CML import MoMMCML
   from .ti_MM_CML import TiMMCML
   from .uy_MM_CML import UyMMCML
   ```

2. Set `MMCML_DATA_ROOT` to the absolute path to this repository's `data/` directory, then run inference from your VLMEvalKit checkout with your configured model.

   ```bash
   export MMCML_DATA_ROOT=/absolute/path/to/MM-CML/data
   python run.py --data kk_MM_CML --model YOUR_CONFIGURED_MODEL --mode infer
   ```

   The other dataset identifiers are `mo_MM_CML`, `ti_MM_CML`, and `uy_MM_CML`.

3. To score predictions, supply the inference output with a `prediction` column to the adapter's `evaluate` method. Set up judge endpoints and credentials in your VLMEvalKit environment. The judge IDs below must resolve to your configured models.

   ```python
   from vlmeval.dataset import build_dataset

   dataset = build_dataset("kk_MM_CML")
   metrics = dataset.evaluate(
       "path/to/predictions.xlsx",
       model="gemini-2.5-flash",
       open_ended_model="qwen-flash",
       nproc=4,
   )
   ```

Multiple-choice and true/false items receive 0 or 10 for semantic agreement. Open-ended items use the mean of two judge scores. Aggregate scores are reported on a 0–100 scale. The adapters use pandas and tqdm in addition to VLMEvalKit.
