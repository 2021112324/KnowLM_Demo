#!/usr/bin/env python3
# -*- encoding utf-8 -*-
import os
import time

from models.LLMs import Model_config
# 修复可视化问题的方案
from utils import langextract as lx
import textwrap
import json

from utils.knowLM_extract.prompt.defination import entityDefinition, relationDefinition
from utils.knowLM_extract.prompt.format import output_format
from utils.knowLM_extract.prompt.prompt import promptSchema


class LangExtract:
    def __init__(self):
        self.max_retries = 3
        self.project_root = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")
        pass

    def generate_prompt(self, raw_prompt: str):
        prompt = raw_prompt + promptSchema
        return textwrap.dedent(prompt)

    def generate_examples(self, examples_list: list):
        """
        根据示例列表生成 ExampleData 对象列表

        Args:
            examples_list (list): 包含示例数据的列表

        Returns:
            list: ExampleData 对象列表
        """
        examples = []
        for example in examples_list:
            extractions = []
            for extraction in example["extractions"]:
                extractions.append(
                    lx.data.Extraction(
                        extraction_class=extraction["extraction_class"],
                        extraction_text=extraction["extraction_text"],
                        attributes=extraction["attributes"]
                    )
                )
            examples.append(
                lx.data.ExampleData(
                    text=example["text"],
                    extractions=extractions
                )
            )
        return examples

    def extract_knowledge(self, raw_prompt: str, examples: list, input_text: str, model_config: Model_config):
        """
        从文本中提取知识，包含重试机制

        Args:
           raw_prompt (str): 原始提示词
           examples (list): 示例数据
           input_text (str): 输入文本
           model_config (Model_config): 模型配置
           max_retries (int): 最大重试次数，默认3次

        Returns:
           提取结果

        Raises:
           Exception: 如果所有重试都失败则抛出异常
        """
        prompt = self.generate_prompt(raw_prompt)
        examples = self.generate_examples(examples)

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
                    model_id=model_config.model_id,
                    api_key=model_config.api_key,
                    language_model_params={
                        "api_url": model_config.api_url
                    },
                    temperature=model_config.temperature,
                    fence_output=model_config.fence_output,
                    use_schema_constraints=model_config.use_schema_constraints,
                    debug=model_config.debug,
                    extraction_passes=model_config.extraction_passes,
                    # overlap_chars=100,  # 100字符重叠
                    # batch_length=5,  # 每批处理5个块
                    max_workers=model_config.max_workers,
                    max_char_buffer=model_config.max_char_buffer,
                )

                print(f"第 {attempt + 1} 次尝试成功!")
                # 检查result是否为字符串，如果是则解析为Python对象
                if isinstance(result, str):
                    import json
                    parsed_result = json.loads(result)
                else:
                    parsed_result = result
                return parsed_result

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
        raise Exception(f"知识提取失败，已重试 {self.max_retries} 次。最后一次错误: {last_exception}") from last_exception

    def extract_kg(self, raw_prompt: str, examples: list, input_text: str, model_config: Model_config):
        """
        提取知识并转换为知识图谱格式

        Args:
            raw_prompt (str): 原始提示词
            examples (list): 示例数据
            input_text (str): 输入文本
            model_config (Model_config): 模型配置

        Returns:
            dict: 知识图谱格式数据
        """
        # 提取知识
        annotated_result = self.extract_knowledge(raw_prompt, examples, input_text, model_config)

        # print(annotated_result)
        # 将AnnotatedDocument转换为适合convert_to_kg_format的格式
        extraction_result = self._convert_annotated_to_list(annotated_result)

        print("dict结果：\033[95m" + str(extraction_result) + "\033[0m")
        # print(len(extraction_result))
        # print(type(extraction_result[0]))
        print("\033[95mextraction_result: " + str(extraction_result) + "\033[0m")

        self.generate_kg_details_html(extraction_result[0])
        return self.convert_to_kg_format(extraction_result)

    def generate_kg_details_html(self, data):
        """
        生成知识图谱详情页面的HTML文件

        Args:
            annotated_result (dict): 已注解的文本结果
        """
        # data = json.dumps(annotated_result)
        # 提取文本和实体
        text = data["text"]
        extractions = data["extractions"]

        # 获取模板文件路径
        template_path = os.path.join(self.project_root, "static", "template", "kg_details_template.html")

        # 读取HTML模板
        with open(template_path, "r", encoding="utf-8") as f:
            html_template = f.read()

        # 生成提取项的HTML列表
        html = ""
        for i, extraction in enumerate(extractions):
            # 处理Extraction对象，确保能正确访问其属性
            if hasattr(extraction, 'extraction_class'):
                extraction_class = extraction.extraction_class
            else:
                extraction_class = extraction.get('extraction_class', '') if isinstance(extraction, dict) else ''
                
            if hasattr(extraction, 'extraction_text'):
                extraction_text = extraction.extraction_text
            else:
                extraction_text = extraction.get('extraction_text', '') if isinstance(extraction, dict) else ''
                
            if hasattr(extraction, 'attributes'):
                attributes = extraction.attributes
            else:
                attributes = extraction.get('attributes', {}) if isinstance(extraction, dict) else {}

            html += f"""
                <div class="extraction-item">
                    <div class="extraction-class">类别: {extraction_class}</div>
                    <div class="extraction-text">文本: {extraction_text}</div>
        """
            if attributes:
                html += "            <div>属性:<ul>"
                # 确保attributes是字典格式
                if isinstance(attributes, dict):
                    for key, value in attributes.items():
                        html += f"                <li><strong>{key}:</strong> {value}</li>"
                html += "            </ul></div>"
            html += "        </div>"
        extraction_items_html = html

        # 准备提取数据用于JavaScript
        extractions_json = json.dumps(extractions, default=lambda o: o.__dict__ if hasattr(o, '__dict__') else str(o), ensure_ascii=False)

        # 替换模板中的占位符
        html_content = html_template.replace("{{TEXT_CONTENT}}", text)
        html_content = html_content.replace("{{EXTRACTION_ITEMS}}", extraction_items_html)
        html_content = html_content.replace("{{EXTRACTIONS_JSON}}", extractions_json)

        # 保存HTML文件
        html_file_path = os.path.join(self.project_root, "static", "custom_visualization.html")
        with open(html_file_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        print("自定义可视化已保存到 custom_visualization.html")

    def _convert_annotated_to_list(self, annotated_result: lx.data.AnnotatedDocument):
        """
        将AnnotatedDocument转换为列表格式

        Args:
            annotated_result: AnnotatedDocument对象或包含该对象的结构

        Returns:
            list: 转换后的列表格式数据
        """
        extraction_result = []

        try:
            # 调试信息
            print(f"annotated_result 类型: {type(annotated_result)}")

            # 处理不同类型的输入
            if annotated_result is None:
                print("annotated_result 是 None")
                return []

            # 尝试使用 langextract 库提供的标准方法
            if hasattr(annotated_result, 'to_dict'):
                # 如果有 to_dict 方法，直接使用
                result = annotated_result.to_dict()
                if result is not None:
                    extraction_result.append(result)
                print("使用 to_dict() 方法转换")
            elif hasattr(annotated_result, '__dict__'):
                # 如果有 __dict__ 属性
                extraction_result.append(annotated_result.__dict__)
                print("使用 __dict__ 属性转换")
            elif isinstance(annotated_result, list):
                # 如果是列表，处理每个元素
                for item in annotated_result:
                    if item is None:
                        continue
                    if hasattr(item, 'to_dict'):
                        result = item.to_dict()
                        if result is not None:
                            extraction_result.append(result)
                    elif hasattr(item, '__dict__'):
                        extraction_result.append(item.__dict__)
                    elif isinstance(item, dict):
                        extraction_result.append(item)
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
                # 最后的备选方案
                extraction_result.append({'text': str(annotated_result), 'extractions': []})

        except Exception as e:
            print(f"转换 AnnotatedDocument 时出错: {e}")
            import traceback
            traceback.print_exc()
            # 出错时返回默认结构
            extraction_result.append({'text': 'Error processing document', 'extractions': []})

        print(f"最终转换结果: {extraction_result}")
        return extraction_result


    def convert_to_kg_format(self, extraction_result: list) -> dict:
        """
        将LangExtract提取结果转换为知识图谱格式

        Args:
            extraction_result (list): LangExtract的提取结果

        Returns:
            dict: 包含实体和关系的知识图谱数据
        """
        entities = []
        relations = []
        entity_ids_set = set()  # 用于去重

        # 遍历提取结果，分离实体和关系
        for item in extraction_result:
            # 确保item是字典格式
            if not isinstance(item, dict):
                if hasattr(item, 'to_dict'):
                    item = item.to_dict()
                else:
                    continue  # 跳过无法处理的项目

            # 获取extractions，可能在不同的键下
            extractions = item.get("extractions", [])
            if not extractions and "annotations" in item:
                extractions = item["annotations"]
            if not extractions and "extracted_data" in item:
                extractions = item["extracted_data"]

            # 直接处理extractions中的每个Extraction对象
            for extraction in extractions:
                # 确保extraction不是None且有必要的属性
                if extraction is None:
                    continue

                # 获取实体基本信息
                if hasattr(extraction, 'extraction_class'):
                    entity_class = getattr(extraction, 'extraction_class', '')
                else:
                    entity_class = extraction.get('extraction_class', '') if isinstance(extraction, dict) else ''

                if hasattr(extraction, 'extraction_text'):
                    entity_text = getattr(extraction, 'extraction_text', '')
                else:
                    entity_text = extraction.get('extraction_text', '') if isinstance(extraction, dict) else ''

                # 获取属性
                if hasattr(extraction, 'attributes'):
                    attributes = getattr(extraction, 'attributes', {})
                else:
                    attributes = extraction.get('attributes', {}) if isinstance(extraction, dict) else {}

                # 确保attributes是字典格式
                if attributes is None:
                    attributes = {}
                elif not isinstance(attributes, dict):
                    attributes = {}

                # 处理关系类型
                if entity_class == "关系":
                    # 从attributes中获取关系三元组
                    subject = attributes.get("主体", "") or attributes.get("主语", "")
                    predicate = attributes.get("谓词", "") or attributes.get("谓语", "")
                    object = attributes.get("客体", "") or attributes.get("宾语", "")

                    # 只添加有效的关系
                    if subject and predicate and object:
                        relation = {
                            "subject": subject,
                            "predicate": predicate,
                            "object": object,
                            "label": predicate,
                            # "text": entity_text
                        }
                        relations.append(relation)
                else:
                    # 处理实体类型（案件、主体、违法行为、构成要件等）
                    if entity_text and entity_class:
                        # 生成唯一ID
                        entity_id = self.generate_unique_entity_id(entity_text, entity_ids_set)

                        # 避免重复实体
                        if entity_id not in entity_ids_set:
                            entity = {
                                "id": entity_id,
                                "name": entity_text,
                                "label": entity_class,
                                "properties": attributes,
                                # "source_text": item.get("text", "")
                            }
                            entities.append(entity)
                            entity_ids_set.add(entity_id)

        return {
            "entities": entities,
            "relations": relations
        }


    def _parse_attributes_string(self, attributes_str: str) -> dict:
        """
        手动解析属性字符串为字典

        Args:
            attributes_str (str): 属性字符串

        Returns:
            dict: 解析后的属性字典
        """
        attributes = {}
        try:
            # 移除首尾的大括号
            if attributes_str.startswith("{") and attributes_str.endswith("}"):
                content = attributes_str[1:-1].strip()

                # 分割键值对
                pairs = content.split("',")  # 按逗号分割
                for pair in pairs:
                    pair = pair.strip()
                    if "':" in pair:
                        key, value = pair.split("':", 1)
                        # 清理键和值
                        key = key.strip().strip("'\"")
                        value = value.strip().strip("'\"")
                        attributes[key] = value
        except:
            pass

        return attributes



    def generate_unique_entity_id(self, entity_text: str, existing_ids: set) -> str:
        """
        为实体生成唯一ID

        Args:
            entity_text (str): 实体文本
            existing_ids (set): 已存在的ID集合

        Returns:
            str: 唯一实体ID
        """
        base_id = entity_text.replace(" ", "_").replace("/", "_")
        unique_id = base_id
        counter = 1

        while unique_id in existing_ids:
            unique_id = f"{base_id}_{counter}"
            counter += 1

        return unique_id



langExtract = LangExtract()
