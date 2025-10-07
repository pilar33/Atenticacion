from django.urls import path
from .views import login_view, logout_view, register_view, home_view, index
from .import views

urlpatterns = [
     path("", index, name="index"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("register/", register_view, name="register"),
    path("home/", home_view, name="home"),



    # Básicas
    path('demo/cajas/recientes/', views.cajas_recientes, name='cajas_recientes'),
    path('demo/cajas/abiertas/',  views.cajas_abiertas,  name='cajas_abiertas'),
    path('demo/cajas/rango/',     views.cajas_rango,     name='cajas_rango'),
    path('demo/caja/hoy/',        views.caja_hoy,        name='caja_hoy'),

    # Avanzadas
    path('demo/cajas/candidatas/',                 views.cajas_candidatas,                 name='cajas_candidatas'),
    path('demo/movs/monto-mayor-saldo-inicial/',   views.movs_monto_mayor_a_saldo_inicial_caja, name='movs_mayor_saldo_inicial'),
    path('demo/movs/mes-actual/',                  views.movs_mes_actual,                  name='movs_mes_actual'),

    # Cruces y agregaciones
    path('demo/movs/cajas-abiertas/', views.movs_de_cajas_abiertas, name='movs_cajas_abiertas'),
    path('demo/caja/resumen/',        views.resumen_caja,            name='resumen_caja'),

    # Caso con Manager
    path('demo/caja/hoy-manager/',    views.caja_abierta_hoy_manager, name='caja_hoy_manager'),
]
