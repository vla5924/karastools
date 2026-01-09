import hashlib
from typing import Any, Dict, List, Optional

from .model import MrInfo
from .rpc import Client, Response
from .utils import js_substr


class TransNavi:

    def __init__(self) -> None:
        self.base_endpoint = "https://asip.cds-nnov.ru/api/rpc.php"
        self.client = Client(self.base_endpoint, version="2.2", logger_name="TransNavi")
        self.sid: Optional[str] = None

    def act(self, method: str, params: Dict[str, Any] = {}) -> Response:
        endpoint = self.base_endpoint
        if self.sid is not None:
            secret = f"{method}~nn~{self.client.next_id}~{self.sid}"
            sha1 = hashlib.sha1(bytes(secret, encoding="utf-8")).hexdigest()
            params["sid"] = self.sid
            params["magic"] = js_substr(sha1, 16, 8)
            guid = "-".join([
                js_substr(sha1, 0, 8),
                js_substr(sha1, 8, 4),
                js_substr(sha1, 12, 4),
                js_substr(sha1, 24, 4),
                js_substr(sha1, 28, 12),
            ])
            endpoint = f"{self.base_endpoint}?m={guid}"
        return self.client.act(method, params, check=True, endpoint=endpoint)

    def start_session(self) -> None:
        assert self.sid is None
        response = self.act("startSession")
        self.sid = response.result["sid"]

    def get_stop_arrive(self, st_id: int) -> List[MrInfo]:
        assert self.sid is not None
        response = self.act("getStopArrive", {"st_id": str(st_id)})
        return [MrInfo(**entry) for entry in response.result]
