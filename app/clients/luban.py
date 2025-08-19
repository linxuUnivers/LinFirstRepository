import json

import requests

from config.config import get_config
from exceptions.empty_error import LubanEmptyError
from exceptions.notfound_error import LubanNotFoundError
from exceptions.token_error import TokenError


class Luban:
    def checkfix_rec(self, wtg: str, sc_code: str, workorder: str, token: str):
        host = get_config('PLATFORM_HOST')
        url = get_config('URL_LUBAN_CHECKFIX_REC')
        body = {
            'wtg': wtg,
            'sc_code': sc_code,
            'workorder': workorder,
        }
        body_str = json.dumps(body)
        resp = requests.post(
            url=host+url,
            data=body_str,
            headers={'Content-Type': 'application/json', 'X-ENP-AUTH': token})
        if resp.status_code != 200:
            if resp.status_code == 403:
                raise TokenError('token is invalid or has expired, should try get a new token')
            else:
                raise Exception(resp.content)
        resp_obj: dict = resp.json()
        status_code = resp_obj.get('code', '0')
        if status_code == '0':
            result_: dict = resp_obj.get('result', {})
            data_: list = result_.get('data', [])
            fault_point_: list = result_.get('fault_point', [])
            if len(result_) == 0 or len(data_) == 0 and len(fault_point_) == 0:
                raise LubanEmptyError()
        else:
            msg = resp_obj.get('message', '')
            if status_code == 200:
                if '无此' in msg:
                    raise LubanNotFoundError(msg)
                else:
                    raise Exception(resp_obj.get('message', 'unknown'))
            else:
                raise Exception(resp_obj.get('message', 'unknown'))
        return resp_obj