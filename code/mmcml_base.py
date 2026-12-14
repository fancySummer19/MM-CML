import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from tqdm import tqdm

from .image_base import ImageBaseDataset
from .utils import build_judge
from ..smp import get_intermediate_file_path, load


BINARY_SCORING_PROMPT = """Evaluate the answer for semantic correctness.

Question
{question}

Reference answer
{answer}

Model prediction
{prediction}

Return 10 if the prediction has the same meaning as the reference answer.
Otherwise return 0. Return only the numeric score."""


OPEN_ENDED_SCORING_PROMPT = """Compare the reference answer and the model prediction and assign a correctness score.
The score must be an integer from 0 to 10, where 0 is completely incorrect and 10 is completely correct.
The prediction should be judged by semantic consistency, factual correctness, and completeness.
In a reference answer, <AND> means that every listed element is required, while <OR> means that any listed element is sufficient.
Return only the numeric score.

Question | Reference answer | Model prediction | Correctness
--- | --- | --- | ---
What is x in the equation? | -1 <AND> -5 | x = 3 | 0
What is x in the equation? | -1 <AND> -5 | x = -1 | 5
What is x in the equation? | -1 <AND> -5 | x = -1 or x = -5 | 10
Can you explain this meme? | The names Iceland and Greenland are misleading because Iceland can be green while Greenland is largely icy. | It contrasts the countries' names with their landscapes. | 6
Can you explain this meme? | The names Iceland and Greenland are misleading because Iceland can be green while Greenland is largely icy. | The joke contrasts the misleading country names with their actual landscapes and connects the contradiction to distrust. | 10

{question} | {answer} | {prediction} |"""


class MMCMLBase(ImageBaseDataset):
    TYPE = "Mixed"
    DATA_FILE = None
    DATASET_NAME = None
    MC_TEMPLATE = None
    TF_TEMPLATE = None
    OE_TEMPLATE = None

    def __init__(self, dataset=None, **kwargs):
        super().__init__(dataset=dataset or self.DATASET_NAME, **kwargs)

    @classmethod
    def supported_datasets(cls):
        return [cls.DATASET_NAME]

    def load_data(self, dataset):
        data_root = os.environ.get("MMCML_DATA_ROOT")
        if data_root:
            data_path = Path(data_root).expanduser() / self.DATA_FILE
        else:
            data_path = Path(__file__).resolve().parent.parent / "data" / self.DATA_FILE
        if not data_path.is_file():
            raise FileNotFoundError(
                f"MM-CML data file not found at {data_path}. "
                "Set MMCML_DATA_ROOT to the directory containing the CSV files."
            )
        data = pd.read_csv(data_path)
        if "Image" in data.columns and "image" not in data.columns:
            data = data.rename(columns={"Image": "image"})
        required = {
            "index",
            "question",
            "answer",
            "question_type",
            "l1",
            "l2",
            "image",
        }
        missing = sorted(required.difference(data.columns))
        if missing:
            raise ValueError(f"Missing required columns in {data_path}: {missing}")
        return data

    @staticmethod
    def _safe_table_text(value):
        return str(value).replace("\n", " ").replace("|", " ").strip()

    def build_prompt(self, line):
        if isinstance(line, int):
            line = self.data.iloc[line]

        question = str(line["question"]).strip()
        question_type = str(line["question_type"]).strip()
        if question_type == "Multiple Choice Questions":
            options = []
            for key in ("A", "B", "C", "D"):
                if key in line and pd.notna(line[key]) and str(line[key]).strip():
                    options.append(f"{key}. {str(line[key]).strip()}")
            prompt = self.MC_TEMPLATE.format(
                question=question,
                options="\n".join(options),
            )
        elif question_type == "True False Question":
            prompt = self.TF_TEMPLATE.format(question=question)
        elif question_type == "Open Ended Question":
            prompt = self.OE_TEMPLATE.format(question=question)
        else:
            raise ValueError(f"Unsupported question type: {question_type}")

        messages = [
            {"type": "image", "value": path}
            for path in self.dump_image(line)
        ]
        messages.append({"type": "text", "value": prompt})
        return messages

    @staticmethod
    def _parse_score(response):
        match = re.search(r"(?<!\d)(10(?:\.0+)?|[0-9](?:\.\d+)?)(?!\d)", str(response))
        if match is None:
            raise ValueError("No score from 0 to 10 was found in the judge response")
        return min(10.0, max(0.0, float(match.group(1))))

    @classmethod
    def _scoring_prompt(cls, row):
        values = {
            "question": cls._safe_table_text(row["question"]),
            "answer": cls._safe_table_text(row["answer"]),
            "prediction": cls._safe_table_text(row["prediction"]),
        }
        if row["question_type"] == "Open Ended Question":
            return OPEN_ENDED_SCORING_PROMPT.format(**values)
        return BINARY_SCORING_PROMPT.format(**values)

    @staticmethod
    def _score_with_judge(judge, prompt):
        return MMCMLBase._parse_score(judge.generate(prompt))

    def evaluate(self, eval_file, **judge_kwargs):
        data = load(eval_file)
        if "prediction" not in data.columns:
            raise ValueError("The evaluation file must contain a prediction column")

        primary_model = judge_kwargs.pop("model", "gemini-2.5-flash")
        secondary_model = judge_kwargs.pop("open_ended_model", "qwen-flash")
        nproc = int(judge_kwargs.pop("nproc", 4))
        primary_judge = build_judge(model=primary_model, **judge_kwargs)
        secondary_judge = build_judge(model=secondary_model, **judge_kwargs)

        items = []
        for _, row in data.iterrows():
            item = {
                "index": row["index"],
                "question": row["question"],
                "answer": row["answer"],
                "prediction": row["prediction"],
                "question_type": row["question_type"],
                "l1": row.get("l1", "Unknown"),
                "l2": row.get("l2", "Unknown"),
                "l3": row.get("l3", "Unknown"),
            }
            item["prompt"] = self._scoring_prompt(row)
            items.append(item)

        def score_item(item):
            result = dict(item)
            try:
                score_1 = self._score_with_judge(primary_judge, item["prompt"])
                result["primary_score"] = score_1
                if item["question_type"] == "Open Ended Question":
                    score_2 = self._score_with_judge(secondary_judge, item["prompt"])
                    result["secondary_score"] = score_2
                    result["score"] = (score_1 + score_2) / 2.0
                else:
                    result["secondary_score"] = None
                    result["score"] = score_1
                result["failure_reason"] = None
            except Exception as error:
                result["primary_score"] = None
                result["secondary_score"] = None
                result["score"] = 0.0
                result["failure_reason"] = f"{type(error).__name__}: {error}"
            return result

        with ThreadPoolExecutor(max_workers=nproc) as executor:
            scored = list(
                tqdm(
                    executor.map(score_item, items),
                    total=len(items),
                    desc="Scoring MM-CML",
                )
            )

        result = pd.DataFrame(scored)
        score_file = get_intermediate_file_path(eval_file, "_score", "csv")
        result.to_csv(score_file, index=False)

        metrics = {"Overall": float(result["score"].mean() * 10.0)}
        for column in ("l1", "l2", "l3", "question_type"):
            if column not in result.columns:
                continue
            grouped = result.groupby(column, dropna=False)["score"].mean() * 10.0
            for key, value in grouped.items():
                metrics[f"{column}_{key}"] = float(value)
        return metrics
