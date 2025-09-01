from models.LLMs import Model_config
from utils.knowLM_extract.langextract.langextract_method import langExtract
from neo4j import GraphDatabase
import os
from dotenv import load_dotenv
import datetime

from utils.neo4j.neo4j_method import neo4j_method

# 加载环境变量
load_dotenv()


class KnownLM_extract_service:
    def __init__(self):
        self.model_config = Model_config(
            model_id="qwen-long",
            api_key="sk-742c7c766efd4426bd60a269259aafaf",
            api_url="https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            temperature=0.3,
            fence_output=False,
            use_schema_constraints=True,
            debug=True,  # 启用调试模式
            extraction_passes=1,  # 通过多次传递提高召回率
            max_workers=5,  # 并行处理以提高速度
            # overlap_chars=100,  # 100字符重叠
            # batch_length=5,  # 每批处理5个块
            max_char_buffer=500  # 较小的上下文以提高准确性
        )
        self.neo4j_uri = os.getenv("NEO4J_URI", "bolt://60.205.171.106:7687")
        self.neo4j_username = os.getenv("NEO4J_USERNAME", "neo4j")
        self.neo4j_password = os.getenv("NEO4J_PASSWORD", "hit-wE8sR9wQ3pG1")
        self.neo4j_database = os.getenv("NEO4J_DATABASE", "neo4j")  # 默认使用neo4j数据库
        # 使用标签来隔离不同用户或会话的数据
        self.graph_tag = f"outline"

    def extract_knowledge_from_text(self, raw_prompt: str, examples: list, input_text: str, filename: str = None, graph_tag: str = None, graph_level: str = "DocumentLevel"):
        # 更新graph_tag
        if graph_tag:
            self.graph_tag = graph_tag
        result = langExtract.extract_kg(raw_prompt, examples, input_text, self.model_config)
        clean_result = self.clean_kg_data(result)
        # 传递文件名到neo4j保存方法
        neo4j_method.save_kg_to_neo4j(clean_result, self.graph_tag, filename, graph_level)
        # print("result: " + str(clean_result))
        return clean_result

    def delete_knowledge_in_neo4j(self):
        return neo4j_method.delete_kg_from_neo4j(self.graph_tag)

    def validate_kg_data(self, kg_data: dict) -> dict:
        """
        验证知识图谱数据的合理性，确保关系中的主体和客体都存在于实体中

        Args:
            kg_data (dict): 知识图谱数据，包含entities和relations

        Returns:
            dict: 验证结果，包含验证状态和详细信息
        """
        # 获取所有实体的名称
        entity_names = {entity["name"] for entity in kg_data.get("entities", [])}

        # 验证关系中的主体和客体是否都存在于实体中
        invalid_relations = []
        valid_relations = []

        for relation in kg_data.get("relations", []):
            subject = relation.get("subject", "")
            object = relation.get("object", "")

            # 检查主体和客体是否都存在于实体名称中
            if subject in entity_names and object in entity_names:
                valid_relations.append(relation)
            else:
                # 记录不合理的边
                missing_entities = []
                if subject not in entity_names:
                    missing_entities.append(f"主体'{subject}'")
                if object not in entity_names:
                    missing_entities.append(f"客体'{object}'")

                invalid_relations.append({
                    "relation": relation,
                    "missing_entities": missing_entities
                })

        # 构建验证结果
        is_valid = len(invalid_relations) == 0

        result = {
            "is_valid": is_valid,
            "entity_count": len(entity_names),
            "valid_relation_count": len(valid_relations),
            "invalid_relation_count": len(invalid_relations),
            "validation_details": {
                "valid_relations": valid_relations,
                "invalid_relations": invalid_relations
            }
        }

        return result

    def clean_kg_data(self, kg_data: dict) -> dict:
        """
        清理知识图谱数据，移除不合理的边，只保留主体和客体都存在的关系

        Args:
            kg_data (dict): 知识图谱数据，包含entities和relations

        Returns:
            dict: 清理后的知识图谱数据
        """
        # 获取所有实体的名称
        entity_names = {entity["name"] for entity in kg_data.get("entities", [])}

        # 过滤出合理的边
        valid_relations = []
        for relation in kg_data.get("relations", []):
            subject = relation.get("subject", "")
            object = relation.get("object", "")

            # 只保留主体和客体都存在于实体中的关系
            if subject in entity_names and object in entity_names:
                valid_relations.append(relation)

        cleaned_entities = []
        for entity in kg_data.get("entities", []):
            new_entity = entity.copy()
            if "label" in new_entity:
                new_entity["label"] = new_entity.pop("label")
            cleaned_entities.append(new_entity)

        cleaned_data = {
            "entities": cleaned_entities,
            "relations": valid_relations
        }

        return cleaned_data


knownLM_extract_service = KnownLM_extract_service()

