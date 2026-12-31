"""Admin domain

Every user gets an admin domain, the trunk of what they have to do with
administering the instance, like the score log. The invites are its leaves now,
under the admin domain of the admin who sent them, which replaces the id of the
user who invited. An invite of a user who is no longer there has nobody to sit
under, and is dropped.

Revision ID: 1a4741d8ecbe
Revises: 4083c4a57dc2
Create Date: 2026-11-29 17:20:11.482913

"""

from alembic import op

revision = "1a4741d8ecbe"
down_revision = "4083c4a57dc2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE admin_domain (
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
        CREATE UNIQUE INDEX ix_admin_domain_user_ref_id
        ON admin_domain (user_ref_id)
        """
    )

    op.execute(
        """
        INSERT INTO admin_domain (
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
        CREATE TABLE invite_new (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            name VARCHAR NOT NULL,
            admin_domain_ref_id INTEGER NOT NULL,
            external_id VARCHAR NOT NULL,
            email_address VARCHAR NOT NULL,
            note VARCHAR,
            expires_time DATETIME NOT NULL,
            used_by_user_ref_id INTEGER,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (admin_domain_ref_id) REFERENCES admin_domain (ref_id)
        )
        """
    )

    op.execute(
        """
        INSERT INTO invite_new (
            ref_id, version, archived, archival_reason, created_time,
            last_modified_time, archived_time, name, admin_domain_ref_id,
            external_id, email_address, note, expires_time, used_by_user_ref_id
        )
        SELECT
            i.ref_id, i.version, i.archived, i.archival_reason, i.created_time,
            i.last_modified_time, i.archived_time,
            'Invite for ' || i.email_address, ad.ref_id,
            i.external_id, i.email_address, i.note, i.expires_time,
            i.used_by_user_ref_id
        FROM invite i
        JOIN admin_domain ad ON ad.user_ref_id = i.invited_by_user_ref_id
        """
    )

    op.execute("DROP TABLE invite")
    op.execute("ALTER TABLE invite_new RENAME TO invite")

    op.execute(
        """
        CREATE UNIQUE INDEX ix_invite_external_id
        ON invite (external_id)
        """
    )


def downgrade() -> None:
    op.execute(
        """
        CREATE TABLE invite_old (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            external_id VARCHAR NOT NULL,
            email_address VARCHAR NOT NULL,
            note VARCHAR,
            invited_by_user_ref_id INTEGER NOT NULL,
            expires_time DATETIME NOT NULL,
            used_by_user_ref_id INTEGER,
            PRIMARY KEY (ref_id)
        )
        """
    )

    op.execute(
        """
        INSERT INTO invite_old (
            ref_id, version, archived, archival_reason, created_time,
            last_modified_time, archived_time, external_id, email_address, note,
            invited_by_user_ref_id, expires_time, used_by_user_ref_id
        )
        SELECT
            i.ref_id, i.version, i.archived, i.archival_reason, i.created_time,
            i.last_modified_time, i.archived_time, i.external_id,
            i.email_address, i.note, ad.user_ref_id, i.expires_time,
            i.used_by_user_ref_id
        FROM invite i
        JOIN admin_domain ad ON ad.ref_id = i.admin_domain_ref_id
        """
    )

    op.execute("DROP TABLE invite")
    op.execute("ALTER TABLE invite_old RENAME TO invite")

    op.execute(
        """
        CREATE UNIQUE INDEX ix_invite_external_id
        ON invite (external_id)
        """
    )

    op.execute("DROP TABLE admin_domain")
