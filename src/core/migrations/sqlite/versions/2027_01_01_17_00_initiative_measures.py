"""'initiative measures'

The outcomes and efforts of an initiative (RFC 0002). To tell how much of a list was
done by a day, the items of smart lists also get the time they were done. For those
that are done already it is taken to be when they last changed.

Revision ID: 0ce768fd3b25
Revises: 203b44b0989f
Create Date: 2027-01-01 17:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0ce768fd3b25"
down_revision = "203b44b0989f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE initiative_measure (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR,
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            initiative_ref_id INTEGER NOT NULL,
            name VARCHAR NOT NULL,
            role VARCHAR(16) NOT NULL,
            subject VARCHAR NOT NULL,
            target JSON NOT NULL,
            CONSTRAINT pk_initiative_measure PRIMARY KEY (ref_id),
            CONSTRAINT fk_initiative_measure_initiative_ref_id_initiative
                FOREIGN KEY (initiative_ref_id) REFERENCES initiative (ref_id)
        )
    """
    )
    op.execute(
        """
        CREATE INDEX ix_initiative_measure_initiative_ref_id
            ON initiative_measure (initiative_ref_id)
    """
    )
    op.execute(
        """
        CREATE UNIQUE INDEX ix_initiative_measure_initiative_ref_id_subject
            ON initiative_measure (initiative_ref_id, subject)
            WHERE archived = 0
    """
    )
    op.execute(
        "CREATE INDEX ix_initiative_measure_subject ON initiative_measure (subject)"
    )

    op.execute("ALTER TABLE smart_list_item ADD COLUMN completed_time DATETIME")
    op.execute(
        """
        UPDATE smart_list_item
            SET completed_time = last_modified_time
            WHERE is_done = 1
    """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE smart_list_item DROP COLUMN completed_time")
    op.execute("DROP TABLE initiative_measure")
