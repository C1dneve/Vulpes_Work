"""Persistence queries and writes for assignments, criteria, evidence and personal views."""
from __future__ import annotations

import uuid
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from vulpes_work.modules.integrations.models import IntegrationConnection, SyncedIssue
from vulpes_work.modules.reviews.models import ReviewRound
from vulpes_work.modules.work.models import (
    AcceptanceCriterion, Assignment, AssignmentComment, AssignmentParticipant,
    AssignmentStateEvent, AssignmentTemplate, CriterionVersion, Evidence,
    SavedView, UserPreference,
)
from vulpes_work.modules.workspace.models import Community, Project, ProjectTeam, Team, TeamMembership


class WorkRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def assignments(self, tenant_id: uuid.UUID, state: str | None = None,
                    project_id: uuid.UUID | None = None, limit: int = 100) -> list[Assignment]:
        statement = select(Assignment).where(Assignment.tenant_id == tenant_id)
        if state:
            statement = statement.where(Assignment.state == state)
        if project_id:
            statement = statement.where(Assignment.project_id == project_id)
        return list(self.session.scalars(
            statement.order_by(Assignment.updated_at.desc()).limit(limit)
        ).all())

    def assignment(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> Assignment | None:
        return self.session.scalar(select(Assignment).where(
            Assignment.id == assignment_id, Assignment.tenant_id == tenant_id,
        ))

    def assignment_conflict(self, tenant_id: uuid.UUID, connection_id: uuid.UUID,
                            instance_id: str, issue_id: str) -> bool:
        return self.session.scalar(select(Assignment.id).where(
            Assignment.tenant_id == tenant_id, Assignment.jira_connection_id == connection_id,
            Assignment.jira_instance_id == instance_id, Assignment.jira_issue_id == issue_id,
            Assignment.is_active_issue_link.is_(True),
        )) is not None

    def assignment_state_events(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> list[AssignmentStateEvent]:
        return list(self.session.scalars(select(AssignmentStateEvent).where(
            AssignmentStateEvent.tenant_id == tenant_id,
            AssignmentStateEvent.assignment_id == assignment_id,
        ).order_by(AssignmentStateEvent.created_at, AssignmentStateEvent.id)).all())

    def active_team_member(self, tenant_id: uuid.UUID, team_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        return self.session.scalar(select(TeamMembership.id).where(
            TeamMembership.tenant_id == tenant_id, TeamMembership.team_id == team_id,
            TeamMembership.user_id == user_id, TeamMembership.status == "active",
        )) is not None

    def project(self, tenant_id: uuid.UUID, project_id: uuid.UUID) -> Project | None:
        return self.session.scalar(select(Project).where(Project.id == project_id, Project.tenant_id == tenant_id))

    def team(self, tenant_id: uuid.UUID, team_id: uuid.UUID) -> Team | None:
        return self.session.scalar(select(Team).where(Team.id == team_id, Team.tenant_id == tenant_id))

    def community(self, tenant_id: uuid.UUID, community_id: uuid.UUID) -> Community | None:
        return self.session.scalar(select(Community).where(Community.id == community_id, Community.tenant_id == tenant_id))

    def integration_connection(self, tenant_id: uuid.UUID, connection_id: uuid.UUID) -> IntegrationConnection | None:
        return self.session.scalar(select(IntegrationConnection).where(
            IntegrationConnection.id == connection_id, IntegrationConnection.tenant_id == tenant_id,
        ))

    def project_team_exists(self, tenant_id: uuid.UUID, project_id: uuid.UUID, team_id: uuid.UUID) -> bool:
        return self.session.scalar(select(ProjectTeam.id).where(
            ProjectTeam.tenant_id == tenant_id, ProjectTeam.project_id == project_id,
            ProjectTeam.team_id == team_id,
        )) is not None

    def synced_issue(self, tenant_id: uuid.UUID, connection_id: uuid.UUID,
                     instance_id: str, issue_id: str) -> SyncedIssue | None:
        return self.session.scalar(select(SyncedIssue).where(
            SyncedIssue.tenant_id == tenant_id, SyncedIssue.connection_id == connection_id,
            SyncedIssue.instance_id == instance_id, SyncedIssue.issue_id == issue_id,
        ))

    def assignment_criteria(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID,
                             required_only: bool = False) -> list[AcceptanceCriterion]:
        statement = select(AcceptanceCriterion).where(
            AcceptanceCriterion.tenant_id == tenant_id,
            AcceptanceCriterion.assignment_id == assignment_id,
        )
        if required_only:
            statement = statement.where(AcceptanceCriterion.required.is_(True))
        return list(self.session.scalars(statement.order_by(AcceptanceCriterion.created_at)).all())

    def criterion(self, tenant_id: uuid.UUID, criterion_id: uuid.UUID) -> AcceptanceCriterion | None:
        return self.session.scalar(select(AcceptanceCriterion).where(
            AcceptanceCriterion.id == criterion_id, AcceptanceCriterion.tenant_id == tenant_id,
        ))

    def criterion_evidence(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID,
                           criterion_id: uuid.UUID) -> list[Evidence]:
        return list(self.session.scalars(select(Evidence).where(
            Evidence.tenant_id == tenant_id, Evidence.assignment_id == assignment_id,
            Evidence.criterion_id == criterion_id,
        )).all())

    def assignment_comments(self, assignment_id: uuid.UUID) -> list[AssignmentComment]:
        return list(self.session.scalars(select(AssignmentComment).where(
            AssignmentComment.assignment_id == assignment_id,
        ).order_by(AssignmentComment.created_at)).all())

    def assignment_participants(self, assignment_id: uuid.UUID) -> list[AssignmentParticipant]:
        return list(self.session.scalars(select(AssignmentParticipant).where(
            AssignmentParticipant.assignment_id == assignment_id,
        )).all())

    def assignment_file_bytes(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> int:
        return int(self.session.scalar(select(func.coalesce(func.sum(Evidence.size_bytes), 0)).where(
            Evidence.tenant_id == tenant_id, Evidence.assignment_id == assignment_id,
            Evidence.kind == "file", Evidence.verification_state.in_(["quarantine", "verified"]),
        )) or 0)

    def evidence(self, tenant_id: uuid.UUID, evidence_id: uuid.UUID) -> Evidence | None:
        return self.session.scalar(select(Evidence).where(
            Evidence.id == evidence_id, Evidence.tenant_id == tenant_id,
        ))

    def latest_review_round_number(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> int:
        return int(self.session.scalar(select(ReviewRound.round_number).where(
            ReviewRound.tenant_id == tenant_id, ReviewRound.assignment_id == assignment_id,
        ).order_by(ReviewRound.round_number.desc()).limit(1)) or 0)

    def assignment_template(self, tenant_id: uuid.UUID, template_id: uuid.UUID) -> AssignmentTemplate | None:
        return self.session.scalar(select(AssignmentTemplate).where(
            AssignmentTemplate.id == template_id, AssignmentTemplate.tenant_id == tenant_id,
        ))

    def saved_views(self, tenant_id: uuid.UUID, user_id: uuid.UUID) -> list[SavedView]:
        return list(self.session.scalars(select(SavedView).where(
            SavedView.tenant_id == tenant_id, SavedView.user_id == user_id,
        ).order_by(SavedView.name)).all())

    def preference(self, tenant_id: uuid.UUID, user_id: uuid.UUID, key: str) -> UserPreference | None:
        return self.session.scalar(select(UserPreference).where(
            UserPreference.tenant_id == tenant_id, UserPreference.user_id == user_id,
            UserPreference.key == key,
        ))

    def add_assignment(self, item: Assignment) -> None: self.session.add(item)
    def add_participant(self, item: AssignmentParticipant) -> None: self.session.add(item)
    def add_state_event(self, item: AssignmentStateEvent) -> None: self.session.add(item)
    def add_criterion(self, item: AcceptanceCriterion) -> None: self.session.add(item)
    def add_criterion_version(self, item: CriterionVersion) -> None: self.session.add(item)
    def add_comment(self, item: AssignmentComment) -> None: self.session.add(item)
    def add_evidence(self, item: Evidence) -> None: self.session.add(item)
    def add_review_round(self, item: ReviewRound) -> None: self.session.add(item)
    def add_template(self, item: AssignmentTemplate) -> None: self.session.add(item)
    def add_saved_view(self, item: SavedView) -> None: self.session.add(item)
    def add_preference(self, item: UserPreference) -> None: self.session.add(item)
    def flush(self) -> None: self.session.flush()
    def refresh(self, item: object) -> None: self.session.refresh(item)

    def evidence_files_for_assignment(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> list[Evidence]:
        return list(self.session.scalars(select(Evidence).where(
            Evidence.tenant_id == tenant_id, Evidence.assignment_id == assignment_id,
            Evidence.kind == "file",
        )).all())
