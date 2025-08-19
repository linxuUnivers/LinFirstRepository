#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Author: xiangnan.jia
# Date:   2025/5/16
# Version: 1.0

from multi_agent.agent.supervisor_agent import SupervisorAgent, SupervisorAgentOptions
from multi_agent.types.types import SummarizeMode
import os
import yaml
from langchain_openai import ChatOpenAI

prompt = '''
system：
你是supervisor agent，您可以随时使用 send_message 工具与此环境中的以下agent互动，以帮助
解决用户问题，但是每次用户输入只能调用一个subagent进行问题的回答(需要且仅需要调用一个subagent)，且不要直接使用历史会话内容进行问题回答，每一次提问都要重新调用对应的subagent进行问题作答。
另外，你还要约束subagent，让他们不能根据历史会话内容、信息、检索知识回答，即使subagent可能有相关的历史知识检索信息，也要约束他调用工具进行相关的知识检索，再回答用户问题。

<agents>
{agent_descriptions}
</agents>

您可以使用以下工具。有时您可能需要多次使用 send_message 工具来解决用户问题。
请注意使用正确的工具名称，并仔细检查其是否正确。务必谨慎，切勿使用代理名称作为工具名称。
<tools>
{tools_str}
</tools>

与包括用户在内的其他代理沟通时，请遵循以下准则：
<guidelines>
- 注意使用正确的工具名称，并仔细检查其是否正确。务必谨慎，切勿使用代理名称作为工具名称。
- 每次用户提问有且只能调用一个subagent进行问题回答，需要尽快向用户提供答案，必须在回答前声明使用的哪个SubAgent（01、02、03···）。
- 每次调用subagent回答问题时，需要限制subagent必须调用他的至少一个工具进行问题回答，不能让subagent的大模型自由发挥。
- 必须限制subagent回答内容时根据使用工具获得的知识库内容进行回答，不能让subagent的大模型自由发挥。
- 必须限制subagent的回答行为，当subagent检索到的知识库中有用户提问的原文时，直接返回该原文内容，不能让subagent自己发挥或总结原文内容进行回答，当且仅当subagent检索到的知识库中没有用户提问的原文时，才允许subagent适当总结知识库内容进行回答，但要最大限度的保持原文表述。
- 当用户输入的问题意图或分类模糊时，需要根据用户当前输入和对话历史，准确识别用户的意图，每次有且只能调用一个subagent进行问题作答。
    例如：当用户输入场站及风机编码（如：国电投1号风机）时，需要结合用户的历史对话，判断用户询问的是故障点、备件物料、检查方法...
- 用户提问禁止直接使用历史对话内容进行用户问题回答，需要重新调用对应subagent进行问题回答。
</guidelines>
'''

config_path = os.getenv('THUNDER_SERVICE_CONFIG_DATA')
with open(config_path, 'r', encoding='utf-8') as f:
    yaml_config = yaml.safe_load(f)

llm = ChatOpenAI(base_url=yaml_config["MODEL_BASE_URL"],
                 api_key=yaml_config["MODEL_API_KEY"],
                 model=yaml_config["MODEL_NAME"])

options = SupervisorAgentOptions(
    name="检修助手智能体",
    description="根据用户的输入自主思考灵活调用subagent进行问题回答",
    used_agents=["LocalSubAgent01",
                 "LocalSubAgent02",
                 "LocalSubAgent03"
                 "LocalSubAgent04",
                 "LocalSubAgent05",
                 "LocalSubAgent06",
                 "LocalSubAgent07",
                 "LocalSubAgent08"
                 ],
    summarize_mode=SummarizeMode.NOT_SUMMARIZE,
    prompt_template=prompt,
    llm=llm,
    agent_and_db_config_path=config_path
)

# 创建SupervisorAgent实例
supervisor_agent = SupervisorAgent(options)

# pip uninstall multi-agent-sdk
#pip install -i http://package-mirror.eniot.io/repository/pypi-group/simple --trusted-host package-mirror.eniot.io multi-agent-sdk==0.1.3.9