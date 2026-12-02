"""미해결 질문(open_questions) 익명 ID 격리 및 분석 건 삭제 시 연쇄 삭제

Revision ID: 0003
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

UPGRADE = [
    "ALTER TABLE open_questions ADD COLUMN client_id TEXT",
    "UPDATE open_questions o SET client_id = a.client_id FROM analyses a "
    "WHERE o.analysis_id = a.id AND o.client_id IS NULL",
    "DELETE FROM open_questions o WHERE o.analysis_id IS NOT NULL "
    "AND NOT EXISTS (SELECT 1 FROM analyses a WHERE a.id = o.analysis_id)",
    "ALTER TABLE open_questions ADD CONSTRAINT fk_open_questions_analysis "
    "FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE",
    "CREATE INDEX ix_open_questions_client ON open_questions (client_id, created_at DESC)",
]

DOWNGRADE = [
    "DROP INDEX IF EXISTS ix_open_questions_client",
    "ALTER TABLE open_questions DROP CONSTRAINT IF EXISTS fk_open_questions_analysis",
    "ALTER TABLE open_questions DROP COLUMN IF EXISTS client_id",
]


def upgrade() -> None:
    for stmt in UPGRADE:
        op.execute(stmt)


def downgrade() -> None:
    for stmt in DOWNGRADE:
        op.execute(stmt)
