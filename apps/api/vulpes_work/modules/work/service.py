"""Assignment, criterion and evidence use cases with transaction boundaries."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from vulpes_work.core.authorization import ensure_assignment_access, ensure_can, ensure_master
from vulpes_work.core.config import get_settings
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.model_mixins import utcnow
from vulpes_work.domain.criteria import parse_given_when_then
from vulpes_work.core.authorization import can
from vulpes_work.domain.workflow import TERMINAL, transition
from vulpes_work.modules.integrations.models import IntegrationConnection
from vulpes_work.modules.reviews.models import ReviewRound
from vulpes_work.modules.work.models import (
    AcceptanceCriterion, Assignment, AssignmentComment, AssignmentParticipant,
    AssignmentStateEvent, AssignmentTemplate, CriterionVersion, Evidence,
    SavedView, UserPreference,
)
from vulpes_work.modules.work.repository import WorkRepository
from vulpes_work.modules.governance.audit import audit, notify
from vulpes_work.services.file_security import (
    FileRejected, clamav_scan_file, delete_storage_file, promote_clean, quarantine_storage_key,
    resolve_storage_path, validate_upload, write_quarantine,
)
from vulpes_work.modules.system.repository import SystemRepository


@dataclass(frozen=True, slots=True)
class EvidenceDownload:
    path: Path
    media_type: str
    filename: str


def assignment_dict(item: Assignment) -> dict[str, object]:
    return {
        "id": item.id, "community_id": item.community_id, "project_id": item.project_id,
        "team_id": item.team_id, "jira_connection_id": item.jira_connection_id,
        "jira_instance_id": item.jira_instance_id, "jira_issue_id": item.jira_issue_id,
        "jira_issue_key": item.jira_issue_key, "title": item.title,
        "description": item.description_snapshot, "state": item.state,
        "is_active_issue_link": item.is_active_issue_link,
        "responsible_user_id": item.responsible_user_id, "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


class WorkService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = WorkRepository(session)

    def _assignment_state_history(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID) -> list[dict[str, object]]:
        events = self.repository.assignment_state_events(tenant_id, assignment_id)
        return [{"id": event.id, "actor_id": event.actor_id, "from_state": event.from_state,
                 "to_state": event.to_state, "justification": event.justification,
                 "created_at": event.created_at} for event in events]

    def _criteria_complete(self, assignment: Assignment) -> bool:
        criteria = self.repository.assignment_criteria(assignment.tenant_id, assignment.id, required_only=True)
        for criterion in criteria:
            if criterion.is_not_applicable and criterion.na_approved_by:
                continue
            evidence = self.repository.criterion_evidence(assignment.tenant_id, assignment.id, criterion.id)
            if not any(item.verification_state in {"not_applicable", "verified"} for item in evidence):
                return False
        project = self.repository.project(assignment.tenant_id, assignment.project_id)
        # A Project with mandatory criteria cannot submit an empty checklist.
        return (bool(criteria) or not (project and project.required_criteria)) if not criteria else True

    def list_assignments(self, tenant_id: uuid.UUID, actor: object, state: str | None = None,
                         project_id: uuid.UUID | None = None, limit: int = 50) -> list[dict[str, object]]:
        items = self.repository.assignments(tenant_id, state, project_id, min(max(limit, 1), 100))
        result = []
        for item in items:
            if can(self.session, actor, "assignment.read", item):
                try:
                    ensure_assignment_access(self.session, actor, item, "assignment.read")
                except PlatformError:
                    continue
                result.append(assignment_dict(item))
        return result

    def create_assignment(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                          payload: object, request_id: str | None) -> dict[str, object]:
        project = self.repository.project(tenant_id, payload.project_id)
        team = self.repository.team(tenant_id, payload.team_id)
        connection = self.repository.integration_connection(tenant_id, payload.jira_connection_id)
        if project is None or team is None or connection is None:
            raise PlatformError("source_not_found", "Projeto, Time ou conexão Jira não encontrados", 404)
        if project.community_id != team.community_id:
            raise PlatformError("community_mismatch", "Projeto e Time precisam estar na mesma Comunidade", 409)
        if connection.provider != "jira" or not connection.enabled:
            raise PlatformError("jira_connection_invalid", "Conexão Jira inválida ou desabilitada", 409)
        ensure_master(self.session, actor, project.community_id)
        if not self.repository.project_team_exists(tenant_id, project.id, team.id):
            raise PlatformError("team_not_associated", "Time precisa estar associado ao Projeto", 409)
        issue = self.repository.synced_issue(tenant_id, connection.id, payload.instance_id, payload.issue_id)
        if issue is None:
            raise PlatformError("issue_not_synced", "Issue precisa existir na sincronização local antes da atribuição", 409)
        if issue.issue_key != payload.issue_key:
            raise PlatformError("issue_identity_mismatch", "Chave da issue não corresponde ao ID imutável sincronizado", 409)
        if project.jira_project_key and not issue.issue_key.startswith(project.jira_project_key + "-"):
            raise PlatformError("project_issue_mismatch", "Issue não pertence ao Projeto Jira selecionado", 409)
        if payload.responsible_user_id and not self.repository.active_team_member(tenant_id, team.id, payload.responsible_user_id):
            raise PlatformError("responsible_not_in_team", "Responsável precisa ter membership ativa no Time", 409)
        for participant_id in payload.participant_ids:
            if not self.repository.active_team_member(tenant_id, team.id, participant_id):
                raise PlatformError("participant_not_in_team", "Participantes precisam pertencer ao Time responsável", 409)
        item = Assignment(
            tenant_id=tenant_id, community_id=project.community_id, project_id=project.id,
            team_id=team.id, jira_connection_id=connection.id, jira_instance_id=issue.instance_id,
            jira_issue_id=issue.issue_id, jira_issue_key=issue.issue_key, title=issue.summary,
            description_snapshot=issue.description, state="assigned", is_active_issue_link=True,
            responsible_user_id=payload.responsible_user_id, created_by=user_id,
        )
        self.repository.add_assignment(item)
        self.repository.flush()
        self.repository.add_state_event(AssignmentStateEvent(
            tenant_id=tenant_id, assignment_id=item.id, actor_id=user_id, from_state="draft",
            to_state="assigned", justification="Criação a partir de issue Jira sincronizada",
        ))
        participants = set(payload.participant_ids)
        if payload.responsible_user_id:
            participants.add(payload.responsible_user_id)
        for participant_id in participants:
            self.repository.add_participant(AssignmentParticipant(
                tenant_id=tenant_id, assignment_id=item.id, team_id=item.team_id, user_id=participant_id,
            ))
            notify(self.session, tenant_id, participant_id, "assignment.created", "Nova atribuição",
                   issue.summary, "assignment", str(item.id), f"assignment:{item.id}")
        if issue.description and parse_given_when_then(issue.description).valid:
            self.repository.add_criterion(AcceptanceCriterion(
                tenant_id=tenant_id, assignment_id=item.id, title="Critério importado do Jira",
                markdown=issue.description, source="jira", required=True,
            ))
        audit(self.session, tenant_id, user_id, "assignment.created", "assignment", str(item.id),
              request_id, {"issue_id": issue.issue_id, "issue_key": issue.issue_key})
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("active_assignment_exists", "Já existe atribuição ativa para esta issue na Organização/conexão Jira", 409) from exc
        self.repository.refresh(item)
        return assignment_dict(item)

    def get_assignment(self, tenant_id: uuid.UUID, actor: object,
                       assignment_id: uuid.UUID) -> dict[str, object]:
        item = self.repository.assignment(tenant_id, assignment_id)
        if item is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, item, "assignment.read")
        criteria = self.repository.assignment_criteria(tenant_id, item.id)
        comments = self.repository.assignment_comments(item.id)
        return {
            **assignment_dict(item),
            "criteria": [{"id": c.id, "title": c.title, "markdown": c.markdown,
                          "source": c.source, "required": c.required, "version": c.version,
                          "not_applicable": c.is_not_applicable} for c in criteria],
            "comments": [{"id": c.id, "author_id": c.author_id, "body": c.body,
                           "created_at": c.created_at} for c in comments],
            "history": self._assignment_state_history(tenant_id, item.id),
        }

    def get_assignment_history(self, tenant_id: uuid.UUID, actor: object,
                               assignment_id: uuid.UUID) -> list[dict[str, object]]:
        item = self.repository.assignment(tenant_id, assignment_id)
        if item is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, item, "assignment.read")
        return self._assignment_state_history(tenant_id, item.id)

    def transition_assignment(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                              assignment_id: uuid.UUID, target_state: str, justification: str | None,
                              request_id: str | None) -> dict[str, object]:
        item = self.repository.assignment(tenant_id, assignment_id)
        if item is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, item, "assignment.update")
        if target_state in {"in_review", "approved", "changes_requested", "completed"}:
            raise PlatformError("reserved_transition", "Esta transição só pode ocorrer pelo fluxo de revisão ou pela confirmação do worker", 409)
        if target_state == "cancelled":
            if not justification or not justification.strip():
                raise PlatformError("justification_required", "Cancelamento exige justificativa", 422)
            ensure_master(self.session, actor, item.community_id)
        try:
            result = transition(item.state, target_state)
        except ValueError as exc:
            raise PlatformError("invalid_transition", str(exc), 409) from exc
        previous = item.state
        item.state = result.to_state
        if result.to_state == "cancelled":
            item.cancelled_at = utcnow()
            item.is_active_issue_link = False
        self.repository.add_state_event(AssignmentStateEvent(
            tenant_id=tenant_id, assignment_id=item.id, actor_id=user_id,
            from_state=previous, to_state=result.to_state, justification=justification,
        ))
        audit(self.session, tenant_id, user_id, "assignment.state_changed", "assignment", str(item.id),
              request_id, {"from": previous, "to": result.to_state})
        self.session.commit()
        return assignment_dict(item)

    def reopen_assignment(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                          assignment_id: uuid.UUID, mode: Literal["same", "new"],
                          justification: str, request_id: str | None) -> dict[str, object]:
        if not justification.strip():
            raise PlatformError("justification_required", "Reabertura exige justificativa", 422)
        original = self.repository.assignment(tenant_id, assignment_id)
        if original is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_master(self.session, actor, original.community_id)
        if original.state not in TERMINAL:
            raise PlatformError("not_terminal", "Somente atribuições em estado terminal podem ser reabertas", 409)
        if self.repository.assignment_conflict(tenant_id, original.jira_connection_id,
                                               original.jira_instance_id, original.jira_issue_id):
            raise PlatformError("active_assignment_exists", "Já existe outra atribuição ativa para a issue", 409)
        if mode == "same":
            item = original
            previous = item.state
            item.state = "assigned"
            item.is_active_issue_link = True
            item.completed_at = None
            item.cancelled_at = None
        elif mode == "new":
            item = Assignment(
                tenant_id=original.tenant_id, community_id=original.community_id,
                project_id=original.project_id, team_id=original.team_id,
                jira_connection_id=original.jira_connection_id, jira_instance_id=original.jira_instance_id,
                jira_issue_id=original.jira_issue_id, jira_issue_key=original.jira_issue_key,
                title=original.title, description_snapshot=original.description_snapshot,
                state="assigned", is_active_issue_link=True,
                responsible_user_id=original.responsible_user_id, created_by=user_id,
            )
            self.repository.add_assignment(item)
            self.repository.flush()
            previous = "draft"
            for participant in self.repository.assignment_participants(original.id):
                self.repository.add_participant(AssignmentParticipant(
                    tenant_id=tenant_id, assignment_id=item.id, team_id=item.team_id,
                    user_id=participant.user_id,
                ))
        else:
            raise PlatformError("invalid_mode", "mode deve ser same ou new", 422)
        self.repository.add_state_event(AssignmentStateEvent(
            tenant_id=tenant_id, assignment_id=item.id, actor_id=user_id,
            from_state=previous, to_state="assigned", justification=justification,
        ))
        audit(self.session, tenant_id, user_id, "assignment.reopened", "assignment", str(item.id),
              request_id, {"mode": mode, "previous_assignment_id": str(original.id),
                           "justification": justification})
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("active_assignment_exists", "A issue já tem atribuição ativa", 409) from exc
        return assignment_dict(item)

    def add_comment(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                    assignment_id: uuid.UUID, body: str, request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        if assignment is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, assignment, "assignment.comment")
        item = AssignmentComment(tenant_id=tenant_id, assignment_id=assignment.id,
                                 author_id=user_id, body=body)
        self.repository.add_comment(item)
        audit(self.session, tenant_id, user_id, "assignment.comment_added", "assignment",
              str(assignment.id), request_id)
        self.session.commit()
        return {"id": item.id, "body": item.body, "created_at": item.created_at}

    def add_criterion(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                      assignment_id: uuid.UUID, payload: object,
                      request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        if assignment is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, assignment, "criterion.manage")
        if assignment.state in {"approved", "completed", "cancelled"}:
            raise PlatformError("assignment_locked", "Não é possível alterar critérios em estado terminal/aprovado", 409)
        parsed = parse_given_when_then(payload.markdown)
        if not parsed.valid:
            raise PlatformError("invalid_criterion", "Critério precisa conter Given/When/Then", 422,
                                {"errors": parsed.errors})
        item = AcceptanceCriterion(tenant_id=tenant_id, assignment_id=assignment.id,
                                   title=payload.title, markdown=payload.markdown,
                                   source=payload.source, required=payload.required, version=1)
        self.repository.add_criterion(item)
        self.repository.flush()
        self.repository.add_criterion_version(CriterionVersion(
            tenant_id=tenant_id, criterion_id=item.id, version=1,
            markdown=item.markdown, changed_by=user_id,
        ))
        audit(self.session, tenant_id, user_id, "criterion.created", "criterion", str(item.id),
              request_id, {"source": item.source})
        self.session.commit()
        return {"id": item.id, "title": item.title, "markdown": item.markdown,
                "source": item.source, "version": item.version}

    def update_criterion(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                         assignment_id: uuid.UUID, criterion_id: uuid.UUID, payload: object,
                         request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        criterion = self.repository.criterion(tenant_id, criterion_id)
        if assignment is None or criterion is None or criterion.assignment_id != assignment.id:
            raise PlatformError("not_found", "Critério não encontrado nesta atribuição", 404)
        ensure_assignment_access(self.session, actor, assignment, "criterion.manage")
        if assignment.state in {"in_review", "approved", "completed", "cancelled"}:
            raise PlatformError("assignment_locked", "Critérios não podem ser alterados durante ou após a revisão", 409)
        parsed = parse_given_when_then(payload.markdown)
        if not parsed.valid:
            raise PlatformError("invalid_criterion", "Critério precisa conter Given/When/Then", 422,
                                {"errors": parsed.errors})
        criterion.version += 1
        criterion.title = payload.title
        criterion.markdown = payload.markdown
        criterion.required = payload.required
        self.repository.add_criterion_version(CriterionVersion(
            tenant_id=tenant_id, criterion_id=criterion.id, version=criterion.version,
            markdown=criterion.markdown, changed_by=user_id,
        ))
        audit(self.session, tenant_id, user_id, "criterion.version_created", "criterion", str(criterion.id),
              request_id, {"version": criterion.version})
        self.session.commit()
        return {"id": criterion.id, "version": criterion.version, "markdown": criterion.markdown}

    def mark_not_applicable(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                            assignment_id: uuid.UUID, criterion_id: uuid.UUID,
                            justification: str, request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        criterion = self.repository.criterion(tenant_id, criterion_id)
        if assignment is None or criterion is None or criterion.assignment_id != assignment.id:
            raise PlatformError("not_found", "Critério não encontrado", 404)
        ensure_master(self.session, actor, assignment.community_id)
        if assignment.state in {"in_review", "approved", "completed", "cancelled"}:
            raise PlatformError("assignment_locked", "Critério não pode ser alterado durante ou após a revisão", 409)
        if not justification.strip():
            raise PlatformError("justification_required", "Justificativa é obrigatória", 422)
        criterion.is_not_applicable = True
        criterion.na_justification = justification.strip()
        criterion.na_approved_by = user_id
        audit(self.session, tenant_id, user_id, "criterion.marked_not_applicable", "criterion",
              str(criterion.id), request_id, {"justification": justification.strip()})
        self.session.commit()
        return {"id": criterion.id, "not_applicable": True, "approved_by": user_id}

    def add_evidence(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                     assignment_id: uuid.UUID, criterion_id: uuid.UUID, payload: object,
                     request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        criterion = self.repository.criterion(tenant_id, criterion_id)
        if assignment is None or criterion is None or criterion.assignment_id != assignment.id:
            raise PlatformError("not_found", "Critério não encontrado nesta atribuição", 404)
        ensure_assignment_access(self.session, actor, assignment, "evidence.add")
        if assignment.state in {"in_review", "approved", "completed", "cancelled"}:
            raise PlatformError("assignment_locked", "Evidências não podem ser alteradas durante ou após a revisão", 409)
        if payload.kind == "link":
            parsed_url = urlsplit(payload.value)
            if parsed_url.scheme not in {"https", "http"} or not parsed_url.hostname or parsed_url.username or parsed_url.password:
                raise PlatformError("invalid_link", "Link de evidência precisa ser uma URL HTTP/HTTPS válida, sem credenciais", 422)
        item = Evidence(tenant_id=tenant_id, assignment_id=assignment.id, criterion_id=criterion.id,
                        kind=payload.kind, value=payload.value,
                        verification_state="not_applicable", created_by=user_id)
        self.repository.add_evidence(item)
        audit(self.session, tenant_id, user_id, "evidence.created", "evidence", str(item.id),
              request_id, {"kind": item.kind})
        self.session.commit()
        return {"id": item.id, "kind": item.kind, "verification_state": item.verification_state}

    def upload_evidence_file(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                             assignment_id: uuid.UUID, criterion_id: uuid.UUID,
                             filename: str | None, content_type: str | None, data: bytes,
                             request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        criterion = self.repository.criterion(tenant_id, criterion_id)
        if assignment is None or criterion is None or criterion.assignment_id != assignment.id:
            raise PlatformError("not_found", "Critério não encontrado nesta atribuição", 404)
        ensure_assignment_access(self.session, actor, assignment, "evidence.add")
        if assignment.state in {"in_review", "approved", "completed", "cancelled"}:
            raise PlatformError("assignment_locked", "Evidências não podem ser alteradas durante ou após a revisão", 409)
        settings = get_settings()
        try:
            validated = validate_upload(filename, content_type, data, settings.max_file_bytes)
        except FileRejected as exc:
            raise PlatformError("file_rejected", str(exc), 422) from exc
        current_total = self.repository.assignment_file_bytes(tenant_id, assignment.id)
        if current_total + validated.size_bytes > settings.max_assignment_bytes:
            raise PlatformError("assignment_files_too_large", "Limite total de arquivos por atribuição é 100 MB", 413,
                                {"current_bytes": current_total, "incoming_bytes": validated.size_bytes,
                                 "max_assignment_bytes": settings.max_assignment_bytes})
        evidence_id = uuid.uuid4()
        storage_key = quarantine_storage_key(str(tenant_id), str(evidence_id), validated.extension)
        try:
            write_quarantine(settings.upload_root, storage_key, validated.content)
        except FileExistsError as exc:
            raise PlatformError("upload_storage_conflict", "Não foi possível reservar o arquivo de evidência", 409) from exc
        except OSError as exc:
            raise PlatformError("upload_storage_unavailable", "Armazenamento de evidências indisponível", 503) from exc
        item = Evidence(
            id=evidence_id, tenant_id=tenant_id, assignment_id=assignment.id,
            criterion_id=criterion.id, kind="file", value=validated.filename,
            file_name=validated.filename, mime_type=validated.mime_type,
            size_bytes=validated.size_bytes, storage_key=storage_key,
            verification_state="quarantine", sha256=validated.sha256,
            scan_engine="clamav", created_by=user_id,
        )
        self.repository.add_evidence(item)
        SystemRepository(self.session).enqueue_job(tenant_id, "evidence.scan", f"evidence-scan:{evidence_id}",
                {"evidence_id": str(evidence_id), "storage_key": storage_key})
        audit(self.session, tenant_id, user_id, "evidence.file.quarantined", "evidence", str(evidence_id),
              request_id, {"extension": validated.extension, "size_bytes": validated.size_bytes,
                           "sha256": validated.sha256})
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            delete_storage_file(settings.upload_root, storage_key)
            raise
        return {"id": item.id, "kind": item.kind, "verification_state": item.verification_state,
                "scan_status": "queued", "file_name": item.file_name, "size_bytes": item.size_bytes}

    def download_evidence_file(self, tenant_id: uuid.UUID, actor: object,
                               evidence_id: uuid.UUID) -> EvidenceDownload:
        item = self.repository.evidence(tenant_id, evidence_id)
        if item is None or item.kind != "file":
            raise PlatformError("not_found", "Arquivo de evidência não encontrado", 404)
        assignment = self.repository.assignment(tenant_id, item.assignment_id)
        if assignment is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, assignment, "assignment.read")
        if item.verification_state != "verified":
            raise PlatformError("evidence_not_verified", "Arquivo ainda não foi aprovado pelo scanner e não pode ser baixado", 409,
                                {"verification_state": item.verification_state})
        settings = get_settings()
        try:
            path = resolve_storage_path(settings.upload_root, item.storage_key or "")
        except ValueError as exc:
            raise PlatformError("evidence_storage_invalid", "Referência de armazenamento inválida", 500) from exc
        if not path.is_file():
            raise PlatformError("evidence_storage_missing", "Arquivo verificado não foi localizado no armazenamento", 410)
        return EvidenceDownload(path, item.mime_type or "application/octet-stream", item.file_name or "evidence")

    def submit_review(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                      assignment_id: uuid.UUID, request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        if assignment is None:
            raise PlatformError("not_found", "Atribuição não encontrada", 404)
        ensure_assignment_access(self.session, actor, assignment, "review.submit")
        if not self._criteria_complete(assignment):
            raise PlatformError("criteria_incomplete", "Todos os critérios obrigatórios devem ter evidências válidas ou não aplicabilidade aprovada", 409)
        try:
            result = transition(assignment.state, "in_review")
        except ValueError as exc:
            raise PlatformError("invalid_transition", str(exc), 409) from exc
        previous = assignment.state
        assignment.state = result.to_state
        next_round = self.repository.latest_review_round_number(tenant_id, assignment.id) + 1
        round_obj = ReviewRound(tenant_id=tenant_id, assignment_id=assignment.id,
                                round_number=next_round, submitted_by=user_id)
        self.repository.add_review_round(round_obj)
        self.repository.add_state_event(AssignmentStateEvent(
            tenant_id=tenant_id, assignment_id=assignment.id, actor_id=user_id,
            from_state=previous, to_state="in_review",
        ))
        audit(self.session, tenant_id, user_id, "review.submitted", "assignment", str(assignment.id),
              request_id, {"round": next_round})
        self.session.commit()
        return {"assignment_id": assignment.id, "state": assignment.state, "round": round_obj.round_number}

    def create_template(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                        community_id: uuid.UUID, name: str, criteria: list[object],
                        request_id: str | None) -> dict[str, object]:
        ensure_master(self.session, actor, community_id)
        community = self.repository.community(tenant_id, community_id)
        if community is None:
            raise PlatformError("not_found", "Comunidade não encontrada", 404)
        template = AssignmentTemplate(
            tenant_id=tenant_id, community_id=community_id, name=name.strip(),
            checklist=[{"title": item.title, "markdown": item.markdown, "required": item.required}
                       for item in criteria], created_by=user_id,
        )
        self.repository.add_template(template)
        audit(self.session, tenant_id, user_id, "assignment_template.created", "assignment_template",
              str(template.id), request_id)
        self.session.commit()
        return {"id": template.id, "name": template.name, "criteria_count": len(template.checklist)}

    def apply_template(self, tenant_id: uuid.UUID, user_id: uuid.UUID, actor: object,
                       assignment_id: uuid.UUID, template_id: uuid.UUID, confirmed: bool,
                       request_id: str | None) -> dict[str, object]:
        assignment = self.repository.assignment(tenant_id, assignment_id)
        template = self.repository.assignment_template(tenant_id, template_id)
        if assignment is None or template is None or template.community_id != assignment.community_id:
            raise PlatformError("not_found", "Atribuição ou template não encontrado", 404)
        ensure_assignment_access(self.session, actor, assignment, "criterion.manage")
        if assignment.state in {"in_review", "approved", "completed", "cancelled"}:
            raise PlatformError("assignment_locked", "Template não pode ser aplicado durante ou após a revisão", 409)
        if not confirmed:
            raise PlatformError("confirmation_required", "Aplicação do template exige confirmação explícita", 409)
        for checklist_item in template.checklist:
            parsed = parse_given_when_then(checklist_item["markdown"])
            if not parsed.valid:
                continue
            criterion = AcceptanceCriterion(
                tenant_id=tenant_id, assignment_id=assignment.id,
                title=checklist_item["title"], markdown=checklist_item["markdown"],
                source="template", required=bool(checklist_item.get("required", True)),
            )
            self.repository.add_criterion(criterion)
            self.repository.flush()
            self.repository.add_criterion_version(CriterionVersion(
                tenant_id=tenant_id, criterion_id=criterion.id, version=1,
                markdown=criterion.markdown, changed_by=user_id,
            ))
        audit(self.session, tenant_id, user_id, "assignment_template.applied", "assignment",
              str(assignment.id), request_id, {"template_id": str(template.id)})
        self.session.commit()
        return {"status": "applied", "template_id": template.id}

    def list_saved_views(self, tenant_id: uuid.UUID, user_id: uuid.UUID) -> list[dict[str, object]]:
        return [{"id": item.id, "name": item.name, "filters": item.filters,
                 "is_default": item.is_default} for item in self.repository.saved_views(tenant_id, user_id)]

    def create_saved_view(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                          payload: object) -> dict[str, object]:
        item = SavedView(tenant_id=tenant_id, user_id=user_id, name=payload.name,
                         filters=payload.filters, is_default=payload.is_default)
        self.repository.add_saved_view(item)
        self.session.commit()
        return {"id": item.id, "name": item.name, "filters": item.filters, "is_default": item.is_default}

    def set_preference(self, tenant_id: uuid.UUID, user_id: uuid.UUID,
                       key: str, value: dict[str, object]) -> dict[str, object]:
        if len(key) > 100:
            raise PlatformError("invalid_key", "Chave de preferência muito longa", 422)
        item = self.repository.preference(tenant_id, user_id, key)
        if item is None:
            item = UserPreference(tenant_id=tenant_id, user_id=user_id, key=key, value=value)
            self.repository.add_preference(item)
        else:
            item.value = value
        self.session.commit()
        return {"key": item.key, "value": item.value}


    def confirm_jira_transition(self, tenant_id: uuid.UUID, assignment_id: uuid.UUID,
                                job_id: uuid.UUID, confirmed_status: str) -> None:
        """Apply a confirmed external Jira transition inside the worker transaction."""
        assignment = self.repository.assignment(tenant_id, assignment_id)
        if assignment is None:
            raise RuntimeError("assignment_not_found")
        previous = assignment.state
        if previous != "approved":
            raise RuntimeError(f"assignment_not_approved:{previous}")
        assignment.state = "completed"
        assignment.completed_at = utcnow()
        assignment.is_active_issue_link = False
        self.repository.add_state_event(AssignmentStateEvent(
            tenant_id=tenant_id, assignment_id=assignment.id, actor_id=assignment.created_by,
            from_state=previous, to_state="completed",
            justification="Confirmação de status recebida do adaptador Jira fake",
        ))
        audit(self.session, tenant_id, None, "jira.transition.confirmed", "assignment", str(assignment.id),
              metadata={"job_id": str(job_id), "status": confirmed_status, "mode": "fake"})
        if assignment.responsible_user_id:
            notify(self.session, tenant_id, assignment.responsible_user_id, "assignment.completed",
                   "Atribuição concluída", "Jira fake confirmou a transição",
                   "assignment", str(assignment.id))

    def scan_quarantined_evidence(self, tenant_id: uuid.UUID, evidence_id: uuid.UUID) -> bool:
        """Scan and release/reject quarantined evidence; return False for an idempotent duplicate."""
        evidence = self.repository.evidence(tenant_id, evidence_id)
        if evidence is None or evidence.kind != "file":
            raise RuntimeError("evidence_not_found")
        if evidence.verification_state != "quarantine":
            return False
        settings = get_settings()
        path = resolve_storage_path(settings.upload_root, evidence.storage_key or "")
        verdict = clamav_scan_file(
            path, settings.clamav_host, settings.clamav_port, settings.clamav_timeout_seconds,
        )
        if verdict == "infected":
            if not delete_storage_file(settings.upload_root, evidence.storage_key):
                raise RuntimeError("infected_evidence_cleanup_failed")
            evidence.verification_state = "rejected"
            evidence.scan_error = "malware_detected"
            evidence.verified_at = utcnow()
            audit(self.session, tenant_id, evidence.created_by, "evidence.file.rejected",
                  "evidence", str(evidence.id), None,
                  {"reason": "malware_detected", "scanner": "clamav"})
        else:
            evidence.storage_key = promote_clean(settings.upload_root, evidence.storage_key or "")
            evidence.verification_state = "verified"
            evidence.scan_error = None
            evidence.verified_at = utcnow()
            evidence.scan_engine = "clamav"
            audit(self.session, tenant_id, evidence.created_by, "evidence.file.verified",
                  "evidence", str(evidence.id), None,
                  {"scanner": "clamav", "sha256": evidence.sha256})
        return True

    def reject_exhausted_evidence_scan(self, tenant_id: uuid.UUID, evidence_id: uuid.UUID) -> None:
        evidence = self.repository.evidence(tenant_id, evidence_id)
        if evidence is None or evidence.verification_state != "quarantine":
            return
        settings = get_settings()
        removed = delete_storage_file(settings.upload_root, evidence.storage_key)
        evidence.verification_state = "rejected" if removed else "quarantine"
        evidence.scan_error = ("scanner_unavailable_retry_exhausted" if removed
                               else "scanner_retry_exhausted_cleanup_failed")
        evidence.verified_at = utcnow() if removed else None
        audit(self.session, tenant_id, evidence.created_by,
              "evidence.file.rejected" if removed else "evidence.file.cleanup_failed",
              "evidence", str(evidence.id), None,
              {"reason": evidence.scan_error, "scanner": "clamav"})
