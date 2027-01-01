"""'initiatives'

Plans that are bigger than a big plan and more concrete than a goal (RFC 0002). Every
workspace there is gets the collection its initiatives go in, and the feature, off.

Revision ID: 203b44b0989f
Revises: 9d2b6f41ce78
Create Date: 2027-01-01 12:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "203b44b0989f"
down_revision = "9d2b6f41ce78"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE initiative_collection (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR,
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            workspace_ref_id INTEGER NOT NULL,
            CONSTRAINT pk_initiative_collection PRIMARY KEY (ref_id),
            CONSTRAINT fk_initiative_collection_workspace_ref_id_workspace
                FOREIGN KEY (workspace_ref_id) REFERENCES workspace (ref_id)
        )
    """
    )
    op.execute(
        """
        CREATE UNIQUE INDEX ix_initiative_collection_workspace_ref_id
            ON initiative_collection (workspace_ref_id)
    """
    )
    op.execute(
        """
        INSERT INTO initiative_collection (
            version,
            archived,
            archival_reason,
            created_time,
            last_modified_time,
            archived_time,
            workspace_ref_id
        )
        SELECT
            1,
            archived,
            archival_reason,
            created_time,
            last_modified_time,
            archived_time,
            ref_id
        FROM workspace
    """
    )

    op.execute(
        """
        CREATE TABLE initiative (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR,
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            initiative_collection_ref_id INTEGER NOT NULL,
            aspect_ref_id INTEGER NOT NULL,
            chapter_ref_id INTEGER,
            goal_ref_id INTEGER,
            name VARCHAR NOT NULL,
            status VARCHAR(16) NOT NULL,
            is_key BOOLEAN NOT NULL,
            start_date VARCHAR(7) NOT NULL,
            end_date VARCHAR(7) NOT NULL,
            working_time DATETIME,
            completed_time DATETIME,
            CONSTRAINT pk_initiative PRIMARY KEY (ref_id),
            CONSTRAINT fk_initiative_initiative_collection_ref_id_initiative_collection
                FOREIGN KEY (initiative_collection_ref_id)
                REFERENCES initiative_collection (ref_id),
            CONSTRAINT fk_initiative_aspect_ref_id_aspect
                FOREIGN KEY (aspect_ref_id) REFERENCES aspect (ref_id),
            CONSTRAINT fk_initiative_chapter_ref_id_chapter
                FOREIGN KEY (chapter_ref_id) REFERENCES chapter (ref_id),
            CONSTRAINT fk_initiative_goal_ref_id_goal
                FOREIGN KEY (goal_ref_id) REFERENCES goal (ref_id)
        )
    """
    )
    op.execute(
        """
        CREATE INDEX ix_initiative_initiative_collection_ref_id
            ON initiative (initiative_collection_ref_id)
    """
    )
    op.execute("CREATE INDEX ix_initiative_aspect_ref_id ON initiative (aspect_ref_id)")
    op.execute(
        "CREATE INDEX ix_initiative_chapter_ref_id ON initiative (chapter_ref_id)"
    )
    op.execute("CREATE INDEX ix_initiative_goal_ref_id ON initiative (goal_ref_id)")

    op.execute(
        """
        UPDATE workspace
            SET feature_flags = json_set(feature_flags, '$.initiatives', json('false'))
    """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE workspace
            SET feature_flags = json_remove(feature_flags, '$.initiatives')
    """
    )
    op.execute("DROP TABLE initiative")
    op.execute("DROP TABLE initiative_collection")
