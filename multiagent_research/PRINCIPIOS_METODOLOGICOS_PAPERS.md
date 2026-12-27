# Principios aplicados de los seis artículos (solo resúmenes públicos de arXiv leídos como datos; textos completos NO leídos)
| Artículo | Resumen verificado | Aplicación |
|---|---|---|
|2605.27922 Harness-Bench|El rendimiento varía entre pares modelo-harness; reportar a nivel de configuración; fallos de alineación entre razonamiento y retroalimentación de herramientas|Todo resultado se atribuye a (qwen3.5:9b + Hermes + config), no al modelo solo; verificar contratos de salida|
|2606.07462 AARRI-Bench|Los agentes pasan por alto detalles sutiles; mejor configuración 68,3 %; más andamiaje no basta|No dar por buena la apariencia; casos con detalles finos|
|2608.04003 PAST-Bench|Memoria: mejora desigual; importa el camino guardar/recuperar/actualizar; sustituir estado obsoleto|HMA-13 diferido; comparar con/sin memoria|
|2605.03596 Workspace-Bench|Agentes lejos de ser fiables con dependencias de archivos (mejor ≈60 % vs humano 80,7 %)|No dar acceso a archivos reales; evaluar entregables|
|2512.08296 Scaling Agent Systems|+80,8 % en tareas descomponibles, -70 % en secuenciales; saturación de capacidad; sobrecarga con muchas herramientas; la verificación centralizada reduce la propagación de errores|Grupo E (flujo Python sin Hermes); problemas descomponibles vs secuenciales; verificación determinista central; techo del Grupo A|
|2607.28802 Model or Harness?|Localizar el fallo en la interacción y el lado responsable (modelo/harness/entorno/evaluador)|Atribución obligatoria por componente en todo fallo|
