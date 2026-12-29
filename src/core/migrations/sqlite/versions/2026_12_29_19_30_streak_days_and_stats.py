"""'streak days and stats'

The days a user marked a task done on, and the streaks they make up (ADR 0030).
Both start empty: the next stats run fills in the last year.

Revision ID: 5d1b7c90e3fa
Revises: 75b07e5d2412
Create Date: 2026-12-29 19:30:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "5d1b7c90e3fa"
down_revision = "75b07e5d2412"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE gamification_streak_day (
            score_log_ref_id INTEGER NOT NULL,
            date DATE NOT NULL,
            inbox_task_ref_ids JSON NOT NULL,
            habit_inbox_task_ref_ids JSON NOT NULL,
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            PRIMARY KEY (score_log_ref_id, date),
            FOREIGN KEY (score_log_ref_id) REFERENCES gamification_score_log (ref_id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE gamification_streak_stats (
            score_log_ref_id INTEGER NOT NULL,
            kind VARCHAR(12) NOT NULL,
            last_run JSON,
            best_run JSON,
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            PRIMARY KEY (score_log_ref_id, kind),
            FOREIGN KEY (score_log_ref_id) REFERENCES gamification_score_log (ref_id)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE gamification_streak_stats")
    op.execute("DROP TABLE gamification_streak_day")
