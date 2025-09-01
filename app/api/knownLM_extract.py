#!/usr/bin/env python3
# -*- encoding utf-8 -*-
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from typing import List, Optional
import json
import os
import tempfile
import PyPDF2
from docx import Document
from service.knownLM_extract_service import knownLM_extract_service
import traceback

app = FastAPI(title="知识图谱抽取系统", description="从文档中抽取知识图谱的API")

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory="static"), name="static")

def read_document_content(file_path: str, filename: str) -> str:
    """
    读取不同格式文档的内容
    """
    content = ""

    try:
        if filename.endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        elif filename.endswith('.pdf'):
            with open(file_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                for page in pdf_reader.pages:
                    content += page.extract_text() + "\n"
        elif filename.endswith(('.docx', '.doc')):
            doc = Document(file_path)
            for para in doc.paragraphs:
                content += para.text + "\n"
        else:
            # 默认按文本处理
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"读取文件失败: {str(e)}")

    return content


# 修改根路径处理函数
@app.get("/", response_class=HTMLResponse)
async def read_root():
    """
    返回前端页面
    """
    # 读取静态HTML文件
    with open(os.path.join("static", "index.html"), "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content, status_code=200)


@app.post("/api/extract_kg")
async def extract_knowledge_graph(
    file: UploadFile = File(...),
    prompt: str = Form(...),
    examples: str = Form(...),
    graph_tag: str = Form(...),
    graph_level: str = Form(...)
):
    """
    从上传的文档中抽取知识图谱

    Args:
        file: 上传的文档文件
        prompt: 提示词
        examples: 示例数据(JSON字符串)
        graph_tag: 知识图谱标签
        graph_level: 存储层级

    Returns:
        dict: 抽取的知识图谱数据
    """
    try:
        # 解析示例数据
        examples_data = json.loads(examples)

        # 创建临时文件保存上传的文档
        with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name

        try:
            # 读取文档内容
            document_content = read_document_content(tmp_file_path, file.filename)

            # 调用知识抽取服务，传递文件名
            kg_result = knownLM_extract_service.extract_knowledge_from_text(
                raw_prompt=prompt,
                examples=examples_data,
                input_text=document_content,
                filename=file.filename,  # 添加文件名参数
                graph_tag=graph_tag,     # 添加图谱标签参数
                graph_level=graph_level  # 添加存储层级参数
            )

            # 验证结果
            validation_result = knownLM_extract_service.validate_kg_data(kg_result)

            return {
                "success": True,
                "data": kg_result,
                "validation": validation_result,
                "entities": kg_result.get("entities", []),
                "relations": kg_result.get("relations", []),
                "graph_tag": graph_tag,
                "graph_level": graph_level
            }

        finally:
            # 清理临时文件
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)

    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"示例数据格式错误: {str(e)}")
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")

@app.post("/api/clear_kg")
async def clear_knowledge_graph():
    """
    清空当前标签下的所有数据
    """
    try:
        success = knownLM_extract_service.delete_knowledge_in_neo4j()
        if success:
            return {"success": True, "message": "当前会话的数据已成功清空"}
        else:
            raise HTTPException(status_code=500, detail="清空数据失败")
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"清空数据失败: {str(e)}")

@app.post("/api/clear_all_kg")
async def clear_all_knowledge_graph():
    """
    清空整个数据库中的所有数据（谨慎使用）
    """
    try:
        success = knownLM_extract_service.clear_all_kg_data()
        if success:
            return {"success": True, "message": "数据库中的所有数据已成功清空"}
        else:
            raise HTTPException(status_code=500, detail="清空所有数据失败")
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"清空所有数据失败: {str(e)}")

@app.get("/api/health")
async def health_check():
    """
    健康检查接口
    """
    return {"status": "healthy", "message": "知识图谱抽取服务运行正常"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
