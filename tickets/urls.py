from django.urls import path
from .views import CreateTicketAPIView, TicketListAPIView, TicketDetailAPIView, AssignTicketAPIView, TicketCommentCreateAPIView, TicketCommentListAPIView, TicketAIAnalysisAPIView, TicketAIReplyAPIView, AdminDashboardAPIView, SupportDashboardAPIView, CustomerDashboardAPIView

urlpatterns = [

    path('create/',CreateTicketAPIView.as_view(),name='create_ticket'),
    path('list/', TicketListAPIView.as_view(), name="ticket_list"),
    path('<int:pk>/', TicketDetailAPIView.as_view(), name="ticket_details"),
    path('<int:pk>/assign/', AssignTicketAPIView.as_view(), name="assign Ticket"),
    path('<int:ticket_id>/comments/create/', TicketCommentCreateAPIView.as_view(), name= "ticket-comment-create"),
    path('<int:ticket_id>/comments/', TicketCommentListAPIView.as_view(), name="ticket_comments_list"),
    path("<int:ticket_id>/ai-analysis/",TicketAIAnalysisAPIView.as_view(),name="ticket-ai-analysis"),
    path("<int:ticket_id>/ai-reply/",TicketAIReplyAPIView.as_view(),name="ticket-ai-reply"),
    path("dashboard/admin/",AdminDashboardAPIView.as_view(),name="admin-dashboard"),
    path("dashboard/support/",SupportDashboardAPIView.as_view(),name="support-dashboard"),
    path("dashboard/customer/",CustomerDashboardAPIView.as_view(),name="customer-dashboard"),

    
    
]
