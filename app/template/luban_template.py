LUBAN_TEMPLATE = """
1.故障名称:{fault_name}

2.大数据推荐故障点:

{fault_points}
  
3.推荐物料:

{items}

4.结构化工艺及文档:

{jpnums}

*引用来源专家系统*

"""

FAULT_POINT_TEMPLATE = """
- 排序:{i}, 故障名称:{fault_point_name}, 推荐系数:{score}
"""

ITEM_TEMPLATE = """
- 排序:{i}, 推荐物料:{item_name}({itemnum}), 推荐系数:{score}
"""

JP_TEMPLATE = """
- 类型:{source}，结构化工艺编号:{num}(描述:{name}), 推荐系数:{score}
"""

PRC_TEMPLATE = """
- 类型:{source}, 结构化文档编号:{num}(描述:{name}), 推荐系数:{score}
"""