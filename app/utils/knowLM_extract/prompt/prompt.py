#!/usr/bin/env python3
# -*- encoding utf-8 -*-
from utils.knowLM_extract.prompt.defination import entityDefinition, relationDefinition
from utils.knowLM_extract.prompt.format import output_format

PromptScheme1 = """
**以下内容最重要**
# 定义
以下是对抽取任务中涉及的概念的重新定义
""" + entityDefinition + """
""" + relationDefinition + """
# 注意事项
1. 严格按照定义的实体和关系类型进行提取
2. 只提取文本中明确表达的信息，不要进行推断
3. 保持文本原始表述，不要改写
# 输出要求：
1. 严格按以下JSON格式输出，不要添加任何额外文本或解释
2. 确保JSON语法正确，可以被直接解析
3. 所有字符串使用双引号(")而非单引号(')
4. 不要包含任何Markdown格式或代码块标记
# 输出格式要求
请严格按照如下JSON字符串的格式回答：
""" + output_format + """
"""

PromptScheme2 = """
**以下内容最重要**
# 定义
以下是对抽取任务中涉及的概念的重新定义
""" + entityDefinition + """
""" + relationDefinition + """
# 注意事项
1. 严格按照定义的实体和关系类型进行提取
2. 只提取文本中明确表达的信息，不要进行推断
3. 保持文本原始表述，不要改写
# 输出格式要求
请严格按照如下JSON字符串的格式回答：
""" + output_format + """
"""

promptSchema = PromptScheme1
