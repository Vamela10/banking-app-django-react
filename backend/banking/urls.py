from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework import routers

from core import views as core_views

router = routers.DefaultRouter()
router.register(r'admin/bankers', core_views.AdminBankerViewSet, basename='admin-bankers')
router.register(r'bankers/clients', core_views.BankerClientViewSet, basename='banker-clients')
router.register(r'accounts', core_views.BankAccountViewSet, basename='accounts')
router.register(r'transactions', core_views.TransactionViewSet, basename='transactions')
router.register(r'cards', core_views.CardViewSet, basename='card')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/token/', core_views.CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', core_views.CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('api/logout/', core_views.LogoutView.as_view(), name='logout'),
    path('api/me/', core_views.CurrentUserView.as_view(), name='current-user'),
    path('api/', include(router.urls)),
]
