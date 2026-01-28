import json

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