"""
=============================================================================
  DEMOSTRACIÓN DE LA LEY DE AMDAHL
  Materia: Programación Concurrente
  Tema: 1.5 The harsh realities of parallelization
  Libro: The Art of Multiprocessor Programming (Herlihy & Shavit)
=============================================================================

  ¿QUÉ ES LA LEY DE AMDAHL?
  --------------------------
  Nos dice cuánto podemos acelerar un programa al usar múltiples procesadores.

  Fórmula:
                        1
    Speedup = ─────────────────────
               S + (1 - S) / n

  Donde:
    S = fracción SERIAL del programa (la parte que NO se puede paralelizar)
    n = número de procesadores (hilos/workers)

  Ejemplo: si el 25% de tu programa es serial (S=0.25),
  incluso con infinitos procesadores, el speedup máximo es 1/0.25 = 4x

  OBJETIVO DE ESTA DEMO:
  ----------------------
  1. Ejecutar un algoritmo con parte serial y parte paralela
  2. Medir el speedup REAL vs el speedup TEÓRICO de Amdahl
  3. Observar que los resultados reales son PEORES que los teóricos
  4. Explicar POR QUÉ no coinciden
"""

import multiprocessing
import time
import math
import os

# =============================================================================
# CONFIGURACIÓN DEL EXPERIMENTO
# =============================================================================

# Tamaño del trabajo total (cuántos números vamos a procesar)
TAMANO_TRABAJO = 5_000_000

# Fracción serial: qué porcentaje del trabajo NO se puede paralelizar
# Prueba cambiando este valor: 0.1 (10%), 0.25 (25%), 0.5 (50%)
FRACCION_SERIAL = 0.25

# Número de workers (hilos) a probar
NUM_CORES = os.cpu_count()
LISTA_WORKERS = [1, 2, 4, 8, min(16, NUM_CORES)]

# Cuántas veces repetir cada medición para promediar
REPETICIONES = 3


# =============================================================================
# FUNCIÓN DE TRABAJO PESADO (CPU-bound)
# =============================================================================
# Esta función simula trabajo computacional intensivo.
# Calcula la suma de senos de cada número en el rango dado.
# Es perfecta para paralelizar porque cada cálculo es independiente.

def trabajo_pesado(rango_args):
    """Recibe (inicio, fin) y calcula la suma de sin(i) para i en [inicio, fin)"""
    inicio, fin = rango_args
    resultado = 0.0
    for i in range(inicio, fin):
        # Operación costosa: calcular el seno de cada número
        resultado += math.sin(i)
    return resultado


# =============================================================================
# PARTE SERIAL (NO paralelizable)
# =============================================================================
# En un programa real, la parte serial puede ser:
# - Leer datos del disco
# - Preparar estructuras de datos
# - Combinar resultados finales
# - Cualquier cosa que dependa del paso anterior

def trabajo_serial(n):
    """Simula la parte serial del programa: procesamiento secuencial."""
    resultado = 0.0
    for i in range(n):
        resultado += math.cos(i)  # Trabajo que no se puede dividir
    return resultado


# =============================================================================
# FUNCIÓN PRINCIPAL: ejecuta el experimento con N workers
# =============================================================================

def ejecutar_experimento(num_workers):
    """
    Ejecuta el programa completo con `num_workers` procesos paralelos.
    Retorna el tiempo total de ejecución.
    """
    # --- Calcular tamaños ---
    tamano_serial = int(TAMANO_TRABAJO * FRACCION_SERIAL)
    tamano_paralelo = TAMANO_TRABAJO - tamano_serial

    # =============================================
    # PASO 1: Parte SERIAL (siempre con 1 solo proceso)
    # =============================================
    inicio = time.perf_counter()
    resultado_serial = trabajo_serial(tamano_serial)
    tiempo_serial = time.perf_counter() - inicio

    # =============================================
    # PASO 2: Parte PARALELA (dividida entre N workers)
    # =============================================
    # Dividir el trabajo en chunks iguales para cada worker
    chunk_size = tamano_paralelo // num_workers
    rangos = []
    for i in range(num_workers):
        r_inicio = i * chunk_size
        r_fin = (i + 1) * chunk_size if i < num_workers - 1 else tamano_paralelo
        rangos.append((r_inicio, r_fin))

    inicio = time.perf_counter()
    if num_workers == 1:
        # Con 1 worker, no tiene sentido crear un pool
        resultados = [trabajo_pesado(rangos[0])]
    else:
        # Crear un pool de procesos y distribuir el trabajo
        with multiprocessing.Pool(processes=num_workers) as pool:
            resultados = pool.map(trabajo_pesado, rangos)
    tiempo_paralelo = time.perf_counter() - inicio

    # =============================================
    # PASO 3: Combinar resultados (serial)
    # =============================================
    resultado_total = resultado_serial + sum(resultados)

    tiempo_total = tiempo_serial + tiempo_paralelo
    return tiempo_total


# =============================================================================
# CÁLCULO DEL SPEEDUP TEÓRICO (Ley de Amdahl)
# =============================================================================

