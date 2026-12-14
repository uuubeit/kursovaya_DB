from django.urls import path

from warehouse import views

urlpatterns = [
    path("", views.home, name="home"),
    path("tables/", views.table_list, name="table_list"),
    path("tables/<str:table>/new/", views.table_form, name="table_create"),
    path("tables/<str:table>/<int:id>/edit/", views.table_form, name="table_edit"),
    path("joined/", views.joined, name="joined"),
    path("view/", views.view_page, name="view"),
    path("procedure/", views.procedure, name="procedure"),
    path("tasks/1/", views.task1, name="task1"),
    path("tasks/2/", views.task2, name="task2"),
    path("tasks/3/", views.task3, name="task3"),
]
