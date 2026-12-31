"""Machine access domain

Every user gets a machine access domain, the trunk of how they let machines act
for them, like the score log. The API keys, the MCP keys and the OAuth grants are its
leaves now, under the machine access domain of the user who made them, which
replaces the id of the user. They keep their ids, and with them the access
grants made out to their owners.

Revision ID: e1462b555f6f
Revises: 1a4741d8ecbe
Create Date: 2026-11-29 18:03:14.053362

"""

from alembic import op

revision = "e1462b555f6f"
down_revision = "1a4741d8ecbe"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE machine_access_domain (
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
        CREATE UNIQUE INDEX ix_machine_access_domain_user_ref_id
        ON machine_access_domain (user_ref_id)
        """
    )

    op.execute(
        """
        INSERT INTO machine_access_domain (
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
        CREATE TABLE api_key_new (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            machine_access_domain_ref_id INTEGER NOT NULL,
            name VARCHAR(255) NOT NULL,
            key_hash VARCHAR(255) NOT NULL,
            key_size INTEGER NOT NULL,
            last_four_digits VARCHAR(16) NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (machine_access_domain_ref_id) REFERENCES machine_access_domain (ref_id)
        )
        """
    )

    op.execute(
        """
        INSERT INTO api_key_new (
            ref_id, version, archived, archival_reason, created_time, last_modified_time, archived_time, machine_access_domain_ref_id, name, key_hash, key_size, last_four_digits
        )
        SELECT
            k.ref_id, k.version, k.archived, k.archival_reason, k.created_time, k.last_modified_time, k.archived_time, md.ref_id, k.name, k.key_hash, k.key_size, k.last_four_digits
        FROM api_key k
        JOIN machine_access_domain md ON md.user_ref_id = k.user_ref_id
        """
    )

    op.execute("DROP TABLE api_key")
    op.execute("ALTER TABLE api_key_new RENAME TO api_key")

    op.execute(
        """
        CREATE INDEX ix_api_key_machine_access_domain_ref_id ON api_key (machine_access_domain_ref_id)
        """
    )

    op.execute(
        """
        CREATE TABLE mcp_key_new (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            machine_access_domain_ref_id INTEGER NOT NULL,
            name VARCHAR(255) NOT NULL,
            key_hash VARCHAR(255) NOT NULL,
            key_size INTEGER NOT NULL,
            last_four_digits VARCHAR(16) NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (machine_access_domain_ref_id) REFERENCES machine_access_domain (ref_id)
        )
        """
    )

    op.execute(
        """
        INSERT INTO mcp_key_new (
            ref_id, version, archived, archival_reason, created_time, last_modified_time, archived_time, machine_access_domain_ref_id, name, key_hash, key_size, last_four_digits
        )
        SELECT
            k.ref_id, k.version, k.archived, k.archival_reason, k.created_time, k.last_modified_time, k.archived_time, md.ref_id, k.name, k.key_hash, k.key_size, k.last_four_digits
        FROM mcp_key k
        JOIN machine_access_domain md ON md.user_ref_id = k.user_ref_id
        """
    )

    op.execute("DROP TABLE mcp_key")
    op.execute("ALTER TABLE mcp_key_new RENAME TO mcp_key")

    op.execute(
        """
        CREATE INDEX ix_mcp_key_machine_access_domain_ref_id ON mcp_key (machine_access_domain_ref_id)
        """
    )

    op.execute(
        """
        CREATE TABLE o_auth_grant_new (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            machine_access_domain_ref_id INTEGER NOT NULL,
            name VARCHAR NOT NULL DEFAULT 'OAuth Grant',
            client_id VARCHAR NOT NULL,
            redirect_uri VARCHAR NOT NULL,
            resource VARCHAR NOT NULL,
            code_challenge VARCHAR NOT NULL,
            code_hash VARCHAR NOT NULL,
            code_redeemed BOOLEAN NOT NULL,
            refresh_hash VARCHAR NOT NULL,
            previous_refresh_hash VARCHAR NOT NULL,
            refresh_issued_time DATETIME,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (machine_access_domain_ref_id) REFERENCES machine_access_domain (ref_id)
        )
        """
    )

    op.execute(
        """
        INSERT INTO o_auth_grant_new (
            ref_id, version, archived, archival_reason, created_time,
            last_modified_time, archived_time, machine_access_domain_ref_id, name, client_id, redirect_uri, resource, code_challenge, code_hash, code_redeemed, refresh_hash, previous_refresh_hash, refresh_issued_time
        )
        SELECT
            g.ref_id, g.version, g.archived, g.archival_reason, g.created_time,
            g.last_modified_time, g.archived_time, md.ref_id, g.name, g.client_id, g.redirect_uri, g.resource, g.code_challenge, g.code_hash, g.code_redeemed, g.refresh_hash, g.previous_refresh_hash, g.refresh_issued_time
        FROM o_auth_grant g
        JOIN machine_access_domain md ON md.user_ref_id = g.user_ref_id
        """
    )

    op.execute("DROP TABLE o_auth_grant")
    op.execute("ALTER TABLE o_auth_grant_new RENAME TO o_auth_grant")

    op.execute(
        """
        CREATE INDEX ix_o_auth_grant_machine_access_domain_ref_id
        ON o_auth_grant (machine_access_domain_ref_id)
        """
    )


def downgrade() -> None:
    op.execute(
        """
        CREATE TABLE o_auth_grant_new (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            user_ref_id INTEGER NOT NULL,
            name VARCHAR NOT NULL DEFAULT 'OAuth Grant',
            client_id VARCHAR NOT NULL,
            redirect_uri VARCHAR NOT NULL,
            resource VARCHAR NOT NULL,
            code_challenge VARCHAR NOT NULL,
            code_hash VARCHAR NOT NULL,
            code_redeemed BOOLEAN NOT NULL,
            refresh_hash VARCHAR NOT NULL,
            previous_refresh_hash VARCHAR NOT NULL,
            refresh_issued_time DATETIME,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (user_ref_id) REFERENCES "user" (ref_id)
        )
        """
    )

    op.execute(
        """
        INSERT INTO o_auth_grant_new (
            ref_id, version, archived, archival_reason, created_time,
            last_modified_time, archived_time, user_ref_id, name, client_id, redirect_uri, resource, code_challenge, code_hash, code_redeemed, refresh_hash, previous_refresh_hash, refresh_issued_time
        )
        SELECT
            g.ref_id, g.version, g.archived, g.archival_reason, g.created_time,
            g.last_modified_time, g.archived_time, md.user_ref_id, g.name, g.client_id, g.redirect_uri, g.resource, g.code_challenge, g.code_hash, g.code_redeemed, g.refresh_hash, g.previous_refresh_hash, g.refresh_issued_time
        FROM o_auth_grant g
        JOIN machine_access_domain md ON md.ref_id = g.machine_access_domain_ref_id
        """
    )

    op.execute("DROP TABLE o_auth_grant")
    op.execute("ALTER TABLE o_auth_grant_new RENAME TO o_auth_grant")

    op.execute(
        """
        CREATE INDEX ix_o_auth_grant_user_ref_id
        ON o_auth_grant (user_ref_id)
        """
    )
    op.execute(
        """
        CREATE TABLE api_key_new (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            user_ref_id INTEGER NOT NULL,
            name VARCHAR(255) NOT NULL,
            key_hash VARCHAR(255) NOT NULL,
            key_size INTEGER NOT NULL,
            last_four_digits VARCHAR(16) NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (user_ref_id) REFERENCES "user" (ref_id)
        )
        """
    )

    op.execute(
        """
        INSERT INTO api_key_new (
            ref_id, version, archived, archival_reason, created_time, last_modified_time, archived_time, user_ref_id, name, key_hash, key_size, last_four_digits
        )
        SELECT
            k.ref_id, k.version, k.archived, k.archival_reason, k.created_time, k.last_modified_time, k.archived_time, md.user_ref_id, k.name, k.key_hash, k.key_size, k.last_four_digits
        FROM api_key k
        JOIN machine_access_domain md ON md.ref_id = k.machine_access_domain_ref_id
        """
    )

    op.execute("DROP TABLE api_key")
    op.execute("ALTER TABLE api_key_new RENAME TO api_key")

    op.execute(
        """
        CREATE INDEX ix_api_key_user_ref_id ON api_key (user_ref_id)
        """
    )

    op.execute(
        """
        CREATE TABLE mcp_key_new (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            user_ref_id INTEGER NOT NULL,
            name VARCHAR(255) NOT NULL,
            key_hash VARCHAR(255) NOT NULL,
            key_size INTEGER NOT NULL,
            last_four_digits VARCHAR(16) NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (user_ref_id) REFERENCES "user" (ref_id)
        )
        """
    )

    op.execute(
        """
        INSERT INTO mcp_key_new (
            ref_id, version, archived, archival_reason, created_time, last_modified_time, archived_time, user_ref_id, name, key_hash, key_size, last_four_digits
        )
        SELECT
            k.ref_id, k.version, k.archived, k.archival_reason, k.created_time, k.last_modified_time, k.archived_time, md.user_ref_id, k.name, k.key_hash, k.key_size, k.last_four_digits
        FROM mcp_key k
        JOIN machine_access_domain md ON md.ref_id = k.machine_access_domain_ref_id
        """
    )

    op.execute("DROP TABLE mcp_key")
    op.execute("ALTER TABLE mcp_key_new RENAME TO mcp_key")

    op.execute(
        """
        CREATE INDEX ix_mcp_key_user_ref_id ON mcp_key (user_ref_id)
        """
    )

    op.execute("DROP TABLE machine_access_domain")
