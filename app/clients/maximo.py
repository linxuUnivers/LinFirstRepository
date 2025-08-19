import json

import requests

from config.config import get_config
from config.const import UNKNOWN
from exceptions.token_error import TokenError


class MaximoClient:
    def __init__(self):
        pass

    def _get_one_page(self, url: str, filters: dict, fields: str, limit: int, offset: int, token: str) -> dict:
        params = {"fields": fields, "page[limit]": str(limit), "page[offset]": str(offset)}
        for key in filters.keys():
            params[key] = filters.get(key)
        qs = []
        for key in params.keys():
            q = '='.join([key, params.get(key)])
            qs.append(q)
        query = '&&'.join(qs)
        resp = requests.get(url=url + f'?{query}', headers={'Content-Type': 'application/json', 'X-ENP-AUTH': token})
        if resp.status_code != 200:
            raise TokenError(
                'token is invalid or has expired, should try get a new token') if resp.status_code == 403 else Exception(
                resp.text)
        resp_obj: dict = resp.json()
        status_code = resp_obj.get('code', '0')
        if status_code != '0':
            raise Exception(resp.text)

        return resp.json()

    def _get_paged(self, url: str, filters: dict, fields: str, token: str):
        page_size, page_no = 10, 0
        count = 0
        result = []
        while True:
            resp = self._get_one_page(url, filters, fields, page_size, page_size*page_no, token)
            data: list = resp.get('data')
            meta: dict = resp.get('meta')
            cnt = len(data)
            count += cnt
            total: int = meta.get('total_resource_count')
            if cnt != 0:
                for x in data:
                    attr: dict = x['attributes']
                    result.append(attr)

            if count == total:
                break
            page_no += 1
        return result

    def get_item_name(self, itemnum: str, token: str):
        result = ''
        try:
            item_url = get_config('PLATFORM_HOST') + get_config('URL_MAXIMO_ITEM')
            objs = self._get_paged(url=item_url, filters={'filter[itemnum][EQ]': itemnum}, fields='itemid,description', token=token)
            if len(objs) == 0:
                return result
            obj: dict = objs[0]
            obj_id = obj.get('itemid')
            obj_description = obj.get('description')
            l_item_url = get_config('PLATFORM_HOST') + get_config('URL_MAXIMO_L_ITEM')
            l_objs = self._get_paged(url=l_item_url, filters={'filter[ownerid][EQ]': str(obj_id), 'filter[langcode][EQ]': 'ZH'}, fields='description', token=token)
            if len(l_objs) == 0:
                result = obj_description
            else:
                result = l_objs[0]['description']
        except Exception as e:
            result = UNKNOWN
        return result

    def get_jp_name(self, jpnum: str, token: str):
        result = ''
        try:
            jpnum_url = get_config('PLATFORM_HOST') + get_config('URL_MAXIMO_JPNUM')
            objs = self._get_paged(url=jpnum_url, filters={'filter[jpnum][EQ]': jpnum}, fields='description_en,description_zh', token=token)
            if len(objs) == 0:
                return result
            obj: dict = objs[0]
            result = obj.get('description_zh', result)
            if result == '' or result is None:
                result = obj.get('description_en', '')
            if result is None:
                result = ''
        except Exception as e:
            result = UNKNOWN
        return result


if __name__ == '__main__':
    c = MaximoClient()
    # 16357
    c.get_item_name('3030310', '2F7D2C5A87E749B8AA03D34CAA8BC0F7')
    # c.get_paged('https://platform.envision-io.com/apis/delivery/maximo/datalakemboss/delivery_maximo_worklog', filters={'filter[recordkey][EQ]': '1038523'}, fields='siteid,description', token='C8B66D187F4C47A6B7883EEDF306CE64')
