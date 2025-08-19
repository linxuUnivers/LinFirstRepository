import copy
import os.path

from sqlalchemy import text

from clients.luban import Luban
from clients.maximo import MaximoClient
from clients.platform_wrapper import luban_wrapper, maximo_wrapper, eam_wrapper
from clients.redis_client import redis_client
from clients.database import db_manager
from common.BaseWithLogger import BaseWithLogger
from config.config import get_config
from config.const import get_luban_type_name, PREFIX_MAXIMO_ITEMNUM, NO_RESULT, PREFIX_MAXIMO_JPNUM, UNKNOWN
from exceptions.db_error import DatabaseError
from template.luban_template import ITEM_TEMPLATE, LUBAN_TEMPLATE, JP_TEMPLATE, FAULT_POINT_TEMPLATE, PRC_TEMPLATE
from service.static import get_static_url


class LubanRecommendService(BaseWithLogger):
    def __init__(self, show_doc_url: bool = False):
        super().__init__(self.__class__.__name__)
        self.luban_wrapper = luban_wrapper
        self.maximo_wrapper = maximo_wrapper
        self.eam_wrapper = eam_wrapper
        self.luban_client = Luban()
        self.maximo_client = MaximoClient()
        self.show_doc_url = show_doc_url

    def get_luban(self, wtg: str, sc_code: str, workorder: str):
        luban_resp: dict = self.luban_wrapper.do_request(self.luban_client.checkfix_rec, wtg, sc_code, workorder)
        result: dict = luban_resp.get('result')
        data = result.get('data', [])
        # sort by rank
        data = sorted(data, key=lambda x: x["rank"])
        data = self._deal_luban_data_field(data)
        # NOTE: no need to set again, because data is a reference from result dict
        result['data'] = data
        return result

    def get_result_text(self, result_field: dict):
        fault_name = result_field.get('sc_chinese')
        data = result_field.get('data')
        fault_points = result_field.get('fault_point')

        item_result = self._deal_item_result(data)
        try:
            jps_result = self._deal_jp_result(self, data)
        except DatabaseError as e:
            self.logger.error(e)
            raise Exception('database error. please checkout logs.')
        except Exception as e:
            raise e
        fault_points_result = self._deal_fault_points_result(fault_points)

        result = copy.deepcopy(LUBAN_TEMPLATE)
        result = result.replace('{fault_name}', fault_name)
        result = result.replace('{items}', item_result)
        result = result.replace('{fault_points}', fault_points_result)
        result = result.replace('{jpnums}', jps_result)
        return result

    def _deal_luban_data_field(self, data: list) -> list:
        for ele in data:
            assert isinstance(ele, dict)
            itemnum: str = ele.get('itemnum')
            luban_type = ele.get('type')
            luban_type_name = get_luban_type_name(luban_type)

            ele['univers_itemnum'] = ''
            if itemnum != '':
                itemnum_name, ok = redis_client.get(PREFIX_MAXIMO_ITEMNUM + itemnum)
                if not ok or itemnum_name == UNKNOWN:
                    itemnum_name = self.maximo_wrapper.do_request(self.maximo_client.get_item_name, itemnum)
                    redis_client.setex(PREFIX_MAXIMO_ITEMNUM + itemnum, itemnum_name, get_config('REDIS_MAXIMO_TTL'))
                ele['univers_itemnum'] = itemnum_name

            jpnum: str = ele.get('jpnum')
            ele['univers_jpnum'] = ''
            if jpnum != '':
                jpnum_name, ok = redis_client.get(PREFIX_MAXIMO_JPNUM + jpnum)
                if not ok or jpnum_name == UNKNOWN:
                    jpnum_name = self.eam_wrapper.do_request(self.maximo_client.get_jp_name, jpnum)
                    redis_client.setex(PREFIX_MAXIMO_JPNUM + jpnum, jpnum_name, get_config('REDIS_MAXIMO_TTL'))
                ele['univers_jpnum'] = jpnum_name

            ele['univers_type'] = luban_type_name
        return data

    @staticmethod
    def _deal_item_result(data: list):
        rows = []
        for _, ele in enumerate(data):
            r_type = ele['type']
            if r_type not in ['MATERIAL']:
                continue

            row = copy.deepcopy(ITEM_TEMPLATE)
            row = row.replace('{i}', str(ele['rank']))

            itemnum_name: str = ele['univers_itemnum']
            itemnum_name = itemnum_name if itemnum_name.strip(' ') != '' else NO_RESULT

            score: str = ele['score']
            score = score if score.strip(' ') != '' else NO_RESULT

            itemnum: str = ele['itemnum']
            itemnum = itemnum if itemnum.strip(' ') != '' else NO_RESULT

            row = row.replace('{item_name}', itemnum_name)
            row = row.replace('{itemnum}', itemnum)
            row = row.replace('{score}', score)
            rows.append(row)
        if len(rows) == 0:
            return NO_RESULT
        return ''.join(rows)

    @staticmethod
    def _deal_fault_points_result(fault_points: list):
        if len(fault_points) == 0:
            return NO_RESULT
        rows = []
        for i, ele in enumerate(fault_points):
            row = copy.deepcopy(FAULT_POINT_TEMPLATE)
            point_name: str = ele['name']
            point_name = point_name if point_name.strip(' ') != '' else NO_RESULT

            score = ele['score']
            score = score if score is not None else NO_RESULT

            row = row.replace('{i}', str(ele['rank']))
            row = row.replace('{fault_point_name}', point_name)
            row = row.replace('{score}', str(score))
            rows.append(row)
        return ''.join(rows)

    @staticmethod
    def _deal_jp_result(myself, data: list):
        # myself is class object for this static method
        if len(data) == 0:
            return NO_RESULT
        rows = []
        for _, ele in enumerate(data):
            r_type = ele['type']
            if r_type not in ['EXPERTBOP', 'EXPERTPRC', 'LUBANBOP', 'LUBANPRC']:
                continue

            if r_type in ['EXPERTPRC', 'LUBANPRC']:
                row = copy.deepcopy(PRC_TEMPLATE)
                num: str = ele['prcnum']
                num_name: str = ele.get('univers_prcnum', '')

                num = num if num.strip(' ') != '' else NO_RESULT

                docformat = ''
                if myself.show_doc_url:
                    try:
                        with db_manager.session_scope() as session:
                            docs = session.execute(text(f"SELECT docformat FROM chat_prc_docs_info where docnum='{num}' and useful=1 limit 1"))
                            for r in docs:
                                docformat = f'.{r[0]}'
                            if docformat == '':
                                myself.logger.warning(f'doc format not found in database for {num}')
                    except Exception as e:
                        myself.logger.exception(e)

                # TODO using standard markdown format ???
                sub_path = get_config('PRC_FILE_SUB_PATH', 'procfiles')
                fn = os.path.join(sub_path, f"{num}{docformat}")
                doc_url = num if docformat == '' else f'[{num}]({get_static_url(fn, "doc")})'
                row = row.replace('{num}', doc_url)
            else:
                row = copy.deepcopy(JP_TEMPLATE)
                num: str = ele['jpnum']
                num_name: str = ele['univers_jpnum']

                num = num if num.strip(' ') != '' else NO_RESULT
                row = row.replace('{num}', num)

            num_name = num_name if num_name.strip(' ') != '' else NO_RESULT

            row = row.replace('{name}', num_name)

            luban_type: str = ele['type']
            luban_type_name = get_luban_type_name(luban_type)

            score: str = ele['score']
            score = score if score.strip(' ') != '' else NO_RESULT

            row = row.replace('{source}', luban_type_name)
            row = row.replace('{score}', score)

            rows.append(row)

        return ''.join(rows)
