"""REST endpoints for the personal agent features, under ``/api/agents/chat/``.

Every queryset is filtered by ``request.user``; another user's ids give 404.
"""

from __future__ import annotations

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import AgentPreferences, Document, MemoryFact, Routine
from . import files, google, memory, routines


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


# ─── My Files (#25) ────────────────────────────────────────────────────────


class FileListView(APIView):
    """GET: the user's files and plan usage.

    POST, one of:
    - multipart ``file``: upload a PDF, DOCX, TXT, Markdown, CSV or HTML file;
    - ``{url}``: save a web page (fetched once, public addresses only);
    - ``{title, text}``: save pasted text.
    """

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        docs = Document.objects.filter(user=request.user, status='ready').order_by('-created_at')
        return Response({'usage': files.usage(request.user),
                         'results': [files.serialize_document(d) for d in docs]})

    def post(self, request):
        data = request.data
        try:
            if 'file' in request.FILES:
                doc = files.add_upload(request.user, request.FILES['file'])
            elif data.get('url'):
                doc = files.add_url(request.user, str(data['url']))
            elif data.get('text'):
                doc = files.add_text(request.user, str(data.get('title') or ''), str(data['text']))
            else:
                return Response({'detail': 'Send a file, a url, or text.'}, status=status.HTTP_400_BAD_REQUEST)
        except files.FileError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(files.serialize_document(doc), status=status.HTTP_201_CREATED)


class FileDetailView(APIView):
    """GET: one file with a preview of its passages. PATCH ``{title}``. DELETE."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        doc = get_object_or_404(Document, id=pk, user=request.user)
        preview = [
            {'index': c.index, 'page': c.page, 'text': c.text[:400]}
            for c in doc.chunks.order_by('index')[:5]
        ]
        return Response({**files.serialize_document(doc), 'preview': preview})

    def patch(self, request, pk):
        doc = get_object_or_404(Document, id=pk, user=request.user)
        title = str((request.data or {}).get('title') or '').strip()
        if not title:
            return Response({'detail': 'title is required'}, status=status.HTTP_400_BAD_REQUEST)
        doc.title = title[:255]
        doc.save(update_fields=['title', 'updated_at'])
        return Response(files.serialize_document(doc))

    def delete(self, request, pk):
        get_object_or_404(Document, id=pk, user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class FileSearchView(APIView):
    """POST ``{query, top_k?}``: try My Files search (what an agent would get)."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        query = str((request.data or {}).get('query') or '').strip()
        if not query:
            return Response({'detail': 'query is required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            top_k = int((request.data or {}).get('top_k') or 5)
        except (TypeError, ValueError):
            top_k = 5
        hits = files.search(request.user, query, top_k=top_k)
        return Response({'query': query, 'results': [files.serialize_hit(h) for h in hits]})


# ─── Routines (#27) ────────────────────────────────────────────────────────


def _routine_meta(user):
    return {'count': Routine.objects.filter(user=user).count(), 'limit': routines.limit_for(user)}


class RoutineListView(APIView):
    """GET: the user's routines. POST: create one."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = Routine.objects.filter(user=request.user).select_related('agent')
        return Response({**_routine_meta(request.user), 'results': [routines.serialize(r) for r in items]})

    def post(self, request):
        try:
            routines.check_capacity(request.user)
            fields = routines.validate(request.user, request.data or {})
        except routines.RoutineError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        routine = Routine(user=request.user, **fields)
        routine.next_run_at = routines.next_run_after(routine)
        routine.save()
        return Response(routines.serialize(routine), status=status.HTTP_201_CREATED)


class RoutineDetailView(APIView):
    """GET, PATCH (any field; re-enabling resets the failure count) or DELETE."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        return Response(routines.serialize(get_object_or_404(Routine, id=pk, user=request.user)))

    def patch(self, request, pk):
        routine = get_object_or_404(Routine, id=pk, user=request.user)
        try:
            fields = routines.validate(request.user, request.data or {}, instance=routine)
        except routines.RoutineError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        was_enabled = routine.enabled
        for key, value in fields.items():
            setattr(routine, key, value)
        if routine.enabled and not was_enabled:
            routine.consecutive_failures = 0
            routine.last_error = ''
        routine.next_run_at = routines.next_run_after(routine)
        routine.save()
        return Response(routines.serialize(routine))

    def delete(self, request, pk):
        get_object_or_404(Routine, id=pk, user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RoutineRunNowView(APIView):
    """POST: run the routine now (and deliver it), without changing its schedule.

    Runs inside this request, so it can take up to the per-run time cap.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        routine = get_object_or_404(Routine.objects.select_related('user', 'agent'), id=pk, user=request.user)
        result = routines.run_routine(routine)
        routine.refresh_from_db()
        return Response({**result, 'routine': routines.serialize(routine)})


# ─── Connected accounts (#26) ──────────────────────────────────────────────


class ConnectionListView(APIView):
    """GET: the user's connections and which services the server offers."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({'google': google.serialize_account(google.account_for(request.user))})


class GoogleConnectStartView(APIView):
    """POST ``{services: ['gmail', 'calendar', 'drive']}`` → ``{authorize_url}``.

    The browser then goes to Google, which redirects to the callback below.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        services = (request.data or {}).get('services') or []
        if not isinstance(services, list):
            return Response({'detail': 'services must be a list'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            url = google.authorization_url(request.user, [str(s) for s in services])
        except google.ConnectorError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'authorize_url': url})


class GoogleConnectCallbackView(APIView):
    """Google redirects the browser here. No login cookie or token comes with
    it: the encrypted ``state`` identifies the user. Always redirects back to
    the Connections page with ``?connected=google`` or ``?error=...``."""

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def get(self, request):
        from urllib.parse import urlencode

        from django.http import HttpResponseRedirect

        base = f"{getattr(settings, 'FRONTEND_URL', '').rstrip('/')}/agents/connections"
        if request.GET.get('error'):
            reason = 'You cancelled the Google sign-in.' if request.GET['error'] == 'access_denied' \
                else f"Google sign-in failed ({request.GET['error'][:60]})."
            return HttpResponseRedirect(f'{base}?{urlencode({"error": reason})}')
        code, state = request.GET.get('code'), request.GET.get('state')
        if not code or not state:
            return HttpResponseRedirect(f'{base}?{urlencode({"error": "Missing sign-in details."})}')
        try:
            user, account = google.complete_authorization(code, state)
        except google.ConnectorError as exc:
            return HttpResponseRedirect(f'{base}?{urlencode({"error": str(exc)})}')
        from accounts import audit

        audit.record('agents.connector_connected', actor=user, target=account,
                     provider='google', services=account.services, request=request)
        return HttpResponseRedirect(f'{base}?connected=google')


class GoogleDisconnectView(APIView):
    """DELETE: revoke Montlify's Google access and delete the stored tokens."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        account = google.account_for(request.user)
        if account is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        from accounts import audit

        audit.record('agents.connector_disconnected', actor=request.user, target=account,
                     provider='google', request=request)
        google.disconnect(account)
        return Response(status=status.HTTP_204_NO_CONTENT)
