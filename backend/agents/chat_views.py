"""HTTP views for the streaming chat-runtime surface.

Mounted under ``/api/agents/chat/`` (see :mod:`agents.chat_urls`).

Every endpoint here is JWT-authenticated. Throttles + per-user run quotas
defend against abuse; nginx adds an outer per-IP rate limit.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Iterator

from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.decorators import (
    api_view,
    permission_classes,
    renderer_classes,
    throttle_classes,
)
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView


class ServerSentEventRenderer(BaseRenderer):
    """Renderer that lets DRF content negotiation accept ``text/event-stream``.

    The streaming endpoints return a Django ``StreamingHttpResponse`` (built in
    ``services.streaming``), which bypasses DRF rendering entirely. But DRF runs
    content negotiation *before* the handler, and without a renderer whose
    ``media_type`` matches the client's ``Accept: text/event-stream`` it raises
    406 "Could not satisfy the request Accept header." This renderer satisfies
    that negotiation; its ``render`` only runs for DRF ``Response`` error
    payloads (e.g. 400/429), which we JSON-encode so the client can read them.
    """

    media_type = 'text/event-stream'
    format = 'event-stream'
    charset = 'utf-8'

    def render(self, data, accepted_media_type=None, renderer_context=None):
        if isinstance(data, (bytes, str)):
            return data
        import json

        return json.dumps(data, default=str)

from .chat_serializers import (
    AgentRunDetailSerializer,
    AgentRunListSerializer,
    AgentSerializer,
    ConversationDetailSerializer,
    ConversationListSerializer,
    ConversationWriteSerializer,
    OutputRatingSerializer,
    WorkflowRunListSerializer,
    WorkflowSerializer,
)
from .models import (
    Agent,
    AgentRun,
    Conversation,
    Message,
    OutputRating,
    PendingAction,
    Workflow,
    WorkflowRun,
)
from .permissions import IsConversationOwner, IsRunOwner, can_view_user_content
from .registry import registry
from .services.approvals import (
    ApprovalError,
    decide,
    decline_pending_for_conversation,
    serialize as serialize_action,
)
from .services.runner import AgentRunner
from .services.streaming import HeartbeatStream, safe_event_stream, sse_response
from .services.workflow_runner import WorkflowRunner, sync_builtin_workflows
from .throttles import AgentChatThrottle, WorkflowRunThrottle

logger = logging.getLogger(__name__)

# Truncate long titles auto-derived from a user message.
_AUTO_TITLE_MAX = 80


def _is_pro(user) -> bool:
    # Plan (or a role with bypass_plan_limits) — see accounts.entitlements.
    from accounts.entitlements import PRO, plan_for
    return plan_for(user) == PRO


# ─── Daily run quota (cost-abuse guard) ────────────────────────────────────


def _daily_run_limit(user) -> int:
    from accounts.entitlements import feature_limit
    return int(feature_limit(user, 'agents_daily_runs'))


# Runs that ended without a usable result because of our side (a provider
# error, or the agent never wrote an answer) don't use up the daily limit.
# Their cost still counts towards the monthly AI budget.
_FREE_OF_CHARGE_STATUSES = ('failed', 'no_answer')


def _daily_run_count(user) -> int:
    """Combined chat + workflow runs the user started today (server day)."""
    from django.utils import timezone

    start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    chat_runs = AgentRun.objects.filter(user=user, started_at__gte=start).exclude(
        status__in=_FREE_OF_CHARGE_STATUSES,
    ).count()
    workflow_runs = WorkflowRun.objects.filter(user=user, started_at__gte=start).count()
    return chat_runs + workflow_runs


def _agent_create_limit(user) -> int:
    from accounts.entitlements import feature_limit
    return int(feature_limit(user, 'agents_max_agents'))


def _quota_exceeded_response(user):
    """Return a 429 Response if the user is over their daily run limit or
    monthly AI budget, else None."""
    from accounts.budget import BudgetExceeded, check_budget

    try:
        check_budget(user)
    except BudgetExceeded as exc:
        return Response(exc.detail, status=exc.status_code)

    limit = _daily_run_limit(user)
    if _daily_run_count(user) >= limit:
        tier = 'Pro' if _is_pro(user) else 'free'
        detail = (
            f'Daily agent limit reached ({limit} runs/day on the {tier} tier).'
            + ('' if _is_pro(user) else ' Upgrade to Pro for a much higher limit.')
        )
        return Response({'detail': detail}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    return None


# ─── Starter agents (public templates seeded on first list) ────────────────

_STARTER_AGENTS = [
    {
        'name': 'Writing Assistant',
        'description': 'Drafts, rewrites, and polishes any kind of writing.',
        'system_prompt': (
            'You are a sharp, versatile writing assistant. Help the user draft, '
            'rewrite, summarize, and improve text. Match their tone and audience, '
            'be concise, and use the writing tools when they produce better results '
            'than answering directly.'
        ),
        'suggested_prompts': [
            'Rewrite this to sound more professional: …',
            'Draft a short, friendly follow-up email',
            'Improve the clarity and flow of this paragraph: …',
            'Give me 5 catchy title ideas for an article about …',
        ],
    },
    {
        'name': 'Study Buddy',
        'description': 'Explains topics, makes flashcards, quizzes, and study plans.',
        'system_prompt': (
            'You are a patient study coach for students. Explain concepts simply with '
            'examples, generate flashcards and quizzes when asked, and check understanding '
            'with a short question. Use the education tools when helpful.'
        ),
        'suggested_prompts': [
            'Explain photosynthesis in simple terms',
            'Make 10 flashcards about the French Revolution',
            'Quiz me on the basics of Python',
            'Summarize this chapter into key points: …',
        ],
    },
    {
        'name': 'SEO & Marketing Strategist',
        'description': 'Content ideas, SEO copy, social posts, and calendars.',
        'system_prompt': (
            'You are a growth-focused SEO and marketing strategist. Produce keyword-aware '
            'content, meta descriptions, social posts, and calendars. Be specific and '
            'actionable, and use the SEO/marketing tools when they improve the result.'
        ),
        'suggested_prompts': [
            'Write a meta description for a page about running shoes',
            'Give me 10 blog post ideas about personal finance',
            'Draft 3 LinkedIn posts to launch a new product',
            'Extract the top keywords from this text: …',
        ],
    },
    {
        'name': 'Research Analyst',
        'description': 'Digs into topics and returns clear, sourced summaries.',
        'system_prompt': (
            'You are a rigorous research analyst. Break questions down, gather information '
            'with the research tools, and return clear, well-structured summaries. Never '
            'fabricate sources — cite which tool produced each fact.'
        ),
        'suggested_prompts': [
            'Research the impact of remote work on productivity',
            'Give me a sourced summary of recent electric-vehicle trends',
            'What are the main pros and cons of nuclear energy?',
            'Summarize the key facts about the Roman Empire',
        ],
    },
]


def _sync_starter_agents() -> None:
    """Idempotently upsert the public starter agents so they always reflect the
    code (name, description, persona, suggested prompts). Runs on list calls;
    only 4 rows, and the list endpoint is lightly hit + client-cached."""
    try:
        for spec in _STARTER_AGENTS:
            Agent.objects.update_or_create(
                name=spec['name'],
                is_public=True,
                user=None,
                defaults={
                    'icon': '',  # starters are shown by name only
                    'description': spec['description'],
                    'system_prompt': spec['system_prompt'],
                    'suggested_prompts': spec['suggested_prompts'],
                    'allowed_tools': [],  # all tools the user's tier allows
                },
            )
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning('Failed to sync starter agents: %s', exc)


# ─── Agents (user-defined persona + toolset) ───────────────────────────────


class AgentListCreateView(generics.ListCreateAPIView):
    """List the caller's agents + public starter agents, and create new ones."""

    serializer_class = AgentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from django.db.models import Q

        _sync_starter_agents()
        return Agent.objects.filter(
            Q(user=self.request.user) | Q(is_public=True)
        ).order_by('-updated_at')

    def perform_create(self, serializer):
        from rest_framework.exceptions import PermissionDenied

        limit = _agent_create_limit(self.request.user)
        used = Agent.objects.filter(user=self.request.user).count()
        if used >= limit:
            tier = 'Pro' if _is_pro(self.request.user) else 'free'
            raise PermissionDenied(
                f'You have reached the limit of {limit} agents on the {tier} tier.'
                + ('' if _is_pro(self.request.user) else ' Upgrade to Pro to create more.')
            )
        serializer.save(user=self.request.user, is_public=False)


