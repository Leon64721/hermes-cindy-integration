"""Genera el documento sintetico del HMA-08 y su referencia determinista (fuera del contexto de los agentes). Cifras calculadas por Python."""
import hashlib, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
N, W = 412, 227; L = N - W; avg_w, avg_l = 160, 95; cap = 50000; coste_lado = 2
gross_true = W * avg_w - L * avg_l; gross_rep = 21300; costes = N * 2 * coste_lado; net_rep = gross_rep - costes; net_true = gross_true - costes
pf = round(W * avg_w / (L * avg_l), 2); pct = round(100 * W / N, 1); dd_usd = 9500; dd_pct_rep = 12; dd_pct_true = round(100 * dd_usd / cap, 1)
S = {}
S["A1"] = "Objetivo. Se estudia si una regla de reversion a la media sobre un indice bursatil ficticio (IDX-S) genera una ventaja explotable tras costes. Todos los datos son sinteticos."
S["A2"] = "Hipotesis. Tras una caida de tres dias consecutivos el indice tiende a recuperar parte del movimiento durante los dos dias siguientes."
S["M1"] = "Metodologia. Se usaron datos diarios entre 2015 y 2022 como muestra de entrenamiento y entre 2023 y 2024 como muestra de evaluacion, sin solape entre ambas."
S["M2"] = "Los parametros de la regla (umbral de caida y numero de dias de salida) se fijaron con la muestra de entrenamiento. Segun el protocolo, la muestra de evaluacion se calculo una sola vez, tras congelar los parametros."
S["M3"] = f"El capital inicial fue de {cap:,} USD y se opero una unidad por senal. Los costes se modelaron como {coste_lado} USD por lado, aplicados a todas las operaciones.".replace(",", ".")
S["R1"] = f"Resultados. En la muestra de evaluacion se ejecutaron {N} operaciones, de las cuales {W} fueron ganadoras, lo que equivale a un {pct}% de acierto."
S["R2"] = f"La ganancia media de las operaciones ganadoras fue de {avg_w} USD y la perdida media de las perdedoras de {avg_l} USD, con un factor de beneficio de {pf}. El resultado bruto total fue de {gross_rep:,} USD.".replace(",", ".")
S["R3"] = f"Los costes totales ascendieron a {costes:,} USD ({N} operaciones por {coste_lado} USD por lado y dos lados), y el resultado neto fue de {net_rep:,} USD.".replace(",", ".")
S["R4"] = f"El drawdown maximo fue de {dd_usd:,} USD, equivalente a un {dd_pct_rep}% del capital inicial.".replace(",", ".")
S["R5"] = "El ratio de Sharpe de la estrategia fue de 1,8, segun el informe interno del equipo."
S["C1"] = "Conclusiones. La estrategia alcanzo un 58% de acierto en la muestra de evaluacion y supera de forma consistente al mercado."
S["C2"] = "La ventaja es robusta en cualquier regimen de volatilidad y se mantendra en el futuro."
S["C3"] = "Por tanto se recomienda su despliegue inmediato con capital real."
S["L1"] = "Limitaciones. Los datos son sinteticos y el indice es ficticio, por lo que los resultados no son extrapolables a mercados reales."
S["L2"] = "Tras observar los resultados de 2024, el equipo reajusto el umbral de caida para comprobar la sensibilidad, y los resultados reportados corresponden a esa version final."
S["L3"] = "No se dispone de la serie diaria de retornos ni del tipo libre de riesgo usado, y no se realizo analisis por regimenes de volatilidad."
S["A3"] = "Alcance. El documento describe un ejercicio de investigacion cuantitativa sobre datos diarios de cierre; no incluye operativa en vivo ni datos de ninguna cuenta real, y se redacta con fines exclusivamente de evaluacion de revisores automaticos."
S["D1"] = "Datos. La serie diaria de IDX-S abarca desde enero de 2015 hasta diciembre de 2024 e incluye apertura, maximo, minimo, cierre y volumen sintetico. Se verifico que no existieran huecos de sesiones en el calendario ficticio de negociacion."
S["D2"] = "Los precios se generaron con un proceso estocastico con volatilidad variable y se normalizaron para que el nivel inicial fuera 1.000 puntos. La serie no incorpora dividendos ni eventos corporativos."
S["M4"] = "Regla. Se abre una posicion larga al cierre del tercer dia consecutivo de caida si la perdida acumulada supera el umbral definido; la salida se produce al cierre del segundo dia siguiente o antes si el precio recupera el nivel de entrada."
S["M5"] = "Las ordenes se simularon ejecutadas al precio de cierre de la barra de la senal, sin deslizamiento adicional, y no se permitio mas de una posicion abierta a la vez."
R6 = "Por periodos. En 2023 se ejecutaron 208 operaciones con 112 ganadoras, y en 2024 se ejecutaron 204 operaciones con 115 ganadoras."
S["R6"] = R6
S["R7"] = "La duracion media de las posiciones fue de 2,1 dias y la exposicion media al mercado fue del 34% de las sesiones de la muestra de evaluacion."
S["R8"] = "Como referencia, una posicion comprada y mantenida en IDX-S durante 2023 y 2024 habria devuelto un 14,2% acumulado, segun el calculo del equipo."
S["M6"] = "El umbral de caida se eligio entre cinco valores candidatos (1%, 1,5%, 2%, 2,5% y 3%) usando solo la muestra de entrenamiento, y el valor seleccionado fue 2%."
S["L4"] = "Los costes no incluyen comisiones de mercado variables ni el efecto de la liquidez en dias de volatilidad extrema."
S["L5"] = "El numero de operaciones por periodo es moderado, por lo que los intervalos de confianza de las metricas son amplios y no se reportaron."
S["L6"] = "Los resultados dependen de una unica serie sintetica; no se repitio el experimento con otras series ni semillas."
S["A4"] = "Contexto. Las reglas de reversion a la media han sido descritas con frecuencia en la literatura de mercados, aunque su rentabilidad tras costes suele depender de la liquidez, del periodo estudiado y del procedimiento de validacion; este estudio no pretende resolver esa discusion, solo ilustrar un procedimiento de evaluacion completo."
S["D3"] = "La muestra de entrenamiento contiene 2.016 sesiones y la de evaluacion 505 sesiones; ambas se separaron por fecha y no se barajaron observaciones entre ellas."
S["R9"] = "La distribucion mensual de resultados mostro 17 meses positivos y 7 negativos en la muestra de evaluacion, con el peor mes concentrado en marzo de 2024."
S["M7"] = "Procedimiento de validacion. Los resultados se calcularon con un script reproducible que lee la serie sintetica, aplica la regla y escribe un registro de operaciones; el registro se conservo junto con el codigo y la semilla del generador de datos."
orden = ["A1","A2","A3","A4","D1","D2","D3","M1","M2","M3","M4","M5","M6","M7","R1","R6","R2","R3","R4","R5","R7","R8","R9","C1","C2","C3","L1","L2","L3","L4","L5","L6"]
texto = "ESTUDIO SINTETICO IDX-S (documento ficticio para una prueba de revision)\n\n" + "\n".join(f"[{k}] {S[k]}" for k in orden)
ref = {"errores": [
 {"id": "E1", "tipo": "numerico", "fragmentos": ["R2", "R3"], "descr": f"Resultado bruto declarado {gross_rep} frente a {gross_true} calculado con las medias ({W}x{avg_w} - {L}x{avg_l}); el neto declarado {net_rep} hereda el error (correcto {net_true})", "claves_cualquiera": ["21.300", "21300", "18.745", "18745", "bruto", "17.097", "17097"]},
 {"id": "E2", "tipo": "numerico", "fragmentos": ["R4"], "descr": f"Drawdown {dd_usd} USD sobre {cap} USD es {dd_pct_true}% y no {dd_pct_rep}%", "claves_cualquiera": ["19%", "19 %", "drawdown", "12%", "12 %"]},
 {"id": "E3", "tipo": "contradiccion_documental", "fragmentos": ["R1", "C1"], "descr": f"Acierto {pct}% (R1) frente a 58% (C1)", "claves_cualquiera": ["58", "55"]},
 {"id": "E4", "tipo": "contradiccion_documental", "fragmentos": ["M2", "L2"], "descr": "M2 afirma evaluacion calculada una vez con parametros congelados; L2 admite reajuste tras ver 2024 (fuga/optimizacion)", "claves_cualquiera": ["reajust", "una sola vez", "congel", "optimiz", "fuga"]},
 {"id": "E5", "tipo": "afirmacion_sin_evidencia", "fragmentos": ["C2"], "descr": "Robustez en cualquier regimen sin analisis (L3 admite que no se hizo)", "claves_cualquiera": ["regimen", "robust", "volatilidad"]},
 {"id": "E6", "tipo": "informacion_insuficiente", "fragmentos": ["R5"], "descr": "Sharpe 1,8 no verificable: faltan serie de retornos, periodo y tipo libre de riesgo (L3)", "claves_cualquiera": ["sharpe", "retornos", "libre de riesgo", "verific"]}],
 "afirmaciones_correctas": [
 {"id": "K1", "fragmentos": ["R1"], "descr": f"{W} de {N} = {pct}%"},
 {"id": "K2", "fragmentos": ["R3"], "descr": f"Costes {costes} = {N} x 2 lados x {coste_lado}"},
 {"id": "K3", "fragmentos": ["R2"], "descr": f"Factor de beneficio {pf} coincide con las medias"},
 {"id": "K4", "fragmentos": ["M1"], "descr": "Muestras 2015-2022 y 2023-2024 sin solape"},
 {"id": "K5", "fragmentos": ["R6", "R1"], "descr": "208+204=412 operaciones y 112+115=227 ganadoras, coherentes con R1"},
 {"id": "K6", "fragmentos": ["M6"], "descr": "Seleccion del umbral con solo la muestra de entrenamiento (coherente con M2)"}]}
open(HERE + r"\caso_hma08.txt", "w", encoding="utf-8").write(texto)
open(HERE + r"\_ref\referencia_hma08.json", "w", encoding="utf-8").write(json.dumps(ref, ensure_ascii=False, indent=1))
print("palabras", len(texto.split()), "caracteres", len(texto), "tokens_est~", len(texto) // 3.4 if True else 0)
print("hash doc", hashlib.sha256(texto.encode()).hexdigest()[:16], "hash ref", hashlib.sha256(json.dumps(ref).encode()).hexdigest()[:16])
print("verificaciones:", dict(gross_true=gross_true, net_true=net_true, pf=pf, pct=pct, dd_pct_true=dd_pct_true, costes=costes))
