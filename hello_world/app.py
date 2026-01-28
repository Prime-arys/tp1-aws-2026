import json
from utils import log_json, build_response, generate_upload_url, generate_download_url
from crud import get_all_events, get_event, create_event, update_event, delete_event



def lambda_handler(event, context):
    """
    Point d'entrée principal. Agit comme un routeur.
    """
    try:
        http_context = event.get("requestContext", {}).get("http", {})
        method = http_context.get("method")
        path: str = event.get("rawPath")

        path_parts = path.split("/")

        # Parsing du body si présent
        body = {}
        if event.get("body"):
            try:
                body = json.loads(event.get("body"))
            except json.JSONDecodeError:
                print("Invalid JSON body:", event.get("body"))
                pass  # Body invalide ou vide

        response = None

        # --- Routeur ---
        if method == "GET" and path == "/events":
            response = get_all_events()

        elif method == "GET" and path.startswith("/events"):
            # path_parts = ['', 'events', '{id}']
            if len(path_parts) == 3:
                event_id = path_parts[2]
                response = get_event(event_id)
            elif len(path_parts) == 4 and path_parts[3] == "download-url":
                event_id = path_parts[2]
                response = generate_download_url(event_id)
            else:
                response = build_response(400, {"message": "Invalid path for get event"})

        elif method == "POST" and path == "/events":
            response = create_event(body)
        
        elif method == "PUT" and path.startswith("/events"):
            # path_parts = ['', 'events', '{id}']
            if len(path_parts) == 3:
                event_id = path_parts[2]
                response = update_event(event_id, body)
            else:
                response = build_response(400, {"message": "Invalid path for update"})

        # Route spéciale: /events/{id}/upload-url
        # On détecte le pattern via split (méthode naïve mais fonctionnelle sans framework)
        elif method == "POST" and path.endswith("/upload-url"):
            # Extraction de l'ID depuis /events/123/upload-url
            # path_parts = ['', 'events', '123', 'upload-url']
            if len(path_parts) >= 4:
                event_id = path_parts[2]
                response = generate_upload_url(event_id)
            else:
                response = build_response(400, {"message": "Invalid path for upload"})

        elif method == "DELETE" and path.startswith("/events"):
            # path_parts = ['', 'events', '{id}']
            if len(path_parts) == 3:
                event_id = path_parts[2]
                response = delete_event(event_id)

            else:
                response = build_response(400, {"message": "Invalid path for deletion"})
                

        else:
            response = build_response(
                404,
                {
                    "message": "Route not found",
                    "availableRoutes": [
                        {"method": "GET", "path": "/events"},
                        {"method": "GET", "path": "/events/{id}"},
                        {"method": "GET", "path": "/events/{id}/download-url"},
                        {"method": "POST", "path": "/events", "body": {"title": "string", "date": "string", "description": "string (optional)", "location": "string (optional)"}},
                        {"method": "POST", "path": "/events/{id}/upload-url", "body": "none"},
                        {"method": "PUT", "path": "/events/{id}", "body": {"title": "string (optional)", "date": "string (optional)", "description": "string (optional)", "location": "string (optional)"}},
                        {"method": "DELETE", "path": "/events/{id}"},
                    ],
                },
            )

        # Logging final
        log_json(context, event, response["statusCode"])
        return response

    except Exception as e:
        # Catch-all pour éviter le crash total
        log_json(context, event, 500, error=e)
        return build_response(500, {"message": "Internal Server Error"})
