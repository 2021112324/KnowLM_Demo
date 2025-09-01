from flask import Flask, render_template, jsonify, request
from neo4j import GraphDatabase
import os
# 添加配置开关，True表示使用模拟数据，False表示连接真实数据库
USE_MOCK_DATA = False

app = Flask(__name__,
            template_folder='templates',
            static_folder='static')

# Neo4j数据库连接配置
# 您需要根据实际情况修改以下配置
NEO4J_URI = "bolt://60.205.171.106:7687"
# NEO4J_URI = "bolt://60.205.171.106:768"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "hit-wE8sR9wQ3pG1"

# 创建Neo4j驱动实例
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

def get_graph_data_from_neo4j(graph_tag, name):
    """
    从Neo4j数据库获取图数据并转换为树形结构
    """
    with driver.session() as session:
        # 查询指定标签和名称的根节点
        root_query = """
        MATCH (n:`{tag}` {{name: $name}})
        RETURN n
        """.format(tag=graph_tag)

        result = session.run(root_query, name=name)
        root_record = result.single()

        if not root_record:
            return None

        root_node = root_record["n"]
        root_data = _format_node(root_node)

        # 递归获取子树
        root_data["children"] = _get_children(session, root_node.element_id)

        return root_data

def _format_node(node):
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

def _get_children(session, parent_id):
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
        child_data = _format_node(child_node)

        # 递归获取孙子节点
        child_data["children"] = _get_children(session, child_node.element_id)
        children.append(child_data)

    return children

def convert_graph_to_tree(nodes, relationships):
    """
    将图数据转换为树形结构
    这是一个简化的实现，实际应用中可能需要更复杂的逻辑
    """
    if not nodes:
        return {"id": "root", "label": "空数据", "children": []}

    # 简单示例：选择第一个节点作为根节点
    root_id = next(iter(nodes))
    root_node = nodes[root_id]

    tree = {
        "id": root_node["id"],
        "label": root_node["label"],
        "children": []
    }

    # 添加直接连接的子节点（简化示例）
    for rel in relationships:
        if rel["start"] == root_id:
            child_node = nodes.get(int(rel["end"]), nodes.get(rel["end"]))
            if child_node:
                tree["children"].append({
                    "id": child_node["id"],
                    "label": child_node["label"],
                    "children": []
                })

    return tree

@app.route('/')
def input_form():
    """
    主页路由，返回输入表单页面
    """
    return render_template('input.html')

@app.route('/graph')
def graph_display():
    """
    展示图数据的页面
    """
    return render_template('index.html')

@app.route('/api/graph')
def get_graph():
    """
    API路由，返回图数据
    根据配置开关决定使用模拟数据还是真实数据库数据
    """
    # 获取查询参数
    graph_tag = request.args.get('graph_tag', 'outline2')
    name = request.args.get('name', '业务')

    print(f"收到获取图数据的请求，标签: {graph_tag}, 名称: {name}")
    if USE_MOCK_DATA:
        # 使用模拟数据
        print("使用模拟数据进行测试")
        print("模拟数据内容:", mock_neo4j_data)
        response = jsonify(mock_neo4j_data)
        print("响应数据:", response.get_json())
        return response

    # 连接真实数据库
    try:
        graph_data = get_graph_data_from_neo4j(graph_tag, name)
        if graph_data is None:
            # 如果未找到指定节点，返回错误信息
            return jsonify({"error": f"未找到标签为'{graph_tag}'且名称为'{name}'的节点"}), 404

        print("从Neo4j数据库获取数据成功")
        return jsonify(graph_data)
    except Exception as e:
        print(f"无法连接到Neo4j数据库: {e}")
        print("使用模拟数据作为备选方案")
        return jsonify(mock_neo4j_data)

if __name__ == '__main__':
    # 确保templates和static目录存在
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)

    print("正在启动应用...")
    print("请在浏览器中访问 http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)

# 模拟Neo4j数据 - 当无法连接数据库时的备选方案
mock_neo4j_data = {
    "id": "Root",
    "label": "根节点",
    "children": [
        {
            "id": "A",
            "label": "节点A",
            "children": [
                {
                    "id": "B",
                    "label": "节点B",
                    "children": [
                        {
                            "id": "E",
                            "label": "节点E"
                        },
                        {
                            "id": "F",
                            "label": "节点F"
                        },
                        {
                            "id": "G",
                            "label": "节点G"
                        }
                    ]
                },
                {
                    "id": "C",
                    "label": "节点C",
                    "children": [
                        {
                            "id": "H",
                            "label": "节点H"
                        },
                        {
                            "id": "I",
                            "label": "节点I"
                        }
                    ]
                },
                {
                    "id": "D",
                    "label": "节点D"
                }
            ]
        },
        {
            "id": "X",
            "label": "节点X",
            "children": [
                {
                    "id": "Y",
                    "label": "节点Y"
                }
            ]
        }
    ]
}
