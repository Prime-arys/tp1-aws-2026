import json
import boto3
import uuid
import datetime
from botocore.exceptions import ClientError
from extension import table, s3_client, dynamodb, BUCKET_NAME, TABLE_NAME
from utils import log_json, build_response


def get_all_events():
    # Scan est acceptable pour ce TP, mais attention sur grosses tables [cite: 43]
    response = table.scan()
    res = {
        "events": response.get("Items", [])
    }
    return build_response(200, res)


def create_event(body: dict):
    # Validation basique [cite: 60]
    if not body or "title" not in body or "date" not in body:
        print("Invalid payload received:", body)
        return build_response(
            400, {"message": "Invalid payload: title and date are required"}
        )

    event_id = str(uuid.uuid7())
    timestamp = datetime.datetime.now().isoformat()

    item = {
        "eventId": event_id,
        "title": body["title"],
        "date": body["date"],
        "description": body.get("description", ""),
        "location": body.get("location", ""),
        "createdAt": timestamp,
    }

    table.put_item(Item=item)
    return build_response(201, item)


def generate_upload_url(event_id):
    # Génération URL présignée S3 [cite: 89]
    # L'image sera nommée par l'ID de l'event pour éviter les conflits
    object_key = f"{event_id}.jpg"

    try:
        url = s3_client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": object_key,
                "ContentType": "image/jpeg",  # On force le type pour la sécu
            },
            ExpiresIn=300,  # 5 minutes [cite: 89]
        )

        # (Optionnel) Mettre à jour l'event pour dire qu'il a une image
        table.update_item(
            Key={"eventId": event_id},
            UpdateExpression="set imageKey = :k",
            ExpressionAttributeValues={":k": object_key},
            ReturnValues="UPDATED_NEW",
        )

        return build_response(200, {"uploadUrl": url, "key": object_key})
    except ClientError as e:
        return build_response(500, {"error": str(e)})


def lambda_handler(event, context):
    """
    Point d'entrée principal. Agit comme un routeur.
    """
    try:
        http_context = event.get("requestContext", {}).get("http", {})
        method = http_context.get("method")
        path = event.get("rawPath")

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

        elif method == "POST" and path == "/events":
            response = create_event(body)

        # Route spéciale: /events/{id}/upload-url
        # On détecte le pattern via split (méthode naïve mais fonctionnelle sans framework)
        elif method == "POST" and path.endswith("/upload-url"):
            # Extraction de l'ID depuis /events/123/upload-url
            path_parts = path.split("/")
            # path_parts = ['', 'events', '123', 'upload-url']
            if len(path_parts) >= 4:
                event_id = path_parts[2]
                response = generate_upload_url(event_id)
            else:
                response = build_response(400, {"message": "Invalid path for upload"})

        elif method == "DELETE" and path.startswith("/events"):
            path_parts = path.split("/")
            # path_parts = ['', 'events', '{id}']
            if len(path_parts) == 3:
                event_id = path_parts[2]
                # Suppression de l'item dans DynamoDB et de l'image dans S3 si elle existe
                try:
                    # Récupérer l'item pour obtenir la clé de l'image
                    res = table.get_item(Key={"eventId": event_id})
                    item = res.get("Item", {})
                    image_key = item.get("imageKey")

                    if image_key:
                        s3_client.delete_object(Bucket=BUCKET_NAME, Key=image_key)
                except ClientError as e:
                    # Log mais on continue la suppression de l'item
                    log_json(context, event, 500, error=e)

                table.delete_item(Key={"eventId": event_id})
                response = build_response(204, {})  # No Content

            else:
                response = build_response(400, {"message": "Invalid path for deletion"})
                

        else:
            response = build_response(
                404,
                {
                    "message": "Route not found",
                    "availableRoutes": [
                        {"method": "GET", "path": "/events"},
                        {"method": "POST", "path": "/events", "body": {"title": "string", "date": "string", "description": "string (optional)", "location": "string (optional)"}},
                        {"method": "POST", "path": "/events/{id}/upload-url", "body": "none"},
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
