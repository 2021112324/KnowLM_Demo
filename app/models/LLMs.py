#!/usr/bin/env python3
# -*- encoding utf-8 -*-

from pydantic import BaseModel, Field
import os

class Model_config(BaseModel):
    model_id: str
    api_key: str
    api_url: str
    temperature: float = 0.3
    fence_output: bool = False
    use_schema_constraints: bool = True
    debug: bool = False  # 生产环境默认关闭
    extraction_passes: int = 3  # 通过多次传递提高召回率
    max_workers: int = 20  # 并行处理以提高速度
    max_char_buffer: int = 1000  # 较小的上下文以提高准确性
