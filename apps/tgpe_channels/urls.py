from django.urls import path
from . import views

urlpatterns = [
    path('', views.ChannelListCreateView.as_view(), name='channel-list'),
    path('<int:pk>/', views.ChannelDetailView.as_view(), name='channel-detail'),
    path('<int:pk>/parse/', views.parse_channel, name='channel-parse'),
    path('<int:pk>/csv/', views.generate_csv, name='generate-csv'),
]