def speedup_amdahl(fraccion_serial, num_procesadores):
    """
    Aplica la fórmula de Amdahl:
    Speedup = 1 / (S + (1-S)/n)
    """
    return 1.0 / (fraccion_serial + (1.0 - fraccion_serial) / num_procesadores)


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("   DEMOSTRACIÓN DE LA LEY DE AMDAHL")
    print("   The harsh realities of parallelization")
    print("=" * 70)
    print()
    print(f"  Configuración:")
    print(f"    Tamaño del trabajo:  {TAMANO_TRABAJO:,} operaciones")
    print(f"    Fracción serial (S): {FRACCION_SERIAL:.0%}")
    print(f"    Fracción paralela:   {1 - FRACCION_SERIAL:.0%}")
    print(f"    Cores disponibles:   {NUM_CORES}")
    print(f"    Repeticiones:        {REPETICIONES}")
    print()
    print(f"  Speedup máximo teórico (n→∞): "
          f"{1/FRACCION_SERIAL:.2f}x")
    print()

    # --- Medir tiempo base (1 worker) ---
    print("  Midiendo tiempo base (1 worker)...", flush=True)
    tiempos_base = []
    for _ in range(REPETICIONES):
        t = ejecutar_experimento(1)
        tiempos_base.append(t)
    tiempo_base = sum(tiempos_base) / len(tiempos_base)
    print(f"  Tiempo base: {tiempo_base:.3f}s")
    print()

    # --- Tabla de resultados ---
    print("─" * 70)
    print(f"  {'Workers':<10} {'T. Real':<12} {'Speedup':<12} "
          f"{'Amdahl':<12} {'Eficiencia':<12}")
    print(f"  {'(n)':<10} {'(seg)':<12} {'Real':<12} "
          f"{'Teórico':<12} {'Real/Teór.':<12}")
    print("─" * 70)

    resultados_tabla = []

    for n in LISTA_WORKERS:
        # Medir varias veces y promediar
        tiempos = []
        for _ in range(REPETICIONES):
            t = ejecutar_experimento(n)
            tiempos.append(t)
        tiempo_promedio = sum(tiempos) / len(tiempos)

        # Calcular speedups
        speedup_real = tiempo_base / tiempo_promedio
        speedup_teorico = speedup_amdahl(FRACCION_SERIAL, n)
        eficiencia = (speedup_real / speedup_teorico) * 100

        resultados_tabla.append((n, tiempo_promedio, speedup_real,
                                  speedup_teorico, eficiencia))

        print(f"  {n:<10} {tiempo_promedio:<12.3f} {speedup_real:<12.2f} "
              f"{speedup_teorico:<12.2f} {eficiencia:<11.1f}%")

    print("─" * 70)
    print()

    # --- Gráfica de texto (ASCII) ---
    print("  COMPARACIÓN VISUAL: Speedup Real vs Teórico")
    print("  " + "─" * 50)
    max_speedup = max(r[3] for r in resultados_tabla)

    for n, _, sp_real, sp_teorico, _ in resultados_tabla:
        bar_len = 40
        bar_real = int((sp_real / max_speedup) * bar_len)
        bar_teorico = int((sp_teorico / max_speedup) * bar_len)

        print(f"  n={n:<3} Teórico: {'█' * bar_teorico} {sp_teorico:.2f}x")
        print(f"        Real:    {'▓' * bar_real} {sp_real:.2f}x")
        print()

    # --- Conclusiones ---
    print("=" * 70)
    print("  CONCLUSIONES: ¿Por qué el speedup real < speedup teórico?")
    print("=" * 70)
    print("""
  1. OVERHEAD DE CREACIÓN DE PROCESOS
     Crear y destruir procesos toma tiempo. Amdahl asume que esto
     es instantáneo, pero en la realidad no lo es.

  2. OVERHEAD DE COMUNICACIÓN
     Enviar datos a cada proceso y recoger resultados tiene un costo
     (serialización/deserialización de datos).

  3. CONTENCIÓN DE MEMORIA Y CACHÉ
     Múltiples procesos compiten por la memoria caché del CPU
     (cache thrashing), lo que reduce el rendimiento.

  4. SCHEDULING DEL SISTEMA OPERATIVO
     El OS debe planificar los procesos en los cores disponibles.
     Esto introduce latencia y no siempre es óptimo.

  5. LA FRACCIÓN SERIAL REAL ES MAYOR
     Amdahl asume que conocemos la fracción serial exacta, pero
     en la práctica hay partes seriales ocultas (sincronización,
     acceso a memoria compartida, recolección de resultados).

  6. LEY DE AMDAHL = LÍMITE SUPERIOR TEÓRICO
     La ley nos da el MEJOR caso posible. La realidad siempre
     será peor debido a estos factores.
""")
    print("=" * 70)
    print(f"  Moraleja: Con S={FRACCION_SERIAL:.0%} serial, el máximo teórico es "
          f"{1/FRACCION_SERIAL:.1f}x.")
    print(f"  Sin importar cuántos procesadores uses, NUNCA superarás ese límite.")
    print(f"  Y en la práctica, ni siquiera lo alcanzarás.")
    print("=" * 70)
