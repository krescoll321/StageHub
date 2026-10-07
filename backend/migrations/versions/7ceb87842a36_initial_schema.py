"""initial schema

Revision ID: 7ceb87842a36
Revises: 
Create Date: 2026-10-06 13:48:29.142699

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7ceb87842a36'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('productions',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('season', sa.String(), nullable=False),
    sa.Column('status', sa.String(), server_default='planning', nullable=False),
    sa.Column('timezone', sa.String(), server_default='America/Boise', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('planning', 'active', 'closed', 'archived')", name=op.f('ck_productions_status')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_productions')),
    sa.UniqueConstraint('name', 'season', name=op.f('uq_productions_name_season'))
    )
    op.create_table('users',
    sa.Column('phone', sa.String(), nullable=True),
    sa.Column('pronouns', sa.String(), nullable=True),
    sa.Column('full_name', sa.String(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('email', sa.String(length=320), nullable=False),
    sa.Column('hashed_password', sa.String(length=1024), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('is_superuser', sa.Boolean(), nullable=False),
    sa.Column('is_verified', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users'))
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_table('characters',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('production_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['production_id'], ['productions.id'], name=op.f('fk_characters_production_id_productions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_characters')),
    sa.UniqueConstraint('production_id', 'name', name=op.f('uq_characters_production_id_name'))
    )
    op.create_table('person_sensitive',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('allergies', sa.Text(), nullable=True),
    sa.Column('medical_notes', sa.Text(), nullable=True),
    sa.Column('emergency_contact_name', sa.String(), nullable=True),
    sa.Column('emergency_contact_phone', sa.String(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_person_sensitive_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_person_sensitive'))
    )
    op.create_table('production_members',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('production_id', sa.Uuid(), nullable=False),
    sa.Column('role', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("role IN ('stage_manager', 'production_team', 'cast', 'crew')", name=op.f('ck_production_members_role')),
    sa.ForeignKeyConstraint(['production_id'], ['productions.id'], name=op.f('fk_production_members_production_id_productions'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_production_members_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_production_members')),
    sa.UniqueConstraint('user_id', 'production_id', name=op.f('uq_production_members_user_id_production_id'))
    )
    op.create_table('rehearsal_slots',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('production_id', sa.Uuid(), nullable=False),
    sa.Column('slot_date', sa.Date(), nullable=False),
    sa.Column('start_time', sa.Time(), nullable=False),
    sa.Column('end_time', sa.Time(), nullable=False),
    sa.Column('room', sa.String(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('end_time > start_time', name=op.f('ck_rehearsal_slots_time_range')),
    sa.ForeignKeyConstraint(['production_id'], ['productions.id'], name=op.f('fk_rehearsal_slots_production_id_productions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rehearsal_slots'))
    )
    op.create_index('ix_rehearsal_slots_production_id_slot_date', 'rehearsal_slots', ['production_id', 'slot_date'], unique=False)
    op.create_table('rehearsals',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('production_id', sa.Uuid(), nullable=False),
    sa.Column('event_date', sa.Date(), nullable=False),
    sa.Column('start_time', sa.Time(), nullable=False),
    sa.Column('end_time', sa.Time(), nullable=False),
    sa.Column('room', sa.String(), nullable=True),
    sa.Column('origin', sa.String(), server_default='manual', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("origin IN ('manual', 'solver', 'imported')", name=op.f('ck_rehearsals_origin')),
    sa.CheckConstraint('end_time > start_time', name=op.f('ck_rehearsals_time_range')),
    sa.ForeignKeyConstraint(['production_id'], ['productions.id'], name=op.f('fk_rehearsals_production_id_productions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rehearsals'))
    )
    op.create_index('ix_rehearsals_production_id_event_date', 'rehearsals', ['production_id', 'event_date'], unique=False)
    op.create_table('scenes',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('production_id', sa.Uuid(), nullable=False),
    sa.Column('scene_label', sa.String(), nullable=False),
    sa.Column('title', sa.String(), nullable=True),
    sa.Column('page_start', sa.Integer(), nullable=True),
    sa.Column('page_end', sa.Integer(), nullable=True),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('est_minutes', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('page_end >= page_start', name=op.f('ck_scenes_page_range')),
    sa.ForeignKeyConstraint(['production_id'], ['productions.id'], name=op.f('fk_scenes_production_id_productions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_scenes')),
    sa.UniqueConstraint('production_id', 'scene_label', name=op.f('uq_scenes_production_id_scene_label'))
    )
    op.create_table('show_codes',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('production_id', sa.Uuid(), nullable=False),
    sa.Column('code', sa.String(), nullable=False),
    sa.Column('role_granted', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("role_granted IN ('stage_manager', 'production_team', 'cast', 'crew')", name=op.f('ck_show_codes_role_granted')),
    sa.ForeignKeyConstraint(['production_id'], ['productions.id'], name=op.f('fk_show_codes_production_id_productions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_show_codes')),
    sa.UniqueConstraint('code', name=op.f('uq_show_codes_code'))
    )
    op.create_table('attendance',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('rehearsal_id', sa.Uuid(), nullable=False),
    sa.Column('member_id', sa.Uuid(), nullable=False),
    sa.Column('status', sa.String(), server_default='not_called', nullable=False),
    sa.Column('check_in_time', sa.DateTime(timezone=True), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status IN ('not_called', 'called', 'present', 'late', 'absent', 'excused')", name=op.f('ck_attendance_status')),
    sa.ForeignKeyConstraint(['member_id'], ['production_members.id'], name=op.f('fk_attendance_member_id_production_members'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['rehearsal_id'], ['rehearsals.id'], name=op.f('fk_attendance_rehearsal_id_rehearsals'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_attendance')),
    sa.UniqueConstraint('rehearsal_id', 'member_id', name=op.f('uq_attendance_rehearsal_id_member_id'))
    )
    op.create_table('castings',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('member_id', sa.Uuid(), nullable=False),
    sa.Column('character_id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['character_id'], ['characters.id'], name=op.f('fk_castings_character_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['member_id'], ['production_members.id'], name=op.f('fk_castings_member_id_production_members'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_castings')),
    sa.UniqueConstraint('member_id', 'character_id', name=op.f('uq_castings_member_id_character_id'))
    )
    op.create_table('conflicts',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('member_id', sa.Uuid(), nullable=False),
    sa.Column('conflict_date', sa.Date(), nullable=False),
    sa.Column('start_time', sa.Time(), nullable=False),
    sa.Column('end_time', sa.Time(), nullable=False),
    sa.Column('is_hard', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('end_time > start_time', name=op.f('ck_conflicts_time_range')),
    sa.ForeignKeyConstraint(['member_id'], ['production_members.id'], name=op.f('fk_conflicts_member_id_production_members'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_conflicts'))
    )
    op.create_index('ix_conflicts_member_id_conflict_date', 'conflicts', ['member_id', 'conflict_date'], unique=False)
    op.create_table('rehearsal_calls',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('rehearsal_id', sa.Uuid(), nullable=False),
    sa.Column('member_id', sa.Uuid(), nullable=False),
    sa.Column('call_time', sa.Time(), nullable=False),
    sa.Column('release_time', sa.Time(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('release_time IS NULL OR release_time > call_time', name=op.f('ck_rehearsal_calls_release_after_call')),
    sa.ForeignKeyConstraint(['member_id'], ['production_members.id'], name=op.f('fk_rehearsal_calls_member_id_production_members'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['rehearsal_id'], ['rehearsals.id'], name=op.f('fk_rehearsal_calls_rehearsal_id_rehearsals'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rehearsal_calls')),
    sa.UniqueConstraint('rehearsal_id', 'member_id', name=op.f('uq_rehearsal_calls_rehearsal_id_member_id'))
    )
    op.create_table('rehearsal_scenes',
    sa.Column('rehearsal_id', sa.Uuid(), nullable=False),
    sa.Column('scene_id', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['rehearsal_id'], ['rehearsals.id'], name=op.f('fk_rehearsal_scenes_rehearsal_id_rehearsals'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['scene_id'], ['scenes.id'], name=op.f('fk_rehearsal_scenes_scene_id_scenes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('rehearsal_id', 'scene_id', name=op.f('pk_rehearsal_scenes'))
    )
    op.create_table('reports',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('rehearsal_id', sa.Uuid(), nullable=False),
    sa.Column('author_id', sa.Uuid(), nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['author_id'], ['production_members.id'], name=op.f('fk_reports_author_id_production_members'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['rehearsal_id'], ['rehearsals.id'], name=op.f('fk_reports_rehearsal_id_rehearsals'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports'))
    )
    op.create_table('scene_characters',
    sa.Column('scene_id', sa.Uuid(), nullable=False),
    sa.Column('character_id', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['character_id'], ['characters.id'], name=op.f('fk_scene_characters_character_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['scene_id'], ['scenes.id'], name=op.f('fk_scene_characters_scene_id_scenes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('scene_id', 'character_id', name=op.f('pk_scene_characters'))
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('scene_characters')
    op.drop_table('reports')
    op.drop_table('rehearsal_scenes')
    op.drop_table('rehearsal_calls')
    op.drop_index('ix_conflicts_member_id_conflict_date', table_name='conflicts')
    op.drop_table('conflicts')
    op.drop_table('castings')
    op.drop_table('attendance')
    op.drop_table('show_codes')
    op.drop_table('scenes')
    op.drop_index('ix_rehearsals_production_id_event_date', table_name='rehearsals')
    op.drop_table('rehearsals')
    op.drop_index('ix_rehearsal_slots_production_id_slot_date', table_name='rehearsal_slots')
    op.drop_table('rehearsal_slots')
    op.drop_table('production_members')
    op.drop_table('person_sensitive')
    op.drop_table('characters')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
    op.drop_table('productions')
