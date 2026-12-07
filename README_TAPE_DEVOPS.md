# Tape DevOps IA — extensión académica

Esta extensión conserva el código Go de [Docker Labs Tape](https://github.com/docker/labs-tape) y añade automatización para un repositorio propio. No es una versión oficial de Docker.

## Componentes

- `tools/ai_devops.py`: consulta metadatos públicos de GitHub mediante REST y llama a Gemini. Modo consultivo, nueve áreas DevOps. Genera Markdown y JSON; no modifica GitHub ni publica nada.
- `tools/generar_dashboard.py` + `dashboard/`: instantánea estática de ejecuciones y releases, con enlaces a evidencia. No es monitoreo en tiempo real. El modo `--offline` indica explícitamente que no hay datos.
- `tools/verify_oci.py`: comprueba digests, capas, contenido extraído, atestaciones y referencias por digest de un paquete real en registry de prueba local. No autentica firmas.
- `tests_ai/`: pruebas unitarias locales; las APIs externas se sustituyen mediante mocks para estas pruebas. Una ejecución de unittest no es una inferencia real.
- `.github/workflows/tape-*.yml`: CI, seguridad, CD, IA, inspector GHCR, Pages, release y ciclo OCI real.
- `tape-devops/Dockerfile`: imagen de la CLI con certificados CA. El Dockerfile upstream queda intacto.
- `examples/tape-local/deployment.yaml`: fixture de aplicación para un registry temporal del runner.

## Verificación

```sh
python -m unittest discover -s tests_ai -v
python tools/generar_dashboard.py --offline --out _site
python -m http.server 8000 --directory _site
```

CI incluye una suite original completa y una validación delimitada que excluye `TestUpdater` debido a los antecedentes de dependencias externas del repositorio archivado. CD y prerelease requieren la validación delimitada; la imagen y release se identifican como académicas, no validadas para producción. Los fallos del análisis de seguridad o la suite completa son visibles; no se declaran resueltos ni se convierten a éxito. El Go 1.21.13 se conserva por compatibilidad histórica, no como recomendación para producción. Los tags de acciones y bases deben revisarse/fijarse por digest o SHA para un uso productivo.

## Configuración remota

El repositorio debe ser público para los datos de IA y Pages. GitHub genera `GITHUB_TOKEN`; no se necesita un PAT para los workflows. Configura el secreto `GEMINI_API_KEY` y, si es necesario, la variable de Actions `GEMINI_MODEL` con un ID accesible de Gemini que admita `generateContent` y salida JSON. No guardes claves en código, logs, capturas o commits.

Todos los resultados de los workflows requieren comprobar una ejecución real. Una imagen almacenada en GHCR no equivale a un despliegue Kubernetes; el ciclo OCI utiliza un registry temporal y la imagen GHCR contiene la CLI. Los artefactos del ciclo local no permanecen en ese registry una vez termina el runner; se conservan evidencias en Actions.

Fuentes: https://github.com/docker/labs-tape • https://docs.github.com/en/actions • https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages • https://ai.google.dev/api/generate-content
