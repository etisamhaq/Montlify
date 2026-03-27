"""
URL configuration for core project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from .sitemap import SitemapIndexView, PagesSitemapView, ToolsSitemapView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
    path('api/tools/', include('tools.urls')),
    path('api/payments/', include('payments.urls')),
    path('api/research/', include('research.urls')),
    path('api/rewards/', include('rewards.urls')),
    path('api/community/', include('community.urls')),
    path('api/agents/', include('agents.urls')),
    path('api/solutions/', include('solutions.urls')),
    path('api/', include('api.urls')),
    path('monitoring/', include('monitoring.urls')),

    # SEO: Sitemaps
    path('api/sitemap.xml', SitemapIndexView.as_view(), name='sitemap-index'),
    path('api/sitemap-pages.xml', PagesSitemapView.as_view(), name='sitemap-pages'),
    path('api/sitemap-tools.xml', ToolsSitemapView.as_view(), name='sitemap-tools'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)