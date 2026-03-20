from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any

import pandas as pd


class TaskIOAdapter(ABC):
    key: str
    supported_extensions: tuple[str, ...]

    def supports_filename(self, filename: str) -> bool:
        return filename.lower().endswith(self.supported_extensions)

    def supported_extensions_label(self) -> str:
        return ", ".join(self.supported_extensions)

    @abstractmethod
    def read_input(self, file_path: str) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def ensure_target_column(self, dataframe: pd.DataFrame, target_column: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def write_output(
        self,
        dataframe: pd.DataFrame,
        *,
        output_column: str,
        output_values: list[Any],
        task_id: str,
        original_filename: str,
        output_dir: str,
    ) -> str:
        raise NotImplementedError


class ExcelTaskAdapter(TaskIOAdapter):
    key = "excel"
    supported_extensions = (".xlsx", ".xls")

    def read_input(self, file_path: str) -> pd.DataFrame:
        return pd.read_excel(file_path)

    def ensure_target_column(self, dataframe: pd.DataFrame, target_column: str) -> None:
        if target_column not in dataframe.columns:
            raise ValueError(
                f"Column '{target_column}' not found. Available: {list(dataframe.columns)}"
            )

    def write_output(
        self,
        dataframe: pd.DataFrame,
        *,
        output_column: str,
        output_values: list[Any],
        task_id: str,
        original_filename: str,
        output_dir: str,
    ) -> str:
        output_filename = f"result_{task_id}_{original_filename}"
        output_path = os.path.join(output_dir, output_filename)
        output_df = dataframe.copy()
        output_df[output_column] = output_values
        output_df.to_excel(output_path, index=False)
        return output_filename
