---
trigger: always_on
---
# Reglas del proyecto Prospéctica (obligatorias)

CONTEXTO: Estás reparando el repo según docs/PROSPECTICA_V3_Auditoria_y_Plan_de_Reparacion_Repo.md.
El diseño objetivo está en docs/PROSPECTICA_V3_Documento_Maestro.md.

INTEGRIDAD (lo más importante):
1. NUNCA inventes datos, cifras, fuentes, casos de backtesting ni anclas. Si falta un dato real, deja
   el campo vacío con verified:false y pregúntame.
2. NUNCA etiquetes algo como [VERIFICADO] ni [SINTÉTICO·CALIBRADO] sin evidencia (captura + hash de
   contenido, o gate de calibración aprobado).
3. Los validadores deben FALLAR CERRADO: si falta un dato, la regla falla, no pasa.
4. NUNCA debilites, borres ni "arregles" una prueba para que pase. Si una prueba parece incorrecta,
   detente y explícame por qué.
5. Si una tarea requiere una decisión humana (licencia, proveedor de LLM, verificar anclas, elegir
   casos de backtesting, firma de analista), DETENTE y pregúntame.

PROCESO:
6. Desarrollo guiado por pruebas: escribe primero la prueba que falla, muéstramela fallando, luego
   implementa.
7. Un commit por ticket (BK-xx), mensaje "BK-xx: descripción". No mezcles tickets.
8. No toques LICENSE ni borres avisos de autoría de MiroFish; solo lo indicado en el ticket.
9. Los bloques de código del documento son GUÍA DE DISEÑO. Verifica contra el código real: los
   números de línea pueden haber cambiado. No los pegues a ciegas.
10. Al terminar cada fase: ejecuta las pruebas, entrega el walkthrough con evidencia (salidas reales
    de los comandos) y DETENTE. No avances a la siguiente fase sin mi orden.
11. No instales ni actualices dependencias sin avisar. No uses claves reales; usa .env local.
15. PROHIBIDO ramificar el comportamiento por palabras clave del nombre o descripción de la idea.
16. PROHIBIDO etiquetar un registro como "llm_agent" si no hubo una respuesta real de un modelo.
17. No añadas archivos, dependencias, proveedores ni skills fuera del alcance del ticket.
18. Antes de dar por terminada una fase, ejecuta la SUITE COMPLETA (no solo las pruebas nuevas) y
    pega el conteo de pasadas y falladas. Si hay fallos, explica cada uno.
19. Si cambias autenticación, verifica que el frontend sigue funcionando (compila y envía credenciales).
15. PROHIBIDO ramificar el comportamiento por palabras clave del nombre o descripción de la idea.
16. PROHIBIDO etiquetar un registro como "llm_agent" si no hubo una respuesta real de un modelo.
17. No añadas archivos, dependencias, proveedores ni skills fuera del alcance del ticket.
18. Antes de dar por terminada una fase, ejecuta la SUITE COMPLETA (no solo las pruebas nuevas) y
    pega el conteo de pasadas y falladas. Si hay fallos, explica cada uno.
19. Si cambias autenticación, verifica que el frontend sigue funcionando (compila y envía credenciales).
