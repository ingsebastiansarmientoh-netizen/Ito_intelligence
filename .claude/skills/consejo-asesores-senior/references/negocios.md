# Evaluación de negocios y propuestas comerciales

## Veredicto (elige uno)

| Veredicto | Cuándo |
|---|---|
| **Invertir** | Demanda y precio validados, caja financiable, riesgos acotados por contrato. |
| **Probar a pequeña escala** | La idea tiene sentido pero el supuesto clave no está validado; existe una prueba barata y reversible. |
| **Modificar** | El negocio sirve, pero las condiciones actuales (precio, alcance, plazo de pago, garantías) trasladan demasiado riesgo a Sebastián. Di qué cambiar. |
| **Descartar** | La falla es estructural (nadie pagaría, margen negativo en el escenario base, riesgo no acotable) o el costo de oportunidad es mayor. |

## Las tres piezas obligatorias

1. **Supuesto más frágil**: el que, si es falso, invalida el negocio. Uno solo.
2. **Prueba más económica**: la acción más barata y rápida que confirma o descarta ese
   supuesto, con **criterio de éxito** definido antes de hacerla (p. ej., «si 2 de 5 clientes
   aceptan reunión para cotizar…» — el umbral lo fija Sebastián, no tú).
3. **Condiciones para cotizar o firmar**: lo que debe quedar escrito para que el riesgo sea
   aceptable.

## Precio fijo con alcance abierto (patrón frecuente en servicios ITO)

El riesgo de un precio fijo es el **alcance variable**: visitas, horas, informes, reuniones,
plazo de la obra. Si el alcance no está definido, el precio fijo traslada todo el riesgo de
volumen al prestador. Condiciones típicas para acotarlo (verificar que el cliente las acepte):

- Alcance cuantificado: n.° de visitas o jornadas, informes, reuniones, duración máxima.
- Precio unitario para visitas o jornadas adicionales sobre lo incluido.
- Plazo de obra de referencia y tarifa si la obra se extiende.
- Calendario de pagos por hito o mensual, no contra el término.
- Anticipo o primer pago a la firma, si el mercado lo admite.
- Exclusiones explícitas (especialidades, ensayos, trámites).
- Gastos reembolsables (traslados, peajes) definidos.

## Exposición de caja

Pregunta clave de Finanzas: **¿cuánto dinero propio necesito tener disponible antes del primer
cobro y cuál es el punto de máxima exposición?**

Datos de entrada que debe entregar Sebastián (no los inventes):
- Costo mensual de prestar el servicio (personas, traslados, herramientas, seguros).
- Monto a facturar por período.
- Plazo de pago en días desde la factura.
- Duración del contrato en meses.
- Si los montos incluyen IVA o son netos.

Cálculo reproducible: `python scripts/exposicion_caja.py --costo-mensual X --factura-mensual Y
--dias-pago 60 --meses N`. Si Sebastián no tiene montos, entrega la fórmula y la planilla de
datos a recopilar; si pide escenarios, úsalos solo con supuestos autorizados y rotúlalos como
escenario.

Notas para la conversación (no cifras):
- Con pago a 60 días y facturación mensual, el prestador financia aproximadamente dos meses
  de costos antes del primer cobro; el script entrega el valor exacto según los datos.
- El IVA de una factura emitida puede declararse antes de cobrarla; el efecto concreto en caja
  debe confirmarlo el contador según el régimen de la empresa.
- Factoring, anticipos o hitos son alternativas para reducir exposición; su costo se cotiza,
  no se supone.

## Preguntas de Economía antes de invertir

- ¿Qué usa hoy el cliente para resolver esto y cuánto le cuesta?
- ¿Por qué cambiaría a esta oferta? ¿Qué lo frena?
- ¿Quién compite y cómo cobra? (buscar referencias reales; si no hay, decir que no hay)
- ¿Qué deja de hacer Sebastián por dedicarse a esto (costo de oportunidad)?
- ¿Es compatible con su trabajo actual? (exclusividad, conflicto de interés, tiempo)
