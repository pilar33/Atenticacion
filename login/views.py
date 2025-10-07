# Create your views here.
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.shortcuts import render, redirect


from datetime import date, datetime
from django.http import JsonResponse, HttpResponseBadRequest
from django.db.models import Q, F, Sum, Count
from .models import Caja, Movimiento

def login_view(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        if user:
            login(request, user)
            return redirect('home')
        else:
            return render(request, 'cuentas/login.html', {'error': 'Credenciales inválidas'})
    return render(request, 'login/login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

def register_view(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        e = request.POST.get('email')
        p1 = request.POST.get('password1')
        p2 = request.POST.get('password2')
        if p1 != p2:
            return render(request, 'login/register.html', {'error': 'Las contraseñas no coinciden'})
        if User.objects.filter(username=u).exists():
            return render(request, 'login/register.html', {'error': 'El usuario ya existe'})
        user = User.objects.create_user(username=u, email=e, password=p1)
        login(request, user)
        return redirect('home')
    return render(request, 'login/register.html')

def home_view(request):
    if not request.user.is_authenticated:
        return redirect('login')
    return render(request, 'login/home.html', {'username': request.user.username})

    
def index(request):    
    return render(request, 'index.html')


# Helper: convertir QS a JSON con campos puntuales
def qs_json(qs, *fields):
    return JsonResponse(list(qs.values(*fields)), safe=False)

# --- Consultas básicas ---

def cajas_recientes(request):
    """Últimas 5 cajas por fecha"""
    qs = Caja.objects.order_by('-fecha')[:5]
    return qs_json(qs, 'id', 'fecha', 'estado', 'saldo_inicial', 'saldo_final')

def cajas_abiertas(request):
    """Cajas con estado=1"""
    qs = Caja.objects.filter(estado=Caja.ESTADO_ABIERTA).order_by('-fecha')
    return qs_json(qs, 'id', 'fecha', 'estado')

def cajas_rango(request):
    """Cajas entre ?desde=YYYY-MM-DD&hasta=YYYY-MM-DD"""
    desde = request.GET.get('desde')
    hasta = request.GET.get('hasta')
    if not (desde and hasta):
        return HttpResponseBadRequest("Falta param desde/hasta (YYYY-MM-DD)")
    try:
        d1 = datetime.strptime(desde, "%Y-%m-%d").date()
        d2 = datetime.strptime(hasta, "%Y-%m-%d").date()
    except ValueError:
        return HttpResponseBadRequest("Formato de fecha inválido (YYYY-MM-DD)")
    qs = Caja.objects.filter(fecha__range=(d1, d2)).order_by('-fecha')
    return qs_json(qs, 'id', 'fecha', 'estado')

def caja_hoy(request):
    """¿Hay caja abierta hoy? True/False + objeto si existe"""
    hoy = date.today()
    abierta = Caja.objects.filter(fecha=hoy, estado=Caja.ESTADO_ABIERTA).exists()
    data = {"hoy": str(hoy), "abierta": abierta}
    if abierta:
        caja = Caja.objects.filter(fecha=hoy, estado=Caja.ESTADO_ABIERTA).values('id', 'fecha', 'estado').first()
        data["caja"] = caja
    return JsonResponse(data)

# --- Condiciones avanzadas: Q / F / fechas ---

def cajas_candidatas(request):
    """
    Q example:
    Cajas (fecha=hoy AND estado=abierta) OR (saldo_inicial > 0)
    """
    hoy = date.today()
    qs = Caja.objects.filter(Q(fecha=hoy, estado=Caja.ESTADO_ABIERTA) | Q(saldo_inicial__gt=0))
    return qs_json(qs, 'id', 'fecha', 'estado', 'saldo_inicial')

def movs_monto_mayor_a_saldo_inicial_caja(request):
    """
    F example:
    Movimientos cuyo monto > saldo_inicial de su Caja (didáctico)
    """
    qs = Movimiento.objects.filter(monto__gt=F('caja__saldo_inicial')).select_related('caja')
    # values con campo relacionado
    return qs_json(qs, 'id', 'tipo', 'monto', 'caja_id', 'caja__fecha', 'caja__saldo_inicial')

def movs_mes_actual(request):
    """Movimientos del mes actual (por campo DateTime 'creado')"""
    from django.utils import timezone
    now = timezone.now()
    qs = Movimiento.objects.filter(creado__year=now.year, creado__month=now.month).order_by('-creado')
    return qs_json(qs, 'id', 'tipo', 'monto', 'creado', 'caja_id')

# --- Cruces entre tablas + agregaciones ---

def movs_de_cajas_abiertas(request):
    """JOIN implícito: movimientos cuya caja está abierta"""
    qs = Movimiento.objects.filter(caja__estado=Caja.ESTADO_ABIERTA).select_related('caja').order_by('-creado')
    return qs_json(qs, 'id', 'tipo', 'monto', 'caja_id', 'caja__fecha', 'caja__estado')

def resumen_caja(request):
    """
    Agregaciones:
    ?caja_id=123 → entradas, salidas y total (entradas - salidas)
    """
    caja_id = request.GET.get('caja_id')
    if not caja_id:
        return HttpResponseBadRequest("Falta param caja_id")
    try:
        caja_id = int(caja_id)
    except ValueError:
        return HttpResponseBadRequest("caja_id inválido")

    entradas = Movimiento.objects.filter(caja_id=caja_id, tipo=Movimiento.ENTRADA).aggregate(Sum('monto'))['monto__sum'] or 0
    salidas  = Movimiento.objects.filter(caja_id=caja_id, tipo=Movimiento.SALIDA).aggregate(Sum('monto'))['monto__sum'] or 0
    return JsonResponse({
        "caja_id": caja_id,
        "entradas": float(entradas),
        "salidas": float(salidas),
        "total": float(entradas - salidas),
    })

# --- Caso práctico empaquetado en Manager (si lo tenés implementado en el modelo) ---

def caja_abierta_hoy_manager(request):
    """Usar el Manager/QuerySet del modelo (si lo definiste)"""
    abierta = Caja.objects.esta_abierta_hoy()
    caja = Caja.objects.get_abierta_hoy()
    return JsonResponse({
        "hoy": str(date.today()),
        "abierta": abierta,
        "caja": {"id": caja.id, "fecha": str(caja.fecha)} if caja else None
    })
