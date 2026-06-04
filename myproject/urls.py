"""
URL configuration for myproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf import settings
from django.http import Http404, HttpResponse
from django.views.static import serve
from django.urls import path, include
from django.urls import re_path


def protected_media_serve(request, path):
    if path.startswith("support_attachments/"):
        raise Http404("Protected media")
    return serve(request, path, document_root=settings.MEDIA_ROOT)

urlpatterns = [
    path("favicon.ico", lambda request: HttpResponse(status=204)),
    path('admin/', include('accounts.admin_urls')),
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    re_path(r"^static/(?P<path>.*)$", serve, {"document_root": settings.BASE_DIR / "static"}),
    re_path(r"^media/(?P<path>.*)$", protected_media_serve),
]
