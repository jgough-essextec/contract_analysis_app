"""
URL configuration for contracts app.
"""
from django.urls import path
from . import views

app_name = 'contracts'

urlpatterns = [
    # Contract management
    path('', views.contract_list, name='contract_list'),
    path('upload/', views.contract_upload, name='contract_upload'),
    path('<int:contract_id>/', views.contract_detail, name='contract_detail'),
    path('<int:contract_id>/query/', views.query_contract, name='query_contract'),
    path('<int:contract_id>/status/', views.processing_status, name='processing_status'),

    # Question template management
    path('questions/', views.question_list, name='question_list'),
    path('questions/add/', views.add_question, name='add_question'),
    path('questions/<int:question_id>/edit/', views.edit_question, name='edit_question'),
    path('questions/<int:question_id>/delete/', views.delete_question, name='delete_question'),
]