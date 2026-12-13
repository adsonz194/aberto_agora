"""
URLs do painel administrativo - Gerenciamento de usuários.
"""
from django.urls import path
from apps.accounts.admin_views import (
    AdminUserListView,
    AdminUserCreateView,
    AdminUserDetailView,
    AdminUserUpdateView,
    AdminUserDeleteView,
    AdminUserToggleActiveView,
    AdminUserImpersonateView,
    AdminUserSessionsView,
    AdminUserExportView,
)

app_name = "admin_users"

urlpatterns = [
    path("", AdminUserListView.as_view(), name="list"),
    path("novo/", AdminUserCreateView.as_view(), name="create"),
    path("exportar/", AdminUserExportView.as_view(), name="export"),
    path("<uuid:pk>/", AdminUserDetailView.as_view(), name="detail"),
    path("<uuid:pk>/editar/", AdminUserUpdateView.as_view(), name="update"),
    path("<uuid:pk>/excluir/", AdminUserDeleteView.as_view(), name="delete"),
    path("<uuid:pk>/toggle-active/", AdminUserToggleActiveView.as_view(), name="toggle_active"),
    path("<uuid:pk>/impersonar/", AdminUserImpersonateView.as_view(), name="impersonate"),
    path("<uuid:pk>/sessoes/", AdminUserSessionsView.as_view(), name="sessions"),
]