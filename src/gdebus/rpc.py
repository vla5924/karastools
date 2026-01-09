from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

import requests


@dataclass
class Request:
    version: str
    id: int
    timestamp: int
    method: str
    params: Dict[str, Any]

    def to_json(self) -> str:
        data = {
            "jsonrpc": self.version,
            "method": self.method,
            "ts": self.timestamp,
            "params": self.params,
            "id": self.id
        }
        return json.dumps(data)


@dataclass(frozen=True)
class Error:
    code: int
    message: str
    message_en: str

    @classmethod
    def from_dict(cls, error: Optional[Dict[str, Any]]) -> Optional[Error]:
        if error is None:
            return None
        return cls(**error)


@dataclass
class Response:
    version: str
    id: int
    result: Union[List[Any], Dict[str, Any], None] = None
    error: Optional[Error] = None

    @classmethod
    def from_dict(cls, response: Dict[str, Any]) -> Response:
        return cls(
            version=response["jsonrpc"],
            id=response["id"],
            result=response.get("result"),
            error=Error.from_dict(response.get("error")),
        )


class Client:

    def __init__(self, endpoint: str, version: str, next_id: int = 1, logger_name: str = "None") -> None:
        self.endpoint = endpoint
        self.version = version
        self.next_id = next_id
        self.log = logging.getLogger(f"gdebus.rpc.Client({logger_name})")
        self.log.info("Initialized logger with version %s, endpoint %s", self.version, self.endpoint)

    def act(self, method: str, params: Dict[str, Any] = {}, check=False, endpoint: Optional[str] = None) -> Response:
        if endpoint is None:
            endpoint = self.endpoint
        current_id = self.next_id
        self.next_id += 1
        timestamp = int(datetime.now().timestamp())
        request = Request(self.version, current_id, timestamp, method, params)
        self.log.info("POST %s %s", endpoint, repr(request))
        res_obj = requests.post(endpoint, headers={"Content-Type": "application/json"}, data=request.to_json())
        res_data = res_obj.json()
        assert isinstance(res_data, dict)
        response = Response.from_dict(res_data)
        if check and response.error is not None:
            raise RuntimeError(f"RPC server returned error: {res_data}")
        return response
