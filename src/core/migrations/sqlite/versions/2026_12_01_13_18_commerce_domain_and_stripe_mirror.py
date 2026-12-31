"""Commerce domain and Stripe mirror

What commerce keeps of Stripe (ADR 0024): the singleton commerce domain, and
under it the customers, their subscriptions, the licenses signed for them and
the events already processed. Stripe owns all of it and this mirrors it, so
there is nothing to backfill: the tables start empty, and the domain row is the
only one written.

Revision ID: 8f2df4bb2928
Revises: 195157973e97
Create Date: 2026-12-01 13:18:51.598208

"""

from alembic import op
from sqlalchemy import text

revision = "8f2df4bb2928"
down_revision = "195157973e97"
branch_labels = None
depends_on = None

_THE_COMMERCE_DOMAIN_REF_ID = 1
_THE_COMMERCE_DOMAIN_VERSION = 1
_THE_COMMERCE_DOMAIN_CREATED_TIME = "2026-12-01 00:00:00.000000"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE commerce_domain (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            PRIMARY KEY (ref_id)
        )
        """
    )

    conn = op.get_bind()
    conn.execute(
        text(
            """
            INSERT INTO commerce_domain (
                ref_id,
                version,
                archived,
                archival_reason,
                created_time,
                last_modified_time,
                archived_time
            )
            VALUES (
                :ref_id,
                :version,
                :archived,
                :archival_reason,
                :created_time,
                :last_modified_time,
                NULL
            )
            """
        ),
        {
            "ref_id": _THE_COMMERCE_DOMAIN_REF_ID,
            "version": _THE_COMMERCE_DOMAIN_VERSION,
            "archived": False,
            "archival_reason": None,
            "created_time": _THE_COMMERCE_DOMAIN_CREATED_TIME,
            "last_modified_time": _THE_COMMERCE_DOMAIN_CREATED_TIME,
        },
    )

    op.execute(
        """
        CREATE TABLE commerce_customer (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            name VARCHAR NOT NULL,
            commerce_domain_ref_id INTEGER NOT NULL,
            stripe_customer_id VARCHAR NOT NULL,
            user_ref_id INTEGER,
            email VARCHAR,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (commerce_domain_ref_id) REFERENCES commerce_domain (ref_id)
        )
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX ix_commerce_customer_stripe_customer_id
        ON commerce_customer (stripe_customer_id)
        """
    )

    # Nulls don't collide in a unique index, so only customers with a user are
    # held to one customer each.
    op.execute(
        """
        CREATE UNIQUE INDEX ix_commerce_customer_user_ref_id
        ON commerce_customer (user_ref_id)
        """
    )

    op.execute(
        """
        CREATE TABLE commerce_subscription (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            name VARCHAR NOT NULL,
            commerce_domain_ref_id INTEGER NOT NULL,
            customer_ref_id INTEGER NOT NULL,
            stripe_subscription_id VARCHAR NOT NULL,
            channel VARCHAR NOT NULL,
            price_lookup_key VARCHAR NOT NULL,
            status VARCHAR NOT NULL,
            current_period_end DATETIME NOT NULL,
            cancel_at_period_end BOOLEAN NOT NULL,
            licensee_name VARCHAR,
            last_synced_at DATETIME NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (commerce_domain_ref_id) REFERENCES commerce_domain (ref_id),
            FOREIGN KEY (customer_ref_id) REFERENCES commerce_customer (ref_id)
        )
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX ix_commerce_subscription_stripe_subscription_id
        ON commerce_subscription (stripe_subscription_id)
        """
    )

    op.execute(
        """
        CREATE INDEX ix_commerce_subscription_customer_ref_id
        ON commerce_subscription (customer_ref_id)
        """
    )

    op.execute(
        """
        CREATE TABLE commerce_issued_license (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            name VARCHAR NOT NULL,
            commerce_domain_ref_id INTEGER NOT NULL,
            subscription_ref_id INTEGER NOT NULL,
            stripe_invoice_id VARCHAR NOT NULL,
            channel VARCHAR NOT NULL,
            seats INTEGER NOT NULL,
            starts_at DATETIME NOT NULL,
            ends_at DATETIME NOT NULL,
            token VARCHAR NOT NULL,
            jti VARCHAR NOT NULL,
            revoked_at DATETIME,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (commerce_domain_ref_id) REFERENCES commerce_domain (ref_id),
            FOREIGN KEY (subscription_ref_id) REFERENCES commerce_subscription (ref_id)
        )
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX ix_commerce_issued_license_jti
        ON commerce_issued_license (jti)
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX ix_commerce_issued_license_subscription_invoice
        ON commerce_issued_license (subscription_ref_id, stripe_invoice_id)
        """
    )

    op.execute(
        """
        CREATE TABLE commerce_stripe_event (
            ref_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            archived BOOLEAN NOT NULL,
            archival_reason VARCHAR(255),
            created_time DATETIME NOT NULL,
            last_modified_time DATETIME NOT NULL,
            archived_time DATETIME,
            name VARCHAR NOT NULL,
            commerce_domain_ref_id INTEGER NOT NULL,
            stripe_event_id VARCHAR NOT NULL,
            event_type VARCHAR NOT NULL,
            processed_at DATETIME NOT NULL,
            PRIMARY KEY (ref_id),
            FOREIGN KEY (commerce_domain_ref_id) REFERENCES commerce_domain (ref_id)
        )
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX ix_commerce_stripe_event_stripe_event_id
        ON commerce_stripe_event (stripe_event_id)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE commerce_stripe_event")
    op.execute("DROP TABLE commerce_issued_license")
    op.execute("DROP TABLE commerce_subscription")
    op.execute("DROP TABLE commerce_customer")
    op.execute("DROP TABLE commerce_domain")
