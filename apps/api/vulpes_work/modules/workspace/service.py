"""Workspace application services; authorization and transaction boundaries live here."""
from __future__ import annotations

import uuid
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from vulpes_work.core.authorization import ensure_assignment_access, ensure_can, ensure_master
from vulpes_work.core.errors import PlatformError
from vulpes_work.core.authorization import can, can_search_project_issues, has_role
from vulpes_work.modules.identity.models import OrganizationMembership, RoleBinding
from vulpes_work.modules.workspace.models import (
    Community, CommunityMembership, Project, ProjectTeam, Team, TeamMembership,
)
from vulpes_work.modules.workspace.repository import WorkspaceRepository
from vulpes_work.modules.governance.audit import audit


class WorkspaceService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = WorkspaceRepository(session)

    def current_organization(self, tenant_id: uuid.UUID) -> dict[str, object]:
        org = self.repository.organization(tenant_id)
        if org is None:
            raise PlatformError("not_found", "Organização não encontrada", 404)
        return {"id": org.id, "name": org.name, "slug": org.slug, "is_active": org.is_active}

    def transfer_owner(self, tenant_id: uuid.UUID, owner_id: uuid.UUID, new_owner_id: uuid.UUID,
                       actor: object, request_id: str | None) -> dict[str, str]:
        if not has_role(self.session, actor, {"owner"}, "organization", None):
            raise PlatformError("owner_required", "Somente o Owner atual pode transferir a propriedade", 403)
        if new_owner_id == owner_id:
            raise PlatformError("invalid_transfer", "O novo Owner deve ser outro usuário", 422)
        if self.repository.organization_membership(tenant_id, new_owner_id, active_only=True) is None:
            raise PlatformError("membership_required", "O sucessor precisa ter membership ativa na Organização", 409)
        old_binding = self.repository.owner_binding(tenant_id, owner_id)
        if old_binding is None:
            raise PlatformError("owner_required", "Owner atual não encontrado", 403)
        self.repository.delete_role_binding(old_binding)
        self.session.flush()
        self.repository.add_role_binding(RoleBinding(
            tenant_id=tenant_id, user_id=new_owner_id, role="owner", scope_type="organization",
            scope_id=None, granted_by=owner_id,
        ))
        audit(self.session, tenant_id, owner_id, "organization.owner_transferred", "organization",
              str(tenant_id), request_id,
              {"previous_owner_id": str(owner_id), "new_owner_id": str(new_owner_id)})
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("owner_transfer_conflict", "Transferência não pôde ser concluída", 409) from exc
        return {"status": "transferred"}

    def add_membership(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object,
                       user_id: uuid.UUID, status: str, request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "members.manage")
        if self.repository.user(user_id) is None:
            raise PlatformError("user_not_found", "Usuário não encontrado", 404)
        item = self.repository.organization_membership(tenant_id, user_id)
        if status != "active" and self.repository.role_binding(tenant_id, user_id, "owner", "organization", None):
            raise PlatformError("owner_transfer_required", "Transfira a propriedade antes de suspender ou remover o Owner", 409)
        if item is None:
            item = OrganizationMembership(tenant_id=tenant_id, user_id=user_id, status=status)
            self.repository.add_organization_membership(item)
        else:
            item.status = status
        if status != "active":
            community_state = "suspended" if status == "suspended" else "removed"
            for membership in self.repository.community_memberships_for_user(tenant_id, user_id):
                membership.status = community_state
            for membership in self.repository.team_memberships_for_user(tenant_id, user_id):
                membership.status = community_state
            for binding in self.repository.role_bindings_for_user(
                tenant_id, user_id, ("admin", "master", "master_delegated", "dev_team"),
            ):
                self.repository.delete_role_binding(binding)
        audit(self.session, tenant_id, actor_id, "membership.updated", "organization_membership",
              str(item.id), request_id, {"user_id": str(user_id), "status": status})
        self.session.commit()
        return {"id": item.id, "user_id": item.user_id, "status": item.status}

    def add_role_binding(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object,
                         user_id: uuid.UUID, role: str, scope_type: str, scope_id: uuid.UUID | None,
                         request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "roles.manage")
        if role in {"admin", "master"} and (scope_type != "organization" or scope_id is not None):
            message = "Admin exige escopo de Organização sem scope_id" if role == "admin" else "Master central tem escopo organization sem scope_id"
            raise PlatformError("invalid_scope", message, 422)
        if role == "master_delegated" and scope_type != "community":
            raise PlatformError("invalid_scope", "Master delegado exige escopo community", 422)
        if role == "dev_team" and scope_type != "team":
            raise PlatformError("invalid_scope", "DEV TEAM exige escopo team", 422)
        if self.repository.organization_membership(tenant_id, user_id, active_only=True) is None:
            raise PlatformError("membership_required", "Usuário precisa de membership ativa na Organização", 409)
        if scope_type == "community":
            community = self.repository.community(tenant_id, scope_id) if scope_id else None
            if community is None:
                raise PlatformError("scope_not_found", "Comunidade não encontrada", 404)
            if role == "master_delegated" and self.repository.community_membership(
                tenant_id, community.id, user_id, active_only=True,
            ) is None:
                raise PlatformError("membership_required", "Master delegado precisa de membership ativa na Comunidade", 409)
        if scope_type == "team":
            team = self.repository.team(tenant_id, scope_id) if scope_id else None
            if team is None:
                raise PlatformError("scope_not_found", "Time não encontrado", 404)
            if role == "dev_team":
                team_member = self.repository.team_membership(tenant_id, team.id, user_id, active_only=True)
                community_member = self.repository.community_membership(tenant_id, team.community_id, user_id, active_only=True)
                if team_member is None or community_member is None:
                    raise PlatformError("membership_required", "DEV TEAM precisa de memberships ativas no Time e Comunidade", 409)
        item = RoleBinding(tenant_id=tenant_id, user_id=user_id, role=role, scope_type=scope_type,
                           scope_id=scope_id, granted_by=actor_id)
        self.repository.add_role_binding(item)
        audit(self.session, tenant_id, actor_id, "role_binding.granted", "role_binding", str(item.id),
              request_id, {"user_id": str(user_id), "role": role, "scope_type": scope_type})
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("role_binding_conflict", "Vínculo já existe ou viola unicidade", 409) from exc
        return {"id": item.id, "role": item.role, "scope_type": item.scope_type, "scope_id": item.scope_id}

    def revoke_role_binding(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object,
                            binding_id: uuid.UUID, request_id: str | None) -> dict[str, str]:
        ensure_can(self.session, actor, "roles.manage")
        item = self.repository.role_binding_by_id(tenant_id, binding_id)
        if item is None:
            raise PlatformError("not_found", "Vínculo de papel não encontrado", 404)
        if item.role == "owner":
            raise PlatformError("owner_transfer_required", "Transfira a propriedade; o único Owner não pode ser removido", 409)
        audit(self.session, tenant_id, actor_id, "role_binding.revoked", "role_binding", str(item.id),
              request_id, {"user_id": str(item.user_id), "role": item.role})
        self.repository.delete_role_binding(item)
        self.session.commit()
        return {"status": "revoked"}

    def list_communities(self, tenant_id: uuid.UUID, actor: object) -> list[dict[str, object]]:
        items = self.repository.communities(tenant_id)
        manages_community = can(self.session, actor, "community.manage")
        visible = []
        for item in items:
            if manages_community or can(self.session, actor, "assignment.read", {"community_id": item.id}):
                visible.append({"id": item.id, "name": item.name, "description": item.description})
                continue
            community_teams = self.repository.community_teams(tenant_id, item.id)
            if any(can(self.session, actor, "assignment.read", {"community_id": item.id, "team_id": team.id})
                   for team in community_teams):
                visible.append({"id": item.id, "name": item.name, "description": item.description})
        return visible

    def create_community(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object,
                         name: str, description: str | None, request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "community.create")
        item = Community(tenant_id=tenant_id, name=name, description=description, created_by=actor_id)
        self.repository.add_community(item)
        self.repository.flush()
        audit(self.session, tenant_id, actor_id, "community.created", "community", str(item.id), request_id)
        self.session.commit()
        return {"id": item.id, "name": item.name, "description": item.description}

    def add_community_membership(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object,
                                 community_id: uuid.UUID, user_id: uuid.UUID, status: str,
                                 request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "community.manage")
        community = self.repository.community(tenant_id, community_id)
        if community is None:
            raise PlatformError("not_found", "Comunidade não encontrada", 404)
        organization_membership = self.repository.organization_membership(tenant_id, user_id)
        if organization_membership is None or (status == "active" and organization_membership.status != "active"):
            raise PlatformError("membership_required", "Usuário precisa de membership ativa na Organização", 409)
        item = self.repository.community_membership(tenant_id, community_id, user_id)
        if item is None:
            item = CommunityMembership(tenant_id=tenant_id, community_id=community_id, user_id=user_id, status=status)
            self.repository.add_community_membership(item)
        else:
            item.status = status
        if status != "active":
            community_state = "suspended" if status == "suspended" else "removed"
            for membership in self.repository.team_memberships_for_user(tenant_id, user_id, community_id):
                membership.status = community_state
            # Scoped role bindings are intentionally revoked with the community access.
            team_ids = {team.id for team in self.repository.community_teams(tenant_id, community_id)}
            for binding in self.repository.role_bindings_for_user(
                tenant_id, user_id, ("master_delegated", "dev_team"),
            ):
                if ((binding.role == "master_delegated" and binding.scope_type == "community" and binding.scope_id == community_id)
                        or (binding.role == "dev_team" and binding.scope_type == "team" and binding.scope_id in team_ids)):
                    self.repository.delete_role_binding(binding)
        audit(self.session, tenant_id, actor_id, "community.membership.updated", "community", str(community_id),
              request_id, {"user_id": str(user_id), "status": status})
        self.session.commit()
        return {"id": item.id, "user_id": item.user_id, "status": item.status}

    def list_projects(self, tenant_id: uuid.UUID, actor: object,
                      community_id: uuid.UUID | None = None) -> list[dict[str, object]]:
        items = self.repository.projects(tenant_id, community_id)
        can_manage = can(self.session, actor, "community.manage")
        result = []
        for item in items:
            if can_manage or can_search_project_issues(self.session, actor, item):
                team_ids = self.repository.project_team_ids(tenant_id, item.id)
                result.append({"id": item.id, "community_id": item.community_id, "name": item.name,
                               "jira_project_key": item.jira_project_key, "required_criteria": item.required_criteria,
                               "team_ids": team_ids})
        return result

    def list_teams(self, tenant_id: uuid.UUID, actor: object,
                   community_id: uuid.UUID | None = None) -> list[dict[str, object]]:
        items = self.repository.teams_for_community(tenant_id, community_id)
        can_manage = can(self.session, actor, "community.manage")
        result = []
        for item in items:
            if can_manage or can(self.session, actor, "assignment.read", {"community_id": item.community_id, "team_id": item.id}):
                result.append({"id": item.id, "community_id": item.community_id, "name": item.name})
        return result

    def create_project(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object, payload: object,
                       request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "community.manage")
        community = self.repository.community(tenant_id, payload.community_id)
        if community is None:
            raise PlatformError("community_not_found", "Comunidade não encontrada", 404)
        if payload.jira_project_key and self.repository.project_with_jira_key(tenant_id, payload.jira_project_key):
            raise PlatformError("jira_project_key_conflict", "A chave de Projeto Jira já está vinculada a outra Comunidade desta Organização", 409)
        item = Project(tenant_id=tenant_id, community_id=community.id, name=payload.name,
                       jira_project_key=payload.jira_project_key, required_criteria=payload.required_criteria)
        self.repository.add_project(item)
        try:
            self.repository.flush()
            audit(self.session, tenant_id, actor_id, "project.created", "project", str(item.id), request_id)
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise PlatformError("project_conflict", "Projeto conflita com uma chave ou nome já utilizado nesta Organização", 409) from exc
        return {"id": item.id, "community_id": item.community_id, "name": item.name,
                "jira_project_key": item.jira_project_key, "required_criteria": item.required_criteria}

    def create_team(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object, payload: object,
                    request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "community.manage")
        community = self.repository.community(tenant_id, payload.community_id)
        if community is None:
            raise PlatformError("community_not_found", "Comunidade não encontrada", 404)
        item = Team(tenant_id=tenant_id, community_id=community.id, name=payload.name)
        self.repository.add_team(item)
        self.repository.flush()
        audit(self.session, tenant_id, actor_id, "team.created", "team", str(item.id), request_id)
        self.session.commit()
        return {"id": item.id, "community_id": item.community_id, "name": item.name}

    def add_team_membership(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object,
                            team_id: uuid.UUID, user_id: uuid.UUID, status: str,
                            request_id: str | None) -> dict[str, object]:
        ensure_can(self.session, actor, "community.manage")
        team = self.repository.team(tenant_id, team_id)
        if team is None:
            raise PlatformError("not_found", "Time não encontrado", 404)
        org_member = self.repository.organization_membership(tenant_id, user_id)
        community_member = self.repository.community_membership(tenant_id, team.community_id, user_id)
        if org_member is None or community_member is None or (status == "active" and (org_member.status != "active" or community_member.status != "active")):
            raise PlatformError("membership_required", "Usuário precisa de memberships ativas na Organização e Comunidade", 409)
        item = self.repository.team_membership(tenant_id, team_id, user_id)
        if item is None:
            item = TeamMembership(tenant_id=tenant_id, team_id=team_id, community_id=team.community_id,
                                  user_id=user_id, status=status)
            self.repository.add_team_membership(item)
        else:
            item.status = status
        if status == "active":
            existing = self.repository.role_binding(tenant_id, user_id, "dev_team", "team", team_id)
            if existing is None:
                self.repository.add_role_binding(RoleBinding(
                    tenant_id=tenant_id, user_id=user_id, role="dev_team", scope_type="team",
                    scope_id=team_id, granted_by=actor_id,
                ))
        else:
            for binding in self.repository.role_bindings_for_user(tenant_id, user_id, ("dev_team",)):
                if binding.scope_type == "team" and binding.scope_id == team_id:
                    self.repository.delete_role_binding(binding)
        audit(self.session, tenant_id, actor_id, "team.membership.updated", "team", str(team_id),
              request_id, {"user_id": str(user_id), "status": status})
        self.session.commit()
        return {"id": item.id, "user_id": item.user_id, "status": item.status}

    def associate_project_team(self, tenant_id: uuid.UUID, actor_id: uuid.UUID, actor: object,
                               project_id: uuid.UUID, team_id: uuid.UUID,
                               request_id: str | None) -> dict[str, str]:
        ensure_can(self.session, actor, "community.manage")
        project = self.repository.project(tenant_id, project_id)
        team = self.repository.team(tenant_id, team_id)
        if project is None or team is None:
            raise PlatformError("not_found", "Projeto ou Time não encontrado", 404)
        if project.community_id != team.community_id:
            raise PlatformError("community_mismatch", "Projeto e Time precisam pertencer à mesma Comunidade", 409)
        if self.repository.project_team(tenant_id, project_id, team_id) is None:
            self.repository.add_project_team(ProjectTeam(
                tenant_id=tenant_id, community_id=project.community_id,
                project_id=project_id, team_id=team_id,
            ))
        audit(self.session, tenant_id, actor_id, "project.team.associated", "project", str(project_id),
              request_id, {"team_id": str(team_id)})
        self.session.commit()
        return {"status": "associated"}
