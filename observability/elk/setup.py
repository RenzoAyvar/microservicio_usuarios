import base64
import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = "http://elasticsearch:9200"
USERNAME = "elastic"
PASSWORD = os.environ["ELASTIC_PASSWORD"]
AUTHORIZATION = "Basic " + base64.b64encode(f"{USERNAME}:{PASSWORD}".encode()).decode()


def request(path: str, method: str, body: dict) -> None:
    payload = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=payload,
        method=method,
        headers={"Authorization": AUTHORIZATION, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as response:
        if response.status not in (200, 201):
            raise RuntimeError(f"Elasticsearch rechazó la configuración de {path} (HTTP {response.status})")


def main() -> None:
    for attempt in range(60):
        try:
            request(
                "/_security/user/kibana_system/_password",
                "PUT",
                {"password": os.environ["KIBANA_SYSTEM_PASSWORD"]},
            )
            break
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"No se pudo configurar kibana_system (HTTP {exc.code})") from None
        except urllib.error.URLError:
            if attempt == 59:
                raise RuntimeError("Elasticsearch no respondió durante la inicialización") from None
            time.sleep(2)

    request(
        "/_security/role/users-api-filebeat",
        "PUT",
        {
            "cluster": ["monitor"],
            "indices": [
                {
                    "names": ["users-api-*"],
                    "privileges": ["create_doc", "create_index", "view_index_metadata"],
                }
            ],
        },
    )
    request(
        "/_security/user/users-api-filebeat",
        "PUT",
        {
            "password": os.environ["FILEBEAT_PASSWORD"],
            "roles": ["users-api-filebeat"],
        },
    )
    request(
        "/_ilm/policy/users-api-7d",
        "PUT",
        {
            "policy": {
                "phases": {
                    "delete": {"min_age": "7d", "actions": {"delete": {}}},
                }
            }
        },
    )
    request(
        "/_index_template/users-api",
        "PUT",
        {
            "index_patterns": ["users-api-*"],
            "template": {
                "settings": {"index.lifecycle.name": "users-api-7d"},
                "mappings": {
                    "properties": {
                        "@timestamp": {"type": "date"},
                        "duration_ms": {"type": "double"},
                        "status_code": {"type": "integer"},
                        "request_id": {"type": "keyword"},
                        "service": {"type": "keyword"},
                        "environment": {"type": "keyword"},
                        "event": {"type": "keyword"},
                        "level": {"type": "keyword"},
                        "endpoint": {"type": "keyword"},
                        "method": {"type": "keyword"},
                        "outcome": {"type": "keyword"},
                    }
                },
            },
            "priority": 200,
        },
    )
    print("Configuración de seguridad, Filebeat e ILM aplicada en Elasticsearch.")


if __name__ == "__main__":
    main()