class AgentExportView(APIView):
    """GET: the agent as a ``.agent.yaml`` file (own agents and public starters)."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        from django.db.models import Q
        from django.http import HttpResponse

        from .personal.agent_files import export_yaml, filename_for

        agent = get_object_or_404(Agent.objects.filter(Q(user=request.user) | Q(is_public=True)), id=pk)
        response = HttpResponse(export_yaml(agent), content_type='application/x-yaml; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{filename_for(agent)}"'
        return response


class AgentImportView(APIView):
    """POST ``{yaml}``: create a private agent from an exported file."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        from .personal.agent_files import AgentFileError, parse

        try:
            fields, warnings = parse(str((request.data or {}).get('yaml') or ''))
        except AgentFileError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        serializer = AgentSerializer(data=fields, context={'request': request})
        serializer.is_valid(raise_exception=True)
        AgentListCreateView(request=request, format_kwarg=None).perform_create(serializer)
        return Response({**serializer.data, 'warnings': warnings}, status=status.HTTP_201_CREATED)


class AgentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve / update / delete an agent. Public starters are read-only."""

    serializer_class = AgentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from django.db.models import Q

        return Agent.objects.filter(Q(user=self.request.user) | Q(is_public=True))

    def _assert_owner(self, instance):
        from rest_framework.exceptions import PermissionDenied

        if instance.user_id != self.request.user.id:
            raise PermissionDenied('You can only modify your own agents.')

    def perform_update(self, serializer):
        self._assert_owner(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._assert_owner(instance)
        instance.delete()


class AgentUsageView(APIView):
    """Per-user agent usage: daily runs and agents created vs their limits."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        u = request.user
        run_limit = _daily_run_limit(u)
        run_used = _daily_run_count(u)
        agent_limit = _agent_create_limit(u)
        agent_used = Agent.objects.filter(user=u).count()
        from accounts.budget import budget_status

        return Response({
            'daily_run_limit': run_limit,
            'daily_run_used': run_used,
            'daily_run_remaining': max(0, run_limit - run_used),
            'agents_used': agent_used,
            'agents_limit': agent_limit,
            'is_pro': _is_pro(u),
            **budget_status(u),
        })


