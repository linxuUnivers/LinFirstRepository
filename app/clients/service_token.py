import datetime
import json

import requests
from config.config import get_config


class TokenGetter:
    def __init__(self, tgt_svc: str):
        self.token = ''
        self.expired = 0
        self.tgt_svc = tgt_svc

    def _get_token(self):
        body = {
            'grant_type': 'CREDENTIAL',
			'app_id':     get_config('APP_ID'),
			'app_secret': get_config('APP_SECRET'),
			'tgt_svc':    self.tgt_svc,
			'user_id':    get_config('USER_ID'),
        }
        body_str = json.dumps(body)
        host = get_config('PLATFORM_HOST')
        url = get_config('GET_TOKEN')
        resp = requests.post(url=host+url, data=body_str, headers={'Content-Type': 'application/json'})
        if resp.status_code != 200:
            raise Exception(resp.content)
        resp_obj: dict = resp.json()
        self.token, self.expired = resp_obj.get('access_token'), resp_obj.get('expired_date')

    def get_token(self) -> str:
        now = int(datetime.datetime.now().timestamp()*1000.0)
        if now > self.expired:
            self._get_token()
        return self.token


if __name__ == '__main__':
    token_getter = TokenGetter(tgt_svc="delivery-maximo-datalakemboss")
    token_str = token_getter.get_token()
    print(token_str)
