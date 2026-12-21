"""'composite text columns are jsonb'

Revision ID: f370264aa01e
Revises: 7c3e5a91d2b4
Create Date: 2026-12-21 10:00:00.000000


The repositories keep every composite value in a JSONB column, but three were
made as VARCHAR: the generation extra info of email and Slack tasks and the
gen params of the life plan's evaluation task. A value written to them came
back as its JSON text, not as the value: for the extra info, which is a string,
the quotes stayed on, so no email or Slack task could be read on Postgres.

The columns become JSONB. What they hold is JSON text, as the repositories wrote
it; a value that is not (one that starts with neither a quote, a brace nor the
word null) is kept as a JSON string.
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "f370264aa01e"
down_revision = "7c3e5a91d2b4"
branch_labels = None
depends_on = None

_COLUMNS = (
    ("email_task", "generation_extra_info"),
    ("slack_task", "generation_extra_info"),
    ("life_plan", "eval_task_gen_params"),
)


def upgrade():
    for table, column in _COLUMNS:
        op.execute(
            f"""
            ALTER TABLE {table} ALTER COLUMN {column} TYPE JSONB USING (
                CASE
                    WHEN {column} IS NULL THEN NULL
                    WHEN left(ltrim({column}), 1) IN ('"', '{{', '[')
                        OR ltrim({column}) = 'null'
                        THEN {column}::jsonb
                    ELSE to_jsonb({column})
                END
            )
            """
        )


def downgrade():
    for table, column in _COLUMNS:
        op.execute(
            f"ALTER TABLE {table} ALTER COLUMN {column} TYPE VARCHAR "
            f"USING {column}::text"
        )
