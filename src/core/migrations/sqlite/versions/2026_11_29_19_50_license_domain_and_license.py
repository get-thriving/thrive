"""License domain and license

Every user gets a license domain, the trunk of the licenses installed for them,
like the score log, and the users that exist are given one. The licenses are
its leaves: a hosted one sits under the license domain of its user, and the one
an instance holds under the license domain of the admin who uploaded it. See
ADR 0024.

Everybody starts with a license of 30 days, which the users that exist get
here, counting from now: every user who is not archived gets one for
themselves, and the oldest of them also gets the one of the instance. Which of
the two counts is the hosting's business, and the other is never looked at.
Neither is signed.

Revision ID: 195157973e97
Revises: e1462b555f6f
Create Date: 2026-11-29 19:50:14.807322

"""

from alembic import op

revision = "195157973e97"
down_revision = "e1462b555f6f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE license_domain (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            user_ref_id INTEGER NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (user_ref_id) REFERENCES "user" (ref_id)
        )
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX ix_license_domain_user_ref_id
        ON license_domain (user_ref_id)
        """
    )

    op.execute(
        """
        INSERT INTO license_domain (
            version, archived, archival_reason, created_time,
            last_modified_time, archived_time, user_ref_id
        )
        SELECT
            1, archived, archival_reason, created_time,
            last_modified_time, archived_time, ref_id
        FROM "user"
        """
    )

    op.execute(
        """
        CREATE TABLE license (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            name VARCHAR NOT NULL,
            license_domain_ref_id INTEGER NOT NULL,
            holder_kind VARCHAR NOT NULL,
            channel VARCHAR NOT NULL,
            source VARCHAR NOT NULL,
            seats INTEGER NOT NULL,
            starts_at DATETIME NOT NULL,
            ends_at DATETIME NOT NULL,
            grace_days INTEGER NOT NULL,
            status VARCHAR NOT NULL,
            token VARCHAR,
            jti VARCHAR NOT NULL,
            kid VARCHAR,
            licensee_name VARCHAR,
            licensee_email VARCHAR,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (license_domain_ref_id) REFERENCES license_domain (ref_id)
        )
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX ix_license_jti
        ON license (jti)
        """
    )

    op.execute(
        """
        CREATE INDEX ix_license_license_domain_ref_id_status
        ON license (license_domain_ref_id, status)
        """
    )

    op.execute(
        """
        CREATE INDEX ix_license_holder_kind_status
        ON license (holder_kind, status)
        """
    )

    op.execute(
        """
        INSERT INTO license (
            version, archived, created_time, last_modified_time, name,
            license_domain_ref_id, holder_kind, channel, source, seats,
            starts_at, ends_at, grace_days, status, jti
        )
        SELECT
            1, FALSE, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 'License initial-user-' || ld.ref_id,
            ld.ref_id, 'user', 'hosted', 'initial', 1,
            CURRENT_TIMESTAMP, datetime(CURRENT_TIMESTAMP, '+30 days'), 0, 'active', 'initial-user-' || ld.ref_id
        FROM license_domain ld
        JOIN "user" u ON u.ref_id = ld.user_ref_id
        WHERE u.archived = FALSE
        """
    )

    op.execute(
        """
        INSERT INTO license (
            version, archived, created_time, last_modified_time, name,
            license_domain_ref_id, holder_kind, channel, source, seats,
            starts_at, ends_at, grace_days, status, jti
        )
        SELECT
            1, FALSE, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 'License initial-instance-' || ld.ref_id,
            ld.ref_id, 'instance', 'self-hosted', 'initial', 5,
            CURRENT_TIMESTAMP, datetime(CURRENT_TIMESTAMP, '+30 days'), 0, 'active', 'initial-instance-' || ld.ref_id
        FROM license_domain ld
        JOIN "user" u ON u.ref_id = ld.user_ref_id
        WHERE u.archived = FALSE
        ORDER BY u.ref_id
        LIMIT 1
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE license")
    op.execute("DROP TABLE license_domain")
