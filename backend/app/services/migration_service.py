from typing import Dict, Any, Optional
from datetime import datetime, timezone
import uuid

from app.database.client import db

class MigrationService:
    """
    Manages state machine transitions for migration proposals, active model updates,
    and instantaneous rollback. Enforces idempotency and creates complete audit trails.
    """
    @staticmethod
    def approve_proposal(proposal_id: str, actor: str = "human_admin") -> Dict[str, Any]:
        proposal = db.migration_proposals.get(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal {proposal_id} not found")

        if proposal.get("approval_status") == "approved":
            return {"status": "already_approved", "proposal": proposal}

        if proposal.get("approval_status") != "pending":
            raise ValueError(
                f"Cannot approve proposal with status '{proposal.get('approval_status')}'. "
                "Only pending proposals can be approved."
            )

        # Deterministic Safety Policy: Check decision eligibility
        if proposal.get("decision") != "migrate":
            raise ValueError(
                f"Cannot approve migration: Deterministic policy decision is '{proposal.get('decision')}'. "
                f"Reason: {proposal.get('decision_reason', 'Model did not meet migration eligibility criteria')}."
            )

        # Deterministic Safety Policy: Check evaluation run completion
        eval_run_id = proposal.get("evaluation_run_id")
        if eval_run_id and eval_run_id in db.evaluation_runs:
            eval_run = db.evaluation_runs[eval_run_id]
            if eval_run.get("status") != "completed":
                raise ValueError(
                    f"Cannot approve migration: Associated evaluation run status is '{eval_run.get('status')}', "
                    f"not 'completed'. Reason: {eval_run.get('failure_reason', 'Evaluation incomplete')}."
                )

        app_id = proposal["application_id"]
        app = db.applications.get(app_id)
        if not app:
            raise ValueError(f"Application {app_id} not found")

        # Independent threshold validation
        min_quality = app.get("minimum_quality_score", 90.0)
        max_regression = app.get("maximum_quality_regression", 3.0)
        cand_quality = proposal.get("candidate_quality", 0.0)
        base_quality = proposal.get("baseline_quality", 0.0)
        regression = round(base_quality - cand_quality, 2)
        savings = proposal.get("estimated_monthly_savings")
        quality_delta = proposal.get("quality_delta", round(cand_quality - base_quality, 2))

        if cand_quality < min_quality:
            raise ValueError(
                f"Cannot approve migration: Candidate quality score ({cand_quality}/100) does not meet "
                f"configured minimum threshold ({min_quality}/100)."
            )

        if regression > max_regression:
            raise ValueError(
                f"Cannot approve migration: Quality regression of {regression} points exceeds "
                f"maximum allowed threshold of {max_regression} points."
            )

        if savings is None:
            raise ValueError(
                "Cannot approve migration: Pricing and token usage data are unmeasured or incomplete."
            )

        if savings < 0:
            raise ValueError(
                f"Cannot approve migration: Candidate is more expensive by ${abs(savings):,.2f}/mo. "
                "Migration policy forbids approving proposals that increase operating costs."
            )

        if savings == 0 and quality_delta <= 0:
            raise ValueError(
                "Cannot approve migration: Candidate provides no cost savings and no quality improvement."
            )

        # Proposed model pricing verification
        proposed_model_id = proposal["proposed_model_id"]
        proposed_model = db.models.get(proposed_model_id)
        if proposed_model:
            if proposed_model.get("input_price_per_million") is None or proposed_model.get("output_price_per_million") is None:
                raise ValueError(
                    f"Cannot approve migration: Proposed model '{proposed_model_id}' lacks verified token pricing."
                )

        now = datetime.now(timezone.utc).isoformat()
        prev_active_model = app.get("active_model_id")
        proposed_model_id = proposal["proposed_model_id"]

        # Update proposal
        proposal["approval_status"] = "approved"
        proposal["approved_at"] = now
        proposal["updated_at"] = now

        # Update application active model
        app["active_model_id"] = proposed_model_id
        app["updated_at"] = now

        # Record in model_config_history
        hist_id = str(uuid.uuid4())
        db.model_config_history[hist_id] = {
            "id": hist_id,
            "application_id": app_id,
            "previous_model_id": prev_active_model,
            "new_model_id": proposed_model_id,
            "proposal_id": proposal_id,
            "action": "migration_approved",
            "actor": actor,
            "created_at": now
        }

        # Record activity log
        new_model_name = db.models.get(proposed_model_id, {}).get("display_name", proposed_model_id)
        act_id = str(uuid.uuid4())
        db.activity_logs[act_id] = {
            "id": act_id,
            "application_id": app_id,
            "evaluation_run_id": proposal.get("evaluation_run_id"),
            "event_type": "migration_applied",
            "agent_name": "MigrationEngine",
            "message": f"Approved migration proposal. Switched active model from {prev_active_model} to {new_model_name}.",
            "details_json": {"proposal_id": proposal_id, "actor": actor},
            "created_at": now
        }

        db.save_to_disk()

        return {
            "status": "success",
            "message": f"Successfully migrated active model to {new_model_name}",
            "active_model_id": proposed_model_id,
            "proposal": proposal
        }

    @staticmethod
    def reject_proposal(proposal_id: str, actor: str = "human_admin") -> Dict[str, Any]:
        proposal = db.migration_proposals.get(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal {proposal_id} not found")

        if proposal["approval_status"] == "rejected":
            return {"status": "already_rejected", "proposal": proposal}

        now = datetime.now(timezone.utc).isoformat()
        proposal["approval_status"] = "rejected"
        proposal["rejected_at"] = now
        proposal["updated_at"] = now

        # Record activity log
        act_id = str(uuid.uuid4())
        db.activity_logs[act_id] = {
            "id": act_id,
            "application_id": proposal["application_id"],
            "evaluation_run_id": proposal.get("evaluation_run_id"),
            "event_type": "proposal_rejected",
            "agent_name": "MigrationEngine",
            "message": f"Rejected migration proposal {proposal_id}.",
            "details_json": {"proposal_id": proposal_id, "actor": actor},
            "created_at": now
        }

        db.save_to_disk()
        return {"status": "success", "message": "Proposal rejected", "proposal": proposal}

    @staticmethod
    def rollback_application(application_id: str, actor: str = "human_admin") -> Dict[str, Any]:
        app = db.applications.get(application_id)
        if not app:
            raise ValueError(f"Application {application_id} not found")

        # Find latest migration configuration history with a distinct previous model
        target_model_id = None
        history_entries = [
            h for h in db.model_config_history.values()
            if h.get("application_id") == application_id and h.get("action") in ("migration_approved", "initial_provisioning")
        ]
        history_entries.sort(key=lambda x: x["created_at"], reverse=True)

        current_active = app.get("active_model_id")
        for h in history_entries:
            prev = h.get("previous_model_id")
            if prev and prev != current_active:
                target_model_id = prev
                break

        if not target_model_id:
            # Fall back to baseline_model_id if active is not already baseline
            baseline_id = app.get("baseline_model_id")
            if current_active != baseline_id:
                target_model_id = baseline_id
            else:
                target_model_id = baseline_id

        if not target_model_id:
            raise ValueError("No previous configuration found to roll back to.")

        current_active = app.get("active_model_id")
        if current_active == target_model_id:
            return {
                "status": "no_change_needed",
                "message": "Application active model is already at the target baseline configuration.",
                "active_model_id": current_active
            }

        now = datetime.now(timezone.utc).isoformat()
        app["active_model_id"] = target_model_id
        app["updated_at"] = now

        # Record rollback in config history
        hist_id = str(uuid.uuid4())
        db.model_config_history[hist_id] = {
            "id": hist_id,
            "application_id": application_id,
            "previous_model_id": current_active,
            "new_model_id": target_model_id,
            "proposal_id": None,
            "action": "migration_rollback",
            "actor": actor,
            "created_at": now
        }

        # Activity log
        restored_name = db.models.get(target_model_id, {}).get("display_name", target_model_id)
        act_id = str(uuid.uuid4())
        db.activity_logs[act_id] = {
            "id": act_id,
            "application_id": application_id,
            "evaluation_run_id": None,
            "event_type": "rollback_executed",
            "agent_name": "MigrationEngine",
            "message": f"One-click rollback executed. Restored active model to {restored_name}.",
            "details_json": {"rolled_back_from": current_active, "rolled_back_to": target_model_id, "actor": actor},
            "created_at": now
        }

        db.save_to_disk()

        return {
            "status": "success",
            "message": f"Successfully rolled back active model to {restored_name}",
            "active_model_id": target_model_id
        }
