from src.tasks.definitions import TASKS


def test_four_tasks_defined():
    assert len(TASKS) == 4


def test_each_task_has_required_fields():
    for task in TASKS:
        assert "id" in task
        assert "name" in task
        assert "task_prompt" in task
        assert "skill_prompt" in task
        assert "agent_prompt" in task
        assert "description" in task


def test_task_ids_are_sequential():
    ids = [t["id"] for t in TASKS]
    assert ids == ["t1", "t2", "t3", "t4"]
