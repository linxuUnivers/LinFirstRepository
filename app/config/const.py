def get_luban_type_name(luban_type: str) -> str:
    luban_type_name = ''
    if luban_type == 'EXPERTBOP':
        luban_type_name = '专家建议bop'
    elif luban_type == 'EXPERTPRC':
        luban_type_name = '专家建议prc'
    elif luban_type == 'LUBANBOP':
        luban_type_name = '鲁班推荐bop'
    elif luban_type == 'LUBANPRC':
        luban_type_name = '鲁班推荐prc'
    elif luban_type == 'MATERIAL':
        luban_type_name = '鲁班推荐物料'
    elif luban_type == 'FuzzyPRC':
        luban_type_name = '语义匹配文档'
    return luban_type_name


PREFIX_MAXIMO_ITEMNUM = 'mboss.maintenance.maximo.itemnum.'
PREFIX_MAXIMO_JPNUM = 'mboss.maintenance.maximo.jpnum.'
PREFIX_MAXIMO_TTL = 'mboss.maintenance.maximo.ttl'

NO_RESULT = '无'
UNKNOWN = 'unknown'