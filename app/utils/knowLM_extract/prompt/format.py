#!/usr/bin/env python3
# -*- encoding utf-8 -*-

output_format1 = """
输出格式必须是以下JSON结构：
{
  "extractions": [
    {
      "类别实体(或'关系')": "提取的实体(或关系文本)",
      "类别实体_attributes": {
            "属性名1": "属性值1",
            "属性名2": "属性值2",
            ...
            }
    }
  ]
}
"""

output_format = output_format1
