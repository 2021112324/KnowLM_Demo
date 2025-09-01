#!/usr/bin/env python3
# -*- encoding utf-8 -*-

# 修复可视化问题的方案
from utils import langextract as lx
import textwrap
import json


# 重新运行提取并确保正确可视化
def fix_visualization():
    # 使用之前的设置重新提取
    prompt = textwrap.dedent("""\
        从文本中提取人物、情感和关系。
        按照在文本中出现的顺序进行提取。
        使用确切的文本来进行提取，不要改写。
        为每个实体提供有意义的属性。

        输出格式必须是以下JSON结构：
        {
          "extractions": [
            {
              "类别": "提取的实体",
              "类别_attributes": {
                    "属性名1": "属性值1",
                    "属性名2": "属性值2",
                    ...
                    }
            }
          ]
        }""")

    examples = [
        lx.data.ExampleData(
            text="罗密欧说：多么美好的夜晚！朱丽叶就像天上的月亮。",
            extractions=[
                lx.data.Extraction(
                    extraction_class="角色",
                    extraction_text="罗密欧",
                    attributes={"角色": "主角"}
                ),
                lx.data.Extraction(
                    extraction_class="情感",
                    extraction_text="多么美好的夜晚！",
                    attributes={"情感": "喜悦"}
                ),
                lx.data.Extraction(
                    extraction_class="关系",
                    extraction_text="朱丽叶就像天上的月亮",
                    attributes={"主语": "朱丽叶",
                                "谓语": "像",
                                "宾语": "月亮"}
                ),
            ]
        )
    ]

    input_text = "罗密欧说：多么美好的夜晚！朱丽叶就像天上的月亮。"
    # input_text = "朱丽叶深情地凝视着星空，她的心为罗密欧而痛。"

    result = lx.extract(
        text_or_documents=input_text,
        prompt_description=prompt,
        examples=examples,
        language_model_type=lx.inference.CustomAPIModel,
        model_id="qwen-long",
        api_key="sk-742c7c766efd4426bd60a269259aafaf",
        language_model_params={
            "api_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        },
        temperature=0.3,
        fence_output=False,
        use_schema_constraints=False,
        debug=True  # 启用调试模式
    )

    # 保存结果
    lx.io.save_annotated_documents([result], output_name="extraction_results.jsonl", output_dir=".")

    # 手动创建可视化内容
    try:
        # 读取JSONL文件
        with open("extraction_results.jsonl", "r", encoding="gbk") as f:
            content = f.read()

        # 解析JSON内容
        data = json.loads(content)

        print(data)

        # 创建一个简化版本的可视化HTML
        create_custom_visualization(data)

    except Exception as e:
        print(f"创建可视化时出错: {e}")


def create_custom_visualization(data):
    """创建自定义可视化HTML"""
    # 提取文本和实体
    text = data["text"]
    extractions = data["extractions"]

    # 创建HTML内容
    html_content = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>LangExtract 可视化结果</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .text-container { 
            border: 1px solid #ccc; 
            padding: 20px; 
            margin: 20px 0; 
            line-height: 1.6;
            position: relative;
        }
        .highlight {
            background-color: yellow;
            border-bottom: 2px solid orange;
            padding: 2px 4px;
            margin: 0 2px;
        }
        .emotion { background-color: #ffcccc; }
        .character { background-color: #ccffcc; }
        .relationship { background-color: #ccccff; }
        .extraction-list {
            border: 1px solid #ccc;
            padding: 15px;
            margin: 20px 0;
        }
        .extraction-item {
            margin: 10px 0;
            padding: 10px;
            border-left: 3px solid #4285f4;
            background-color: #f9f9f9;
        }
        .extraction-class {
            font-weight: bold;
            color: #4285f4;
        }
        .extraction-text {
            font-family: monospace;
            background-color: #f0f0f0;
            padding: 2px 4px;
        }
    </style>
</head>
<body>
    <h1>LangExtract 提取结果可视化</h1>

    <div class="text-container">
        <h2>原文本</h2>
        <p id="source-text">""" + text + """</p>
    </div>

    <div class="extraction-list">
        <h2>提取的实体</h2>
"""

    # 添加每个提取的实体
    for i, extraction in enumerate(extractions):
        html_content += f"""
        <div class="extraction-item">
            <div class="extraction-class">类别: {extraction['extraction_class']}</div>
            <div class="extraction-text">文本: {extraction['extraction_text']}</div>
"""
        if extraction['attributes']:
            html_content += "            <div>属性:<ul>"
            for key, value in extraction['attributes'].items():
                html_content += f"                <li><strong>{key}:</strong> {value}</li>"
            html_content += "            </ul></div>"
        html_content += "        </div>"

    html_content += """
    </div>

    <script>
        // 高亮显示功能
        function highlightText() {
            const textElement = document.getElementById('source-text');
            const originalText = textElement.textContent;
            let highlightedText = originalText;

            // 按长度降序排列实体，避免短匹配覆盖长匹配
            const extractions = """ + json.dumps(extractions, ensure_ascii=False) + """;
            extractions.sort((a, b) => b.extraction_text.length - a.extraction_text.length);

            // 为每个实体添加高亮
            extractions.forEach(extraction => {
                const searchText = extraction.extraction_text;
                const className = extraction.extraction_class;
                const regex = new RegExp('(' + searchText.replace(/[.*+?^${}()|[\\]\\$]/g, '\\$&') + ')', 'g');
                highlightedText = highlightedText.replace(regex, 
                    `<span class="highlight ${className}" title="${className}: ${extraction.extraction_text}">$1</span>`);
            });

            textElement.innerHTML = highlightedText;
        }

        // 页面加载完成后执行高亮
        document.addEventListener('DOMContentLoaded', highlightText);
    </script>
</body>
</html>
"""

    # 保存HTML文件
    with open("custom_visualization.html", "w", encoding="utf-8") as f:
        f.write(html_content)

    print("自定义可视化已保存到 custom_visualization.html")


# 运行修复函数
fix_visualization()
