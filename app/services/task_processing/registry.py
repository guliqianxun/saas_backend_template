from __future__ import annotations

import importlib
import inspect
import pkgutil

from app.services.task_processing.adapters import ExcelTaskAdapter, TaskIOAdapter
from app.services.task_processing.base import (
    TaskProcessingStrategy,
    TaskProcessorDefinition,
)
import app.services.task_processing.plugins as processor_plugins


class TaskProcessorRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, TaskIOAdapter] = {
            ExcelTaskAdapter.key: ExcelTaskAdapter(),
        }
        self._strategy_classes: dict[str, type[TaskProcessingStrategy]] = {}
        self.reload()

    def reload(self) -> None:
        self._strategy_classes.clear()
        for _, module_name, _ in pkgutil.iter_modules(processor_plugins.__path__):
            module = importlib.import_module(f"{processor_plugins.__name__}.{module_name}")
            self._register_module_strategies(module)

    def _register_module_strategies(self, module: object) -> None:
        for _, strategy_class in inspect.getmembers(module, inspect.isclass):
            if not issubclass(strategy_class, TaskProcessingStrategy):
                continue
            if strategy_class is TaskProcessingStrategy:
                continue
            if strategy_class.__module__ != getattr(module, "__name__", ""):
                continue

            definition = getattr(strategy_class, "definition", None)
            if not isinstance(definition, TaskProcessorDefinition):
                raise RuntimeError(
                    f"{strategy_class.__name__} must define TaskProcessorDefinition"
                )
            if definition.key in self._strategy_classes:
                raise RuntimeError(f"Duplicate processor key detected: {definition.key}")
            if definition.adapter_key not in self._adapters:
                raise RuntimeError(
                    f"Unknown adapter '{definition.adapter_key}' for processor {definition.key}"
                )

            self._strategy_classes[definition.key] = strategy_class

    def ensure_strategy(self, processor_key: str) -> None:
        if processor_key not in self._strategy_classes:
            available = ", ".join(sorted(self._strategy_classes))
            raise ValueError(
                f"Unknown processor_key '{processor_key}'. Available: {available}"
            )

    def create_strategy(self, processor_key: str) -> TaskProcessingStrategy:
        self.ensure_strategy(processor_key)
        return self._strategy_classes[processor_key]()

    def get_adapter(self, adapter_key: str) -> TaskIOAdapter:
        if adapter_key not in self._adapters:
            available = ", ".join(sorted(self._adapters))
            raise ValueError(f"Unknown adapter '{adapter_key}'. Available: {available}")
        return self._adapters[adapter_key]

    def get_adapter_for_processor(self, processor_key: str) -> TaskIOAdapter:
        strategy = self.create_strategy(processor_key)
        return self.get_adapter(strategy.definition.adapter_key)

    def list_strategies(self) -> list[TaskProcessorDefinition]:
        return sorted(
            (strategy_class.definition for strategy_class in self._strategy_classes.values()),
            key=lambda definition: definition.key,
        )


processor_registry = TaskProcessorRegistry()
