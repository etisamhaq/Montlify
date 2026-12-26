"""REST endpoints for the personal agent features, under ``/api/agents/chat/``.

Every queryset is filtered by ``request.user``; another user's ids give 404.
"""

from __future__ import annotations

from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import AgentPreferences, MemoryFact
from . import memory


# ─── Memory (#23) ──────────────────────────────────────────────────────────


def _memory_meta(user):
    return {
        'enabled': memory.is_enabled(user),
        'count': MemoryFact.objects.filter(user=user).count(),
        'limit': memory.limit_for(user),
    }


class MemoryListView(APIView):
    """GET: the user's facts plus settings. POST ``{text, category?}``: add one."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        facts = MemoryFact.objects.filter(user=request.user).order_by('-updated_at')
        return Response({**_memory_meta(request.user), 'results': [memory.serialize(f) for f in facts]})

    def post(self, request):
        data = request.data or {}
        try:
            fact, action = memory.save(
                request.user, str(data.get('text') or ''), category=data.get('category') or 'other',
                source='user',
            )
        except memory.MemoryRefused as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        code = status.HTTP_201_CREATED if action == 'created' else status.HTTP_200_OK
        return Response({**memory.serialize(fact), 'action': action}, status=code)


class MemoryDetailView(APIView):
    """PATCH ``{text?, category?}`` or DELETE one fact."""

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        fact = get_object_or_404(MemoryFact, id=pk, user=request.user)
        data = request.data or {}
        try:
            fact, _ = memory.save(
                request.user, str(data.get('text', fact.text)),
                category=data.get('category', fact.category), replaces=str(fact.id),
            )
        except memory.MemoryRefused as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(memory.serialize(fact))

    def delete(self, request, pk):
        get_object_or_404(MemoryFact, id=pk, user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MemorySettingsView(APIView):
    """PATCH ``{enabled}``: turn memory on or off (facts are kept)."""

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request):
        enabled = (request.data or {}).get('enabled')
        if not isinstance(enabled, bool):
            return Response({'detail': 'enabled must be true or false'}, status=status.HTTP_400_BAD_REQUEST)
        prefs = AgentPreferences.for_user(request.user)
        prefs.memory_enabled = enabled
        prefs.save(update_fields=['memory_enabled', 'updated_at'])
        return Response(_memory_meta(request.user))


class MemoryClearView(APIView):
    """POST ``{confirm: true}``: delete every fact."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if (request.data or {}).get('confirm') is not True:
            return Response({'detail': 'Send {"confirm": true} to delete all memories.'},
                            status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = MemoryFact.objects.filter(user=request.user).delete()
        return Response({'deleted': deleted})


class MemoryExportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        response = Response(memory.export(request.user))
        response['Content-Disposition'] = 'attachment; filename="montlify-memory.json"'
        return response


class MemoryImportView(APIView):
    """POST an export (``{facts: [...]}``) or a list of strings."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        data = request.data
        items = data.get('facts') if isinstance(data, dict) else data
        if not isinstance(items, list):
            return Response({'detail': 'Expected {"facts": [...]} or a list of facts.'},
                            status=status.HTTP_400_BAD_REQUEST)
        result = memory.import_facts(request.user, items)
        return Response({**result, **_memory_meta(request.user)})
