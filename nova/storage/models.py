"""Database-record documentation.

Runtime domain objects are Pydantic models in :mod:`nova.schemas`. SQLite stores
their canonical JSON plus indexed columns, deliberately avoiding a second ORM
model hierarchy that could drift from the Agent contracts.
"""

TABLES = (
    "tasks",
    "runs",
    "agent_events",
    "messages",
    "tool_calls",
    "claims",
    "artifacts",
    "evaluation_results",
    "failures",
    "policy_versions",
    "skill_versions",
    "team_policy_stats",
)

