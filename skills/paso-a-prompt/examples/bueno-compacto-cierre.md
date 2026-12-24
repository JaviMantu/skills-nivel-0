## 3 · Cerrar

Who: código comprueba, modelo entrega. Expected inputs: la carpeta `./salida/<nombre>/` y el veredicto de la revisión.
S: la pieza está hecha y revisada.
P: que no salga una pieza vieja o sin veredicto.
E: `python3 cierre.py ./salida/<nombre>` lee `veredicto.json` y sale con 0.
C: si sale con 1, cada línea dice qué falta y cómo arreglarlo.
