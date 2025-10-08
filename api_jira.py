import argparse
import os
from atlassian import Jira
from requests import HTTPError

# --- Credenciales y Conexión ---
# ¡ADVERTENCIA! No guardes credenciales en el código. Usa variables de entorno.
# 1. Configura la variable de entorno JIRA_API_TOKEN con tu token.
#    En Windows: set JIRA_API_TOKEN="TU_TOKEN_AQUI"
#    En Linux/macOS: export JIRA_API_TOKEN="TU_TOKEN_AQUI"
# 2. ¡REVOCA EL TOKEN ANTERIOR QUE ESTABA EN EL CÓDIGO!
JIRA_URL = "https://pueteam.atlassian.net/"
JIRA_USERNAME = "jorge.serrano@puedata.com"
JIRA_API_TOKEN = os.environ.get("JIRA_API_TOKEN")

# ===============================================
# --- Lógica de los Handlers ---
# ===============================================

def handle_issue_create(jira, args):
    """Crea un ticket en Jira con campos dinámicos."""
    print(f"Creando incidencia en el proyecto {args.project_key}...")

    # Campos obligatorios
    fields = {
        "project": {"key": args.project_key},
        "summary": args.summary,
        "issuetype": {"name": args.type},
    }

    # Campos opcionales
    if args.description:
        fields["description"] = args.description
    if args.assignee:
        # En Jira Cloud se usa accountId, pero la librería parece manejar el nombre.
        # Si esto falla, podríamos necesitar buscar el ID del usuario primero.
        fields["assignee"] = {"name": args.assignee}
    if args.parent:
        fields["parent"] = {"key": args.parent}

    try:
        issue = jira.issue_create(fields=fields)
        print(f"¡Éxito! Se ha creado la incidencia {issue['key']}: {args.summary}")
    except HTTPError as e:
        print(f"!! Error creando la incidencia. Razón: {e.response.text}")

def handle_issue_get(jira, args):
    """Obtiene los detalles de un ticket."""
    # ... (código sin cambios)

def handle_issue_search(jira, args):
    """Busca tickets usando JQL y muestra los resultados."""
    print(f"Buscando tickets con JQL: {args.jql}")
    try:
        issues = jira.jql(args.jql)
        issue_list = issues.get('issues', [])
        
        if not issue_list:
            print("No se encontraron tickets para la JQL proporcionada.")
            return

        print(f"Se encontraron {len(issue_list)} tickets:")
        for issue in issue_list:
            key = issue['key']
            summary = issue['fields']['summary']
            status = issue['fields']['status']['name']
            issue_type = issue['fields']['issuetype']['name']
            print(f"- {key}: [{issue_type}] {summary} [{status}]")
            
    except HTTPError as e:
        print(f"Error al buscar en Jira. Razón: {e.response.text}")


def handle_issue_comment(jira, args):
    """Añade un comentario a un ticket."""
    # ... (código sin cambios)

def handle_issue_assign(jira, args):
    """Asigna un ticket a un usuario."""
    # ... (código sin cambios)

def handle_issue_transition(jira, args):
    """Cambia el estado de un ticket."""
    # ... (código sin cambios)

def handle_bulk_transition(jira, args):
    """Realiza una transición de estado en lote para tickets que coinciden con una JQL."""
    print(f"Buscando tickets con JQL: {args.jql}")
    issues = jira.jql(args.jql)
    issue_list = issues.get('issues', [])
    
    if not issue_list:
        print("No se encontraron tickets para la JQL proporcionada.")
        return

    print(f"Se encontraron {len(issue_list)} tickets. Procediendo a cambiar su estado a '{args.status}'...")
    
    success_count = 0
    error_count = 0

    for issue in issue_list:
        issue_key = issue['key']
        try:
            jira.issue_transition(issue_key, args.status)
            print(f"- Éxito: El ticket {issue_key} se ha movido a '{args.status}'.")
            success_count += 1
        except HTTPError as e:
            print(f"- Error: No se pudo mover el ticket {issue_key}. Razón: {e.response.text}")
            error_count += 1
    
    print(f"\nOperación completada. {success_count} tickets actualizados, {error_count} errores.")

# ===============================================
# --- Definición de la Interfaz de Comandos ---
# ===============================================

def main():
    if not JIRA_API_TOKEN:
        print("Error: La variable de entorno JIRA_API_TOKEN no está configurada.")
        print("Por favor, configúrala antes de ejecutar el script.")
        return

    parser = argparse.ArgumentParser(description="Una herramienta de línea de comandos para interactuar con Jira.")
    subparsers = parser.add_subparsers(dest='command', required=True, help='Comando principal a ejecutar')

    # --- Comando: issue ---
    issue_parser = subparsers.add_parser('issue', help='Gestionar incidencias (tickets)')
    issue_subparsers = issue_parser.add_subparsers(dest='action', required=True)

    # Subcomando: issue create
    p_create = issue_subparsers.add_parser('create', help='Crea una nueva incidencia con detalles específicos.')
    p_create.add_argument('--project-key', required=True, help='La clave del proyecto (ej: DEV).')
    p_create.add_argument('--summary', required=True, help='El título o resumen de la incidencia.')
    p_create.add_argument('--description', help='La descripción detallada de la incidencia.')
    p_create.add_argument('--assignee', help='El nombre de usuario del responsable.')
    p_create.add_argument('--parent', help='La clave de la incidencia padre (para Tareas o Sub-tareas).')
    p_create.add_argument('--type', default='Tarea', help='El tipo de incidencia (ej: Tarea, Subtarea, Bug). Por defecto: "Tarea".')
    p_create.set_defaults(func=handle_issue_create)

    # Subcomando: issue search
    p_search = issue_subparsers.add_parser('search', help='Busca incidencias usando una JQL')
    p_search.add_argument('--jql', required=True, help='La consulta JQL para encontrar los tickets')
    p_search.set_defaults(func=handle_issue_search)

    # Subcomando: issue bulk-transition
    p_bulk = issue_subparsers.add_parser('bulk-transition', help='Cambiar el estado de múltiples tickets usando una JQL')
    p_bulk.add_argument('--jql', required=True, help='La consulta JQL para encontrar los tickets')
    p_bulk.add_argument('--status', required=True, help='El nombre del estado de destino')
    p_bulk.set_defaults(func=handle_bulk_transition)


    # --- Ejecución ---
    args = parser.parse_args()
    
    try:
        jira = Jira(url=JIRA_URL, username=JIRA_USERNAME, password=JIRA_API_TOKEN, cloud=True)
        args.func(jira, args)
    except HTTPError as e:
        print(f"\nError de Jira: {e.response.status_code}")
        print("Respuesta del servidor:", e.response.text)
    except Exception as e:
        print(f"\nOcurrió un error inesperado: {e}")

if __name__ == "__main__":
    main()