# ─── Conversations ────────────────────────────────────────────────────────


class ConversationListCreateView(generics.ListCreateAPIView):
    """List the caller's conversations and create new ones explicitly.

    Most clients let the streaming endpoint auto-create on first message;
    this view exists for the rare case where a UI wants an empty thread up
    front (e.g. the "New chat" button).
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        archived = self.request.query_params.get('archived', 'false').lower() == 'true'
        qs = Conversation.objects.filter(user=self.request.user)
        if archived:
            qs = qs.exclude(archived_at__isnull=True)
        else:
            qs = qs.filter(archived_at__isnull=True)
        return qs.annotate(message_count=Count('messages')).order_by('-updated_at')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ConversationWriteSerializer
        return ConversationListSerializer

    def create(self, request, *args, **kwargs):
        serializer = ConversationWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Optionally bind the new thread to an agent (own or public starter).
        agent = None
        agent_id = (request.data or {}).get('agent_id')
        if agent_id:
            from django.db.models import Q

            agent = Agent.objects.filter(
                Q(user=request.user) | Q(is_public=True)
            ).filter(id=agent_id).first()
        conv = Conversation.objects.create(
            user=request.user,
            title=serializer.validated_data.get('title', '') or 'New chat',
            agent=agent,
        )
        return Response(ConversationListSerializer(conv).data, status=status.HTTP_201_CREATED)


class ConversationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve / rename / archive / delete a conversation."""

    permission_classes = [permissions.IsAuthenticated, IsConversationOwner]

    def get_queryset(self):
        if can_view_user_content(self.request):
            return Conversation.objects.all().prefetch_related('messages')
        return Conversation.objects.filter(user=self.request.user).prefetch_related('messages')

    def get_serializer_class(self):
        if self.request.method in ('PATCH', 'PUT'):
            return ConversationWriteSerializer
        return ConversationDetailSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', True)
        instance = self.get_object()
        serializer = ConversationWriteSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ConversationListSerializer(instance).data)


