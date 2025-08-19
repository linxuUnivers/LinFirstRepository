from inspect import signature

from clients.luban import Luban
from clients.service_token import TokenGetter
from common.BaseWithLogger import BaseWithLogger
from exceptions.token_error import TokenError


class PlatformWrapper(BaseWithLogger):
    def __init__(self, tgt_svc: str):
        super().__init__(self.__class__.__name__)
        self.token_getter = TokenGetter(tgt_svc=tgt_svc)

    def do_request(self, func, *args, **kwargs):
        # 获取 func 的参数签名
        sig = signature(func)
        params = sig.parameters

        # 检查 func 是否接受 token 参数
        if 'token' not in params:
            raise ValueError('need token param for target func')

        token = self.token_getter.get_token()
        try:
            result = func(*args, token)
        except TokenError as e:
            self.logger.warning(e.message)
            token = self.token_getter.get_token()
            result = func(*args, token)
        return result


maximo_wrapper = PlatformWrapper('delivery-maximo-datalakemboss')
luban_wrapper = PlatformWrapper('pe-luban-sbindluban')
eam_wrapper = PlatformWrapper('it-eambo-datalakemboss')


if __name__ == '__main__':
    wrapper = PlatformWrapper('pe-luban-sbindluban')
    luban = Luban()
    wrapper.do_request(luban.checkfix_rec, 'CN-23/59-B-010', 'SC02_10_152', '100071')
