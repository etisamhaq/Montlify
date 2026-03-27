from celery import shared_task
from django.db import transaction

from agents.models import AgentWorkflowRun, AgentWorkflowApproval
from agents.services.workflow_engine import WorkflowEngine


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={'max_retries': 3})
def execute_agent_workflow_run(self, run_id: str):
    run = AgentWorkflowRun.objects.select_related('template', 'created_by').get(id=run_id)
    engine = WorkflowEngine(run)
    result = engine.execute()
    return {
        'run_id': str(run.id),
        'status': run.status,
        'errors': result.get('errors', []),
    }


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={'max_retries': 3})
def resume_agent_workflow_after_approval(self, approval_id: str):
    approval = AgentWorkflowApproval.objects.select_related('run').get(id=approval_id)
    run = approval.run
    with transaction.atomic():
        result = WorkflowEngine.resume_after_approval(run)
    return {
        'run_id': str(run.id),
        'status': run.status,
        'errors': result.get('errors', []),
    }