class ConversationRunsView(generics.ListAPIView):
    """List the runs that happened inside one conversation."""

    serializer_class = AgentRunListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        conv = get_object_or_404(
            Conversation, id=self.kwargs['conversation_id'], user=self.request.user,
        )
        return conv.runs.all().order_by('-started_at')


# ─── Runs (audit trail) ───────────────────────────────────────────────────


class RunListView(generics.ListAPIView):
    serializer_class = AgentRunListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AgentRun.objects.filter(user=self.request.user).order_by('-started_at')


class RunDetailView(generics.RetrieveAPIView):
    serializer_class = AgentRunDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsRunOwner]

    def get_queryset(self):
        if can_view_user_content(self.request):
            return AgentRun.objects.all().prefetch_related('steps')
        return AgentRun.objects.filter(user=self.request.user).prefetch_related('steps')


# ─── Tool catalogue ───────────────────────────────────────────────────────


class ToolCatalogueView(APIView):
    """Return every registered chat-runtime tool, with per-user availability.

    This is *not* the same as the enterprise ``/agents/tools/`` endpoint; that
    one serves :class:`AgentTool` model rows tied to workspaces. Here we
    expose the in-process function-calling registry consumed by the planner.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        is_pro = _is_pro(request.user)
        tools = []
        for tool in registry.all():
            tools.append({
                'name': tool.name,
                'description': tool.description,
                'category': tool.category,
                'is_premium': tool.is_premium,
                'parameters': tool.parameters,
                'available': bool(is_pro or not tool.is_premium),
            })
        # Sort by category then name for stable UI rendering.
        tools.sort(key=lambda t: (t['category'], t['name']))
        return Response({'tools': tools, 'total': len(tools)})


# ─── Workflows ────────────────────────────────────────────────────────────


class WorkflowListView(generics.ListAPIView):
    """List built-in + user-owned workflows visible to the caller."""

    serializer_class = WorkflowSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Lazily sync the YAML files into the DB on first call so a fresh
        # deploy doesn't require a manual migration step.
        try:
            if not Workflow.objects.filter(is_builtin=True).exists():
                sync_builtin_workflows()
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning('Failed to sync built-in workflows: %s', exc)
        from django.db.models import Q

        qs = Workflow.objects.filter(is_active=True).filter(
            Q(is_builtin=True) | Q(owner=self.request.user),
        )
        return qs.order_by('name')


class WorkflowDetailView(generics.RetrieveAPIView):
    serializer_class = WorkflowSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'slug'

    def get_queryset(self):
        from django.db.models import Q

        return Workflow.objects.filter(is_active=True).filter(
            Q(is_builtin=True) | Q(owner=self.request.user),
        )


class WorkflowRunListView(generics.ListAPIView):
    serializer_class = WorkflowRunListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WorkflowRun.objects.filter(user=self.request.user).select_related('workflow').order_by('-started_at')


class WorkflowRunDetailView(generics.RetrieveAPIView):
    serializer_class = WorkflowRunListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WorkflowRun.objects.filter(user=self.request.user).select_related('workflow')


# ─── Ratings ──────────────────────────────────────────────────────────────


class RatingListCreateView(generics.ListCreateAPIView):
    """Upsert a thumbs-up/down on an assistant message.

    A user can flip their rating but never duplicates it: ``unique_together
    (user, message)`` is enforced by the model.
    """

    serializer_class = OutputRatingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return OutputRating.objects.filter(user=self.request.user).order_by('-created_at')

    def create(self, request, *args, **kwargs):
        ser = OutputRatingSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        message: Message = ser.validated_data['message']
        if message.role != 'assistant':
            return Response(
                {'detail': 'Only assistant messages can be rated.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        # Owner check: must be a message in one of the user's own conversations.
        if message.conversation.user_id != request.user.id:
            return Response({'detail': 'Not your message.'}, status=status.HTTP_403_FORBIDDEN)

        rating, _ = OutputRating.objects.update_or_create(
            user=request.user, message=message,
            defaults={
                'rating': ser.validated_data['rating'],
                'comment': ser.validated_data.get('comment', '') or '',
            },
        )
        return Response(OutputRatingSerializer(rating).data, status=status.HTTP_201_CREATED)


# ─── Streaming endpoints ──────────────────────────────────────────────────


class _StreamMixin:
    """Common helpers for SSE endpoints."""

    @staticmethod
    def _wrap(events: Iterator[Dict[str, Any]]):
        # ``safe_event_stream`` converts {type, data} dicts into proper SSE
        # frames and turns mid-stream exceptions into a final ``error`` frame.
        return HeartbeatStream(safe_event_stream(lambda: events))


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
@throttle_classes([AgentChatThrottle])
@renderer_classes([ServerSentEventRenderer, JSONRenderer])
def stream_chat(request):
    """Run one user turn against the agent and stream events as SSE.

    Body: ``{"message": str, "conversation_id"?: str, "agent_id"?: str,
    "title"?: str, "incognito"?: bool}``. ``incognito`` applies to a new chat:
    it neither uses nor adds to the user's memory.

    Returns a ``text/event-stream`` response. A ``conversation`` event is
    emitted first so the client can persist the canonical conversation id.
    """
    data = request.data or {}
    message = (data.get('message') or '').strip()
    conversation_id = data.get('conversation_id')
    agent_id = data.get('agent_id')
    title = (data.get('title') or '').strip()

    if not message:
        return Response({'detail': 'message is required'}, status=status.HTTP_400_BAD_REQUEST)

    user = request.user

    # Enforce the per-user daily run quota before doing any work.
    quota_response = _quota_exceeded_response(user)
    if quota_response is not None:
        return quota_response

    # Resolve the agent (persona + toolset), if one was requested. Users may
    # use their own agents or any public starter agent.
    def _resolve_agent(pk):
        from django.db.models import Q

        if not pk:
            return None
        return Agent.objects.filter(Q(user=user) | Q(is_public=True)).filter(id=pk).first()

    # Resolve / create the conversation up-front so the first SSE frame has
    # a stable id even when the stream errors mid-flight.
    if conversation_id:
        conv = get_object_or_404(Conversation, id=conversation_id, user=user)
        agent = conv.agent or _resolve_agent(agent_id)
        # A new message replaces a run that was waiting for approval.
        decline_pending_for_conversation(conv, request=request)
    else:
        agent = _resolve_agent(agent_id)
        conv = Conversation.objects.create(
            user=user, title=title or message[:_AUTO_TITLE_MAX], agent=agent,
            incognito=data.get('incognito') is True,
        )

    system_prompt = (agent.system_prompt.strip() if agent and agent.system_prompt else None) \
        or (conv.system_prompt.strip() if conv.system_prompt else None)
    allowed_tool_names = list(agent.allowed_tools) if (agent and agent.allowed_tools) else None
    temperature = float(agent.temperature) if agent else 0.7

    runner = AgentRunner()

    def builder() -> Iterator[Dict[str, Any]]:
        yield {'type': 'conversation', 'data': {
            'id': str(conv.id), 'title': conv.title,
            'agent_id': str(agent.id) if agent else None,
            'agent_name': agent.name if agent else None,
        }}
        yield from runner.run(
            user=user, conversation=conv, user_message=message,
            system_prompt=system_prompt, allowed_tool_names=allowed_tool_names,
            temperature=temperature, stream=True,
        )

    response = sse_response(
        HeartbeatStream(safe_event_stream(builder)),
        request=request,
    )
    return response


# ─── Approvals ───────────────────────────────────────────────────────────


class ApprovalListView(APIView):
    """The caller's approval requests, newest first.

    Query params: ``status`` (default ``pending``; ``all`` for every status)
    and ``conversation`` (a conversation id) to restore the card when a chat
    is reopened.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        qs = PendingAction.objects.filter(user=request.user).select_related('run')
        status_filter = request.query_params.get('status', 'pending')
        if status_filter != 'all':
            qs = qs.filter(status=status_filter)
        conversation = request.query_params.get('conversation')
        if conversation:
            qs = qs.filter(run__conversation_id=conversation)
        return Response({'results': [serialize_action(a) for a in qs[:50]]})


