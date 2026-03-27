import json
from django.db.models import Q, Avg, Sum
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from agents.models import (
    AgentWorkflowTemplate,
    AgentWorkflowRun,
    AgentWorkflowApproval,
    AgentMemory,
    AgentConnectorAccount,
    AgentRunMetric,
)
from agents.serializers import (
    AgentWorkflowTemplateSerializer,
    AgentWorkflowTemplateListSerializer,
    AgentWorkflowRunSerializer,
    AgentWorkflowRunCreateSerializer,
    AgentWorkflowRunListSerializer,
    AgentApprovalDecisionSerializer,
    AgentWorkflowApprovalSerializer,
    AgentMemorySerializer,
    AgentConnectorAccountSerializer,
    AgentConnectorUpsertSerializer,
    AgentDashboardSerializer,
)
from agents.services.crypto import TokenCipher
from agents.services.workflow_engine import WorkflowEngine
from agents.tasks import execute_agent_workflow_run, resume_agent_workflow_after_approval


class AgentTemplateListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AgentWorkflowTemplateListSerializer

    def get_queryset(self):
        template_type = self.request.query_params.get('template_type')
        qs = AgentWorkflowTemplate.objects.filter(is_active=True).filter(
            Q(is_public=True) | Q(created_by=self.request.user)
        )
        if template_type:
            qs = qs.filter(template_type=template_type)
        return qs.order_by('template_type', 'name')


class AgentTemplateDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AgentWorkflowTemplateSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        return AgentWorkflowTemplate.objects.filter(is_active=True).filter(
            Q(is_public=True) | Q(created_by=self.request.user)
        )


class AgentWorkflowRunView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        qs = AgentWorkflowRun.objects.filter(created_by=request.user).select_related('template')

        status_filter = request.query_params.get('status')
        template_slug = request.query_params.get('template')
        if status_filter:
            qs = qs.filter(status=status_filter)
        if template_slug:
            qs = qs.filter(template__slug=template_slug)

        serializer = AgentWorkflowRunListSerializer(qs.order_by('-created_at')[:200], many=True)
        return Response({'count': qs.count(), 'results': serializer.data})

    def post(self, request):
        WorkflowEngine.ensure_default_templates(request.user)

        serializer = AgentWorkflowRunCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        template = AgentWorkflowTemplate.objects.filter(
            slug=serializer.validated_data['template_slug'],
            is_active=True,
        ).filter(Q(is_public=True) | Q(created_by=request.user)).first()

        if not template:
            return Response({'error': 'Template not found or unavailable.'}, status=status.HTTP_404_NOT_FOUND)

        run = AgentWorkflowRun.objects.create(
            template=template,
            created_by=request.user,
            trigger_type=serializer.validated_data['trigger_type'],
            input_payload_json=serializer.validated_data.get('input_payload_json', {}),
            run_context_json={'requested_at': timezone.now().isoformat()},
        )

        execute_agent_workflow_run.delay(str(run.id))
        return Response(AgentWorkflowRunSerializer(run).data, status=status.HTTP_201_CREATED)


class AgentWorkflowRunDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AgentWorkflowRunSerializer
    lookup_field = 'id'

    def get_queryset(self):
        return AgentWorkflowRun.objects.filter(created_by=self.request.user).select_related('template').prefetch_related('step_runs', 'approvals', 'metrics')


class AgentWorkflowRunCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, run_id):
        run = AgentWorkflowRun.objects.filter(id=run_id, created_by=request.user).first()
        if not run:
            return Response({'error': 'Run not found.'}, status=status.HTTP_404_NOT_FOUND)

        if run.status in ('succeeded', 'failed', 'cancelled'):
            return Response({'error': f'Run already {run.status}.'}, status=status.HTTP_400_BAD_REQUEST)

        run.status = 'cancelled'
        run.finished_at = timezone.now()
        if run.started_at:
            run.duration_ms = int((run.finished_at - run.started_at).total_seconds() * 1000)
        run.save(update_fields=['status', 'finished_at', 'duration_ms'])
        return Response({'ok': True, 'status': run.status})


class AgentApprovalListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AgentWorkflowApprovalSerializer

    def get_queryset(self):
        return AgentWorkflowApproval.objects.filter(run__created_by=self.request.user).select_related('step_run', 'run').order_by('-requested_at')


class AgentApprovalApproveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, approval_id):
        approval = AgentWorkflowApproval.objects.filter(id=approval_id, run__created_by=request.user).select_related('run').first()
        if not approval:
            return Response({'error': 'Approval not found.'}, status=status.HTTP_404_NOT_FOUND)

        if approval.status != 'pending':
            return Response({'error': 'Approval is already resolved.'}, status=status.HTTP_400_BAD_REQUEST)

        decision = AgentApprovalDecisionSerializer(data=request.data)
        decision.is_valid(raise_exception=True)

        approval.status = 'approved'
        approval.reviewed_by = request.user
        approval.review_notes = decision.validated_data.get('review_notes', '')
        approval.reviewed_at = timezone.now()
        approval.save(update_fields=['status', 'reviewed_by', 'review_notes', 'reviewed_at'])

        approval.step_run.status = 'queued'
        approval.step_run.save(update_fields=['status'])

        resume_agent_workflow_after_approval.delay(str(approval.id))
        return Response({'ok': True, 'status': approval.status})


