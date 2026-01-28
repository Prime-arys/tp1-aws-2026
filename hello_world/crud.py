import uuid
import datetime
from botocore.exceptions import ClientError
from extension import table, s3_client, BUCKET_NAME
from utils import build_response, log_debug





def get_all_events():
    # Scan est acceptable pour ce TP, mais attention sur grosses tables [cite: 43]
    response = table.scan()
    res = {
        "events": response.get("Items", [])
    }
    return build_response(200, res)


def get_event(event_id):
    try:
        response = table.get_item(Key={"eventId": event_id})
        item = response.get("Item")
        if not item:
            return build_response(404, {"message": "Event not found"})
        return build_response(200, item)
    except ClientError as e:
        return build_response(500, {"error": str(e)})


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

def update_event(event_id, body: dict):
    # Validation basique [cite: 60]
    if not body:
        print("Invalid payload received for update:", body)
        return build_response(
            400, {"message": "Invalid payload: at least one field is required for update"}
        )

    # Verification de l'existence de l'event
    try:
        response = table.get_item(Key={"eventId": event_id})
        item = response.get("Item")
        if not item:
            return build_response(404, {"message": "Event not found"})
    except ClientError as e:
        return build_response(500, {"error": str(e)})
    
    # Construction de l'expression de mise à jour
    update_expression = "set "
    expression_attribute_values = {}
    first = True

    # empecher la mise à jour de l'ID, de la date de création ou de la clé d'image
    body.pop("eventId", None)
    body.pop("createdAt", None)
    body.pop("imageKey", None)

    for key, value in body.items():
        if not first:
            update_expression += ", "
        update_expression += f"{key} = :{key}"
        expression_attribute_values[f":{key}"] = value
        first = False

    try:
        response = table.update_item(
            Key={"eventId": event_id},
            UpdateExpression=update_expression,
            ExpressionAttributeValues=expression_attribute_values,
            ReturnValues="ALL_NEW",
        )
        updated_item = response.get("Attributes", {})
        return build_response(200, updated_item)
    except ClientError as e:
        return build_response(500, {"error": str(e)})

def delete_event(event_id):
    # Suppression de l'item dans DynamoDB et de l'image dans S3 si elle existe
    try:
        # Récupérer l'item pour obtenir la clé de l'image
        res = table.get_item(Key={"eventId": event_id})
        item = res.get("Item", {})
        if not item:
            return build_response(404, {"message": "Event not found"})
        image_key = item.get("imageKey")
        if image_key:
            s3_client.delete_object(Bucket=BUCKET_NAME, Key=image_key)
    except ClientError as e:
        log_debug(f"Error deleting image from S3: {e}")
        pass  # On ignore les erreurs de suppression d'image
    table.delete_item(Key={"eventId": event_id})
    return build_response(204, {})  # No Content
