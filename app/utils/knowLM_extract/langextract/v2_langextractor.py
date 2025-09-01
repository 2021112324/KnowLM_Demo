#!/usr/bin/env python3
# -*- encoding utf-8 -*-

"""
langextract抽取出dict
"""
import json
import os
import time

# 修复可视化问题的方案
from utils import langextract as lx
from utils.knowLM_extract.v2_LLMs import Model_config


class LangExtractor:
    def __init__(self):
        self.max_retries = 3
        self.project_root = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")

    def splicing_prompt_format(self, prompt, prompt_format):
        return prompt + """
# 输出格式要求
请严格按照如下JSON字符串的格式回答：
""" + prompt_format

    def extract_list_of_dict(
            self, raw_prompt: str,
            result_format: dict,
            examples: list,
            input_text: str,
            model_config: Model_config
    ):
        """
        从文本中提取知识，包含重试机制

        Args:
           raw_prompt (str): 提示词
           result_format (dict): 输出结果格式
           examples (list): 示例数据
           input_text (str): 输入文本
           model_config (Model_config): 模型配置
        Returns:
           list(dict): 提取结果

        Raises:
           Exception: 如果所有重试都失败则抛出异常
        """
        prompt = self.splicing_prompt_format(raw_prompt, json.dumps(result_format))
        # 初始化重试参数
        last_exception = None

        for attempt in range(self.max_retries):
            try:
                print(f"尝试第 {attempt + 1}/{self.max_retries} 次提取...")

                result = lx.extract(
                    text_or_documents=input_text,
                    prompt_description=prompt,
                    examples=examples,
                    language_model_type=lx.inference.CustomAPIModel,
                    model_id=model_config.model_name,
                    api_key=model_config.api_key,
                    language_model_params={
                        "api_url": model_config.api_url
                    },
                    **model_config.config
                )

                print(f"第 {attempt + 1} 次尝试成功!")
                # 检查result是否为字符串，如果是则解析为Python对象
                if isinstance(result, str):
                    parsed_result = json.loads(result)
                else:
                    parsed_result = result
                return self._convert_annotated_to_list_of_dict(parsed_result)

            except Exception as e:
                last_exception = e
                print(f"第 {attempt + 1} 次尝试失败: {e}")

                # 如果不是最后一次尝试，等待一段时间再重试
                if attempt < self.max_retries - 1:
                    # 指数退避策略: 等待 2^attempt 秒
                    wait_time = 30 * (2 ** attempt)
                    print(f"等待 {wait_time} 秒后进行下一次尝试...")
                    time.sleep(wait_time)

                    # 特殊处理API限流错误
                    if "429" in str(e) or "rate limit" in str(e).lower():
                        # 对于限流错误，等待更长时间
                        additional_wait = 5 * (attempt + 1)
                        print(f"检测到限流错误，额外等待 {additional_wait} 秒...")
                        time.sleep(additional_wait)

        # 所有重试都失败
        print(f"所有 {self.max_retries} 次尝试都失败了。")
        raise Exception(f"知识提取失败，已重试 {self.max_retries} 次。最后一次错误: {last_exception}")\
            from last_exception

    def _convert_annotated_to_list_of_dict(self, annotated_result: lx.data.AnnotatedDocument):
        """
        将AnnotatedDocument转换为列表格式

        Args:
            annotated_result: AnnotatedDocument对象或包含该对象的结构

        Returns:
            list: 转换后的列表格式数据
        """
        extraction_result = []

        # 处理 None 输入
        if annotated_result is None:
            return extraction_result

        try:
            # 根据不同类型进行转换
            if hasattr(annotated_result, 'to_dict'):
                # 如果有 to_dict 方法，直接使用
                result = annotated_result.to_dict()
                if result is not None:
                    extraction_result.append(result)
            elif isinstance(annotated_result, list):
                # 如果是列表，处理每个元素
                for item in annotated_result:
                    if item is None:
                        continue
                    if hasattr(item, 'to_dict'):
                        result = item.to_dict()
                        if result is not None:
                            extraction_result.append(result)
                    elif isinstance(item, (dict, str)):
                        extraction_result.append(item if isinstance(item, dict) else {'text': item, 'extractions': []})
                    else:
                        extraction_result.append({'text': str(item), 'extractions': []})
            elif isinstance(annotated_result, dict):
                # 如果已经是字典
                extraction_result.append(annotated_result)
            elif isinstance(annotated_result, str):
                # 如果是字符串，尝试解析为JSON
                try:
                    parsed = json.loads(annotated_result)
                    if isinstance(parsed, list):
                        extraction_result.extend(parsed)
                    else:
                        extraction_result.append(parsed)
                except json.JSONDecodeError:
                    extraction_result.append({'text': annotated_result, 'extractions': []})
            else:
                # 其他类型转换为字符串处理
                extraction_result.append({'text': str(annotated_result), 'extractions': []})

        except Exception as e:
            # 记录错误日志并返回默认结构
            print(f"Error processing document: {e}")
            extraction_result.append({'text': 'Error processing document', 'extractions': []})

        return extraction_result


# langExtractor = LangExtractor()
