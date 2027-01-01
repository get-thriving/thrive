from enum import StrEnum


class WorkspaceFeature(StrEnum):
    BIG_PLANS = "big-plans"
    CHORES = "chores"
    DOCS = "docs"
    EMAIL_TASKS = "email-tasks"
    HABITS = "habits"
    INITIATIVES = "initiatives"
    JOURNALS = "journals"
    LIFE_PLAN = "life-plan"
    METRICS = "metrics"
    PRM = "prm"
    SCHEDULE = "schedule"
    SLACK_TASKS = "slack-tasks"
    SMART_LISTS = "smart-lists"
    TIME_PLANS = "time-plans"
    TODO_TASK = "todo-task"
    VACATIONS = "vacations"
    WORKING_MEM = "working-mem"

    def __str__(self) -> str:
        return str(self.value)
