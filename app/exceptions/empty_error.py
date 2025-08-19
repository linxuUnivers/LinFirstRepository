class LubanEmptyError(Exception):
    def __init__(self, message=''):
        self.message = message if message != '' else '该故障暂无鲁班推荐信息'

    def __str__(self):
        return self.message
