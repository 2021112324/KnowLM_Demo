from neo4j import GraphDatabase
import json

class Neo4jTreeBuilder:
    def __init__(self, uri, user, password):
        """
        初始化Neo4j连接
        """
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        """
        关闭数据库连接
        """
        self.driver.close()

    def get_node_tree(self, graph_tag, name):
        """
        获取以指定节点为根的树状数据

        Args:
            graph_tag: 节点标签
            name: 节点名称

        Returns:
            dict: 树状数据结构
        """
        with self.driver.session() as session:
            # 获取根节点信息
            root_query = """
            MATCH (n:`{tag}` {{name: $name}})
            RETURN n
            """.format(tag=graph_tag)

            result = session.run(root_query, name=name)
            root_record = result.single()

            if not root_record:
                return None

            root_node = root_record["n"]
            root_data = self._format_node(root_node)

            # 递归获取子树
            root_data["children"] = self._get_children(session, root_node.element_id)

            return root_data

    def _format_node(self, node):
        """
        格式化节点数据为指定格式

        Args:
            node: Neo4j节点对象

        Returns:
            dict: 格式化后的节点数据
        """
        node_data = {
            "id": str(node.element_id),
            "label": node.get("name", "未命名节点"),
            "description": node.get("description", ""),
            "properties": dict(node)
        }

        # 移除name字段，因为已经作为label使用
        if "name" in node_data["properties"]:
            del node_data["properties"]["name"]

        return node_data

    def _get_children(self, session, parent_id):
        """
        递归获取子节点

        Args:
            session: Neo4j会话
            parent_id: 父节点ID

        Returns:
            list: 子节点列表
        """
        # 查询直接子节点
        children_query = """
        MATCH (p)-[]->(c)
        WHERE elementId(p) = $parent_id
        RETURN c
        """

        result = session.run(children_query, parent_id=parent_id)
        children = []

        for record in result:
            child_node = record["c"]
            child_data = self._format_node(child_node)

            # 递归获取孙子节点
            child_data["children"] = self._get_children(session, child_node.element_id)
            children.append(child_data)

        return children

def convert_neo4j_to_tree_format(uri, user, password, graph_tag, name):
    """
    将Neo4j图数据转换为树状格式

    Args:
        uri: Neo4j数据库URI
        user: 用户名
        password: 密码
        graph_tag: 节点标签
        name: 节点名称

    Returns:
        dict: 符合要求的树状数据结构
    """
    builder = Neo4jTreeBuilder(uri, user, password)
    try:
        tree_data = builder.get_node_tree(graph_tag, name)
        return tree_data
    finally:
        builder.close()

# 使用示例
if __name__ == "__main__":
    # 示例用法
    uri = "bolt://60.205.171.106:7687"
    user = "neo4j"
    password = "hit-wE8sR9wQ3pG1"

    # 获取以特定节点为根的树状数据
    tree_data = convert_neo4j_to_tree_format(uri, user, password, "outline2", "业务")

    if tree_data:
        print(json.dumps(tree_data, ensure_ascii=False, indent=2))
    else:
        print("未找到指定节点")

