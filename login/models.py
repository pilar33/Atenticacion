from django.db import models

# Create your models here.
from datetime import date
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.db.models import Sum, Q, F


# -----------------------------
# QuerySet y Manager de Caja
# -----------------------------
class CajaQuerySet(models.QuerySet):
    def abiertas(self):
        return self.filter(estado=Caja.ESTADO_ABIERTA)

    def cerradas(self):
        return self.filter(estado=Caja.ESTADO_CERRADA)

    def en_fecha(self, dia: date):
        return self.filter(fecha=dia)

    def abiertas_en_fecha(self, dia: date):
        return self.abiertas().en_fecha(dia)


class CajaManager(models.Manager):
    def get_queryset(self):
        return CajaQuerySet(self.model, using=self._db)

    # ¿Existe una caja abierta hoy?
    def esta_abierta_hoy(self) -> bool:
        return self.get_queryset().abiertas_en_fecha(date.today()).exists()

    # Obtener la caja abierta de hoy (o None)
    def get_abierta_hoy(self):
        return self.get_queryset().abiertas_en_fecha(date.today()).first()

# -----------------------------
# Modelo Caja
# -----------------------------
class Caja(models.Model):
    ESTADO_ABIERTA = 1
    ESTADO_CERRADA = 0
    ESTADOS = (
        (ESTADO_ABIERTA, "Abierta"),
        (ESTADO_CERRADA, "Cerrada"),
    )

    # Recomendación: una caja por día (unique=True); si no te sirve, quitá unique
    fecha = models.DateField(unique=True)
    estado = models.IntegerField(choices=ESTADOS, default=ESTADO_CERRADA)

    usuario_apertura = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="cajas_abiertas", null=True, blank=True
    )
    saldo_inicial = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    saldo_final = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    objects = CajaManager()

    class Meta:
        ordering = ("-fecha", "-creado")
        indexes = [
            models.Index(fields=["fecha"]),
            models.Index(fields=["estado", "fecha"]),
        ]

    def __str__(self):
        return f"Caja {self.fecha} - {self.get_estado_display()}"

    # --- Utilidades para consultas en vistas/servicios ---

    @property
    def esta_abierta(self) -> bool:
        """True si la caja está marcada como abierta (independiente de la fecha)."""
        return self.estado == self.ESTADO_ABIERTA

    def esta_abierta_en_fecha(self, dia: date) -> bool:
        """True si esta caja corresponde al día 'dia' y está abierta."""
        return self.fecha == dia and self.esta_abierta

    def total_entradas(self) -> Decimal:
        """Suma de montos de tipo Entrada (E)."""
        total = self.movimientos.filter(tipo=Movimiento.ENTRADA).aggregate(Sum("monto"))["monto__sum"]
        return total or Decimal("0.00")

    def total_salidas(self) -> Decimal:
        """Suma de montos de tipo Salida (S)."""
        total = self.movimientos.filter(tipo=Movimiento.SALIDA).aggregate(Sum("monto"))["monto__sum"]
        return total or Decimal("0.00")

    def saldo_calculado(self) -> Decimal:
        """Saldo inicial + entradas - salidas (cálculo rápido)."""
        return self.saldo_inicial + self.total_entradas() - self.total_salidas()

    def puede_cerrar(self) -> bool:
        """
        Ejemplo de validación con otra tabla:
        True si no hay movimientos 'pendientes' (ajustá la condición a tu caso real).
        """
        tiene_pendientes = self.movimientos.filter(estado_operacion=Movimiento.PENDIENTE).exists()
        return not tiene_pendientes


# -----------------------------
# Modelo Movimiento
# -----------------------------
class Movimiento(models.Model):
    ENTRADA = "E"
    SALIDA = "S"
    TIPOS = ((ENTRADA, "Entrada"), (SALIDA, "Salida"))

    PENDIENTE = "PEND"
    CONFIRMADO = "OK"
    ESTADOS_OP = (
        (PENDIENTE, "Pendiente"),
        (CONFIRMADO, "Confirmado"),
    )

    caja = models.ForeignKey(Caja, on_delete=models.CASCADE, related_name="movimientos")
    tipo = models.CharField(max_length=1, choices=TIPOS)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    concepto = models.CharField(max_length=255, blank=True)
    estado_operacion = models.CharField(max_length=10, choices=ESTADOS_OP, default=CONFIRMADO)

    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-creado",)
        indexes = [
            models.Index(fields=["caja"]),
            models.Index(fields=["tipo", "creado"]),
        ]

    def __str__(self):
        signo = "+" if self.tipo == self.ENTRADA else "-"
        return f"{self.get_tipo_display()} {signo}{self.monto} en {self.caja.fecha}"
