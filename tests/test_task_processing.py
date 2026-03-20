import pytest

from app.services.task_processing.base import TaskProcessingContext, TaskRowInput
from app.services.task_processing.registry import processor_registry
from app.services.task_service import task_service


def test_registry_discovers_builtin_processors():
    keys = {item.key for item in processor_registry.list_strategies()}
    assert "template_echo" in keys
    assert "keyword_tag_demo" in keys


def test_task_service_validates_supported_extension():
    task_service.validate_submission(
        processor_key="template_echo",
        params={},
        filename="sample.xlsx",
    )

    with pytest.raises(ValueError, match="supports files"):
        task_service.validate_submission(
            processor_key="template_echo",
            params={},
            filename="sample.csv",
        )


@pytest.mark.asyncio
async def test_keyword_demo_strategy_matches_default_rule():
    strategy = processor_registry.create_strategy("keyword_tag_demo")
    result = await strategy.process_row(
        TaskRowInput(
            item_index=0,
            text="用户申请退款，需要尽快处理",
            row={"text": "用户申请退款，需要尽快处理"},
        ),
        TaskProcessingContext(
            task_id="demo-task",
            user_id=None,
            target_column="text",
            output_column="label",
            model_name=None,
            params={},
        ),
    )

    assert result.output_value == "risk"
    assert result.category == "risk"


@pytest.mark.asyncio
async def test_keyword_demo_strategy_supports_custom_rules():
    strategy = processor_registry.create_strategy("keyword_tag_demo")
    result = await strategy.process_row(
        TaskRowInput(
            item_index=0,
            text="这是一个蓝色订单，需要蓝队处理",
            row={"text": "这是一个蓝色订单，需要蓝队处理"},
        ),
        TaskProcessingContext(
            task_id="demo-task",
            user_id=None,
            target_column="text",
            output_column="label",
            model_name=None,
            params={"keyword_rules": {"blue": ["蓝色", "蓝队"]}},
        ),
    )

    assert result.output_value == "blue"
    assert result.meta == {"matched_keyword": "蓝色"}
