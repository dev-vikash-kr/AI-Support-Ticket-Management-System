from django.urls import path
from .views import CreateTicketAPIView, TicketListAPIView, TicketDetailAPIView, AssignTicketAPIView

urlpatterns = [

    path('create/',CreateTicketAPIView.as_view(),name='create_ticket'),
    path('list/', TicketListAPIView.as_view(), name="ticket_list"),
    path('<int:pk>/', TicketDetailAPIView.as_view(), name="ticket_details"),
    path('<int:pk>/assign/', AssignTicketAPIView.as_view(), name="assign Ticket"),
    
    
]