class AgentApprovalRejectView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, approval_id):
        approval = AgentWorkflowApproval.objects.filter(id=approval_id, run__created_by=request.user).select_related('run').first()
        if not approval:
            return Response({'error': 'Approval not found.'}, status=status.HTTP_404_NOT_FOUND)

        if approval.status != 'pending':
            return Response({'error': 'Approval is already resolved.'}, status=status.HTTP_400_BAD_REQUEST)

        decision = AgentApprovalDecisionSerializer(data=request.data)
        decision.is_valid(raise_exception=True)

        approval.status = 'rejected'
        approval.reviewed_by = request.user
        approval.review_notes = decision.validated_data.get('review_notes', '')
        approval.reviewed_at = timezone.now()
        approval.save(update_fields=['status', 'reviewed_by', 'review_notes', 'reviewed_at'])

        run = approval.run
        run.status = 'failed'
        run.error_summary = f"Approval rejected at step: {approval.step_run.step_key}"
        run.finished_at = timezone.now()
        if run.started_at:
            run.duration_ms = int((run.finished_at - run.started_at).total_seconds() * 1000)
        run.save(update_fields=['status', 'error_summary', 'finished_at', 'duration_ms'])
        return Response({'ok': True, 'status': approval.status})


class AgentMemoryListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        owner_type = request.query_params.get('owner_type', 'user')
        owner_id = request.query_params.get('owner_id', str(request.user.id))

        memories = AgentMemory.objects.filter(
            owner_type=owner_type,
            owner_id=owner_id,
            created_by=request.user,
        ).order_by('memory_type', 'key')

        return Response(AgentMemorySerializer(memories, many=True).data)

    def post(self, request):
        serializer = AgentMemorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        memory = serializer.save(created_by=request.user)
        return Response(AgentMemorySerializer(memory).data, status=status.HTTP_201_CREATED)


class AgentMemoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AgentMemorySerializer
    lookup_field = 'id'

    def get_queryset(self):
        return AgentMemory.objects.filter(created_by=self.request.user)


class AgentConnectorListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        connectors = AgentConnectorAccount.objects.filter(user=request.user).order_by('provider', '-updated_at')
        return Response(AgentConnectorAccountSerializer(connectors, many=True).data)

    def post(self, request):
        serializer = AgentConnectorUpsertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token_bundle = {
            'access_token': serializer.validated_data.get('token', ''),
            'refresh_token': serializer.validated_data.get('refresh_token', ''),
        }

        connector, _ = AgentConnectorAccount.objects.update_or_create(
            user=request.user,
            provider=serializer.validated_data['provider'],
            defaults={
                'status': 'connected',
                'external_account_id': serializer.validated_data.get('external_account_id', ''),
                'base_url': serializer.validated_data.get('base_url', ''),
                'scopes_json': serializer.validated_data.get('scopes', []),
                'metadata_json': serializer.validated_data.get('metadata', {}),
                'encrypted_tokens_json': TokenCipher.encrypt(json.dumps(token_bundle)),
                'last_sync_at': timezone.now(),
            },
        )

        return Response(AgentConnectorAccountSerializer(connector).data, status=status.HTTP_201_CREATED)


class AgentConnectorDetailView(generics.DestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return AgentConnectorAccount.objects.filter(user=self.request.user)


class AgentDashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        runs = AgentWorkflowRun.objects.filter(created_by=request.user)
        metrics_qs = AgentRunMetric.objects.filter(run__created_by=request.user)
        pending_approvals = AgentWorkflowApproval.objects.filter(run__created_by=request.user, status='pending').count()

        total_runs = runs.count()
        success_runs = runs.filter(status='succeeded').count()
        failed_runs = runs.filter(status='failed').count()
        avg_duration = runs.exclude(duration_ms=0).aggregate(avg=Avg('duration_ms')).get('avg') or 0

        metrics = metrics_qs.aggregate(
            total_tokens=Sum('total_tokens'),
            estimated_cost=Sum('estimated_cost_usd'),
        )

        payload = {
            'total_runs': total_runs,
            'success_runs': success_runs,
            'failed_runs': failed_runs,
            'avg_duration_ms': float(avg_duration),
            'total_tokens': int(metrics.get('total_tokens') or 0),
            'estimated_cost_usd': float(metrics.get('estimated_cost') or 0),
            'pending_approvals': pending_approvals,
        }

        return Response(AgentDashboardSerializer(payload).data)
