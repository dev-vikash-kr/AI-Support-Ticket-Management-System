from django.urls import path
from .views import RegisterAPIView, ProfileAPIView, LogoutAPIView, CustomerListAPIView, SupportListAPIView, SupportUserCreateAPIView
from rest_framework_simplejwt.views import (TokenObtainPairView, TokenRefreshView)


urlpatterns = [

    path('register/',RegisterAPIView.as_view(),name='register'),
    path('login/',TokenObtainPairView.as_view(),name='login'),
    path('token/refresh/',TokenRefreshView.as_view(),name='token_refresh'),
    path('profile/',ProfileAPIView.as_view(),name='profile'),
    path('logout/', LogoutAPIView.as_view(), name = "logout"),
    path('customers/', CustomerListAPIView.as_view(), name="customer_list"),
    path('support-users/', SupportListAPIView.as_view(), name ="Support_list"),
    path('create-support/', SupportUserCreateAPIView.as_view(), name="create_support"),

]
    




