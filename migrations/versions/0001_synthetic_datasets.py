"""Store immutable synthetic datasets and their relational records."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE datasets (
            id UUID PRIMARY KEY,
            identity_key TEXT NOT NULL UNIQUE,
            origin TEXT NOT NULL CHECK (origin = 'synthetic'),
            generator_version TEXT NOT NULL,
            config JSONB NOT NULL
        );
        CREATE TABLE sessions (
            dataset_id UUID NOT NULL REFERENCES datasets(id),
            id TEXT NOT NULL,
            starts_at TIMESTAMPTZ NOT NULL,
            ends_at TIMESTAMPTZ NOT NULL,
            payload JSONB NOT NULL,
            PRIMARY KEY (dataset_id, id),
            CHECK (starts_at < ends_at)
        );
        CREATE TABLE appointments (
            dataset_id UUID NOT NULL,
            id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL,
            starts_at TIMESTAMPTZ NOT NULL,
            ends_at TIMESTAMPTZ NOT NULL,
            outcome TEXT NOT NULL,
            outcome_at TIMESTAMPTZ,
            payload JSONB NOT NULL,
            PRIMARY KEY (dataset_id, id),
            FOREIGN KEY (dataset_id, session_id) REFERENCES sessions(dataset_id, id),
            CHECK (created_at < starts_at AND starts_at < ends_at),
            CHECK (outcome IN ('attended', 'no_show', 'canceled', 'rescheduled', 'unresolved')),
            CHECK ((outcome = 'unresolved' AND outcome_at IS NULL) OR
                   (outcome != 'unresolved' AND outcome_at IS NOT NULL AND outcome_at >= created_at AND
                    ((outcome IN ('canceled', 'rescheduled') AND outcome_at < starts_at) OR
                     (outcome IN ('attended', 'no_show') AND outcome_at >= starts_at))))
        );
    """)


def downgrade():
    raise RuntimeError("Destructive downgrade is disabled; see the recovery instructions.")
