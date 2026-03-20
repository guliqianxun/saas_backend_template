from __future__ import annotations

from app.services.task_processing.base import (
    TaskProcessingContext,
    TaskProcessingStrategy,
    TaskProcessorDefinition,
    TaskRowInput,
    TaskRowResult,
)


DEFAULT_RULES = {
    "risk": ["退款", "投诉", "异常", "故障"],
    "vip": ["vip", "高级会员", "重点客户"],
    "todo": ["待处理", "跟进", "稍后联系"],
}


class KeywordTagDemoStrategy(TaskProcessingStrategy):
    definition = TaskProcessorDefinition(
        key="keyword_tag_demo",
        name="Keyword Tag Demo",
        description=(
            "最小可跑示例：按关键词给文本打标签。"
            "新增业务可直接复制本文件并修改 process_row。"
        ),
        adapter_key="excel",
    )

    def validate_params(self, params: dict[str, object]) -> None:
        keyword_rules = params.get("keyword_rules")
        if keyword_rules is None:
            return
        if not isinstance(keyword_rules, dict):
            raise ValueError("keyword_rules must be an object mapping label to keywords")

        for label, keywords in keyword_rules.items():
            if not isinstance(label, str) or not label.strip():
                raise ValueError("keyword_rules keys must be non-empty strings")
            if isinstance(keywords, str):
                continue
            if isinstance(keywords, list) and all(isinstance(item, str) for item in keywords):
                continue
            raise ValueError(
                "Each keyword_rules value must be either a string or a list of strings"
            )

    async def process_row(
        self,
        row: TaskRowInput,
        context: TaskProcessingContext,
    ) -> TaskRowResult:
        configured_rules = context.params.get("keyword_rules") or DEFAULT_RULES
        lowered_text = row.text.lower()

        for label, keywords in configured_rules.items():
            keyword_list = [keywords] if isinstance(keywords, str) else keywords
            for keyword in keyword_list:
                if keyword.lower() in lowered_text:
                    return TaskRowResult(
                        output_value=label,
                        category=label,
                        confidence=0.9,
                        reason=f"Matched keyword '{keyword}'",
                        item_status="processed",
                        meta={"matched_keyword": keyword},
                    )

        return TaskRowResult(
            output_value="other",
            category="other",
            confidence=0.5,
            reason="No configured keyword matched",
            item_status="processed",
            meta={"matched_keyword": None},
        )