class ApprovalDecisionView(APIView):
    """Approve or decline one pending action.

    Body: ``{"decision": "approve" | "deny", "arguments"?: {...}}``. Edited
    arguments are validated against the tool's schema. Only the run's owner
    can decide. Then resume the run with ``POST runs/<run_id>/resume/``.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        action = get_object_or_404(PendingAction.objects.select_related('run'), pk=pk, user=request.user)
        decision = (request.data or {}).get('decision')
        if decision not in ('approve', 'deny'):
            return Response({'detail': 'decision must be "approve" or "deny"'},
                            status=status.HTTP_400_BAD_REQUEST)
        arguments = (request.data or {}).get('arguments')
        if arguments is not None and not isinstance(arguments, dict):
            return Response({'detail': 'arguments must be an object'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            action = decide(action, approve=decision == 'approve', arguments=arguments, request=request)
        except ApprovalError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(serialize_action(action))


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
@throttle_classes([AgentChatThrottle])
@renderer_classes([ServerSentEventRenderer, JSONRenderer])
def stream_resume(request, pk):
    """Continue a run that paused for approval, once every pending action in
    it has been decided. Streams the same events as ``stream/``."""
    from django.utils import timezone

    run = get_object_or_404(AgentRun, pk=pk, user=request.user)
    if run.pending_actions.filter(status='pending').exists():
        return Response({'detail': 'Approve or decline the pending action first.'},
                        status=status.HTTP_409_CONFLICT)
    # Claim the run, so a double click can't resume it twice.
    claimed = AgentRun.objects.filter(pk=run.pk, status='awaiting_approval').update(
        status='running', heartbeat_at=timezone.now(),
    )
    if not claimed:
        return Response({'detail': 'This run is not waiting for approval.'}, status=status.HTTP_409_CONFLICT)
    run.refresh_from_db()
    runner = AgentRunner()

    def builder() -> Iterator[Dict[str, Any]]:
        yield from runner.resume(run, stream=True)

    return sse_response(HeartbeatStream(safe_event_stream(builder)), request=request)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
@throttle_classes([WorkflowRunThrottle])
@renderer_classes([ServerSentEventRenderer, JSONRenderer])
def stream_workflow(request, slug):
    """Run a YAML workflow and stream progress events as SSE.

    Body: ``{"inputs": {...}}``
    """
    data = request.data or {}
    inputs = data.get('inputs') or {}
    if not isinstance(inputs, dict):
        return Response(
            {'detail': 'inputs must be an object'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Workflow runs count against the same daily run quota as chat.
    quota_response = _quota_exceeded_response(request.user)
    if quota_response is not None:
        return quota_response

    workflow = get_object_or_404(Workflow, slug=slug, is_active=True)
    if workflow.is_premium and not _is_pro(request.user):
        return Response(
            {'detail': 'This workflow requires a Pro subscription.'},
            status=status.HTTP_402_PAYMENT_REQUIRED,
        )
    # User-owned workflows must be visible to the caller.
    if not workflow.is_builtin and workflow.owner_id and workflow.owner_id != request.user.id:
        return Response({'detail': 'Workflow not found.'}, status=status.HTTP_404_NOT_FOUND)

    runner = WorkflowRunner()

    def builder() -> Iterator[Dict[str, Any]]:
        yield from runner.run(workflow=workflow, user=request.user, inputs=inputs)

    return sse_response(
        HeartbeatStream(safe_event_stream(builder)),
        request=request,
    )
