import json
from botocore.exceptions import ClientError
from extension import table, s3_client, BUCKET_NAME

def log_json(context, event, status_code, error=None):
    """Génère un log structuré JSON comme demandé [cite: 66]"""
    log_entry = {
        "requestId": context.aws_request_id,
        "route": event.get('rawPath', 'unknown'),
        "method": event.get('requestContext', {}).get('http', {}).get('method', 'unknown'),
        "statusCode": status_code,
    }
    if error:
        log_entry["error"] = str(error)
    
    # On imprime le JSON (CloudWatch le captera)
    print(json.dumps(log_entry))

def log_debug(msg: str):
    """Log simple pour debug"""
    log_entry = {
        "message": msg
    }
    print(json.dumps(log_entry))


def build_response(status_code, body):
    """Helper pour formater la réponse API Gateway"""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body)
    }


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



def generate_download_url(event_id):
    # Génération URL présignée S3 pour le téléchargement
    object_key = f"{event_id}.jpg"

    try:
        url = s3_client.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": object_key,
            },
            ExpiresIn=300,  # 5 minutes
        )
        return build_response(200, {"downloadUrl": url})
    except ClientError as e:
        return build_response(500, {"error": str(e)})